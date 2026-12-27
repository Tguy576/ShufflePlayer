# Working on Shuffle Player

The app itself is everything outside this folder. This folder holds the tools it was built and tested with.

- `base/`: version 1.26.1.4, as it was before this work. Never edited.
- `bench/patch_*.py` and `bench/parts/`: every change since then.
- `bench/build.sh`: makes `server.py`, `web/` and the guides again from the two above. **It overwrites those files**, so make changes in the patches. It should print no `BAD` lines and end with `js ok`.
- `wasm/`: the equalizer code in C (`dsp.c`) and the compiled file the build puts into the app.
- `speed-report.html`: the before and after speeds of 1.26.1.5.

## Testing

```
dev/bench/setup.sh         once after cloning: Python packages, test sounds, pretend libraries
dev/bench/start.sh         the original on port 8101, this version on 8102 (start.sh stop: stops both)
node dev/bench/verify.js   compares both versions screen by screen
node dev/bench/sess.js     the A–B session
node dev/bench/reopen2.js new 8102   closing and reopening in the middle of a song
node dev/bench/update.js   updating over an older copy
node dev/bench/loose.js    the ⚠️ on songs that aren't in any folder
node dev/bench/eqlook.js   the numbers above the equalizer sliders, on five phone sizes
```

These need Node with Playwright, `ffmpeg` and `curl`. The Safari-like tests (`wk.js`, `loop.sh`) also need `WebKitWebDriver` and `Xvfb`.
