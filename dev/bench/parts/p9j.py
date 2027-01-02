# ===== 1.26.1.17: Play that didn't start (phone in the pocket, AirPod swapped). The repair could stop after its first step: it waited for an answer from the player that
# never comes while a file doesn't open, and took 0:00 instead of the spot for "moving". Tested by bench/pressplay.js.
CUT("async function fixStuckPlayback() {", "// =====================================================================\n//  In-app volume and smooth pause/resume", r"""// Is the song really moving? Looks for up to ms (and at least 4 times: a phone in the pocket can slow the app's clock down).
// Never wait for audio.play() itself: while a file doesn't open, it never answers.
async function moves(ms, go) {
  let last = -1, n = 0; const t0 = Date.now();
  for (let k = 0; k < 4 || Date.now() - t0 < ms; k++) {
    await wait(120); if (!go()) return false;
    const t = audio.currentTime;
    n = !audio.paused && audio.readyState >= 2 && !audio.seeking && last >= 0 && t !== last ? n + 1 : 0; last = t;
    if (n >= 2) return true;
  }
  return false;
}
// Every press of Play is checked: no sound after 2 seconds = repaired at once. startNo goes up with every press; older checks and repairs then stop by themselves.
let startNo = 0, askedAt = 0;          // askedAt: since when a song should be playing but doesn't move yet (0 = all fine)
function newStart() { startNo++; askedAt = 0; wdFixing = false; }
// Pressing the button now means "play!", whatever the phone thinks the button is (it shows "pause" when nothing is heard).
const stuckStart = () => !held && !audio.paused && askedAt > 0 && Date.now() - askedAt > 1200;
async function watchStart() {
  newStart();
  if (!track || !currentUrl || !currentUrl.startsWith('blob:')) return;   // straight from the internet: may take longer
  const no = startNo, sid = track.sid; askedAt = Date.now();
  const ok = await moves(2000, () => no === startNo && !held && track && track.sid === sid);
  if (no !== startNo) return;
  if (ok || held || !track || track.sid !== sid || audio.ended || (audio.paused && !wantPlay)) { askedAt = 0; return; }
  fixStuckPlayback('Play was pressed but the song didn\'t start: loaded it again');
}
async function fixStuckPlayback(pressed) {
  if (!track || held || (wdFixing && !pressed)) return;
  newStart(); wdFixing = true; askedAt = Date.now();
  const no = startNo, sid = track.sid, t0 = Date.now(), blob = (currentUrl || '').startsWith('blob:');
  let mine = null;   // the silence this repair put on
  const ours = () => no === startNo && track && track.sid === sid && held === mine;
  const worked = async ms => {
    const ok = await moves(ms, ours);
    if (ok) logHiccup(`Plays again after ${((Date.now() - t0) / 1000).toFixed(1)} s`);
    return ok || !ours();
  };
  try {
    if (pressed) logHiccup(pressed);
    else {
      logHiccup('Playback got stuck: nudged it');
      playNow(); if (await worked(2000)) return;
      logHiccup('Still stuck: loaded the song again');
    }
    reloadSame(posNow()); if (await worked(blob ? 2500 : 8000)) return;
    // The silence is tiny and always opens: it wakes the phone's sound up, then the song (a fresh copy) follows.
    logHiccup('Still stuck: silence first, then a fresh copy of the song');
    const fresh = async () => {
      const folder = folderById(track.fid), song = songIn(folder, sid), p = playableUrl(folder, song); let late = false;
      const url = await Promise.race([p, wait(4000).then(() => { late = true; })]).catch(() => null);
      if (late) p.then(freeUrl, () => {});
      return url || null;
    };
    if (enterHold(posNow())) {
      mine = held;
      await moves(1500, ours); if (!ours()) return;
      const url = await fresh(); if (!ours()) { freeUrl(url); return; }
      mine = null; leaveHold(url || held.url);
    } else {
      const pos = posNow(), url = await fresh(); if (!ours()) { freeUrl(url); return; }
      if (url) { resumeAt = pos; setSource(url); audio.load(); playNow(); }
    }
    if (await worked(3000)) return;
    // Not now, then. Back to "paused but ready", so the next press of Play is a real new try (and not a pause).
    if (enterHold(posNow())) { startWhenOpened = Date.now(); logHiccup("The phone wouldn't play it: ready for the next press of Play"); }
    else if (document.hidden) logHiccup("iOS wouldn't restart it in the background: it continues as soon as you open the app");
  } finally {
    if (no === startNo) { wdFixing = false; askedAt = 0; wdLastMove = Date.now(); }
  }
}
let startWhenOpened = 0;   // you pressed Play and the phone refused: if you open the app soon after, it starts by itself
document.addEventListener('visibilitychange', () => {
  if (document.hidden) return;
  const soon = Date.now() - startWhenOpened < 60000; startWhenOpened = 0;
  if (held && soon) resumePressed(); else reviveHold();
});
// While paused, something can stop the silence too (taking out an AirPod, a call). Without it iOS freezes the app and Play does nothing, so it's put back,
// but never while another app or a call has the sound: that would cut it off. Older iPhones can't tell, so there it's left alone.
function reviveHold() {
  const s = navigator.audioSession;
  if (!held || !audio.paused || !s || s.state === 'interrupted' || Date.now() > held.until || (held.revived = (held.revived || 0) + 1) > 10) return;
  audio.play().catch(() => {});
}
audio.addEventListener('pause', () => { if (held && Date.now() > ourPauseUntil) { const h = held; setTimeout(() => { if (held === h) reviveHold(); }, 700); } });

""")
# a file on the phone that doesn't open in 5 s isn't "still loading"
R("if (Date.now() - wdLastMove > (audio.readyState >= 3 ? 4000 : 12000)) fixStuckPlayback();", "if (Date.now() - wdLastMove > (audio.readyState >= 3 ? 4000 : !opening && currentUrl && currentUrl.startsWith('blob:') ? 5000 : 12000)) fixStuckPlayback();")
R("    if (state === 'interrupted') { sessionWasInterrupted = true; return; }\n", "    if (state === 'interrupted') { sessionWasInterrupted = true; return; }\n    if (held) setTimeout(reviveHold, 500);   // the call is over: ready for Play again\n")
# putting the silence on: one more try before giving up, and an old "no" never ends a newer silence
R("  audio.play().catch(() => releaseHold());   // couldn't keep it awake: plain pause instead\n", """  const h = held;
  audio.play().catch(() => { if (held !== h) return;
    setTimeout(() => { if (held === h && audio.paused) audio.play().catch(() => { if (held === h) releaseHold(); }); }, 600); });   // couldn't keep it awake: plain pause instead
""")
R("function pausePressed() {   // the user paused (app button, AirPods, headphones, lock screen)\n", "function pausePressed() {   // the user paused (app button, AirPods, headphones, lock screen)\n  newStart(); startWhenOpened = 0;\n")
R("function doPause() {\n  const pos = spot();\n", "function doPause() {\n  const pos = spot(); newStart();\n")
R("""async function resumePressed() {
""", """// From the silence back to the song, at its spot.
function leaveHold(url) {
  const h = held; held = null; audio.loop = false;
  ourPauseUntil = Date.now() + 800;
  resumeAt = h.pos; currentUrl = url; audio.src = url; audio.load();
  if (url !== h.url) freeUrl(h.url);
  startWithFadeIn();
}
const pressAgain = () => fixStuckPlayback('Play was pressed again: loaded the song again');
async function resumePressed() {
  startWhenOpened = 0;
  if (stuckStart()) { pressAgain(); return; }
""")
R("""? await fadeInCopy(h.url, h.pos, S().fadeIn) : h.url;
    if (held !== h) { if (url !== h.url) URL.revokeObjectURL(url); return; }
    held = null; audio.loop = false;
    ourPauseUntil = Date.now() + 800;
    resumeAt = h.pos; currentUrl = url; audio.src = url; audio.load();
    if (url !== h.url) freeUrl(h.url);
    startWithFadeIn();
    return;
""", """? await fadeInSoon(h.url, h.pos) : h.url;
    if (held !== h) { if (url !== h.url) URL.revokeObjectURL(url); return; }
    leaveHold(url); watchStart();
    return;
""")
R("    const url = await fadeInCopy(old, pos, S().fadeIn);\n", "    const url = await fadeInSoon(old, pos);\n")
R("""  if (!audio.paused) return;
  startWithFadeIn();
}
""", """  if (!audio.paused) return;
  startWithFadeIn(); watchStart();
}
// The fade-in is a nicety: if the phone is slow to read the song, Play doesn't wait for it.
async function fadeInSoon(url, pos) {
  let late = false; const p = fadeInCopy(url, pos, S().fadeIn);
  const u = await Promise.race([p, wait(1000).then(() => { late = true; return url; })]);
  if (late) p.then(x => { if (x !== url) URL.revokeObjectURL(x); });
  return u;
}
""")
R("  if (held || audio.paused || fadingOut) resumePressed();\n  else pausePressed();\n}\n\n$('play')", "  if (held || audio.paused || fadingOut || stuckStart()) resumePressed();\n  else pausePressed();\n}\n\n$('play')")
R("    else pausePressed();\n  });\n  try { navigator.mediaSession.setActionHandler('seekto'", "    else if (stuckStart()) pressAgain();\n    else pausePressed();\n  });\n  try { navigator.mediaSession.setActionHandler('seekto'")
R("const APP_VERSION = '2027.1.1.1'", "const APP_VERSION = '2027.1.2.1'"); R("const APP_NAME = '1.26.1.16 BETA'", "const APP_NAME = '1.26.1.17 BETA'")
_n18 = {"v": "1.26.1.17 BETA", "name": "Play starts the song", "items": [
 {"t": "Fixed: pressing Play could do nothing.", "d": "If the phone doesn't open the song right away, the app now notices within about 2 seconds and keeps trying in other ways. Before, it could stop after one try."},
 {"t": "Pressing Play again helps.", "d": "If nothing is heard yet, a second press starts the song again. Before, it counted as a pause."},
 {"t": "Taking out an AirPod while paused.", "d": "If that stops the silence that keeps the app awake, the app puts it back, so Play keeps working."},
 {"t": "Playback fixes list.", "d": "It now also says whether the fix worked, and after how many seconds."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n18, ensure_ascii=False) + "]; patchNotes = () => all;")
