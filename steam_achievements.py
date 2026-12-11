#!/usr/bin/env python3
"""
Steam achievements of the Borderlands games, read from the local Steam client cache.

No API key, no login: the Steam client keeps two binary KeyValues files per game in
<Steam>/appcache/stats/:

  UserGameStatsSchema_<appid>.bin          every achievement: name, description (all
                                           languages, hidden ones included), hidden flag, icons
  UserGameStats_<accountid>_<appid>.bin    which ones this account unlocked, and when

Where each achievement is earned is not in Steam's data: it comes from the hand-written
files in steam_zones/<game>.json.

The only network access is optional and anonymous: the global unlock rate of each
achievement (keyless Steam Web API call that carries only the game id), cached for a day.

  python3 steam_achievements.py --list-games
  python3 steam_achievements.py --game bl3 --by-zone
"""
from __future__ import annotations

import glob
import json
import os
import struct
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

APPID = 49520
STEAMID64_BASE = 76561197960265728
ICON_URL = 'https://cdn.akamai.steamstatic.com/steamcommunity/public/images/apps/{appid}/{icon}'
RARITY_URL = ('https://api.steampowered.com/ISteamUserStats/GetGlobalAchievementPercentagesForApp/'
              'v0002/?gameid={appid}&format=json')
RARITY_MAX_AGE = 24 * 3600

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.path.join(HERE, 'state')
ZONES_DIR = os.path.join(HERE, 'steam_zones')

STEAM_ROOTS = [
    '~/.local/share/Steam',
    '~/.steam/steam',
    '~/.steam/root',
    '~/.var/app/com.valvesoftware.Steam/data/Steam',      # Flatpak
    '~/snap/steam/common/.local/share/Steam',             # Snap
    '%ProgramFiles(x86)%/Steam',                           # Windows
    '%ProgramFiles%/Steam',
]

LANG_NAMES = {'fr': 'french', 'en': 'english'}

# Release order. 'zones' names the steam_zones/<file>.json shared by both editions of the first game.
GAMES: List[Dict[str, Any]] = [
    {'key': 'bl1e', 'appid': 729040, 'short': 'BL1 Enhanced', 'title': 'Borderlands GOTY Enhanced',
     'zones': 'bl1'},
    {'key': 'bl1', 'appid': 8980, 'short': 'BL1 (original)', 'title': 'Borderlands GOTY', 'zones': 'bl1'},
    {'key': 'bl2', 'appid': 49520, 'short': 'BL2', 'title': 'Borderlands 2', 'zones': 'bl2'},
    {'key': 'tps', 'appid': 261640, 'short': 'Pre-Sequel', 'title': 'Borderlands: The Pre-Sequel',
     'zones': 'tps'},
    {'key': 'bl3', 'appid': 397540, 'short': 'BL3', 'title': 'Borderlands 3', 'zones': 'bl3'},
    {'key': 'ttw', 'appid': 1286680, 'short': 'Wonderlands', 'title': "Tiny Tina's Wonderlands",
     'zones': 'ttw'},
    {'key': 'bl4', 'appid': 1285190, 'short': 'BL4', 'title': 'Borderlands 4', 'zones': 'bl4'},
]
GAME_BY_KEY = {g['key']: g for g in GAMES}

# Dashboard colours per game (c1 = main accent, c2 = second accent, bg = page tint),
# picked from each game's own library art.
THEMES: Dict[str, Dict[str, str]] = {
    'bl1e': {'c1': '#e8452c', 'c2': '#f5c242', 'bg': '#2c0c08'},
    'bl1': {'c1': '#e8452c', 'c2': '#f5c242', 'bg': '#2c0c08'},
    'bl2': {'c1': '#ff8a1a', 'c2': '#ffc93c', 'bg': '#2a1a05'},
    'tps': {'c1': '#5aa9ff', 'c2': '#9b7bff', 'bg': '#0b1233'},
    'bl3': {'c1': '#ff3d6e', 'c2': '#ffcf3a', 'bg': '#0f2444'},
    'ttw': {'c1': '#c86bff', 'c2': '#ff9a3c', 'bg': '#1f0b30'},
    'bl4': {'c1': '#ff3030', 'c2': '#38d6ff', 'bg': '#2e0707'},
}

# Library art kept by the Steam client (appcache/librarycache/<appid>/[hash/]<file>)
ART_FILES = {'logo': 'logo.png', 'hero': 'library_hero.jpg', 'header': 'header.jpg'}
DEFAULT_GAME = 'bl2'

# fallbacks when a game has no zone file yet, or an achievement is missing from it
GENERIC_ZONES = [{'key': 'anywhere', 'en': 'Anywhere', 'fr': 'Partout', 'kind': 'any'}]


# --------------------------------------------------------------------------
# where each achievement is earned (steam_zones/*.json, hand-written)
# --------------------------------------------------------------------------

_zones_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}


def load_zones(name: str) -> Dict[str, Any]:
    """{'zones': [{key, en, fr, kind}], 'places': {api: {zones, hint_en, hint_fr, missable}}}."""
    path = os.path.join(ZONES_DIR, f'{name}.json')
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return {'zones': list(GENERIC_ZONES), 'places': {}}
    cached = _zones_cache.get(name)
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        with open(path, encoding='utf-8') as fh:
            blob = json.load(fh)
        zones = [z for z in blob.get('zones') or [] if isinstance(z, dict) and z.get('key')]
        places = {k: v for k, v in (blob.get('places') or {}).items() if isinstance(v, dict)}
    except (OSError, ValueError):
        zones, places = [], {}
    if not any(z['key'] == 'anywhere' for z in zones):
        zones = zones + list(GENERIC_ZONES)
    data = {'zones': zones, 'places': places}
    _zones_cache[name] = (mtime, data)
    return data


def zone_label(zone: Dict[str, Any], lang: str = 'fr') -> str:
    return (zone.get('fr') if lang == 'fr' else zone.get('en')) or zone.get('en') or zone.get('key', '?')


class SteamStatsError(RuntimeError):
    """The Steam cache files could not be found or read."""


# --------------------------------------------------------------------------
# binary KeyValues (Valve's VDF binary format)
# --------------------------------------------------------------------------

def parse_binary_kv(data: bytes, pos: int = 0) -> Tuple[Dict[str, Any], int]:
    """Decode one binary KeyValues map starting at pos; returns (map, next position)."""
    out: Dict[str, Any] = {}
    while True:
        if pos >= len(data):
            return out, pos
        kind = data[pos]
        pos += 1
        if kind in (8, 11):                     # end of map
            return out, pos
        end = data.index(b'\0', pos)
        key = data[pos:end].decode('utf-8', 'replace')
        pos = end + 1
        if kind == 0:                           # nested map
            value, pos = parse_binary_kv(data, pos)
        elif kind == 1:                         # string
            end = data.index(b'\0', pos)
            value = data[pos:end].decode('utf-8', 'replace')
            pos = end + 1
        elif kind in (2, 4, 6):                 # int32 / pointer / colour
            value = struct.unpack_from('<i', data, pos)[0]
            pos += 4
        elif kind == 3:                         # float32
            value = struct.unpack_from('<f', data, pos)[0]
            pos += 4
        elif kind in (7, 10):                   # uint64 / int64
            value = struct.unpack_from('<q', data, pos)[0]
            pos += 8
        else:
            raise SteamStatsError(f'unknown KeyValues type {kind} at byte {pos - 1}')
        out[key] = value


def read_kv(path: str) -> Dict[str, Any]:
    with open(path, 'rb') as fh:
        return parse_binary_kv(fh.read())[0]


# --------------------------------------------------------------------------
# locating the files
# --------------------------------------------------------------------------

def _windows_steam_dirs() -> List[str]:
    """Where Steam is installed on Windows, as the registry says (it is often not C:\\Program Files)."""
    if os.name != 'nt':
        return []
    import winreg
    found = []
    for hive, key, value in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
                             (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath'),
                             (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Valve\Steam', 'InstallPath')):
        try:
            with winreg.OpenKey(hive, key) as k:
                found.append(os.path.normpath(winreg.QueryValueEx(k, value)[0]))
        except OSError:
            pass
    return found


def steam_roots() -> List[str]:
    seen, roots = set(), []
    for raw in _windows_steam_dirs() + STEAM_ROOTS:
        path = os.path.expandvars(os.path.expanduser(raw))
        if '%' in path or not os.path.isdir(os.path.join(path, 'appcache', 'stats')):
            continue
        real = os.path.realpath(path)
        if real not in seen:
            seen.add(real)
            roots.append(path)
    return roots


def library_folders() -> List[str]:
    """Every Steam library (the install dir plus the ones added on other drives)."""
    import re
    seen, out = set(), []
    for root in steam_roots():
        out_paths = [root]
        try:
            with open(os.path.join(root, 'steamapps', 'libraryfolders.vdf'), encoding='utf-8',
                      errors='replace') as fh:
                out_paths += [m.replace('\\\\', '\\') for m in re.findall(r'"path"\s+"([^"]+)"', fh.read())]
        except OSError:
            pass
        for path in out_paths:
            real = os.path.realpath(path)
            if real not in seen and os.path.isdir(os.path.join(path, 'steamapps')):
                seen.add(real)
                out.append(path)
    return out


def art_path(appid: int, kind: str) -> Optional[str]:
    """Newest cached library image of a known game ('logo', 'hero', 'header'), or None."""
    name = ART_FILES.get(kind)
    if not name or appid not in {g['appid'] for g in GAMES}:
        return None
    found: List[str] = []
    for root in steam_roots():
        base = os.path.join(root, 'appcache', 'librarycache', str(appid))
        found.extend(glob.glob(os.path.join(base, name)) + glob.glob(os.path.join(base, '*', name)))
    found = [f for f in found if os.path.isfile(f)]
    return max(found, key=os.path.getmtime) if found else None


def account_id_from_path(path: Optional[str]) -> Optional[int]:
    """The save lives under SaveData/<SteamID64>/ - that gives the Steam account id."""
    if not path:
        return None
    for part in reversed(os.path.normpath(path).split(os.sep)):
        if len(part) == 17 and part.isdigit() and part.startswith('7656'):
            return int(part) - STEAMID64_BASE
    return None


def find_files(save_path: Optional[str] = None, appid: int = APPID
               ) -> Tuple[str, str, Optional[int]]:
    """(schema file, user stats file, account id). Prefers the account owning the save."""
    want = account_id_from_path(save_path)
    schemas, users = [], []
    for root in steam_roots():
        stats = os.path.join(root, 'appcache', 'stats')
        schema = os.path.join(stats, f'UserGameStatsSchema_{appid}.bin')
        if os.path.isfile(schema):
            schemas.append(schema)
        users.extend(glob.glob(os.path.join(stats, f'UserGameStats_*_{appid}.bin')))
    if not schemas:
        raise SteamStatsError('no Steam achievement schema found for BL2 '
                              f'(looked for appcache/stats/UserGameStatsSchema_{appid}.bin '
                              'in the Steam folders) - launch the game once through Steam')
    if not users:
        raise SteamStatsError('no Steam achievement progress found for BL2 on this machine '
                              f'(appcache/stats/UserGameStats_*_{appid}.bin)')

    def account_of(path: str) -> Optional[int]:
        try:
            return int(os.path.basename(path).split('_')[1])
        except (IndexError, ValueError):
            return None

    mine = [p for p in users if want is not None and account_of(p) == want]
    pool = mine or users
    user = max(pool, key=os.path.getmtime)
    schema = max(schemas, key=os.path.getmtime)
    return schema, user, account_of(user)


# --------------------------------------------------------------------------
# global rarity (optional, anonymous, cached per game)
# --------------------------------------------------------------------------

_rarity_lock = threading.Lock()
_rarity: Dict[int, Dict[str, float]] = {}
_rarity_fetching: set = set()


def _rarity_cache_path(appid: int) -> str:
    return os.path.join(STATE_DIR, f'steam_global_{appid}.json')


def _load_rarity_cache(appid: int) -> Tuple[Dict[str, float], float]:
    try:
        with open(_rarity_cache_path(appid), encoding='utf-8') as fh:
            blob = json.load(fh)
        return {k: float(v) for k, v in blob['percent'].items()}, float(blob['fetched'])
    except (OSError, ValueError, KeyError, TypeError):
        return {}, 0.0


def _fetch_rarity(appid: int) -> None:
    try:
        import urllib.request
        req = urllib.request.Request(RARITY_URL.format(appid=appid),
                                     headers={'User-Agent': 'bl2-tracker'})
        with urllib.request.urlopen(req, timeout=10) as resp:
            blob = json.loads(resp.read().decode('utf-8'))
        rows = blob['achievementpercentages']['achievements']
        percent = {r['name']: float(r['percent']) for r in rows}
        with _rarity_lock:
            _rarity[appid] = percent
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(_rarity_cache_path(appid), 'w', encoding='utf-8') as fh:
            json.dump({'fetched': time.time(), 'percent': percent}, fh)
    except Exception:  # noqa: BLE001 - offline is fine, rarity is a nice-to-have
        pass
    finally:
        with _rarity_lock:
            _rarity_fetching.discard(appid)


def rarity_version(appid: int) -> int:
    with _rarity_lock:
        return len(_rarity.get(appid) or {})


def rarity(appid: int = APPID, allow_network: bool = True, wait: bool = False) -> Dict[str, float]:
    """{api name: % of players}. Served from the cache; refreshed in the background daily."""
    with _rarity_lock:
        current = dict(_rarity.get(appid) or {})
    cached, fetched = _load_rarity_cache(appid)
    if not current and cached:
        with _rarity_lock:
            _rarity[appid] = cached
        current = dict(cached)
    if allow_network and time.time() - fetched > RARITY_MAX_AGE:
        with _rarity_lock:
            start = appid not in _rarity_fetching
            _rarity_fetching.add(appid)
        if start:
            worker = threading.Thread(target=_fetch_rarity, args=(appid,), daemon=True)
            worker.start()
            if wait:
                worker.join(12)
                with _rarity_lock:
                    current = dict(_rarity.get(appid) or {})
    return current


# --------------------------------------------------------------------------
# the model
# --------------------------------------------------------------------------

def _localized(block: Any, lang: str) -> str:
    if isinstance(block, str):
        return block
    if not isinstance(block, dict):
        return ''
    return block.get(LANG_NAMES.get(lang, 'english')) or block.get('english') or ''


def available_games() -> List[Dict[str, Any]]:
    """Games whose achievement schema is in the local Steam cache, in release order."""
    found = []
    for game in GAMES:
        if any(os.path.isfile(os.path.join(root, 'appcache', 'stats',
                                           f'UserGameStatsSchema_{game["appid"]}.bin'))
               for root in steam_roots()):
            found.append(game)
    return found


def load(save_path: Optional[str] = None, lang: str = 'fr', appid: int = APPID,
         allow_network: bool = True, wait_rarity: bool = False,
         zones_name: Optional[str] = None) -> Dict[str, Any]:
    """Every achievement with its unlock state. Raises SteamStatsError when unavailable."""
    schema_file, user_file, account = find_files(save_path, appid)
    try:
        schema = read_kv(schema_file)
        user = read_kv(user_file)
    except (OSError, ValueError, struct.error) as exc:
        raise SteamStatsError(f'cannot read the Steam stats cache: {exc}') from exc

    if zones_name is None:
        zones_name = next((g['zones'] for g in GAMES if g['appid'] == appid), '')
    zone_data = load_zones(zones_name) if zones_name else {'zones': list(GENERIC_ZONES), 'places': {}}
    game = schema.get(str(appid)) or next(iter(schema.values()), {})
    cache = user.get('cache', {})
    percent = rarity(appid, allow_network=allow_network, wait=wait_rarity)

    items: List[Dict[str, Any]] = []
    for stat_id, stat in (game.get('stats') or {}).items():
        bits = stat.get('bits') if isinstance(stat, dict) else None
        if not bits:
            continue
        mine = cache.get(str(stat_id), {}) if isinstance(cache, dict) else {}
        mask = (mine.get('data') or 0) & 0xFFFFFFFF
        times = mine.get('AchievementTimes') or {}
        for bit, ach in bits.items():
            display = ach.get('display') or {}
            unlocked = bool(mask >> int(bit) & 1)
            when = int(times.get(str(bit)) or 0) if unlocked else 0
            icon = display.get('icon' if unlocked else 'icon_gray') or display.get('icon') or ''
            api = ach.get('name') or f'{stat_id}_{bit}'
            place = zone_data['places'].get(api) or {}
            items.append({
                'api': api,
                'order': int(stat_id) * 64 + int(bit),
                'name': _localized(display.get('name'), lang),
                'name_en': _localized(display.get('name'), 'en'),
                'desc': _localized(display.get('desc'), lang),
                'hidden': bool(display.get('hidden')),
                'unlocked': unlocked,
                'unlocked_at': when,
                'icon': ICON_URL.format(appid=appid, icon=icon) if icon else '',
                'percent': percent.get(api),
                'zones': list(place.get('zones') or ['anywhere']),
                'where': (place.get('hint_fr') if lang == 'fr' else place.get('hint_en')) or '',
                'missable': bool(place.get('missable')),
            })
    items.sort(key=lambda a: a['order'])
    return {
        'appid': appid,
        'game': game.get('gamename') or str(appid),
        'account': account,
        'schema_file': schema_file,
        'user_file': user_file,
        'updated': os.path.getmtime(user_file),
        'items': items,
        'zones': zone_data['zones'],
        'unlocked': sum(1 for a in items if a['unlocked']),
        'total': len(items),
    }


class Watcher:
    """Re-reads the Steam cache only when its files change (cheap to call every refresh)."""

    def __init__(self, save_path: Optional[str] = None, lang: str = 'fr', appid: int = APPID,
                 zones_name: Optional[str] = None) -> None:
        self.save_path = save_path
        self.lang = lang
        self.appid = appid
        self.zones_name = zones_name
        self._key: Optional[Tuple[Any, ...]] = None
        self._state: Optional[Dict[str, Any]] = None
        self.error: Optional[str] = None

    def get(self) -> Optional[Dict[str, Any]]:
        try:
            schema_file, user_file, _ = find_files(self.save_path, self.appid)
            zones_file = os.path.join(ZONES_DIR, f'{self.zones_name}.json') if self.zones_name else ''
            key = (schema_file, os.path.getmtime(schema_file), user_file, os.path.getmtime(user_file),
                   os.path.getmtime(zones_file) if zones_file and os.path.exists(zones_file) else 0,
                   rarity_version(self.appid), self.lang)
        except (SteamStatsError, OSError) as exc:
            self.error = str(exc)
            return self._state
        if key != self._key:
            try:
                self._state = load(self.save_path, self.lang, self.appid, zones_name=self.zones_name)
                self._key = key
                self.error = None
            except SteamStatsError as exc:      # Steam may be mid-write
                self.error = str(exc)
        return self._state


# --------------------------------------------------------------------------
# console
# --------------------------------------------------------------------------

def main() -> int:
    import argparse
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description='Borderlands Steam achievements (local Steam cache)')
    ap.add_argument('--game', default=DEFAULT_GAME, choices=[g['key'] for g in GAMES],
                    help=f'which game (default {DEFAULT_GAME}); see --list-games')
    ap.add_argument('--list-games', action='store_true', help='games found in the local Steam cache')
    ap.add_argument('--save', help='a .sav under SaveData/<SteamID64>/ picks that Steam account')
    ap.add_argument('--lang', choices=['fr', 'en'], default='fr')
    ap.add_argument('--offline', action='store_true', help='do not fetch global unlock rates')
    ap.add_argument('--all', action='store_true', help='also list unlocked achievements')
    ap.add_argument('--by-zone', action='store_true', help='group by the zone where each one is earned')
    args = ap.parse_args()

    if args.list_games:
        for g in available_games():
            try:
                d = load(args.save, args.lang, g['appid'], allow_network=False, zones_name=g['zones'])
                print(f"{g['key']:<5} {g['title']:<30} {d['unlocked']:>3}/{d['total']:<3}")
            except SteamStatsError as exc:
                print(f"{g['key']:<5} {g['title']:<30} {exc}")
        return 0

    game = GAME_BY_KEY[args.game]
    try:
        data = load(args.save, args.lang, game['appid'], allow_network=not args.offline,
                    wait_rarity=True, zones_name=game['zones'])
    except SteamStatsError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"{game['title']} - Steam {data['unlocked']}/{data['total']}  ({data['user_file']})")

    def line(a: Dict[str, Any]) -> str:
        mark = 'X' if a['unlocked'] else ' '
        flag = 'H' if a['hidden'] else ' '
        pct = f"{a['percent']:5.1f}%" if a['percent'] is not None else '   ? '
        hint = f"  -> {a['where']}" if a['where'] else ''
        miss = '  [MISSABLE]' if a['missable'] and not a['unlocked'] else ''
        return f"[{mark}]{flag} {pct}  {a['name']:<36} {a['desc']}{hint}{miss}"

    shown = [a for a in data['items'] if args.all or not a['unlocked']]
    if args.by_zone:
        for zone in data['zones']:
            rows = [a for a in shown if zone['key'] in a['zones']]
            if rows:
                print(f"\n== {zone_label(zone, args.lang)} ({len(rows)})")
                for a in sorted(rows, key=lambda a: (a['unlocked'], -(a['percent'] or 0))):
                    print(line(a))
        return 0
    for a in sorted(shown, key=lambda a: (a['unlocked'], -(a['percent'] or 0))):
        print(line(a))
    return 0


if __name__ == '__main__':
    sys.exit(main())
