#!/usr/bin/env python3
"""
Challenge Accepted tracker for Borderlands 2 (Steam achievement).

The achievement needs level 1 of ALL non-level-specific challenges
(the 114 base-game "general" challenges that award Badass Rank) on a
SINGLE character. DLC general challenges (30 more) do NOT count.

Save data is decoded locally with the borderlands2 save library
(https://github.com/loot-midget/borderlands2) -- no game process, no
network, no Steam API. Run it while playing: it polls the .sav and
reports what changed.

Usage:
    bl2_ca.py --list-saves                 # find saves, show character/level
    bl2_ca.py                              # full remaining checklist
    bl2_ca.py --brief                      # one summary line
    bl2_ca.py --watch 20                   # poll while playing, print deltas
    bl2_ca.py --all                        # include already-complete ones
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LIB = os.path.join(HERE, 'loot-midget')
if not os.path.isdir(os.path.join(DEFAULT_LIB, 'borderlands')):
    # self-contained bundle: the borderlands package sits next to this script
    DEFAULT_LIB = HERE
LIB = os.environ.get('BL2_LIB', DEFAULT_LIB)
if LIB not in sys.path:
    sys.path.insert(0, LIB)

from borderlands.bl2 import AppBL2  # noqa: E402
from borderlands.bltps import AppTPS  # noqa: E402
from borderlands.datautil.protobuf import apply_structure, read_protobuf  # noqa: E402

import i18n  # noqa: E402

try:  # official French challenge names/objectives (the game's own text)
    from fr_challenges import FR_CHALLENGES
except ImportError:  # pragma: no cover - French text is optional
    FR_CHALLENGES = {}

TOTAL_REQUIRED = 114
# same threshold the library's --fix-challenge-overflow uses: a stored counter
# above this has wrapped past int32 and the game reads it as negative
OVERFLOW_THRESHOLD = 2_000_000_000
STATE_DIR = os.environ.get('BL2_STATE_DIR', os.path.join(HERE, 'state'))
if os.name == 'nt' and os.environ.get('APPDATA'):
    CONFIG = os.path.join(os.environ['APPDATA'], 'bl2_ca.json')
else:
    CONFIG = os.path.expanduser('~/.config/bl2_ca.json')

# Which of the 114 are HIDDEN in the in-game challenge list until something else
# happens. Source: the "unlock" notes on the fandom wiki's challenge table.
# Validated against the game data: all 25 names resolve to entries in the
# challenge table, and each row's five tier numbers match that entry's `levels`
# exactly (25/25). ('challenge', name, tier) means "hidden until <name> reaches
# that challenge level"; ('area', name) means "hidden until you enter that map".
# 17 are gated by another challenge (15 by its level 1, 2 by its level 5:
# Catch-a-Rocket! after Splish Splash, Shotgun Sniper after Open Wide!) and 8 by
# a map visit. The save file itself does NOT record locked/unlocked.
UNLOCK = {
    '...This Is My Gun': ('challenge', 'This Is My Rifle...', 1),
    'A Squall of Violence': ('challenge', 'Fisticuffs!', 1),
    'Another Bug Hunt': ('area', 'Tundra Express'),
    'Catch-a-Rocket!': ('challenge', 'Splish Splash', 5),
    'Crouching Tiger, Hidden Assault Rifle': ('challenge', 'Aggravated Assault', 1),
    "Crystals are a Girl's Best Friend": ('area', 'The Fridge'),
    'Death, Wind, and Fire': ('challenge', 'Cowering Inferno', 1),
    'Die in the Friendly Skies': ('area', 'The Dust'),
    'Eviscerated': ('challenge', 'Longshot', 1),
    'Green Meanie': ('challenge', 'Acid Trip', 1),
    "I'm Back! Shocked?": ('challenge', 'Say "Watt" Again', 1),
    'No Scope, No Problem': ('challenge', 'Longshot', 1),
    'Pest Control': ('area', 'Frostburn Canyon'),
    'Pistolero': ('challenge', 'Deadeye', 1),
    'Pod Pew Pew': ('area', 'Tundra Express'),
    'Quickdraw': ('challenge', 'The Killer', 1),
    'Shield Basher': ('challenge', 'Splish Splash', 1),
    'Shotgun Sniper': ('challenge', 'Open Wide!', 5),
    'Skags to Riches': ('area', 'Three Horns - Divide'),
    'Sky Rockets in Flight...': ('challenge', 'Gone with the Second Wind', 1),
    'Snipe Hunting': ('challenge', 'Longshot Headshot', 1),
    'Splish Splash': ('challenge', 'Rocket and Roll', 1),
    'Surprise!': ('challenge', 'No Scope, No Problem', 1),
    'Tentacle Obsession': ('area', 'The Highlands - Outwash'),
    "You're One Ugly Mother...": ('area', 'The Highlands - Outwash'),
}

SAVE_GLOBS = [
    # Windows: Documents\My Games\... (expanduser('~') is %USERPROFILE% on Windows)
    '~/Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav',
    # Windows with OneDrive-redirected Documents
    '%USERPROFILE%/OneDrive/Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav',
    '%USERPROFILE%/OneDrive - */Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav',
    # Steam on Linux / Proton
    os.path.expanduser('~/.local/share/Steam/steamapps/compatdata/49520/pfx/drive_c/users/*/'
                       'My Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav'),
    os.path.expanduser('~/.steam/steam/steamapps/compatdata/49520/pfx/drive_c/users/*/'
                       'My Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav'),
    os.path.expanduser('~/snap/steam/common/.local/share/Steam/steamapps/compatdata/49520/pfx/'
                       'drive_c/users/*/My Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav'),
    # Steam installed as a Flatpak (com.valvesoftware.Steam)
    os.path.expanduser('~/.var/app/com.valvesoftware.Steam/data/Steam/steamapps/compatdata/49520/pfx/'
                       'drive_c/users/*/My Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav'),
    # native Linux (Aspyr port, no Proton) — user is Proton, but keep for completeness
    os.path.expanduser('~/.local/share/aspyr-media/borderlands 2/*/SaveData/*/*.sav'),
    # a Windows partition mounted on this box
    '/mnt/windows/Users/*/Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav',
    '/media/*/Users/*/Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav',
    '/run/media/*/*/Users/*/Documents/My Games/Borderlands 2/WillowGame/SaveData/*/*.sav',
    # manual drop boxes
    os.path.expanduser('~/bl2saves/**/*.sav'),
    os.path.expanduser('~/borderlands2_saves/*.sav'),
]

# The Pre-Sequel's "Challenger": level 1 of every challenge with one character (the
# location-specific ones do not count). Some are hidden in the game's list at first.
# Sources: fuzionbyte.com "Challenger trophy guide" (the rocket launcher and shotgun
# chain), the fandom wiki's TPS challenge page (Captain Cutty), trueachievements.com
# (Gunslinger, Magnum Maestro and B.A.M.F. start hidden; what reveals them is not
# documented, so those only carry a note). Names as the save library spells them.
TPS_UNLOCK = {
    'Collateral Damage': ('challenge', 'Get a Rocket up Ya', 1),
    'Hand of God': ('challenge', 'Get a Rocket up Ya', 1),
    'Punker Buster': ('challenge', 'Get a Rocket up Ya', 1),
    'Missile Magnet': ('challenge', 'Collateral Damage', 5),
    'Over Achiever': ('challenge', 'Take It All!', 5),
    'Captain Cutty': ('challenge', 'Martial Marhsal', 1),
    'Gunslinger': ('note',),
    'Magnum Maestro': ('note',),
    'The One That Says B.A.M.F.': ('note',),
}


def _tps_glob(pattern: str) -> str:
    return (pattern.replace('/compatdata/49520/', '/compatdata/261640/')
            .replace('My Games/Borderlands 2/', 'My Games/BorderlandsPreSequel/')
            .replace('aspyr-media/borderlands 2/', 'aspyr-media/borderlands the pre-sequel/')
            .replace('~/bl2saves/', '~/tpssaves/').replace('~/borderlands2_saves/', '~/tps_saves/'))


# Everything that differs between the two games with a "complete every challenge" achievement.
GAMES = {
    'bl2': {'app': AppBL2, 'unlock': UNLOCK, 'appid': 49520, 'folder': 'Borderlands 2',
            'achievement': 'Challenge Accepted', 'globs': SAVE_GLOBS,
            'counts': lambda ch: ch.category.bl2_is_in_challenge_accepted},
    'tps': {'app': AppTPS, 'unlock': TPS_UNLOCK, 'appid': 261640, 'folder': 'BorderlandsPreSequel',
            'achievement': 'Challenger', 'globs': [_tps_glob(p) for p in SAVE_GLOBS],
            'counts': lambda ch: True},
}


# --------------------------------------------------------------------------
# save reading
# --------------------------------------------------------------------------

class SaveError(Exception):
    pass


def _load_player(path: str, game: str = 'bl2') -> Dict[str, Any]:
    """Decode a .sav into the structured player dict."""
    app = GAMES[game]['app'](['-q', path])
    raw = app._read_input_file()
    if isinstance(raw, str):
        raise SaveError('expected binary save data')
    return app, apply_structure(read_protobuf(app.unwrap_player_data(raw)), app.save_structure)


def analyze(path: str, game: str = 'bl2') -> Dict[str, Any]:
    """Return {meta, required, missing, done, absent} for one save file of BL2 or TPS."""
    info = GAMES[game]
    app, data = _load_player(path, game)
    table = app.challenges  # id -> Challenge (all non-level-specific ones)
    french = FR_CHALLENGES if game == 'bl2' else {}

    stats = data.get('stats')
    if not isinstance(stats, dict) or not isinstance(stats.get('challenges'), list):
        raise SaveError('no stats->challenges in this save')

    seen: Dict[int, Dict[str, Any]] = {}
    for entry in stats['challenges']:
        if '_name' in entry:
            seen[entry['id']] = entry

    required: List[Dict[str, Any]] = []
    for cid, ch in table.items():
        if not info['counts'](ch):
            continue  # BL2: DLC general challenge -- not part of the achievement
        entry = seen.get(cid)
        item = {
            'id': cid,
            'name': ch.name,
            'category': ch.category.name,
            'objective': (ch.description or '').strip(),
            'name_fr': (french.get(ch.id_text) or (None, None))[0],
            'objective_fr': (french.get(ch.id_text) or (None, None))[1],
            'target': ch.levels[0],
            'levels': list(ch.levels),
            'in_save': entry is not None,
            'value': None,
            'raw_value': None,
            'previous_value': None,
        }
        if entry is not None:
            raw_total = int(entry['total_value'])
            prev = int(entry.get('previous_value', 0))
            # after an in-game challenge reset the counters restart while
            # total_value keeps accumulating -- subtract the pre-reset value
            item['raw_value'] = raw_total
            item['previous_value'] = prev
            item['value'] = raw_total - prev
            # the library's own fix rule: >= 2e9 means the counter wrapped and
            # the game reads it as negative, which can block the achievement
            item['overflow'] = raw_total >= OVERFLOW_THRESHOLD
        required.append(item)

    required.sort(key=lambda x: (x['category'].lower(), x['name'].lower()))

    # --- unlock chain -----------------------------------------------------
    # 25 of the 114 are hidden in the in-game list until another challenge
    # reaches a tier (or until you visit a map). The save does NOT record
    # locked/unlocked (all 144 entries are pre-populated on a fresh character),
    # so the prerequisite is modelled here from the wiki's unlock notes and
    # evaluated against the blocker's live counter.
    by_name = {c['name']: c for c in required}
    for c in required:
        cond = info['unlock'].get(c['name'])
        c['unlock'] = None
        c['unlock_text'] = None
        c['blocked'] = False
        c['blocker_note'] = None
        c['blocker_progress'] = None
        c['hint'] = None
        if not cond:
            continue
        if cond[0] == 'note':
            # hidden at first in the game, but nobody documented what reveals it
            c['hint'] = i18n.t('hidden_unknown')
            continue
        if cond[0] == 'challenge':
            pre = by_name.get(cond[1])
            if pre is None:
                continue
            need = pre['levels'][cond[2] - 1]
            have = pre['value'] if pre['value'] is not None else 0
            pname = (pre.get('name_fr') or pre['name']) if i18n.LANG == 'fr' else pre['name']
            c['unlock'] = f"needs {pname} level {cond[2]} (= {need})"
            c['blocker_progress'] = f"{pname} {have}/{need}"
            c['blocker_name'] = pname
            c['blocker_category'] = _dcat(pre)
            c['blocker_level'] = cond[2]
            c['blocker_need'] = need
            c['blocker_have'] = have
            c['blocker_objective'] = _dobj(pre)
            c['unlock_text'] = i18n.t('need_challenge', name=pname, category=_dcat(pre),
                                      level=cond[2], need=need, have=have)
            if have < need:
                c['blocked'] = True
                c['blocker_note'] = c['unlock']
            else:
                c['blocker_note'] = i18n.t('unlocked_by', name=pname, have=have, need=need)
        else:
            c['unlock'] = f"unlocks on entering {cond[1]}"
            c['unlock_text'] = i18n.t('need_area', area=cond[1])
            # cannot be verified from the save; only worth flagging while untouched
            c['blocker_progress'] = cond[1]

    # BL2 keeps the maps whose named locations are all discovered (World Traveler & co.)
    explored = [x.decode('utf-8', 'replace') if isinstance(x, bytes) else str(x)
                for x in (data.get('explored_areas') or [])] if game == 'bl2' else []
    # missions, best state over every playthrough: 4 done > 3/2 ready to turn in > 1 active > 5 failed
    rank = {4: 5, 3: 4, 2: 3, 1: 2, 5: 1, 0: 0}
    missions: Dict[str, int] = {}
    for pt in (data.get('missions') or []) if game == 'bl2' else []:
        for m in pt.get('data') or []:
            raw = m.get('name')
            code = (raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else str(raw)).split('.')[-1].lower()
            status = int(m.get('status') or 0)
            if rank.get(status, 0) > rank.get(missions.get(code, 0), 0) or code not in missions:
                missions[code] = status

    overflow = [c for c in required if c.get('overflow')]
    absent = [c for c in required if not c['in_save']]

    # A challenge whose unlock condition is not met is NOT listed in the game yet, so
    # it cannot count for the achievement -- even when its counter already passed the
    # target. Such a challenge is therefore never "done": it is still to finish, with
    # the blocker tier as the actual thing to grind.
    needs_unlock = [c for c in required if c.get('blocked') and c['in_save']]
    locked_done = [c for c in needs_unlock if c['value'] is not None and c['value'] >= c['target']]
    done = [c for c in required if c['in_save'] and not c.get('overflow')
            and c['value'] >= c['target'] and not c.get('blocked')]
    missing = [c for c in required if c['in_save'] and not c.get('overflow')
               and (c['value'] < c['target'] or c.get('blocked'))]
    # closest to complete first, then alphabetical
    missing.sort(key=lambda x: (-(x['value'] / x['target']), x['category'].lower(), x['name'].lower()))
    blocked = needs_unlock
    area_hidden = [c for c in missing if not c['blocked'] and c['unlock'] and c['unlock'].startswith('unlocks')
                   and c['value'] == 0]

    appearance = data.get('appearance') or {}
    meta = {
        'game': game,
        'achievement': info['achievement'],
        'file': os.path.abspath(path),
        'slot': data.get('save_game_id'),
        'character': _txt(appearance.get('name')),
        'class': _txt(data.get('class')),
        'level': _txt(data.get('level')),
        'playthroughs': data.get('playthroughs_completed'),
        'written': _mtime_iso(path),
        'seen_challenges': len(seen),
        'resets_detected': len([c for c in required if (c['previous_value'] or 0) > 0]),
    }
    return {
        'meta': meta,
        'required_count': len(required),
        'station': _txt(data.get('last_fast_travel') or ''),    # last station or map exit used
        'done': done,
        'missing': missing,
        'absent': absent,
        'overflow': overflow,
        'blocked': blocked,
        'area_hidden': area_hidden,
        'needs_unlock': needs_unlock,
        'locked_done': locked_done,
        'explored': explored,
        'missions': missions,
    }


def _txt(value: Any) -> str:
    """Save fields come back as bytes; render them readably."""
    if isinstance(value, bytes):
        try:
            return value.decode('utf-8', 'replace')
        except Exception:  # noqa: BLE001
            return repr(value)
    return str(value)


def _mtime_iso(path: str) -> str:
    try:
        return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(path)))
    except OSError:
        return '?'


def _safe_mtime(path: str) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


def _is_steamid(name: str) -> bool:
    """Steam account folders under SaveData are the 17-digit SteamID64."""
    return len(name) == 17 and name.isdigit() and name.startswith('7656')


def _windows_documents() -> Optional[str]:
    """The real Documents folder on Windows, wherever the user moved it."""
    if os.name != 'nt':
        return None
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0:   # 5 = CSIDL_PERSONAL
            return buf.value or None
    except (OSError, AttributeError):
        pass
    return None


def find_saves(game: str = 'bl2') -> List[str]:
    """All detected saves, most recently written first (that is the one being played)."""
    found: List[str] = []
    docs = _windows_documents()
    if docs:
        found.extend(glob.glob(os.path.join(glob.escape(docs), 'My Games', GAMES[game]['folder'],
                                            'WillowGame', 'SaveData', '*', '*.sav')))
    # Proton keeps the game's Windows prefix in the library the game is installed in, which
    # can be on another drive; the prefix's folder is "My Documents" or "Documents", "My Games"
    # or "My games" depending on the Proton version.
    try:
        import steam_achievements
        libraries = steam_achievements.library_folders()
    except Exception:  # noqa: BLE001 - discovery is best effort
        libraries = []
    for lib in libraries:
        found.extend(glob.glob(os.path.join(
            glob.escape(lib), 'steamapps', 'compatdata', str(GAMES[game]['appid']), 'pfx', 'drive_c',
            'users', '*', '*Documents', 'My [Gg]ames', GAMES[game]['folder'], 'WillowGame', 'SaveData',
            '*', '*.sav')))
    for pattern in GAMES[game]['globs']:
        found.extend(glob.glob(os.path.expandvars(os.path.expanduser(pattern)), recursive=True))
    return sorted({os.path.normpath(p) for p in found}, key=_safe_mtime, reverse=True)


def resolve_save(explicit: Optional[str]) -> str:
    if explicit:
        return os.path.normpath(os.path.expanduser(explicit))
    if os.environ.get('BL2_SAVE'):
        return os.path.normpath(os.environ['BL2_SAVE'])
    if os.path.exists(CONFIG):
        try:
            with open(CONFIG, encoding='utf-8') as fh:
                cfg = json.load(fh)
            if cfg.get('save'):
                return os.path.normpath(os.path.expanduser(cfg['save']))
        except (OSError, ValueError):
            pass
    saves = find_saves()
    if len(saves) == 1:
        return saves[0]
    if not saves:
        raise SaveError(
            'no Borderlands 2 save found. Point me at one:\n'
            '    bl2_ca.py --save "/path/to/save0001.sav"\n'
            '  or save the path once:  echo \'{"save": "..."}\' > ~/.config/bl2_ca.json'
        )
    print(f"{i18n.t('write_last')}\n  {saves[0]}\n  " +
          i18n.t('others_found', n=len(saves) - 1), file=sys.stderr)
    return saves[0]


# --------------------------------------------------------------------------
# reporting
# --------------------------------------------------------------------------

def bar(done: int, total: int, width: int = 28) -> str:
    filled = int(round(width * done / total)) if total else 0
    return '[' + '#' * filled + '.' * (width - filled) + ']'


def _dn(c: Dict[str, Any]) -> str:
    """Display name: the game's French name when running in French."""
    return (c.get('name_fr') or c['name']) if i18n.LANG == 'fr' else c['name']


def _dobj(c: Dict[str, Any]) -> str:
    """Display objective ("what to do"), French when available."""
    if i18n.LANG == 'fr':
        return (c.get('objective_fr') or c.get('objective') or '').strip()
    return (c.get('objective') or '').strip()


def _dcat(c: Dict[str, Any]) -> str:
    return i18n.category(c['category'])


def _clip(text: str, width: int) -> str:
    """Trim to a width, cutting at a word boundary so it reads properly."""
    if width <= 0 or len(text) <= width:
        return text
    cut = text[:width - 1]
    half = len(cut) // 2
    if ' ' in cut[half:]:
        cut = cut[:half + cut[half:].rindex(' ')]
    return cut.rstrip(' ,;:-') + '.'


def _print_hidden(blocked: List[Dict[str, Any]], area_hidden: List[Dict[str, Any]]) -> None:
    if not blocked and not area_hidden:
        print('    ' + i18n.t('hidden_none'))
        return
    for c in sorted(blocked + area_hidden, key=lambda x: (x['unlock_text'] or '', x['name'])):
        print(f"    {_dn(c):<36} [{_dcat(c):<17}] {c['unlock_text']}")
    if area_hidden:
        print('    ' + i18n.t('hidden_map_hint'))


def report(state: Dict[str, Any], show_all: bool = False, brief: bool = False,
           by_category: bool = False, blockers_only: bool = False,
           objective_width: int = 52) -> None:
    meta = state['meta']
    total = state['required_count']
    done = state['done']
    missing = state['missing']
    absent = state['absent']
    blocked = state.get('blocked') or []
    area_hidden = state.get('area_hidden') or []

    if blockers_only:
        print(f"{i18n.t('hidden_title')} - {len(blocked) + len(area_hidden)} / {len(missing)}")
        _print_hidden(blocked, area_hidden)
        return

    if brief:
        extra = i18n.t('counter_overflowed', n=len(state['overflow'])) if state.get('overflow') else ''
        if state.get('needs_unlock'):
            extra += i18n.t('unlock_short', n=len(state['needs_unlock']))
        print(f"{i18n.t('title')}: {len(done)}/{total} {i18n.t('done_word')}, "
              f"{len(missing)} {i18n.t('left', n='').strip()}{extra} "
              f"({meta['character']} {i18n.t('level_word')} {meta['level']}, "
              f"{i18n.t('save_written')} {meta['written']})")
        return

    print(i18n.t('title') + ' - Borderlands 2')
    print(f"{i18n.t('save'):<11}: {meta['file']}")
    print(f"{i18n.t('character'):<11}: {meta['character']} ({i18n.t('level_word')} {meta['level']}, "
          f"{meta['class']}) {i18n.t('slot_word')} {meta['slot']} | "
          f"{i18n.t('written_word')} {meta['written']}")
    print(f"{i18n.t('required'):<11}: " + i18n.t('required_note', n=total))
    print(f"{i18n.t('progress_label'):<11}: {len(done)}/{total} {bar(len(done), total)}  "
          f"{i18n.t('left', n=len(missing))}")
    if state.get('locked_done'):
        print(f"{i18n.t('unlock_label'):<11}: " + i18n.t('locked_done_line',
                                                        n=len(state['locked_done'])))
    if meta['resets_detected']:
        print(f"{i18n.t('note_resets'):<11}: " + i18n.t('resets_text', n=meta['resets_detected']))
    if state.get('overflow'):
        print()
        print(i18n.t('warn_wrapped_title', n=len(state['overflow'])))
        for c in state['overflow']:
            print(f"    {_dcat(c)}: {_dn(c)} = {c['raw_value']:,}")
        print('    ' + i18n.t('repair'))
        fix_tool = os.path.join(LIB, 'bl2_save_edit.py')
        if os.name == 'nt':
            print(f'      copy "{meta["file"]}" "{meta["file"]}.bak"')
            print(f'      py -3 "{fix_tool}" --fix-challenge-overflow "{meta["file"]}" '
                  f'"{meta["file"]}.fixed"')
            print(f'      move /y "{meta["file"]}.fixed" "{meta["file"]}"')
        else:
            print(f'      cp {meta["file"]} {meta["file"]}.bak')
            print(f'      python3 {fix_tool} --fix-challenge-overflow '
                  f'{meta["file"]} {meta["file"]}.fixed && mv {meta["file"]}.fixed {meta["file"]}')
    print()

    if state.get('needs_unlock'):
        print(i18n.t('unlock_title', n=len(state['needs_unlock'])))
        for c in sorted(state['needs_unlock'], key=lambda x: x['name']):
            print(f"    {_dn(c):<34} {c['unlock_text']}")
            if c['value'] is not None and c['value'] >= c['target']:
                print('       -> ' + i18n.t('unlock_ready', value=c['value'], target=c['target'],
                                            pct=100.0 * c['value'] / c['target']))
            else:
                print('       -> ' + i18n.t('unlock_then', value=c['value'], target=c['target']))
        if area_hidden:
            print('    ' + i18n.t('hidden_map_hint'))
        print()

    if area_hidden:   # challenge-type blockers are already listed above, do not repeat them
        print(f"{i18n.t('hidden_title')} ({len(area_hidden)}) - " + i18n.t('hidden_explain'))
        _print_hidden([], area_hidden)
        print()

    if missing:
        print(i18n.t('left_title', n=len(missing)))
        if by_category:
            last_cat = None
            for c in sorted(missing, key=lambda x: (_dcat(x).lower(), _dn(x).lower())):
                if _dcat(c) != last_cat:
                    print(f"  {_dcat(c)}")
                    last_cat = _dcat(c)
                pct = 100.0 * c['value'] / c['target']
                mark = ' [hidden]' if c.get('blocked') else ''
                print(f"    {_dn(c):<34} {c['value']:>7}/{c['target']:<7} {pct:5.1f}%  "
                      f"{_clip(_dobj(c), objective_width)}{mark}")
        else:
            width = min(34, max(len(_dn(c)) for c in missing))
            for c in missing:
                pct = 100.0 * c['value'] / c['target']
                mark = ''
                if c.get('blocked'):
                    mark = i18n.t('hidden_mark', blocker=c['blocker_progress'])
                elif c.get('unlock') and c['unlock'].startswith('unlocks') and c['value'] == 0:
                    mark = i18n.t('area_mark', area=c['blocker_progress'])
                obj = _clip(_dobj(c), objective_width)
                print(f"  {c['value']:>6}/{c['target']:<6} {pct:5.1f}%  "
                      f"{_dn(c):<{width}}  [{_dcat(c)}]  {obj}{mark}")
        print()

    if absent:
        print(i18n.t('absent_title', n=len(absent)))
        for c in absent:
            print(f"    {_dcat(c)}: {_dn(c)} ({c['target']})")
        print()

    if show_all:
        print(i18n.t('done_title', n=len(done)))
        for c in done:
            print(f"    {_dcat(c)}: {_dn(c)}")

    if not missing and not absent and not state.get('overflow'):
        print(i18n.t('all_done'))


def delta_report(state: Dict[str, Any], previous: Optional[Dict[str, Any]]) -> List[str]:
    """Human lines for what changed since the stored snapshot."""
    lines: List[str] = []
    if not previous:
        return lines
    prev_map = {c['id']: c for c in previous.get('missing', []) + previous.get('done', [])
                + previous.get('overflow', [])}
    now_map = {c['id']: c for c in state['missing'] + state['done'] + state.get('overflow', [])}
    for cid, cur in now_map.items():
        old = prev_map.get(cid)
        if old is None:
            lines.append('  ' + i18n.t('d_started', category=_dcat(cur), name=_dn(cur),
                                       value=cur['value'], target=cur['target']))
            continue
        if cur.get('overflow') and not old.get('overflow'):
            lines.append('  ' + i18n.t('d_overflow', category=_dcat(cur), name=_dn(cur),
                                       value=cur['raw_value']))
            continue
        if old.get('blocked') and not cur.get('blocked') and not old.get('overflow'):
            lines.append('  ' + i18n.t('d_unlocked', category=_dcat(cur), name=_dn(cur),
                                       note=cur.get('blocker_note') or ''))
            continue
        if old.get('value') != cur['value']:
            was_done = old.get('value') is not None and old['value'] >= old['target']
            now_done = cur['value'] >= cur['target']
            if now_done and not was_done:
                lines.append('  ' + i18n.t('d_done', category=_dcat(cur), name=_dn(cur),
                                           value=cur['value'], target=cur['target']))
            elif not was_done:
                gain = cur['value'] - (old.get('value') or 0)
                lines.append('  ' + i18n.t('d_gain', gain=gain, category=_dcat(cur), name=_dn(cur),
                                           value=cur['value'], target=cur['target']))
    prev_done = len(previous.get('done', []))
    now_done = len(state['done'])
    if now_done != prev_done:
        lines.append('  ' + i18n.t('d_progress', old=prev_done, new=now_done,
                                   total=state['required_count']))
    return lines


def snapshot_path(save: str, game: str = 'bl2') -> str:
    stem = os.path.splitext(os.path.basename(save))[0]
    return os.path.join(STATE_DIR, f'{stem}.json' if game == 'bl2' else f'{game}-{stem}.json')


def load_snapshot(save: str, game: str = 'bl2') -> Optional[Dict[str, Any]]:
    path = snapshot_path(save, game)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def save_snapshot(save: str, state: Dict[str, Any]) -> None:
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(snapshot_path(save, state.get('meta', {}).get('game', 'bl2')), 'w', encoding='utf-8') as fh:
        json.dump(state, fh, indent=1)


# --------------------------------------------------------------------------
# entry points
# --------------------------------------------------------------------------

def cmd_list_saves() -> int:
    saves = find_saves()
    if not saves:
        print(i18n.t('list_none'))
        print(i18n.t('looking_for'))
        for g in SAVE_GLOBS:
            print('  ' + g)
        return 1
    print(i18n.t('n_saves', n=len(saves)))
    for i, path in enumerate(saves):
        try:
            state = analyze(path)
            m = state['meta']
            folder = os.path.basename(os.path.dirname(path))
            kind = i18n.t('steam_account') if _is_steamid(folder) else i18n.t('other_profile')
            rank = i18n.t('most_recent') if i == 0 else ' ' * len(i18n.t('most_recent'))
            print(f"{rank} {path}")
            print(f"{' ' * len(rank)} {m['character']} | {i18n.t('level_word')} {m['level']} | "
                  f"{i18n.t('slot_word')} {m['slot']} | {len(state['done'])}/{state['required_count']} "
                  f"{i18n.t('done_word')} | {i18n.t('written_word')} {m['written']} | {kind}")
        except Exception as exc:  # noqa: BLE001
            print(f'{path}\n    {exc}')
    print('\n' + i18n.t('pin_hint'))
    return 0


def watcher(save: str, interval: int, show_all: bool) -> int:
    last_mtime = None
    while True:
        try:
            mtime = os.path.getmtime(save)
        except OSError:
            mtime = None
        if mtime is not None and mtime != last_mtime:
            last_mtime = mtime
            try:
                state = analyze(save)
            except Exception as exc:  # noqa: BLE001 - game may be mid-write
                print(f'[{time.strftime("%H:%M:%S")}] ' + i18n.t('save_busy', err=str(exc)))
                time.sleep(interval)
                continue
            previous = load_snapshot(save)
            lines = delta_report(state, previous)
            stamp = time.strftime('%H:%M:%S')
            if lines:
                print(f"--- {stamp} {i18n.t('save_changed')} ---")
                for line in lines:
                    print(line)
                extra = ''
                if state['absent']:
                    extra += i18n.t('untracked', n=len(state['absent']))
                if state.get('overflow'):
                    extra += i18n.t('counter_overflowed', n=len(state['overflow']))
                print('  ' + i18n.t('remaining', n=len(state['missing'])) + extra)
            else:
                print(f"[{stamp}] " + i18n.t('no_change', done=len(state['done']),
                                            total=state['required_count']))
            save_snapshot(save, state)
            if not state['missing'] and not state['absent'] and not state.get('overflow'):
                print(i18n.t('all_done'))
                return 0
        time.sleep(interval)


def selftest() -> int:
    """Exercise the comparison/delta logic without a save file."""
    i18n.set_lang('en')  # the wording asserted below is the English one
    _en, _fr = set(i18n.T['en']), set(i18n.T['fr'])
    assert _en == _fr, 'i18n key mismatch fr/en: ' + ', '.join(sorted(_en ^ _fr))
    fake_prev = {
        'required_count': TOTAL_REQUIRED,
        'missing': [{'id': 1, 'name': 'A', 'category': 'Enemies', 'target': 10, 'value': 4},
                    {'id': 2, 'name': 'B', 'category': 'Loot', 'target': 5, 'value': 2}],
        'done': [{'id': 3, 'name': 'C', 'category': 'Melee', 'target': 3, 'value': 3}],
    }
    fake_now = {
        'required_count': TOTAL_REQUIRED,
        'missing': [{'id': 2, 'name': 'B', 'category': 'Loot', 'target': 5, 'value': 4},
                    {'id': 4, 'name': 'D', 'category': 'Shields', 'target': 7, 'value': 0}],
        'done': [{'id': 1, 'name': 'A', 'category': 'Enemies', 'target': 10, 'value': 10},
                 {'id': 3, 'name': 'C', 'category': 'Melee', 'target': 3, 'value': 3}],
    }
    lines = delta_report(fake_now, fake_prev)
    assert any('DONE' in l and 'A' in l for l in lines), lines
    assert any('+2' in l and 'B' in l for l in lines), lines
    assert any('started tracking' in l and 'D' in l for l in lines), lines
    assert any('1/114 -> 2/114' in l for l in lines), lines
    assert bar(57, TOTAL_REQUIRED).count('#') == 14
    table = __import__('borderlands.bl2_data', fromlist=['x']).create_bl2_challenges()
    req = [c for c in table.values() if c.category.bl2_is_in_challenge_accepted]
    assert len(req) == TOTAL_REQUIRED, len(req)
    names = {c.name for c in table.values()}
    assert len(UNLOCK) == 25, len(UNLOCK)
    assert not [n for n in UNLOCK if n not in names], [n for n in UNLOCK if n not in names]
    for dependent, cond in UNLOCK.items():
        if cond[0] == 'challenge':
            assert cond[1] in names, (dependent, cond)
            assert 1 <= cond[2] <= 5, (dependent, cond)
    assert len([c for c in UNLOCK.values() if c[0] == 'challenge' and c[2] == 5]) == 2
    # a still-locked challenge must never be reported as done: it is invisible in the
    # game, so it cannot count for the achievement until its blocker reaches the tier
    for fx in ('testdata/fixture_save0005.sav', 'testdata/fixture_save3562.sav',
               'testdata/fixture_save0001.sav', 'testdata/fixture_save001A.sav'):
        if not os.path.exists(fx):
            continue
        st = analyze(fx)
        blocked_ids = {c['id'] for c in st['blocked']}
        done_ids = {c['id'] for c in st['done']}
        missing_ids = {c['id'] for c in st['missing']}
        assert not (blocked_ids & done_ids), f'{fx}: locked challenge counted as done'
        assert blocked_ids <= missing_ids, f'{fx}: locked challenge must count as remaining'
        assert {c['id'] for c in st['needs_unlock']} == blocked_ids, fx
        assert all(c['unlock_text'] for c in st['needs_unlock']), f'{fx}: unlock text missing'
    i18n.set_lang('fr')  # leave the tool on its default language
    print(f'selftest OK - {len(req)} required challenges, delta logic sane, '
          f'unlock map sane ({len(UNLOCK)} gated, 2 behind level 5)')
    for line in lines:
        print('   ' + line.strip())
    return 0


def main() -> int:
    try:  # keep non-ASCII character names from crashing a cp1252 console/redirect
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001 - Python < 3.7
        pass

    ap = argparse.ArgumentParser(description='Borderlands 2 "Challenge Accepted" tracker')
    ap.add_argument('--save', help='path to the .sav file (default: auto-detect / config)')
    ap.add_argument('--lang', choices=['fr', 'en'], help='UI/challenge language (default: fr)')
    ap.add_argument('--list-saves', action='store_true', help='list detected saves and progress')
    ap.add_argument('--watch', nargs='?', type=int, const=20, default=None, metavar='SECONDS',
                    help='poll the save while playing and report what changed')
    ap.add_argument('--brief', action='store_true', help='one summary line')
    ap.add_argument('--by-category', action='store_true', help='group the remaining list by category')
    ap.add_argument('--blockers', action='store_true',
                    help='show only the challenges still hidden behind another challenge or a map visit')
    ap.add_argument('--all', action='store_true', help='also list completed challenges')
    ap.add_argument('--no-snapshot', action='store_true', help='do not write/compare a snapshot')
    ap.add_argument('--json', help='write the full state to this JSON file')
    ap.add_argument('--selftest', action='store_true', help='self-check without a save file')
    args = ap.parse_args()

    lang = args.lang
    if not lang:
        try:
            with open(CONFIG, encoding='utf-8') as fh:
                lang = json.load(fh).get('lang')
        except (OSError, ValueError):
            lang = None
    i18n.set_lang(lang)

    if args.selftest:
        return selftest()
    if args.list_saves:
        return cmd_list_saves()

    try:
        save = resolve_save(args.save)
    except SaveError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if not os.path.exists(save):
        print(f'save not found: {save}', file=sys.stderr)
        return 2

    if args.watch is not None:
        print(i18n.t('watching', save=save, n=args.watch))
        return watcher(save, args.watch, args.all)

    try:
        state = analyze(save)
    except Exception as exc:  # noqa: BLE001
        print(f'could not read {save}: {exc}', file=sys.stderr)
        return 3

    previous = None if args.no_snapshot else load_snapshot(save)
    report(state, show_all=args.all, brief=args.brief, by_category=args.by_category,
           blockers_only=args.blockers)
    if previous and not args.brief:
        lines = delta_report(state, previous)
        if lines:
            print('SINCE LAST CHECK:')
            for line in lines:
                print(line)
    if not args.no_snapshot:
        save_snapshot(save, state)
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as fh:
            json.dump(state, fh, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
