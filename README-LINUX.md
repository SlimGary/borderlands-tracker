# Borderlands tracker (Linux / Proton)

A live web dashboard for the Borderlands series, built for Linux and Proton:

- **Steam achievements for every game** (BL1, BL1 Enhanced, BL2, The Pre-Sequel, BL3,
  Tiny Tina's Wonderlands, BL4): hidden ones included, sorted by rarity or by zone. The game
  buttons sit at the top of the page.
- **Borderlands 2: the Challenge Accepted tracker** (complete all 114 base-game
  non-level-specific challenges). It reads your save file and shows **only what is still
  missing**, live, while you play. It appears as the "Challenges" tab when BL2 is selected.
- **Borderlands 2: a "Details" toggle on achievement cards** that the save can track. It unfolds
  what is done (✓) and what is left (✗):
  - World Traveler and the regional or DLC explorer achievements list maps. The save records which
    maps have all their named locations discovered. Under each missing map are the named locations
    a guide gives for it (segmentnext.com), so you know where to look under the fog.
  - Did It All, Went Five Rounds and the DLC mission achievements list missions, including the
    ones in progress, failed or ready to turn in. The data covers every playthrough of the
    character.
  - Challenge Accepted lists challenges.

  Mission lists and French names come from the game's own localization files, collected in
  `assets/bl2_missions.json`. English names are written by hand.
- **The Pre-Sequel: the same for Challenger** (level 1 of all 135 challenges with one
  character; location challenges do not count), in the web dashboard's "Challenges" tab when
  the Pre-Sequel is selected. Its save is found on its own (`--tps-save PATH` to pin one).
  Hidden challenges are modelled from the guides: the rocket launcher chain (Collateral Damage,
  Hand of God and Punker Buster after Get a Rocket up Ya level 1, Missile Magnet after Collateral
  Damage level 5), Over Achiever after Take It All! level 5, Captain Cutty after Martial Marshal
  level 1. Gunslinger, Magnum Maestro and The One That Says B.A.M.F. also start hidden, but no
  guide says what reveals them, so they only carry a note. Challenge names are in English.
  BL2 and the Pre-Sequel are the only games of the series with such an achievement.

Interface language is **French by default** (`--lang en` for English).

## 1. Find your save (game running through Proton)

With Proton/Steam the save lives *inside the game's Windows prefix*:

```
~/.local/share/Steam/steamapps/compatdata/49520/pfx/drive_c/users/steamuser/
        My Documents/My Games/Borderlands 2/WillowGame/SaveData/<SteamID64>/Save000N.sav
```

(`49520` is the BL2 AppID. Flatpak Steam uses
`~/.var/app/com.valvesoftware.Steam/data/Steam/...`; Snap uses
`~/snap/steam/common/.local/share/Steam/...` — all are searched automatically.)

The tracker already looks in every one of those places, in every Steam library (games
installed on another drive included), plus a Windows partition
mounted on this box, plus `~/bl2saves/**/*.sav`. So just run it:

```bash
./bl2_ca.sh --list-saves        # every character found, most recently written first
```

If your save is somewhere unusual, pin it explicitly:

```bash
./bl2_ca.sh --save "~/.local/share/Steam/steamapps/compatdata/49520/pfx/drive_c/users/steamuser/My Documents/My Games/Borderlands 2/WillowGame/SaveData/76561198.../Save0005.sav"
```

## 2. Run it

| Command | What you get |
|---|---|
| `./bl2_ca.sh` | one-off report: remaining list, closest-to-done first |
| `./bl2_ca.sh --brief` | one line (good for scripts/logs) |
| `./bl2_ca.sh --blockers` | only the challenges hidden until you unlock another |
| `./bl2_ca.sh --by-category` | grouped by category instead of closest-first |
| `./bl2_ca.sh --all` | include the ones already done |
| `./bl2_ca.sh --list-saves` | every character + progress → play the one furthest along |

### Live while playing

| Command | Surface |
|---|---|
| `./screen.sh` | fills a spare monitor (default monitor 2), big and opaque; serves the dashboard on `http://127.0.0.1:8788/` |
| `./screen.sh 3` | same, on monitor 3 |
| `./live.sh` | small floating always-on-top panel, for the screen you play on |
| `./serve.sh` | **no window** — dashboard only on `http://127.0.0.1:8788/`; open it (F11) on any screen or your phone (prints a LAN URL) |
| `./hud.sh` | console view that redraws in place — works over SSH, and is the one to run if a window does not appear (it prints the error) |
| `./watch.sh` | scrolling log of changes while you play |
| `./monitor.sh` | list your monitors if you are not sure which number to give `screen.sh` |

The overlay/HUD needs a graphical session (`DISPLAY` or `WAYLAND_DISPLAY`).
Over SSH with no display, use `serve.sh` (open the URL in a browser on your phone)
or `hud.sh`.

### Steam achievements

The web dashboard (`./serve.sh`, `./screen.sh`) starts with one button per game. Pick a game to
see its Steam achievements; with Borderlands 2 selected, two tabs appear: **Challenges**
(Challenge Accepted) and **Steam achievements**. Every Borderlands game found in your Steam
cache is covered: Borderlands GOTY Enhanced and the original GOTY, Borderlands 2,
The Pre-Sequel, Borderlands 3, Tiny Tina's Wonderlands and Borderlands 4 (DLC achievements
included). Direct link: `http://127.0.0.1:8788/?tab=steam&game=bl3&sort=zone`
(`game` = `bl1e`, `bl1`, `bl2`, `tps`, `bl3`, `ttw`, `bl4`).

- Read from the local Steam client cache (`<Steam>/appcache/stats/UserGameStats*_<appid>.bin`):
  no API key, no login, works with a private profile. The Steam account is taken from the
  BL2 save's `SaveData/<SteamID64>/` folder.
- A game's achievements are only readable once it has been launched through Steam on this
  machine (Steam writes `UserGameStatsSchema_<appid>.bin` then; owning or installing the game is
  not enough). Until then its button is greyed out, and clicking it explains what to do: launch
  the game once, quit, and it appears within a minute. Not your game? Hide it with its `×`.
- Don't care about a game (say the original BL1 next to the Enhanced one)? Hover its button and
  click the `×` to hide it; "Show hidden games" brings them back. Like the other choices, this is
  remembered per browser/device.
- **Borderlands 1 Enhanced details**: with a save on this machine, the "Details" button on a card
  shows what is done and what is left (missions of the Arid Badlands and the Rust Commons with who
  gives them, Claptrap rescues, T.K.'s brains, the Knoxx and Claptrap DLC missions, levels). They
  come from the character played last; click another name above the cards to switch. The save is
  only read, never written. The original (non-Enhanced) Borderlands 1 is not supported here.
- **Hidden achievements** are listed too, with their real name and description, blurred
  until you hover or tap the card (no accidental spoilers).
- **Sort by rarity**: locked ones most-common first (global unlock rate from Steam, fetched
  anonymously once a day per game and cached in `state/`; nothing about you is sent).
- **Sort by zone**: what is left in each map, planet region or DLC, in game order, with a hint
  on where and how to get it. Missable ones are flagged. An achievement tied to several maps is
  listed under each of them. The game, the sort and the tab are remembered on that device.
- **Unlocked ones: show / hide**: hides the achievements you already have, in every game (also
  remembered per device, or `&got=0` in the address).
- Steam has no zone data: the mapping is hand-written in `steam_zones/<game>.json`
  (`zones`, `places`, plus the `sources` it was checked against and the `uncertain` entries).
  Fix a location there - the dashboard picks the change up on its next refresh.
- Each game gets its own colours plus its logo and banner, taken from Steam's local library
  cache (`appcache/librarycache/<appid>/`) and served by the dashboard at `/art/<appid>/logo|hero`.
  The Challenges tab uses the Borderlands 2 art.
- Easter egg: a little yellow one-wheeled robot rolls across the web page after every 3 minutes
  spent looking at it (hidden tabs do not count). Click him. Can't wait? Type `cl4p` on the page,
  or open it with `?cl4p`. He rushes in from either side, brakes, says his line and leaves.
  Want your own animation instead of the drawn robot? Drop a looping file in `assets/` named
  `cl4p.webp`, `cl4p.gif`, `cl4p.png` (APNG) or `cl4p.webm` (transparent video). It is shown in
  his place, about 165 px tall, and still rolls across, talks and reacts to clicks. A `.webm`
  can come with `assets/cl4p.json` (`{"fps": 29.97, "x": [...]}`: the robot's horizontal position
  in each frame, 0 = left edge, 1 = right edge): he then crosses the window exactly as in the clip,
  sometimes mirrored. Any art you
  use there is yours to bring; nothing is shipped with the tracker.
- The cache is refreshed by Steam when it syncs the game stats - usually right away,
  sometimes only when the game closes.

Console: `python3 steam_achievements.py --list-games`, then
`python3 steam_achievements.py --game bl3 --by-zone` (`--all` to include unlocked ones,
`--offline` to skip the unlock rates, `--lang en`).

### Current zone

The dashboard finds which map you are on and shows it above the cards. Achievements and challenges
tied to that map get a green outline; **Only this zone** hides the rest (remembered per device, or
`&only=1` in the address). When the map is unknown, the bar is not shown and nothing is hidden.

| Game | Where it comes from | When it changes |
|---|---|---|
| BL1, BL1 Enhanced | the game's log (`WillowGame/Logs/Launch.log`), then the Enhanced save | as each map loads, also as a guest in co-op |
| BL2, The Pre-Sequel | last station or map exit used, in the save | when the game saves (it does on each map change) |
| BL3, Wonderlands | last active station, in the most recent save | when the game saves |
| BL4 | last region, in the most recent save | when the game saves |

- These files are only read, never written, and nothing leaves your machine.
- "Last seen in" replaces "You are in" when the file is more than 12 hours old.
- Achievements follow `steam_zones/<game>.json`. BL2's World Traveler and explorer achievements
  follow your save instead: they light up only on maps you have not fully explored.
- BL2 and Pre-Sequel challenges have no location in the game. The list of maps where each one is easy
  to work on is hand-made (trophy guides plus game knowledge), so treat it as a suggestion.
  It is in `assets/maps.json`, under `challenges`; weapon, element or loot challenges can be
  done anywhere and are never highlighted.
- Not tried on real files yet: The Pre-Sequel, the original BL1, and Windows. BL4 needs a Steam
  save (the encryption key depends on the Steam id).

### Proton / borderless

For the overlay to sit on top of the game, set BL2 to **Windowed Borderless**
(in-game: Options → Video → Window Mode). Exclusive fullscreen hides any overlay.

## 3. Requirements

- `python3` (3.8+) — on Windows, the python.org installer (see *Windows* below)
- Tkinter for the window surfaces: `sudo apt install python3-tk` (Debian/Ubuntu); bundled on Windows
- Nothing else — no pip installs. The decoder is bundled.

### Windows

Everything works on Windows too, with the same features:

1. Install Python 3 from <https://www.python.org/downloads/> (tick **"Add python.exe to PATH"**;
   Tkinter comes with it).
2. Download the project (green **Code** button on GitHub → **Download ZIP**, then extract it).
3. Double-click a launcher. Each `.sh` script has a `.bat` twin with the same arguments:

| Windows | Linux | What it does |
|---|---|---|
| `serve.bat` | `./serve.sh` | web dashboard only, on `http://127.0.0.1:8788/` |
| `screen.bat` | `./screen.sh` | fills a spare monitor and serves the dashboard |
| `live.bat` | `./live.sh` | small always-on-top panel |
| `hud.bat` | `./hud.sh` | console view (shows the error if a window does not appear) |
| `watch.bat` | `./watch.sh` | scrolling log of changes |
| `monitor.bat` | `./monitor.sh` | list your monitors |
| `bl2_ca.bat` | `./bl2_ca.sh` | one-off report (`bl2_ca.bat --list-saves`, ...) |

- Saves are found in your **Documents** folder wherever it lives (moved to another drive or
  OneDrive included), and Steam wherever it is installed (read from the registry).
- The first time `serve.bat` runs, Windows Firewall asks whether to allow Python: allow it on
  **private networks** to open the dashboard from your phone; you can refuse if you only use
  this PC.
- `screen.bat` and `live.bat` run without a console window; if nothing appears, run `hud.bat`
  or look at `bl2_live_error.log`.

## 4. Locked challenges — do not trust the count

25 of the 114 are invisible in-game until something else happens: 15 need another challenge at
level 1, **two only at level 5** (`Shotgun Sniper` needs `Open Wide!` at level 5 = 750 shotgun
kills; `Catch-a-Rocket!` needs `Splish Splash` at level 5 = 200), and 8 need a map visit.

A still-locked challenge **is never counted as done**, even when its own counter is already past
the target — the game does not list it, so the achievement cannot credit it. The tracker keeps
them in a dedicated block instead, with the blocker's live progress, and prints `-> already at
210/10` when a single unlock would complete them instantly:

```
UNLOCK WORK REQUIRED (1) - these are invisible in the game until the blocker
reaches its tier, and they hold the achievement back:
* Shotgun Sniper   needs Open Wide! [Shotgun] at level 5: 750 on its counter, you are at 569/750
    -> already at 210/10 (2100%) - it will complete by itself the moment it unlocks
```

`./bl2_ca.sh --blockers` shows only this block. `./watch.sh` prints an `UNLOCKED` line the moment
a blocker tier is reached.

## 5. "My counters are wrapped"

If a challenge counter overflows past its target the game reads it as negative and
**blocks the achievement**. The report flags these as *compteur(s) dépassé(s)*.
Close the game, back up the save, then fix:

```bash
cp SAVE SAVE.bak
python3 bl2_save_edit.py --fix-challenge-overflow SAVE SAVE.fixed
mv SAVE.fixed SAVE
```

(If you are running from the source workspace rather than this bundle, the helper
is at `loot-midget/bl2_save_edit.py` instead.)

## 6. Files

- `bl2_ca.py` — the tracker (reads the save, computes remaining challenges)
- `bl2_live.py` — live surfaces: `--overlay`, `--hud`, `--serve`
- `steam_achievements.py` — Steam achievements of every Borderlands game, from the local Steam cache
- `bl1_save.py`, `bl1_details.py` — Borderlands 1 Enhanced: save reader and achievement details
- `zone_now.py` — which map the player is on, per game; `assets/maps.json` — map, station and
  challenge tables it uses
- `steam_zones/*.json` — where each achievement is earned, per game (hand-written, with sources)
- `i18n.py`, `fr_challenges.py` — French/English text
- `loot-midget/bl2_save_edit.py` — save editor (used for the overflow fix)
- `*.sh` — the launchers in the table above; `*.bat` — the same for Windows

## License

This project is licensed under the GNU General Public License v3.0 - see [LICENSE](LICENSE).
The Gearbox / 2K material listed below is not covered by it.

## Credits

- The save-file reading code in `borderlands/` is adapted from
  [apocalyptech/borderlands2](https://github.com/apocalyptech/borderlands2) (GPL-3.0).
- Station and map names in `assets/maps.json` come from the data dumps behind
  [Gibbed's save editors](https://github.com/gibbed) and from the first game's own files.
- Borderlands, Claptrap and the BL3 loading-screen clip used in `assets/cl4p.webm` belong to
  Gearbox Software / 2K. This is an unofficial fan tool, not affiliated with them.
