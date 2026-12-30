"""Reads Borderlands GOTY Enhanced saves: level, missions and per-region mission counts.

A save ("WSG" file) is plain, uncompressed data. This only reads it, as far as the
missions; what comes after (colours, bank...) is not needed.
"""

from __future__ import annotations

import glob
import os
import struct
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import bl2_ca
import steam_achievements

APPID = 729040
FOLDER = 'Borderlands Game of the Year'
CLASSES = {'roland': 'Roland', 'lilith': 'Lilith', 'mordecai': 'Mordecai', 'brick': 'Brick'}

# mission status in the save
READY, ACTIVE, DONE = 2, 1, 4

# counters the game keeps in the save: missions completed per region, every playthrough
STAT_ARID_MISSIONS, STAT_RUST_MISSIONS = 0x6A3, 0x6A4


class SaveError(Exception):
    """Not a Borderlands 1 save, or one that is being written right now."""


class _Reader:
    def __init__(self, data: bytes) -> None:
        self.data, self.pos = data, 0

    def _unpack(self, fmt: str) -> Any:
        value = struct.unpack_from(fmt, self.data, self.pos)[0]
        self.pos += struct.calcsize(fmt)
        return value

    def int(self) -> int:
        return self._unpack('<i')

    def skip_ints(self, n: int) -> None:
        self.pos += 4 * n

    def count(self) -> int:
        n = self.int()
        if not 0 <= n <= 100000:
            raise SaveError(f'unexpected count {n} at byte {self.pos - 4}')
        return n

    def text(self) -> str:
        n = self.int()                      # negative length = UTF-16
        size = -2 * n if n < 0 else n
        raw = self.data[self.pos:self.pos + size]
        if len(raw) != size:
            raise SaveError(f'truncated text at byte {self.pos}')
        self.pos += size
        return raw.decode('utf-16-le' if n < 0 else 'cp1252', 'replace').rstrip('\0')

    def skip_records(self, texts: int, ints: int) -> None:
        for _ in range(self.count()):
            for _ in range(texts):
                self.text()
            self.skip_ints(ints)


def parse(data: bytes) -> Dict[str, Any]:
    """{'character', 'class', 'level', 'station', 'missions': {code: best status},
    'stats': {id: value}, 'challenges': {challenge id: value}}.

    The stats block holds the game's challenge records: each one is a byte id, a short
    ("static") and the counter value, read here as one 7-byte <HBi record whose low byte
    is the challenge id."""
    if data[:3] != b'WSG' or data[7:11] != b'PLYR':
        raise SaveError('not a Borderlands 1 save')
    r = _Reader(data)
    r.pos = 11
    try:
        r.skip_ints(1)                      # revision
        class_path = r.text().lower()
        level = r.int()
        r.skip_ints(5)                      # xp, skill points, ?, money, finished playthroughs
        r.skip_records(1, 3)                # skills
        r.skip_ints(4)                      # vehicles
        r.skip_records(2, 2)                # ammo
        r.skip_records(9, 5)                # items
        r.skip_ints(2)                      # backpack size, weapon slots
        r.skip_records(14, 5)               # weapons
        r.skip_ints(3)                      # challenge block: total size, block id, data size
        stats: Dict[int, int] = {}
        challenges: Dict[int, int] = {}
        for _ in range(r._unpack('<H')):    # records: id (u8), static (i16), value (i32)
            key, _kind, value = struct.unpack_from('<HBi', data, r.pos)
            r.pos += 7
            stats[key] = value
            challenges[key & 0xFF] = value
        r.skip_records(1, 0)                # fast travel stations reached
        station = r.text()                  # last one used
        r.skip_ints(8)
        missions: Dict[str, int] = {}
        rank = {DONE: 3, READY: 2, ACTIVE: 1}
        for _ in range(r.count()):          # one list per playthrough
            r.skip_ints(1)
            r.text()                        # tracked mission
            for _ in range(r.count()):
                code, status = r.text().lower(), r.int()
                r.skip_ints(2)
                r.skip_records(1, 1)        # objectives
                if rank.get(status, 0) >= rank.get(missions.get(code, 0), 0):
                    missions[code] = status
        r.skip_ints(1)                      # play time
        r.text()                            # date
        name = r.text()
    except struct.error as exc:
        raise SaveError(f'truncated save: {exc}') from exc
    who = next((label for key, label in CLASSES.items() if key in class_path), '?')
    return {'character': name or who, 'class': who, 'level': level, 'station': station,
            'missions': missions, 'stats': stats, 'challenges': challenges}


def read(path: str) -> Dict[str, Any]:
    with open(path, 'rb') as fh:
        return parse(fh.read())


def find_saves() -> List[str]:
    """Every save found in Documents (Windows) or in the game's Proton prefix, on any drive."""
    tail = ('My [Gg]ames', FOLDER, 'Binaries', 'SaveData', '*.sav')
    found: List[str] = []
    docs = bl2_ca._windows_documents()
    if docs:
        found += glob.glob(os.path.join(glob.escape(docs), *tail))
    for lib in steam_achievements.library_folders():
        found += glob.glob(os.path.join(glob.escape(lib), 'steamapps', 'compatdata', str(APPID), 'pfx',
                                        'drive_c', 'users', '*', '*Documents', *tail))
    return sorted({os.path.realpath(p) for p in found})     # "My Documents" is often a link to "Documents"


class Roster:
    """Every character, re-read only when its save changes. Safe to call on each refresh."""

    def __init__(self, saves: Optional[List[str]] = None, rescan: float = 30.0) -> None:
        self._fixed = saves
        self._rescan = rescan
        self._scanned = 0.0
        self._paths: List[str] = []
        self._cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}
        self._lock = threading.Lock()

    def characters(self) -> List[Dict[str, Any]]:
        """Most recently played first; 'key' is the save's file name without extension."""
        with self._lock:
            if self._fixed is not None:
                self._paths = self._fixed
            elif not self._scanned or time.time() - self._scanned > self._rescan:
                self._paths, self._scanned = find_saves(), time.time()
            out = []
            for path in self._paths:
                cached = self._cache.get(path)
                try:
                    mtime = os.path.getmtime(path)
                    if not cached or cached[0] != mtime:
                        state = dict(read(path), key=os.path.splitext(os.path.basename(path))[0], written=mtime)
                        cached = self._cache[path] = (mtime, state)
                except (OSError, SaveError):    # deleted, or the game is writing it: keep the last good read
                    if not os.path.exists(path):
                        continue
                if cached:
                    out.append(cached[1])
        return sorted(out, key=lambda c: -c['written'])

    def pick(self, key: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """The character asked for, else the one played last."""
        chars = self.characters()
        return next((c for c in chars if c['key'] == key), chars[0] if chars else None)
