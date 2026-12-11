#!/usr/bin/env bash
# One-off report (French by default, --lang en for English).
#   ./bl2_ca.sh                 -> remaining list
#   ./bl2_ca.sh --list-saves    -> every character + progress
#   ./bl2_ca.sh --blockers      -> only the ones hidden until you unlock them
#   ./bl2_ca.sh --brief         -> one line
cd "$(dirname "$(readlink -f "$0")")"
exec python3 bl2_ca.py "$@"
