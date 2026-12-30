"""
UI strings and challenge text for the Borderlands 2 tracker, in English and French.

The challenge names/objectives are the game's own text (the French ones come from
borderlands.fandom.com/fr, paired to the game's internal challenge ids in
fr_challenges.py). Everything else is this tool's own wording.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

LANG = 'fr'

T: Dict[str, Dict[str, str]] = {
    'en': {
        'title': 'BL2 - Challenge Accepted',
        'character_level': '{character}  lv{level}',
        'progress': '{done}/{total}',
        'left': '{n} left',
        'hidden_n': '{n} hidden',
        'wrapped': '! {n} counter(s) wrapped - may block the achievement',
        'last': 'last',
        'all_done': 'ALL 114 DONE - check the achievement pop',
        'all_visible_done': 'all visible ones done - unlock the hidden ones',
        'more': '... {n} more',
        'save': 'save',
        'character': 'character',
        'required': 'required',
        'progress_label': 'progress',
        'note_resets': 'note',
        'resets_text': '{n} challenge(s) show a prior reset; counters read as total-minus-previous',
        'save_written': 'save written',
        'challenges_word': 'challenges',
        'still_hidden': '{n} still hidden',
        'wrapped_counters': '{n} wrapped counter(s)',
        'warn_wrapped_title': 'WARNING - {n} challenge(s) have wrapped counters; the game reads these '
                              'as NEGATIVE, which blocks the achievement (they are NOT counted as done above):',
        'repair': 'Repair (close the game, back up the .sav first):',
        'hidden_title': 'HIDDEN UNTIL YOU UNLOCK THEM',
        'hidden_explain': 'these are not shown in the in-game challenge list yet, so they are easy to miss entirely:',
        'hidden_none': 'none - every remaining challenge is visible in the in-game list',
        'hidden_map_hint': '(a map-visit unlock cannot be read from the save, so those lines are hints only)',
        'need_challenge': 'needs {name} [{category}] at level {level}: {need} on its counter, you are at {have}/{need}',
        'need_challenge_short': '{name} {have}/{need}',
        'need_area': 'needs a visit to {area}',
        'hidden_unknown': "hidden at first in the game's list; guides don't say what reveals it",
        'title_tps': 'Pre-Sequel - Challenger',
        'no_save_tps': 'No Pre-Sequel save found on this PC yet. Play a character once (the save is '
                       'written when you quit or reach a checkpoint) and it shows up here.',
        'unlocked_by': 'UNLOCKED by {name} ({have}/{need})',
        'left_title': 'LEFT - {n} to finish (closest to done first):',
        'left_short': '{value:>6}/{target:<6} {pct:>5.1f}%  {name:<{width}}  [{category}]{mark}',
        'hidden_mark': '  [hidden: {blocker}]',
        'area_mark': '  [hidden: enter {area}]',
        'absent_title': 'NOT PRESENT IN THIS SAVE AT ALL ({n}) - unexpected for a played character:',
        'done_title': 'DONE ({n}):',
        'required_note': '{n} non-level-specific challenges (base game only; the 30 DLC general '
                         'challenges do not count for this achievement)',
        'd_started': 'started tracking: {category}: {name} ({value}/{target})',
        'd_done': 'DONE  {category}: {name} ({value}/{target})',
        'd_gain': '+{gain:<4} {category}: {name} ({value}/{target})',
        'd_progress': 'progress: {old}/{total} -> {new}/{total}',
        'd_overflow': 'OVERFLOW  {category}: {name} = {value:,} - counter wrapped, game reads it as negative',
        'd_unlocked': 'UNLOCKED  {category}: {name} is now visible in-game ({note})',
        'watching': 'watching {save} every {n}s - play, and I will report challenge changes (Ctrl-C to stop)',
        'save_changed': 'save changed',
        'no_change': 'save written, no challenge change ({done}/{total} done)',
        'remaining': 'remaining: {n}',
        'untracked': ' (+{n} untracked)',
        'counter_overflowed': ' - {n} counter-overflowed',
        'save_busy': 'save busy/partial ({err}), retrying',
        'write_last': 'using the save the game wrote last:',
        'others_found': '({n} other save(s) found - "bl2_ca.bat --list-saves" names them all, --save "path" pins one)',
        'n_saves': '{n} save(s) found, most recently written first (the game only writes the one you are playing):',
        'most_recent': '[most recent]',
        'steam_account': 'steam account',
        'other_profile': 'other profile folder',
        'pin_hint': 'Pin one permanently with:   bl2_ca.bat --save "<path>"',
        'level_word': 'level',
        'slot_word': 'slot',
        'written_word': 'written',
        'done_word': 'done',
        'list_none': 'no Borderlands 2 saves found in the usual places',
        'looking_for': 'looked for:',
        'overlay_hint': 'drag to move - Esc to close',
        'refreshes': 'refreshes every {n}s - rendered by the tracker itself, so it works with JavaScript off',
        'live_js': 'live via JavaScript, updated {time}',
        'waiting': 'waiting for the save file...',
        'unlock_label': 'unlock',
        'unlock_title': 'UNLOCK WORK REQUIRED ({n}) - these are invisible in the game until the blocker '
                        'reaches its tier, and they hold the achievement back:',
        'locked_done_line': '{n} challenge(s) already past their target but still locked - unlocking them '
                            'will complete them instantly',
        'unlock_ready': 'already at {value}/{target} ({pct:.0f}%) - it will complete by itself the moment '
                        'it unlocks',
        'unlock_then': 'at {value}/{target} right now, then still to finish',
        'unlock_short': ' + {n} unlock(s) required',
        'hud_hint': 'Ctrl-C to stop',
        'ui_done': 'done', 'ui_left': 'left', 'ui_unlock': 'to unlock', 'ui_hidden': 'hidden',
        'ui_todo': 'Still to do', 'ui_unlocks': 'Unlocks required', 'ui_area': 'Hidden until a map is visited',
        'ui_last': 'Last change', 'ui_live': 'live', 'ui_offline': 'offline',
        'ui_unlock_by': 'Unlocked by', 'ui_this': 'This challenge', 'ui_tier': 'tier {n}',
        'ui_still': '{n} more to unlock it', 'ui_auto': 'already reached - completes by itself once unlocked',
        'ui_after': 'still to finish once unlocked',
        'ui_saved': 'saved', 'ui_ago': '{n} ago', 'ui_just_now': 'just now',
        'ui_theme_on': 'Borderlands skin: on', 'ui_theme_off': 'Borderlands skin: off',
        'ui_unit_d': 'd', 'ui_unit_h': 'h', 'ui_unit_min': 'min',
        'tab_challenges': 'Challenges', 'tab_steam': 'Steam achievements',
        'ui_activities': 'Activities', 'ui_collectibles': 'Collectibles', 'ui_counter': 'Counters',
        'ui_ach_counters': 'Achievement counters', 'ch_die': 'Golden die', 'ch_done_ones': 'Completed',
        'ch_no_save': 'No {game} save file found on this PC yet. Play a character once and its challenges will show up here.',
        'ch_note_bl1e': 'Counters read from the Borderlands 1 save; each challenge has four tiers.',
        'ch_note_bl1': 'Counters read from the Borderlands 1 save; each challenge has four tiers.',
        'ch_note_bl3': 'Challenge table read from the save, still to do first. Names come from the game internal identifiers.',
        'ch_note_ttw': 'Challenge table read from the save, still to do first. Names come from the game internal identifiers.',
        'ch_note_bl4': 'Checklists and counters read from the decrypted save. Names come from the game internal identifiers.',
        'pl_nolist': 'no list in the guides for this map: walk all of it',
        'det_btn': 'Details', 'det_active': 'in progress', 'det_ready': 'to turn in', 'det_failed': 'failed',
        'det_any': 'Any one of these is enough.',
        'det_note_maps': "From your save, which only records whole maps: a map counts once every named "
                         "location on it has popped up on screen. Under each missing map, the places a guide "
                         "lists for it - look for the areas still under fog.",
        'det_note_missions': 'From your save (this character, every playthrough).',
        'det_note_challenges': 'Level 1 of each general challenge, from your save.',
        'det_note_bl1': "From {who}'s save, every playthrough. Under each missing mission: who gives it.",
        'det_note_bl1_knoxx': "From {who}'s save. Every mission of the DLC is listed; guides say about 43 are "
                              "enough, without naming them.",
        'bl1_char': 'Details from:',
        'st_title': 'Steam achievements', 'st_unlocked': 'unlocked', 'st_left': 'left',
        'st_hidden_left': 'hidden left', 'st_todo': 'To unlock - most common first',
        'st_hidden': 'Hidden achievements', 'st_hidden_hint': 'hover a card, or use the “reveal” switch above',
        'st_secret': 'Hidden achievement', 'st_done': 'Unlocked - most recent first',
        'st_players': '{p} of players', 'st_on': 'unlocked {d}', 'st_hidden_badge': 'hidden',
        'st_synced': 'Steam sync', 'st_last': 'Last unlocked',
        'st_unavailable': 'Steam achievements unavailable: {e}',
        'st_all': 'All {n} Steam achievements unlocked!',
        'st_ca_link': 'this save: {done}/{total} challenges - see the Challenges tab',
        'st_hide': 'Hide this game', 'st_unhide': 'Show hidden games',
        'st_missing_tip': "not in this PC's Steam cache yet: launch it once through Steam",
        'st_missing_title': "{title} is not in this PC's Steam cache yet",
        'st_missing_body': "Steam only stores a game's achievement list once the game has been launched "
                           "through Steam on this machine - owning or installing it is not enough. Launch it "
                           "once (the main menu is enough), quit, and it shows up here within a minute. "
                           "Not your game? Hide it with the × on its button.",
        'st_missing_file': 'File looked for: <Steam>/appcache/stats/UserGameStatsSchema_{appid}.bin',
        'st_sort': 'Sort', 'st_by_rarity': 'by rarity', 'st_by_zone': 'by zone', 'st_missable': 'missable',
        'st_got': 'Unlocked ones', 'st_got_show': 'show', 'st_got_hide': 'hide',
        'st_sec': 'Hidden ones', 'st_sec_veil': 'blur', 'st_sec_reveal': 'reveal',
        'st_zone_left': '{left} to do', 'st_zone_done_n': '{done}/{total} done',
        'st_zones_done': 'Nothing left in', 'st_any': 'anywhere',
        'st_zone_note': 'An achievement tied to several maps is listed under each of them.',
        'st_note': 'Read from the local Steam cache: it updates when Steam syncs the game stats '
                   '(usually right away, sometimes only when the game closes).',
        'zn_now': 'You are in:', 'zn_last': 'Last seen in:', 'zn_all': 'Show all', 'zn_only': 'Only this zone',
        'zn_ach': '{n} achievement(s) left here', 'zn_ach0': 'no achievement tied to this zone left',
        'zn_ch': '{n} challenge(s) to work on here', 'zn_ch0': 'no challenge tied to this zone left',
        'js_note': 'this page is rendered by the tracker itself, so it works with JavaScript off',
    },
    'fr': {'title': 'BL2 - Défis (Challenge Accepted)',
           'character_level': '{character}  niv{level}',
           'progress': '{done}/{total}',
           'left': '{n} restants',
           'hidden_n': '{n} cachés',
           'wrapped': '! {n} compteur(s) dépassé(s) - peut bloquer le succès',
           'last': 'dernier',
           'all_done': 'LES 114 SONT TERMINÉS - va chercher le succès',
           'all_visible_done': 'tous les visibles sont finis - débloque les cachés',
           'more': '... {n} de plus',
           'save': 'sauvegarde',
           'character': 'personnage',
           'required': 'requis',
           'progress_label': 'progression',
           'note_resets': 'note',
           'resets_text': '{n} défi(s) remis à zéro ; compteurs lus en total moins précédent',
           'save_written': 'écrite le',
           'challenges_word': 'défis',
           'still_hidden': '{n} encore cachés',
           'wrapped_counters': '{n} compteur(s) dépassé(s)',
           'warn_wrapped_title': 'ATTENTION - {n} défi(s) ont un compteur bouclé ; le jeu le lit comme une valeur NÉGATIVE, ce qui bloque le succès (ils ne sont PAS comptés comme finis ci-dessus) :',
           'repair': 'Réparation (ferme le jeu, fais une copie du .sav avant) :',
           'hidden_title': "CACHÉS JUSQU'AU DÉBLOCAGE", 'hidden_explain': "ils n'apparaissent pas encore dans la liste des défis du jeu, donc faciles à manquer :", 'hidden_none': 'aucun - tous les défis restants sont visibles dans le jeu',
           'hidden_map_hint': '(un déblocage par zone ne peut pas être lu dans la sauvegarde : ces lignes sont indicatives)',
           'need_challenge': 'nécessite {name} [{category}] niveau {level} : {need} au compteur, tu es à {have}/{need}',
           'need_challenge_short': '{name} {have}/{need}',
           'need_area': 'nécessite une visite à {area}',
           'hidden_unknown': "caché au départ dans la liste du jeu ; les guides ne disent pas ce qui le fait apparaître",
           'title_tps': 'Pre-Sequel - Défis (Challenger)',
           'no_save_tps': "Aucune sauvegarde de The Pre-Sequel trouvée sur ce PC pour l'instant. Joue un "
                          "personnage une fois (la sauvegarde est écrite quand tu quittes ou à un point de "
                          "passage) et il apparaît ici.",
           'unlocked_by': 'DÉBLOQUÉ par {name} ({have}/{need})',
           'left_title': "RESTANTS - {n} à terminer (les plus proches de la fin d'abord) :", 'left_short': '{value:>6}/{target:<6} {pct:>5.1f}%  {name:<{width}}  [{category}]{mark}',
           'hidden_mark': '  [caché : {blocker}]',
           'area_mark': '  [caché : aller à {area}]',
           'absent_title': 'ABSENTS DE CETTE SAUVEGARDE ({n}) - anormal pour un personnage joué :',
           'done_title': 'TERMINÉS ({n}) :',
           'required_note': '{n} défis globaux (jeu de base uniquement ; les 30 défis globaux des DLC ne comptent pas pour ce succès)',
           'd_started': 'suivi démarré : {category} : {name} ({value}/{target})',
           'd_done': 'FINI  {category} : {name} ({value}/{target})',
           'd_gain': '+{gain:<4} {category} : {name} ({value}/{target})',
           'd_progress': 'progression : {old}/{total} -> {new}/{total}',
           'd_overflow': 'DÉPASSEMENT  {category} : {name} = {value:,} - compteur bouclé, lu en négatif par le jeu',
           'd_unlocked': 'DÉBLOQUÉ  {category} : {name} est maintenant visible dans le jeu ({note})',
           'watching': 'surveillance de {save} toutes les {n}s - joue, je signalerai les changements (Ctrl-C pour arrêter)',
           'save_changed': 'sauvegarde modifiée',
           'no_change': 'sauvegarde écrite, aucun défi modifié ({done}/{total} finis)',
           'remaining': 'restants : {n}',
           'untracked': ' (+{n} non suivis)',
           'counter_overflowed': ' - {n} compteur(s) dépassé(s)',
           'save_busy': 'sauvegarde occupée/partielle ({err}), nouvelle tentative',
           'write_last': 'utilisation de la sauvegarde écrite en dernier par le jeu :',
           'others_found': '({n} autre(s) sauvegarde(s) trouvée(s) - "bl2_ca.bat --list-saves" les liste toutes, --save "chemin" en fixe une)',
           'n_saves': "{n} sauvegarde(s) trouvée(s), la plus récente en premier (le jeu n'écrit que celle en cours) :", 'most_recent': '[la plus récente]',
           'steam_account': 'compte Steam',
           'other_profile': 'autre dossier de profil',
           'pin_hint': 'Pour en fixer une :   bl2_ca.bat --save "<chemin>"',
           'level_word': 'niveau',
           'slot_word': 'emplacement',
           'written_word': 'écrite',
           'done_word': 'finis',
           'list_none': 'aucune sauvegarde Borderlands 2 trouvée aux emplacements habituels',
           'looking_for': 'emplacements testés :',
           'overlay_hint': 'glisser pour déplacer - Échap pour fermer',
           'refreshes': 'rafraîchissement toutes les {n}s - page générée par le tracker, fonctionne sans JavaScript',
           'live_js': 'live via JavaScript, mis à jour {time}',
           'waiting': 'en attente du fichier de sauvegarde...',
           'zn_now': 'Zone actuelle :', 'zn_last': 'Dernière zone :', 'zn_all': 'Tout afficher',
           'zn_only': 'Cette zone seulement',
           'zn_ach': '{n} succès à faire ici', 'zn_ach0': 'plus de succès lié à cette zone',
           'zn_ch': '{n} défi(s) à avancer ici', 'zn_ch0': 'aucun défi restant lié à cette zone',
           'js_note': 'page générée par le tracker lui-même : fonctionne sans JavaScript',
           'unlock_label': 'déblocage',
           'unlock_title': "DÉBLOCAGES REQUIS ({n}) - invisibles dans le jeu tant que le bloqueur n'a pas "
                           "son niveau, et ils retiennent le succès :",
           'locked_done_line': "{n} défi(s) déjà au-delà de leur objectif mais encore verrouillé(s) - "
                               "le déblocage les terminera aussitôt",
           'unlock_ready': "déjà à {value}/{target} ({pct:.0f}%) - il se terminera tout seul dès le déblocage",
           'unlock_then': "à {value}/{target} pour l'instant, puis encore à finir",
           'unlock_short': ' + {n} déblocage(s) requis',
           'hud_hint': 'Ctrl-C pour arrêter',
           'ui_done': 'terminés', 'ui_left': 'restants', 'ui_unlock': 'à débloquer', 'ui_hidden': 'cachés',
           'ui_todo': 'Encore à faire', 'ui_unlocks': 'Déblocages requis',
           'ui_area': "Cachés tant qu'une zone n'est pas visitée",
           'ui_last': 'Dernier changement', 'ui_live': 'en direct', 'ui_offline': 'hors ligne',
           'ui_unlock_by': 'Débloqué par', 'ui_this': 'Ce défi', 'ui_tier': 'niveau {n}',
           'ui_still': 'encore {n} pour le débloquer',
           'ui_auto': 'déjà atteint - se validera tout seul au déblocage',
           'ui_after': 'reste à finir une fois débloqué',
           'ui_saved': 'sauvegarde', 'ui_ago': 'il y a {n}', 'ui_just_now': "à l'instant",
           'ui_theme_on': 'Thème Borderlands : activé', 'ui_theme_off': 'Thème Borderlands : désactivé',
           'ui_unit_d': 'j', 'ui_unit_h': 'h', 'ui_unit_min': 'min',
           'tab_challenges': 'Défis', 'tab_steam': 'Succès Steam',
           'ui_activities': 'Activités', 'ui_collectibles': 'Collectibles', 'ui_counter': 'Compteurs',
           'ui_ach_counters': 'Compteurs de succès', 'ch_die': 'Dé doré', 'ch_done_ones': 'Terminés',
           'ch_no_save': "Aucune sauvegarde de {game} trouvée sur ce PC pour l'instant. Joue un personnage une fois et ses défis apparaîtront ici.",
           'ch_note_bl1e': 'Compteurs lus dans la sauvegarde Borderlands 1 ; chaque défi a quatre paliers.',
           'ch_note_bl1': 'Compteurs lus dans la sauvegarde Borderlands 1 ; chaque défi a quatre paliers.',
           'ch_note_bl3': 'Table des défis lue dans la sauvegarde, les non terminés d’abord. Les noms viennent des identifiants internes du jeu.',
           'ch_note_ttw': 'Table des défis lue dans la sauvegarde, les non terminés d’abord. Les noms viennent des identifiants internes du jeu.',
           'ch_note_bl4': 'Checklists et compteurs lus dans la sauvegarde déchiffrée. Les noms viennent des identifiants internes du jeu.',
           'pl_nolist': 'pas de liste dans les guides pour cette carte : parcours-la en entier',
           'det_btn': 'Détails', 'det_active': 'en cours', 'det_ready': 'à rendre', 'det_failed': 'échouée',
           'det_any': "Une seule suffit.",
           'det_note_maps': "D'après ta sauvegarde, qui n'enregistre que des cartes entières : une carte compte "
                            "une fois que tous ses lieux nommés se sont affichés à l'écran. Sous chaque carte "
                            "qui manque, les lieux qu'un guide liste pour elle : cherche les zones encore dans "
                            "le brouillard.",
           'det_note_missions': "D'après ta sauvegarde (ce personnage, tous les modes).",
           'det_note_challenges': "Niveau 1 de chaque défi général, d'après ta sauvegarde.",
           'det_note_bl1': "D'après la sauvegarde de {who}, tous les modes. Sous chaque mission qui manque : qui la "
                           "donne.",
           'det_note_bl1_knoxx': "D'après la sauvegarde de {who}. Toutes les missions du DLC sont listées ; les "
                                 "guides parlent d'environ 43 à faire, sans dire lesquelles.",
           'bl1_char': 'Détails de :',
           'st_title': 'Succès Steam', 'st_unlocked': 'débloqués', 'st_left': 'restants',
           'st_hidden_left': 'cachés restants', 'st_todo': "À débloquer - les plus courants d'abord",
           'st_hidden': 'Succès cachés', 'st_hidden_hint': 'survole une carte, ou utilise le bouton « révéler » ci-dessus',
           'st_secret': 'Succès caché', 'st_done': "Débloqués - les plus récents d'abord",
           'st_players': '{p} des joueurs', 'st_on': 'débloqué le {d}', 'st_hidden_badge': 'caché',
           'st_synced': 'synchro Steam', 'st_last': 'Dernier succès',
           'st_unavailable': 'Succès Steam indisponibles : {e}',
           'st_all': 'Les {n} succès Steam sont débloqués !',
           'st_ca_link': 'cette sauvegarde : {done}/{total} défis - voir l’onglet Défis',
           'st_hide': 'Masquer ce jeu', 'st_unhide': 'Réafficher les jeux masqués',
           'st_missing_tip': "pas encore dans le cache Steam de ce PC : lance-le une fois via Steam",
           'st_missing_title': "{title} n'est pas encore dans le cache Steam de ce PC",
           'st_missing_body': "Steam n'enregistre la liste des succès d'un jeu qu'une fois le jeu lancé via "
                              "Steam sur cette machine - le posséder ou l'installer ne suffit pas. Lance-le une "
                              "fois (le menu principal suffit), quitte, et il apparaît ici en moins d'une "
                              "minute. Pas ton jeu ? Masque-le avec la × de son bouton.",
           'st_missing_file': 'Fichier cherché : <Steam>/appcache/stats/UserGameStatsSchema_{appid}.bin',
           'st_sort': 'Trier', 'st_by_rarity': 'par rareté', 'st_by_zone': 'par zone', 'st_missable': 'ratable',
           'st_got': 'Succès débloqués', 'st_got_show': 'afficher', 'st_got_hide': 'masquer',
           'st_sec': 'Succès cachés', 'st_sec_veil': 'voiler', 'st_sec_reveal': 'révéler',
           'st_zone_left': '{left} à faire', 'st_zone_done_n': '{done}/{total} faits',
           'st_zones_done': 'Plus rien à faire dans', 'st_any': 'partout',
           'st_zone_note': "Un succès lié à plusieurs cartes apparaît sous chacune d'elles.",
           'st_note': 'Lu depuis le cache Steam local : il se met à jour quand Steam synchronise les '
                      'stats du jeu (en général tout de suite, parfois seulement à la fermeture du jeu).',}
}

# Challenge categories, game data (English) -> French
CATEGORIES = {'Enemies': 'Ennemis',
             'Elemental': 'Élémentaire',
             'Loot': 'Butin',
             'Money and Trading': 'Argent',
             'Vehicle': 'Véhicule',
             'Health and Recovery': 'Santé',
             'Grenades': 'Grenades',
             'Shields': 'Boucliers',
             'Rocket Launcher': 'Lance-roquettes',
             'Sniper Rifle': 'Fusil de précision',
             'Assault Rifle': "Fusil d'assaut", 'SMG': 'Mitraillette',
             'Shotgun': 'Fusil à pompe',
             'Pistol': 'Pistolet',
             'Melee': 'Corps à corps',
             'General Combat': 'Combat général',
             'Miscellaneous': 'Divers'}


def set_lang(value: Optional[str]) -> str:
    """'fr'/'francais'/'f' -> French, anything else -> English."""
    global LANG
    if value is None:
        return LANG
    LANG = 'fr' if str(value).strip().lower().startswith(('f', 'fran')) else 'en'
    return LANG


def t(key: str, **kw: Any) -> str:
    table = T.get(LANG) or T['en']
    text = table.get(key) or T['en'].get(key) or key
    return text.format(**kw) if kw else text


def category(name: str) -> str:
    if LANG != 'fr':
        return name
    return CATEGORIES.get(name, name)
