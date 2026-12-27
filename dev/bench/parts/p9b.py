# 1.26.1.9: ⚠️ is a button: a little box says what it means, and the next tap anywhere only closes that box
R("  .song.banned .t {", """  /* its tap area is the whole height of the row, and reaches over the row's number, but hardly over the name */
  .song .loose { position: relative; flex: none; font-size: 13px; line-height: 1; padding: 0; margin-right: -8px; }
  .song .loose::after { content: ""; position: absolute; inset: -14px -5px -14px -18px; }
  #looseTip { position: fixed; inset: 0; z-index: 9000; display: none; -webkit-tap-highlight-color: transparent; }
  #looseTip.on { display: block; }
  #looseTip span { position: absolute; transform: translateY(-50%); padding: 7px 11px; border-radius: 9px; font-size: 14px; font-weight: 600; white-space: nowrap;
    background: var(--text); color: var(--bg); box-shadow: 0 4px 16px rgba(0,0,0,.45); }
  #looseTip span::before { content: ""; position: absolute; left: -4px; top: 50%; width: 10px; height: 10px; margin-top: -5px; transform: rotate(45deg); border-radius: 2px; background: inherit; }
  .song.banned .t {""")
R("""    if (loose) t.insertAdjacentHTML('afterbegin', '<span class="badge loose" role="img" title="Not in any folder" aria-label="Not in any folder">⚠️</span>');""",
  """    if (loose) { t.insertAdjacentHTML('beforebegin', '<button class="loose" aria-label="Isn\\'t in a folder">⚠️</button>'); t.previousSibling.onclick = looseTap; }""")
R("function rowMenu(e) {", """// ⚠️: a little box next to it. While it's open, a see-through layer covers the screen, so the next tap closes the box and does nothing else.
function looseTap(e) {
  if (selecting) return;   // choosing songs: a tap on ⚠️ ticks the song, like anywhere else on the row
  e.stopPropagation();
  const r = this.getBoundingClientRect(), tip = $('looseTip'), box = tip.firstElementChild;
  box.style.left = r.right + 9 + 'px'; box.style.top = r.top + r.height / 2 + 'px'; tip.classList.add('on');
}
const looseHide = () => $('looseTip').classList.remove('on');
$('looseTip').onclick = e => { e.stopPropagation(); looseHide(); };
window.addEventListener('scroll', looseHide, {passive: true}); window.addEventListener('resize', looseHide);   // the row moved away from under the box
function rowMenu(e) {""")
R('<div id="songMenu" class="overlay">', '<div id="looseTip"><span role="status">isn\'t in folder</span></div>\n\n<div id="songMenu" class="overlay">')
R("const APP_VERSION = '2026.12.27.1'", "const APP_VERSION = '2026.12.27.2'"); R("const APP_NAME = '1.26.1.8 BETA'", "const APP_NAME = '1.26.1.9 BETA'")
_n10 = {"v": "1.26.1.9 BETA", "name": "What the ⚠️ means", "items": [
 {"t": "Tap ⚠️ in front of a song to see what it means.", "d": "A little box says the song isn't in a folder. Tap anywhere to close it; that tap doesn't do anything else."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n10, ensure_ascii=False) + "]; patchNotes = () => all;")
