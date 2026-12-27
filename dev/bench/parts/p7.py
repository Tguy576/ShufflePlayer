# 1.26.1.6: the saved spot was lost when the finished song was ready before the player had opened the quick-start piece
R("const posNow = () => held ? held.pos : audio.currentTime;", """// Where the song is. While the player is still opening a file, audio.currentTime reads 0:00; until it has really arrived at the
// spot, the answer is the spot it's on its way to. Always use these two to read or change the spot, never audio.currentTime
// alone: anything that swaps the file or saves in that moment would send the song back to the start.
let aimAt = 0;   // asked the player to go here, not there yet
const spot = () => audio.currentTime || resumeAt || aimAt;
function goTo(t) { aimAt = 0; if (audio.readyState < 1) { resumeAt = t; if (swapPending) swapPending.t = t; } else audio.currentTime = t; }
audio.addEventListener('seeked', () => { aimAt = 0; });
const posNow = () => held ? held.pos : spot();""")
R("  ourPauseUntil = Date.now() + 800;\n  currentUrl = url;\n  audio.src = url; playToken++;", "  ourPauseUntil = Date.now() + 800; aimAt = 0;\n  currentUrl = url;\n  audio.src = url; playToken++;")
R("const swapPos = () => swapPending ? swapPending.t : audio.currentTime;", "const swapPos = () => swapPending ? swapPending.t : spot();")
R("  if (resumeAt > 0 && resumeAt < audio.duration - 1) audio.currentTime = resumeAt;\n", "  aimAt = 0; if (resumeAt > 0 && resumeAt < audio.duration - 1) audio.currentTime = aimAt = resumeAt;\n")
R("$('dur').textContent = fmt(audio.duration); setSeek(audio.currentTime, audio.duration);", "$('dur').textContent = fmt(audio.duration); setSeek(spot(), audio.duration);")
R("position = held ? held.pos : (audio.currentTime || resumeAt);", "position = posNow();")
R("  reloadSame(audio.currentTime);", "  reloadSame(spot());")
R("const sid = track.sid, pos = audio.currentTime, started", "const sid = track.sid, pos = spot(), started")
R("function doPause() {\n  const pos = audio.currentTime;", "function doPause() {\n  const pos = spot();")
R("    const pos = audio.currentTime, old = currentUrl;", "    const pos = spot(), old = currentUrl;")
R("    const pos = audio.currentTime;\n    setTimeout(() => { if (audio.paused && !held && document.hidden", "    const pos = spot();\n    setTimeout(() => { if (audio.paused && !held && document.hidden")
R("  if (!seeking) setSeek(audio.currentTime, audio.duration || track?.duration || 100);", "  if (!seeking) setSeek(spot(), audio.duration || track?.duration || 100);")
R("  else if (audio.currentTime - skipStart(track.sid) > S().restartIfPast) { audio.currentTime = skipStart(track.sid); return; }", "  else if (spot() - skipStart(track.sid) > S().restartIfPast) { goTo(skipStart(track.sid)); return; }")
R("if (!f || !f.history.length) { audio.currentTime = skipStart(track.sid); return; }", "if (!f || !f.history.length) { goTo(skipStart(track.sid)); return; }")
R("if (held) held.pos = Number($('seek').value); else audio.currentTime = Number($('seek').value);", "if (held) held.pos = Number($('seek').value); else goTo(Number($('seek').value));")
R("savePosition(); } else audio.currentTime = d.seekTime; });", "savePosition(); } else goTo(d.seekTime); });")
R("  const q = quick;\n  if (!q || q.ready || quickFalling || !track || track.sid !== q.sid || currentUrl !== q.url) return;\n  const t = audio.currentTime;", "  const q = quick;\n  if (!q || q.ready || quickFalling || !track || track.sid !== q.sid || currentUrl !== q.url) return;\n  const t = spot();")
R("pos = track ? (held ? held.pos : audio.currentTime) : 0;", "pos = track ? posNow() : 0;")
R("const t = held ? held.pos : audio.currentTime, r = sourceRanges()", "const t = posNow(), r = sourceRanges()")
R("resumePressed(); } else { audio.currentTime = t; if (audio.paused) togglePlay(); }", "resumePressed(); } else { goTo(t); if (audio.paused) togglePlay(); }")
R("  if (held) held.pos = t; else audio.currentTime = t;\n", "  if (held) held.pos = t; else goTo(t);\n")
ALL("(held ? held.pos : audio.currentTime) - 10", "posNow() - 10", 2); ALL("(held ? held.pos : audio.currentTime) + 10", "posNow() + 10", 2)
R("const pos = held ? held.pos : audio.currentTime;", "const pos = posNow();")
R("at = wasPlaying ? audio.currentTime : 0", "at = wasPlaying ? posNow() : 0")
R("const APP_VERSION = '2026.12.26.1'", "const APP_VERSION = '2026.12.26.2'"); R("const APP_NAME = '1.26.1.5 BETA'", "const APP_NAME = '1.26.1.6 BETA'")
_n7 = {"v": "1.26.1.6 BETA", "name": "Your spot stays when you reopen the app", "items": [{"t": "Fixed: reopening the app in the middle of a song showed your spot for a moment, then went back to the beginning.", "d": "This came with 1.26.1.5. When the app opens, it first gets a short piece of the song ready at your spot, then swaps in the finished song. The finished song had become so quick to make that it could be swapped in before the phone had opened the first piece. The app then read 0:00 as your spot. Now it holds on to your spot until the player has really arrived there. The same goes for pressing play or pause, dragging the slider and the 10-second buttons right after opening."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n7, ensure_ascii=False) + "]; patchNotes = () => all;")
R("previewSrc.start(0, Math.min(audio.currentTime, previewBuf", "previewSrc.start(0, Math.min(spot(), previewBuf")
R("L.src.start(0, Math.min(audio.currentTime, L.buf", "L.src.start(0, Math.min(spot(), L.buf")
