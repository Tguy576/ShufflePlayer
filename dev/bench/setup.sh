#!/bin/bash
# setup.sh: everything the tests need after a fresh clone (Python packages, test sounds, pretend libraries)
DEV="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$DEV/bench"
[ -d "$DEV/venv" ] || { python3 -m venv "$DEV/venv" && "$DEV/venv/bin/pip" install -q -r "$DEV/../requirements.txt"; } || exit 1
for i in 1 2 3; do [ -f real$i.mp3 ] || ffmpeg -loglevel error -f lavfi -i "anoisesrc=d=240:c=pink:a=0.3:seed=$i" -f lavfi -i "aevalsrc='0.3*sin(2*PI*(110*$i)*t)*(0.6+0.4*sin(2*PI*2*t))|0.25*sin(2*PI*(165*$i)*t+0.4)*(0.6+0.4*cos(2*PI*1.5*t))':d=240:s=44100" -filter_complex "[0:a]aformat=channel_layouts=stereo,volume=0.4[n];[n][1:a]amix=2,adelay=300|300[o]" -map "[o]" -ac 2 -ar 44100 -b:a 192k -y real$i.mp3 & done; wait
./fresh.sh 2000 40 ui; ./fresh.sh 200 8 up; for d in ui-base ui-new up-base; do "$DEV/venv/bin/python" addreal.py "$DEV/run/$d"; done
