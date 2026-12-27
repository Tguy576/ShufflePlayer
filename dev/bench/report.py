import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
import json,html
B=DEV+'/bench/'
def load(p): return json.load(open(B+p))
def f(x):
    if x==0: return '&lt;0.001'
    return f"{x:,.0f}" if x>=100 else f"{x:.1f}" if x>=10 else f"{x:.2f}" if x>=.1 else f"{x:.4f}"
def row(n,a,b,note=''):
    r=a/b if b else None; x='—' if r is None else ('same' if .95<r<1.05 else f"{r:,.0f}x" if r>=10 else f"{r:.1f}x")
    c='hi' if r and r>=100 else 'mid' if r and r>=10 else ''
    return f"<tr><td>{n}{'<small>'+note+'</small>' if note else ''}</td><td>{f(a)}</td><td>{f(b)}</td><td class='{c}'>{x}</td></tr>"
def table(rows): return "<div class=w><table><tr><th>What</th><th>Before, ms</th><th>After, ms</th><th>Faster</th></tr>"+''.join(rows)+"</table></div>"
def walk(o):
    for k in('ms','t','T','times'):
        if isinstance(o.get(k),dict): return o[k]
    return {k:v for k,v in o.items() if isinstance(v,(int,float))}
u=[walk(load(f'fin-ui-{v}.json')) for v in('base','new')]; a1=[walk(load(f'fin-audio-{v}.json')) for v in('base','new')]; a2=[walk(load(f'fin-audio2-{v}.json')) for v in('base','new')]; an=[walk(load(f'fin-anim-{v}.json')) for v in('base','new')]
def num(x): return x if isinstance(x,(int,float)) else (x.get('ms') or x.get('med') or 0) if isinstance(x,dict) else (x[0] if x else 0)
def auto(p,skip=()):
    rs=[(k,num(p[0][k]),num(p[1][k])) for k in p[0] if k in p[1] and not any(s in k for s in skip)]
    rs.sort(key=lambda r:-(r[1]/(r[2] or 1e-6))); return table([row(html.escape(k),a,b) for k,a,b in rs])
s3=[load(f'final-{v}-3.json')['ms'] for v in('base','new')]; s2=[load(f'final-{v}-2.json')['ms'] for v in('base','new')]
srv="<div class=w><table><tr><th>PC request or step</th><th>300 songs: before → after, ms</th><th></th><th>2,000 songs: before → after, ms</th><th></th></tr>"
for k in sorted(s2[0],key=lambda k:-s2[0][k]/s2[1][k]):
    A,Bn,C,D=s3[0][k],s3[1][k],s2[0][k],s2[1][k]; g=lambda r:f"<td class='{'hi' if r>=100 else 'mid' if r>=10 else ''}'>{r:,.0f}x</td>" if r>=10 else f"<td>{r:.1f}x</td>"
    srv+=f"<tr><td>{html.escape(k)}</td><td>{f(A)} → {f(Bn)}</td>{g(A/Bn)}<td>{f(C)} → {f(D)}</td>{g(C/D)}</tr>"
srv+="</table></div>"
play=table([row('Whole song ready with normal equalizer, after tapping it',2590,791,'typical run'),row('⏮ to a song you just heard: finished version playing',2495,182),row('Repeat song: next round ready',9075,8),row('Play after a pause (with fade-in)',420,193),row('Tap a song: first sound',862,493,'varies a lot between runs: 641–884 before, 386–829 after'),
 row('Open the app, PC asleep',3053,56),row('Open the app, PC switched off',51,76,'both instant; difference is noise'),row('Sync, nothing changed (403 songs)',176,4.8),row('First download of 403 short test songs',3770,678,'PC and app on one machine; over Wi-Fi your connection sets the pace'),row('Take 200 songs out of a folder at once',1589,13.1),row('Add 200 songs to a folder at once',13.3,13.5)])
def T(h,rows): return "<div class=w><table class=m><tr>"+''.join(f"<th>{x}</th>" for x in h)+"</tr>"+''.join("<tr>"+''.join(f"<td>{c}</td>" for c in r)+"</tr>" for r in rows)+"</table></div>"
H=['Methods','Before','After']
m1=T(H,[
('<code>showFolder</code>, <code>songRow</code>, Songs view, Admin, song picker','Built a row for every song (2,003 rows, about 15,200 page elements) each time. Cost grows with library size.','A new <code>RowList</code> builds only rows on and near the screen (43 rows, 319 elements) and leaves blank space for the rest. Unchanged rows are reused. Cost depends on screen size.'),
('<code>songsSorted</code>, <code>sortSongs</code>','Sorted all songs with a language-aware comparison on every tap and every letter typed.','The order is worked out once per change; letter-by-letter comparisons use saved ranks (plain numbers).'),
('<code>songById</code>, <code>songIn</code>, <code>foldersWith</code>','Searched through whole lists.','Direct look-up tables, rebuilt only when the library changes.'),
('<code>refreshChances</code>, <code>chances</code>','Worked out every song\'s chance on every song change, even when hidden.','Only when chances are on screen; the calculation makes fewer temporary objects.'),
('<code>showLibrary</code>, <code>renderStatus</code>, settings text','Rebuilt the main screen and all status text on every sync, download and tap.','Compares first; touches the page only when something differs.'),
('<code>saveState</code>, <code>savePosition</code>','Rewrote everything the app remembers on every change, and every 2 seconds while playing.','Your spot is one small line. Other changes are grouped for ¼ second, and saved at once when the app goes to the background.'),
('Drag to reorder','Moved every row on every finger movement.','Moves only rows whose place changed.')])
m2=T(H,[
('<code>sw.js</code>: opening the app','Asked the PC first and waited up to 3 seconds before using the saved copy.','Opens the saved copy at once and refreshes it in the background. After an update the app checks its saved copy is complete.'),
('<code>sync</code>, <code>getLibrary</code>','Downloaded, saved and redrew the whole library every time.','Sends a fingerprint of its copy. The PC answers with 101 bytes if nothing changed; otherwise each song is sent once, compressed.'),
('Downloads, folder icons, lyrics','One at a time; all icons reloaded on every sync.','3 songs and 5 lyrics at a time; unchanged icons are reused.'),
('<code>deleteSong</code> on many songs','Saved and redrew after each song.','Saves and redraws once at the end.')])
m3=T(H,[
('<code>build_library</code>, <code>/api/library</code>, <code>/api/folders</code>, <code>/api/folder</code>, <code>duplicates</code>','Opened and checked every song file, in every folder, for every request.','One directory listing per folder shows whether anything changed. If not, the finished answer is reused. Files you change in File Explorer are still noticed.'),
('<code>all_songs</code>, <code>is_song</code>, <code>list_songs</code>, <code>folder_id</code>, <code>tidy</code>','Re-read the settings file and checked each file separately.','One pass over the folder; small files are kept until they change.'),
('Song and lyrics requests','Listed the whole music folder to check one name.','Checks just that file.'),
('<code>phone_chances</code>','Searched the shuffle deck list for every song.','Uses a set, so each check is immediate.'),
('The app page itself','571 KB, read from disk every time.','Kept in memory and sent compressed: about 191 KB, although the app grew.')])
m4=T(H,[
('<code>pickNext</code>','In-order mode sorted the whole library to find the next song; the shuffle deck searched lists.','In-order uses the saved order; the deck uses sets. Smart shuffle still has to weigh every song. Picks were identical with the same random numbers.'),
('Finished songs (<code>doneSongs</code>)','⏮ and Repeat processed the song again.','The 3 newest finished songs are kept, at most 130 MB.'),
('<code>fadeInCopy</code>, length check for cut songs','Copied or decoded the entire song to change or check a small part.','Touches only the faded slice; reads the length from the file header.'),
('Seek bar, lyrics, cut editor, timing editor, spectrum','Redrew up to 60 times a second even when nothing moved.','Redraws only when something changed.')])
m5=T(H,[
('<code>advApply</code> (advanced equalizer)','JavaScript, on the thread that also draws the screen: one freeze of about 0.8 seconds per song.','WebAssembly SIMD, split over up to 4 background workers. Longest freeze 13–17 ms.'),
('<code>renderChain</code> (normal equalizer, volume, limiter)','The browser\'s OfflineAudioContext.','The same filters and limiter in WebAssembly, on the workers. A one-time check on the phone compares it with Safari\'s own result and falls back to Safari\'s if they don\'t match.'),
('<code>toWav</code>','JavaScript, sample by sample.','WebAssembly. The files are byte-for-byte identical.'),
('Equalizer curves (each slider step)','Recalculated everything per frequency.','Fixed parts are worked out once.'),
('Live advanced equalizer (AudioWorklet)','JavaScript inside the audio thread: 125 ms of work for 12 seconds of sound.','WebAssembly: 40 ms. Less risk of crackles and less battery use.')])
css="body{font:16px/1.5 -apple-system,system-ui,sans-serif;max-width:860px;margin:0 auto;padding:20px;color:#1c1c1e;background:#fff}h1{font-size:26px}h2{margin-top:36px;font-size:21px}h3{margin-top:24px;font-size:17px}.w{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:7px 9px;border-bottom:1px solid #ddd;vertical-align:top}td:not(:first-child){font-variant-numeric:tabular-nums}.m td{min-width:170px}.hi{color:#0a7a35;font-weight:700}.mid{color:#0b62b8;font-weight:600}small{display:block;color:#666}code{font-size:.9em;overflow-wrap:anywhere}@media(prefers-color-scheme:dark){body{background:#111;color:#eee}th,td{border-color:#333}.hi{color:#4cd07d}.mid{color:#6cb4ff}small{color:#aaa}}"
doc=f"""<!DOCTYPE html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Shuffle Player speed report</title><style>{css}</style>
<h1>Shuffle Player 1.26.1.5 BETA: speed report</h1>
<p>Before is your original 1.26.1.4 BETA. Green means 100x or more, blue means 10x or more.</p>
<p><b>How this was measured.</b> Both versions ran on the same Linux machine with the same made-up library: 2,003 songs for the screens, and a 4-minute stereo MP3 for the audio. The browser was WebKitGTK, which shares its engine with Safari, with an iPhone user agent. <b>Nothing was measured on a real iPhone or on your Windows PC</b>, so expect the ratios to be roughly similar and the milliseconds to differ.</p>
<h2>Pass 1: how it fits together</h2>
<ul><li><b>server.py</b> (Flask, on the PC) keeps the songs in <code>music/All Songs</code>. Folders are small lists of names. It sends the library, songs, lyrics and icons, and stores phone backups.</li>
<li><b>player.html</b> is the whole app. Settings, chances and your spot live in localStorage; songs and icons live in Cache Storage.</li>
<li><b>sw.js</b> keeps a copy of the app so it opens without the PC.</li>
<li><b>Audio:</b> iOS silences Web Audio in the background, so the app decodes the MP3, applies the equalizer, volume and cuts, writes a WAV, and plays that in a normal <code>&lt;audio&gt;</code> element. The next song is prepared ahead of time. The live Web Audio path is only used while an equalizer screen is open.</li>
<li><b>manage.html</b> is only used on the PC. I left it unchanged; it benefits from the faster server.</li></ul>
<h3>Biggest bottlenecks, worst first</h3>
<ol><li>The server re-checked every file for every request: 1.2 seconds at 2,000 songs. In one test this made the original hit its own 8-second limit and show as offline while lyrics were still downloading.</li>
<li>Opening the app waited up to 3 seconds when the PC was asleep.</li><li>Every song had a row on the page, rebuilt on each tap, letter and sync.</li><li>Preparing a song took about 2 seconds, and the advanced equalizer froze the screen for 0.8 seconds.</li><li>⏮ and Repeat did all that work again.</li><li>Everything was saved every 2 seconds during playback.</li><li>Editors and the spectrum redrew constantly.</li></ol>
<h3>The plan, in the order it was done</h3><p>Saving and look-ups → lists and screens → opening and syncing → shuffle and queue → playback → equalizer and audio. The whole project was in the zip, so nothing more needs pasting.</p>
<h2>Pass 2: screens, menus and lists</h2>{m1}<h3>Results</h3>{auto(u,('next frame','Work out and show'))}
<p>"Work out and show the chances again" while chances are hidden went from {f(num(u[0]['Work out and show the chances again (every song change)']))} ms to too little to measure, because it is now skipped.</p>
<h2>Pass 3: opening, syncing and the server</h2>{m2}{m3}<h3>Results on the phone side</h3>{play}<h3>Results on the server</h3>{srv}
<h2>Pass 4: shuffle, queue and playback</h2>{m4}<h3>Results: things that redraw</h3>{auto(an)}
<h2>Pass 5: equalizers and audio</h2>{m5}<h3>Results: each step, for a 4-minute song</h3>{auto(a1,('longest freeze',))}<h3>Results: a whole song, from MP3 to ready</h3>{auto(a2,('longest freeze',))}
<h3>Longest screen freeze during each step</h3>{table([row(html.escape(k.replace(' · longest freeze','')),num(p[0][k]),num(p[1][k])) for p in(a1,a2) for k in p[0] if 'longest freeze' in k and k in p[1]])}
<p>The normal equalizer step alone now blocks the screen for 17 ms instead of 9, because handing the sound to the workers costs one copy. Preparing a whole song with it still improved, from 92 to 18 ms.</p>
<h2>Where 100x was not reached, and why</h2>
<ul><li><b>Preparing a new song: 1.9–3.7x.</b> Decoding the MP3 takes about 350 ms and is done by the browser itself. It can't run in the background workers or be sped up from a web page. It is now over half of the total.</li>
<li><b>Equalizer steps: 7–14x.</b> Every sample still has to be calculated. This is close to what 4 cores and SIMD can give.</li>
<li><b>Smart shuffle, chances, ⋯ menu, Settings: 1.3–1.7x.</b> These already took 1–5 ms, less than one screen frame.</li>
<li><b>Reading a new library for the first time, uploads, backups: 2–6x.</b> Limited by the disk.</li>
<li><b>Writing everything the app remembers: no change.</b> It now happens far less often.</li></ul>
<h2>Does it still sound and behave the same?</h2>
<ul><li>Advanced equalizer: within 0.003 of one 16-bit step. Live version: within 0.007. WAV files, fades and curves: identical.</li>
<li>Normal equalizer: within one 16-bit step at normal levels. With very big boosts, while the limiter works hard, single samples differ by up to 62 steps of 32,767, more than 80 dB below the music.</li>
<li>A session of real taps, scrolling, searching, sorting, selecting and dragging gave the same screen in all 54 checks, four runs in a row.</li>
<li>142 server requests gave the same answers, apart from the version number and the size of the app page.</li>
<li>Offline changes (rename, star, delete, new icon, lyrics) reached the PC identically from both versions.</li>
<li>An app on the old version updated by itself and kept its songs, chances and settings.</li></ul>
<h3>One open question</h3><p>In the Linux test browser, a song sometimes failed to load during playback tests. It happened in most runs of the original. In 9 runs of the new version it happened once, and one more run got stuck and was stopped. The song data itself was fine when I checked it in the original, so it looks like a problem in that browser, but I couldn't confirm that on an iPhone.</p>
<h2>iPhone notes</h2>
<ul><li>The WebAssembly speed needs iOS 16.4 or newer. Older versions use the original audio code.</li><li>iOS may close a web app that uses too much memory. A finished 4-minute song is about 42 MB, which is why only 130 MB is kept.</li><li>iOS can clear a web app's saved data if storage runs low. Adding the app to the Home Screen makes that less likely.</li><li>The app still avoids pausing its own work while the screen is locked, because iOS slows down timers there.</li></ul></html>"""
open(DEV+'/speed-report.html','w',encoding='utf-8').write(doc); print(len(doc))
