#!/usr/bin/env python3
"""
Live surfaces for the Borderlands 2 "Challenge Accepted" tracker.

One 2-second save watcher feeds three ways to watch progress *while playing*:

  --overlay        always-on-top borderless HUD (tkinter, stdlib only)
  --serve PORT     local web dashboard - phone, tablet or second monitor
  --hud            redraws in place in this console window

Examples:
  bl2_live.py --overlay                  # HUD pinned over the game
  bl2_live.py --overlay --serve 8788     # HUD + web dashboard at the same time
  bl2_live.py --serve 8788 --lan         # dashboard reachable from your phone
  bl2_live.py --hud                      # plain console view

Reading only: nothing here ever writes to the save file.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bl2_ca  # noqa: E402  (same folder, reuses analyze/delta/snapshot)
import i18n  # noqa: E402
import steam_achievements  # noqa: E402
import bl2_details  # noqa: E402
import bl1_details  # noqa: E402
import bl1_save  # noqa: E402
import bl2_places  # noqa: E402
import zone_now  # noqa: E402
import other_challenges  # noqa: E402

# Steam's CDN has no icon for a few Borderlands 4 DLC achievements (they answer 404): show a plate
_SVG_PLATE = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
              "<rect width='64' height='64' rx='8' fill='#181510' stroke='#c9973a' stroke-width='3'/>"
              "<text x='32' y='45' font-size='34' text-anchor='middle' fill='#ffc400'"
              " font-family='Impact,Arial Black,sans-serif'>?</text></svg>")
ICON_FALLBACK = 'data:image/svg+xml;utf8,' + urllib.parse.quote(_SVG_PLATE, safe='')


_SPLASH_SUBS: Dict[str, List[str]] = {
    'fr': [
        'Boulet certifié, diplômé des stands de tir',
        'Tue mal, meurt souvent, recommence avec le sourire',
        'Sac à viande recyclable',
        'Le seul héros que sa propre bande a essayé de vendre aux bandits',
        'Sa mère pleure encore. De soulagement.',
        'Gagne sa vie en vidant des chargeurs et des estomacs',
        'Zéro neurone, deux gros flingues',
        "Pas la moitié d'un abruti — le quart",
        'Sert à prouver que le respawn a ses limites',
        'Vomi de Pandore, ferait peur à un Psycho',
        'Sa tête sur une pique vaudrait moins cher que son cadavre',
        'Tue avec style, réfléchit sans',
        'Rien dans le crâne, tout dans le chargeur',
        'Son jeu de tir préféré : le sien',
        'Prodige de la gâchette, abruti du pouce',
        'Marche sur les cadavres, trébuche sur le sien depuis douze ans',
        'La honte de son clan, la joie du croque-mort',
        "« Vivre sans regrets » : il a l'embarras du choix",
        'Sa gâchette a plus de cervelle que lui',
        'Laisse des traînées rouges partout, et pas que celles de ses victimes',
        'Une erreur médicale qui marche',
        'Une légende ? Non. Une statistique.',
        'Danger pour ses ennemis… et surtout pour ses alliés',
        'Le genre de type que les bandits utilisent comme appât',
        "Boulet de l'espace, champion intergalactique de la mauvaise décision",
        'Saigne plus vite que son chargeur ne se vide',
        'Sa cervelle : un étang sans vie',
        'Cherche sa dignité dans les latrines de Pandore',
        'Meurt comme il vit : mal, et en gênant tout le monde',
        'Sa tombe récupérera plus de plomb que son casque',
        'Le boulet dont même les Skags ne veulent pas',
        'Sa pierre tombale est déjà commandée. En avance.',
        'Doigte-cul diplômé, mention très bien en doigté douteux',
        'Doigte-cul de compétition, entraîné sur des Skags endormis',
        "Amoureux d'Elie, Elie n'a rien demandé",
        "Amoureux d'Elie et fier de l'être — Elie, moins",
        "Elie et lui, une histoire d'amour que personne n'a demandée",
        "Grosse merde finie, bon à rien sauf à se faire tuer",
        "Aussi utile qu'un préservatif troué",
        "Vidé de toute dignité, rempli de mauvaises décisions",
        "Pue la bière tiède et la trouille",
        "Bourré de plomb depuis sa naissance, ça explique tout",
        "Un trou à balles avec un permis de conduire",
        "Même les Skags de Pandore le regardent de haut",
        "Foutue lavette, bon qu'à bouffer les restes des autres",
        "Sa mère a demandé un remboursement",
        "Merde molle au goût de regrets",
        "Erreur de la nature, fierté du cimetière",
        "Se branle la cervelle et tire à côté",
        'Putain de boulet, certificat garanti à vie',
        'Connard fini, tireur médiocre',
        'Grosse merde ambulante… mais qui bouge encore',
        'Sa gueule ferait vomir un Skag crevé',
        'Il pue la mort et la trouille — surtout la trouille',
        "Bande de bras cassés, et lui c'est le chef",
        'Élevé au jus de cadavre et à la mauvaise foi',
        'De la viande à balles avec un ego surdimensionné',
        'Boufferait sa propre merde pour un flingue de plus',
        "Putain de raté — même sa mère l'a refourgué",
        'Merde séchée au soleil de Pandore',
        'Crétin patenté, danger public diplômé',
    ],
    'en': [
        'Certified dumbass, graduated from the range dumpster',
        'Kills badly, dies often, comes back grinning',
        'Recyclable meat sack',
        'The first hero his own crew tried to sell to the bandits',
        'His mother still cries. From relief.',
        'Makes a living emptying magazines and stomachs',
        'Zero brains, two big guns',
        'Not the sharpest knife — not even a spoon',
        'Proof that respawn has limits',
        "Pandora's finest vomit, scared all the Psychos",
        'His head on a spike would earn less than his corpse',
        'Kills with style, thinks without',
        'Nothing in his skull, everything in the magazine',
        'Favorite shooter: himself',
        'Trigger prodigy, idiot thumb',
        'Walks on corpses, trips on his own for twelve years',
        'The shame of his clan, the joy of the undertaker',
        '"Live without regrets" — plenty to pick from',
        'His trigger has more brains than he does',
        'Leaves red smears everywhere — not just from victims',
        'A medical error that walks',
        'A legend? No. A statistic.',
        'Danger to enemies… and mostly to his allies',
        'The kind of guy bandits use as bait',
        'Space idiot, intergalactic champion of bad decisions',
        'Bleeds faster than his magazine empties',
        'His brain: a lifeless pond',
        "Looking for his dignity in Pandora's outhouses",
        "Dies like he lives: badly, and in everyone's way",
        'His grave will collect more lead than his helmet',
        "The dumbass even the Skags won't eat",
        'His headstone is already ordered. In advance.',
        'Butt-fingerer, honours degree in questionable touch',
        'Competitive butt-fingerer, trained on sleeping Skags',
        "Elie's lover — Elie never asked for this",
        'In love with Elie and proud of it — Elie, less so',
        'Elie and him: a love story nobody asked for',
        "Total piece of shit, good only for getting killed",
        "About as useful as a torn condom",
        "Hollowed out of dignity, stuffed with bad calls",
        "Smells like warm beer and fear",
        "Full of lead since birth — explains everything",
        "A bullet hole with a driver's licence",
        "Even Pandora's Skags look down on him",
        "Lazy fuck, only good for eating leftovers",
        "His mother asked for a refund",
        "Soft shit that tastes of regret",
        "A mistake of nature, the graveyard's pride",
        "Jerks his brain and misses the shot",
        'Fucking idiot, certified for life',
        'Useless bastard, mediocre aim',
        'A walking pile of shit that still somehow moves',
        'Face that would make a dead Skag puke',
        'Smells like death and fear — mostly fear',
        "A bunch of screw-ups, and he's their leader",
        'Cannon fodder with an oversized ego',
        'Would eat his own shit for one more gun',
        'Goddamn loser — even his mother sold him',
        'Dried-up shit baked under the Pandora sun',
        'Certified moron, licensed public hazard',
    ],
}
_FRIENDS_CACHE: Dict[str, Dict[str, str]] = {}
_BESTPIG_FALLBACK = {'76561197972300305'}       # ---=[BestPig]=--- (Steam friend)


def _steam_friends() -> Dict[str, str]:
    """steamid64 -> persona name, from Steam's local friend cache (friendstore_playercache)."""
    if _FRIENDS_CACHE:
        return _FRIENDS_CACHE.get('m', {})
    out: Dict[str, str] = {}
    bases = [os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), r'C:\Program Files']
    for base in bases:
        ud = os.path.join(base, 'Steam', 'userdata')
        if not os.path.isdir(ud):
            continue
        try:
            subs = os.listdir(ud)
        except OSError:
            continue
        for sub in subs:
            p = os.path.join(ud, sub, 'config', 'localconfig.vdf')
            if not os.path.exists(p):
                continue
            try:
                txt = open(p, 'r', encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            m = re.search(r'"friendstore_playercache"\s*"\[(.*?)\]"', txt, re.S)
            if not m:
                continue
            blob = m.group(1).replace('\\"', '"').replace('\\\\', '\\')
            try:
                for ent in json.loads('[' + blob + ']'):
                    sid = str(ent.get('steamid') or '')
                    nm = str(ent.get('persona_name') or '')
                    if len(sid) == 17 and nm:
                        out[sid] = nm
            except Exception:
                pass
    _FRIENDS_CACHE['m'] = out
    return out


def _is_bestpig(who: str) -> bool:
    who = (who or '').strip()
    if not who:
        return False
    if who in _BESTPIG_FALLBACK:
        return True
    nm = _steam_friends().get(who, '')
    if not nm:
        sid, per = _steam_login()
        if who == sid:
            nm = per
    return 'bestpig' in nm.lower()


_SPLASH_FAT: Dict[str, List[str]] = {
    'fr': [
        "Connaisseur de filles rondes, expert en rondeurs qui débordent",
        "Grand amateur de filles rondes — la rondeur avant tout",
        "Les filles rondes, c'est son créneau",
        "Il aime les filles rondes ; elles, elles ne savent pas pourquoi",
        "Collectionneur de rondeurs certifiées",
        "Il préfère les courbes aux lignes droites",
        "Expert en rondeurs : son cœur penche pour les filles rondes",
        "Un faible pour les filles rondes — la gravité est son alliée",
    ],
    'en': [
        "Enjoyer of fat girls, certified connoisseur of roundness",
        "Connoisseur of round girls — roundness above all",
        "Fat girls are his niche",
        "Loves fat girls, and fat girls have no idea why",
        "Collector of certified curves",
        "Prefers curves to straight lines",
        "The roundest heart for round girls",
        "A weakness for round girls — gravity is his ally",
    ],
}
_last_sub = [None]


def _splash_sub(viewer: str = '') -> str:
    """Random (or viewer-targeted) subtitle for the intro splash.

    Viewer = SteamID64 (?who=<id>, else the Steam account logged in on this PC):
    BestPig (by id or by name in the local friend cache / loginusers.vdf) gets a
    fat-girl reference 1 load in 3; everybody else never does.
    """
    lang = i18n.LANG if i18n.LANG in _SPLASH_SUBS else 'en'
    if _is_bestpig(viewer) and random.random() < 1.0 / 3.0:
        pool = _SPLASH_FAT.get(lang) or _SPLASH_FAT['en']
    else:
        pool = _SPLASH_SUBS.get(lang) or _SPLASH_SUBS['en']
    pick = pool[0]
    for _ in range(4):
        pick = random.choice(pool)
        if pick != _last_sub[0] or len(pool) == 1:
            break
    _last_sub[0] = pick
    return pick


def _steam_login() -> Tuple[str, str]:
    """(steamid64, PersonaName) of the Steam account logged in on this PC (loginusers.vdf)."""
    bases = [os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), r'C:\Program Files']
    for base in bases:
        p = os.path.join(base, 'Steam', 'config', 'loginusers.vdf')
        if not os.path.exists(p):
            continue
        try:
            txt = open(p, 'r', encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        best = ('', '')
        for m in re.finditer(r'"(\d{17})"\s*\{(.*?)\}', txt, re.S):
            sid, body = m.group(1), m.group(2)
            pm = re.search(r'"PersonaName"\s*"([^"]*)"', body)
            if not pm:
                continue
            if re.search(r'"MostRecent"\s*"1"', body):
                return sid, pm.group(1).strip()
            if not best[0]:
                best = (sid, pm.group(1).strip())
        if best[0]:
            return best
    return '', ''


def _steam_persona() -> str:
    """Steam profile name (PersonaName) of the most recent login."""
    return _steam_login()[1]

PAGE_HEAD = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<noscript><meta http-equiv="refresh" content="{refresh}"></noscript>
<meta name="theme-color" content="#0b0d10">
<title>{title}</title>
<style>
 :root{{--bg:#0b0d10;--panel:#14181d;--panel2:#1a1f26;--line:#262c35;--fg:#e6e9ee;--dim:#8b94a1;
   --accent:#f5b82e;--accent2:#ff7a1a;--ok:#4ade80;--warn:#f5b82e;--bad:#f87171;--info:#60a5fa;
   --r:14px;--gap:14px}}
 *{{box-sizing:border-box}}
 html{{font-size:15px}}
 body{{margin:0;min-height:100vh;color:var(--fg);
   background:radial-gradient(1200px 600px at 10% -10%,#2a1f0a 0%,transparent 60%),
              radial-gradient(900px 500px at 110% 0%,#0d1f33 0%,transparent 55%),var(--bg);
   font:1rem/1.45 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",Ubuntu,sans-serif;
   -webkit-font-smoothing:antialiased}}
 .wrap{{max-width:1500px;margin:0 auto;padding:22px 16px 40px}}
 .num{{font-variant-numeric:tabular-nums}}
 header.top{{display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin-bottom:18px}}
 .ring{{--p:0;width:96px;height:96px;border-radius:50%;flex:none;display:grid;place-items:center;
   background:conic-gradient(var(--accent) calc(var(--p)*1%),var(--line) 0)}}
 .ring b{{width:76px;height:76px;border-radius:50%;background:var(--bg);display:grid;place-items:center;
   font-size:1.25rem;font-weight:700}}
 .ttl{{flex:1;min-width:220px}}
 h1{{margin:0;font-size:1.6rem;letter-spacing:.01em;font-weight:800;
   background:linear-gradient(90deg,var(--accent),var(--accent2));-webkit-background-clip:text;
   background-clip:text;color:transparent}}
 .who{{display:flex;gap:8px;flex-wrap:wrap;margin-top:6px}}
 .chip{{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;
   background:var(--panel2);border:1px solid var(--line);color:var(--dim);font-size:.82rem;white-space:nowrap}}
 .chip strong{{color:var(--fg);font-weight:600}}
 .live{{color:var(--ok)}} .live::before{{content:"";width:8px;height:8px;border-radius:50%;background:currentColor;
   box-shadow:0 0 0 0 currentColor;animation:pulse 2s infinite}}
 .live.off{{color:var(--bad)}} .live.off::before{{animation:none}}
 @keyframes pulse{{0%{{box-shadow:0 0 0 0 rgba(74,222,128,.6)}}70%{{box-shadow:0 0 0 8px rgba(74,222,128,0)}}100%{{box-shadow:0 0 0 0 rgba(74,222,128,0)}}}}
 .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:var(--gap);margin-bottom:var(--gap)}}
 .stat{{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:12px 14px}}
 .stat .v{{font-size:1.9rem;font-weight:800;line-height:1.1}}
 .stat .k{{color:var(--dim);font-size:.8rem;text-transform:uppercase;letter-spacing:.06em}}
 .stat.ok .v{{color:var(--ok)}} .stat.warn .v{{color:var(--warn)}} .stat.info .v{{color:var(--info)}}
 .big{{height:12px;background:var(--line);border-radius:999px;overflow:hidden;margin:4px 0 6px}}
 .big>i,.bar>i{{display:block;height:100%;border-radius:inherit;
   background:linear-gradient(90deg,var(--accent2),var(--accent));transition:width .6s ease}}
 .sub{{color:var(--dim);font-size:.85rem;margin-bottom:22px}}
 section{{margin-top:26px}}
 h2{{font-size:.85rem;text-transform:uppercase;letter-spacing:.09em;color:var(--dim);margin:0 0 10px;
   display:flex;align-items:center;gap:8px}}
 h2 .count{{background:var(--panel2);border:1px solid var(--line);color:var(--fg);border-radius:999px;
   padding:0 8px;font-size:.78rem;letter-spacing:0}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:var(--gap)}}
 .card{{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:12px 14px;
   display:flex;flex-direction:column;gap:6px;min-width:0}}
 .card .row{{display:flex;justify-content:space-between;align-items:baseline;gap:10px}}
 .card .name{{font-weight:650;overflow:hidden;text-overflow:ellipsis}}
 .card .val{{color:var(--dim);font-size:.85rem;white-space:nowrap}}
 .card .val strong{{color:var(--fg)}}
 .card .obj{{color:var(--dim);font-size:.85rem}}
 .card .cat{{align-self:flex-start;font-size:.72rem;padding:1px 8px;border-radius:999px;
   background:rgba(96,165,250,.12);color:var(--info);border:1px solid rgba(96,165,250,.25)}}
 .bar{{height:6px;background:var(--line);border-radius:999px;overflow:hidden}}
 .card.near{{border-color:rgba(245,184,46,.45)}}
 .card.lock{{border-color:rgba(245,184,46,.5);background:linear-gradient(180deg,rgba(245,184,46,.07),var(--panel))}}
 .card.lock .why{{font-size:.85rem;color:var(--warn)}}
 .step{{background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:8px 10px;
   display:flex;flex-direction:column;gap:5px}}
 .step .lbl{{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--dim);
   display:flex;align-items:center;gap:7px}}
 .step .n{{width:18px;height:18px;border-radius:50%;display:grid;place-items:center;font-size:.7rem;
   font-weight:700;background:var(--line);color:var(--fg)}}
 .step .ssub{{font-size:.85rem;color:var(--dim)}} .step .ssub strong{{color:var(--fg)}}
 .step .st{{font-size:.8rem;color:var(--dim)}}
 .step.blk{{border-color:rgba(245,184,46,.45)}} .step.blk .n{{background:var(--warn);color:#1a1200}}
 .step.blk .bar>i{{background:var(--warn)}} .step.blk .st{{color:var(--warn)}}
 .step.done .n{{background:var(--ok);color:#04210f}} .step.done .bar>i{{background:var(--ok)}}
 .step.done .st{{color:var(--ok)}}
 .card.area{{opacity:.75;border-style:dashed}}
 .badge{{font-size:.8em;margin-right:2px}}
 .alert{{border-radius:var(--r);padding:10px 14px;font-size:.9rem}}
 .alert.bad{{background:rgba(248,113,113,.1);border:1px solid rgba(248,113,113,.35);color:var(--bad)}}
 .alert.ok{{background:rgba(74,222,128,.1);border:1px solid rgba(74,222,128,.35);color:var(--ok);font-weight:600}}
 .last{{background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--ok);
   border-radius:var(--r);padding:10px 14px;font-size:.9rem}}
 .last .k{{color:var(--dim);margin-right:8px}}
 .stale{{color:var(--bad)}}
 .note{{color:var(--dim);font-size:.75rem;margin-top:30px;text-align:center}}
 /* tabs: the active one lives on .wrap (outside the live-patched #t), so refreshes keep it */
 .tabs{{display:flex;gap:6px;margin-bottom:18px;border-bottom:1px solid var(--line);flex-wrap:wrap}}
 .tab{{display:inline-flex;align-items:center;gap:8px;padding:9px 16px;margin-bottom:-1px;color:var(--dim);
   text-decoration:none;font-weight:600;border:1px solid transparent;border-radius:10px 10px 0 0}}
 .tab:hover{{color:var(--fg)}}
 .tab .count{{background:var(--panel2);border:1px solid var(--line);color:var(--fg);border-radius:999px;
   padding:0 8px;font-size:.78rem;font-weight:500}}
 .wrap[data-tab=challenges] .tab[data-t=challenges],.wrap[data-tab=steam] .tab[data-t=steam]{{
   color:var(--fg);background:var(--panel);border-color:var(--line);border-bottom-color:var(--panel)}}
 .wrap[data-tab=challenges] .tab[data-t=challenges]{{box-shadow:inset 0 2px 0 var(--accent)}}
 .wrap{{--g1:var(--info);--g2:#93c5fd;--gbg:#0d1f33}}
 .wrap[data-tab=steam] .tab[data-t=steam]{{box-shadow:inset 0 2px 0 var(--g1)}}
 .wrap[data-tab=challenges] .p-steam,.wrap[data-tab=steam] .p-challenges{{display:none}}
 .chars{{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:14px 0}}
 .chars .k{{color:var(--dim);font-size:.82rem;margin-right:2px}}
 .chars a.chip{{text-decoration:none}} .chars a.chip:hover{{color:var(--fg)}}
 .chars a.chip.on{{border-color:var(--g1);background:color-mix(in srgb,var(--g1) 14%,transparent);color:var(--fg)}}
 .det{{margin-top:2px}}
 .det>summary{{cursor:pointer;list-style:none;display:inline-flex;align-items:center;gap:6px;font-size:.8rem;
   font-weight:600;color:var(--g2);padding:3px 10px;border:1px solid var(--line);border-radius:999px;
   background:var(--panel2);user-select:none}}
 .det>summary::-webkit-details-marker{{display:none}}
 .det>summary::before{{content:'▸';transition:transform .15s}}
 .det[open]>summary::before{{transform:rotate(90deg)}}
 .det>summary:hover{{color:var(--fg)}}
 .det ul{{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:3px;
   max-height:320px;overflow:auto}}
 .det li{{font-size:.85rem;display:flex;gap:7px;align-items:baseline;flex-wrap:wrap}}
 .det li .mk{{width:1.1em;flex:none;text-align:center;font-weight:700}}
 .det li.done{{color:var(--dim)}} .det li.done .mk{{color:var(--ok)}}
 .det li.todo .mk{{color:var(--bad)}} .det li.failed .mk,.det li.active .mk,.det li.ready .mk{{color:var(--warn)}}
 .det li .st{{font-size:.72rem;color:var(--warn)}}
 .det li .pl{{flex-basis:100%;padding-left:1.8em;font-size:.76rem;color:var(--dim)}}
 .det .dnote{{font-size:.76rem;color:var(--dim);margin:6px 0 0;line-height:1.4}}
 /* every game now has a Challenges tab: only the tab switch hides a pane */
 .p-steam .ring{{background:conic-gradient(var(--g1) calc(var(--p)*1%),var(--line) 0)}}
 .p-steam h1{{background-image:linear-gradient(90deg,var(--g2),var(--g1))}}
 .p-steam .big>i{{background:linear-gradient(90deg,var(--g1),var(--g2))}}
 .p-steam .stat.info .v{{color:var(--g1)}} .p-steam .stat.warn .v{{color:var(--g2)}}
 .p-steam .tag.zone{{color:var(--g2);border-color:color-mix(in srgb,var(--g2) 35%,transparent);
   background:color-mix(in srgb,var(--g2) 8%,transparent)}}
 .p-steam .ach .where{{color:var(--g2)}}
 .hero{{position:relative;overflow:hidden;min-height:150px;padding:18px 22px;border-radius:var(--r);
   border:1px solid var(--line);background:var(--panel) center 30%/cover no-repeat;transition:background-image .3s}}
 .hero::before{{content:"";position:absolute;inset:0;pointer-events:none;
   background:linear-gradient(90deg,rgba(11,13,16,.94) 0%,rgba(11,13,16,.78) 45%,rgba(11,13,16,.2) 100%)}}
 .hero>*{{position:relative}}
 .hero .logo{{height:96px;max-width:min(380px,60vw);object-fit:contain;object-position:left center;flex:none;
   filter:drop-shadow(0 4px 14px rgba(0,0,0,.7))}}
 .hero h1{{font-size:1.15rem}}
 .hero .ring b{{background:rgba(11,13,16,.92)}}
 .ach{{flex-direction:row;align-items:flex-start;gap:12px}}
 .ach .ico{{width:56px;height:56px;border-radius:8px;flex:none;background:var(--line);object-fit:cover}}
 .ach .body{{display:flex;flex-direction:column;gap:5px;min-width:0;flex:1}}
 .ach .name{{white-space:normal}}
 .ach .tags{{display:flex;gap:6px;flex-wrap:wrap}}
 .ach .body>.tag{{align-self:flex-start}}
 .tag{{font-size:.72rem;padding:1px 8px;border-radius:999px;background:var(--panel2);
   border:1px solid var(--line);color:var(--dim);white-space:nowrap}}
 .tag.rare{{color:var(--accent);border-color:rgba(245,184,46,.4);background:rgba(245,184,46,.08)}}
 .tag.hid{{color:#c4b5fd;border-color:rgba(196,181,253,.35);background:rgba(196,181,253,.08)}}
 .tag.when{{color:var(--ok);border-color:rgba(74,222,128,.3);background:rgba(74,222,128,.07)}}
 .tag.link{{color:var(--accent);border-color:rgba(245,184,46,.4)}}
 .ach.locked .ico{{filter:grayscale(1);opacity:.75}}
 .ach.got{{border-color:rgba(74,222,128,.22)}}
 .ach.secret{{border-color:rgba(196,181,253,.35);cursor:pointer;outline:none}}
 .ach.secret .spoil{{filter:blur(6px);transition:filter .2s ease;user-select:none}}
 .ach.secret .ico{{filter:grayscale(1) blur(4px);transition:filter .2s ease}}
 .ach.secret:hover .spoil,.ach.secret:focus .spoil,.ach.secret:focus-within .spoil{{filter:none;user-select:auto}}
 .ach.secret:hover .ico,.ach.secret:focus .ico{{filter:grayscale(1)}}
 /* data-sec=1 (the "reveal" switch): every hidden card shown in clear, no hover needed */
 .wrap[data-sec="1"] .ach.secret{{cursor:default}}
 .wrap[data-sec="1"] .ach.secret .spoil{{filter:none;user-select:auto}}
 .wrap[data-sec="1"] .ach.secret .ico{{filter:grayscale(1)}}
 .wrap[data-sec="0"] .seg a[data-sec="0"],.wrap[data-sec="1"] .seg a[data-sec="1"]{{
   background:var(--g1);color:#0b0d10;font-weight:600}}
 .wrap[data-hid="0"] .seg a[data-h="0"],.wrap[data-hid="1"] .seg a[data-h="1"]{{
   background:var(--g1);color:#0b0d10;font-weight:600}}
 /* hide the finished challenges (Challenges tab switch) */
 .wrap[data-hid="1"] .p-challenges .card.got,
 .wrap[data-hid="1"] .p-challenges section.allgot{{display:none}}
 .seg{{display:inline-flex;align-items:center;gap:4px;margin:4px 8px 0 0;padding:3px;border-radius:999px;
   background:var(--panel);border:1px solid var(--line);font-size:.85rem}}
 .seg .k{{color:var(--dim);padding:0 8px 0 10px}}
 .seg a{{color:var(--dim);text-decoration:none;padding:4px 12px;border-radius:999px}}
 .seg a:hover{{color:var(--fg)}}
 .wrap[data-sort=rarity] .seg a[data-s=rarity],.wrap[data-sort=zone] .seg a[data-s=zone]{{
   background:var(--g1);color:#0b0d10;font-weight:600}}
 .wrap[data-got="1"] .seg a[data-o="1"],.wrap[data-got="0"] .seg a[data-o="0"]{{
   background:var(--g1);color:#0b0d10;font-weight:600}}
 .wrap[data-got="0"] .v-got{{display:none}}
 .wrap[data-sort=rarity] .v-zone,.wrap[data-sort=zone] .v-rarity{{display:none}}
 .ach .where{{font-size:.85rem;color:var(--accent)}}
 .zbar{{display:flex;align-items:center;flex-wrap:wrap;gap:10px 14px;margin:16px 0 12px;padding:10px 14px;
   border-radius:var(--r);background:color-mix(in srgb,var(--ok) 7%,var(--panel));
   border:1px solid color-mix(in srgb,var(--ok) 38%,transparent)}}
 .zbar .k,.zbar .dim{{color:var(--dim);font-size:.85rem}} .zbar .seg{{margin:0 0 0 auto}}
 .wrap[data-only="0"] .seg a[data-z="0"],.wrap[data-only="1"] .seg a[data-z="1"]{{
   background:var(--ok);color:#0b0d10;font-weight:600}}
 .card.here:not(.got){{border-color:var(--ok);box-shadow:0 0 0 1px var(--ok),0 0 18px rgba(74,222,128,.16)}}
 .wrap[data-only="1"] .z-on .card:not(.here),.wrap[data-only="1"] .z-on .nohere{{display:none}}
 .wrap[data-only="1"] .z-on section>h2>.count{{display:none}}
 .wrap[data-only="1"] .z-on .zones section>h2>.count{{display:inline}}
 .tag.zone{{color:var(--info);border-color:rgba(96,165,250,.3);background:rgba(96,165,250,.08)}}
 .tag.miss{{color:var(--bad);border-color:rgba(248,113,113,.4);background:rgba(248,113,113,.08);font-weight:600}}
 .tag.dlc{{color:#c4b5fd;border-color:rgba(196,181,253,.35)}}
 .zones{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:var(--gap);
   align-items:start;margin-top:18px}}
 .zones section{{margin:0;background:rgba(255,255,255,.015);border:1px solid var(--line);border-radius:var(--r);
   padding:12px}}
 .zones section h2{{flex-wrap:wrap}}
 .zones .grid{{grid-template-columns:1fr}}
 @media (max-width:520px){{ .zones{{grid-template-columns:1fr}} }}
 .games{{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:18px}}
 .gpill{{display:inline-flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;text-decoration:none;
   color:var(--dim);background:var(--panel);border:1px solid var(--line);font-size:.88rem;font-weight:600}}
 .gpill:hover{{color:var(--fg)}}
 .gpill .num{{font-weight:500;font-size:.78rem;color:var(--dim)}}
 .gpill::before{{content:"";width:9px;height:9px;border-radius:50%;background:var(--dot,var(--dim))}}
 .gpill.on{{color:#0b0d10;background:var(--g1);border-color:var(--g1)}} .gpill.on .num{{color:#0b0d10}}
 .gpill.on::before{{background:#0b0d10}}
 .ghide{{margin-left:2px;width:18px;height:18px;border-radius:50%;display:grid;place-items:center;font-size:.9rem;
   line-height:1;opacity:0;transition:opacity .15s}}
 .gpill:hover .ghide,.gpill:focus-visible .ghide{{opacity:.65}} .ghide:hover{{opacity:1!important;background:rgba(0,0,0,.25)}}
 @media (hover:none){{ .ghide{{opacity:.5}} }}
 .gmiss{{opacity:.55;border-style:dashed}} .gmiss:hover,.gmiss.on{{opacity:1}}
 .gmiss::before{{background:var(--dim)}}
 .alert.info{{background:color-mix(in srgb,var(--g1) 9%,transparent);border:1px solid
   color-mix(in srgb,var(--g1) 40%,transparent);color:var(--fg)}}
 .alert.info p{{margin:6px 0 0}} .alert .dim{{color:var(--dim);font-size:.82rem}}
 .gunhide{{display:none;border-style:dashed;font-weight:500}} .gunhide::before{{display:none}}
 .gpill.full{{border-color:rgba(74,222,128,.45)}}
 .zdone{{display:flex;gap:6px;flex-wrap:wrap;align-items:center;color:var(--dim);font-size:.85rem}}
 .hint{{text-transform:none;letter-spacing:0;font-size:.8rem;color:var(--dim);font-weight:400}}
 @media (max-width:520px){{ .grid{{grid-template-columns:1fr}} .ring{{width:76px;height:76px}}
   .ring b{{width:60px;height:60px;font-size:1rem}} h1{{font-size:1.3rem}} .stat .v{{font-size:1.5rem}} }}
 @media (min-width:1700px){{ html{{font-size:18px}} .wrap{{max-width:2000px}} }}
 @media (min-width:2400px){{ html{{font-size:22px}} .wrap{{max-width:2800px}} }}
 @media (prefers-reduced-motion:reduce){{ *{{animation:none!important;transition:none!important}} }}
{theme_css}
</style></head><body><div class="wrap" id="w" data-tab="{tab}" data-sort="{sort}" data-game="{game}" data-char="{char}" data-only="{only}" data-got="{got}" data-sec="{sec}" data-hid="{hid}" data-theme="{theme}">
<div id="t">{body}</div>
<p class="sub" id="s" hidden>{sub}</p>
<p class="note"><span class="chip live" id="live">{live}</span> &nbsp;<span id="n">{note}</span> &nbsp;<a class="chip thm" id="th" href="#" role="button"><span id="thl">{theme_label}</span></a></p>
</div>
{splash}
<script>
/* Progressive enhancement only: if this fails, the server-rendered content
   plus the meta refresh above keep the page live anyway. */
(function () {{
  // The meta refresh sits in <noscript>, so with JS on the page never reloads:
  // it is patched in place, touching only the nodes whose content changed.
  function morph(from, to) {{
    if (from.nodeType !== to.nodeType || from.nodeName !== to.nodeName) {{
      from.replaceWith(to.cloneNode(true)); return;
    }}
    if (from.nodeType === 3) {{ if (from.data !== to.data) from.data = to.data; return; }}
    if (from.nodeType !== 1) return;
    for (const a of Array.from(from.attributes))
      if (!to.hasAttribute(a.name) && !(a.name === 'open' && from.nodeName === 'DETAILS')) from.removeAttribute(a.name);
    for (const a of Array.from(to.attributes))
      if (from.getAttribute(a.name) !== a.value) from.setAttribute(a.name, a.value);
    const fk = Array.from(from.childNodes), tk = Array.from(to.childNodes);
    for (let i = 0; i < tk.length; i++) {{
      if (i < fk.length) morph(fk[i], tk[i]); else from.appendChild(tk[i].cloneNode(true));
    }}
    for (let i = tk.length; i < fk.length; i++) fk[i].remove();
  }}
  var wrap = document.getElementById('w');
  var q = new URLSearchParams(location.search);
  var whoQ = q.get('who') || '';
  try {{   // the skin switch: ?theme=0/1 wins, else the device remembers
    if (q.has('theme')) localStorage.setItem('bl2.theme', wrap.dataset.theme);
    else if (localStorage.getItem('bl2.theme') === '0' && wrap.dataset.theme !== '0') {{
      q.set('theme', '0'); q.set('tab', wrap.dataset.tab); q.set('game', wrap.dataset.game || '');
      location.replace('?' + q.toString()); return;
    }}
  }} catch (e) {{}}
  function thLabel() {{ var el = document.getElementById('thl'); if (el) el.textContent = wrap.dataset.theme === '0' ? {theme_off_js} : {theme_on_js}; }}
  thLabel();
  var sp0 = document.getElementById('splash');
  if (sp0) setTimeout(function () {{ if (sp0.parentNode) sp0.parentNode.removeChild(sp0); }}, 3450);
  document.addEventListener('click', function (ev) {{
    var b = ev.target.closest && ev.target.closest('#th');
    if (!b) return;
    ev.preventDefault();
    var next = wrap.dataset.theme === '0' ? '1' : '0';
    try {{ localStorage.setItem('bl2.theme', next); }} catch (e) {{}}
    var p = new URLSearchParams(location.search);
    p.set('theme', next); p.set('tab', wrap.dataset.tab); p.set('game', wrap.dataset.game || '');
    ['sort', 'only', 'got', 'sec', 'char'].forEach(function (k) {{ if (wrap.dataset[k]) p.set(k, wrap.dataset[k]); }});
    location.search = '?' + p.toString();
  }});
  if (location.hash === '#steam' || location.hash === '#challenges') wrap.dataset.tab = location.hash.slice(1);
  try {{   // nothing in the address: reuse the last choices made on this device
    if (!q.has('sort') && localStorage.getItem('bl2.sort')) wrap.dataset.sort = localStorage.getItem('bl2.sort');
    if (!q.has('game') && localStorage.getItem('bl2.game')) wrap.dataset.game = localStorage.getItem('bl2.game');
    if (!q.has('only') && localStorage.getItem('bl2.only')) wrap.dataset.only = localStorage.getItem('bl2.only');
    if (!q.has('got') && localStorage.getItem('bl2.got')) wrap.dataset.got = localStorage.getItem('bl2.got');
    if (!q.has('sec') && localStorage.getItem('bl2.sec')) wrap.dataset.sec = localStorage.getItem('bl2.sec');
    if (!q.has('hid') && localStorage.getItem('bl2.hid')) wrap.dataset.hid = localStorage.getItem('bl2.hid');
  }} catch (e) {{}}
  var hideCss = document.createElement('style'); document.head.appendChild(hideCss);
  function hiddenGames() {{
    try {{ return JSON.parse(localStorage.getItem('bl2.hidden') || '[]'); }} catch (e) {{ return []; }}
  }}
  function setAddress() {{
    history.replaceState(null, '', '?tab=' + wrap.dataset.tab + '&sort=' + wrap.dataset.sort + '&game=' + wrap.dataset.game
                         + '&only=' + wrap.dataset.only + '&got=' + wrap.dataset.got
                         + '&sec=' + wrap.dataset.sec
                         + '&hid=' + wrap.dataset.hid
                         + (wrap.dataset.char ? '&char=' + encodeURIComponent(wrap.dataset.char) : '')
                         + (whoQ ? '&who=' + encodeURIComponent(whoQ) : ''));
  }}
  function selectGame(g) {{
    wrap.dataset.game = g;
    try {{ localStorage.setItem('bl2.game', g); }} catch (e) {{}}
    document.querySelectorAll('a.gpill[data-g]').forEach(function (x) {{ x.classList.toggle('on', x.dataset.g === g); }});
    setAddress();
    poll();
  }}
  function applyHidden() {{
    var h = hiddenGames().filter(function (g) {{ return /^[a-z0-9]+$/.test(g); }});
    hideCss.textContent = h.length ? h.map(function (g) {{ return 'a.gpill[data-g=' + g + ']'; }}).join(',')
      + '{{display:none}} .gunhide{{display:inline-flex}}' : '';
    if (h.indexOf(wrap.dataset.game) >= 0) {{           // the game on screen was just hidden: show another
      var next = Array.from(document.querySelectorAll('a.gpill[data-g]'))
        .map(function (x) {{ return x.dataset.g; }}).filter(function (g) {{ return h.indexOf(g) < 0; }});
      if (next.length) selectGame(next.indexOf('bl2') >= 0 ? 'bl2' : next[0]);
    }}
  }}
  document.addEventListener('click', function (ev) {{
    var hide = ev.target.closest && ev.target.closest('[data-hide],[data-unhide]');
    if (hide) {{
      ev.preventDefault(); ev.stopPropagation();
      var h = hiddenGames();
      if (hide.dataset.hide && h.indexOf(hide.dataset.hide) < 0) h.push(hide.dataset.hide);
      if (hide.hasAttribute('data-unhide')) h = [];
      try {{ localStorage.setItem('bl2.hidden', JSON.stringify(h)); }} catch (e) {{}}
      applyHidden(); return;
    }}
    var a = ev.target.closest && ev.target.closest('a[data-t],a[data-s],a[data-g],a[data-c],a[data-z],a[data-o],a[data-sec],a[data-h]');
    if (!a || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button) return;
    ev.preventDefault();
    if (a.dataset.t) wrap.dataset.tab = a.dataset.t;
    if (a.dataset.s) {{
      wrap.dataset.sort = a.dataset.s;
      try {{ localStorage.setItem('bl2.sort', a.dataset.s); }} catch (e) {{}}
    }}
    if (a.dataset.z) {{
      wrap.dataset.only = a.dataset.z;
      try {{ localStorage.setItem('bl2.only', a.dataset.z); }} catch (e) {{}}
    }}
    if (a.dataset.o) {{
      wrap.dataset.got = a.dataset.o;
      try {{ localStorage.setItem('bl2.got', a.dataset.o); }} catch (e) {{}}
    }}
    if (a.dataset.sec) {{
      wrap.dataset.sec = a.dataset.sec;
      try {{ localStorage.setItem('bl2.sec', a.dataset.sec); }} catch (e) {{}}
    }}
    if (a.dataset.h) {{
      wrap.dataset.hid = a.dataset.h;
      try {{ localStorage.setItem('bl2.hid', a.dataset.h); }} catch (e) {{}}
    }}
    if (a.dataset.g) {{ selectGame(a.dataset.g); return; }}
    if (a.hasAttribute('data-c')) {{ wrap.dataset.char = a.dataset.c; setAddress(); poll(); return; }}
    setAddress();
  }});
  var lastHtml = null;
  var live = document.getElementById('live'), fails = 0;
  var rtf = window.Intl && Intl.RelativeTimeFormat ? new Intl.RelativeTimeFormat(document.documentElement.lang, {{numeric:'auto'}}) : null;
  function ago() {{
    if (!rtf) return;
    document.querySelectorAll('[data-ts]').forEach(function (el) {{
      var ts = +el.dataset.ts; if (!ts) return;
      var d = Math.round(ts - Date.now() / 1000), a = Math.abs(d);
      el.textContent = a < 60 ? rtf.format(d, 'second') : a < 3600 ? rtf.format(Math.trunc(d / 60), 'minute')
        : a < 86400 ? rtf.format(Math.trunc(d / 3600), 'hour') : rtf.format(Math.trunc(d / 86400), 'day');
    }});
  }}
  ago(); setInterval(ago, 5000);
  var seenAch = {{}};
  function achSplash(nm, gkey) {{
    if (wrap.dataset.theme !== '1') return;
    var tp = document.getElementById('sp-tpl'); if (!tp) return;
    var old = document.getElementById('splash'); if (old && old.parentNode) old.parentNode.removeChild(old);
    var host = document.createElement('div'); host.innerHTML = tp.innerHTML.trim();
    var el = host.firstElementChild; if (!el) return;
    var k = el.querySelector('.sp-kick'); if (k) k.textContent = {sp_ach_js};
    var n = el.querySelector('.sp-name'); if (n) {{ n.textContent = nm; if (nm.length > 16) n.classList.add('long'); }}
    var sb = el.querySelector('.sp-sub'); if (sb) sb.textContent = (gkey || '').toUpperCase();
    document.body.appendChild(el);
    setTimeout(function () {{ if (el.parentNode) el.parentNode.removeChild(el); }}, 3450);
  }}
  function checkAch(j) {{
    if (!j || !j.unlocked) return;
    var g = j.game || '';
    if (!seenAch[g]) {{ seenAch[g] = {{}}; j.unlocked.forEach(function (u) {{ seenAch[g][u[0]] = 1; }}); return; }}
    var fresh = [];
    j.unlocked.forEach(function (u) {{ if (!seenAch[g][u[0]]) {{ seenAch[g][u[0]] = 1; fresh.push(u); }} }});
    if (fresh.length) achSplash(fresh[fresh.length - 1][1], g);
  }}
  async function poll() {{
    try {{
      const want = wrap.dataset.game, who = wrap.dataset.char || '';
      const j = await (await fetch('/state.json?game=' + encodeURIComponent(want)
                                   + (who ? '&char=' + encodeURIComponent(who) : ''), {{cache:'no-store'}})).json();
      if (!j || !j.html) throw new Error('empty');
      if (j.game && j.game !== wrap.dataset.game) return;   // answer to an older game switch
      if (who !== (wrap.dataset.char || '')) return;        // ... or to an older character
      if (j.html !== lastHtml) {{
        lastHtml = j.html;
        const next = document.createElement('div'); next.innerHTML = j.html;
        const t = document.getElementById('t');
        const saved = Array.from(t.querySelectorAll('[data-ts]'), el => el.textContent);
        morph(t, Object.assign(next, {{id: 't'}}));
        t.querySelectorAll('[data-ts]').forEach((el, i) => {{ if (saved[i]) el.textContent = saved[i]; }});
        ago();
      }}
      document.getElementById('s').textContent = j.sub;
      if (j.title) document.title = j.title;
      document.getElementById('n').textContent = new Date().toLocaleTimeString();
      checkAch(j);
      fails = 0; live.classList.remove('off'); live.textContent = {live_js};
    }} catch (e) {{
      if (++fails >= 3) {{ live.classList.add('off'); live.textContent = {off_js}; }}
    }}
  }}
  applyHidden(); poll(); setInterval(poll, 1500);
}})();
</script>{easter}</body></html>
"""

SPLASH = '''
<div id="splash" aria-hidden="true">
<span class="sp-kick">BORDERLANDS TRACKER</span>
<div class="sp-stage">
<svg class="sp-burst" viewBox="-105 -105 210 210" aria-hidden="true">
<polygon points="11.8,-96.3 22.9,-56.6 58.4,-77.5 48.1,-37.6 89.3,-37.9 60.4,-8.5 96.3,11.8 56.6,22.9 77.5,58.4 37.6,48.1 37.9,89.3 8.5,60.4 -11.8,96.3 -22.9,56.6 -58.4,77.5 -48.1,37.6 -89.3,37.9 -60.4,8.5 -96.3,-11.8 -56.6,-22.9 -77.5,-58.4 -37.6,-48.1 -37.9,-89.3 -8.5,-60.4" fill="#ffc400" stroke="#0b0a08" stroke-width="7" stroke-linejoin="round"/>
<polygon points="12.5,-58.7 18.0,-28.8 47.3,-36.9 32.3,-10.5 60.0,2.1 31.5,12.7 44.6,40.1 16.0,30.0 8.4,59.4 -7.1,33.3 -31.8,50.9 -26.8,20.9 -57.1,18.5 -34.0,-1.2 -55.6,-22.5 -25.3,-22.8 -28.2,-53.0 -4.7,-33.7" fill="#ff7a00" stroke="#0b0a08" stroke-width="4" stroke-linejoin="round"/>
</svg>
<svg class="sp-psycho" viewBox="0 0 240 220" aria-hidden="true">
<path d="M4 94 L54 102 L54 126 L4 134 Z" fill="#7a4a16" stroke="#0b0a08" stroke-width="6"/>
<path d="M236 94 L186 102 L186 126 L236 134 Z" fill="#7a4a16" stroke="#0b0a08" stroke-width="6"/>
<path d="M62 32 Q62 14 80 14 L160 14 Q178 14 178 32 L190 68 Q194 78 190 88 L190 154 Q190 188 158 192 L82 192 Q50 188 50 154 L50 88 Q46 78 50 68 Z" fill="#e8b33c" stroke="#0b0a08" stroke-width="7" stroke-linejoin="round"/>
<path d="M62 32 Q62 14 80 14 L160 14 Q178 14 178 32 L181 44 Q120 26 59 44 Z" fill="#f6d377" opacity=".7"/>
<circle cx="70" cy="32" r="6" fill="#8a5a18" stroke="#0b0a08" stroke-width="4"/>
<circle cx="170" cy="32" r="6" fill="#8a5a18" stroke="#0b0a08" stroke-width="4"/>
<ellipse cx="92" cy="90" rx="26" ry="31" fill="#14110c" stroke="#0b0a08" stroke-width="6"/>
<ellipse cx="148" cy="90" rx="26" ry="31" fill="#14110c" stroke="#0b0a08" stroke-width="6"/>
<circle cx="99" cy="94" r="8" fill="#fffbe8"/>
<circle cx="141" cy="94" r="8" fill="#fffbe8"/>
<path d="M62 51 L114 68 L111 77 L58 63 Z" fill="#0b0a08"/>
<path d="M178 51 L126 68 L129 77 L182 63 Z" fill="#0b0a08"/>
<rect x="82" y="138" width="76" height="34" rx="10" fill="#14110c" stroke="#0b0a08" stroke-width="6"/>
<path d="M94 144 V166 M108 142 V168 M124 142 V168 M140 142 V168 M154 144 V166" stroke="#e8b33c" stroke-width="5" stroke-linecap="round"/>
<path d="M60 110 L74 118 M180 110 L166 118" stroke="#0b0a08" stroke-width="5" stroke-linecap="round"/>
<path d="M72 172 L80 178 M162 58 L170 52" stroke="#0b0a08" stroke-width="5" stroke-linecap="round"/>
</svg>
<span class="sp-shard s1" style="--dx:-30vmax;--dy:-21vmax;--r:-260deg"></span><span class="sp-shard s2" style="--dx:26vmax;--dy:-25vmax;--r:230deg"></span><span class="sp-shard s3" style="--dx:35vmax;--dy:5vmax;--r:310deg"></span><span class="sp-shard s4" style="--dx:22vmax;--dy:24vmax;--r:-200deg"></span><span class="sp-shard s5" style="--dx:-5vmax;--dy:31vmax;--r:180deg"></span><span class="sp-shard s6" style="--dx:-28vmax;--dy:16vmax;--r:-300deg"></span><span class="sp-shard s7" style="--dx:-36vmax;--dy:-5vmax;--r:260deg"></span><span class="sp-shard s8" style="--dx:9vmax;--dy:-33vmax;--r:-180deg"></span>
<span class="sp-boom">BOOM!</span>
<span class="sp-who"><b class="sp-name">__NAME__</b><span class="sp-sub">__SUB__</span></span>
</div>
<i class="sp-flash"></i>
</div>'''


TABS = ('challenges', 'steam')
SORTS = ('rarity', 'zone')


def render_page(live: 'Live', refresh: int = 2, tab: str = 'challenges', sort: str = 'rarity',
                game: Optional[str] = None, char: Optional[str] = None, only: bool = False,
                got: bool = True, sec: bool = False, theme: bool = True, hid: bool = False,
                viewer: str = '') -> str:
    """Server-side render, so the dashboard never depends on JavaScript."""
    payload = live.payload(game, char)
    splash = ''
    if theme:
        who_name = _steam_persona() or i18n.t('sp_hunter')
        viewer = viewer or _steam_login()[0]      # no link: the PC's own Steam account decides
        sub = _splash_sub(viewer)
        splash = (SPLASH.replace('__NAME__', _esc(who_name)).replace('__SUB__', _esc(sub))
                  + '<template id="sp-tpl">'
                  + SPLASH.replace('__NAME__', '').replace('__SUB__', '') + '</template>')
    return PAGE_HEAD.format(refresh=refresh,
                            game=_esc(payload['game'] or ''),
                            char=_esc(char or ''),
                            only='1' if only else '0',
                            got='1' if got else '0',
                            sec='1' if sec else '0',
                            hid='1' if hid else '0',
                            theme='1' if theme else '0',
                            splash=splash,
                            sp_ach_js=json.dumps(i18n.t('sp_ach')),
                            theme_css=theme_css(theme),
                            theme_label=_esc(i18n.t('ui_theme_on' if theme else 'ui_theme_off')),
                            theme_on_js=json.dumps(i18n.t('ui_theme_on')),
                            theme_off_js=json.dumps(i18n.t('ui_theme_off')),
                            easter=easter_egg(),
                            tab=tab if tab in TABS else TABS[0],
                            sort=sort if sort in SORTS else SORTS[0],
                            lang=i18n.LANG,
                            title=_esc(payload['title']),
                            sub=_esc(payload['sub']),
                            live=_esc(i18n.t('ui_live')),
                            live_js=json.dumps(i18n.t('ui_live')),
                            off_js=json.dumps(i18n.t('ui_offline')),
                            note=_esc(i18n.t('refreshes', n=refresh)),
                            body=payload['html'])


# Easter egg: a little yellow one-wheeled robot rolls across the page every 3 minutes of viewing.
# Also: type "cl4p" anywhere, open the page with ?cl4p, or call cl4p() in the console.
CL4P_LINES = {
    'fr': {
        'any': ["Salut, minion ! Inspection surprise de tes succès. Bip boup.",
                "Trois minutes sans moi ? Tu as dû t'ennuyer à mourir.",
                "Je ne fais que passer ! Pas d'escaliers dans ce navigateur, hein ?",
                "Robot le plus charismatique de Pandore, à ton service.",
                "Ce dashboard est magnifique. Presque autant que moi.",
                "Un high five ? ... Non ? Bon. Je repasse dans trois minutes."],
        'steam': ["Plus que {left} succès dans {game} ! Facile. Pour moi, en tout cas.",
                  "{game} ? Excellent choix. Il manque juste {left} succès... et moi en héros."],
        'challenges': ["Plus que {left} défis pour Défi accepté ! Je crois en toi, minion !",
                       "{left} défis restants ? J'en ferais dix fois plus... si j'avais des jambes."],
        'poke': ["Hé ! On ne touche pas l'œil !", "Aïe ! Je suis un modèle de collection, moi !",
                 "Ha ha, ça chatouille !"],
    },
    'en': {
        'any': ["Hey, minion! Surprise achievement inspection. Beep boop.",
                "Three whole minutes without me? You must have been so bored.",
                "Just rolling by! No stairs in this browser, right?",
                "Most charming robot on Pandora, at your service.",
                "This dashboard looks great. Almost as great as me.",
                "High five? ... No? Fine. Back in three minutes."],
        'steam': ["Only {left} achievements left in {game}! Easy. For me, anyway.",
                  "{game}? Great pick. Just {left} achievements to go... and me as the hero."],
        'challenges': ["Only {left} challenges left for Challenge Accepted! I believe in you, minion!",
                       "{left} challenges to go? I'd do ten times that... if I had legs."],
        'poke': ["Hey! Hands off the eye!", "Ouch! I'm a collector's edition, you know!",
                 "Ha ha, that tickles!"],
    },
}

EASTER_EGG = r"""
<style>
 #cl4p{position:fixed;left:0;bottom:4px;height:165px;z-index:9999;pointer-events:none;display:none;
   transform:translateX(-220px);will-change:transform}
 #cl4p.on{display:block}
 #cl4p .fig{display:block;height:165px;width:auto;pointer-events:auto;cursor:pointer;overflow:visible;
   filter:drop-shadow(0 8px 10px rgba(0,0,0,.55))}
 #cl4p svg.fig{width:120px}
 #cl4p.vid{height:240px;bottom:0} #cl4p.vid .fig{height:240px;filter:brightness(1.15) drop-shadow(0 10px 12px rgba(0,0,0,.5))}
 #cl4p.rtl .fig{transform:scaleX(-1)}
 #cl4p .bob{animation:cl4p-bob .22s ease-in-out infinite alternate;animation-play-state:paused}
 #cl4p.roll .bob{animation-play-state:running}
 #cl4p .body{transform-origin:60px 142px;transition:transform .3s cubic-bezier(.3,1.6,.5,1)}
 #cl4p.roll .body{transform:rotate(8deg)}
 #cl4p.brake .body{transform:rotate(-11deg)}
 #cl4p .wheel{transform-origin:60px 142px;animation:cl4p-spin .45s linear infinite;animation-play-state:paused}
 #cl4p.roll .wheel{animation-play-state:running}
 #cl4p.brake .wheel{animation-duration:1.4s;animation-play-state:running}
 #cl4p .arm-l{transform-origin:28px 62px} #cl4p .arm-r{transform-origin:92px 62px}
 #cl4p.roll .arm-l{animation:cl4p-flail .3s ease-in-out infinite alternate}
 #cl4p.roll .arm-r{animation:cl4p-flail .3s ease-in-out -.15s infinite alternate}
 #cl4p.talk .arm-r{animation:cl4p-wave .38s ease-in-out infinite alternate}
 #cl4p.talk .arm-l{transform:rotate(28deg)}
 #cl4p .pupil{transition:transform .25s}
 #cl4p.roll .pupil{transform:translate(3px,0)}
 #cl4p.talk .pupil{animation:cl4p-look 2.6s ease-in-out infinite}
 #cl4p .lid{transform-origin:60px 32px;transform:scaleY(0);animation:cl4p-blink 3.7s infinite}
 #cl4p .m{fill:#4a4a4a}
 #cl4p.talk .m{animation:cl4p-mouth .16s steps(2) infinite alternate}
 #cl4p.talk .m:nth-child(2){animation-delay:-.05s} #cl4p.talk .m:nth-child(3){animation-delay:-.1s}
 #cl4p .puff{opacity:0}
 #cl4p.roll .puff{animation:cl4p-puff .55s ease-out infinite}
 #cl4p.roll .puff:nth-child(2){animation-delay:.18s} #cl4p.roll .puff:nth-child(3){animation-delay:.36s}
 /* the speech bubble stays put while he moves: only its little tail follows him */
 #cl4p-bub{position:fixed;left:0;bottom:176px;z-index:10000;width:max-content;max-width:min(340px,80vw);
   background:#fff;color:#111;font:600 .95rem/1.35 system-ui,sans-serif;padding:10px 14px;border-radius:14px;
   box-shadow:0 8px 24px rgba(0,0,0,.45);opacity:0;transform:scale(.92);transform-origin:var(--tail,50%) 100%;
   transition:opacity .25s,transform .25s ease-out;pointer-events:none;display:none}
 #cl4p.on ~ #cl4p-bub{display:block}
 #cl4p-bub::after{content:"";position:absolute;left:var(--tail,50%);bottom:-8px;margin-left:-8px;
   border:8px solid transparent;border-bottom:0;border-top-color:#fff}
 #cl4p.vid ~ #cl4p-bub{bottom:236px}
 #cl4p.talk ~ #cl4p-bub,#cl4p.poke ~ #cl4p-bub{opacity:1;transform:none}
 #cl4p.hop .fig{animation:cl4p-hop .4s cubic-bezier(.3,1.5,.5,1)}
 #cl4p.rtl.hop .fig{animation-name:cl4p-hop-rtl}
 @keyframes cl4p-bob{from{transform:translateY(0)}to{transform:translateY(-2.5px)}}
 @keyframes cl4p-spin{to{transform:rotate(360deg)}}
 @keyframes cl4p-flail{from{transform:rotate(-38deg)}to{transform:rotate(22deg)}}
 @keyframes cl4p-wave{from{transform:rotate(-70deg)}to{transform:rotate(-20deg)}}
 @keyframes cl4p-look{0%,30%{transform:translate(0,1px)}40%,60%{transform:translate(-3px,0)}
   70%,100%{transform:translate(2px,1px)}}
 @keyframes cl4p-blink{0%,93%,100%{transform:scaleY(0)}96%{transform:scaleY(1)}}
 @keyframes cl4p-mouth{from{fill:#4a4a4a}to{fill:#ffd34d}}
 @keyframes cl4p-puff{0%{opacity:.75;transform:translate(0,0) scale(.6)}100%{opacity:0;transform:translate(-14px,-6px) scale(1.6)}}
 @keyframes cl4p-hop{0%,100%{transform:translateY(0)}40%{transform:translateY(-26px) rotate(-6deg)}}
 @keyframes cl4p-hop-rtl{0%,100%{transform:scaleX(-1) translateY(0)}40%{transform:scaleX(-1) translateY(-26px) rotate(-6deg)}}
</style>
<div id="cl4p" aria-hidden="true">__FIGURE__</div><div id="cl4p-bub" aria-hidden="true"></div>
<script>
(function () {
  var LINES = __LINES__, PATH = __PATH__, PERIOD = 180;   // PERIOD = seconds of viewing between two visits
  var el = document.getElementById('cl4p'); if (!el) return;
  var bub = document.getElementById('cl4p-bub'), fig = el.querySelector('.fig'), busy = false, seen = 0, timers = [];
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  // Claptrap's "da-di-da-di-dou": synthesized chip-tune (no audio file needed)
  var actx = null;
  function audio() {
    if (!actx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { actx = new AC(); } catch (e) { return null; }
    }
    if (actx.state === 'suspended') { try { actx.resume(); } catch (e) {} }
    return actx;
  }
  ['pointerdown', 'keydown', 'touchstart'].forEach(function (ev) {
    document.addEventListener(ev, function unlock() { audio(); }, { once: true, passive: true });
  });
  function daDiDaDiDou(delay) {
    var ac = audio(); if (!ac) return;
    var t = ac.currentTime + (delay || 0);
    var seq = [[392.0, .13], [523.25, .13], [392.0, .13], [523.25, .13], [659.25, .34]];
    seq.forEach(function (n, i) {
      var osc = ac.createOscillator(), g = ac.createGain();
      osc.type = 'square';
      osc.frequency.setValueAtTime(n[0], t);
      if (i === seq.length - 1) {                 // "dou": little glide down
        osc.frequency.setValueAtTime(n[0], t + .14);
        osc.frequency.exponentialRampToValueAtTime(n[0] * .78, t + n[1]);
      }
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.11, t + .015);
      g.gain.exponentialRampToValueAtTime(0.0001, t + n[1] - .02);
      osc.connect(g); g.connect(ac.destination);
      osc.start(t); osc.stop(t + n[1]);
      t += n[1] + .035;
    });
  }
  function fill(t) {
    var w = document.getElementById('w'), pill = document.querySelector('a.gpill.on');
    var steam = w && (w.dataset.tab === 'steam' || w.dataset.game !== 'bl2') && pill;
    var cnt = steam ? pill.querySelector('.num') : document.querySelector('a.tab[data-t=challenges] .count');
    var left = '?', m = cnt && cnt.textContent.match(/(\d+)\s*\/\s*(\d+)/);
    if (m) left = (+m[2]) - (+m[1]);
    return t.split('{game}').join(pill ? pill.title : 'Borderlands').split('{left}').join(left);
  }
  function pick(kind) { var p = LINES[kind] || LINES.any; return fill(p[Math.floor(Math.random() * p.length)]); }
  function later(f, ms) { timers.push(setTimeout(f, ms)); }
  function state(s) { el.className = base() + (el.classList.contains('rtl') ? 'rtl ' : '') + s; }
  function move(x, ms, ease) { el.style.transition = 'transform ' + ms + 'ms ' + ease; el.style.transform = 'translateX(' + x + ')'; }
  var VID = fig.tagName === 'VIDEO', raf = 0;
  function done() { timers.forEach(clearTimeout); timers = []; cancelAnimationFrame(raf); anchor = null;
                    if (VID) fig.pause();
                    el.className = ''; el.style.transition = 'none'; el.style.transform = ''; busy = false; }
  function base() { return 'on ' + (VID ? 'vid ' : ''); }
  // The bubble is placed once when it opens (in the middle of the window when he crosses it like
  // in the clip, above him otherwise) and then only its tail moves to keep pointing at him.
  var anchor = null, tick = 0;
  function placeBub() {
    var open = el.classList.contains('talk') || el.classList.contains('poke');
    if (!open) { anchor = null; return; }
    var r = fig.getBoundingClientRect(), rx = r.left + r.width / 2, w = bub.offsetWidth;
    if (anchor === null) anchor = (VID && PATH && !reduce && !el.classList.contains('poke')) ? innerWidth / 2 : rx;
    var left = Math.round(Math.max(8, Math.min(innerWidth - w - 8, anchor - w / 2)));
    bub.style.left = left + 'px';
    bub.style.setProperty('--tail', Math.round(Math.max(18, Math.min(w - 18, rx - left))) + 'px');
  }
  function track() { placeBub(); tick = el.className ? requestAnimationFrame(track) : 0; }
  function startTrack() { if (!tick) tick = requestAnimationFrame(track); }
  // A clip with its own path (assets/cl4p.json): the robot crosses the screen exactly as in the
  // clip, the clip's x position (0..1 of its width) mapped onto the window.
  function follow(rtl) {
    var xs = PATH.x, n = xs.length;
    fig.loop = false; fig.currentTime = 0;
    el.className = base() + (rtl ? 'rtl' : '');
    var p = fig.play(); if (p && p.catch) p.catch(done);
    startTrack();
    function step() {
      var f = Math.min(fig.currentTime * PATH.fps, n - 1), i = Math.floor(f), t = f - i;
      var x = xs[i] + ((xs[Math.min(i + 1, n - 1)] - xs[i]) * t);
      if (rtl) x = 1 - x;
      var w = fig.offsetWidth || 254;
      el.style.transform = 'translateX(' + (x * innerWidth - w / 2) + 'px)';
      el.classList.toggle('talk', x > .1 && x < .88);
      if (fig.ended || f >= n - 1) { done(); return; }
      raf = requestAnimationFrame(step);
    }
    el.style.transition = 'none'; step();
  }
  function pass() {
    if (busy) return; busy = true;
    daDiDaDiDou(0.25);                                   // da-di-da-di-dou while he rolls in
    var w = document.getElementById('w');
    bub.textContent = pick(Math.random() < .5 ? 'any' : (w && (w.dataset.tab === 'steam' || w.dataset.game !== 'bl2') ? 'steam' : 'challenges'));
    if (reduce) {                                    // no rolling: pop in at the corner, talk, leave
      if (VID) { fig.loop = true; fig.play(); }
      el.className = base() + 'talk'; el.style.transition = 'none'; el.style.transform = 'translateX(calc(100vw - 170px))';
      startTrack(); later(done, 7000); return;
    }
    if (VID && PATH) { follow(Math.random() < .3); return; }
    var rtl = Math.random() < .3, start = rtl ? 'calc(100vw + 40px)' : '-220px',
        stop = 'calc(50vw - 60px)', end = rtl ? '-220px' : 'calc(100vw + 40px)';
    el.style.transition = 'none'; el.style.transform = 'translateX(' + start + ')';
    el.className = base() + (rtl ? 'rtl ' : '') + 'roll';
    if (VID) { fig.loop = true; fig.play(); }
    startTrack();
    void el.offsetWidth;
    move(stop, 4200, 'cubic-bezier(.15,.6,.35,1)');  // rushes in, slows down...
    later(function () { state('brake'); }, 3700);   // ...leans back to brake...
    later(function () { state('talk'); }, 4400);    // ...and has something to say
    later(function () { state('roll'); move(end, 3000, 'cubic-bezier(.55,0,.85,.45)'); }, 9600);
    later(done, 12800);
  }
  fig.addEventListener('click', function () {
    bub.textContent = pick('poke'); el.classList.add('poke', 'hop'); startTrack();
    setTimeout(function () { el.classList.remove('hop'); }, 450);
    setTimeout(function () { el.classList.remove('poke'); }, 2200);
  });
  setInterval(function () {                          // only time spent looking at the page counts
    if (document.hidden || busy) return;
    if (++seen >= PERIOD) { seen = 0; pass(); }
  }, 1000);
  var typed = '';
  document.addEventListener('keydown', function (e) {
    typed = (typed + (e.key || '')).slice(-4).toLowerCase();
    if (typed === 'cl4p') pass();
  });
  if (/[?&]cl4p\b/.test(location.search)) setTimeout(pass, 1200);
  window.cl4p = pass;
})();
</script>
"""

# The robot, drawn for this tracker: boxy yellow body, big blue eye, claw arms, one wheel.
CL4P_SVG = r"""<svg class="fig" viewBox="0 0 120 165" xmlns="http://www.w3.org/2000/svg">
 <defs>
  <radialGradient id="cl4p-iris" cx="45%" cy="40%" r="60%"><stop offset="0" stop-color="#b8efff"/>
   <stop offset=".45" stop-color="#2bb4f5"/><stop offset="1" stop-color="#0a4c78"/></radialGradient>
  <linearGradient id="cl4p-yel" x1="0" x2="1"><stop offset="0" stop-color="#ffd23a"/>
   <stop offset=".75" stop-color="#f2bb1f"/><stop offset="1" stop-color="#cf9a0a"/></linearGradient>
  <pattern id="cl4p-hz" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
   <rect width="9" height="9" fill="#f2bb1f"/><rect width="4.5" height="9" fill="#1d1d1d"/></pattern>
 </defs>
 <ellipse cx="60" cy="161" rx="30" ry="4" fill="rgba(0,0,0,.35)"/>
 <g class="puffs"><circle class="puff" cx="34" cy="154" r="5" fill="#cbbd96"/>
  <circle class="puff" cx="26" cy="151" r="4" fill="#cbbd96"/><circle class="puff" cx="18" cy="155" r="3" fill="#cbbd96"/></g>
 <g class="bob">
  <g class="wheel"><circle cx="60" cy="142" r="18" fill="#1c1c1c" stroke="#3a3a3a" stroke-width="3"/>
   <circle cx="60" cy="142" r="18" fill="none" stroke="#555" stroke-width="3" stroke-dasharray="4 5"/>
   <circle cx="60" cy="142" r="10" fill="#444"/>
   <path d="M60 132v20M50 142h20M53 135l14 14M67 135l-14 14" stroke="#7a7a7a" stroke-width="2"/>
   <circle cx="60" cy="142" r="3.6" fill="#c2c2c2"/></g>
  <g class="body">
   <path d="M50 114L56 136M70 114L64 136" stroke="#5a5a5a" stroke-width="5.5" stroke-linecap="round"/>
   <g class="arm-l"><path d="M28 62L16 76L7 67" fill="none" stroke="#6a6a6a" stroke-width="4.5"
     stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M7 67l-5-5M7 67l-7 0M7 67l-3 6" stroke="#4f4f4f" stroke-width="2.6" stroke-linecap="round"/></g>
   <g class="arm-r"><path d="M92 62L104 76L113 67" fill="none" stroke="#6a6a6a" stroke-width="4.5"
     stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M113 67l5-5M113 67l7 0M113 67l3 6" stroke="#4f4f4f" stroke-width="2.6" stroke-linecap="round"/></g>
   <path d="M34 18Q30 18 30 23L27 108Q27 116 35 116L85 116Q93 116 93 108L90 23Q90 18 86 18Z"
     fill="url(#cl4p-yel)" stroke="#7a5a06" stroke-width="2.5" stroke-linejoin="round"/>
   <path d="M36 21H84V24H36Z" fill="#ffe98f" opacity=".85"/>
   <path d="M28.6 103H91.4L91.7 108Q91.7 114 85 114H35Q28.3 114 28.3 108Z" fill="url(#cl4p-hz)"/>
   <circle cx="35" cy="27" r="1.7" fill="#8a6608"/><circle cx="85" cy="27" r="1.7" fill="#8a6608"/>
   <circle cx="33" cy="97" r="1.7" fill="#8a6608"/><circle cx="87" cy="97" r="1.7" fill="#8a6608"/>
   <path d="M86 58l3 6M33 66l3 4M80 90l5-2" stroke="#fff4c2" stroke-width=".9" opacity=".7"/>
   <circle cx="28" cy="62" r="4.2" fill="#555" stroke="#333"/><circle cx="92" cy="62" r="4.2" fill="#555" stroke="#333"/>
   <rect x="37" y="28" width="46" height="42" rx="9" fill="#2b2b2b" stroke="#121212" stroke-width="2"/>
   <circle cx="60" cy="49" r="17" fill="#0e0e0e"/>
   <circle cx="60" cy="49" r="14" fill="none" stroke="#4b4b4b" stroke-width="2"/>
   <g class="pupil"><circle cx="60" cy="49" r="10" fill="url(#cl4p-iris)"/>
    <circle cx="60" cy="49" r="4.2" fill="#04263d"/><circle cx="56.5" cy="45.5" r="2.2" fill="#fff"/>
    <circle cx="63.5" cy="52.5" r="1" fill="#fff" opacity=".7"/></g>
   <rect class="lid" x="42" y="31" width="36" height="36" rx="5" fill="#2b2b2b"/>
   <rect x="39" y="76" width="42" height="24" rx="4" fill="#353535" stroke="#1a1a1a" stroke-width="1.5"/>
   <g><rect class="m" x="44" y="80" width="32" height="3.2" rx="1.6"/>
    <rect class="m" x="44" y="86" width="32" height="3.2" rx="1.6"/>
    <rect class="m" x="44" y="92" width="32" height="3.2" rx="1.6"/></g>
  </g>
 </g>
</svg>"""

SPRITE_EXT = {'.webp': 'image/webp', '.gif': 'image/gif', '.png': 'image/png', '.apng': 'image/apng',
              '.webm': 'video/webm'}


def cl4p_sprite() -> Optional[str]:
    """Your own animation for the robot, if you dropped one in assets/ (cl4p.webp/.gif/.png/.apng/.webm)."""
    for ext in SPRITE_EXT:
        path = os.path.join(HERE, 'assets', 'cl4p' + ext)
        if os.path.isfile(path):
            return path
    return None


def easter_egg() -> str:
    lines = CL4P_LINES.get(i18n.LANG) or CL4P_LINES['en']
    sprite = cl4p_sprite()
    if sprite and sprite.endswith('.webm'):
        figure = '<video class="fig" src="/cl4p-sprite" muted playsinline preload="auto"></video>'
    elif sprite:
        figure = '<img class="fig" src="/cl4p-sprite" alt="">'
    else:
        figure = CL4P_SVG
    path = None
    if sprite and sprite.endswith('.webm'):
        try:
            with open(os.path.join(HERE, 'assets', 'cl4p.json'), encoding='utf-8') as fh:
                path = json.load(fh)
            if not (isinstance(path.get('x'), list) and path['x'] and float(path.get('fps', 0)) > 0):
                path = None
        except (OSError, ValueError, AttributeError):
            path = None
    return (EASTER_EGG.replace('__FIGURE__', figure).replace('__PATH__', json.dumps(path))
            .replace('__LINES__', json.dumps(lines, ensure_ascii=False)))


def theme_css(theme: bool = True) -> str:
    """Per-game colours: the Steam tab takes the palette of the game picked in it."""
    rules = []
    for key, t in steam_achievements.THEMES.items():
        rules.append(f' .wrap[data-game={key}]{{--g1:{t["c1"]};--g2:{t["c2"]};--gbg:{t["bg"]}}}'
                     f' .gpill[data-g={key}]{{--dot:{t["c1"]}}}'
                     f' body:has(.wrap[data-game={key}]){{background:'
                     f'radial-gradient(1200px 600px at 10% -10%,{t["bg"]} 0%,transparent 60%),'
                     f'radial-gradient(900px 500px at 110% 0%,color-mix(in srgb,{t["c1"]} 18%,#0b0d10) 0%,'
                     f'transparent 55%),var(--bg)}}')
    # Local restyle: an untracked theme.local.css next to this file is appended last, so a
    # custom look survives git pulls without touching tracked files.
    local = os.path.join(HERE, 'theme.local.css')
    if theme and os.path.exists(local):
        try:
            with open(local, encoding='utf-8') as fh:
                rules.append(fh.read())
        except OSError:
            pass
    return '\n'.join(rules)


def hero(appid: int, alt: str, inner: str) -> str:
    """Header banner: the game's Steam library art behind its logo."""
    return (f'<header class="top hero" style="background-image:url(/art/{appid}/hero)">'
            f'<img class="logo" src="/art/{appid}/logo" alt="{_esc(alt)}" '
            f'onerror="this.style.display=\'none\'">{inner}</header>')


def _ago(ts: float) -> str:
    """'il y a 2 min' / '2 min ago' - the JS on the page keeps it ticking."""
    if not ts:
        return '?'
    sec = max(0, int(time.time() - ts))
    for size, unit in ((86400, 'd'), (3600, 'h'), (60, 'min')):
        if sec >= size:
            return i18n.t('ui_ago', n=f"{sec // size} {i18n.t('ui_unit_' + unit)}")
    return i18n.t('ui_just_now') if sec < 10 else i18n.t('ui_ago', n=f'{sec} s')


def zone_bar(place: Optional[Dict[str, Any]], name: str, count: str, href: str) -> str:
    """Where the player is, how much there is to do there, and the "only this zone" switch."""
    if not place:
        return ''
    e = _esc
    recent = time.time() - place['ts'] < 12 * 3600
    return (f'<div class="zbar"><span><span class="k">📍 {e(i18n.t("zn_now" if recent else "zn_last"))}</span> '
            f'<strong>{e(name)}</strong></span>'
            f'<span class="dim num" data-ts="{place["ts"]}">{e(_ago(place["ts"]))}</span>'
            f'<span class="dim">{e(count)}</span>'
            f'<span class="seg"><a data-z="0" href="{href}&amp;only=0">{e(i18n.t("zn_all"))}</a>'
            f'<a data-z="1" href="{href}&amp;only=1">{e(i18n.t("zn_only"))}</a></span></div>')


def _esc(text: str) -> str:
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Live:
    """Polls the save file and holds the latest rendered state."""

    def __init__(self, save: Optional[str], interval: float = 2.0, game: str = 'bl2') -> None:
        self.save = save
        self.game = game                       # 'bl2' or 'tps': which challenge achievement
        self.tps: Optional['Live'] = None      # the Pre-Sequel tracker, owned by the BL2 one
        self.interval = interval
        self.lock = threading.Lock()
        self.state: Optional[Dict[str, Any]] = None
        self.delta_lines: List[str] = []
        self.error: Optional[str] = None
        self.changed_at: Optional[str] = None
        self.stopped = False
        self.locator = zone_now.Locator()      # which map the player is on, per game
        self.bl1 = bl1_save.Roster()           # Borderlands 1 Enhanced characters
        self.steam_watchers: Dict[str, steam_achievements.Watcher] = {}
        self._games: Tuple[float, List[Dict[str, Any]]] = (0.0, [])

    # -- watcher ----------------------------------------------------------
    def poll_forever(self) -> None:
        last_mtime, last_scan = None, 0.0
        while not self.stopped:
            if self.save is None and time.time() - last_scan > 30:   # no save yet: look again now and then
                last_scan = time.time()
                found = bl2_ca.find_saves(self.game)
                if found:
                    self.save = found[0]
            try:
                mtime = os.path.getmtime(self.save) if self.save else None
            except OSError:
                mtime = None
            if mtime is not None and mtime != last_mtime:
                last_mtime = mtime
                try:
                    state = bl2_ca.analyze(self.save, self.game)
                    previous = bl2_ca.load_snapshot(self.save, self.game)
                    lines = bl2_ca.delta_report(state, previous)
                    with self.lock:
                        self.state = state
                        self.error = None
                        if lines:
                            self.delta_lines = lines
                            self.changed_at = time.strftime('%H:%M:%S')
                    bl2_ca.save_snapshot(self.save, state)
                except Exception as exc:  # noqa: BLE001 - game may be mid-write
                    with self.lock:
                        self.error = str(exc)
            time.sleep(self.interval)

    def stop_now(self) -> None:
        self.stopped = True

    # -- rendering --------------------------------------------------------
    def text(self, max_items: int = 14, budget: int = 108) -> List[str]:
        with self.lock:
            state, delta, error = self.state, list(self.delta_lines), self.error
        if state is None:
            return [i18n.t('title'), '', error or i18n.t('waiting')]

        meta = state['meta']
        total = state['required_count']
        done, missing = state['done'], state['missing']
        needs = state.get('needs_unlock') or []      # invisible until their blocker is tiered up
        hidden = state.get('area_hidden') or []      # invisible until a map is visited
        nw = min(34, max((len(bl2_ca._dn(c)) for c in needs), default=10))
        name_of, cat_of = bl2_ca._dn, bl2_ca._dcat
        out = [f"{i18n.t('title')}   " + i18n.t('character_level', character=meta['character'],
                                                level=meta['level']),
               f"{len(done)}/{total} {bl2_ca.bar(len(done), total, 20)}  " + i18n.t('left', n=len(missing))
               + ('  |  ' + i18n.t('hidden_n', n=len(hidden)) if hidden else '')
               + ('  |  ' + i18n.t('unlock_label') + ' ' + str(len(needs)) if needs else '')]
        if state.get('overflow'):
            out.append(i18n.t('wrapped', n=len(state['overflow'])))
        if needs:
            out.append('-' * 56)
            out.append(i18n.t('unlock_title', n=len(needs)))
            for c in sorted(needs, key=name_of):
                out.append(f"* {name_of(c):<{nw}}  {c['unlock_text']}")
                if c['value'] is not None and c['value'] >= c['target']:
                    out.append('    -> ' + i18n.t('unlock_ready', value=c['value'], target=c['target'],
                                                  pct=100.0 * c['value'] / c['target']))
                else:
                    out.append('    -> ' + i18n.t('unlock_then', value=c['value'], target=c['target']))
        if delta:
            stamp = f" {self.changed_at}" if self.changed_at else ''
            out.append('-' * 56)
            out.append(f"{i18n.t('last')}{stamp}: {delta[0].strip()[:48]}")
        out.append('-' * 56)
        if not missing:
            out.append(i18n.t('all_done') if not hidden else i18n.t('all_visible_done'))
        obj_w = max(0, min(78, budget - 84))
        width = min(32, max((len(name_of(c)) for c in missing), default=10))
        for c in missing[:max_items]:
            pct = 100.0 * c['value'] / c['target']
            mark = '*' if c.get('blocked') else ' '
            obj = ('  ' + bl2_ca._clip(bl2_ca._dobj(c), obj_w)) if obj_w >= 16 else ''
            out.append(f"{mark}{c['value']:>5}/{c['target']:<5}{pct:>6.1f}%  "
                       f"{name_of(c):<{width}} [{cat_of(c)}]{obj}")
        if len(missing) > max_items:
            out.append('  ' + i18n.t('more', n=len(missing) - max_items))
        rest = state.get('area_hidden') or []
        if rest:
            out.append('-' * 56)
            for c in rest[:3]:
                out.append(f"? {name_of(c)[:26]:<27} {c['unlock_text'][:40]}")
        return out

    # -- Steam games -------------------------------------------------------
    def steam_games(self) -> List[Dict[str, Any]]:
        """Borderlands games present in the local Steam cache (re-checked every minute)."""
        checked, games = self._games
        if time.time() - checked > 60:
            games = steam_achievements.available_games()
            self._games = (time.time(), games)
        return games

    def steam_watcher(self, key: str) -> steam_achievements.Watcher:
        watcher = self.steam_watchers.get(key)
        if watcher is None:
            game = steam_achievements.GAME_BY_KEY[key]
            watcher = steam_achievements.Watcher(self.save, appid=game['appid'], zones_name=game['zones'])
            self.steam_watchers[key] = watcher
        watcher.lang = i18n.LANG
        return watcher

    def pick_game(self, game: Optional[str]) -> Optional[str]:
        keys = [g['key'] for g in self.steam_games()]
        if game in steam_achievements.GAME_BY_KEY:   # a missing game is shown too, with how to get it
            return game
        if steam_achievements.DEFAULT_GAME in keys:
            return steam_achievements.DEFAULT_GAME
        return keys[0] if keys else None

    def html(self, game: Optional[str] = None, char: Optional[str] = None) -> str:
        """Dashboard body: the tab bar, then one panel per tab (CSS shows the active one)."""
        with self.lock:
            state = self.state
        e = _esc
        game = self.pick_game(game)
        watcher = self.steam_watcher(game) if game else None
        found = game in {g['key'] for g in self.steam_games()}
        steam = watcher.get() if watcher and found else None
        tracker = self.tps if game == 'tps' and self.tps else self
        if tracker is not self:
            with tracker.lock:
                state = tracker.state
        place = self.where(game, state, char)
        if game in ('bl2', 'tps'):
            ch_count = (f'{len(state["done"])}/{state["required_count"]}' if state
                        else ('—' if tracker.save is None else '…'))
            ch_html = tracker.challenges_html(place)
        elif game in other_challenges.GAMES:
            ch = other_challenges.page(game, char)
            if ch.get('total'):
                ch_count = f'{ch["done"]}/{ch["total"]}'
            elif ch.get('done'):
                ch_count = str(ch['done'])
            else:
                ch_count = '—'
            ch_html = ch['html']
        else:
            ch_count, ch_html = '—', ''
        st_count = f'{steam["unlocked"]}/{steam["total"]}' if steam else ('…' if found else '—')
        # Every game has both tabs; CSS (keyed on the wrap's data-tab) shows the active pane.
        return (self.games_bar(game) + '<nav class="tabs">'
                f'<a class="tab" data-t="challenges" href="?tab=challenges&amp;game={game or ""}">{e(i18n.t("tab_challenges"))}'
                f'<span class="count num">{ch_count}</span></a>'
                f'<a class="tab" data-t="steam" href="?tab=steam&amp;game={game or ""}">{e(i18n.t("tab_steam"))}'
                f'<span class="count num">{st_count}</span></a></nav>'
                f'<div class="p-challenges">{ch_html}</div>'
                f'<div class="p-steam">{self.steam_html(steam, state, game, watcher, char, place)}</div>')

    def where(self, game: Optional[str], state: Optional[Dict[str, Any]],
              char: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """The player's map in this game, or None when nothing says."""
        if game in ('bl2', 'tps'):
            if not state:
                return None
            try:
                saved = os.path.getmtime(state['meta']['file'])
            except OSError:
                saved = 0.0
            return self.locator.locate(game, state.get('station'), saved)
        if game == 'bl1e':      # the log is about the last character played; another one: its save
            who = self.bl1.pick(char)
            if who:
                last = self.bl1.characters()[0]['key'] == who['key']
                return self.locator.locate(game, who['station'], who['written'], use_log=last)
        return self.locator.locate(game)

    def games_bar(self, current: Optional[str]) -> str:
        """One pill per Borderlands game: its unlocked/total count, or greyed out when this PC's
        Steam cache does not have it yet."""
        found = {g['key'] for g in self.steam_games()}
        out = ['<nav class="games">']
        for g in steam_achievements.GAMES:
            on = ' on' if g['key'] == current else ''
            if g['key'] not in found:
                out.append(f'<a class="gpill gmiss{on}" data-g="{g["key"]}" '
                           f'title="{_esc(g["title"])} - {_esc(i18n.t("st_missing_tip"))}" '
                           f'href="?tab=steam&amp;game={g["key"]}">{_esc(g["short"])}'
                           '<span class="num">—</span>'
                           f'<span class="ghide" data-hide="{g["key"]}" role="button" '
                           f'title="{_esc(i18n.t("st_hide"))}">×</span></a>')
                continue
            data = self.steam_watcher(g['key']).get()
            count = f'{data["unlocked"]}/{data["total"]}' if data else '?'
            full = ' full' if data and data['total'] and data['unlocked'] == data['total'] else ''
            out.append(f'<a class="gpill{on}{full}" data-g="{g["key"]}" title="{_esc(g["title"])}" '
                       f'href="?tab=steam&amp;game={g["key"]}">{_esc(g["short"])}'
                       f'<span class="num">{count}</span>'
                       f'<span class="ghide" data-hide="{g["key"]}" role="button" '
                       f'title="{_esc(i18n.t("st_hide"))}">×</span></a>')
        out.append(f'<a class="gpill gunhide" data-unhide href="#">{_esc(i18n.t("st_unhide"))}</a></nav>')
        return ''.join(out)

    def steam_html(self, steam: Optional[Dict[str, Any]], state: Optional[Dict[str, Any]],
                   game: Optional[str] = None,
                   watcher: Optional[steam_achievements.Watcher] = None,
                   char: Optional[str] = None,
                   place: Optional[Dict[str, Any]] = None) -> str:
        """Steam tab for one game: header, stat tiles, then achievement cards (by rarity or by zone)."""
        e = _esc
        error = watcher.error if watcher else None
        info = steam_achievements.GAME_BY_KEY.get(game or '', {})
        if info and game not in {g['key'] for g in self.steam_games()}:
            title = info['title']
            return (hero(info['appid'], title,
                         f'<div class="ttl"><h1>{e(i18n.t("st_title"))}</h1><div class="who">'
                         f'<span class="chip"><strong>{e(title)}</strong></span></div></div>')
                    + f'<section><div class="alert info"><strong>{e(i18n.t("st_missing_title", title=title))}'
                    f'</strong><p>{e(i18n.t("st_missing_body"))}</p>'
                    f'<p class="dim">{e(i18n.t("st_missing_file", appid=info["appid"]))}</p></div></section>')
        if steam is None:
            return (f'<header class="top"><div class="ttl"><h1>{e(i18n.t("st_title"))}</h1></div></header>'
                    f'<div class="alert bad">{e(i18n.t("st_unavailable", e=error or "?"))}</div>')
        zone_of = {z['key']: z for z in steam['zones']}
        items = steam['items']
        got = [a for a in items if a['unlocked']]
        todo = [a for a in items if not a['unlocked'] and not a['hidden']]
        secret = [a for a in items if not a['unlocked'] and a['hidden']]
        total = steam['total']
        pct = 100.0 * len(got) / total if total else 0.0
        fr = i18n.LANG == 'fr'

        def pct_text(p: float) -> str:
            text = f'{p:.1f}'
            return (text.replace('.', ',') + '\u00a0%') if fr else text + '%'

        def date_text(ts: int) -> str:
            return time.strftime('%d/%m/%Y' if fr else '%Y-%m-%d', time.localtime(ts)) if ts else '?'

        lang = i18n.LANG
        dets = bl2_details.details(state, lang) if game == 'bl2' else {}
        bl1_chars = self.bl1.characters() if game == 'bl1e' else []
        bl1_char = self.bl1.pick(char) if bl1_chars else None
        if bl1_char:
            dets = bl1_details.details(bl1_char, items, lang, i18n.t('level_word'))

        # Which achievements have something to do on the player's map. BL2's explorer ones are known
        # map by map from the save, so they stop matching once the map is fully explored.
        here_zones = set(place['zones']) if place else set()
        here = {a['api'] for a in items if here_zones & set(a['zones'])}
        if place and game == 'bl2' and state:
            for x in bl2_places.progress(state.get('explored') or []):
                here.discard(x['api'])
                if any(m['code'].lower() == place['map'] and not m['done'] for m in x['maps']):
                    here.add(x['api'])

        def section(cards: List[Dict[str, Any]], shown: bool = True) -> str:
            """<section>, marked when it has nothing for the current zone."""
            return ('<section>' if shown and any(a['api'] in here for a in cards)
                    else '<section class="nohere">')

        def det_html(api: str) -> str:
            d = dets.get(api)
            if not d or not d['items']:
                return ''
            mark = {'done': '✓', 'todo': '✗', 'active': '…', 'ready': '!', 'failed': '✗'}
            rows = []
            for it in bl2_details.sorted_items(d):
                st = it['state']
                extra = (f'<span class="st">{e(i18n.t("det_" + st))}</span>'
                         if st in ('active', 'ready', 'failed') else '')
                places = ''
                if d['kind'] == 'missions' and it['places']:
                    places = f'<span class="pl">{e(", ".join(it["places"]))}</span>'
                elif d['kind'] == 'maps' and st != 'done':
                    places = (f'<span class="pl">{e(", ".join(it["places"]))}</span>' if it['places']
                              else f'<span class="pl">{e(i18n.t("pl_nolist"))}</span>')
                rows.append(f'<li class="{st}"><span class="mk">{mark.get(st, "✗")}</span>'
                            f'<span>{e(it["label"])}</span>{extra}{places}</li>')
            note = (i18n.t(d['note'], who=bl1_char['character']) if bl1_char
                    else i18n.t('det_note_' + d['kind']))
            if d['any']:
                note = i18n.t('det_any') + ' ' + note
            return (f'<details class="det" data-det="{e(api)}"><summary>{e(i18n.t("det_btn"))} · '
                    f'<span class="num">{d["done"]}/{d["total"]}</span></summary>'
                    f'<p class="dnote">{e(note)}</p><ul>{"".join(rows)}</ul></details>')

        def ach_card(a: Dict[str, Any], show_zone: bool = True) -> str:
            cls = 'got' if a['unlocked'] else ('secret' if a['hidden'] else 'locked')
            spoil = ' spoil' if cls == 'secret' else ''
            mine = ' here' if a['api'] in here else ''
            tags = []
            if a['missable'] and not a['unlocked']:
                tags.append(f'<span class="tag miss">⚠ {e(i18n.t("st_missable"))}</span>')
            if show_zone:
                for z in a['zones']:
                    zone = zone_of.get(z) or {'key': z, 'kind': 'any'}
                    if zone.get('kind') in ('map', 'dlc'):
                        kind = ' dlc' if zone.get('kind') == 'dlc' else ''
                        tags.append(f'<span class="tag zone{kind}{spoil}">📍 '
                                    f'{e(steam_achievements.zone_label(zone, lang))}</span>')
            if a['unlocked']:
                full = time.strftime('%Y-%m-%d %H:%M', time.localtime(a['unlocked_at'])) if a['unlocked_at'] else ''
                tags.append(f'<span class="tag when" title="{e(full)}">'
                            f'{e(i18n.t("st_on", d=date_text(a["unlocked_at"])))}</span>')
            if a['percent'] is not None:
                rare = ' rare' if a['percent'] < 10 else ''
                tags.append(f'<span class="tag{rare} num">{e(i18n.t("st_players", p=pct_text(a["percent"])))}</span>')
            if a['hidden'] and cls != 'secret':
                tags.append(f'<span class="tag hid">{e(i18n.t("st_hidden_badge"))}</span>')
            if game == 'bl2' and a['name_en'] == 'Challenge Accepted' and not a['unlocked'] and state:
                tags.append(f'<a class="tag link" data-t="challenges" href="?tab=challenges">'
                            f'{e(i18n.t("st_ca_link", done=len(state["done"]), total=state["required_count"]))}'
                            '</a>')
            if a['icon']:
                img = (f'<img class="ico" src="{e(a["icon"])}" alt="" loading="lazy" referrerpolicy="no-referrer" '
                       + 'onerror="this.onerror=null;this.src=\'' + ICON_FALLBACK + '\'">')
            else:
                img = '<span class="ico"></span>'
            focus = ' tabindex="0"' if cls == 'secret' else ''
            label = (f'<span class="tag hid">{e(i18n.t("st_secret"))}</span>' if cls == 'secret' else '')
            return (f'<div class="card ach {cls}{mine}"{focus}>{img}<div class="body">{label}'
                    f'<span class="name{spoil}">{e(a["name"])}</span>'
                    f'<div class="obj{spoil}">{e(a["desc"])}</div>'
                    + (f'<div class="where{spoil}">➜ {e(a["where"])}</div>'
                       if a['where'] and not a['unlocked'] else '')
                    + f'<div class="tags">{"".join(tags)}</div>'
                    + ('' if cls == 'secret' else det_html(a.get('api') or ''))
                    + '</div></div>')

        synced = int(steam.get('updated') or 0)
        last = max(got, key=lambda a: a['unlocked_at'], default=None)
        out = [hero(steam['appid'], info.get('title') or steam['game'],
                    f'<div class="ttl"><h1>{e(i18n.t("st_title"))}</h1><div class="who">'
                    f'<span class="chip"><strong>{e(info.get("title") or steam["game"])}</strong></span>'
                    f'<span class="chip">{e(i18n.t("st_synced"))} '
                    f'<strong class="num" data-ts="{synced}">{e(_ago(synced))}</strong></span>'
                    f'</div></div><div class="ring" style="--p:{pct:.1f}"><b class="num">{pct:.0f}%</b></div>'),
               '<div class="stats">'
               f'<div class="stat info"><div class="v num">{len(got)}<small style="font-size:.5em;'
               f'color:var(--dim)"> / {total}</small></div><div class="k">{e(i18n.t("st_unlocked"))}</div></div>'
               f'<div class="stat"><div class="v num">{len(todo) + len(secret)}</div>'
               f'<div class="k">{e(i18n.t("st_left"))}</div></div>']
        if secret:
            out.append(f'<div class="stat warn"><div class="v num">{len(secret)}</div>'
                       f'<div class="k">{e(i18n.t("st_hidden_left"))}</div></div>')
        out.append(f'</div><div class="big"><i style="width:{pct:.1f}%"></i></div>')
        if error:
            out.append(f'<div class="alert bad">{e(i18n.t("st_unavailable", e=error))}</div>')
        if last and last['unlocked_at']:
            out.append(f'<section><div class="last"><span class="k">{e(i18n.t("st_last"))} · '
                       f'{e(date_text(last["unlocked_at"]))}</span>{e(last["name"])}</div></section>')
        if not todo and not secret:
            out.append(f'<section><div class="alert ok">{e(i18n.t("st_all", n=total))}</div></section>')

        # Borderlands 1: whose save the details come from (the last one played unless picked here)
        if bl1_char:
            chips = ''.join(
                f'<a class="chip{" on" if c["key"] == bl1_char["key"] else ""}" data-c="{e(c["key"] if i else "")}" '
                f'href="?tab=steam&amp;game=bl1e{"&amp;char=" + e(c["key"]) if i else ""}">'
                f'<strong>{e(c["character"])}</strong> {e(c["class"])} · {e(i18n.t("level_word"))} '
                f'<span class="num">{c["level"]}</span></a>' for i, c in enumerate(bl1_chars))
            out.append(f'<div class="chars"><span class="k">{e(i18n.t("bl1_char"))}</span>{chips}</div>')

        here_left = sum(1 for a in items if a['api'] in here and not a['unlocked'])
        out.append(zone_bar(place, zone_now.label(place, steam['zones'], lang) if place else '',
                            i18n.t('zn_ach', n=here_left) if here_left else i18n.t('zn_ach0'),
                            f'?tab=steam&amp;game={e(game or "")}'))

        def rarity_key(a: Dict[str, Any]) -> Tuple[float, int]:
            return (-(a['percent'] if a['percent'] is not None else -1.0), a['order'])

        out.append('<div class="seg">'
                   f'<span class="k">{e(i18n.t("st_sort"))}</span>'
                   f'<a data-s="rarity" href="?tab=steam&amp;sort=rarity&amp;game={e(game or "")}">'
                   f'{e(i18n.t("st_by_rarity"))}</a>'
                   f'<a data-s="zone" href="?tab=steam&amp;sort=zone&amp;game={e(game or "")}">'
                   f'{e(i18n.t("st_by_zone"))}</a></div>')
        if got:
            out.append('<div class="seg">'
                       f'<span class="k">{e(i18n.t("st_got"))}</span>'
                       f'<a data-o="1" href="?tab=steam&amp;got=1&amp;game={e(game or "")}">'
                       f'{e(i18n.t("st_got_show"))}</a>'
                       f'<a data-o="0" href="?tab=steam&amp;got=0&amp;game={e(game or "")}">'
                       f'{e(i18n.t("st_got_hide"))}</a></div>')
        if secret:
            out.append('<div class="seg">'
                       f'<span class="k">{e(i18n.t("st_sec"))}</span>'
                       f'<a data-sec="0" href="?tab=steam&amp;sec=0&amp;game={e(game or "")}">'
                       f'{e(i18n.t("st_sec_veil"))}</a>'
                       f'<a data-sec="1" href="?tab=steam&amp;sec=1&amp;game={e(game or "")}">'
                       f'{e(i18n.t("st_sec_reveal"))}</a></div>')

        # -- by zone: everything still to do in a map / DLC, in game order --
        out.append('<div class="v-zone"><div class="zones">')
        in_zone = {a['api'] for a in items if here_zones & set(a['zones'])}   # shown under the zone itself
        finished = []
        for zone in steam['zones']:
            key, kind = zone['key'], zone.get('kind') or 'any'
            members = [a for a in items if key in a['zones']]
            left = [a for a in members if not a['unlocked']]
            if not members:
                continue
            if not left:
                if kind in ('map', 'dlc', 'story'):
                    finished.append(steam_achievements.zone_label(zone, lang))
                continue
            done_n = len(members) - len(left)
            badge = ' <span class="tag dlc">DLC</span>' if kind == 'dlc' else ''
            shown = key in here_zones or any(a['api'] in here - in_zone for a in left)
            out.append(f'{section(left, shown)}<h2>{"📍 " if kind in ("map", "dlc") else ""}'
                       f'{e(steam_achievements.zone_label(zone, lang))}{badge}'
                       f'<span class="count num">{e(i18n.t("st_zone_left", left=len(left)))}</span>'
                       f'<span class="hint num">{e(i18n.t("st_zone_done_n", done=done_n, total=len(members)))}'
                       '</span></h2><div class="grid">'
                       + ''.join(ach_card(a, show_zone=False) for a in sorted(left, key=rarity_key))
                       + '</div></section>')
        out.append('</div>')
        if finished:
            out.append(f'<section class="nohere"><div class="zdone">{e(i18n.t("st_zones_done"))} :'
                       + ''.join(f'<span class="tag">{e(z)}</span>' for z in finished) + '</div></section>')
        out.append(f'<p class="sub" style="margin-top:14px">{e(i18n.t("st_zone_note"))}</p></div>')

        # -- by rarity: most common first --
        out.append('<div class="v-rarity">')
        if todo:
            out.append(f'{section(todo)}<h2>{e(i18n.t("st_todo"))}<span class="count num">{len(todo)}</span></h2>'
                       '<div class="grid">' + ''.join(ach_card(a) for a in sorted(todo, key=rarity_key))
                       + '</div></section>')
        if secret:
            out.append(f'{section(secret)}<h2>{e(i18n.t("st_hidden"))}<span class="count num">{len(secret)}</span>'
                       f'<span class="hint">{e(i18n.t("st_hidden_hint"))}</span></h2>'
                       '<div class="grid">' + ''.join(ach_card(a) for a in sorted(secret, key=rarity_key))
                       + '</div></section>')
        out.append('</div>')
        if got:
            out.append(f'<div class="v-got">{section(got)}<h2>{e(i18n.t("st_done"))}<span class="count num">{len(got)}</span></h2>'
                       '<div class="grid">'
                       + ''.join(ach_card(a) for a in sorted(got, key=lambda a: (-a['unlocked_at'], a['order'])))
                       + '</div></section></div>')
        out.append(f'<p class="sub" style="margin-top:22px">{e(i18n.t("st_note"))}</p>')
        return f'<div class="z-on">{"".join(out)}</div>' if place else ''.join(out)

    def challenges_html(self, place: Optional[Dict[str, Any]] = None) -> str:
        """Challenges tab: header, stat tiles and one card per challenge."""
        with self.lock:
            state, delta, error = self.state, list(self.delta_lines), self.error
            changed_at = self.changed_at
        title = i18n.t('title_tps' if self.game == 'tps' else 'title')
        appid = bl2_ca.GAMES[self.game]['appid']
        if state is None:
            if self.save is None and self.game == 'tps':
                return (hero(appid, title, f'<div class="ttl"><h1>{_esc(title)}</h1></div>')
                        + f'<section><div class="alert info">{_esc(i18n.t("no_save_" + self.game))}'
                        '</div></section>')
            return (f'<header class="top"><div class="ttl"><h1>{_esc(title)}</h1>'
                    f'<div class="who"><span class="stale">{_esc(error or i18n.t("waiting"))}</span>'
                    f'</div></div></header>')
        name_of, cat_of, e = bl2_ca._dn, bl2_ca._dcat, _esc
        meta, total = state['meta'], state['required_count']
        done, missing = state['done'], state['missing']
        needs = state.get('needs_unlock') or []
        hidden = state.get('area_hidden') or []
        pct = 100.0 * len(done) / total if total else 0.0
        try:
            saved_ts = int(os.path.getmtime(meta['file']))
        except (OSError, KeyError, TypeError):
            saved_ts = 0

        spots = zone_now.challenge_maps(self.game)
        here = {c['name'] for c in missing if place and place['map'] in spots.get(c['name'], [])}

        def section(cards: List[Dict[str, Any]]) -> str:
            return '<section>' if any(c['name'] in here for c in cards) else '<section class="nohere">'

        def ratio(c: Dict[str, Any]) -> float:
            return max(0.0, min(100.0, 100.0 * (c['value'] or 0) / c['target'])) if c['target'] else 0.0

        def card(c: Dict[str, Any], cls: str = '', why: str = '', badge: str = '') -> str:
            p = ratio(c)
            obj = bl2_ca._dobj(c)
            mine = ' here' if c['name'] in here else ''
            return (f'<div class="card {cls}{mine}"><div class="row"><span class="name" title="{e(name_of(c))}">'
                    f'{badge}{e(name_of(c))}</span><span class="val num"><strong>{c["value"]}</strong>'
                    f' / {c["target"]}</span></div><div class="bar"><i style="width:{p:.1f}%"></i></div>'
                    + (f'<div class="obj">{e(obj)}</div>' if obj else '')
                    + (f'<div class="why">{e(why)}</div>' if why else '')
                    + f'<span class="cat">{e(cat_of(c))}</span></div>')

        def step(n: int, label: str, sub: str, have: Any, need: Any, cls: str, status: str = '') -> str:
            have_n = have or 0
            p = max(0.0, min(100.0, 100.0 * have_n / need)) if need else 0.0
            return (f'<div class="step {cls}"><div class="row"><span class="lbl"><span class="n">{n}</span>'
                    f'{e(label)}</span><span class="val num"><strong>{have_n}</strong> / {need}</span></div>'
                    + (f'<div class="ssub">{sub}</div>' if sub else '')
                    + f'<div class="bar"><i style="width:{p:.1f}%"></i></div>'
                    + (f'<div class="st">{e(status)}</div>' if status else '') + '</div>')

        def lock_card(c: Dict[str, Any]) -> str:
            ready = c['value'] is not None and c['value'] >= c['target']
            obj = bl2_ca._dobj(c)
            if c.get('blocker_need'):
                b_have, b_need = c.get('blocker_have') or 0, c['blocker_need']
                first = step(1, i18n.t('ui_unlock_by'),
                             f'<strong>{e(c.get("blocker_name") or "?")}</strong> · '
                             f'{e(c.get("blocker_category") or "")} · '
                             f'{e(i18n.t("ui_tier", n=c.get("blocker_level") or "?"))}'
                             + (f'<br>{e(c["blocker_objective"])}' if c.get('blocker_objective') else ''),
                             b_have, b_need, 'done' if b_have >= b_need else 'blk',
                             i18n.t('ui_still', n=max(0, b_need - b_have)) if b_have < b_need else '')
            else:
                first = f'<div class="why">{e(c.get("unlock_text") or "")}</div>'
            second = step(2, i18n.t('ui_this'), e(obj), c['value'], c['target'],
                          'done' if ready else '',
                          i18n.t('ui_auto') if ready else i18n.t('ui_after'))
            mine = ' here' if c['name'] in here else ''
            return (f'<div class="card lock{mine}"><div class="row"><span class="name">🔒 {e(name_of(c))}</span></div>'
                    f'{first}{second}<span class="cat">{e(cat_of(c))}</span></div>')

        out = [f'<header class="top hero" style="background-image:url(/art/{appid}/hero)">'
               f'<img class="logo" src="/art/{appid}/logo" alt="{e(title)}" onerror="this.style.display=\'none\'">'
               f'<div class="ttl"><h1>{e(title)}</h1><div class="who">'
               f'<span class="chip"><strong>{e(meta["character"])}</strong>'
               f'{e(i18n.t("level_word"))} {e(str(meta["level"]))}</span>'
               f'<span class="chip" title="{e(str(meta["written"]))}">{e(i18n.t("ui_saved"))} '
               f'<strong class="num" data-ts="{saved_ts}">{e(_ago(saved_ts))}</strong></span>'
               f'</div></div><div class="ring" style="--p:{pct:.1f}"><b class="num">{pct:.0f}%</b></div>'
               '</header>',
               '<div class="stats">'
               f'<div class="stat ok"><div class="v num">{len(done)}<small style="font-size:.5em;color:var(--dim)">'
               f' / {total}</small></div><div class="k">{e(i18n.t("ui_done"))}</div></div>'
               f'<div class="stat"><div class="v num">{len(missing)}</div><div class="k">{e(i18n.t("ui_left"))}</div></div>']
        if needs:
            out.append(f'<div class="stat warn"><div class="v num">{len(needs)}</div>'
                       f'<div class="k">{e(i18n.t("ui_unlock"))}</div></div>')
        if hidden:
            out.append(f'<div class="stat info"><div class="v num">{len(hidden)}</div>'
                       f'<div class="k">{e(i18n.t("ui_hidden"))}</div></div>')
        out.append(f'</div><div class="big"><i style="width:{pct:.1f}%"></i></div>')

        if error:
            out.append(f'<div class="alert bad">{e(error)}</div>')
        if state.get('overflow'):
            out.append(f'<div class="alert bad">{e(i18n.t("wrapped", n=len(state["overflow"])))}</div>')
        if delta:
            stamp = f' · {e(changed_at)}' if changed_at else ''
            out.append(f'<section><div class="last"><span class="k">{e(i18n.t("ui_last"))}{stamp}</span>'
                       f'{e(delta[0].strip())}</div></section>')
        if not missing:
            out.append(f'<section><div class="alert ok">'
                       f'{e(i18n.t("all_done") if not hidden else i18n.t("all_visible_done"))}</div></section>')

        if missing:
            zones = steam_achievements.load_zones(self.game)['zones']
            out.append(zone_bar(place, zone_now.label(place, zones, i18n.LANG) if place else '',
                                i18n.t('zn_ch', n=len(here)) if here else i18n.t('zn_ch0'),
                                f'?tab=challenges&amp;game={self.game}'))
        if needs:
            out.append(f'{section(needs)}<h2>{e(i18n.t("ui_unlocks"))}<span class="count num">{len(needs)}</span></h2>'
                       '<div class="grid">')
            for c in sorted(needs, key=name_of):
                out.append(lock_card(c))
            out.append('</div></section>')

        todo = [c for c in missing if c not in needs and c not in hidden]
        if todo:
            out.append(f'{section(todo)}<h2>{e(i18n.t("ui_todo"))}<span class="count num">{len(todo)}</span></h2>'
                       '<div class="grid">')
            for c in sorted(todo, key=lambda c: -ratio(c)):
                out.append(card(c, 'near' if ratio(c) >= 75 else '', c.get('hint') or ''))
            out.append('</div></section>')

        if hidden:
            out.append(f'{section(hidden)}<h2>{e(i18n.t("ui_area"))}<span class="count num">{len(hidden)}</span></h2>'
                       '<div class="grid">')
            for c in hidden:
                out.append(card(c, 'area', c.get('unlock_text') or ''))
            out.append('</div></section>')
        return f'<div class="z-on">{"".join(out)}</div>' if place else ''.join(out)

    def title(self) -> str:
        with self.lock:
            state = self.state
        if state is None:
            return 'BL2 tracker - waiting'
        return (f"{len(state['done'])}/{state['required_count']} - "
                f"{len(state['missing'])} left - BL2")

    def payload(self, game: Optional[str] = None, char: Optional[str] = None) -> Dict[str, Any]:
        with self.lock:
            state = self.state
        game = self.pick_game(game)
        unlocked: List[List[str]] = []
        try:
            if game and game in {g['key'] for g in self.steam_games()}:
                st = self.steam_watcher(game).get()
                if st:
                    unlocked = [[a['api'], a['name'] or a['name_en']]
                                for a in st['items'] if a.get('unlocked')]
        except Exception:
            unlocked = []
        if state is None:
            return {'html': self.html(game, char), 'game': game, 'unlocked': unlocked,
                    'heading': i18n.t('title'), 'sub': i18n.t('waiting'),
                    'pct': 0, 'title': 'BL2 tracker - waiting', 'text': ''}
        total = state['required_count']
        done, left = len(state['done']), len(state['missing'])
        hidden = len(state.get('area_hidden') or [])   # map-gated only (challenge gates have their own line)
        meta = state['meta']
        sub = (f"{done}/{total} {i18n.t('challenges_word')} - " + i18n.t('left', n=left)
               + (' - ' + i18n.t('still_hidden', n=hidden) if hidden else '')
               + (i18n.t('unlock_short', n=len(state.get('needs_unlock') or []))
                  if state.get('needs_unlock') else '')
               + (' - ' + i18n.t('wrapped_counters', n=len(state['overflow'])) if state.get('overflow') else '')
               + f" | {meta['character']} {i18n.t('level_word')} {meta['level']} | "
               + f"{i18n.t('save_written')} {meta['written']}")
        return {'html': self.html(game, char), 'game': game, 'unlocked': unlocked,
                'heading': i18n.t('title'), 'sub': sub,
                'pct': round(100.0 * done / total, 1) if total else 0,
                'title': self.title(), 'text': '\n'.join(self.text(max_items=40, budget=200))}


# --------------------------------------------------------------------------
# surfaces
# --------------------------------------------------------------------------

def run_hud(live: Live, refresh: float = 1.0) -> None:
    """Redraw in place; works in any console (VT sequences)."""
    if os.name == 'nt':
        os.system('')                      # switches cmd.exe on to ANSI escapes
        os.system('title BL2 Challenge Accepted')
    sys.stdout.write('\x1b[2J')
    while not live.stopped:
        body = '\n'.join(live.text(budget=120))
        sys.stdout.write('\x1b[H' + body + '\n' + i18n.t('overlay_hint') + '\x1b[J')
        sys.stdout.flush()
        time.sleep(refresh)


class OverlayUnavailable(RuntimeError):
    """No usable display / no tkinter - fall back to the console view."""


def run_overlay(live: Live, alpha: float = 0.86, geometry: str = '+40+40',
                font_size: int = 10, rows: int = 14, anchor: str = 'nw',
                budget: int = 96) -> None:
    """Borderless panel; fills its monitor when placed with --big. Esc closes it."""
    import tkinter as tk

    try:
        root = tk.Tk()
    except tk.TclError as exc:                 # headless / no display / no window manager
        raise OverlayUnavailable(str(exc)) from exc
    root.title('BL2 Challenge Accepted')
    root.overrideredirect(True)
    root.geometry(geometry)
    root.configure(bg='#0d1117')
    try:
        root.attributes('-topmost', True)
        root.attributes('-alpha', alpha)
    except tk.TclError:
        pass

    body = tk.Label(root, justify='left', anchor=anchor, font=('Consolas', font_size),
                    bg='#0d1117', fg='#d7e0ea', padx=12, pady=10, text='starting...')
    body.pack(fill='both', expand=True)
    hint = tk.Label(root, justify='left', anchor='sw', font=('Consolas', max(8, font_size - 3)),
                    bg='#0d1117', fg='#6e7681', padx=12,
                    text=i18n.t('overlay_hint'))
    hint.pack(fill='x')

    drag: Dict[str, int] = {}

    def press(event):
        drag['x'], drag['y'] = event.x, event.y

    def move(event):
        root.geometry(f'+{root.winfo_x() + event.x - drag["x"]}+'
                      f'{root.winfo_y() + event.y - drag["y"]}')

    for widget in (root, body, hint):
        widget.bind('<Button-1>', press)
        widget.bind('<B1-Motion>', move)

    def close(_event=None):
        live.stop_now()
        root.destroy()

    root.bind('<Escape>', close)

    def tick():
        if live.stopped:
            close()
            return
        body.config(text='\n'.join(live.text(max_items=rows, budget=budget)))
        try:
            root.attributes('-topmost', True)
        except tk.TclError:
            pass
        root.after(1000, tick)

    tick()
    root.mainloop()


def run_server(live: Live, port: int, host: str = '127.0.0.1') -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        server_version = 'bl2-live/1.0'

        def _send(self, body: bytes, ctype: str, status: int = 200, cache: str = 'no-store',
                  extra: Optional[List[Tuple[str, str]]] = None) -> None:
            self.send_response(status)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', cache)
            self.send_header('Connection', 'close')
            for k, v in (extra or []):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def do_GET(self):  # noqa: N802
            try:
                from urllib.parse import parse_qs, urlsplit
                art = re.match(r'^/art/(\d{1,10})/(logo|hero|header)$', urlsplit(self.path).path)
                if art:   # game art from the local Steam library cache (known games only)
                    path = steam_achievements.art_path(int(art.group(1)), art.group(2))
                    if not path:
                        self._send(b'not found\n', 'text/plain; charset=utf-8', status=404)
                        return
                    with open(path, 'rb') as fh:
                        data = fh.read()
                    ctype = 'image/png' if path.endswith('.png') else 'image/jpeg'
                    self._send(data, ctype, cache='max-age=86400')
                    return
                if urlsplit(self.path).path == '/cl4p-sprite':   # optional custom robot animation
                    sprite = cl4p_sprite()
                    if not sprite:
                        self._send(b'not found\n', 'text/plain; charset=utf-8', status=404)
                        return
                    with open(sprite, 'rb') as fh:
                        data = fh.read()
                    self._send(data, SPRITE_EXT[os.path.splitext(sprite)[1]], cache='max-age=300')
                    return
                query = parse_qs(urlsplit(self.path).query)
                game = (query.get('game') or [None])[0]
                char = (query.get('char') or [None])[0]
                if self.path.startswith('/state.json'):
                    self._send(json.dumps(live.payload(game, char)).encode('utf-8'),
                               'application/json; charset=utf-8')
                    return
                if self.path.startswith('/health'):
                    self._send(b'ok\n', 'text/plain; charset=utf-8')
                    return
                tab = (query.get('tab') or ['challenges'])[0]
                sort = (query.get('sort') or ['rarity'])[0]
                viewer = (query.get('who') or [''])[0].strip()[:20]
                extra = []
                self._send(render_page(live, tab=tab, sort=sort, game=game, char=char,
                                       only=(query.get('only') or ['0'])[0] == '1',
                                       got=(query.get('got') or ['1'])[0] != '0',
                                       sec=(query.get('sec') or ['0'])[0] == '1',
                                       theme=(query.get('theme') or ['1'])[0] != '0',
                                       hid=(query.get('hid') or ['0'])[0] == '1',
                                       viewer=viewer).encode('utf-8'),
                           'text/html; charset=utf-8', extra=extra)
            except Exception as exc:  # noqa: BLE001 - never leave the browser hanging
                try:
                    if self.path.startswith('/state.json'):
                        self._send(json.dumps({'error': repr(exc)}).encode('utf-8'),
                                   'application/json; charset=utf-8', status=500)
                    else:
                        self._send((f'<!doctype html><meta charset="utf-8">'
                                    f'<body style="background:#0d1117;color:#ff7b72;'
                                    f'font:14px monospace;padding:20px">tracker error: '
                                    f'{_esc(repr(exc))}</body>').encode('utf-8'),
                                   'text/html; charset=utf-8', status=500)
                except OSError:
                    pass

        def do_HEAD(self):  # noqa: N802
            self.do_GET()

        def log_message(self, *args):  # keep the console clean
            pass

    try:
        srv = ThreadingHTTPServer((host, port), Handler)
    except OSError as exc:
        print(f'cannot serve on port {port}: {exc}\n'
              f'  (another copy of the tracker is probably already running - '
              f'close it, or use --serve 8789)', file=sys.stderr)
        return

    url = f'http://{"127.0.0.1" if host == "0.0.0.0" else host}:{port}/'
    print(f'dashboard: {url}')
    if host == '0.0.0.0':
        print(f'           http://{lan_ip()}:{port}/   (same Wi-Fi, phone/tablet)')
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.3)

    # prove the HTTP path works from this machine, so the console says so out loud
    try:
        import urllib.request
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/state.json', timeout=5) as resp:
            data = resp.read()
        print(f'self-check: GET /state.json -> {resp.status}, {len(data)} bytes of JSON, OK')
    except Exception as exc:  # noqa: BLE001
        print(f'self-check FAILED: {exc!r} - the page will load but stay empty',
              file=sys.stderr)
    while not live.stopped:
        time.sleep(1)


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        return s.getsockname()[0]
    except OSError:
        return 'localhost'
    finally:
        s.close()


# --------------------------------------------------------------------------
# multi-monitor placement
# --------------------------------------------------------------------------

def list_monitors() -> List[Tuple[int, int, int, int]]:
    """[(x, y, width, height)] in virtual-desktop coordinates, primary first."""
    if os.name == 'nt':
        try:
            import ctypes
            from ctypes import wintypes
            found: List[Tuple[int, int, int, int]] = []
            proc_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
                                           ctypes.POINTER(wintypes.RECT), ctypes.c_void_p)

            def cb(hmon, hdc, lprc, lparam):  # pragma: no cover - Windows only
                rect = lprc.contents
                found.append((rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top))
                return 1

            ctypes.windll.user32.EnumDisplayMonitors(None, None, proc_type(cb), None)
            if found:
                return _primary_first(found)
        except Exception:  # noqa: BLE001 - never let placement break the tracker
            pass
        return []
    try:  # Linux / X11, also used by the tests
        out = subprocess.run(['xrandr', '--listmonitors'], capture_output=True, text=True,
                             timeout=4).stdout
        found = []
        for line in out.splitlines()[1:]:
            m = re.search(r'(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)', line)
            if m:
                w, h, x, y = (int(v) for v in m.groups())
                found.append((x, y, w, h))
        return _primary_first(found)
    except (OSError, subprocess.SubprocessError):
        return []


def _primary_first(monitors: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int, int, int]]:
    for i, (x, y, _w, _h) in enumerate(monitors):
        if x == 0 and y == 0:
            return [monitors[i]] + monitors[:i] + monitors[i + 1:]
    return monitors


def resolve_geometry(args, monitors: List[Tuple[int, int, int, int]]
                     ) -> Tuple[str, Optional[str], Optional[Tuple[int, int]]]:
    """Return (geometry, note, (width, height)). --geometry wins; else --monitor N; else --big."""
    if args.geometry:
        m = re.match(r'(?:(\d+)x(\d+))?\+(-?\d+)\+(-?\d+)$', args.geometry.strip())
        size = (int(m.group(1)), int(m.group(2))) if m and m.group(1) else None
        return args.geometry, None, size
    want = args.monitor or (1 if args.big else None)
    if want is None:
        return '+40+40', None, None
    if not monitors:
        return ('+40+40',
                'could not enumerate monitors (is this a multi-monitor session?) - falling back '
                'to +40+40; if your spare screen is to the right, pass --geometry +1920+0',
                None)
    if not 1 <= want <= len(monitors):
        return ('+40+40',
                f'monitor {want} not found - {len(monitors)} detected, using the primary', None)
    x, y, w, h = monitors[want - 1]
    if args.big:
        return (f'{w}x{h}+{x}+{y}', f'filling monitor {want}/{len(monitors)} ({w}x{h}+{x}+{y})',
                (w, h))
    return (f'+{x + 40}+{y + 40}', f'panel on monitor {want}/{len(monitors)} at +{x + 40}+{y + 40}',
            (w, h))


def layout_for(height: int, font_size: Optional[int] = None,
               rows: Optional[int] = None) -> Tuple[int, int]:
    """Font size and row count that fill a screen of this height without clipping.

    ~one text line per 55 px of screen height keeps it readable across a room:
    20pt on 1080p, 26pt on 1440p, 39pt on 2160p.
    """
    size = font_size or max(12, min(40, round(height / 55)))
    line_px = size * 1.35
    usable = max(150, height - 95)          # header, progress bar, hint line
    count = rows or max(6, int(usable / line_px) - 8)
    return size, count


def overlay_selftest(save: str) -> int:
    """Build the real overlay under a display, tick it twice, read its text back."""
    import tkinter as tk
    live = Live(save, interval=1)
    # load state synchronously so the test does not depend on thread timing
    live.state = bl2_ca.analyze(save)

    root = tk.Tk()
    root.overrideredirect(True)
    root.geometry('+5+5')
    label = tk.Label(root, justify='left', anchor='nw', font=('Consolas', 10),
                     bg='#0d1117', fg='#d7e0ea', padx=10, pady=8, text='')
    label.pack(fill='both', expand=True)
    shots = []

    def tick():
        shots.append('\n'.join(live.text()))
        label.config(text=shots[-1])
        if len(shots) < 2:
            root.after(300, tick)
        else:
            root.after(300, root.destroy)

    tick()
    root.mainloop()
    print('overlay selftest: window built, rendered '
          f'{len(shots)} refresh(es), {len(shots[0].splitlines())} lines')
    print('---- overlay text ----')
    print(shots[-1])
    ok = shots[0] == shots[1] and 'Challenge Accepted' in shots[1]
    print('---- stable across refreshes:', ok, '----')
    return 0 if ok else 1


def bl1_selftest() -> None:
    """Borderlands 1 details, from a save built here (no real save needed)."""
    import struct
    import tempfile

    def text(v: str) -> bytes:
        return struct.pack('<i', len(v) + 1) + v.encode('cp1252') + b'\0'

    def ints(*v: int) -> bytes:
        return struct.pack(f'<{len(v)}i', *v)

    def mission(code: str, status: int) -> bytes:
        return text(code) + ints(status, 0, 0, 1) + text('None') + ints(1)

    codes = list(bl1_details._missions()['claptraps'])
    first = ints(0) + text(codes[0]) + ints(2) + mission(codes[0], 4) + mission(codes[1], 1)
    second = ints(1) + text(codes[0]) + ints(1) + mission(codes[0], 1)     # started again: still done
    blob = (b'WSG' + ints(2) + b'PLYR' + ints(39) + text('gd_lilith.Character.CharacterClass_Lilith')
            + ints(12, 0, 0, 0, 0, 0) + ints(0) + ints(0, 0, 0, 0) + ints(0) + ints(0) + ints(12, 2) + ints(0)
            + ints(0, 3, 0) + struct.pack('<H', 1) + struct.pack('<HBi', bl1_save.STAT_ARID_MISSIONS, 1, 7)
            + ints(1) + text('Fyrestone') + text('Fyrestone') + ints(*[0] * 8)
            + ints(2) + first + second + ints(60) + text('20260101000000') + text('Test'))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'Save0001.sav')
        with open(path, 'wb') as fh:
            fh.write(blob)
        char = bl1_save.Roster([path]).pick('nobody')      # unknown character: the last one played
    assert char and (char['character'], char['class'], char['level']) == ('Test', 'Lilith', 12), char
    assert char['stats'] == {bl1_save.STAT_ARID_MISSIONS: 7}, char['stats']
    dets = bl1_details.details(char, [{'api': 'Achievement_15', 'desc': 'Reached Level 10'},
                                      {'api': 'Achievement_16', 'desc': 'Reached Level 20'}])
    claptraps = dets['Achievement_46']
    assert (claptraps['done'], claptraps['total']) == (1, 10), claptraps
    assert sorted(i['state'] for i in claptraps['items'])[:2] == ['active', 'done']
    assert (dets['Achievement_15']['done'], dets['Achievement_16']['done']) == (10, 12), 'levels'
    for cut in range(0, len(blob) - 5, 7):                 # the game may be mid-write
        try:
            bl1_save.parse(blob[:cut])
        except bl1_save.SaveError:
            continue
        raise AssertionError(f'a save cut at byte {cut} must be refused')
    print('bl1 selftest OK - save reading, missions, levels, truncated saves')


def zone_selftest() -> None:
    """Where the player is: map tables, the first game's log, and the recent saves' formats."""
    import struct
    import tempfile
    from borderlands.datautil.protobuf import write_protobuf

    for game in ('bl1', 'bl2', 'tps', 'bl3', 'ttw', 'bl4'):
        table = zone_now.tables(game)
        keys = {z['key'] for z in steam_achievements.load_zones(game)['zones']}
        for code, (name, zones) in table['maps'].items():
            assert (name or zones) and set(zones) <= keys, (game, code, zones)
        assert set((table.get('stations') or {}).values()) <= set(table['maps']), game
        if game in bl2_ca.GAMES:
            names = {c.name for c in bl2_ca.GAMES[game]['app'](['-q', 'x']).challenges.values()}
            for challenge, codes in zone_now.challenge_maps(game).items():
                assert challenge in names and set(codes) <= set(table['maps']), (game, challenge)

    assert zone_now.station_map('bl2', 'IceToSanctuary') == 'ice_p'
    assert zone_now.station_map('tps', 'Zone_3.InnerHullToLaser') == 'innerhull_p'
    assert zone_now.station_map('bl2', 'None') is None
    root = '/Game/GameData/FastTravel/'
    for game, path, code in (
            ('bl3', root + 'FTS_DesertVault.FTS_DesertVault', 'desertvault'),
            ('bl3', root + 'FTS_Desert2.FTS_Desert2', 'desert'),
            ('bl3', root + 'ResurrectTravelStations/AutoGen/Monastery/RTS_AUTOGEN_X_87.RTS_AUTOGEN_X_87', 'monastery'),
            ('bl3', '/Game/PatchDLC/Hibiscus/GameData/FastTravel/FTS_DLC2_VillageGardens.X', 'village'),
            ('bl3', '/Game/PatchDLC/Alisma/GameData/FastTravel/FTS_New.FTS_New', 'alisma'),
            ('ttw', root + 'LevelTravelStations/LTS_Overworld_Climb.LTS_Overworld_Climb', 'overworld')):
        assert zone_now.path_map(game, path) == code, (path, zone_now.path_map(game, path))
    for args, code in ((('World_P', 'mountains_RegionA', ''), 'mountains'),
                       (('World_P', 'KairosGeneric', 'World_P.FT_SHA_ZanesBar'), 'shatteredlands'),
                       (('Vault_Grasslands_P', '', ''), 'grasslands'), (('Cello_P', '', ''), 'cello_p'),
                       (('Raid1_P', '', ''), None)):
        assert zone_now.bl4_map(*args) == code, (args, zone_now.bl4_map(*args))

    # AES-256: the example of FIPS 197, appendix C.3
    plain = zone_now.aes256_ecb_decrypt(bytes(range(32)), bytes.fromhex('8ea2b7ca516745bfeafc49904b496089'))
    assert plain.hex() == '00112233445566778899aabbccddeeff', plain.hex()

    # Borderlands 3: a save encrypted here, on its second playthrough
    body = write_protobuf({14: [[0, 1]], 52: [[2, b'FTS_City.FTS_City'], [2, b'FTS_Beach.FTS_Beach']]})
    coded = bytearray()
    for i, b in enumerate(body):
        before = coded[i - 32] if i >= 32 else zone_now._UE4_PREFIX[i]
        coded.append(b ^ before ^ zone_now._UE4_XOR[i % 32])
    text = struct.pack('<i', 4) + b'abc\0'
    blob = (b'GVAS' + bytes(18) + text + bytes(4) + struct.pack('<i', 1) + bytes(20) + text
            + struct.pack('<i', len(coded)) + bytes(coded))
    station = zone_now.ue4_station('bl3', blob)
    assert station and zone_now.path_map('bl3', station) == 'beach', station
    try:
        zone_now.ue4_station('bl3', blob[:-3])
        raise AssertionError('a truncated save must be refused')
    except ValueError:
        pass

    # Borderlands 1: the log is followed as it grows, and starts over at each launch
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'Launch.log')

        def write(mode: str, data: str) -> Optional[str]:
            with open(path, mode) as fh:
                fh.write(data)
            return log.get()['map']

        log = zone_now.LogFollower(lambda: [path])
        assert write('w', 'Log: open 1\nLog: LoadMap: menumap?Name=x\n') is None
        assert write('a', 'Log: preparing map change from menumap to FakeEntry\n'
                          'Log: preparing map change from FakeEntry to arid_p\nLog: prep') == 'arid_p'
        assert write('a', 'aring map change from arid_p to Dry_P\n') == 'dry_p'
        assert write('a', 'Log: LoadMap: menumap\n') == 'dry_p'
        assert write('w', 'Log: open 2\n') is None

        locator = zone_now.Locator()
        locator.sources = {'bl1e': log}
        write('a', 'Log: preparing map change from Loader to dlc4_ss_canyon_p\n')
        now = time.time()
        assert locator.locate('bl1e', 'Fyrestone', now)['zones'] == ['dlc_claptrap'], 'the log wins'
        assert locator.locate('bl1e', 'Fyrestone', now, use_log=False)['map'] == 'arid_p', 'other character'
        assert locator.locate('bl1e', 'Fyrestone', now + 9000)['map'] == 'arid_p', 'log older than the save'
        assert locator.locate('bl2', 'None', now) is None and locator.locate('bl4') is None
    print('zone selftest OK - map tables, Borderlands 1 log, Borderlands 3 and 4 formats')


def selftest() -> int:
    bl1_selftest()
    zone_selftest()
    """Pure-logic checks: monitor placement, primary ordering, empty-state payload."""
    from argparse import Namespace

    def ns(**kw):
        base = {'geometry': None, 'monitor': None, 'big': False}
        base.update(kw)
        return Namespace(**base)

    mons = [(0, 0, 1920, 1080), (1920, 0, 2560, 1440)]
    assert resolve_geometry(ns(monitor=2), mons)[0] == '+1960+40'
    assert resolve_geometry(ns(monitor=1), mons)[0] == '+40+40'
    assert resolve_geometry(ns(monitor=2, big=True), mons)[0] == '2560x1440+1920+0'
    assert resolve_geometry(ns(big=True), mons)[0] == '1920x1080+0+0'
    assert resolve_geometry(ns(geometry='+10+10'), mons)[0] == '+10+10'
    assert resolve_geometry(ns(geometry='2560x1440+0+0'), mons)[2] == (2560, 1440)
    assert resolve_geometry(ns(monitor=9), mons)[0] == '+40+40'
    assert 'not found' in resolve_geometry(ns(monitor=9), mons)[1]
    assert resolve_geometry(ns(monitor=2), [])[1], 'empty monitor list must warn'
    assert resolve_geometry(ns(monitor=2, big=True), mons)[2] == (2560, 1440)
    assert _primary_first([(1920, 0, 2560, 1440), (0, 0, 1920, 1080)])[0] == (0, 0, 1920, 1080)
    assert _primary_first(mons) == mons
    assert _primary_first([]) == []

    # big-screen layout: font grows with the panel, text still fits with a margin
    assert layout_for(1080) == (20, 28), layout_for(1080)
    assert layout_for(1440)[0] == 26, layout_for(1440)
    assert layout_for(2160)[0] == 39, layout_for(2160)
    assert layout_for(1080, font_size=12)[0] == 12
    assert layout_for(1080, rows=5)[1] == 5
    for height in (1080, 1440, 2160):
        size, count = layout_for(height)
        used = (count + 8) * size * 1.35
        assert used <= height - 80, (height, size, count, used)

    live = Live('no-such-file.sav', 1)
    body = live.payload()
    assert i18n.t('waiting') in body['sub'] and body['pct'] == 0, body

    # regression: the dashboard must render real data, not blow up on it
    try:
        save = bl2_ca.resolve_save(None)
    except bl2_ca.SaveError:
        save = None
    if save and os.path.exists(save):
        rendering = Live(save, 1)
        rendering.state = bl2_ca.analyze(save)
        data = rendering.payload()
        page = render_page(rendering)
        assert data['html'] and data['text'], data
        assert 0 <= data['pct'] <= 100, data
        assert i18n.t('challenges_word') in data['sub'], data['sub']
        assert data['sub'] in page and 'http-equiv="refresh"' in page, 'page must be server-rendered'
        assert 'connecting...' not in page, 'page must never show a placeholder state'
        assert '<span' in page, 'page must carry the colour-coded rows'
        assert 'class="tabs"' in page and 'class="p-steam"' in page, 'page must carry both tabs'
        assert 'data-tab="steam"' in render_page(rendering, tab='steam'), 'tab=steam must select it'
        assert 'data-tab="challenges"' in render_page(rendering, tab='<bogus>'), 'unknown tab falls back'
        assert 'data-sort="zone"' in render_page(rendering, tab='steam', sort='zone'), 'sort=zone must select it'
        assert 'data-sort="rarity"' in render_page(rendering, sort='<bogus>'), 'unknown sort falls back'
        assert 'id="cl4p"' in page and '__LINES__' not in page, 'easter egg must be wired in'
        assert all(f'[data-game={k}]' in page for k in steam_achievements.THEMES), 'every game needs a theme'
        games = rendering.steam_games()
        for g in games:
            steam = rendering.steam_watcher(g['key']).get()
            assert steam and steam['total'] > 0 and 0 <= steam['unlocked'] <= steam['total'], g['key']
            page = render_page(rendering, tab='steam', sort='zone', game=g['key'])
            assert f'data-game="{g["key"]}"' in page, g['key']
            zfile = os.path.join(steam_achievements.ZONES_DIR, g['zones'] + '.json')
            if os.path.exists(zfile):   # a zone file must place every achievement, with known zones
                zones = steam_achievements.load_zones(g['zones'])
                keys = {z['key'] for z in zones['zones']}
                missing = [a['api'] for a in steam['items'] if a['api'] not in zones['places']]
                assert not missing, (g['key'], missing)
                unknown = [z for p in zones['places'].values() for z in p.get('zones') or [] if z not in keys]
                assert not unknown, (g['key'], unknown)
            print(f"steam selftest OK - {g['short']}: {steam['unlocked']}/{steam['total']}, "
                  f"zones {'yes' if os.path.exists(zfile) else 'not yet'}")
        if not games:
            print('steam selftest skipped - no Borderlands game in the local Steam cache')
        # a game this PC's Steam cache lacks: greyed pill, and its page says how to get it
        saved = rendering._games
        rendering._games = (time.time(), [g for g in steam_achievements.GAMES if g['key'] != 'tps'])
        page = render_page(rendering, tab='steam', game='tps')
        assert 'gpill gmiss on' in page and i18n.t('st_missing_body')[:30] in page, 'missing game page'
        rendering._games = saved
        print('steam selftest OK - a game missing from the Steam cache is greyed out and explained')

        # BL2 achievement details: explorer maps, missions and challenges from the save
        page = render_page(rendering, tab='steam', game='bl2')
        dets = bl2_details.details(rendering.state, i18n.LANG)
        world = dets.get('Achievement_28')
        assert world and f'{world["done"]}/{world["total"]}' in page, 'World Traveler details'
        assert 'data-det="Achievement_49"' in page and 'class="det"' in page, 'Did It All details'
        assert len(bl2_details._missions()['did_it_all']) > 90, 'side mission list'
        print(f'details selftest OK - World Traveler {world["done"]}/{world["total"]} maps, '
              f'Did It All {dets["Achievement_49"]["done"]}/{dets["Achievement_49"]["total"]} missions')

        # current zone: matching cards are highlighted, and the filter only acts when a zone is known
        locate = rendering.locator.locate
        rendering.locator.locate = lambda *a, **k: {'map': 'ice_p', 'name': 'Three Horns - Divide',
                                                    'zones': ['three_horns'], 'ts': int(time.time())}
        page = render_page(rendering, tab='steam', game='bl2', only=True)
        assert 'data-only="1"' in page and 'class="zbar"' in page and 'class="z-on"' in page, 'zone bar'
        assert i18n.t('zn_now') in page and re.search(r'class="card ach \w+ here"', page), 'highlighted card'
        rendering.locator.locate = lambda *a, **k: None
        page = render_page(rendering, tab='steam', game='bl2', only=True)
        assert 'class="zbar"' not in page and 'class="z-on"' not in page and ' here"' not in page, 'unknown zone'
        rendering.locator.locate = locate
        print('zone selftest OK - highlighting and filter')
        assert 'data-got="1"' in page and 'class="v-got"' in page, 'unlocked achievements are shown by default'
        assert 'data-got="0"' in render_page(rendering, tab='steam', game='bl2', got=False), 'and can be hidden'

        # The Pre-Sequel's Challenger: no save yet, then a test save built from this BL2 one
        # (its player data, with a Pre-Sequel challenge block written by the save library).
        import tempfile
        from borderlands.bltps import AppTPS
        from borderlands.challenges import wrap_challenges
        from borderlands.datautil.protobuf import read_protobuf, write_protobuf
        rendering.tps = Live(None, 1, game='tps')
        page = render_page(rendering, tab='challenges', game='tps')
        assert i18n.t('no_save_tps')[:30] in page, 'Pre-Sequel without a save must say how to get one'
        tps = AppTPS(['-q', save])
        pb = read_protobuf(tps.unwrap_player_data(tps._read_input_file()))
        by = {ch.name: cid for cid, ch in tps.challenges.items()}
        values = {cid: ch.levels[0] for cid, ch in tps.challenges.items()}
        values[by['Get a Rocket up Ya']] = 3        # rocket chain not started: its hidden ones wait
        values[by['Big Game Hunt']] = 0             # kraggons: to do in Serenity's Waste
        values[by['Collateral Damage']] = 7         # past its target, but still hidden in the game
        blob = wrap_challenges(data={'unknown': 4, 'challenges': [
            {'id': cid, 'first_one': 6, 'total_value': v, 'second_one': 1, 'previous_value': 0}
            for cid, v in values.items()]}, endian=tps.config.endian)
        pb[15] = [(pb[15][0][0], blob)]
        pb[17] = [[2, b'MoonsurfaceToDeadsurface']]
        with tempfile.TemporaryDirectory() as tmp:
            fake = os.path.join(tmp, 'Save0001.sav')
            with open(fake, 'wb') as fh:
                fh.write(tps.wrap_player_data(write_protobuf(pb)))
            st = bl2_ca.analyze(fake, 'tps')
            assert st['required_count'] == len(tps.challenges), 'every TPS challenge counts'
            names = {c['name'] for c in st['missing']}
            assert {'Get a Rocket up Ya', 'Collateral Damage', 'Hand of God', 'Punker Buster',
                    'Missile Magnet'} <= names, names
            assert any(c['name'] == 'Collateral Damage' and c['blocked'] for c in st['missing'])
            assert bl2_ca.snapshot_path(fake, 'tps') != bl2_ca.snapshot_path(fake), 'own snapshot file'
            rendering.tps.save, rendering.tps.state = fake, st
            page = render_page(rendering, tab='challenges', game='tps')
            assert i18n.t('title_tps') in page and '/art/261640/hero' in page, 'Pre-Sequel challenges panel'
            assert f'{len(st["done"])}/{st["required_count"]}' in page, 'tab count'
            assert "<strong>Serenity's Waste</strong>" in page, 'Pre-Sequel zone'
            assert re.search(r'class="card  here"><div class="row"><span class="name" title="Big Game Hunt"', page)
        rendering.tps = None
        print(f'tps selftest OK - Challenger: {len(st["done"])}/{st["required_count"]} on a test save, '
              'hidden rocket chain held back')
        print(f'serve selftest OK [{i18n.LANG}] - / and /state.json render from '
              f'{os.path.basename(save)} ({data["pct"]}%, {len(data["text"].splitlines())} lines)')
    else:
        print('serve selftest skipped - no save found to render from')
    print('selftest OK - monitor placement, primary-first ordering, empty-state payload')
    return 0


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass

    ap = argparse.ArgumentParser(description='Live view of Borderlands 2 "Challenge Accepted"')
    ap.add_argument('--save', help='path to the .sav (default: auto-detect / same config as bl2_ca)')
    ap.add_argument('--tps-save', help="path to a Pre-Sequel .sav for the dashboard's Challenger tab "
                                       '(default: the most recently written one found)')
    ap.add_argument('--overlay', action='store_true', help='borderless HUD window')
    ap.add_argument('--monitor', type=int, metavar='N',
                    help='place the panel on monitor N (1 = primary) - for a spare screen')
    ap.add_argument('--big', action='store_true',
                    help='fill the chosen monitor with a large, read-from-a-distance layout')
    ap.add_argument('--font-size', type=int, help='overlay font size (default 10, 15 with --big)')
    ap.add_argument('--rows', type=int, help='how many remaining challenges to show')
    ap.add_argument('--list-monitors', action='store_true', help='print detected monitors and exit')
    ap.add_argument('--serve', type=int, metavar='PORT', help='serve a web dashboard on this port')
    ap.add_argument('--lan', action='store_true', help='let the dashboard be reached from other devices')
    ap.add_argument('--hud', action='store_true', help='redraw in this console instead')
    ap.add_argument('--interval', type=float, default=2.0, help='save poll interval, seconds')
    ap.add_argument('--alpha', type=float, default=0.86, help='overlay opacity 0.3-1.0 (use 1.0 on a spare screen)')
    ap.add_argument('--geometry', help='explicit window position/size, e.g. 1920x1080+1920+0')
    ap.add_argument('--lang', choices=['fr', 'en'], help='UI/challenge language (default: fr)')
    ap.add_argument('--selftest', action='store_true', help='check the placement logic without a save')
    ap.add_argument('--selftest-overlay', metavar='SAVE', help=argparse.SUPPRESS)
    args = ap.parse_args()

    i18n.set_lang(args.lang)
    if args.selftest:
        return selftest()

    if args.list_monitors:
        monitors = list_monitors()
        if not monitors:
            print('no monitor information available on this system')
            return 1
        for i, (x, y, w, h) in enumerate(monitors, 1):
            tag = ' (primary)' if i == 1 else ''
            print(f'monitor {i}{tag:<10} {w}x{h} at +{x}+{y}')
        return 0

    if args.selftest_overlay:
        return overlay_selftest(args.selftest_overlay)

    try:
        save = bl2_ca.resolve_save(args.save)
    except bl2_ca.SaveError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if not os.path.exists(save):
        print(f'save not found: {save} (the tracker keeps looking once it appears)',
              file=sys.stderr)

    live = Live(save, interval=args.interval)
    watcher = threading.Thread(target=live.poll_forever, daemon=True)
    watcher.start()
    if args.serve:   # the dashboard also tracks the Pre-Sequel's Challenger (found on its own)
        tps_saves = [args.tps_save] if args.tps_save else bl2_ca.find_saves('tps')
        live.tps = Live(tps_saves[0] if tps_saves else None, interval=args.interval, game='tps')
        threading.Thread(target=live.tps.poll_forever, daemon=True).start()

    if args.serve:
        host = '0.0.0.0' if args.lan else '127.0.0.1'
        threading.Thread(target=run_server, args=(live, args.serve, host), daemon=True).start()

    if not (args.overlay or args.hud or args.serve):
        args.hud = True

    try:
        if args.overlay:
            geometry, note, size = resolve_geometry(args, list_monitors())
            if note:
                print(note, file=sys.stderr)
            font_size, rows = (args.font_size, args.rows)
            if args.big:
                auto_font, auto_rows = layout_for(size[1] if size else 1080)
                font_size = font_size or auto_font
                rows = rows or auto_rows
            run_overlay(live, alpha=args.alpha, geometry=geometry,
                        font_size=font_size or 10, rows=rows or 14,
                        anchor='center' if args.big else 'nw',
                        budget=176 if args.big else 96)
        elif args.hud:
            run_hud(live)
        else:
            while not live.stopped:            # server-only: stay alive
                time.sleep(1)
    except (ImportError, OverlayUnavailable) as exc:   # no tkinter, or no usable display
        _log_error('overlay unavailable: %r' % (exc,))
        print(f'overlay unavailable ({exc}) - falling back to the console view', file=sys.stderr)
        run_hud(live)
    except KeyboardInterrupt:
        pass
    except Exception:                          # noqa: BLE001 - log it, pythonw hides a console
        _log_error('')
        raise
    live.stop_now()
    return 0


def _log_error(note: str) -> None:
    import traceback
    path = os.path.join(HERE, 'bl2_live_error.log')
    try:
        with open(path, 'a', encoding='utf-8') as fh:
            fh.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} {note}\n{traceback.format_exc()}")
    except OSError:
        pass


if __name__ == '__main__':
    sys.exit(main())
