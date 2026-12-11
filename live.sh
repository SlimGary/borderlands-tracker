#!/usr/bin/env bash
# Small floating always-on-top panel (for the screen you play on).
cd "$(dirname "$(readlink -f "$0")")"
exec python3 bl2_live.py --overlay --alpha 0.86 "$@"
