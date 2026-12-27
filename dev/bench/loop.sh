#!/bin/bash
# loop.sh <base|new> <runs> <driver port> <display>: repeated playback runs
cd "$(dirname "${BASH_SOURCE[0]}")"; for i in $(seq $2); do WP=$3 WD=$4 ONLY=$1 timeout -k 5 75 node run_dbg.js webkit pl$3 play2.js 2>&1 | cut -c1-900; [ ${PIPESTATUS[0]} = 0 ] || echo "$1 run $i: killed by the time limit"; done
