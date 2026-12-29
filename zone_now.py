"""Which map the player is on, for every Borderlands, from files the game writes itself.

- Borderlands 1: the game's log names each map as it loads, so this follows within seconds,
  even as a guest in someone else's game. Enhanced also falls back on the save.
- Borderlands 2 and The Pre-Sequel: the save keeps the last station used; walking from one
  map to another counts ("IceToSanctuary" is the exit of the first map).
- Borderlands 3 and Wonderlands: the save keeps the last active station.
- Borderlands 4: the save keeps the last world and region.

So apart from the first game, the answer is as fresh as the last save. Everything is read
only, and nothing leaves the machine.

assets/maps.json holds, per game: `maps` (code -> [name, zone keys of steam_zones/*.json]),
`stations` (station -> map code) and `challenges` (challenge -> maps where it is easy to
work on; hand-made, from fuzionbyte.com's trophy guides plus game knowledge). Station tables
come from the public dumps used by Gibbed's save editors, and from the first game's own files.
Save layouts of the recent games: apocalyptech's and other public save editors.
"""

from __future__ import annotations

import glob
import json
import os
import re
import struct
import threading
import time
import zlib
from typing import Any, Callable, Dict, List, Optional, Tuple

import bl1_save
import bl2_ca
import steam_achievements

from borderlands.datautil.errors import BorderlandsError
from borderlands.datautil.protobuf import read_protobuf

HERE = os.path.dirname(os.path.abspath(__file__))
_maps_cache: Dict[str, Any] = {}


def tables(game: str) -> Dict[str, Any]:
    """The game's part of assets/maps.json ('bl1' for both editions of the first game)."""
    if not _maps_cache:
        with open(os.path.join(HERE, 'assets', 'maps.json'), encoding='utf-8') as fh:
            _maps_cache.update(json.load(fh))
    return _maps_cache.get('bl1' if game == 'bl1e' else game) or {'maps': {}}


def challenge_maps(game: str) -> Dict[str, List[str]]:
    return tables(game).get('challenges') or {}


# --------------------------------------------------------------------------
# station or world name -> map code
# --------------------------------------------------------------------------

def station_map(game: str, station: Optional[str]) -> Optional[str]:
    """Borderlands 1, 2 and The Pre-Sequel: exact station names."""
    return (tables(game).get('stations') or {}).get((station or '').split('.')[-1].lower())


def path_map(game: str, path: str) -> Optional[str]:
    """Borderlands 3 and Wonderlands: '/Game/.../FTS_Desert2.FTS_Desert2' -> 'desert'."""
    maps = tables(game)['maps']
    parts = path.split('.')[0].lower().strip('/').split('/')
    names = [parts[-1]]
    if 'resurrecttravelstations' in parts[:-1]:      # .../ResurrectTravelStations/[AutoGen/]<Map>/RTS_...
        names = [p for p in parts[parts.index('resurrecttravelstations') + 1:-1] if p != 'autogen'] + names
    for name in names:
        name = re.sub(r'^(fts|lts|rts)_', '', name)
        name = re.sub(r'^(ali|ind|dlc\d|ixora2)_', '', name)
        codes = [code for code in maps if name.startswith(code)]
        if codes:
            return max(codes, key=len)
    if 'patchdlc' in parts[:-1]:                     # unknown map of a known DLC
        folder = parts[parts.index('patchdlc') + 1]
        return folder if folder in maps else None
    return None


BL4_REGIONS = {'gra': 'grasslands', 'mou': 'mountains', 'mtn': 'mountains', 'sha': 'shatteredlands', 'cit': 'city'}


def bl4_map(world: str, region: str, checkpoint: str) -> Optional[str]:
    maps = tables('bl4')['maps']
    world, region = world.lower(), region.lower()
    if world in maps:
        return world
    for text in (region, world):
        for code in BL4_REGIONS.values():
            if code in text:
                return code
    tag = re.search(r'\.[a-z]+_([a-z]{3})', checkpoint.lower())       # World_P.FT_SHA_ZanesBar
    return BL4_REGIONS.get(tag.group(1)) if tag else None


# --------------------------------------------------------------------------
# reading the recent games' saves
# --------------------------------------------------------------------------

# published by the save-editor community; the same for every player
_UE4_PREFIX = bytes.fromhex('713436B35663255FEAE28373F498B8182EE5422E50A20F498724E6659AF07CD7')
_UE4_XOR = bytes.fromhex('7C076983317E0C825F2E367F76B4A271382B6E87390502C6CDD8B1CCA133F9B6')
_BL4_KEY = bytes.fromhex('35EC3377F35DB0EABE6B83115403EBFB2725642ED54906290578BD60BA4AA787')


def ue4_player(data: bytes) -> Dict[int, List[List[Any]]]:
    """The player data (protobuf fields) of a Borderlands 3 or Wonderlands save."""
    if data[:4] != b'GVAS':
        raise ValueError('not a GVAS save')
    pos = 22

    def number() -> int:
        nonlocal pos
        pos += 4
        return struct.unpack_from('<i', data, pos - 4)[0]

    def skip(n: int) -> None:
        nonlocal pos
        if not 0 <= n <= len(data) - pos:
            raise ValueError('truncated save')
        pos += n

    skip(number())                  # build id
    number()                        # format version
    skip(20 * number())             # format entries: GUID + version
    skip(number())                  # save class
    size = number()
    body = data[pos:pos + size]
    if size <= 0 or len(body) != size:
        raise ValueError('truncated save')

    def big(raw: bytes) -> int:
        return int.from_bytes(raw, 'little')

    # each byte is XORed with a fixed key and with the encrypted byte 32 places before it
    plain = big(body) ^ big((_UE4_PREFIX + body)[:size]) ^ big((_UE4_XOR * (size // 32 + 1))[:size])
    return read_protobuf(plain.to_bytes(size, 'little'))


def ue4_station(game: str, data: bytes) -> Optional[str]:
    fields = ue4_player(data)

    def texts(number: int) -> List[str]:
        return [v.decode('utf-8', 'replace') for _wire, v in fields.get(number, []) if isinstance(v, bytes)]

    if game == 'ttw':
        found = texts(54)
        return found[0] if found else None
    found = texts(52)                               # one per playthrough, field 14 = the current one
    current = fields.get(14, [[0, 0]])[0][1]
    return found[current] if current < len(found) else (found[-1] if found else None)


def _aes_tables() -> Tuple[List[int], List[int]]:
    sbox, p, q = [0] * 256, 1, 1
    while True:                                     # p runs over the field, q is its inverse
        p ^= ((p << 1) ^ (0x11B if p & 0x80 else 0)) & 0xFF
        q ^= q << 1
        q ^= q << 2
        q ^= q << 4
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q
        for shift in (1, 2, 3, 4):
            x ^= ((q << shift) | (q >> (8 - shift))) & 0xFF
        sbox[p] = x ^ 0x63
        if p == 1:
            break
    sbox[0] = 0x63
    inverse = [0] * 256
    for i, v in enumerate(sbox):
        inverse[v] = i
    return sbox, inverse


def aes256_ecb_decrypt(key: bytes, data: bytes) -> bytes:
    """Plain AES-256 (FIPS 197); saves are ~20 KB, so speed does not matter."""
    sbox, inverse = _aes_tables()

    def times(a: int, b: int) -> int:
        out = 0
        while b:
            if b & 1:
                out ^= a
            a = (a << 1) ^ (0x11B if a & 0x80 else 0)
            b >>= 1
        return out

    m9, m11, m13, m14 = ([times(i, n) for i in range(256)] for n in (9, 11, 13, 14))
    words, rcon = [list(key[i:i + 4]) for i in range(0, 32, 4)], 1
    for i in range(8, 60):
        w = list(words[-1])
        if i % 8 == 0:
            w = [sbox[b] for b in w[1:] + w[:1]]
            w[0] ^= rcon
            rcon <<= 1
        elif i % 8 == 4:
            w = [sbox[b] for b in w]
        words.append([a ^ b for a, b in zip(words[i - 8], w)])
    keys = [sum(words[i:i + 4], []) for i in range(0, 60, 4)]
    unshift = [(i - 4 * (i % 4)) % 16 for i in range(16)]
    out = bytearray()
    for start in range(0, len(data) - 15, 16):
        s = [a ^ b for a, b in zip(data[start:start + 16], keys[14])]
        for rnd in range(13, -1, -1):
            s = [inverse[s[j]] ^ k for j, k in zip(unshift, keys[rnd])]
            if rnd:
                mixed = []
                for c in range(0, 16, 4):
                    a, b, d, e = s[c:c + 4]
                    mixed += [m14[a] ^ m11[b] ^ m13[d] ^ m9[e], m9[a] ^ m14[b] ^ m11[d] ^ m13[e],
                              m13[a] ^ m9[b] ^ m14[d] ^ m11[e], m11[a] ^ m13[b] ^ m9[d] ^ m14[e]]
                s = mixed
        out += bytes(s)
    return bytes(out)


def bl4_text(data: bytes, steam_id: int) -> str:
    """A Borderlands 4 save as text (YAML). The key depends on the owner's Steam id."""
    key = bytes(a ^ b for a, b in zip(_BL4_KEY, struct.pack('<Q', steam_id) + bytes(24)))
    return zlib.decompressobj().decompress(aes256_ecb_decrypt(key, data)).decode('utf-8', 'replace')


def _bl3_file(game: str) -> Callable[[str, bytes], Optional[str]]:
    def read(_path: str, data: bytes) -> Optional[str]:
        station = ue4_station(game, data)
        return path_map(game, station) if station else None
    return read


def _bl4_file(path: str, data: bytes) -> Optional[str]:
    owner = re.search(r'[\\/](\d{17})[\\/]Profiles[\\/]', path)
    if not owner:
        return None                                 # Epic: another key, not supported
    text = bl4_text(data, int(owner.group(1)))

    def value(name: str) -> str:
        found = re.search(rf'^\s*{name}:[ \t]*(\S+)', text, re.M)
        return found.group(1).strip('\'"') if found else ''

    return bl4_map(value('lastworld'), value('lastregion'), value('checkpoint_name'))


# --------------------------------------------------------------------------
# finding the files (Windows, or Proton on any Steam library)
# --------------------------------------------------------------------------

def game_files(appid: int, *tail: str) -> List[str]:
    """Files under Documents/My Games, `tail` being glob patterns; no duplicates through links."""
    pattern = ('My [Gg]ames',) + tail
    found: List[str] = []
    docs = bl2_ca._windows_documents()
    if docs:
        found += glob.glob(os.path.join(glob.escape(docs), *pattern))
    for lib in steam_achievements.library_folders():
        found += glob.glob(os.path.join(glob.escape(lib), 'steamapps', 'compatdata', str(appid), 'pfx',
                                        'drive_c', 'users', '*', '*Documents', *pattern))
    return sorted({os.path.realpath(p) for p in found})


class Newest:
    """The last written of a set of files, decoded again only when it changes."""

    def __init__(self, find: Callable[[], List[str]], decode: Callable[[str, bytes], Optional[str]],
                 rescan: float = 30.0) -> None:
        self._find, self._decode, self._rescan = find, decode, rescan
        self._scanned = 0.0
        self._paths: List[str] = []
        self._seen: Optional[Tuple[str, float]] = None
        self._value: Optional[Dict[str, Any]] = None
        self._lock = threading.Lock()

    def get(self) -> Optional[Dict[str, Any]]:
        """{'map', 'ts'}: 'map' is None when the file does not say."""
        with self._lock:
            if not self._scanned or time.time() - self._scanned > self._rescan:
                self._paths, self._scanned = self._find(), time.time()
            dated = []
            for path in self._paths:
                try:
                    dated.append((os.path.getmtime(path), path))
                except OSError:
                    continue
            if not dated:
                return None
            mtime, path = max(dated)
            if self._seen != (path, mtime):
                try:
                    with open(path, 'rb') as fh:
                        code = self._decode(path, fh.read())
                except (OSError, ValueError, IndexError, struct.error, zlib.error, BorderlandsError):
                    if time.time() - mtime < 10:    # being written: keep the last answer, try again
                        return self._value
                    code = None
                self._seen, self._value = (path, mtime), {'map': code, 'ts': mtime}
            return self._value


class LogFollower:
    """The first game's Launch.log: remembers the last map loaded, reading only what was added."""

    LINE = re.compile(rb'preparing map change from \S+ to ([^\s?]+)|LoadMap: ([^\s?]+)')
    IGNORED = {'fakeentry', 'loader', 'entry'}

    def __init__(self, find: Callable[[], List[str]], rescan: float = 30.0) -> None:
        self._find, self._rescan = find, rescan
        self._scanned = 0.0
        self._paths: List[str] = []
        self._path: Optional[str] = None
        self._pos, self._head, self._rest = 0, b'', b''
        self._map: Optional[str] = None
        self._lock = threading.Lock()

    def get(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            if not self._scanned or time.time() - self._scanned > self._rescan:
                self._paths, self._scanned = self._find(), time.time()
            try:
                path = max(self._paths, key=os.path.getmtime, default=None)
                if not path:
                    return None
                mtime = os.path.getmtime(path)
                with open(path, 'rb') as fh:
                    head = fh.read(256)
                    size = fh.seek(0, os.SEEK_END)
                    # the game starts a new file at each launch
                    if path != self._path or size < self._pos or not head.startswith(self._head):
                        self._path, self._pos, self._rest, self._map = path, 0, b'', None
                    self._head = head
                    fh.seek(self._pos)
                    data = self._rest + fh.read()
                    self._pos = fh.tell()
            except OSError:
                return None
            cut = data.rfind(b'\n') + 1
            data, self._rest = data[:cut], data[cut:]
            for found in self.LINE.finditer(data):
                code = (found.group(1) or found.group(2)).decode('ascii', 'replace').lower()
                if code not in self.IGNORED and not code.startswith('menumap'):
                    self._map = code
            return {'map': self._map, 'ts': mtime}


class Locator:
    """Where the player is, per game. Safe to call on each refresh."""

    def __init__(self) -> None:
        def log(key: str, folder: str) -> LogFollower:
            appid = steam_achievements.GAME_BY_KEY[key]['appid']
            return LogFollower(lambda: game_files(appid, folder, 'WillowGame', 'Logs', 'Launch.log'))

        def saves(key: str, decode: Callable[[str, bytes], Optional[str]], *tail: str) -> Newest:
            appid = steam_achievements.GAME_BY_KEY[key]['appid']
            return Newest(lambda: [p for p in game_files(appid, *tail)
                                   if re.match(r'^[0-9a-f]+\.sav$', os.path.basename(p), re.I)], decode)

        ue4 = ('Saved', 'SaveGames', '*')
        self.sources: Dict[str, Any] = {
            'bl1e': log('bl1e', bl1_save.FOLDER),
            'bl1': log('bl1', 'Borderlands'),
            'bl3': saves('bl3', _bl3_file('bl3'), 'Borderlands 3', *ue4, '*.sav'),
            'ttw': saves('ttw', _bl3_file('ttw'), "Tiny Tina's Wonderlands", *ue4, '*.sav'),
            'bl4': saves('bl4', _bl4_file, 'Borderlands 4', *ue4, 'Profiles', 'client', '*.sav'),
        }

    def locate(self, game: Optional[str], station: Optional[str] = None, saved: float = 0.0,
               use_log: bool = True) -> Optional[Dict[str, Any]]:
        """{'map': code or None, 'name', 'zones', 'ts'}, or None when nothing says where.

        `station` and `saved` come from the character's save (Borderlands 1, 2, Pre-Sequel).
        """
        source = self.sources.get(game or '')
        seen = source.get() if source and use_log else None
        if station and not (seen and seen['map'] and seen['ts'] + 600 >= saved):
            seen = {'map': station_map(game or '', station), 'ts': saved}
        if not seen or not seen['map']:
            return None
        name, zones = tables(game or '')['maps'].get(seen['map']) or ('', [])
        if not name and not zones:                  # a map this tracker does not know
            return None
        return {'map': seen['map'], 'name': name, 'zones': zones, 'ts': int(seen['ts'])}


def label(place: Dict[str, Any], zones: List[Dict[str, Any]], lang: str) -> str:
    """The map's name, in the zone list's own words (and language) when it has one."""
    known = {z['key']: z for z in zones}
    mine = [known[k] for k in place['zones'] if k in known]
    for zone in mine:
        if not place['name'] or zone.get('en', '').split(' - ')[-1] == place['name']:
            return steam_achievements.zone_label(zone, lang)
    return place['name'] or place['map']
