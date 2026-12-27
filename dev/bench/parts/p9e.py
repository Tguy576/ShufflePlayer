# 1.26.1.12: in the A–B player the timeline runs from A (0:00) to B, as if the part were a song of its own

CUT("function setSeek(t, d) {   // (runs", "// Where you are in the song.", """// In the A–B session the timeline is only the part: A is 0:00, B is the end. The sliders still count in the song's own time (from A to B),
// so everything that reads or moves them works the same; only what they span and the times next to them change.
const seekPart = d => { const R = track && d ? loopNow() : null; if (!R) return null; const b = Math.min(R.b, effEnd(track.sid, d) || d, d); return b - R.a > 0.02 ? [R.a, b] : null; };
function barSpan(el, a, b, part) { el.min = a; el.max = b; el.step = part ? 'any' : 0.1; }   // 'any': a part of a few seconds would move in jumps
let seekMin = null, seekDur = 0, durIsPart = false;   // seekDur: the whole song's length
function setSeek(t, d) {   // (runs four times a second while playing: only touches what looks different)
  const p = seekPart(d), a = p ? p[0] : 0, b = p ? p[1] : d; seekDur = d;
  if (a !== seekMin || b !== seekMax) barSpan(seekEl, seekMin = a, seekMax = b, p);
  seekEl.value = t;
  const pct = (d ? Math.max(0, Math.min(100, (t - a) / (b - a) * 100)) : 0).toFixed(2) + '%', txt = fmt(t - a);
  if (pct !== seekPct) { seekPct = pct; seekEl.style.setProperty('--p', pct); miniFillEl.style.width = pct; }
  if (txt !== seekTxt) curEl.textContent = seekTxt = txt;
  if (p || durIsPart) { const len = fmt(b - a); durIsPart = !!p; if ($('dur').textContent !== len) $('dur').textContent = len; }
}
""")
R("setSeek(Math.min(posNow(), R.b), Number(seekEl.max) || d);", "setSeek(Math.min(posNow(), R.b), seekDur || d);")
R("(held ? Number(seekEl.max) : audio.duration)", "(held ? seekDur : audio.duration)")
R("setSeek(Number($('seek').value), Number($('seek').max)); });", "setSeek(Number($('seek').value), seekDur); });")
R("held.pos = to; setSeek(to, Number($('seek').max)); }", "held.pos = to; setSeek(to, seekDur); }")
R("setSeek(to, Number($('seek').max) || track.duration || 100);", "setSeek(to, seekDur || track.duration || 100);")

# the session's own timer: moves the slider smoothly (four times a second is too jumpy when the whole timeline is a few seconds)
CUT("let sessTimer = 0, sessBarFor = '';", "function startSession(", """let sessTimer = 0;
function sessBar() { if (seekDur && !seeking && !held && !audio.paused && !swapPending && loopNow()) setSeek(spot(), audio.duration || seekDur); }
""")
R("pieceDrop(was); pieceDrop(pieceNext); pieceNext = null;\n  sessShow();", "pieceDrop(was); pieceDrop(pieceNext); pieceNext = null;\n  setSeek(posNow(), seekDur); sessShow();")
CUT("  #np.sess.haspart #seek::-webkit", "  #lpSheet {")

# the part's own sound is temporary: only in memory, and gone as soon as the session ends or the spots change
R("function startSession(", """let partNo = 0;   // goes up when the part changes, so anything still being made for the old one is thrown away
function partDelete() {   // the part's sound is only ever in memory (never saved): this removes all of it, and the song itself takes over
  const was = piece, next = pieceNext, on = pieceOn, t = posNow();
  partNo++; pieceJob++; clearTimeout(pieceTimer); clearTimeout(loopTimer); loopTimer = 0; stretchStop();
  piece = pieceNext = null; pieceOn = false; livePart = null; livePartFor = '';
  if (on && !held) pieceMove(t);
  pieceDrop(was); pieceDrop(next);
}
function startSession(""")
R("  const fresh = !LP; LP ||= {speed: 1, spots: {}}; LP.spots[sid]", "  const fresh = !LP, old = LP && LP.spots[sid]; LP ||= {speed: 1, spots: {}};\n  if (old && !(old[0] === a && old[1] === b && !!old[2] === stop)) partDelete();\n  LP.spots[sid]")
CUT("  const t = posNow(), was = piece, on = pieceOn; LP = null;", "  setSeek(posNow(), seekDur); sessShow();", "  LP = null; saveLP(); partDelete(); pieceSrc = null;\n")
R("pieceMake(base, () => LP && currentUrl === base, () => at).then(p => { if (p) { if (pieceOn", "const no = partNo; pieceMake(base, () => LP && currentUrl === base && no === partNo, () => at).then(p => { if (p) { if (no === partNo && pieceOn")
R("pieceOn = false; piece = null; if (on) pieceMove(t); pieceDrop(was); return; }", "pieceOn = false; piece = null; pieceDrop(pieceNext); pieceNext = null; if (on) pieceMove(t); pieceDrop(was); return; }")

# lock screen: the same timeline
CUT("function lockScreenTime() {", "for (const ev of ['seeked', 'ratechange', 'playing']) audio.addEventListener(ev, lockScreenTime);", """let lockFrom = 0, lockLast = 0;   // where the lock screen's 0:00 is in the song
function lockScreenTime() {   // the lock screen would show the piece's own clock (and the whole song instead of the part)
  if (!('mediaSession' in navigator) || !navigator.mediaSession.setPositionState) return;
  try {
    const p = !held && LP ? seekPart(audio.duration) : null, own = !held && (pieceOn || !!p) && audio.duration > 0; lockFrom = 0;
    if (own) { const [a, b] = p || [0, audio.duration];
      navigator.mediaSession.setPositionState({duration: b - a, position: Math.max(0, Math.min(b - a, spot() - a)), playbackRate: audio.playbackRate || 1}); lockFrom = a; }
    else if (lockScreenTime.on) navigator.mediaSession.setPositionState();
    lockScreenTime.on = own;
  } catch (e) {}
}
""")
R("const R = loopNow(), t = audio.currentTime, sleepEnd = sleep && sleep.endOfSong;", "const R = loopNow(), t = audio.currentTime, sleepEnd = sleep && sleep.endOfSong;\n  if (t < lockLast - 0.05) lockScreenTime(); lockLast = t;   // back at A without a jump (the repeats are in the sound file)")
R("const to = inLoop(d.seekTime);", "const to = inLoop(d.seekTime + lockFrom);")

# the advanced equalizer's slider, and the message after reopening
R("el.style.setProperty('--p', Math.min(100, el.value / (Number(el.max) || 1) * 100).toFixed(2) + '%');", "el.style.setProperty('--p', Math.min(100, (el.value - el.min) / (el.max - el.min || 1) * 100).toFixed(2) + '%');")
R("$('advSeek').max = dur || 1; $('advSeek').value = Math.min(dur || 0, pos); fillBar($('advSeek')); $('advNow').textContent = fmt(pos); $('advLen').textContent = fmt(dur); }",
  "const p = seekPart(dur), a = p ? p[0] : 0, b = p ? p[1] : dur; barSpan($('advSeek'), a, b || 1, p); $('advSeek').value = Math.min(b || 0, pos); fillBar($('advSeek')); $('advNow').textContent = fmt(pos - a); $('advLen').textContent = fmt(b - a); }")
R("$('advNow').textContent = fmt(Number($('advSeek').value)); });", "$('advNow').textContent = fmt($('advSeek').value - $('advSeek').min); });")
R("continue from ${fmt(pos)}`", "continue from ${fmt(pos - (seekPart(seekDur) || [0])[0])}`")

# A busy phone can load a file and play its first moment before the app's turn comes to jump to the right spot ("loadedmetadata", which
# also clears resumeAt). Until then the player's own clock says 0:00-something, which was believed, and saved.
R("const spot = () => audio.currentTime || resumeAt || aimAt;", "const spot = () => resumeAt || audio.currentTime || aimAt;   // resumeAt first: while it's set, the jump to it is still to come, whatever the player's clock says")
R("if (swapPending) swapPending.t = t; } else audio.currentTime = t; }", "if (swapPending) swapPending.t = t; } else { if (resumeAt) resumeAt = t; audio.currentTime = t; } }")
R("  if (!LP || held || !track || seeking) return false;", "  if (!LP || held || !track || seeking || resumeAt) return false;")
# A file that won't open: twice more at the same spot, and only then on to the next song (if you haven't picked another one meanwhile)
R("""  if (track && audio.getAttribute('src')) { toast("Couldn't play that song, skipping…"); setTimeout(() => goNext('ended'), 1500); }
""", """  if (!track || !audio.getAttribute('src')) return;
  const url = currentUrl, no = playToken, same = () => currentUrl === url && no === playToken && !held && !opening;
  errTries = errUrl === url && Date.now() - errAt < 30000 ? errTries + 1 : 1; errUrl = url; errAt = Date.now();
  if (errTries < 3) {
    resumeAt = resumeAt || spot(); logHiccup("The song's file didn't open: tried it again");
    setTimeout(() => { if (!same()) return; ourPauseUntil = Date.now() + 1500; const go = swapPlaying(); audio.src = url; audio.load(); if (go) playNow(); }, errTries === 1 ? 150 : 700);
    return;
  }
  toast("Couldn't play that song, skipping…"); setTimeout(() => { if (same()) goNext('ended'); }, 1500);
""")
R("audio.addEventListener('error', () => {\n  if (held", "let errUrl = null, errAt = 0, errTries = 0;   // the last file that wouldn't open\naudio.addEventListener('error', () => {\n  if (held")
# Opening another song while the last one was still loading: the new song must not get the old one's spot (or lose its own to it)
R("  resumeAt = f.position || 0; lastSaved = resumeAt;\n", "  resumeAt = f.position || 0; lastSaved = resumeAt; swapPending = null; opening = true;\n")
R("function setSource(url) {\n", "let opening = false;   // another song was picked and its file isn't in the player yet\nfunction setSource(url) {\n  opening = false;\n")
# A player that says "loaded" before it knows the length: wait for the length, then jump
R("""audio.addEventListener('loadedmetadata', () => {
  if (held) return;   // that's the silence, not a song
""", """let metaWait = false;
audio.addEventListener('emptied', () => { metaWait = false; });
audio.addEventListener('durationchange', () => { if (metaWait && audio.readyState && audio.duration > 0) songLoaded(); });
audio.addEventListener('loadedmetadata', songLoaded);
function songLoaded() {
  if (held || opening) return;   // that's the silence, or the song before this one
  if (metaWait = !(audio.duration > 0)) return;
""")
R("  $('dur').textContent = fmt(audio.duration); setSeek(spot(), audio.duration);\n});\nlet retriedFor", "  $('dur').textContent = fmt(audio.duration); setSeek(spot(), audio.duration);\n}\nlet retriedFor")
R("const APP_VERSION = '2026.12.27.4\'", "const APP_VERSION = '2026.12.27.5'"); R("const APP_NAME = '1.26.1.11 BETA'", "const APP_NAME = '1.26.1.12 BETA'")
_n13 = {"v": "1.26.1.12 BETA", "name": "A–B has its own timeline", "items": [
 {"t": "A–B player: the timeline now starts at A (0:00) and ends at B, as if the part were a song of its own.", "d": "The song slider, the times, the lock screen and the slider in the advanced equalizer all show only the part. End Session brings the whole song back."},
 {"t": "Fixed: pausing right after opening the app could, rarely, send the song back to the beginning.", "d": "Only when the phone was busy at that very moment."},
 {"t": "A song that doesn't open the first time is tried again before it's skipped.", "d": "It used to go straight to the next song."},
 {"t": "Fixed: picking another song while one was still loading could start it at the wrong spot.", "d": ""},
 {"t": "A–B: the part is temporary.", "d": "It's never saved. It only exists in memory, and it's deleted as soon as you end the session or change A or B."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n13, ensure_ascii=False) + "]; patchNotes = () => all;")
