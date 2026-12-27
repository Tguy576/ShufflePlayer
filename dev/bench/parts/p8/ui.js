// ---------- the A–B session's screen (Now Playing, with only the part's own buttons) ----------
$('abBtn').onclick = () => { if (!track) return; haptic(); openLoopEditor(); };
$('lpEdit').onclick = () => { haptic(); openLoopEditor(); };
function openLoopEditor() { const s = track && songById(track.sid); if (s) openSkip(s, true); }
const speedTxt = v => v.toFixed(2).replace(/\.?0+$/, '') + 'x';
function sessShow() {   // draws the screen for whatever is on: the session or the normal player
  const np = $('np'), on = !!LP && !!track; np.classList.toggle('sess', on);
  if (!on) { np.classList.remove('haslyr'); clearInterval(sessTimer); sessTimer = 0; npLyrFor = null; return; }
  if (!layerOpen()) np.classList.add('on');
  $('lpSpeed').textContent = speedTxt(LP.speed); $('lpSpeed').classList.toggle('active', LP.speed !== 1);
  sessBar(); npLyrics();
  if (!sessTimer) sessTimer = setInterval(() => { npLyrTick(false); sessBar(); }, 100);
}
let sessTimer = 0, sessBarFor = '';
function sessBar() {   // marks the part on the timeline
  const R = loopNow(), d = Number(seekEl.max) || 1, a = R ? R.a / d * 100 : 0, b = R ? Math.min(100, R.b / d * 100) : 100, k = a.toFixed(2) + '|' + b.toFixed(2) + '|' + !!R;
  if (k === sessBarFor) return; sessBarFor = k;
  seekEl.style.setProperty('--la', a + '%'); seekEl.style.setProperty('--lb', b + '%'); $('np').classList.toggle('haspart', !!R);
}
function startSession(sid, a, b) {
  const fresh = !LP; LP ||= {speed: 1, spots: {}}; LP.spots[sid] = [a, b]; saveLP(); pieceBad = 0;
  sessShow(); $('np').classList.add('on'); applyRate();
  if (!track || track.sid !== sid) return;
  const at = loopNow().a;
  if (held) held.pos = at; else goTo(at);
  setSeek(at, track.duration || 100); savePosition();
  if (held || audio.paused || fadingOut) resumePressed();
  pieceSoon(fresh ? 50 : 0);
}
$('lpEnd').onclick = () => { haptic(); endSession(); };
function endSession() {
  if (!LP) return;
  const t = posNow(), was = piece, on = pieceOn; LP = null; saveLP(); pieceJob++; clearTimeout(pieceTimer); clearTimeout(loopTimer); loopTimer = 0;
  piece = null; pieceOn = false; pieceSrc = null; livePart = null; livePartFor = '';
  if (on && !held) pieceMove(t);
  pieceDrop(was); pieceDrop(pieceNext); pieceNext = null;
  sessShow(); applyRate(); lockScreenTime(); savePosition(); toast('Session ended');
}
// Lyrics in the place of the folder picture. Same look as the lyrics screen (Settings → Lyrics), a little smaller.
let npLyrFor = null, npLyr = null, npLyrIdx = -2, npLyrUser = 0;
function npLyrics() {
  const text = lyricsOf(track.sid), key = track.sid + '|' + text; if (key === npLyrFor) return;
  npLyrFor = key; npLyrIdx = -2; npLyrUser = 0; const box = $('npLyrLines'); box.innerHTML = '';
  const p = text ? parseLyrics(text) : null, has = !!(p && p.lines.length); $('np').classList.toggle('haslyr', has); npLyr = has ? p : null;
  if (!has) return;
  applyLyrLook();
  for (const l of p.lines) {
    const d = document.createElement('div'); d.className = 'ly-line' + (p.synced ? '' : ' static') + (l.text ? '' : ' gap'); d.textContent = l.text || '♪';
    if (p.synced) d.onclick = () => { haptic(); npLyrUser = 0; seekSongTo(l.t); npLyrTick(true); };
    box.appendChild(d);
  }
  $('npLyr').scrollTop = 0; npLyrTick(true);
}
function npLyrTick(force) {
  if (!npLyr || !npLyr.synced || !track || document.hidden) return;
  const t = songTimeNow() + LS().lead * Math.min(1, curSpeed()), L = npLyr.lines, els = $('npLyrLines').children, sc = $('npLyr');
  let i = -1; for (let k = 0; k < L.length; k++) { if (L[k].t <= t) i = k; else break; }
  const back = npLyrUser && now() - npLyrUser > 6000; if (i === npLyrIdx && !force && !back) return;
  if (i !== npLyrIdx || force) { npLyrIdx = i; for (let k = 0; k < els.length; k++) { els[k].classList.toggle('past', k < i); els[k].classList.toggle('now', k === i); } }
  if (back) npLyrUser = 0;
  if (!npLyrUser && els.length) { const el = els[Math.max(0, i)]; sc.scrollTo({top: el.offsetTop - (sc.clientHeight - el.offsetHeight) / 2, behavior: force ? 'auto' : 'smooth'}); }
}
for (const ev of ['touchstart', 'wheel', 'pointerdown']) $('npLyr').addEventListener(ev, () => { npLyrUser = now(); }, {passive: true});

// ---------- the session's speed: 0.01x to 10x, in hundredths ----------
// The left half of the slider is 0.01x–1x (evenly), the right half 1x–10x (finer near 1x). − and + go one hundredth at a time.
const speedToPos = v => v <= 1 ? (v - 0.01) / 0.99 * 500 : 500 + Math.log10(v) * 500;
const posToSpeed = p => Math.abs(p - 500) < 7 ? 1 : p < 500 ? 0.01 + p / 500 * 0.99 : Math.pow(10, (p - 500) / 500);
function setLpSpeed(v, ms = 300) {
  if (!LP) return; LP.speed = Math.max(0.01, Math.min(10, r2(v)));
  $('lpRange').value = speedToPos(LP.speed); lpSpeedShow(); applyRate(); pieceBad = 0; pieceSoon(ms); saveLP();
}
function lpSpeedShow() { $('lpVal').textContent = LP.speed.toFixed(2) + 'x'; $('lpRange').style.setProperty('--p', $('lpRange').value / 10 + '%'); $('lpSpeed').textContent = speedTxt(LP.speed); $('lpSpeed').classList.toggle('active', LP.speed !== 1); }
$('lpSpeed').onclick = () => { haptic(); $('lpRange').value = speedToPos(LP.speed); lpSpeedShow(); $('lpSheet').classList.add('on'); };
$('lpRange').oninput = () => { if (!LP) return; const v = r2(posToSpeed(Number($('lpRange').value))); if (v === LP.speed) return; if (v === 1) haptic(); LP.speed = v; lpSpeedShow(); applyRate(); pieceSoon(300); };
$('lpRange').onchange = saveLP;
holdRepeat($('lpMinus'), () => LP && setLpSpeed(LP.speed - 0.01));
holdRepeat($('lpPlus'), () => LP && setLpSpeed(LP.speed + 0.01));
$('lpVal').onclick = () => { const v = prompt('Speed (0.01 to 10)', LP.speed.toFixed(2)); if (v === null) return; const n = parseFloat(v.replace(',', '.')); if (n > 0) setLpSpeed(n); else toast('Use a number like 2.12'); };
$('lpDone').onclick = () => { haptic(); $('lpSheet').classList.remove('on'); if (LP) { saveLP(); pieceSoon(0); } };
