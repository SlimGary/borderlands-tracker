"""In-game challenges of the other Borderlands games, read from their saves (read only).

Borderlands 1 (GOTY and GOTY Enhanced)
    The WSG save carries a challenge block: one record per challenge id (byte) with its
    counter. assets/bl1_challenges.json names the 29 recorded challenges and their four
    tiers each (threshold + tier name).

Borderlands 3 / Tiny Tina's Wonderlands
    The protobuf payload inside the GVAS save (decoded by zone_now.ue4_player) keeps the
    game's challenge table in field 28: ChallengeSaveGameData records with
    completed_count (1), is_active (2), currently_completed (3), completed_progress_level (4),
    progress_counter (5), stat_instance_state (6: {current_stat_value, challenge_stat_path})
    and challenge_class_path (7). Tiered challenges live under WeaponChallenges/, Enemy/,
    Manufacturer/, Missions/...; collectibles under GoldenDice/, Scrolls/, LostPage/,
    CrewChallenges/, EchoLogs, RedChests, FastTravel, EridianWriting... The older saves
    on other drives (Documents folders left behind by an old profile) are searched too.

Borderlands 4
    The save decrypts to YAML (zone_now.bl4_text). stats.openworld.activities /
    .collectibles are done-checklists; stats.challenge holds named counters (kills, weapon,
    manufacturer, ...); stats.achievements holds achievement counters.

The challenge *names* are derived from the asset identifiers: for BL3/Wonderlands/BL4 the
games' localized strings live inside their .pak archives, which the tracker does not unpack.
"""

from __future__ import annotations

import glob
import json
import os
import re
import string
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import bl1_save
import i18n
import steam_achievements
import zone_now
from html import escape as _h


HERE = os.path.dirname(os.path.abspath(__file__))
GAMES = ('bl1e', 'bl1', 'bl3', 'ttw', 'bl4')

# --------------------------------------------------------------------------
# labels
# --------------------------------------------------------------------------

_WORDS_FR: Dict[str, str] = {
    # categories (BL3 / Wonderlands)
    'WeaponChallenges': 'Armes', 'Enemy': 'Ennemis', 'Enemies': 'Ennemis', 'Manufacturer': 'Fabricants',
    'CrewChallenges': 'Défis d’équipage', 'Missions': 'Missions', 'Discovery': 'Découverte',
    'System': 'Système', 'Account': 'Compte', 'Character': 'Personnages',
    'FastTravel': 'Voyage rapide', 'RedChests': 'Coffres rouges', 'EchoLog_NonMission': 'Journaux ECHO',
    'EchoLogs': 'Journaux ECHO', 'EchoLog': 'Journaux ECHO', 'EridianWriting': 'Écritures éridiennes',
    'EridianCrystal': 'Cristaux éridiens', 'GoldenDice': 'Dés dorés', 'Scrolls': 'Parchemins',
    'LostPage': 'Pages perdues', 'LostMarble': 'Billes perdues', 'SecretSymbols': 'Symboles secrets',
    'Shrines': 'Sanctuaires', 'ShrinePieces': 'Fragments de sanctuaire',
    'ShrinePieceLocations': 'Fragments de sanctuaire', 'Loot': 'Butin',
    'WeaponAndCombat': 'Armes et combat', 'OverworldShortcuts': 'Raccourcis',
    'Overworld': 'Grand monde', 'Salvage': 'Recyclage', 'Plot': 'Histoire', 'Side': 'Secondaires',
    'Unique': 'Uniques', 'RareSpawn': 'Apparitions rares', 'Divers': 'Divers',
    'Collection': 'Collection', 'Treasure': 'Trésors', 'Shrine': 'Sanctuaire',
    'Collectibles': 'Collectibles', 'Activities': 'Activités',
    # weapons
    'Shotgun': 'Fusil à pompe', 'Pistol': 'Pistolet', 'Smg': 'PM', 'SMG': 'PM', 'Sniper': 'Sniper',
    'AssaultRifle': 'Fusil d’assaut', 'Assault': 'Fusil d’assaut', 'Heavy': 'Arme lourde',
    'Melee': 'Corps à corps', 'CombatRifle': 'Fusil de combat', 'Launcher': 'Lance-roquettes',
    'Spell': 'Sorts', 'Spells': 'Sorts', 'Weapon': 'Arme', 'Weapons': 'Armes',
    # manufacturers
    'Atlas': 'Atlas', 'Cov': 'COV', 'Dahl': 'Dahl', 'Hyperion': 'Hyperion', 'Jakobs': 'Jakobs',
    'Maliwan': 'Maliwan', 'Tediore': 'Tediore', 'Torgue': 'Torgue', 'Vladof': 'Vladof',
    'Daedalus': 'Daedalus', 'Borg': 'Borg', 'Order': 'Order', 'Riigh': 'Ripper',
    # BL4 counter prefixes
    'general': 'Général', 'kills': 'Général', 'assault': 'Fusil d’assaut', 'smg': 'PM',
    'shotgun': 'Fusil à pompe', 'sniper': 'Sniper', 'pistol': 'Pistolet', 'killenemy': 'Éliminations',
    'shield': 'Bouclier', 'repkit': 'Kit de réparation', 'loot': 'Butin',
    'killenemyarmy': 'Armées ennemies', 'killenemytype': 'Types d’ennemis',
    'kill_elemental': 'Éléments', 'manufacturer': 'Fabricants', 'spareparts': 'Pièces',
    'gravitar': 'Gravitar', 'economy': 'Économie', 'mission': 'Missions',
    'achievements': 'Succès', 'activities': 'Activités', 'collectibles': 'Collectibles',
    'safehouses': 'Planques', 'silos': 'Silos', 'crawlers': 'Crawlers',
    'bounties_augur': 'Primes Augur', 'bounties_order': 'Primes Order',
    'bounties_vanguard': 'Primes Vanguard', 'vaultsymbols': 'Symboles de la Chambre',
    'caches': 'Cachettes', 'shrines': 'Sanctuaires', 'safes': 'Coffres-forts',
    'capsules': 'Capsules', 'evocariums': 'Évocariums', 'propaspeakers': 'Haut-parleurs',
    'echologs_general': 'Journaux ECHO', 'echologs_arjay': 'Journaux ECHO (Arjay)',
    'echologs_vaulthunter': 'Journaux ECHO (chasseurs)', 'vaultkey_grasslands': 'Clés (Prairies)',
    'vaultkey_mountains': 'Clés (Montagnes)', 'vaultkey_shatteredlands': 'Clés (Terres brisées)',
    'vaultpower_grasslands': 'Puissance (Prairies)', 'vaultpower_shatteredlands': 'Puissance (Terres brisées)',
    'cello_achievements': 'DLC Cello · succès', 'harp_achievements': 'DLC Harp · succès',
    'mandolin_achievements': 'DLC Mandolin · succès', 'harp_openworld': 'DLC Harp · collectibles',
    'dlc_lts': 'DLC · lieux', 'harp_collectibles': 'Collectibles', 'harp_echologs': 'Journaux ECHO',
}

_BL1_SECTIONS = (
    ('combat', {95, 120, 96, 119, 121, 157, 110, 178, 166, 123}),
    ('arms', {101, 97, 98, 102, 99, 100, 114, 107, 108, 106, 109}),
    ('loot', {134, 133, 142, 141, 161}),
    ('misc', {104, 162, 85}),
)
_BL1_SECTION_NAMES = {
    'combat': ('Combat', 'Combat'), 'arms': ('Weapons', 'Armes'),
    'loot': ('Loot & money', 'Butin & argent'), 'misc': ('Misc', 'Divers'),
}

_CAP = 30        # cards shown per section (the rest is counted, not drawn)


def _words(ident: str) -> str:
    """'Challenge_Weapon_Shotgun_CritHits' -> 'Weapon Shotgun Crit Hits'."""
    s = ident
    s = re.sub(r'^(?:BP_)?Challenge_?', '', s)
    s = s.replace('-', ' ')
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', s)
    s = re.sub(r'([A-Za-z])(\d)', r'\1 \2', s)
    s = s.replace('_', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:1].upper() + s[1:] if s else ident


def _tok(token: str, lang: str) -> str:
    if lang == 'fr' and token in _WORDS_FR:
        return _WORDS_FR[token]
    return _words(token)


def _group_title(key: str, lang: str) -> str:
    dlc = ''
    if key.startswith('DLC:'):
        key = key[4:]
        dlc, _, key = key.partition('/')
    title = ' · '.join(_tok(p, lang) for p in key.split('/') if p)
    if dlc:
        name = _words(dlc)
        return f'DLC {name}' + (f' · {title}' if title else '')
    return title or key


def _tr_prefix(prefix: str, lang: str) -> str:
    if lang == 'fr' and prefix in _WORDS_FR:
        return _WORDS_FR[prefix]
    return _words(prefix)


# lowercase words translated inside generated item names (French UI); unknown words stay as-is
_WORD_FR: Dict[str, str] = {
    'grasslands': 'prairies', 'mountains': 'montagnes', 'shatteredlands': 'terres brisées',
    'city': 'ville', 'region': 'région', 'safehouse': 'planque', 'safehouses': 'planques',
    'silo': 'silo', 'silos': 'silos', 'crawler': 'crawler', 'crawlers': 'crawlers',
    'bounty': 'prime', 'bounties': 'primes', 'augurbounty': 'prime Augur',
    'orderbounty': 'prime Order', 'vanguardbounty': 'prime Vanguard',
    'vaultsymbol': 'symbole de la Chambre', 'vaultsymbols': 'symboles de la Chambre',
    'vaultkey': 'clé', 'vaultpower': 'puissance', 'cache': 'cachette', 'caches': 'cachettes',
    'shrine': 'sanctuaire', 'shrines': 'sanctuaires', 'safe': 'coffre-fort',
    'safes': 'coffres-forts', 'capsule': 'capsule', 'capsules': 'capsules',
    'evocarium': 'évocarium', 'evocariums': 'évocariums', 'propaspeakers': 'haut-parleurs',
    'echolog': 'journal ECHO', 'echologs': 'journaux ECHO', 'golden': 'doré', 'dice': 'dé',
    'scroll': 'parchemin', 'scrolls': 'parchemins', 'lost': 'perdu', 'page': 'page',
    'pages': 'pages', 'marble': 'bille', 'marbles': 'billes', 'secret': 'secret',
    'secrets': 'secrets', 'symbol': 'symbole', 'symbols': 'symboles', 'enemy': 'ennemi',
    'enemies': 'ennemis', 'kill': 'élimination', 'kills': 'éliminations', 'boss': 'boss',
    'miniboss': 'mini-boss', 'crew': 'équipage', 'side': 'secondaire', 'plot': 'histoire',
    'main': 'principale', 'story': 'histoire', 'mission': 'mission', 'missions': 'missions',
    'weapon': 'arme', 'weapons': 'armes', 'rifle': 'fusil', 'pistol': 'pistolet',
    'shotgun': 'fusil à pompe', 'sniper': 'sniper', 'launcher': 'lance-roquettes',
    'shield': 'bouclier', 'grenade': 'grenade', 'melee': 'mêlée', 'spell': 'sort',
    'spells': 'sorts', 'class': 'classe', 'collection': 'collection', 'journal': 'journal',
    'non': 'non', 'vehicle': 'véhicule', 'vehicles': 'véhicules', 'switch': 'interrupteur',
    'rune': 'rune', 'rune switch': 'interrupteur runique', 'obelisk': 'obélisque',
    'ancient': 'ancien', 'shortcut': 'raccourci', 'shortcuts': 'raccourcis',
    'overworld': 'grand monde', 'progression': 'progression', 'proving': 'épreuve',
    'grounds': 'terrains', 'slaughter': 'abattoir', 'guardians': 'gardiens',
    'indigenous': 'indigènes', 'beast': 'bête', 'beasts': 'bêtes', 'captain': 'capitaine',
    'trial': 'procès', 'difficulty': 'difficulté', 'challenges': 'défis',
    'discovery': 'découverte', 'collect': 'collecte', 'reward': 'récompense', 'stat': 'stat',
    'complete': 'terminé', 'all': 'tous', 'optional': 'optionnel', 'objective': 'objectif',
    'objectives': 'objectifs', 'meta': 'méta', 'map': 'carte', 'tracked': 'suivi',
    'interaction': 'interaction', 'intro': 'intro', 'arena': 'arène', 'camp': 'camp',
    'woods': 'bois', 'beach': 'plage', 'desert': 'désert', 'prison': 'prison',
    'tower': 'tour', 'towers': 'tours', 'festival': 'festival', 'archive': 'archives',
    'casino': 'casino', 'bots': 'bots', 'feral': 'sauvage', 'reward': 'récompense',
}


def _fr_word(word: str) -> str:
    low = word.lower()
    if low in _WORD_FR:
        rep = _WORD_FR[low]
        return rep[:1].upper() + rep[1:] if word[:1].isupper() else rep
    return word


def _tr_name(name: str, lang: str) -> str:
    if lang != 'fr':
        return name
    return ' '.join(_fr_word(w) for w in name.split(' '))


# --------------------------------------------------------------------------
# finding saves (including Documents folders left on other drives)
# --------------------------------------------------------------------------

_LEGACY_TAIL = {
    'bl1e': ('Borderlands Game of the Year', 'Binaries', 'SaveData', '*.sav'),
    'bl1': ('Borderlands', 'Binaries', 'SaveData', '*.sav'),
    'bl3': ('Borderlands 3', 'Saved', 'SaveGames', '*', '*.sav'),
    'ttw': ("Tiny Tina's Wonderlands", 'Saved', 'SaveGames', '*', '*.sav'),
    'bl4': ('Borderlands 4', 'Saved', 'SaveGames', '*', 'Profiles', 'client', '*.sav'),
}


def candidates(game: str) -> List[str]:
    """Every save file of the game this PC knows about, current Documents first."""
    if game == 'bl1e':
        found = bl1_save.find_saves()
    else:
        tail = _LEGACY_TAIL.get(game)
        found = []
        if tail:
            appid = steam_achievements.GAME_BY_KEY[game]['appid']
            found = zone_now.game_files(appid, *tail)
    tail = _LEGACY_TAIL.get(game)
    if tail:
        for drive in string.ascii_uppercase[2:]:          # C: .. Z: (old Documents left behind)
            base = f'{drive}:/Users'
            if not os.path.isdir(base):
                continue
            for user in glob.glob(os.path.join(base, '*')):
                found += glob.glob(os.path.join(user, 'Documents', 'My Games', *tail))
    if game in ('bl1e', 'bl1'):
        keep = re.compile(r'^Save\d{4}\.sav$', re.I)
    else:
        keep = re.compile(r'^\d+\.sav$')                  # character slots only (not profile.sav)
    return sorted({os.path.realpath(p) for p in found if keep.match(os.path.basename(p))})


# --------------------------------------------------------------------------
# Borderlands 1
# --------------------------------------------------------------------------

_bl1_catalog: Optional[List[Dict[str, Any]]] = None


def _bl1_cat() -> List[Dict[str, Any]]:
    global _bl1_catalog
    if _bl1_catalog is None:
        with open(os.path.join(HERE, 'assets', 'bl1_challenges.json'), encoding='utf-8') as fh:
            _bl1_catalog = json.load(fh)
    return _bl1_catalog


def _bl1_data(st: Dict[str, Any], lang: str) -> Dict[str, Any]:
    values = st.get('challenges') or {}
    sections: List[Dict[str, Any]] = []
    for key, ids in _BL1_SECTIONS:
        items = []
        for c in _bl1_cat():
            cid = c.get('id')
            if cid is None or cid not in ids or cid not in values:
                continue
            value = int(values[cid])
            levels = c['levels']
            thresholds = [int(l['threshold']) for l in levels]
            reached = sum(1 for t in thresholds if value >= t)
            done = reached >= len(levels)
            target = thresholds[-1] if done else thresholds[reached]
            fr = lang == 'fr'
            tier = levels[reached - 1] if reached else None
            items.append({
                'name': (c.get('name_fr') if fr and c.get('name_fr') else c['name']),
                'desc': (c.get('desc_fr') if fr and c.get('desc_fr') else c['desc']),
                'done': done, 'kind': 'tier',
                'value': value, 'target': target, 'level': reached, 'level_max': len(levels),
                'tag': ((tier.get('label_fr') if fr else None) or tier['label']) if tier else '',
            })
        names = _BL1_SECTION_NAMES[key]
        sections.append({'title': names[1] if lang == 'fr' else names[0], 'items': items})
    return {'character': st.get('character'), 'level': st.get('level'),
            'sections': sections}


# --------------------------------------------------------------------------
# Borderlands 3 / Tiny Tina's Wonderlands
# --------------------------------------------------------------------------

def _oak_rows(data: bytes) -> List[Dict[str, Any]]:
    fields = zone_now.ue4_player(data)
    rows: Dict[str, Dict[str, Any]] = {}
    for _w, blob in fields.get(28, []):
        if not isinstance(blob, bytes):
            continue
        d = zone_now.read_protobuf(blob)

        def first(n: int, default: Any = 0) -> Any:
            for ww, v in d.get(n, []):
                if not isinstance(v, bytes):
                    return v
            return default

        raw = next((v for ww, v in d.get(7, []) if isinstance(v, bytes)), b'')
        path = raw.decode('utf-8', 'replace').split('.')[0]
        if not path:
            continue
        stats = []
        for _ww, sb in d.get(6, []):
            if not isinstance(sb, bytes):
                continue
            sd = zone_now.read_protobuf(sb)
            val = next((v for ww, v in sd.get(1, []) if not isinstance(v, bytes)), 0)
            sp = next((v for ww, v in sd.get(2, []) if isinstance(v, bytes)), b'')
            stats.append((val, sp.decode('utf-8', 'replace').split('.')[0]))
        row = {'path': path, 'count': first(1), 'active': first(2), 'done': bool(first(3)),
               'level': first(4), 'counter': first(5), 'stats': stats}
        old = rows.get(path)
        if old is None or (row['done'], row['active'], row['level'], row['counter']) > \
                          (old['done'], old['active'], old['level'], old['counter']):
            rows[path] = row
    return list(rows.values())


def _oak_group(path: str) -> Tuple[Optional[str], str]:
    dlc = ''
    m = re.search(r'/Game/PatchDLC/([^/]+)/GameData/Challenges/(.+)$', path)
    if m:
        dlc, rest = m.group(1), m.group(2)
    else:
        m = re.search(r'/Game/GameData/Challenges/(.+)$', path)
        if not m:
            return None, ''
        rest = m.group(1)
    segs = rest.split('/')
    leaf = segs[-1]
    folder = segs[:-1]
    if dlc and dlc.lower() not in ('', 'none'):
        key = 'DLC:' + dlc          # one family per DLC
    elif folder and folder[0] in ('WeaponChallenges', 'Enemy', 'Enemies', 'Manufacturer', 'CrewChallenges'):
        key = folder[0] + ('/' + folder[1] if len(folder) > 1 else '')
    elif folder:
        key = folder[0]
    else:
        key = 'Divers'
    return key, leaf


_WIKI_CACHE: Dict[str, Dict[str, Any]] = {}


def _wiki_map() -> Dict[str, Dict[str, Any]]:
    """Challenge names/objectives/thresholds cross-checked against borderlands.fandom.com."""
    if not _WIKI_CACHE:
        try:
            with open(os.path.join(HERE, 'assets', 'wiki_challenges.json'), encoding='utf-8') as f:
                d = json.load(f)
            _WIKI_CACHE.update({'bl3': d.get('bl3', {}), 'ttw': d.get('ttw', {})})
        except Exception:
            _WIKI_CACHE.update({'bl3': {}, 'ttw': {}})
    return _WIKI_CACHE


def _tier_item(name: str, desc: str, counter: int, level: int, done: bool,
               thr: Optional[List[Optional[int]]], tag: str) -> Dict[str, Any]:
    """Ranked challenge: 'n / 5' ranks, and the real counter measured against the next
    tier threshold taken from the wiki (when known)."""
    if thr and any(t is not None for t in thr):
        if done:
            return {'name': name, 'desc': desc, 'done': True, 'kind': 'tier', 'value': None,
                    'target': None, 'level': len(thr), 'level_max': len(thr),
                    'counter': counter or None, 'tag': ''}
        nxt = next((t for t in thr if t is not None and t > (counter or 0)), None)
        if nxt is not None:
            return {'name': name, 'desc': desc, 'done': False, 'kind': 'tier',
                    'value': counter or 0, 'target': nxt, 'counter': counter or None,
                    'tag': f'{level} / {len(thr)}'}
    top = level if (done and level > 0) else 5
    if done and level == 0:
        top, level = 1, 1
    return {'name': name, 'desc': desc, 'done': done or level >= top, 'kind': 'tier',
            'value': level, 'target': top, 'counter': counter or None, 'tag': tag}


def _oak_data(game: str, data: bytes, lang: str) -> Dict[str, Any]:
    rows = _oak_rows(data)
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for row in rows:
        gkey, leaf = _oak_group(row['path'])
        if gkey is None or '_test/' in row['path'].lower():
            continue
        counter = row['counter']
        if not counter and row['stats']:
            counter = row['stats'][0][0]
        level = int(row['level'] or 0)
        done_now = bool(row['done']) or level >= 5            # the save flag is authoritative
        key = re.sub(r'^BP_', '', leaf)
        wk = (_wiki_map().get(game) or {}).get(key)           # cross-checked against the wiki
        if 'TrackedInteraction_GoldenDice' in leaf:            # one hashed record per die
            suffix = leaf.rsplit('_', 1)[-1][:6]
            name = f"{i18n.t('ch_die')} {suffix}"
        elif wk:
            name = wk['n']
        else:
            name = _tr_name(_words(leaf), lang)
        desc = (wk.get('d') or '') if wk else ''
        tag = f'{counter:,}'.replace(',', '\u202f') if counter else ''
        items = groups.setdefault(gkey, [])
        if level > 0 or row['stats'] or (done_now and counter):
            item = _tier_item(name, desc, counter or 0, level, done_now,
                              (wk or {}).get('t'), tag)
        elif counter:
            item = {'name': name, 'done': False, 'kind': 'counter', 'value': counter,
                    'counter': counter, 'tag': '', 'desc': desc}
        else:
            item = {'name': name, 'done': done_now, 'kind': 'check',
                    'value': 1 if done_now else 0, 'target': 1, 'tag': '', 'desc': desc}
        items.append(item)
    sections = [{'title': _group_title(k, lang), 'items': v} for k, v in groups.items()]
    sections.sort(key=lambda s: (-len(s['items']), s['title']))
    # character name / level
    who, level = '', None
    fields = zone_now.ue4_player(data)
    for ww, v in fields.get(43, []):
        if isinstance(v, bytes):
            who = v.decode('utf-8', 'replace')
            break
    for ww, blob in fields.get(8, []):
        if not isinstance(blob, bytes):
            continue
        d = zone_now.read_protobuf(blob)
        sp = next((v for w2, v in d.get(2, []) if isinstance(v, bytes)), b'').decode('utf-8', 'replace')
        if sp.endswith('Stat_Character_Level'):
            level = next((v for w2, v in d.get(1, []) if not isinstance(v, bytes)), None)
    return {'character': who or None, 'level': level, 'sections': sections}


# --------------------------------------------------------------------------
# Borderlands 4 (YAML)
# --------------------------------------------------------------------------

def _yval(text: str) -> Any:
    t = text.strip()
    if len(t) >= 2 and t[0] == "'" and t[-1] == "'":
        return t[1:-1].replace("''", "'")
    if len(t) >= 2 and t[0] == '"' and t[-1] == '"':
        return t[1:-1]
    low = t.lower()
    if low in ('true', 'yes'):
        return True
    if low in ('false', 'no'):
        return False
    if low in ('', 'null', 'none', '~'):
        return None
    try:
        return int(t)
    except ValueError:
        pass
    try:
        return float(t)
    except ValueError:
        pass
    return t


def yaml_subset(text: str) -> Any:
    """Enough YAML for the Borderlands 4 save: mappings, sequences, scalars."""
    lines: List[Tuple[int, str]] = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        stripped = raw.lstrip(' ')
        if stripped.startswith('#'):
            continue
        lines.append((len(raw) - len(stripped), stripped.rstrip()))
    if not lines:
        return {}

    def parse_block(buf: List[Tuple[int, str]], i: int, indent: int) -> Tuple[Any, int]:
        if i >= len(buf):
            return None, i
        if buf[i][1].startswith('- '):
            arr: List[Any] = []
            while i < len(buf) and buf[i][0] == indent and buf[i][1].startswith('- '):
                rest = buf[i][1][2:].strip()
                i += 1
                if not rest:
                    if i < len(buf) and buf[i][0] > indent:
                        v, i = parse_block(buf, i, buf[i][0])
                    else:
                        v = None
                elif ':' in rest and (rest.endswith(':') or ': ' in rest) and rest[0] not in "'\"":
                    sub = [(indent + 2, rest)]
                    j = i
                    while j < len(buf) and buf[j][0] > indent:
                        sub.append(buf[j])
                        j += 1
                    v, _ = parse_block(sub, 0, indent + 2)
                    i = j
                else:
                    v = _yval(rest)
                arr.append(v)
            return arr, i
        d: Dict[str, Any] = {}
        while i < len(buf) and buf[i][0] == indent and not buf[i][1].startswith('- '):
            text_line = buf[i][1]
            i += 1
            if ':' not in text_line:
                continue
            key, _, val = text_line.partition(':')
            key = key.strip().strip("'\"")
            val = val.strip()
            if val:
                d[key] = _yval(val)
            elif i < len(buf) and buf[i][0] > indent:
                d[key], i = parse_block(buf, i, buf[i][0])
            elif i < len(buf) and buf[i][0] == indent and buf[i][1].startswith('- '):
                d[key], i = parse_block(buf, i, indent)
            else:
                d[key] = None
        return d, i

    value, _ = parse_block(lines, 0, lines[0][0])
    return value


def _flatten(node: Any, out: List[Tuple[str, Any]], prefix: str = '') -> None:
    """{'a': {'x': 1}, 'b': 2} -> [('a x', 1), ('b', 2)]."""
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, dict):
                _flatten(v, out, prefix + str(k) + ' ')
            elif isinstance(v, list):
                for i2, x in enumerate(v):
                    out.append((prefix + str(k) + ' ' + str(i2), x))
            elif v is not None:
                out.append((prefix + str(k), v))


def _bl4_prefix(k: str) -> str:
    for p in ('kill_elemental', 'killenemyarmy', 'killenemytype', 'killenemy', 'kills', 'general',
              'spareparts', 'manufacturer', 'economy', 'mission', 'gravitar', 'shield', 'repkit',
              'loot', 'city', 'collectible', 'misc', 'activity', 'sdu', 'vehicle', 'augermines',
              'orderbunkers', 'blackmarket', 'other'):
        if k == p or k.startswith(p + '_'):
            return 'general' if p == 'kills' else p
    return k.split('_')[0]


def _top_block(text: str, name: str) -> Optional[str]:
    """The YAML lines of one top-level key (other games keep plenty of unrelated sections)."""
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if re.match(rf'^{re.escape(name)}:\s*$', line):
            start = idx
            break
    if start is None:
        return None
    end = len(lines)
    for j in range(start + 1, len(lines)):
        line = lines[j]
        if line and not line[0].isspace() and not line.startswith('-') and not line.startswith('#'):
            end = j
            break
    return '\n'.join(lines[start:end])


def _bl4_data(text: str, lang: str) -> Dict[str, Any]:
    stats_tree = yaml_subset(_top_block(text, 'stats') or '')
    stats = (stats_tree or {}).get('stats') if isinstance(stats_tree, dict) else {}
    state_tree = yaml_subset(_top_block(text, 'state') or '')
    state = (state_tree or {}).get('state') if isinstance(state_tree, dict) else {}
    stats = stats or {}
    state = state or {}
    sections: List[Dict[str, Any]] = []

    def add_checklist(title: str, node: Any) -> None:
        if not isinstance(node, dict):
            return
        for cat, sub in node.items():
            rows: List[Tuple[str, Any]] = []
            _flatten(sub, rows)
            items = []
            for name, val in rows:
                done = bool(val) and not isinstance(val, str)
                items.append({'name': _tr_name(_words(name), lang), 'done': done, 'kind': 'check',
                              'counter': int(val) if isinstance(val, (int, float)) and val not in (0, 1) else None})
            if items:
                sections.append({'title': f'{title} · {_tr_prefix(cat, lang)}', 'items': items})

    ow = stats.get('openworld') or {}
    if isinstance(ow, dict):
        add_checklist(i18n.t('ui_activities'), ow.get('activities'))
        add_checklist(i18n.t('ui_collectibles'), ow.get('collectibles'))

    counters = stats.get('challenge') or {}
    if isinstance(counters, dict) and counters:
        groups: Dict[str, List[Dict[str, Any]]] = {}
        for k, v in counters.items():
            p = _bl4_prefix(k)
            rest = k[len(p):].lstrip('_')
            try:
                val = int(v)
            except (TypeError, ValueError):
                continue
            groups.setdefault(p, []).append({'name': _tr_name(_words(rest or k), lang), 'done': False, 'kind': 'counter',
                                             'counter': val, 'value': val})
        for p, items in groups.items():
            sections.append({'title': f'{i18n.t("ui_counter")} · {_tr_prefix(p, lang)}', 'items': items})

    ach = stats.get('achievements') or {}
    if isinstance(ach, dict) and ach:
        rows_a: List[Tuple[str, Any]] = []
        _flatten({re.sub(r'^\d+_', '', k): v for k, v in ach.items()}, rows_a)
        items = [{'name': _tr_name(_words(str(n)), lang), 'done': False, 'kind': 'counter',
                  'counter': int(v) if isinstance(v, (int, float)) else None,
                  'value': int(v) if isinstance(v, (int, float)) else None}
                 for n, v in rows_a if v is not None]
        sections.append({'title': i18n.t('ui_ach_counters'), 'items': items})

    for key in ('cello_achievements', 'harp_achievements', 'mandolin_achievements', 'dlc_lts'):
        block = stats.get(key)
        if isinstance(block, dict) and block:
            rows_b: List[Tuple[str, Any]] = []
            _flatten(block, rows_b)
            items = [{'name': _tr_name(_words(re.sub(r'^\d+_', '', str(n))), lang), 'done': bool(v) and isinstance(v, bool),
                      'kind': 'counter' if isinstance(v, (int, float)) else 'check',
                      'counter': int(v) if isinstance(v, (int, float)) else None,
                      'value': int(v) if isinstance(v, (int, float)) else None}
                     for n, v in rows_b if v is not None]
            sections.append({'title': _tr_prefix(key, lang), 'items': items})
    harp_ow = stats.get('harp_openworld')
    if isinstance(harp_ow, dict):
        add_checklist(_tr_prefix('harp_openworld', lang), harp_ow)

    return {'character': state.get('char_name'), 'level': None, 'sections': sections}


# --------------------------------------------------------------------------
# cache + reading
# --------------------------------------------------------------------------

_LOCK = threading.Lock()
_CACHE: Dict[str, Dict[str, Any]] = {}


def _read_file(game: str, path: str) -> Dict[str, Any]:
    with open(path, 'rb') as fh:
        data = fh.read()
    lang = i18n.LANG
    if game in ('bl1e', 'bl1'):
        parsed = bl1_save.parse(data)
        return _bl1_data(parsed, lang)
    if game in ('bl3', 'ttw'):
        return _oak_data(game, data, lang)
    if game == 'bl4':
        m = re.search(r'[\\/](\d{17})[\\/]Profiles[\\/]', path)
        if not m:
            raise ValueError('save is not in a Steam profile folder')
        return _bl4_data(zone_now.bl4_text(data, int(m.group(1))), lang)
    raise ValueError('unsupported game')


def get(game: str, char: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """{'character', 'level', 'written', 'done', 'total', 'sections'} or None when no save."""
    if game not in GAMES:
        return None
    with _LOCK:
        entry = _CACHE.setdefault(game, {'scanned': 0.0, 'paths': [], 'seen': {}, 'data': {}})
        now = time.time()
        if not entry['scanned'] or now - entry['scanned'] > 30:
            entry['paths'], entry['scanned'] = candidates(game), now
        paths = entry['paths']
        if not paths:
            entry['data'] = {}
            return None
        # pick the asked character (BL1: save key) or the most recently written save
        chosen = None
        best = -1.0
        for p in paths:
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            if char and os.path.splitext(os.path.basename(p))[0] == char:
                chosen, best = p, mt
                break
            if mt > best:
                chosen, best = p, mt
        if not chosen:
            return None
        seen = entry['seen'].get(chosen)
        if seen is None or seen != best:
            try:
                entry['data'][chosen] = _read_file(game, chosen)
                entry['seen'][chosen] = best
            except Exception:       # noqa: BLE001 - game may be writing the file
                if time.time() - best > 10:
                    entry['data'].pop(chosen, None)
                    entry['seen'][chosen] = best
        data = entry['data'].get(chosen)
        if not data:
            return None
        data = dict(data)
        data['path'] = chosen
        data['written'] = best
        data['game'] = game
        done = total = 0
        for sec in data['sections']:
            for it in sec['items']:
                if it.get('kind') != 'counter':
                    total += 1
                    done += 1 if it.get('done') else 0
        if game == 'bl4':       # the save only lists what is done: no total to show
            data['done'], data['total'] = done, 0
        else:
            data['done'], data['total'] = done, total
        return data


# --------------------------------------------------------------------------
# HTML (Challenges tab)
# --------------------------------------------------------------------------

def _ago(ts: float) -> str:
    if not ts:
        return '?'
    sec = max(0, int(time.time() - ts))
    for size, unit in ((86400, 'd'), (3600, 'h'), (60, 'min')):
        if sec >= size:
            return i18n.t('ui_ago', n=f"{sec // size} {i18n.t('ui_unit_' + unit)}")
    return i18n.t('ui_just_now') if sec < 10 else i18n.t('ui_ago', n=f'{sec} s')


def _card(it: Dict[str, Any]) -> str:
    e = _h
    done = bool(it.get('done'))
    cls = 'card got' if done else 'card'
    val = ''
    bar = ''
    target = it.get('target')
    if target:
        v = it.get('value') or 0
        pct = max(0.0, min(100.0, 100.0 * v / target))
        val = f'<strong>{v}</strong> / {target}'
        bar = f'<div class="bar"><i style="width:{pct:.1f}%"></i></div>'
    elif it.get('level') is not None and it.get('level_max'):
        pct = 100.0 * it['level'] / max(1, it['level_max'])
        val = f'{it["level"]} / {it["level_max"]}'
        bar = f'<div class="bar"><i style="width:{pct:.1f}%"></i></div>'
    elif it.get('counter') is not None:
        val = f'{int(it["counter"]):,}'.replace(',', '\u202f')
    elif done:
        val = '✓'
    obj = f'<div class="obj">{e(it["desc"])}</div>' if it.get('desc') else ''
    tag = f'<span class="cat">{e(it["tag"])}</span>' if it.get('tag') else ''
    return (f'<div class="{cls}"><div class="row"><span class="name" title="{e(it["name"])}">'
            f'{e(it["name"])}</span><span class="val num">{val}</span></div>{bar}{obj}{tag}</div>')


def _section_html(sec: Dict[str, Any]) -> str:
    e = _h
    items = sec['items']
    rest = [i for i in items if not i.get('done')]
    done = [i for i in items if i.get('done')]
    ordered = rest + done
    shown = ordered[:_CAP]
    hidden = len(ordered) - len(shown)
    total = len(items)
    n_done = len(done)
    count = f'{n_done}/{total}' if any(it.get('kind') != 'counter' for it in items) else str(total)
    cards = ''.join(_card(it) for it in shown)
    more = f'<p class="sub">{e(i18n.t("more", n=hidden))}</p>' if hidden > 0 else ''
    done_only = ' class="allgot"' if items and all(it.get('done') for it in items) else ''
    return (f'<section{done_only}><h2>{e(sec["title"])}<span class="count num">{e(count)}</span></h2>'
            f'<div class="grid">{cards}</div>{more}</section>')


def page(game: str, char: Optional[str] = None) -> Dict[str, Any]:
    """Challenges tab body for a non-BL2 game: {'html', 'done', 'total', 'missing'}."""
    e = _h
    info = steam_achievements.GAME_BY_KEY.get(game) or {}
    appid = info.get('appid')
    gtitle = info.get('title') or game
    heading = i18n.t('tab_challenges')
    data = get(game, char)
    if not data or not data.get('sections'):
        body = (f'<header class="top"><div class="ttl"><h1>{e(heading)} - {e(gtitle)}</h1></div></header>'
                f'<div class="alert info">{e(i18n.t("ch_no_save", game=gtitle))}</div>')
        return {'html': body, 'done': 0, 'total': 0, 'missing': True}
    done, total = data['done'], data['total']
    chips = ''
    if data.get('character'):
        chips += f'<span class="chip"><strong>{e(str(data["character"]))}</strong>'
        if data.get('level'):
            chips += f' {e(i18n.t("level_word"))} {e(str(data["level"]))}'
        chips += '</span>'
    chips += (f'<span class="chip">{e(i18n.t("ui_saved"))} '
              f'<strong class="num" data-ts="{int(data["written"])}">{e(_ago(data["written"]))}</strong></span>')
    if total:
        pct = 100.0 * done / total
        ring = f'<div class="ring" style="--p:{pct:.1f}"><b class="num">{pct:.0f}%</b></div>'
        stats = ('<div class="stats">'
                 f'<div class="stat ok"><div class="v num">{done}<small style="font-size:.5em;color:var(--dim)"> / {total}</small></div>'
                 f'<div class="k">{e(i18n.t("ui_done"))}</div></div>'
                 f'<div class="stat"><div class="v num">{max(0, total - done)}</div><div class="k">{e(i18n.t("ui_left"))}</div></div>'
                 '</div>'
                 f'<div class="big"><i style="width:{pct:.1f}%"></i></div>')
    else:                # Borderlands 4: the save only lists what is done, no total to show
        ring = ''
        stats = ('<div class="stats">'
                 f'<div class="stat ok"><div class="v num">{done}</div><div class="k">{e(i18n.t("ui_done"))}</div></div>'
                 '</div>')
    head = (f'<header class="top hero" style="background-image:url(/art/{appid}/hero)">'
            f'<img class="logo" src="/art/{appid}/logo" alt="{e(gtitle)}" onerror="this.style.display=\'none\'">'
            f'<div class="ttl"><h1>{e(heading)} - {e(gtitle)}</h1><div class="who">{chips}</div></div>'
            f'{ring}</header>')
    key = 'ch_note_' + game
    note_text = (i18n.T.get(i18n.LANG) or {}).get(key) or i18n.T['en'].get(key)
    note = f'<p class="sub" style="margin-top:14px">{e(note_text)}</p>' if note_text else ''
    seg = ('<div class="seg">'
           f'<span class="k">{e(i18n.t("ch_done_ones"))}</span>'
           f'<a data-h="0" href="?tab=challenges&amp;game={e(game)}&amp;hid=0">{e(i18n.t("st_got_show"))}</a>'
           f'<a data-h="1" href="?tab=challenges&amp;game={e(game)}&amp;hid=1">{e(i18n.t("st_got_hide"))}</a>'
           '</div>')
    body = head + stats + seg + ''.join(_section_html(s) for s in data['sections']) + note
    return {'html': body, 'done': done, 'total': total, 'missing': False}
