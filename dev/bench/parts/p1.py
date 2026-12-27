# ---------- 1. saved data, look-ups, sorting ----------
R("""let st = readLS('sp-state');
let cached = new Set(readLS('sp-cached') || []);   // ids of songs saved on this phone
""", """let st = readLS('sp-state');
// Your spot in the song is saved every couple of seconds in a tiny note of its own (see savePosition). It's newer than sp-state: use it.
{ const p = readLS('sp-pos'), f = p && st && st.folders && st.folders[p.f];
  if (f && f.current === p.s && p.t >= (st.updated || 0)) {
    f.position = p.p; if (p.l) st.listenSec = p.l;
    if (p.d && p.d[1]) (st.daySec ||= {})[p.d[0]] = p.d[1];
  } }
let cached = new Set(readLS('sp-cached') || []);   // ids of songs saved on this phone
""")
R("""function writeLS(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {} }
""", """function writeLS(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); return true; } catch (e) { return false; } }
// WHY: turning everything the app remembers into text and writing it to the phone's storage takes many milliseconds with a big
// library, and one tap used to do it several times over before the screen could change. Now a change is noted and written once, a
// quarter of a second later. In the background, and when the app is left or closed, it's written straight away.
const DUE = new Map(); let dueTimer = 0;
function saveSoon(key, get) {
  if (!DUE.size) { if (document.hidden) queueMicrotask(flushSaves); else dueTimer = setTimeout(flushSaves, 250); }
  DUE.set(key, get);
}
function flushSaves() {
  clearTimeout(dueTimer); if (!DUE.size) return;
  const due = [...DUE]; DUE.clear();
  for (const [k, get] of due) if (!writeLS(k, get()) && k === 'sp-library') libStamp = null;   // not saved (storage full): ask the PC for all of it next time
}
document.addEventListener('visibilitychange', () => { if (document.hidden) flushSaves(); });
""")
R("""function saveState() { st.updated = Date.now(); writeLS('sp-state', st); }
""", """function saveState() { st.updated = Date.now(); saveSoon('sp-state', () => st); }
const saveCached = () => saveSoon('sp-cached', () => [...cached]);
let libStamp = readLS('sp-lib-stamp');   // the PC's mark for the library we have, so it can answer "nothing changed"
function saveLib(stamp) { libStamp = stamp || null; saveSoon('sp-library', () => lib); saveSoon('sp-lib-stamp', () => libStamp); }
""")
R("""const byName = (a, b) => dispName(a).localeCompare(dispName(b), undefined, {numeric: true, sensitivity: 'base'});
""", """const COLL = new Intl.Collator(undefined, {numeric: true, sensitivity: 'base'});   // the same order as before, set up once instead of for every comparison
const byName = (a, b) => COLL.compare(dispName(a), dispName(b));
// Every shown name gets a number for its place in the A–Z order (equal names share one), so sorting compares numbers, not text.
let rankOf = new Map(), rankList = [];
function rankAll(extra) {
  const names = new Set(extra); for (const f of lib.folders) for (const s of f.songs) names.add(dispName(s));
  rankList = [...names].sort(COLL.compare); rankOf = new Map();
  let r = 0; rankList.forEach((n, i) => { if (i && COLL.compare(rankList[i - 1], n) !== 0) r++; rankOf.set(n, r); });
}
function rankOne(name) {   // a new or changed name: slipped in between its neighbours
  let a = 0, b = rankList.length;
  while (a < b) { const m = (a + b) >> 1; if (COLL.compare(rankList[m], name) < 0) a = m + 1; else b = m; }
  const next = a < rankList.length ? rankOf.get(rankList[a]) : null, prev = a ? rankOf.get(rankList[a - 1]) : null;
  let r;
  if (next !== null && COLL.compare(rankList[a], name) === 0) r = next;
  else { r = prev === null ? (next === null ? 0 : next - 1) : next === null ? prev + 1 : (prev + next) / 2; if (r === prev || r === next) return false; }
  rankList.splice(a, 0, name); rankOf.set(name, r); return true;
}
function nameRanks(songs) {
  const n = songs.length, out = new Float64Array(n);
  for (let tries = 0; tries < 3; tries++) {
    const miss = new Set();
    for (let i = 0; i < n; i++) { const d = dispName(songs[i]), r = rankOf.get(d); if (r === undefined) miss.add(d); else out[i] = r; }
    if (!miss.size) break;
    if (miss.size > 40) { rankAll(miss); continue; }
    for (const d of miss) if (!rankOne(d)) { rankAll(miss); break; }
  }
  return out;
}
// songs sorted by key (a number per song), then by name; without a key: by name
function sortSongs(songs, key, za) {
  const n = songs.length, r = nameRanks(songs), k = key ? Float64Array.from(songs, key) : null, ix = new Uint32Array(n);
  for (let i = 0; i < n; i++) ix[i] = i;
  ix.sort(k ? (a, b) => k[a] - k[b] || r[a] - r[b] || a - b : za ? (a, b) => r[b] - r[a] || a - b : (a, b) => r[a] - r[b] || a - b);
  const out = new Array(n); for (let i = 0; i < n; i++) out[i] = songs[ix[i]];
  return {out, r, k};
}
const sortedByName = songs => sortSongs(songs).out;
""")
R("""const foldersWith = sid => lib.folders.filter(f => !isAll(f) && f.songs.some(s => s.id === sid));
""", """// Look-up tables, made once per library instead of searching every folder's list again and again.
const SONG_MAPS_OF = new WeakMap();   // a folder's song list -> {n, map: song id -> song}
function songMap(folder) {
  const a = folder.songs; let x = SONG_MAPS_OF.get(a);
  if (!x || x.n !== a.length) { const map = new Map(); for (const s of a) if (!map.has(s.id)) map.set(s.id, s); SONG_MAPS_OF.set(a, x = {n: a.length, map}); }
  return x.map;
}
let IX = null;   // the whole library: every song once, and the folders each one is in
function libIx() {
  const F = lib.folders;
  if (IX && IX.F === F && IX.at.length === F.length && F.every((f, i) => IX.at[i] === f.songs && IX.len[i] === f.songs.length)) return IX;
  const uniq = new Map(), inF = new Map();
  for (const f of F) { const all = isAll(f); for (const s of f.songs) {
    if (!uniq.has(s.id)) uniq.set(s.id, s);
    if (!all) { const l = inF.get(s.id); if (!l) inF.set(s.id, [f]); else if (l[l.length - 1] !== f) l.push(f); }
  } }
  return IX = {F, at: F.map(f => f.songs), len: F.map(f => f.songs.length), uniq, inF};
}
const foldersWith = sid => libIx().inF.get(sid) || [];
""")
R("""const songIn = (folder, sid) => folder && folder.songs.find(s => s.id === sid);
""", """const songIn = (folder, sid) => folder && songMap(folder).get(sid);
""")
R("""const songById = sid => { for (const f of lib.folders) { const s = songIn(f, sid); if (s) return s; } return null; };""",
  """const songById = sid => libIx().uniq.get(sid) || null;""")
ALL("writeLS('sp-cached', [...cached])", "saveCached()", 7)
R("cached = new Set(); writeLS('sp-cached', []);", "cached = new Set(); saveCached();")
R("""writeLS('sp-levels', levelCache); }
  }
  if (revs)""", """saveSoon('sp-levels', () => levelCache); }
  }
  if (revs)""")
R("""    writeLS('sp-levels', levelCache);
  }
  levelOf[sid] = change;""", """    saveSoon('sp-levels', () => levelCache);
  }
  levelOf[sid] = change;""")
R("const saveLyrics = () => writeLS('sp-lyrics', lyrics);", "const saveLyrics = () => saveSoon('sp-lyrics', () => lyrics);")

# folder changes keep the look-ups right
R("""  if (f && !f.songs.some(x => x.id === song.id)) {
    f.songs.push({...song}); f.count""", """  if (f && !songMap(f).has(song.id)) {
    const s = {...song}, x = SONG_MAPS_OF.get(f.songs); f.songs.push(s); x.map.set(s.id, s); x.n++; IX = null; f.count""")
R("""  if (i >= 0) { const [x] = f.songs.splice(i, 1); f.count""", """  if (i >= 0) { const [x] = f.songs.splice(i, 1); SONG_MAPS_OF.delete(f.songs); IX = null; f.count""")
R("""  const i = f ? f.songs.findIndex(x => x.id === sid) : -1;
""", """  const i = f && songMap(f).has(sid) ? f.songs.findIndex(x => x.id === sid) : -1;
""")

# ---------- 2. shuffle ----------
R("""    let deck = (f.deck || []).filter(id => id in f.weights && ids.includes(id));
    if (!deck.length) deck = ids.filter(id => id !== f.current);
    if (!deck.length) deck = ids;
    ids.forEach(id => out[id] = deck.includes(id) ? 100 / deck.length : 0); return out;""",
"""    const can = new Set(ids);
    let deck = (f.deck || []).filter(id => id in f.weights && can.has(id));
    if (!deck.length) deck = ids.filter(id => id !== f.current);
    if (!deck.length) deck = ids;
    const each = 100 / deck.length; for (const id of deck) out[id] = each;   // (the rest are already 0)
    return out;""")
R("""  const k = S().strictness, base = {};
  for (const id of ids) base[id] = mode === 'random' ? (id === f.current && ids.length > 1 ? 0 : 1) : (f.weights[id] > 0 ? Math.pow(f.weights[id], k) : 0);
  for (const id of ids) if (isFav(id)) base[id] *= S().favBoost || 1;   // ★ starred songs come up more often
  // Permanent chances first; everything else shares what's left.
  const pins = f.pins || {}, pinned = ids.filter(id => pins[id] > 0), free = ids.filter(id => !(pins[id] > 0));
  const pinSum = Math.min(100, pinned.reduce((a, id) => a + pins[id], 0));
  if (free.length) {
    const tot = free.reduce((a, id) => a + base[id], 0), share = 100 - pinSum;
    free.forEach(id => out[id] = tot > 0 ? base[id] / tot * share : share / free.length);
""", """  const k = S().strictness, favs = st.favs || {}, boost = S().favBoost || 1, W = f.weights;
  // Permanent chances first; everything else shares what's left.
  const pins = f.pins || {}, pinned = [], free = [];
  for (const id of ids) (pins[id] > 0 ? pinned : free).push(id);
  const pinSum = Math.min(100, pinned.reduce((a, id) => a + pins[id], 0));
  if (free.length) {
    const n = free.length, base = new Float64Array(n), share = 100 - pinSum; let tot = 0;
    for (let i = 0; i < n; i++) {
      const id = free[i], w = W[id];
      let b = mode === 'random' ? (id === f.current && ids.length > 1 ? 0 : 1) : w > 0 ? (k === 1 ? w : Math.pow(w, k)) : 0;
      if (favs[id]) b *= boost;   // ★ starred songs come up more often
      tot += base[i] = b;
    }
    for (let i = 0; i < n; i++) out[free[i]] = tot > 0 ? base[i] / tot * share : share / n;
""")
R("""function pickNext(f, modeOverride) {
  const probs""", """function pickNext(f, modeOverride) {
  const m = modeOverride || modeOf(f);
  // Repeat and In order: there's only one candidate, so no need to work out every song's chance.
  if (m === 'order' || m === 'repeat') { const all = Object.keys(f.weights);
    if (all.length) { const n = m === 'repeat' ? (f.current || nextInOrder(f)) : nextInOrder(f);
      if (n && n in f.weights && (!excludedNow(n) || all.every(excludedNow)) && (m === 'repeat' || n !== f.current || all.length === 1) && (online || !wantDownloads() || cached.has(n))) return n; } }
  const probs""")
