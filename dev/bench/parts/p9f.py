# 1.26.1.13 BETA: the mini player's tap area can't grow any more.
# It was given a fixed top on the screen (measured), and a bottom that follows the screen. Measured while the keyboard was up, it kept that high top
# whenever the iPhone didn't tell the page that the keyboard went away. Now it hangs from the bottom like the mini player itself, and only the mini
# player's own height is measured: the keyboard doesn't change that.
R("  #miniHit { display: none; position: fixed; left: 0; right: 0; bottom: 0; -webkit-tap-highlight-color: transparent; }",
  "  #miniHit { display: none; position: fixed; left: 0; right: 0; bottom: 0; height: calc(var(--mini-h, 60px) + 24px + env(safe-area-inset-bottom)); -webkit-tap-highlight-color: transparent; }   /* the mini player, the 8 px below it and 16 px above it */")
CUT("  const MINI_EXTRA = 16;", "  $('miniHit').onclick", """  // Only its height is measured, never where it is on the screen: with the keyboard up that would be too high, and stay so (see the style of #miniHit).
  new ResizeObserver(() => { const h = $('mini').offsetHeight; if (h) $('miniHit').style.setProperty('--mini-h', h + 'px'); }).observe($('mini'));
""")
R("const APP_VERSION = '2026.12.27.5\'", "const APP_VERSION = '2026.12.31.1'"); R("const APP_NAME = '1.26.1.12 BETA'", "const APP_NAME = '1.26.1.13 BETA'")
_n14 = {"v": "1.26.1.13 BETA", "name": "The mini player keeps to itself", "items": [
 {"t": "Fixed: tapping far above the mini player could open the big player.", "d": "The mini player has a small invisible edge that also opens it. After typing in a search box, that edge could stay as high as it was above the keyboard, over the buttons and songs."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n14, ensure_ascii=False) + "]; patchNotes = () => all;")
