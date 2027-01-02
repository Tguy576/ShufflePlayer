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
dev/bench/update.sh         updating over the last released version
node dev/bench/openerr.js   files that don't open the first time; picking another song meanwhile
node dev/bench/loose.js    the ⚠️ on songs that aren't in any folder
node dev/bench/bars.js     the played part is white on every song slider
node dev/bench/twice.js    never two copies of the song at once when moving between the equalizers
node dev/bench/spot.js     the position is never wrong while a song is loading
node dev/bench/even.js     how loud real songs come out, in total and per section, with bigger and bigger bass boosts (get the songs first: dev/bench/songs.sh)
node dev/bench/evenlive.js what you hear in both equalizer screens is as loud as the finished song; and how long it all takes
node dev/bench/minihit.js  the mini player's tap area stays around the mini player, keyboard or not
node dev/bench/menu.js     the height of the ⋯ menu
node dev/bench/abshots.js  pictures of the A–B session and editor on four phone sizes
node dev/bench/eqlook.js   the numbers above the equalizer sliders, on five phone sizes
node dev/bench/pressplay.js  pause, then Play while the phone misbehaves (the file doesn't open, play is refused, the silence is stopped); also the time a normal Play takes
                           (wkpress.js: the same in the Safari-like engine, with something on port 8140 that never answers)
node dev/bench/touch.js    the tap area of every button on every screen: at least 44 x 44 where there's room, and never over a neighbour
node dev/bench/nearmiss.js clicks just beside small buttons, and grabbing the sliders beside the knob
node dev/bench/rows.js     the long song list on a touch screen: right order, no gaps, the end can be reached
node dev/bench/npfit.js    Now Playing and the A–B session fit on six iPhones, with the screen's edges
node dev/bench/cutplay.js  the ✂ editor's Play: skips every cut, follows edits, stops at the end
```

Speed tests:

```
dev/bench/prev.sh          the last released version on port 8103 (prev.sh stop)
dev/bench/speedcmp.sh 1 session   before and now, side by side. 1 = full speed, 4 = processor slowed 4x; parts: lists, editor, session, even (suite_new.js)
node dev/bench/open.js 4   opening the app, before and now
node dev/bench/cutgap.js 8102   what you hear where a part is cut out: the editor and the player, recorded
node dev/bench/kernels.js  the C code against the JavaScript it replaces: speed and result
```

These need Node with Playwright, `ffmpeg` and `curl`. The Safari-like tests (`wk.js`, `loop.sh`) also need `WebKitWebDriver` and `Xvfb`.

## Every update

1. Raise the version in the newest file in `bench/parts/` (with a patch note), `patch_server.py`, `patch_sw.py` and `patch_guides.py`, then build and test.
2. **Add a speed test for everything new that can be timed** (a line in `bench/suite_new.js`, or its own script), run `speedcmp.sh` at full speed and slowed 4x, and speed up whatever is slow or got slower before releasing.
3. **Update the GitHub page in the same push:** the "New in" part of the main `README.md`, and any picture in `screenshots/` that no longer looks like the app (`bench/readme_shots.js` makes the A–B ones).
