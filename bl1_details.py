"""Per-achievement details for Borderlands GOTY Enhanced, from one character's save.

Mission names and who gives them come from assets/bl1_missions.json, built from the game's own
localization files. Which missions count for a region follows the place they are turned in: that
rule gives the same totals as the per-region counters the game keeps in the save.
"""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from typing import Any, Dict, List

import bl1_save

HERE = os.path.dirname(os.path.abspath(__file__))

# Steam API name -> (mission set in bl1_missions.json, "any" = one of them is enough, note)
MISSION_ACHIEVEMENTS = {
    'Achievement_2': ('made_in_fyrestone', False, 'det_note_bl1'),
    'Achievement_4': ('made_in_new_haven', False, 'det_note_bl1'),
    'Achievement_13': ('artifacts', True, 'det_note_bl1'),
    'Achievement_46': ('claptraps', False, 'det_note_bl1'),
    'Achievement_55': ('brains', False, 'det_note_bl1'),
    'Achievement_69': ('knoxx', False, 'det_note_bl1_knoxx'),
    'Achievement_76': ('tannis_parts', False, 'det_note_bl1'),
}
# "reach level N": N is read from the achievement's own description
LEVEL_ACHIEVEMENTS = {f'Achievement_{n}' for n in (14, 15, 16, 17, 18, 27, 67, 68)}

STATUS = {bl1_save.DONE: 'done', bl1_save.READY: 'ready', bl1_save.ACTIVE: 'active'}


@lru_cache(maxsize=1)
def _missions() -> Dict[str, Dict[str, Dict[str, str]]]:
    with open(os.path.join(HERE, 'assets', 'bl1_missions.json'), encoding='utf-8') as f:
        return json.load(f)


def details(char: Dict[str, Any], achievements: List[Dict[str, Any]], lang: str = 'en',
            level_word: str = 'level') -> Dict[str, Dict[str, Any]]:
    """Same shape as bl2_details.details, plus 'note' (an i18n key)."""
    lang = 'fr' if lang == 'fr' else 'en'
    out: Dict[str, Dict[str, Any]] = {}
    for api, (key, any_one, note) in MISSION_ACHIEVEMENTS.items():
        items = []
        for code, m in _missions()[key].items():
            state = STATUS.get(char['missions'].get(code, 0), 'todo')
            giver = m['giver_' + lang]
            items.append({'label': m[lang], 'state': state,
                          'places': [giver] if giver and state != 'done' else []})
        items.sort(key=lambda i: (i['places'], i['label'].lower()))     # grouped by who gives them
        done = sum(i['state'] == 'done' for i in items)
        out[api] = {'kind': 'missions', 'items': items, 'done': done, 'total': len(items),
                    'any': any_one, 'note': note}
    for a in achievements:
        number = re.search(r'\d+', a['desc']) if a['api'] in LEVEL_ACHIEVEMENTS else None
        if number:
            need, have = int(number.group()), char['level']
            out[a['api']] = {'kind': 'level', 'done': min(have, need), 'total': need, 'any': False,
                             'note': 'det_note_bl1',
                             'items': [{'label': f'{level_word} {have} / {need}', 'places': [],
                                        'state': 'done' if have >= need else 'todo'}]}
    return out
