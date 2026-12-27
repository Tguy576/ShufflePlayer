#!/bin/bash
# The self-update check, always starting from the last released version (the check itself updates the copy, so a second run would have nothing to do).
cd "$(dirname "$0")/../.." || exit 1
for f in player.html sw.js manage.html; do git show HEAD:web/$f > dev/run/up-base/web/$f; done; git show HEAD:server.py > dev/run/up-base/server.py
exec node dev/bench/update.js
