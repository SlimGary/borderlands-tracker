<div align="center">

<img src="docs/claptrap-banner.webp" alt="A small yellow robot rolling across the banner" width="900">

# Borderlands Tracker

**Every achievement you still owe the Borderlands series, live, on a second screen.**

Steam achievements for all seven games, hidden ones included, sorted by rarity or by map,<br>
plus a live tracker for the two big "finish every challenge" grinds:
**Challenge Accepted** (BL2) and **Challenger** (The Pre-Sequel).

[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-f2bb1f?style=flat-square)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776ab?style=flat-square&logo=python&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-Proton%20%2F%20native-1d1d1d?style=flat-square&logo=linux&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078d4?style=flat-square&logo=windows&logoColor=white)
![No dependencies](https://img.shields.io/badge/pip%20install-nothing-2ea44f?style=flat-square)

<img src="docs/challenges-bl2.webp" alt="Borderlands 2 Challenge Accepted tracker" width="860">

</div>

---

## <img src="docs/claptrap-wave.png" height="34" align="top" alt=""> What it does

<table>
<tr>
<td width="50%" valign="top">

### 🏆 Steam achievements, every game

- **BL1** (Enhanced *and* original), **BL2**, **The Pre-Sequel**, **BL3**,
  **Tiny Tina's Wonderlands** and **BL4**, one button each
- **Hidden achievements** too, blurred until you hover them (no spoilers by accident)
- Sort **by rarity** (easiest first, with the % of players) or **by zone**: see what is
  left to do on the map you are standing in
- **Knows which map you are on**, in every game: what can be done there is highlighted, and one
  click shows only that
- A hint under every achievement: where to go, what to do, and what is **missable**
- Each game wears its own colours, logo and art

</td>
<td width="50%" valign="top">

### 🎯 The challenge grinds

- **BL2 – Challenge Accepted**: all 114 challenges, read straight from your save
- **The Pre-Sequel – Challenger**: all 135 challenges, same view
- **BL2 – "Details" on achievement cards**: what is done and what is left, straight from the
  save. This covers maps for World Traveler and the explorers (with the named locations to look
  for), side missions for Did It All and the DLC, and challenges.
- **BL1 Enhanced – "Details" too**: missions left per region and who gives them, Claptrap
  rescues, DLC missions and levels, for the character of your choice
- Shows **only what is left**, closest to done first, updated as soon as the game saves
- Knows the **hidden challenges** and tells you which other challenge to push to reveal them
- Warns you about **wrapped counters** that can block the achievement

</td>
</tr>
</table>

Runs as a **web dashboard** (open it on a second monitor, a tablet or your phone), a small
**always-on-top panel** over the game, or a **console view**. No account, no API key, nothing
to install with pip: it reads your save and your local Steam cache.

## 📸 Screenshots

<table>
<tr>
<td width="50%"><img src="docs/steam-bl3-zone.webp" alt="BL3 achievements sorted by zone"><br>
<sub><b>BL3, sorted by zone</b>: what is left on each map, DLC included</sub></td>
<td width="50%"><img src="docs/challenges-tps.webp" alt="The Pre-Sequel Challenger tracker"><br>
<sub><b>The Pre-Sequel, Challenger</b>: hidden challenges and what unlocks them</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/steam-bl4.webp" alt="BL4 achievements sorted by rarity"><br>
<sub><b>BL4, by rarity</b>: the easy ones first, with a hint for each</sub></td>
<td width="50%"><img src="docs/steam-ttw.webp" alt="Wonderlands hidden achievements"><br>
<sub><b>Wonderlands</b>: hidden achievements stay blurred until you ask</sub></td>
</tr>
</table>

## 🚀 Quick start

<table>
<tr>
<th width="50%">🐧 Linux (Steam / Proton)</th>
<th width="50%">🪟 Windows</th>
</tr>
<tr>
<td valign="top">

```bash
git clone https://github.com/SlimGary/borderlands-tracker
cd borderlands-tracker
./serve.sh
```

Then open <http://127.0.0.1:8788/>.<br>
Needs `python3` (3.8+). For the floating panel:
`sudo apt install python3-tk`.

</td>
<td valign="top">

1. Install [Python 3](https://www.python.org/downloads/)
   (tick **"Add python.exe to PATH"**)
2. **Code → Download ZIP** above, extract it
3. Double-click **`serve.bat`**
4. Open <http://127.0.0.1:8788/>

Allow Python in the firewall prompt (private networks) to open the dashboard from your phone.

</td>
</tr>
</table>

Saves and Steam are found on their own: any Steam library, any drive, Proton or native,
Documents moved to OneDrive or another disk.

| Linux | Windows | What you get |
|---|---|---|
| `./serve.sh` | `serve.bat` | the web dashboard only, reachable from your phone |
| `./screen.sh 2` | `screen.bat 2` | fills monitor 2 with the tracker, and serves the dashboard |
| `./live.sh` | `live.bat` | small always-on-top panel for the screen you play on |
| `./hud.sh` | `hud.bat` | console view (works over SSH) |
| `./bl2_ca.sh --list-saves` | `bl2_ca.bat --list-saves` | every BL2 character and its progress |

Add `--lang en` for English (French is the default). Direct links work too, for example
`http://127.0.0.1:8788/?tab=steam&game=bl3&sort=zone`.

## <img src="docs/claptrap.webp" height="56" align="middle" alt=""> A visitor

Leave the dashboard open long enough and a certain one-wheeled robot rolls across the screen
every three minutes to share his opinion on your progress. Click him if you dare. Impatient?
Type `cl4p` on the page.

Bring your own animation if you like: drop `cl4p.webm` (or `.webp`, `.gif`, `.png`) in
`assets/`. A `.webm` can come with `assets/cl4p.json` describing his path across the screen.

## 📖 More

The **[full guide](README-LINUX.md)** covers everything else: pinning a save, the overlay on
Proton, multi-monitor placement, how hidden challenges and wrapped counters work, every
command-line option and every file.

## 📜 License and credits

GPL-3.0, see [LICENSE](LICENSE).

- Named locations per map from the [segmentnext.com guide](https://segmentnext.com/borderlands-2/named-locations).
- Which challenge to work on where: based on the trophy guides of
  [fuzionbyte.com](https://www.fuzionbyte.com/borderlands-2-challenge-accepted-trophy-guide/).
- Station and map names from the data dumps behind [Gibbed's save editors](https://github.com/gibbed).
- Save-file reading adapted from [apocalyptech/borderlands2](https://github.com/apocalyptech/borderlands2) (GPL-3.0).
- Borderlands, Claptrap and the game art and clip used here belong to Gearbox Software and 2K.
  This is an unofficial fan project, not affiliated with or endorsed by them.

<div align="center"><sub>Minion, your achievements won't unlock themselves. Probably.</sub></div>
