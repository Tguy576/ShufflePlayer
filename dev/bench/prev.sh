#!/bin/bash
# prev.sh [commit]: the last released version (or another commit) on port 8103, next to this one on 8102, to compare speeds. prev.sh stop: stops it
DEV="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; S="$DEV/tmp"; D="$DEV/run/ui-prev"
[ -f "$S/prev.pid" ] && kill $(cat "$S/prev.pid") 2>/dev/null; rm -f "$S/prev.pid"; [ "$1" = stop ] && exit; sleep .5
mkdir -p "$D"; cp -r "$DEV/run/ui-new/." "$D/"; git -C "$DEV/.." archive "${1:-HEAD}" server.py web | tar x -C "$D"
setsid "$DEV/bench/serve.sh" "$D" 8103 > "$S/srv-prev.log" 2>&1 & echo $! > "$S/prev.pid"
until curl -s --noproxy '*' localhost:8103/api/version; do sleep .3; done; echo
