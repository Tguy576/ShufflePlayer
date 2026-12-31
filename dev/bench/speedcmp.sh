#!/bin/bash
# speedcmp.sh <slower> <part>: one part of the speed test on the last released version (8103, see prev.sh) and on this one (8102), next to each other
D="$(cd "$(dirname "$0")/.." && pwd)"; for p in 8103 8102; do timeout ${T:-55} node "$D/bench/speed.js" $p $1 $2 > "$D/tmp/sc-$p-$1-$2.txt" 2>&1; done
grep -h "FAILED\|ERROR" "$D"/tmp/sc-810[23]-$1-$2.txt
python3 - "$D/tmp/speed-8103-$1-$2.json" "$D/tmp/speed-8102-$1-$2.json" $1 <<'P'
import sys,json
a,b=[json.load(open(f)) for f in sys.argv[1:3]]; F=lambda v:'' if v is None else f'{v:.0f}' if v>=100 else f'{v:.1f}' if v>=1 else f'{v:.2g}'
print(f'{"processor slowed "+sys.argv[3]+"x" if sys.argv[3]!="1" else "full speed":74}{"before":>8}{"now":>8}{"":>8}{"freeze":>8}{"now":>6}')
for k in b: x,y=a.get(k,[None,None]),b[k]; print(f'{k:74}{F(x[0]):>8}{F(y[0]):>8}{(f"{x[0]/y[0]:.1f}x" if x[0] and y[0] else ""):>8}{F(x[1]):>8}{F(y[1]):>6}')
P
