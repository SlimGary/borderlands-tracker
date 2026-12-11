#!/usr/bin/env bash
# Which monitor is which? Prints each screen's size and position.
cd "$(dirname "$(readlink -f "$0")")"
exec python3 bl2_live.py --list-monitors "$@"
