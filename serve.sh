#!/usr/bin/env bash
# Web dashboard only (no window): open the URL on a phone, tablet or a second monitor.
#   ./serve.sh          -> port 8788, reachable from your LAN
#   ./serve.sh 8790     -> another port
cd "$(dirname "$(readlink -f "$0")")"
PORT="${1:-8788}"
shift 2>/dev/null || true
exec python3 bl2_live.py --serve "$PORT" --lan "$@"
