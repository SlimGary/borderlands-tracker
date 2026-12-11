#!/usr/bin/env bash
# Fill a spare monitor with the tracker (default: monitor 2), big and opaque.
#   ./screen.sh        -> monitor 2
#   ./screen.sh 3      -> monitor 3
#   ./monitor.sh       -> list your screens if you are not sure
# Also serves the web dashboard on http://127.0.0.1:8788/
set -u
cd "$(dirname "$(readlink -f "$0")")"
MON="${1:-2}"

if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  echo "no graphical session (DISPLAY/WAYLAND_DISPLAY unset) - showing the console view instead"
  exec python3 bl2_live.py --hud
fi

nohup python3 bl2_live.py --overlay --big --alpha 1.0 --monitor "$MON" --serve 8788 \
  >"${TMPDIR:-/tmp}/bl2-live.log" 2>&1 &
echo "tracker filling monitor $MON  (pid $!)"
echo "dashboard: http://127.0.0.1:8788/"
echo "wrong screen? ./monitor.sh  then  ./screen.sh 3     log: ${TMPDIR:-/tmp}/bl2-live.log"
