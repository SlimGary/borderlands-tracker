"""Per-achievement details for Borderlands 2: what the save says is done and what is left.

Each entry is keyed by the Steam API name of the achievement and lists its parts:
maps for the explorer achievements, missions for Did It All and the DLC mission
achievements, challenges for Challenge Accepted.

Mission lists and names come from assets/bl2_missions.json, built from the game's own
localization files (French names as the game shows them; English names written by hand).
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any, Dict, List, Optional

import bl2_places

HERE = os.path.dirname(os.path.abspath(__file__))

# Steam API name -> (mission set in bl2_missions.json, "any" = one of them is enough)
MISSION_ACHIEVEMENTS = {
    'Achievement_19': ('five_rounds', True),     # Went Five Rounds
    'Achievement_49': ('did_it_all', False),     # Did It All
    'Achievement_53': ('completionist', False),  # Completionist (Captain Scarlett)
    'Achievement_54': ('explosive', False),      # Explosive (Mr. Torgue)
    'Achievement_55': ('motorhead', False),      # Motorhead (Mr. Torgue)
    'Achievement_58': ('done_that', False),      # Done That (Hammerlock)
    'Achievement_66': ('murderlin', False),      # Dang Girl... (Tiny Tina)
    'Achievement_69': ('raid', False),           # Make it Raaaaid (Tiny Tina)
}
CHALLENGE_ACCEPTED = 'Achievement_17'

# mission status in the save -> state shown
STATUS = {4: 'done', 3: 'ready', 2: 'ready', 1: 'active', 5: 'failed'}


@lru_cache(maxsize=1)
def _missions() -> Dict[str, Dict[str, Dict[str, str]]]:
    with open(os.path.join(HERE, 'assets', 'bl2_missions.json'), encoding='utf-8') as f:
        return json.load(f)


def _name(entry: Dict[str, str], lang: str) -> str:
    return entry.get(lang) or entry.get('en') or entry.get('fr') or '?'


def details(state: Optional[Dict[str, Any]], lang: str = 'en') -> Dict[str, Dict[str, Any]]:
    """API name -> {'kind', 'items': [{'label', 'state', 'places'}], 'done', 'total', 'any'}."""
    if not state:
        return {}
    out: Dict[str, Dict[str, Any]] = {}

    # explorer achievements: whole maps, plus the named locations of each map still missing
    if 'explored' in state:
        for a in bl2_places.progress(state['explored']):
            if not a['api']:
                continue
            items = [{'label': m['name'], 'state': 'done' if m['done'] else 'todo',
                      'places': [] if m['done'] else m['places']} for m in a['maps']]
            out[a['api']] = {'kind': 'maps', 'items': items, 'done': a['done'], 'total': a['total'], 'any': False}

    # missions
    seen = state.get('missions')
    if seen is not None:
        sets = _missions()
        for api, (key, any_one) in MISSION_ACHIEVEMENTS.items():
            items = []
            for code, entry in sets.get(key, {}).items():
                items.append({'label': _name(entry, lang), 'state': STATUS.get(seen.get(code, 0), 'todo'),
                              'places': []})
            items.sort(key=lambda i: i['label'].replace('\xa0', ' ').lower())
            done = sum(i['state'] == 'done' for i in items)
            out[api] = {'kind': 'missions', 'items': items, 'done': done, 'total': len(items), 'any': any_one}

    # Challenge Accepted: the general challenges at level 1
    if 'done' in state and 'required_count' in state:
        fr = lang == 'fr'

        def label(c: Dict[str, Any]) -> str:
            return (c.get('name_fr') if fr else None) or c.get('name') or '?'
        items = [{'label': label(c), 'state': 'todo', 'places': []} for c in state.get('missing', [])]
        items += [{'label': label(c), 'state': 'done', 'places': []} for c in state['done']]
        out[CHALLENGE_ACCEPTED] = {'kind': 'challenges', 'items': items, 'done': len(state['done']),
                                   'total': state['required_count'], 'any': False}
    return out


def sorted_items(d: Dict[str, Any]) -> List[Dict[str, Any]]:
    """What is left first (failed, active, ready, then not started), then what is done."""
    order = {'failed': 0, 'ready': 1, 'active': 2, 'todo': 3, 'done': 4}
    return sorted(d['items'], key=lambda i: order.get(i['state'], 3))
