// Runs inside the page, identical for both versions. Returns {ms: {case: ms per run}, out: {check: value}}
const BUDGET = 350, ms = {}, n_ = {}, out = {};
const flushL = () => document.body.offsetHeight;                     // the layout the screen change causes is part of its cost
const NEW = typeof flushSaves === 'function';
const settle = () => { if (NEW) flushSaves(); };                      // deferred saving never leaks into the next case
async function T(name, fn, prep) {
  let t = 0, n = 0; if (prep) prep(-1); fn(-1); flushL(); settle();   // one warm-up
  while (n < 3 || (t < BUDGET && n < 400)) { if (prep) { prep(n); flushL(); } const a = performance.now(); fn(n); flushL(); t += performance.now() - a; n++; settle(); if (n % 10 === 0) await 0; }
  ms[name] = t / n; n_[name] = n;
}
// very quick ones: many calls per measurement (the clock only shows whole ms)
async function Q(name, fn) { let k = 1, t = 0; for (;;) { const a = performance.now(); for (let i = 0; i < k; i++) fn(i); t = performance.now() - a; settle(); if (t > 60 || k > 3e6) break; k *= t < 3 ? 8 : 3; } ms[name] = t / k; n_[name] = k; }
for (let i = 0; i < 300 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100));
// the same made-up history in both versions
let seed = 12345; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const all = lib.folders.find(f => f.all), ids = all.songs.map(s => s.id).sort();
st.favs = {}; st.banned ||= {}; ids.forEach((id, i) => { if (i % 17 === 0) st.favs[id] = 1; });
for (const f of [...lib.folders].sort((a, b) => a.id < b.id ? -1 : 1)) { const x = st.folders[f.id]; x.plays = {}; x.last = {}; x.history = []; x.current = null;
  for (const id of f.songs.map(s => s.id).sort()) { x.weights[id] = 1 + Math.floor(rnd() * 60); if (rnd() < .6) { x.plays[id] = Math.floor(rnd() * 40); x.last[id] = 1.7e12 + Math.floor(rnd() * 1e9); } } }
backup = () => {}; backupSoon = () => {}; pingPc = () => {}; sync = async () => {};
const A = all.id, FA = st.folders[A], big = lib.folders.filter(f => !f.all).sort((a, b) => b.count - a.count || (a.id < b.id ? -1 : 1))[0].id;
const showLibraryAgain = () => { openFolderId = null; $('backBtn') ? 0 : 0; $('folderView').classList.remove('on'); $('libView').classList.add('on'); showLibrary(); };
for (const e of document.querySelectorAll('.overlay.on,.on.layer')) e.classList.remove('on');
const names = sel => [...document.querySelectorAll(sel)].map(e => e.textContent);
const bump = i => { FA.weights[ids[(i + 1) * 7 % ids.length]] += 1; };   // "a song was played since": saved results don't count as still right by accident

// ---- 1. simple screens and menus
showLibrary(); const libHtml = names('.folder .fname');
await T('Library screen: refresh', () => showLibrary());
await T('Open All Songs (2,003 songs)', i => showFolder(A), i => { openFolderId = null; bump(i); });
if (NEW) { const L_ = songRows; await T('(new only) next frame: the rows just off the screen', () => L_.look(), i => { openFolderId = null; showFolder(A); cancelAnimationFrame(L_.raf); }); }
await T('Open a 300-song folder', i => showFolder(big), i => { openFolderId = null; });
showFolder(A);
await T('Refresh the open folder (after any change)', () => refreshViews(), bump);
const fs = $('songSearch');
if (fs) { const q = ['n', 'ne', 'neon', '']; await T('Search in a folder: one letter typed', i => { fs.value = q[(i + 1) % 4]; fs.dispatchEvent(new Event('input')); }); fs.value = ''; fs.dispatchEvent(new Event('input')); }
FA.sort = 'chanceHigh'; await T('Open All Songs sorted by chance', i => showFolder(A), i => { bump(i); }); FA.sort = 'az';
showLibraryAgain(); await T('Open a song\'s ⋯ menu', i => openSongMenu(A, ids[(i + 1) % ids.length]), () => closeSongMenu()); closeSongMenu();
await T('Close / open check of all pop-ups (every tap)', () => syncLayerLock());
await T('Open Settings', () => fillSettings());
{ const s = $('setSearch'), q = ['s', 'so', 'sound', '']; $('settings').classList.add('on'); s.dispatchEvent(new Event('focus'));
  await T('Search in Settings: one letter typed', i => { s.value = q[(i + 1) % 4]; s.dispatchEvent(new Event('input')); }); s.value = ''; filterSettings(); $('settings').classList.remove('on'); }
{ const s = $('libSearch'), q = ['n', 'ne', 'neon', 'neon g']; const was = searchMode; searchMode = 'songs';
  await T('Songs view on the main menu: open', i => { s.value = ''; runSearch(); }, i => { $('searchResults').innerHTML = ''; bump(i); });
  await T('Songs view: one letter typed', i => { s.value = q[(i + 1) % 4]; runSearch(); }); searchMode = was; s.value = ''; runSearch(); }
adminFolder = A; $('admin').classList.add('on');
await T('Open Admin (2,003 songs)', () => renderAdmin());
{ const s = $('adminSearch'); if (s) { s.value = 'neon'; await T('Search in Admin: one letter typed', () => renderAdmin()); s.value = ''; } }
$('admin').classList.remove('on');
await T('Status line (every sync, download and tap)', () => renderStatus());
await T('Mark a song as favourite (whole tap)', i => { toggleMap(st.favs, ids[5], !st.favs[ids[5]]); afterSongFlags(); });
showFolder(A);
await T('Mark a song as favourite (folder open)', i => { toggleMap(st.favs, ids[5], !st.favs[ids[5]]); afterSongFlags(); });
showLibraryAgain();
// ---- 2. look-ups and saving
{ const mids = ids.filter((_, i) => i % 31 === 0); let i = 0;
  await Q('Find a song by its id', () => songById(mids[i++ % mids.length]));
  await Q('Which folders is a song in', () => foldersWith(mids[i++ % mids.length])); }
await Q('Sort 2,003 songs A–Z (nothing changed)', () => songsSorted(all));
await Q('Save your spot in the song (every 2 s while playing)', () => { track = {fid: A, sid: ids[3]}; FA.current = ids[3]; savePosition(true); });
await T('Save everything (one change)', () => { saveState(); });
{ const a = performance.now(); for (let k = 0; k < 10; k++) { saveState(); settle(); } ms['Save everything: the write itself'] = (performance.now() - a) / 10; }
track = null; FA.current = ids[3];
const sh = S().showChances; S().showChances = true; document.body.classList.add('chances');
await T('Open All Songs with chances shown', i => showFolder(A), i => { openFolderId = null; bump(i); });
await T('Song change with chances shown (folder open)', () => refreshChances(), bump);
S().showChances = sh; document.body.classList.toggle('chances', !!sh); showLibraryAgain();
// ---- 3. shuffle
await Q('Chances of all 2,003 songs', () => chances(FA, 'smart'));
await Q('Pick the next song (smart shuffle)', () => pickNext(FA, 'smart'));
await Q('Pick the next song (in order)', () => pickNext(FA, 'order'));
FA.deck = ids.slice(0, 1500); await Q('Pick the next song (every song once)', () => pickNext(FA, 'deck'));
await T('Work out and show the chances again (every song change)', () => refreshChances());
// ---- outputs that must be the same in both versions
ids.forEach((id, i) => FA.weights[id] = 1 + i * 37 % 61);   // (the loops above ran a different number of times)
out.libOrder = libHtml.join('|'); FA.deck = ids.slice(0, 1500); out.modes = {};
for (const m of ['smart', 'random', 'deck', 'order', 'repeat']) { const c = chances(FA, m); out.modes[m] = ids.map(id => +(c[id] || 0).toFixed(9)).join(','); }
const F2 = st.folders[big]; F2.pins = {[lib.folders.find(f => f.id === big).songs.map(s => s.id).sort()[2]]: 25}; { const c = chances(F2, 'smart'); out.pins = Object.keys(c).sort().map(k => +c[k].toFixed(9)).join(','); }
out.sorts = {}; FA.order = [...ids].reverse().slice(0, 900);
const byIdFirst = {id: 'x', all: false, count: 0}; for (const s of ['az', 'za', 'short', 'long', 'newest', 'oldest', 'most', 'least', 'recent', 'custom', 'chanceHigh', 'chanceLow']) { FA.sort = s; out.sorts[s] = songsSorted(all).map(x => x.id).join(','); } FA.sort = 'az';
out.lookups = ids.map(id => (songById(id) || {}).file + ':' + foldersWith(id).map(f => f.id)).join('|');
seed = 99; const mr = Math.random; Math.random = rnd; out.picks = Array.from({length: 200}, (_, i) => pickNext(FA, ['smart', 'random', 'deck'][i % 3])).join(','); out.inOrder = nextInOrder(FA); Math.random = mr;
return {ms, n: n_, out, ua: navigator.userAgent.slice(0, 60)};
