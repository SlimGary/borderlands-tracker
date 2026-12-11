#!/usr/bin/env bash
# Console view that redraws in place: works over SSH, with no X server.
# Also the view to use when the overlay window does not appear - it shows the error.
cd "$(dirname "$(readlink -f "$0")")"
exec python3 bl2_live.py --hud "$@"
