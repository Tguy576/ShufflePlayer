# 1.26.1.7: A–B session next to ☆ (replaces the Settings toggle), waveform drawn once, loose-folder setting gone
_d = DEV+'/bench/parts/p8/'
_f = lambda n: open(_d + n, encoding='utf-8').read()
def CUT(a, b, new=''):   # replace from a up to (not including) b
    global s
    if s.count(a) != 1: BAD.append((s.count(a), 'CUT ' + a[:120])); return
    i = s.index(a); j = s.find(b, i)
    if j < 0: BAD.append((0, 'CUT-END ' + b[:120])); return
    s = s[:i] + new + s[j:]

# ---- settings that go
CUT('    <label class="setting">\n      <div class="lbl">A–B loop button', '    <label class="setting">\n      <div class="lbl">Select several songs')
R("abButton: false, ", "")
R("$('optAB').checked = s.abButton; ", "")
R("$('optAB').onchange = () => { changeSetting('abButton', $('optAB').checked); if (!$('optAB').checked) ab = null; showAB(); };\n", "")
R("  ['A–B loop button', 'ab a-b loop repeat section part practice'],\n", "")
CUT('    <div class="setting">\n      <div class="lbl">Folder for loose songs', '    <div class="setting col">\n      <div class="lbl">Song file types')
R("  $('defFolder').textContent = ok ? pcSettings.default_folder : '–';\n", "")
CUT("$('defFolder').onclick = () => {", "\n$('openSettings').onclick")
R("  ['Folder for loose songs', 'default folder music unsorted pc'],\n", "")

# ---- core: the session's clock and loop
R("const posNow = () => held ? held.pos : spot();", "const posNow = () => held ? held.pos : spot();" + _f('core.js'))
R("showFavBtn(); showAB(); showLyrBtn();", "showFavBtn(); sessShow(); showLyrBtn();")
R("  if (ab && ab.sid !== song.id) { ab = null; showAB(); }\n", "")
R("applyRate(); showAB(); showSleep();", "applyRate(); showSleep();")
CUT("// ---------- A–B loop ----------\nlet ab = null;", "// ---------- things checked while a song plays ----------", _f('ui.js') + "\n")
CUT("<!-- ===== A–B loop ===== -->\n", "<!-- ===== Lyric timing editor ===== -->", '''<!-- ===== A–B session: speed (where the mini player would be, everything else dark) ===== -->
<div id="lpSheet" class="overlay" style="z-index:26">
  <div class="lpbox">
    <div class="lprow">
      <button class="lpstep" id="lpMinus" aria-label="One hundredth slower">−</button>
      <button class="lpval" id="lpVal" aria-label="Type the speed"></button>
      <button class="lpstep" id="lpPlus" aria-label="One hundredth faster">＋</button>
      <button class="lpdone" id="lpDone">Done</button>
    </div>
    <input type="range" id="lpRange" min="0" max="1000" step="1" aria-label="Speed">
    <div class="lpends"><span>0.01x</span><span>1x</span><span>10x</span></div>
  </div>
</div>

''')
R("""  if (ab && ab.sid === track.sid && t >= ab.b) {
    if (ab.mode === 'repeat') audio.currentTime = ab.a;
    else { ab = null; showAB(); pausePressed(); }
    return true;
  }
""", "  if (loopTick()) return true;\n")
R("t > lastTick && t - lastTick < 2) {\n    const d = (t - lastTick) / (S().speed || 1),", "t > lastTick && t - lastTick < 2 * Math.max(1, curSpeed())) {\n    const d = (t - lastTick) / curSpeed(),")
R("""  const r = S().speed || 1;
  audio.defaultPlaybackRate = r; if (!held) audio.playbackRate = r;""", """  const r = S().speed || 1, own = LP ? Math.min(PIECE_HI, Math.max(PIECE_LO, LP.speed / (pieceOn ? piece.f : 1))) : r;   // (see "pieces")
  audio.defaultPlaybackRate = own; if (!held) nat.playbackRate.set.call(audio, own);""")
R("  if (!held && track && upNext && audio.duration > 5 && ", "  if (!held && track && upNext && !loopNow() && audio.duration > 5 && ")
R("audio.addEventListener('ended', () => { if (held || (track", "audio.addEventListener('ended', () => { if (held || loopEnded() || (track")
R("  if (held) return;\n  if (track && audio.getAttribute('src'))", "  if (held || pieceFailed()) return;\n  if (track && audio.getAttribute('src'))")
R("  aimAt = 0; if (resumeAt > 0 && resumeAt < audio.duration - 1)", "  if (LP) resumeAt = inLoop(resumeAt);\n  aimAt = 0; if (resumeAt > 0 && resumeAt < audio.duration - (LP ? 0.02 : 1))")
R("held.pos > S().restartIfPast) { held.pos = 0; savePosition(); setSeek(0, track.duration || 100); return; } }", "held.pos - (LP ? loopFrom(track.sid) : 0) > S().restartIfPast) { held.pos = LP ? loopFrom(track.sid) : 0; savePosition(); setSeek(held.pos, track.duration || 100); return; } }")
R("  else if (spot() - skipStart(track.sid) > S().restartIfPast) { goTo(skipStart(track.sid)); return; }", "  else if (spot() - loopFrom(track.sid) > S().restartIfPast) { goTo(loopFrom(track.sid)); return; }")
R("if (!f || !f.history.length) { goTo(skipStart(track.sid)); return; }", "if (!f || !f.history.length) { goTo(loopFrom(track.sid)); return; }")
R("if (held) held.pos = Number($('seek').value); else goTo(Number($('seek').value));", "const to = inLoop(Number($('seek').value)); if (held) { held.pos = to; setSeek(to, Number($('seek').max)); } else goTo(to);")
R("d => { if (held) { held.pos = d.seekTime; savePosition(); } else goTo(d.seekTime); });", "d => { const to = inLoop(d.seekTime); if (held) { held.pos = to; savePosition(); } else goTo(to); });")
R("  t = Math.max(0, Math.min(t, Math.max(0, dur - 0.3)));\n", "  t = inLoop(Math.max(0, Math.min(t, Math.max(0, dur - 0.3))));\n")
R("const r = sourceRanges(), t = r ? toCutTime(r, orig) : orig;\n", "const r = sourceRanges(), t = inLoop(r ? toCutTime(r, orig) : orig);\n")
R("const url = (IS_SAFARI && S().fades) ? await", "const url = (IS_SAFARI && S().fades && !pieceCovers(h.url, h.pos)) ? await")
R("  if (IS_SAFARI && S().fades && audio.paused && currentUrl) {", "  if (IS_SAFARI && S().fades && audio.paused && currentUrl && !pieceOn) {")
R("const moving = () => !audio.paused && Math.abs(audio.currentTime - pos) > 0.3;", "const moving = () => !audio.paused && Math.abs(audio.currentTime - pos) > 0.3 * Math.min(1, curSpeed());")
R("if (typeof n !== 'number' || !track || held || audio.paused || wdFixing) {", "if (typeof n !== 'number' || !track || held || audio.paused || wdFixing || LP) {")   # (the count stands still in slow or repeated parts)
R("  down: () => S().gNpDown ? $('npClose').click() : false,", "  down: () => S().gNpDown && !LP ? $('npClose').click() : false,")
R("skip = !!e.target.closest('input, select, .volrow, #seek');", "skip = !!e.target.closest('input, select, .volrow, #seek, #npLyr');")
R("$('npClose').onclick = () => $('np').classList.remove('on');", "$('npClose').onclick = () => { if (!LP) $('np').classList.remove('on'); };   // a session only ends with \"End Session\"")
R("""previewSrc = actx.createBufferSource(); previewSrc.buffer = previewBuf.buf;
  previewSrc.connect(preamp); previewSrc.start(0, Math.min(spot(), previewBuf.buf.duration - 0.05));""", """const [src, from] = liveSource(actx, previewBuf.buf, previewBuf.sid, () => { if (previewSrc) syncPreview(); }); previewSrc = src;
  previewSrc.connect(preamp); previewSrc.start(0, from);""")
R("""L.src = L.ctx.createBufferSource(); L.src.buffer = L.buf.buf; L.src.connect(L.node);
  L.src.start(0, Math.min(spot(), L.buf.buf.duration - 0.05));""", """const [src, from] = liveSource(L.ctx, L.buf.buf, L.buf.sid, () => { if (L.src) advLiveSync(); }); L.src = src; L.src.connect(L.node);
  L.src.start(0, from);""")
R("  const open = layerOpen();\n", "  if (LP && track && !layerOpen()) $('np').classList.add('on');   // the session's screen is always there, e.g. after closing the equalizer\n  const open = layerOpen();\n")
R("  $('lyrBtn').classList.toggle('nolyr', !has);", "  if (LP) npLyrics();\n  $('lyrBtn').classList.toggle('nolyr', !has);")

# ---- the session's screen
R("""  <div class="cover" id="npArt"></div>\n  <div id="npTitle">""", """  <div class="cover" id="npArt"></div>\n  <div id="npLyr"><div id="npLyrLines"></div></div>\n  <div id="npTitle">""")
R("""    <button class="chip" id="npFav" aria-label="Star this song">☆</button>\n""", """    <button class="chip" id="npFav" aria-label="Star this song">☆</button>
    <button class="chip" id="abBtn" aria-label="Loop part of this song">A–B</button>
    <button class="chip sessbtn" id="lpSpeed" aria-label="Speed">1x</button>\n""")
R("""    <button class="chip" id="abBtn" style="margin:0">A–B loop</button>\n""", """    <button class="chip sessbtn" id="lpEdit">Edit placement</button>\n""")
R("""    <button class="chip" id="lyrBtn" style="margin:0">🎤 Lyrics</button>\n""", """    <button class="chip" id="lyrBtn" style="margin:0">🎤 Lyrics</button>
    <button class="chip sessbtn active" id="lpEnd">End Session</button>\n""")
R("  #npTitle { font-size: 22px;", """  /* ---------- A–B session: Now Playing with only the part's own buttons ---------- */
  .sessbtn, #npLyr { display: none; }
  #np.sess #npClose { visibility: hidden; }
  #np.sess #npMode, #np.sess #npFav, #np.sess #npMore, #np.sess #abBtn, #np.sess #sleepBtn, #np.sess #speedBtn, #np.sess #lyrBtn { display: none !important; }
  #np.sess .sessbtn { display: block; padding: 8px 16px; font-size: 14px; font-weight: 600; }
  #np.sess .chiprow { justify-content: space-between; }
  #np.sess .chiprow:has(#lpSpeed) { justify-content: center; }
  #np.sess #lpSpeed { min-width: 76px; font-variant-numeric: tabular-nums; }
  #np.sess #npArt { width: min(100%, 360px, 42vh, 100vh - 445px); }   /* small phones: room for the volume bar */
  #np.sess.haslyr #npArt { display: none; }
  #np.sess.haslyr #npLyr { display: block; position: relative; flex: none; height: min(100vw - 48px, 360px, 42vh, 100vh - 445px); margin: 28px 0 0; padding: 0 16px; border-radius: 8px;
    overflow-y: auto; -webkit-overflow-scrolling: touch; overscroll-behavior: contain; background: var(--ly-bg, #121214); color: #fff; box-shadow: 0 20px 50px rgba(0,0,0,.6); }
  #npLyrLines { padding: 17vh 0; }
  #npLyr .ly-line { font-size: calc(var(--ly-size, 26px) * .82); }
  #np.sess.haspart #seek::-webkit-slider-runnable-track { background: linear-gradient(to right, transparent var(--la), var(--text) var(--la), var(--text) var(--p), transparent var(--p)),
    linear-gradient(to right, #5e5e5e55 var(--la), var(--accent) var(--la), var(--accent) var(--lb), #5e5e5e55 var(--lb)); }
  #lpSheet { background: rgba(0,0,0,.72); }
  .lpbox { position: fixed; left: 8px; right: 8px; bottom: calc(8px + env(safe-area-inset-bottom)); background: #2b2b2b; color: #fff; border-radius: 8px; padding: 10px 12px 8px;
    box-shadow: 0 6px 20px rgba(0,0,0,.5); --text: #fff; }
  .lprow { display: flex; align-items: center; gap: 8px; }
  .lpstep { width: 40px; height: 36px; border-radius: 8px; background: #3d3d42; font-size: 20px; font-weight: 700; touch-action: none; user-select: none; -webkit-user-select: none; }
  .lpval { min-width: 84px; height: 36px; font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; text-align: center; }
  .lpdone { margin-left: auto; height: 36px; padding: 0 20px; border-radius: 8px; background: var(--accent); color: var(--accent-text); font-weight: 700; font-size: 15px; }
  #lpRange { margin: 6px 0 0; height: 34px; } #lpRange::-webkit-slider-thumb { width: 24px; height: 24px; margin-top: -10px; }
  .lpends { display: flex; justify-content: space-between; font-size: 11px; color: #b3b3b3; margin-top: -4px; }
  #cutEd.loop #ceSkip, #cutEd.loop #ceTele { display: none; }
  #npTitle { font-size: 22px;""")

# ---- the editor's second use: placing the two spots
R("async function openSkip(s) {", "async function openSkip(s, loop = false) {")
R("url: null, audio: null, palette: false});\n  $('ceTitle').textContent = dispName(s);", """url: null, audio: null, palette: false, loop, gone: []});
  $('cutEd').classList.toggle('loop', loop); $('ceDone').textContent = loop ? 'Finish' : 'Done';
  $('ceSplit').innerHTML = loop ? '<span>⚑</span>Set' : '<span>✂</span>Split'; $('ceJoin').innerHTML = loop ? '<span>✕</span>Remove' : '<span>⇿</span>Join';
  $('ceTitle').textContent = dispName(s);""")
R("  ce.pps = ceClampPps(ce.W * 0.9 / ce.dur * 2); ce.t = a;\n", """  ce.pps = ceClampPps(ce.W * 0.9 / ce.dur * 2); ce.t = a;
  if (loop) {   // the spots split the song in up to 3 parts; b[0] and the last one are the song's own ends
    const p = LP && LP.spots[s.id], end = r2(ce.dur), r = sourceRanges(), here = track && track.sid === s.id;
    ce.b = [0, ...(p ? [p[0], ...(p[1] === null ? [] : [p[1]])] : []).filter(x => x <= end), end]; ce.skip = ce.b.slice(1).map(() => false);
    let t = 0; for (const [x, y] of keepRanges(k, ce.dur)) { if (x > t + 0.01) ce.gone.push([t, x]); t = y; } if (t < ce.dur - 0.01) ce.gone.push([t, ce.dur]);
    if (p && p[1] !== null) ce.pps = ceClampPps(ce.W * 0.36 / Math.max(0.05, p[1] - p[0]));   // the part fills a good bit of the screen
    ce.t = p ? p[0] : here ? Math.min(ce.dur, r ? toOrigTime(r, posNow()) : posNow()) : a;
  }
""")
R("lo = i === 0 ? 0 : ce.b[i - 1] + 0.05, hi = i === N ? ce.dur : ce.b[i + 1] - 0.05;", "lo = i === 0 || (ce.loop && i === 1) ? 0 : ce.b[i - 1] + 0.05, hi = i === N || (ce.loop && i === N - 1) ? ce.dur : ce.b[i + 1] - 0.05;")
R("  if (x >= xa - 26 && x <= xa + 8) consider", "  if (!ce.loop && x >= xa - 26 && x <= xa + 8) consider")
R("  if (x >= xz - 8 && x <= xz + 26) consider", "  if (!ce.loop && x >= xz - 8 && x <= xz + 26) consider")
R("const d = Math.abs(x - ceX(ce.b[i])); if (d <= 16) consider(i, d);", "const d = Math.abs(x - ceX(ce.b[i]) - (y > CE.trackY + CE.trackH ? ceKnob(i) : 0)); if (d <= 16) consider(i, d);")
R("function ceHit(x, y) {", "const ceKnob = i => ce.loop && ceN() === 3 ? (i === 1 ? -12 : 12) : 0;   // A's and B's knobs lean outwards, so they never cover each other\nfunction ceHit(x, y) {")
R("g.fillRect(W / 2 - 1, 28, 2, H - 34);", "g.fillRect(W / 2 - 1, 28, 2, ce.loop ? trackY + trackH - 28 : H - 34);")
R("  ce.sel = inTrack && seg >= 0 ? {kind", "  ce.sel = inTrack && seg >= 0 && !ce.loop ? {kind")
R("""function ceJoinTarget() {   // the split to remove
""", """function ceJoinTarget() {   // the split to remove
  if (ce.loop) return ce.sel && ce.sel.kind === 'b' ? ce.sel.i : ceN() === 2 ? 1 : 0;
""")
R("$('ceSplit').onclick = () => {\n", """function ceSetSpot() {   // Set: a new spot at the playhead; once there are two, it moves the selected (or nearest) one here
  if (!ce.peaks) return;
  const t = r2(ce.t), N = ceN(); ceStopPlay();
  if (N < 3) {
    if (N === 2 && Math.abs(ce.b[1] - t) < 0.05) { toast('Move the timeline to where the other spot should be, then tap Set.'); ceShow(); return; }
    cePush(); const i = N === 2 && ce.b[1] < t ? 2 : 1; ce.b.splice(i, 0, t); ce.skip.push(false); ce.sel = {kind: 'b', i};
  } else {
    cePush(); const i = ce.sel && ce.sel.kind === 'b' ? ce.sel.i : Math.abs(ce.b[1] - t) <= Math.abs(ce.b[2] - t) ? 1 : 2, o = ce.b[3 - i];
    if (Math.abs(o - t) < 0.05) { ce.undo.pop(); toast('The two spots need some room between them.'); return; }
    ce.b.splice(1, 2, Math.min(t, o), Math.max(t, o)); ce.sel = {kind: 'b', i: t < o ? 1 : 2};
  }
  haptic(); ceShow();
}
$('ceSplit').onclick = () => {
  if (ce.loop) { ceSetSpot(); return; }
""")
R("  ce.sel = {kind: 'seg', i: j - 1}; haptic(); ceShow();", "  ce.sel = ce.loop ? null : {kind: 'seg', i: j - 1}; haptic(); ceShow();")
R("  if (!confirm('Remove every cut and split? (You can Undo.)')) return;", "  if (!confirm(ce.loop ? 'Remove both spots? (You can Undo.)' : 'Remove every cut and split? (You can Undo.)')) return;")
R("""  $('ceLen').textContent = ' / ' + fmtCs(ce.dur);
  const k = ceSpec()""", """  $('ceLen').textContent = ' / ' + fmtCs(ce.dur);
  if (ce.loop) {
    const n = ceN() - 1, s1 = ce.b[1], s2 = ce.b[2], sel = ce.sel && ce.sel.kind === 'b' ? ce.sel.i : 0;
    $('ceNew').textContent = !n ? 'No spots yet' : n === 1 ? `Plays ${fmtCs(s1)} to the end` : `Plays ${fmtCs(s1)} to ${fmtCs(s2)} · ${fmtCs(s2 - s1)} long`;
    $('ceSelRow').classList.toggle('off', !sel);
    $('ceSelLbl').textContent = sel ? `Spot ${'AB'[sel - 1]}` : n ? 'Tap a spot to select it' : '';
    if (sel) $('ceSelTime').textContent = fmtCs(ce.b[sel]);
    $('ceSplit').disabled = false; $('ceJoin').disabled = !ceJoinTarget(); $('ceUndo').disabled = !ce.undo.length;
    $('ceColor').classList.toggle('on', ce.palette); $('cePalette').classList.toggle('on', ce.palette);
    $('ceHint').textContent = !n ? 'Slide the timeline to where the part should start, then tap Set.' : n === 1 ? 'Now slide to where it should end and tap Set again.'
      : 'Drag a spot to move it, or select one and tap Set to put it at the white line. Tap Finish when it\\'s right.';
    ce.shownT = ce.t; return;
  }
  const k = ceSpec()""")
R("  if (!ce.peaks) { ceClose(); return; }\n", """  if (!ce.peaks) { ceClose(); return; }
  if (ce.loop) {
    const n = ceN() - 1, sid = ce.song.id; if (!n) { toast('Tap Set to place a spot first.'); return; }
    const a = ce.b[1], b = n === 2 ? ce.b[2] : null, z = b === null ? ce.dur : b;
    if (z - a < 0.05 || (z - a) - ce.gone.reduce((sum, [x, y]) => sum + Math.max(0, Math.min(z, y) - Math.max(a, x)), 0) < 0.05) { toast('Nothing would play between these spots.'); return; }
    ceClose(); haptic(); startSession(sid, a, b); return;
  }
""")
R("  ce.peaks = null; $('cutEd').classList.remove('on');", "  ce.peaks = null; waveClear(ceWave); $('cutEd').classList.remove('on');")
R("te.peaks = null; $('timeEd').classList.remove('on'); }", "te.peaks = null; waveClear(teWave); $('timeEd').classList.remove('on'); }")

# ---- the waveform: drawn once, then slid along
R("// ---------- drawing ----------\nfunction ceDraw() {", _f('wave.js') + "\n// ---------- drawing ----------\nfunction ceDraw() {")
CUT("  // the waveform: one bar every 3 px, its height = the loudest moment under it\n", '  // "Skipped" labels\n', """  // the waveform (see "the waveform picture"): grey where it won't play, the highlight colour where it will
  const half = trackH / 2 - 8, from = Math.max(0, clipX0), to = Math.min(W, clipX1);
  if (wavePlace(ceWave, ce.peaks, ce.pps, half, ce.dpr)) ce.drawn = null;
  const wave = (t0, t1, kept) => waveDraw(ceWave, g, clipX0, ce.pps, mid - half, Math.max(from, ceX(t0)), Math.min(to, ceX(t1)), kept ? acc : '#4a4a50', kept ? 1 : 0.8);
  wave(0, a, false); wave(z, ce.dur, false);
  for (let i = 0; i < N; i++) wave(ce.b[i], ce.b[i + 1], plays(i));
  for (const [x, y] of ce.gone || []) { g.fillStyle = 'rgba(11,11,12,.75)'; g.fillRect(ceX(x), trackY, (y - x) * ce.pps, trackH); }   // A–B: parts you cut out of this song
  g.textAlign = 'center';
""")
R("  // part backgrounds: kept = tinted,", "  const plays = i => ce.loop ? N === 1 || i === 1 : !ce.skip[i];\n  // part backgrounds: kept = tinted,")
R("    } else {\n      g.globalAlpha = 0.16; g.fillStyle = acc;", "    } else if (plays(i)) {\n      g.globalAlpha = 0.16; g.fillStyle = acc;")
R("""    g.beginPath(); g.arc(x, trackY + trackH + 14, on ? 8 : 6.5, 0, Math.PI * 2); g.fillStyle = on ? acc : '#fff'; g.fill();
    if (on) { g.lineWidth = 2; g.strokeStyle = '#fff'; g.stroke(); }
""", """    const kx = x + ceKnob(i);
    g.beginPath(); g.arc(kx, trackY + trackH + 14, ce.loop ? 11 : on ? 8 : 6.5, 0, Math.PI * 2); g.fillStyle = on ? acc : '#fff'; g.fill();
    if (on) { g.lineWidth = 2; g.strokeStyle = '#fff'; g.stroke(); }
    if (ce.loop) { g.font = '700 12px -apple-system, system-ui, sans-serif'; g.fillStyle = on && lumi(acc) < 0.5 ? '#fff' : '#000'; g.fillText('AB'[i - 1], kx, trackY + trackH + 18.5); }
""")
R("  handle(ceX(a), true, ce.sel", "  if (!ce.loop) handle(ceX(a), true, ce.sel")
R("  handle(ceX(z), false, ce.sel", "  if (!ce.loop) handle(ceX(z), false, ce.sel")
CUT("  g.fillStyle = acc; g.globalAlpha = 0.85;\n  for (let x = Math.max(0, x0);", "  // a marker per timed line", """  if (wavePlace(teWave, te.peaks, te.pps, half, te.dpr)) te.drawn = null;
  waveDraw(teWave, g, x0, te.pps, mid - half, Math.max(0, x0), Math.min(W, x1), acc, 0.85);
""")

R("const APP_VERSION = '2026.12.26.2'", "const APP_VERSION = '2026.12.26.3'"); R("const APP_NAME = '1.26.1.6 BETA'", "const APP_NAME = '1.26.1.7 BETA'")
_n8 = {"v": "1.26.1.7 BETA", "name": "Loop part of a song", "items": [
 {"t": "New A–B button next to ☆ on Now Playing: loop any part of a song.", "d": "It opens the same editor as \"Skip parts of this song\". Slide to a spot and tap Set, then do it again for the second spot, and tap Finish. The song's own cuts aren't changed."},
 {"t": "The part plays in its own player, which stays until you tap End Session.", "d": "It shows the lyrics (or the folder picture if there are none). \"Edit placement\" goes back to the editor. It's still there after closing and reopening the app. Going to another song keeps the session open; every song has its own spots."},
 {"t": "The session has its own speed, from 0.01x to 10x, in hundredths.", "d": "Slide, use − and +, or tap the number to type one. Your normal speed comes back when the session ends."},
 {"t": "The waveform in the timeline editors is drawn once and then slides with your finger.", "d": "This is in Skip parts, the lyric timing editor and the new A–B editor. It used to be drawn again for every movement, which made it flicker. It's only drawn again when you zoom."},
 {"t": "Removed two settings: \"A–B loop button\" and \"Folder for loose songs\".", "d": "The A–B button is always on Now Playing now. Songs dropped straight into the music folder still go where they went before."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n8, ensure_ascii=False) + "]; patchNotes = () => all;")
