# 1.26.1.8: the numbers above the equalizer sliders no longer run into each other
R("  .eqval { font-size: 11px;", "  .eqval { font-size: min(11px, 2.95vw);")
R("  .eqpct { font-size: 10px;", "  .eqpct { font-size: min(10px, 2.7vw);")
R("c.querySelector('.eqval').textContent = fmtDb(g);", "c.querySelector('.eqval').textContent = fmtDb(g).replace(' dB', '');   // (a column is too narrow for the unit: it's in the line below the sliders)")
R("c.querySelector('.eqval').textContent = db <= ADV_MIN ? 'Muted' : fmtDb(db);", "c.querySelector('.eqval').textContent = advDbText(db);")
R('<div class="eq-unit">Frequency in Hz, low bass → high treble · tap a number to see what it controls</div>', '<div class="eq-unit">On top: change in dB, and as a volume %<br>Below: frequency in Hz, low bass → high treble · tap one to see what it controls</div>')
R('<div class="eq-unit">Parts of the song · drag down','<div class="eq-unit">On top: change in dB, and as a volume %<br>Parts of the song · drag down')
R('  .adv-cols { grid-template-columns: repeat(8, 1fr); }','  .adv-cols { grid-template-columns: repeat(8, 1fr); min-height: max-content; }   /* small phones: the screen scrolls, instead of the text below landing on the buttons */')
# All Songs and the Songs view: ⚠️ on songs that aren't in any folder (not when there are no folders at all: it would be on every song)
R("const micTag = s =>", "const inNoFolder = (fid, sid) => lib.folders.length > 1 && isAll(folderById(fid)) && !foldersWith(sid).length;\nconst micTag = s =>")
R("  const time = notHere ? '↓' : (s.duration ? fmt(s.duration) : '–:––');\n  const sig = `${fid}|${id}|${i}|${+mic}${+pin}", "  const time = notHere ? '↓' : (s.duration ? fmt(s.duration) : '–:––'), loose = inNoFolder(fid, id);\n  const sig = `${fid}|${id}|${i}|${+loose}${+mic}${+pin}")
R("    if (mic) t.after(MIC.content", "    if (loose) t.insertAdjacentHTML('afterbegin', '<span class=\"badge loose\" role=\"img\" title=\"Not in any folder\" aria-label=\"Not in any folder\">⚠️</span>');\n    if (mic) t.after(MIC.content")
R("const APP_VERSION = '2026.12.26.3'", "const APP_VERSION = '2026.12.27.1'"); R("const APP_NAME = '1.26.1.7 BETA'", "const APP_NAME = '1.26.1.8 BETA'")
_n9 = {"v": "1.26.1.8 BETA", "name": "Songs without a folder", "items": [
 {"t": "New: ⚠️ in front of songs that aren't in any folder.", "d": "You see it in All Songs and in the Songs view on the main menu. It goes away when you add the song to a folder (⋯ → Add to folders)."},
 {"t": "Fixed: the numbers above the equalizer sliders ran into each other.", "d": "They show \"+14.5\" instead of \"+14.5 dB\" now, in the normal and the advanced equalizer. The line under the sliders says what the numbers mean."},
 {"t": "Fixed: in the advanced equalizer on small iPhones, the text at the bottom covered the buttons."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n9, ensure_ascii=False) + "]; patchNotes = () => all;")
