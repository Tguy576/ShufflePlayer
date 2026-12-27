#!/bin/bash
# build.sh: makes the app (server.py, web/, the guides) again from dev/base plus the patches in this folder
DEV="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; APP="$(dirname "$DEV")"; cd "$DEV" && mkdir -p tmp && rm -f tmp/chk*.js
cp base/server.py "$APP/server.py" && for p in server player sw manage guides; do python3 bench/patch_$p.py || exit 1; done
python3 - "$APP/web/player.html" <<'P'
import re,sys; s=open(sys.argv[1],encoding='utf-8').read()
for k,m in enumerate(re.findall(r'<script>(.*?)</script>',s,re.S)): open(f'tmp/chk{k}.js','w').write(m)
P
for f in tmp/chk*.js; do node --check $f || exit 1; done; echo js ok
