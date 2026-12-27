# 1.26.1.10: ⚠️ box: the buttons on top and the mini player stay usable; A–B session: Reset, and "Stop at B" in the editor

# ---- ⚠️: the see-through layer only covers the song list and what's below and beside the mini player
R("  #looseTip { position: fixed; inset: 0; z-index: 9000; display: none; -webkit-tap-highlight-color: transparent; }", "  #looseTip { position: fixed; inset: 0; z-index: 9000; display: none; pointer-events: none; }\n  #looseTip i { position: absolute; inset: 0; pointer-events: auto; -webkit-tap-highlight-color: transparent; }")
R('<div id="looseTip"><span', '<div id="looseTip"><i></i><span')
CUT("// ⚠️: a little box next to it.", "function rowMenu(e) {", """// ⚠️: a little box next to it. While it's open, a see-through layer covers the song list and everything below and beside the mini
// player, so a tap there closes the box and does nothing else. The buttons above the list and the mini player work as always (and close it too).
function looseTap(e) {
  if (selecting) return;   // choosing songs: a tap on ⚠️ ticks the song, like anywhere else on the row
  e.stopPropagation();
  const r = this.getBoundingClientRect(), tip = $('looseTip'), [layer, box] = tip.children, W = innerWidth, H = innerHeight;
  const top = Math.max(0, this.closest('#songList, #searchResults').getBoundingClientRect().top), m = $('mini').getBoundingClientRect();
  const hole = m.height ? `, ${m.left}px ${m.top}px, ${m.left}px ${m.bottom}px, ${m.right}px ${m.bottom}px, ${m.right}px ${m.top}px, ${m.left}px ${m.top}px, 0 ${top}px` : '';
  layer.style.clipPath = `polygon(evenodd, 0 ${top}px, ${W}px ${top}px, ${W}px ${H}px, 0 ${H}px, 0 ${top}px${hole})`;
  box.style.left = r.right + 9 + 'px'; box.style.top = r.top + r.height / 2 + 'px'; tip.classList.add('on');
}
const looseHide = () => $('looseTip').classList.remove('on');
$('looseTip').firstElementChild.onclick = e => { e.stopPropagation(); looseHide(); };
document.addEventListener('pointerdown', e => { if (!$('looseTip').contains(e.target)) looseHide(); }, true);
window.addEventListener('scroll', looseHide, {passive: true}); window.addEventListener('resize', looseHide);   // the row moved away from under the box
""")

# ---- Reset: straight back to A
R("""    <button class="chip sessbtn" id="lpSpeed" aria-label="Speed">1x</button>\n""", """    <button class="chip sessbtn" id="lpSpeed" aria-label="Speed">1x</button>
    <button class="chip sessbtn" id="lpReset" aria-label="Back to A">↺ Reset</button>\n""")
R("$('lpEnd').onclick = () => { haptic(); endSession(); };", """$('lpReset').onclick = () => {   // back to A (or the song's start when it has no spots). Playing goes on playing, paused stays paused.
  if (!LP || !track) return; haptic();
  const to = loopFrom(track.sid); if (held) held.pos = to; else goTo(to);
  setSeek(to, Number($('seek').max) || track.duration || 100); savePosition(); npLyrUser = 0; npLyrTick(true);
};
$('lpEnd').onclick = () => { haptic(); endSession(); };""")

# ---- "Stop at B": the third thing kept with a song's two spots
R("b: p[1] === null ? Infinity : at(p[1])};", "b: p[1] === null ? Infinity : at(p[1]), stop: !!p[2]};")
R("{speed, spots: {song: [a, b]}}; b null = the end of the song", "{speed, spots: {song: [a, b, stop]}}; b null = the end of the song; stop = plays once and stops at B")
R("return !!R && R.a === piece.ra && R.b === piece.rb;", "return !!R && R.a === piece.ra && R.b === piece.rb && R.stop === piece.stop;")
R("whole: true, ra: R.a, rb: R.b, from: a, to: b, reps: Math.max(1, Math.floor(300 / P))}", "whole: true, stop: R.stop, ra: R.a, rb: R.b, from: a, to: b, reps: R.stop ? 1 : Math.max(1, Math.floor(300 / P))}")
R("(w.whole ? p.ra === w.ra && p.rb === w.rb :", "(w.whole ? p.ra === w.ra && p.rb === w.rb && p.stop === w.stop :")
R("return piece.from + (n % pieceLen(piece)) * piece.f;", "const L = pieceLen(piece); return piece.from + (piece.reps > 1 ? n % L : Math.min(n, L)) * piece.f;")
R("""    else goTo(R.a);
    return true;
  }
  if (rem < 0.7""", """    else if (R.stop) { if (!audio.paused) loopStop(R); }
    else goTo(R.a);
    return true;
  }
  if (rem < 0.7""")
R("  goTo(R.a); playNow(); return true;\n}", """  if (R.stop) { loopStop(R); return true; }
  goTo(R.a); playNow(); return true;
}
function loopStop(R) {   // "Stop at B": pauses right there, without the fade (that would run past B). Play then starts at A again.
  const d = track.duration && !(audio.duration > 0) ? track.duration : audio.duration || track.duration || R.b;
  wantPlay = false; userPausedAt = Date.now(); doPause();
  if (held) held.pos = Math.max(R.a, Math.min(R.b, d - 0.05));
  setSeek(Math.min(posNow(), R.b), Number(seekEl.max) || d);
  savePosition();
}
function loopAgain() {   // Play pressed while standing at B
  const R = loopNow(); if (!R || !R.stop) return;
  const b = Math.min(R.b, (held ? Number(seekEl.max) : audio.duration) || Infinity);
  if (posNow() >= b - Math.min(0.1, (b - R.a) / 3)) { if (held) held.pos = R.a; else goTo(R.a); }
}""")
R("  if (held) {\n    const h = held;\n    const url = (IS_SAFARI", "  loopAgain();\n  if (held) {\n    const h = held;\n    const url = (IS_SAFARI")
R("if (R) { n.loop = true; n.loopStart = a; n.loopEnd = b; }", "if (R) { n.loop = !R.stop; n.loopStart = a; n.loopEnd = b; }")
R("function startSession(sid, a, b) {", "function startSession(sid, a, b, stop = false) {")
R("LP.spots[sid] = [a, b]; saveLP();", "LP.spots[sid] = [a, b, stop]; saveLP();")
R("ceClose(); haptic(); startSession(sid, a, b); return;", "const stop = ce.stop; ceClose(); haptic(); startSession(sid, a, b, stop); return;")
R("""    <div class="ce-newlen" id="ceNew"></div>\n""", """    <div class="ce-newlen" id="ceNew"></div>
    <div class="seg ce-end" id="ceEnd"><button data-m="loop">Repeat</button><button data-m="stop">Stop at B</button></div>\n""")
R("  #cutEd.loop #ceSkip, #cutEd.loop #ceTele { display: none; }", """  #cutEd.loop #ceSkip, #cutEd.loop #ceTele { display: none; }
  .ce-end { display: none; background: #2a2a2e; } #cutEd.loop .ce-end { display: flex; }
  .ce-end button { padding: 8px 14px; color: #b3b3b3; } .ce-end button.on { background: #55555c; color: #fff; }""")
R("    ce.t = p ? p[0] : here ?", "    ce.stop = !!(p && p[2]);\n    ce.t = p ? p[0] : here ?")
R("    $('ceSelRow').classList.toggle('off', !sel);\n    $('ceSelLbl').textContent = sel ? `Spot", "    for (const b of $('ceEnd').children) { const on = (b.dataset.m === 'stop') === ce.stop; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }\n    $('ceSelRow').classList.toggle('off', !sel);\n    $('ceSelLbl').textContent = sel ? `Spot")
R("$('ceUndo').onclick = () => {", "$('ceEnd').onclick = e => { const b = e.target.closest('button'); if (!b || !ce.peaks) return; const v = b.dataset.m === 'stop'; if (v !== ce.stop) { ce.stop = v; ce.dirty = true; } haptic(); ceShow(); };\n$('ceUndo').onclick = () => {")
R("const APP_VERSION = '2026.12.27.2'", "const APP_VERSION = '2026.12.27.3'"); R("const APP_NAME = '1.26.1.9 BETA'", "const APP_NAME = '1.26.1.10 BETA'")
_n11 = {"v": "1.26.1.10 BETA", "name": "A–B Reset and Stop at B, white song sliders", "items": [
 {"t": "A–B: a Reset button next to the speed goes straight back to A.", "d": "Playing goes on playing, and paused stays paused."},
 {"t": "A–B editor: choose Repeat or Stop at B.", "d": "With \"Stop at B\" the part plays once and stops. Press play to hear it again from A. Every song remembers its own choice during the session."},
 {"t": "The ⋯ menu opens up to the middle of the screen.", "d": "It was a quarter, so more of it fits without scrolling."},
 {"t": "⚠️ box: the buttons at the top and the mini player work while it's open.", "d": "They do what they always do, and the box closes. A tap on the song list or below the mini player still only closes the box."},
 {"t": "Lyrics and advanced equalizer: the song slider shows the played part in white.", "d": "Like Now Playing already did."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n11, ensure_ascii=False) + "]; patchNotes = () => all;")

R("  .ly-seek { width: 100%;", "  .ly-seek { --text: #fff; width: 100%;")   # (the lyrics screen is dark in the light theme too: the knob was black there)
# ---- the played part of the song is white on every song slider (Now Playing and the mini player had it; lyrics and the advanced equalizer didn't)
R("let lySeeking = false;\n", "const fillBar = el => el.style.setProperty('--p', Math.min(100, el.value / (Number(el.max) || 1) * 100).toFixed(2) + '%');   // the white line up to the knob\nlet lySeeking = false;\n")
R("lySeeking = true; $('lyNow')", "lySeeking = true; fillBar($('lySeek')); $('lyNow')")
R("$('lySeek').value = Math.min(dur || 0, pos); }", "$('lySeek').value = Math.min(dur || 0, pos); fillBar($('lySeek')); }")
R("advSeeking = true; $('advNow')", "advSeeking = true; fillBar($('advSeek')); $('advNow')")
R("$('advSeek').value = Math.min(dur || 0, pos); $('advNow')", "$('advSeek').value = Math.min(dur || 0, pos); fillBar($('advSeek')); $('advNow')")

# ---- the ⋯ menu: up to the middle of the screen (was a quarter)
R("small panel where the mini player is (a quarter of the screen tall)", "panel from the bottom up to the middle of the screen")
R("    height: 25vh; min-height: 180px; border-radius: 8px;", "    height: calc(50vh - 8px - env(safe-area-inset-bottom)); max-height: calc(100vh - 16px - env(safe-area-inset-top) - env(safe-area-inset-bottom) - var(--kb, 0px)); border-radius: 8px;")
