// Speed of everything added since 1.26.1.5 (run by speed.js). Returns {name: [ms, longest freeze in ms or null]}. PART: which group.
const R = {}, S0 = ms => new Promise(r => setTimeout(r, ms)), until = async (f, ms = 15000) => { const t = performance.now(); while (!f() && performance.now() - t < ms) await S0(4); if (!f()) throw new Error('never happened: ' + f); };
for (let i = 0; i < 300 && (syncing || !st || lib.folders.length < 10); i++) await S0(100);
backup = () => {}; backupSoon = () => {}; pingPc = () => {}; sync = async () => {};
const flushL = () => document.body.offsetHeight, med = a => a.sort((x, y) => x - y)[a.length >> 1];
// a tap or a drawing: middle of several runs, with the layout it causes
async function T(name, fn, prep, runs = 15) { const v = []; for (let i = -1; i < runs; i++) { if (prep) { prep(i); flushL(); } const a = performance.now(); fn(i); flushL(); if (i >= 0) v.push(performance.now() - a); if (typeof flushSaves === 'function') flushSaves(); await 0; } R[name] = [med(v), null]; }
// very quick ones, many calls at a time
async function Q(name, fn) { let k = 1, t = 0; for (;;) { const a = performance.now(); for (let i = 0; i < k; i++) fn(i); t = performance.now() - a; if (t > 40 || k > 1e6) break; k *= t < 3 ? 8 : 3; } R[name] = [t / k, null]; }
// takes a while: total time and the longest time the page couldn't react
async function A(name, fn, prep, runs = 3) { const v = [], z = []; let r; for (let i = 0; i < runs; i++) { if (prep) await prep(i); await S0(60); let on = true, last = performance.now(), gap = 0; const c = new MessageChannel(), beat = () => { const t = performance.now(); gap = Math.max(gap, t - last); last = t; if (on) again(); }, again = window.scheduler && scheduler.postTask ? () => scheduler.postTask(beat, {priority: 'user-blocking', delay: 2}) : () => c.port2.postMessage(0); c.port1.onmessage = beat; again(); await S0(20); gap = 0; const a = performance.now(); r = await fn(i); v.push(performance.now() - a); await S0(3); on = false; z.push(gap); } R[name] = [med(v), med(z)]; return r; }
const all = allFolder(), real = lib.folders.find(f => f.name === 'Real'), song = real.songs[0]; for (const e of document.querySelectorAll('.overlay.on')) e.classList.remove('on');
const frames = async (name, step, n = 40) => { const v = []; for (let i = 0; i < n; i++) { step(i); const a = performance.now(); ceDraw(); $('ceCanvas').getContext('2d').getImageData(0, 0, 1, 1); v.push(performance.now() - a); if (i % 8 === 0) await S0(0); } R[name] = [med(v.slice()), Math.max(...v)]; };

if (PART === 'lists') {
  let loose = all.songs.filter(s => inNoFolder(all.id, s.id)); const few = lib.folders.find(f => !f.all && f.count > 5 && f.count < 200);
  await T('Open All Songs, with ⚠️', () => showFolder(all.id), () => { openFolderId = null; });
  await Q('⚠️ or not, one song', i => inNoFolder(all.id, all.songs[i % all.songs.length].id));
  await A('⚠️ again after a change to the library, first list', async () => { showFolder(all.id); flushL(); }, () => { few.songs = [...few.songs]; lib.folders = [...lib.folders]; openFolderId = null; });
  $('folderView').classList.remove('on'); $('libView').classList.add('on'); searchMode = 'songs'; await T('Songs view on the main menu, with ⚠️', () => { $('libSearch').value = ''; runSearch(); }, () => { $('libSearch').value = 'zzqq'; runSearch(); });
  searchMode = 'folders'; runSearch(); showFolder(all.id); flushL();
  let w = document.querySelector('#songList .loose'); if (!w && loose.length) { FAsort = st.folders[all.id].sort; } R['(songs with ⚠️ in the list)'] = [loose.length, null];
  if (!w) { few.songs = few.songs.slice(1); folderChanged && folderChanged(); }
  w = [...document.querySelectorAll('#songList [class*=loose], #searchResults [class*=loose]')][0]; if (w) { await T('Tap ⚠️: the box opens', () => w.click(), () => looseHide()); looseHide(); } await Q('Every tap anywhere: close the ⚠️ box', () => looseHide());
  await T('Open a song\'s ⋯ menu (half the screen)', () => openSongMenu(all.id, song.id), () => closeSongMenu());
  await T('⋯ menu: Add to folders… opens', () => $('smLink').click(), () => { for (const e of document.querySelectorAll('.overlay.on')) e.classList.remove('on'); openSongMenu(all.id, song.id); });
  for (const e of document.querySelectorAll('.overlay.on')) e.classList.remove('on'); closeSongMenu();
  await T('Open Settings', () => fillSettings()); await T('Song slider, 4 times a second', i => setSeek(i % 90 + .3, 200));
}
if (PART === 'editor') {
  LP = null; const open = async () => { openSkip(song, true); await until(() => ce.peaks); };
  const close = () => { if ($('cutEd').classList.contains('on')) ceClose(); }, set = (lev, eq) => { st.settings.leveling = lev; st.settings.eq = {on: eq, gains: [6, 4, 2, 0, -2, 0, 2, 4, 5, 6], preset: 'x'}; };
  set(false, false); const fresh = () => { close(); if (typeof pics !== 'undefined') { pics.clear(); rawSong = null; } }; await A('Open the ✂ editor, another song, first time', open, fresh, 3); await A('Open the ✂ editor, another song, again', open, close, 3);
  const buf = await decodeSong(await songBlob(null, song)); await A('… of which the waveform', async () => await cePeaks(buf), null, 5);
  close(); set(false, true); await A('Open the ✂ editor, another song, equalizer on', open, fresh, 2); close(); set(true, true); await A('Open the ✂ editor, another song, equalizer + even volumes', open, fresh, 2);
  st.active = real.id; LP = null; playFrom(real.id, song.id); await until(() => isPlaying() && !(quick && quick.url === currentUrl) && posNow() > .3, 30000); await S0(300);
  await A('Open the A–B editor for the playing song, equalizer + even volumes', open, async () => { fresh(); resumePressed(); await S0(500); }, 3);
  set(false, false); close(); LP = null; await reprocessCurrent(); await S0(500);
  await A('Open the A–B editor for the playing song, no sound settings, first time', open, async () => { fresh(); resumePressed(); await S0(400); }, 3);
  await A('Finish in the editor: the seamless loop is ready', async i => { ce.b = [0, 60, 64, ce.dur]; ce.skip = [false, false, false]; $('ceDone').click(); await until(() => pieceOn && audio.readyState > 2); }, async () => { LP = null; partDelete(); pieceSrc = null; sessShow(); close(); await open(); await S0(700); }, 2); LP = null; partDelete(); sessShow(); await open();
  const D = ce.dur; ce.sel = null; ce.t = 60; cancelAnimationFrame(ce.raf); ceDraw();
  await frames('Editor: sliding the timeline, one frame', i => { ce.t = 60 + i * .02; });
  await frames('Editor: flinging into new parts, one frame', i => { ce.t = 70 + i * 3; });
  await frames('Editor: zooming, one frame', i => { ce.pps *= i % 40 < 20 ? 1.06 : 1 / 1.06; });
  await frames('Editor: far zoomed in, one frame', i => { if (!i) ce.pps = ceClampPps(1e9); ce.t = 100 + i * .003; });
  await frames('Editor: the whole song, one frame', i => { if (!i) { ce.pps = ceClampPps(0); waveClear(ceWave); } ce.t = 100 + i * .3; });
  await Q('Editor: one frame, nothing moving', () => ceDraw());
  ce.b = [0, ce.dur]; ce.skip = [false]; ce.undo = []; await T('Editor: tap Set', i => { ce.t = 20 + i; $('ceSplit').click(); }, () => { ce.b = [0, ce.dur]; ce.skip = [false]; ce.sel = null; ce.undo = []; }); close();
}
if (PART === 'session') {
  st.active = real.id; st.settings.leveling = false; st.settings.eq = {on: false, gains: Array(10).fill(0), preset: ''}; const f = st.folders[real.id]; f.mode = 'order'; LP = null; playFrom(real.id, song.id); await until(() => isPlaying() && posNow() > .3); const sid = track.sid;
  await A('Finish: playing from A (normal speed)', async i => { startSession(sid, 50 + i, 54 + i); await until(() => !audio.seeking && isPlaying() && posNow() >= 50 + i); }, async () => { LP = null; partDelete(); sessShow(); await S0(200); });
  await A('Finish: the seamless loop is ready', async i => { startSession(sid, 60 + i, 64 + i); await until(() => pieceOn && audio.readyState > 2); }, async () => { LP = null; partDelete(); pieceSrc = null; sessShow(); await S0(200); });
  await A('Tap Reset: back at A', async () => { $('lpReset').click(); await until(() => !audio.seeking); }, async () => { goTo(63); await S0(150); }, 5);
  await A('First speed change of a session (0.5 s to reach for the slider)', async i => { setLpSpeed(3, 0); await until(() => pieceOn && Math.abs(audio.playbackRate - 3) < .1 && audio.readyState > 2 && !audio.seeking); }, async () => { LP = null; partDelete(); pieceSrc = null; sessShow(); await S0(200); startSession(sid, 20, 140); await S0(400); $('lpSpeed').click(); await S0(500); $('lpSheet').classList.remove('on'); }, 2);
  startSession(sid, 20, 140); await S0(500);
  for (const v of [.5, .1, .01, 2.12, 4, 10]) await A(`Speed ${v}x: heard after`, async () => { setLpSpeed(v, 0); await until(() => Math.abs(audio.playbackRate - v) < v * .02 && !audio.seeking && audio.readyState > 2 && (v >= .25 && v <= 2 || pieceOn)); }, async () => { setLpSpeed(1, 0); await until(() => !pieceOn && Math.abs(audio.playbackRate - 1) < .01); goTo(30); await S0(250); }, 2);
  setLpSpeed(1, 0); await S0(400); await T('Speed slider: one step', i => { $('lpRange').value = 200 + i * 9; $('lpRange').oninput(); }, null, 25); clearTimeout(pieceTimer); setLpSpeed(1, 0); await until(() => !pieceOn);
  startSession(sid, 50, 54); await until(() => pieceOn);
  if (!isPlaying()) resumePressed(); await until(() => isPlaying() && !audio.seeking && !aimAt && !resumeAt && audio.readyState > 2); clearInterval(sessTimer); sessTimer = 1; await Q('Session: checks while playing (loopTick)', () => loopTick()); await Q('Session: where the song is', () => posNow()); await Q('Session: slider, 10 times a second', () => sessBar()); await Q('Session: lock screen time', () => lockScreenTime()); await Q('Session: is the part ending (loopNow)', () => loopNow());
  const txt = Array.from({length: 120}, (_, i) => '[' + Math.floor(i * 2 / 60) + ':' + String(i * 2 % 60).padStart(2, '0') + '.00]Line number ' + (i + 1) + ' of this song').join('\n'); lyrics[lyrKey(sid)] = {text: txt, t: 1};
  await T('Session: show 120 lyric lines', () => { npLyrFor = null; npLyrics(); }); await Q('Session: lyrics, 10 times a second', () => npLyrTick(false)); await T('Session: lyrics move to the next line', i => { npLyrIdx = i; npLyrTick(true); });
  clearInterval(sessTimer); sessTimer = 0; await T('Session: draw the screen', () => sessShow()); await A('Tap End Session', async () => { endSession(); flushL(); await until(() => !pieceOn && !audio.seeking); }, async () => { startSession(sid, 50, 54); await until(() => pieceOn); await S0(100); }); delete lyrics[lyrKey(sid)];
}
if (PART === 'even') {
  const blob = await songBlob(null, song), buf = await decodeSong(blob), G = [15, 14, 10, 4, 0, 0, 0, 0, 0, 0], forget = () => { for (const k in evenCache) delete evenCache[k]; }; st.settings.leveling = true; st.settings.adv = {on: false}; st.settings.eq = {on: true, gains: G, preset: 'x'}; await evenMeasure(buf); await chainOk();
  await A('Even volumes: measure a song (once per song)', () => evenMeasure(buf), null, 5); const spec = await evenMeasure(buf);
  await T('Even volumes: first sum for a song', () => evenOut([...spec], G), null, 40); await Q('Even volumes: each slider step', i => { G[3] = i % 9; evenOut(spec, G); });
  await A('Make a 4-minute song ready, even volumes, first time', async () => URL.revokeObjectURL(await processSong(blob, song.id, true)), () => { forget(); for (const k of [...doneSongs.keys()]) doneSongs.delete(k); }, 2); await A('… measured before', async () => URL.revokeObjectURL(await processSong(blob, song.id, true)), () => { for (const k of [...doneSongs.keys()]) doneSongs.delete(k); }, 2);
  st.active = real.id; LP = null; playFrom(real.id, song.id); await until(() => isPlaying() && posNow() > .3);
  const others = real.songs.filter(s => s.id !== song.id), tap = i => others[i % others.length]; R['(real songs to tap)'] = [others.length, null];
  await A('Tap a new song: heard (EQ + even volumes, never measured)', async i => { playFrom(real.id, tap(i).id); await until(() => track.sid === tap(i).id && isPlaying() && !audio.seeking && audio.readyState > 2 && audio.currentTime > 0); }, async () => { forget(); clearDone(); await until(() => !jobRunning && !jobs.length, 20000); }, 3);
  await A('Tap a new song: heard (EQ + even volumes, measured before)', async i => { playFrom(real.id, tap(i).id); await until(() => track.sid === tap(i).id && isPlaying() && !audio.seeking && audio.readyState > 2 && audio.currentTime > 0); }, async () => { await S0(800); clearDone(); }, 3);
  await until(() => !(quick && quick.url === currentUrl) && !jobRunning && !jobs.length, 30000); await S0(300);
  await A('Open the equalizer: live sound starts, song not unpacked lately', async () => { $('eq').classList.add('on'); startPreview(); await until(() => previewSrc); }, async () => { closeLive(); $('eq').classList.remove('on'); await S0(400); if (typeof rawSong !== 'undefined') rawSong = null; }, 2);
  await A('Open the equalizer: live sound starts, soon after the song', async () => { $('eq').classList.add('on'); startPreview(); await until(() => previewSrc); }, async () => { closeLive(); $('eq').classList.remove('on'); await S0(400); }, 2);
  closeLive(); $('eq').classList.remove('on'); await S0(300);
  advSet(a => { a.on = true; a.parts.bass.db = 8; }); await A('From the regular to the advanced equalizer', async () => { stopPreview(); $('eq').classList.remove('on'); $('advEq').classList.add('on'); await advLiveStart(); await until(() => advLive.src); }, async () => { advLiveStop(true); $('advEq').classList.remove('on'); $('eq').classList.add('on'); st.settings.eq.on = true; startPreview(); await until(() => previewSrc); }, 2); advLiveStop(true); $('advEq').classList.remove('on'); advSet(a => { a.on = false; }); $('eq').classList.add('on'); startPreview(); await until(() => previewSrc);
  await Q('Equalizer slider, one step (live)', i => { G[0] = i % 15; applyGains(G); }); closeLive(); $('eq').classList.remove('on'); await S0(400);
  advSet(a => { a.on = true; a.parts.bass.db = 8; }); await A('Open the advanced equalizer: live sound starts', async () => { $('advEq').classList.add('on'); await advLiveStart(); await until(() => advLive.src); }, async () => { advLiveStop(true); $('advEq').classList.remove('on'); await S0(400); }, 2);
  await Q('Advanced equalizer slider, one step (live)', i => { S().adv.parts.bass.db = i % 12; advLiveApply(); }); advLiveStop(true); $('advEq').classList.remove('on');
}
return R;
