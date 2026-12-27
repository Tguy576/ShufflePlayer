#!/bin/bash
# start.sh: the original on port 8101 and this version on 8102. start.sh stop: just stops them
DEV="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; APP="$(dirname "$DEV")"; S="$DEV/tmp"; mkdir -p "$S"
for f in "$S/base.pid" "$S/new.pid"; do [ -f "$f" ] && kill $(cat "$f") 2>/dev/null && rm -f "$f"; done; [ "$1" = stop ] && exit; sleep 1
cp "$APP/server.py" "$DEV/run/ui-new/"; cp "$APP"/web/* "$DEV/run/ui-new/web/"
setsid "$DEV/bench/serve.sh" "$DEV/run/ui-base" 8101 > "$S/srv-base.log" 2>&1 & echo $! > "$S/base.pid"
setsid "$DEV/bench/serve.sh" "$DEV/run/ui-new" 8102 > "$S/srv-new.log" 2>&1 & echo $! > "$S/new.pid"
for p in 8101 8102; do until curl -s --noproxy '*' localhost:$p/api/version >/dev/null; do sleep .5; done; done
