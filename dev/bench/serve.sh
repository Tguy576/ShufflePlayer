#!/bin/bash
# serve.sh <app dir> <port>: run one copy of the app on a port (in the foreground)
DEV="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; APP="$(dirname "$DEV")"
python3 - "$1" "$2" <<'P'
import json,sys; p=sys.argv[1]+'/server-settings.json'; d=json.load(open(p)) if __import__("os").path.exists(p) else {}; d['port']=int(sys.argv[2]); json.dump(d,open(p,'w'))
P
cd "$1" && exec "$DEV"/venv/bin/python server.py
