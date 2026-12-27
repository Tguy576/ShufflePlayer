#!/bin/bash
# fresh.sh <songs> <folders> <tag>: identical fresh libraries for both versions: run/<tag>-base, run/<tag>-new
DEV="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; APP="$(dirname "$DEV")"; cd "$DEV" && mkdir -p run; R=run/$3
rm -rf $R-base $R-new; mkdir -p $R-base; cp -r base/. $R-base/; rm -rf $R-base/music; venv/bin/python bench/mklib.py $R-base $1 $2
cp -a $R-base $R-new; cp "$APP/server.py" $R-new/; cp "$APP"/web/* $R-new/web/
