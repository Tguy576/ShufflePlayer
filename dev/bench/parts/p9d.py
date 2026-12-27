# 1.26.1.11: going from the regular to the advanced equalizer played the song twice

# Opening the advanced one now stops the regular one's live version first. (It was only hidden, and went on playing.)
R("  renderAdv(); $('advEq').classList.add('on'); advPlayShow(); advLiveStart();", "  $('eq').classList.remove('on'); closeLive();   // only one live version at a time, or the song is heard twice\n  renderAdv(); $('advEq').classList.add('on'); advPlayShow(); advLiveStart();")
# The player itself may only be heard when neither live version is playing
R("function syncPreview() {   // keep", "const unmutePlayer = () => { if (!previewSrc && !advLive.src) audio.muted = false; };\nfunction syncPreview() {   // keep")
R("!$('eq').classList.contains('on') || !eqS().on) {\n    audio.muted = false; return;", "!$('eq').classList.contains('on') || !eqS().on) {\n    unmutePlayer(); return;")
R("  audio.muted = false;\n  previewBuf = null;", "  unmutePlayer();\n  previewBuf = null;")
# A song that finishes loading after its screen was closed is dropped (it unmuted the player under the other equalizer, and stayed in memory)
R("""      if (!track || track.sid !== sid) return;
      previewBuf = {sid, buf};""", """      if (!track || track.sid !== sid || !$('eq').classList.contains('on')) return;
      previewBuf = {sid, buf};""")
R("      L.buf = {sid, buf, level: lv};", "      if (!$('advEq').classList.contains('on')) return;\n      L.buf = {sid, buf, level: lv};")

R("const APP_VERSION = '2026.12.27.3'", "const APP_VERSION = '2026.12.27.4'"); R("const APP_NAME = '1.26.1.10 BETA'", "const APP_NAME = '1.26.1.11 BETA'")
_n12 = {"v": "1.26.1.11 BETA", "name": "Equalizer: no more double song", "items": [
 {"t": "Fixed: going from the regular to the advanced equalizer could play the song twice at the same time.", "d": "The regular equalizer's live version kept playing behind the advanced one. Now it stops first, also when you switch while it's still loading."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n12, ensure_ascii=False) + "]; patchNotes = () => all;")
