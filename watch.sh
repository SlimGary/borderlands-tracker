#!/usr/bin/env bash
# Scrolling log of challenge changes while you play (the pre-HUD behaviour).
#   ./watch.sh        -> poll every 15s
#   ./watch.sh 5      -> poll every 5s
cd "$(dirname "$(readlink -f "$0")")"
exec python3 bl2_ca.py --watch "${1:-15}"
