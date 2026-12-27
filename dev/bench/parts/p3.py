# ---------- 7. sync ----------
R("""async function sync() {
  if (syncing) return;
  syncing = true; renderStatus();
  try {
    let newLib = await pc('/api/library');
    online = true;
""", """// The library from the PC. Every song comes once (folders just list positions), and with have (the mark of the copy we already
// have) the PC answers "same" in 100 bytes when nothing changed: then this returns null.
async function getLibrary(have) {
  const r = await pc('/api/library?compact=1' + (have ? '&have=' + have : ''));
  if (r.same) { lib.version = r.version; lib.version_name = r.version_name; return null; }
  const {songs, stamp} = r;
  if (Array.isArray(songs)) { for (const f of r.folders) f.songs = f.songs.map(i => songs[i]); delete r.songs; delete r.stamp; }   // (an older server sends the long form)
  Object.defineProperty(r, 'stamp', {value: stamp || null});   // (not saved with the library)
  return r;
}
async function pool(items, n, fn) {   // fn for every item, n at a time; stops at the first error
  let i = 0, stop = false;
  await Promise.all(Array.from({length: Math.min(n, items.length)}, async () => {
    while (!stop && i < items.length) { const x = items[i++]; try { if (await fn(x) === false) stop = true; } catch (e) { stop = true; throw e; } }
  }));
}
let dlChecked = false;   // the songs really in the phone's storage were compared with the library since the app opened
async function sync() {
  if (syncing) return;
  syncing = true; renderStatus();
  try {
    const nothingToSend = st && !pendingAdds.length && !pendingDels.length && !pendingFolders.length && !Object.keys(pendingCovers).length;
    let newLib = await getLibrary(nothingToSend ? libStamp : null);
    online = true;
    if (!newLib) {   // nothing changed on the PC or here since the last sync: nothing to take over, save or redraw
      reconnectSync = false;
      if (typeof showInstallBar === 'function') showInstallBar();
      try { if (await syncCovers()) { await loadCovers(); refreshViews(); } } catch (e) {}
      if (track && (!upNext || !st.folders[upNext.fid] || !(upNext.sid in st.folders[upNext.fid].weights))) prepareNext();
      if (wantDownloads()) { let missing = !dlChecked; if (!missing) for (const id of libIx().uniq.keys()) if (!cached.has(id)) { missing = true; break; } if (missing) await syncDownloads(); }
      else if (CAN_STORE && cached.size) await clearDownloads();
      lastSync = Date.now(); writeLS('sp-lastsync', lastSync);
      backup(); maybeAutoUpdate();
      return;
    }
""")
R("      if (a || b) newLib = await pc('/api/library');", "      if (a || b) newLib = await getLibrary();")
R("lib = newLib; await applyAliases(lib); applyPending(lib); writeLS('sp-library', lib);\n    setTimeout", "lib = newLib; await applyAliases(lib); applyPending(lib); saveLib(newLib.stamp);\n    setTimeout")
R("    try { await syncCovers(); await loadCovers(); } catch (e) {}\n    refreshViews();", "    try { await syncCovers(); await loadCovers(); } catch (e) {}\n    refreshViews();")
ALL("writeLS('sp-library', lib);", "saveLib();", 4)
R("""  // Songs added on the PC: download them, one at a time.
  const missing""", """  dlChecked = true;
  // Songs added on the PC: download them, three at a time (each one goes straight to storage, not through memory).
  const missing""")
R("""  for (const id of missing) {
    if (!wantDownloads()) break;   // turned off mid-download
    renderStatus();""", """  await pool(missing, 3, async id => {
    if (!wantDownloads()) return false;   // turned off mid-download
    renderStatus();""")
R("""      markDownloaded(id);
    }
    dl.done++;
  }
}""", """      markDownloaded(id);
    }
    dl.done++;
  });
}""")
# covers: only pictures that changed are opened again, all at the same time
i = s.index("async function loadCovers() {"); j = s.index("async function syncCovers() {")
s = s[:i] + """let coverHave = {};   // folder id -> which picture coverUrls holds
async function loadCovers() {
  const next = {}, have = {}, old = coverUrls;
  const box = CAN_STORE ? await caches.open(COVER_CACHE) : null;
  await Promise.all(lib.folders.map(async f => {
    if (!CAN_STORE) { next[f.id] = f.cover ? `/cover/${encodeURIComponent(f.name)}?v=${f.cover}` : null; return; }
    const p = pendingCovers[f.id];
    const key = p ? (p.remove ? null : '/cover-pending/' + f.id) : (coverVers[f.id] ? '/cover-cache/' + f.id : null);
    const mark = key && key + '|' + (p ? p.t : coverVers[f.id]);
    if (mark && coverHave[f.id] === mark && old[f.id]) { next[f.id] = old[f.id]; have[f.id] = mark; return; }   // the same picture: keep it
    const r = key && await box.match(key);
    next[f.id] = r ? URL.createObjectURL(await r.blob()) : null; if (r) have[f.id] = mark;
  }));
  const now_ = coverUrls; coverUrls = next; coverHave = have;
  const used = new Set(Object.values(next));
  Object.values(now_).forEach(u => { if (u && u.startsWith('blob:') && !used.has(u)) URL.revokeObjectURL(u); });
}
""" + s[j:]
R("""  if (!CAN_STORE) return;
  const cache = await caches.open(COVER_CACHE);
  for (const f of lib.folders) {
    if (pendingCovers[f.id]) continue;
    if (f.cover && coverVers[f.id] !== f.cover) {""", """  if (!CAN_STORE) return false;
  const todo = lib.folders.filter(f => !pendingCovers[f.id] && (f.cover ? coverVers[f.id] !== f.cover : coverVers[f.id]));
  if (!todo.length) return false;
  const cache = await caches.open(COVER_CACHE);
  for (const f of todo) {
    if (f.cover && coverVers[f.id] !== f.cover) {""")
R("""delete coverVers[f.id]; }
  }
  saveCoverState();
}""", """delete coverVers[f.id]; }
  }
  saveCoverState(); return true;
}""")
R("pendingCovers[fid] = {folder: folder.name}; saveCoverState();", "pendingCovers[fid] = {folder: folder.name, t: Date.now()}; saveCoverState();")
R("pendingCovers[fid] = {folder: folder.name, remove: true}; saveCoverState();", "pendingCovers[fid] = {folder: folder.name, remove: true, t: Date.now()}; saveCoverState();")

# many songs at once: saved and matched up once at the end, not per song
R("async function deleteSong(f, s, quiet) {", "async function deleteSong(f, s, quiet, more) {   // more: others follow (deletedSongs() does the saving once, at the end)")
R("""    removeFromLocal(f, s.id);
  }
  savePending(); saveLib();
  reconcile(); saveState();
  if (upNext""", """    removeFromLocal(f, s.id);
  }
  if (more) return;
  savePending(); saveLib();
  reconcile(); saveState();
  if (upNext""")
R("""// =====================================================================
//  Song menu: rename a song on this device only""", """function deletedSongs() {
  savePending(); saveLib(); reconcile(); saveState();
  if (upNext && !(upNext.sid in ((st.folders[upNext.fid] || {}).weights || {}))) prepareNext();
  if ($('admin').classList.contains('on')) renderAdmin();
}

// =====================================================================
//  Song menu: rename a song on this device only""")
R("""    for (const s of songs) await deleteSong(f, s, true);
""", """    for (const s of songs) await deleteSong(f, s, true, true);
    deletedSongs();
""")

# lyrics and names <-> PC
i = s.index("  lyrSyncing = true; let lyrChanged = false;"); j = s.index("// \"[1:02.50]Hello\" -> ")
s = s[:i] + """  lyrSyncing = true; let lyrChanged = false;
  const one = async s => {
    try {
      const pcT = s.lyr || 0, loc = lyrics[s.id];
      if (loc && loc.dirty && loc.t >= Math.abs(pcT)) {
        const r = await pc('/api/lyrics', {file: s.file, text: loc.text, t: loc.t});
        loc.dirty = false; s.lyr = r.t; saveLyrics();
        if (!r.stale) return;
      }
      const cur = lyrics[s.id], curT = cur ? cur.t : 0, pcNow = s.lyr || 0;
      if (pcNow > 0 && pcNow > curT) {
        const r = await pc('/api/lyrics?file=' + encodeURIComponent(s.file));
        lyrics[s.id] = {text: r.text || '', t: r.t}; saveLyrics(); lyrChanged = true;
        if (lyrSid === s.id) renderLyrics();
      } else if (pcNow < 0 && -pcNow > curT && cur && cur.text) {
        lyrics[s.id] = {text: '', t: -pcNow}; saveLyrics(); lyrChanged = true;
        if (lyrSid === s.id) renderLyrics();
      }
    } catch (e) { if (!online) return false; }
  };
  try {
    const all = allFolder(); if (!all) return;
    const todo = all.songs.filter(s => {   // (an export's lyrics are its original's, synced with that song)
      if (s.lyr_of) return false;
      const L = lyrics[s.id], t = s.lyr || 0; return !!(L && L.dirty) || Math.abs(t) > (L ? L.t : 0);
    });
    await pool(todo, 5, one);
  } finally { lyrSyncing = false; showLyrBtn(); if (lyrChanged) refreshViews(); }
}
""" + s[j:]

# opening the app
R("""  playIcons();
  try { await loadCovers(); } catch (e) {}
  if (st) {""", """  playIcons();
  // Folder icons: normally there in a few ms. If the phone's storage is slow, show the library now and add them when they come.
  let late = false; const icons = loadCovers().catch(() => {}).then(() => { if (late) { refreshViews(); setArtwork(); } });
  await Promise.race([icons, wait(120)]).then(() => { late = true; });
  if (st) {""")
R("""  savePosition(); backup(true);
  try {
    const reg""", """  savePosition(); flushSaves(); backup(true);
  try {
    const reg""")
R("""  if (document.hidden) { savePosition(); backup(true); }
  else""", """  if (document.hidden) { savePosition(); flushSaves(); backup(true); }
  else""")
R("window.addEventListener('pagehide', () => { savePosition(); backup(true); });", "window.addEventListener('pagehide', () => { savePosition(); flushSaves(); backup(true); });")

# ---------- 8. playback ----------
R("""  if ('mediaSession' in navigator) {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: dispName(song), artist: folder.name, album: folder.name,
      artwork: coverUrls[folder.id] ? [{src: coverUrls[folder.id], sizes: '600x600', type: 'image/jpeg'}] : [{src: '/icon.png', sizes: '512x512', type: 'image/png'}]
    });
  }""", """  if ('mediaSession' in navigator) {
    navigator.mediaSession.metadata = new MediaMetadata({title: dispName(song), artist: folder.name, album: folder.name, artwork: artworkFor(folder.id)});
  }""")
R("async function loadCurrent(autoplay, readyUrl", """const artworkFor = fid => coverUrls[fid] ? [{src: coverUrls[fid], sizes: '600x600', type: 'image/jpeg'}] : [{src: '/icon.png', sizes: '512x512', type: 'image/png'}];
function setArtwork() { if (track && 'mediaSession' in navigator && navigator.mediaSession.metadata) navigator.mediaSession.metadata.artwork = artworkFor(track.fid); }
async function loadCurrent(autoplay, readyUrl""")
R("""function setSeek(t, d) {
  const s = $('seek'); s.max = d; s.value = t;
  const pct = d ? Math.min(100, t / d * 100) : 0;
  s.style.setProperty('--p', pct + '%'); $('miniFill').style.width = pct + '%';
  $('cur').textContent = fmt(t);
}
function savePosition() {
  if (!track || !st.folders[track.fid] || st.folders[track.fid].current !== track.sid) return;
  st.folders[track.fid].position = held ? held.pos : (audio.currentTime || resumeAt);
  saveState();
}""", """const seekEl = $('seek'), miniFillEl = $('miniFill'), curEl = $('cur');
let seekMax = null, seekPct = '', seekTxt = '';
function setSeek(t, d) {   // (runs four times a second while playing: only touches what looks different)
  if (d !== seekMax) seekEl.max = seekMax = d;
  seekEl.value = t;
  const pct = (d ? Math.min(100, t / d * 100) : 0).toFixed(2) + '%', txt = fmt(t);
  if (pct !== seekPct) { seekPct = pct; seekEl.style.setProperty('--p', pct); miniFillEl.style.width = pct; }
  if (txt !== seekTxt) curEl.textContent = seekTxt = txt;
}
// Where you are in the song. small: the save every couple of seconds while playing. That one used to write everything the app
// remembers (hundreds of KB); now it's one line of its own, read back when the app opens.
function savePosition(small) {
  if (!track || !st.folders[track.fid] || st.folders[track.fid].current !== track.sid) return;
  const p = st.folders[track.fid].position = held ? held.pos : (audio.currentTime || resumeAt);
  if (small !== true) { saveState(); return; }
  const day = new Date().toISOString().slice(0, 10); st.updated = Date.now();
  writeLS('sp-pos', {f: track.fid, s: track.sid, p, t: st.updated, l: st.listenSec, d: [day, (st.daySec || {})[day]]});
}""")
R("lastSaved = audio.currentTime; savePosition(); }", "lastSaved = audio.currentTime; savePosition(true); }")

# addresses of finished songs: the data behind each one is kept at hand, and the last few finished songs are kept to be used again
R("""const freeUrl = u => { if (u && u.startsWith('blob:') &&""", """// The finished songs (WAV) made by the app: address -> its data, so nothing has to be read back through the address.
const wavData = new Map(), revokeUrl = URL.revokeObjectURL.bind(URL);
URL.revokeObjectURL = u => { wavData.delete(u); revokeUrl(u); };
function wavUrl(blob) { const u = URL.createObjectURL(blob); wavData.set(u, blob); return u; }
const blobOf = async u => wavData.get(u) || await (await fetch(u)).blob();
// WHY: ⏮, "Repeat song", and changing a setting there and back used to make a song that was finished moments ago all over again.
// The three newest finished songs are kept (normally the one playing, the next one and the one before: one more than before).
// Together at most 130 MB (about 12 minutes of music), so long songs don't pile up: iOS cuts the sound when memory runs short.
const DONE_MAX = 3, DONE_BYTES = 130e6;
const doneBytes = () => { let n = 0; for (const d of doneSongs.values()) n += (wavData.get(d.url) || {size: 0}).size; return n; };
const doneSongs = new Map();   // sid|sound settings|audio version -> {url, lead, level}
const doneKey = sid => sid + '|' + soundKey(sid) + '|' + (((lib && lib.audio_rev) || {})[sid] || '');
const urlInUse = u => u === currentUrl || !!(upNext && upNext.url === u) || !!(held && held.url === u);
const isDone = u => { for (const d of doneSongs.values()) if (d.url === u) return true; return false; };
function takeDone(sid) {   // a finished version of this song with exactly the sound settings of now
  const k = doneKey(sid), d = doneSongs.get(k); if (!d) return null;
  doneSongs.delete(k); doneSongs.set(k, d);   // the newest again
  delete leadOf[sid]; if (d.lead !== undefined) leadOf[sid] = d.lead;
  if (d.level !== undefined) levelOf[sid] = d.level;
  return d.url;
}
function keepDone(sid, key, url) {
  if (doneKey(sid) !== key) return;   // the settings changed while it was being made
  const old = doneSongs.get(key); doneSongs.delete(key); doneSongs.set(key, {url, lead: leadOf[sid], level: levelOf[sid]});
  if (old && old.url !== url) freeUrl(old.url);
  for (const [k, d] of [...doneSongs]) {   // out with the oldest, and with other versions of the same song
    if (k === key || !(doneSongs.size > DONE_MAX || doneBytes() > DONE_BYTES || k.startsWith(sid + '|')) || urlInUse(d.url)) continue;
    doneSongs.delete(k); freeUrl(d.url);
  }
}
const freeUrl = u => { if (u && u.startsWith('blob:') && !isDone(u) &&""")
R("""  if (token !== prepareToken) { if (url.startsWith('blob:')) URL.revokeObjectURL(url); return; }   // something changed meanwhile
  const needs = needsProcessing(sid);
  upNext = {fid: folder.id, sid, url, processed: !needs};
  if (!needs) return;""", """  if (token !== prepareToken) { if (url.startsWith('blob:')) URL.revokeObjectURL(url); return; }   // something changed meanwhile
  const needs = needsProcessing(sid);
  upNext = {fid: folder.id, sid, url, processed: !needs};
  if (!needs) return;
  const done = takeDone(sid);   // made before with these settings (Repeat song, ⏮ then ⏭…): ready already
  if (done) { upNext.url = done; upNext.processed = true; freeUrl(url); return; }""")
R("if (token !== prepareToken || !upNext || upNext.sid !== sid) { URL.revokeObjectURL(p); return; }", "if (token !== prepareToken || !upNext || upNext.sid !== sid) { freeUrl(p); return; }")
R("if (!p || token !== prepareToken || upNext !== u) { if (p) URL.revokeObjectURL(p); return; }", "if (!p || token !== prepareToken || upNext !== u) { if (p) freeUrl(p); return; }")
R("""  let url = readyUrl;
  if (!url && needsProcessing(song.id)) {""", """  let url = readyUrl;
  if (!url && needsProcessing(song.id)) url = takeDone(song.id);
  if (!url && needsProcessing(song.id)) {""")
R("""  if (needsProcessing(song.id)) {
    try {
      const url = await processSong(""", """  if (needsProcessing(song.id)) {
    const done = takeDone(song.id); if (done) return done;
    try {
      const url = await processSong(""")
R("""async function processSongNow(blob, sid) {
  const P = await prepSong(blob, sid);
  return P ? finishSong(P, sid) : null;
}""", """async function processSongNow(blob, sid) {
  const ready = takeDone(sid); if (ready) return ready;
  const key = doneKey(sid), P = await prepSong(blob, sid); if (!P) return null;
  const url = await finishSong(P, sid); keepDone(sid, key, url); return url;
}""")
# pausing/resuming: the fade-in only touches the few thousand samples it changes
i = s.index("    const blob = await (await fetch(url)).blob();\n    if (blob.type !== 'audio/wav') return url;"); j = s.index("    if (cutSpec.has(url)) cutSpec.set(nu, cutSpec.get(url));   // same cut song, just faded in")
s = s[:i] + """    const blob = await blobOf(url);
    if (blob.type !== 'audio/wav') return url;   // only the app's processed songs
    // The song isn't copied: the new file is "everything before" + the short faded piece + "everything after".
    const v = new DataView(await blob.slice(0, 44).arrayBuffer());
    const nc = v.getUint16(22, true), sr = v.getUint32(24, true), frames = Math.floor((blob.size - 44) / 2 / nc);
    const start = Math.max(0, Math.floor((pos - 0.03) * sr)), n = Math.max(1, Math.floor((secs + 0.03) * sr));
    const end = Math.min(frames, start + n); if (start >= end) return url;
    const from = 44 + start * nc * 2, to = 44 + end * nc * 2, pcm = new Int16Array(await blob.slice(from, to).arrayBuffer());
    for (let f = 0; f < end - start; f++) {
      const k = 0.5 - 0.5 * Math.cos(Math.PI * f / n);   // smooth S-curve
      for (let c = 0; c < nc; c++) pcm[f * nc + c] *= k;
    }
    const nu = wavUrl(new Blob([blob.slice(0, from), pcm, blob.slice(to)], {type: 'audio/wav'}));
""" + s[j:]
R("blob = await (await fetch(url)).blob();\n    if (url !== reuse)", "blob = await blobOf(url);\n    if (url !== reuse)")
R("navigator.serviceWorker.register('/sw.js').catch(() => {});", """navigator.serviceWorker.register('/sw.js').then(() => wait(4000)).then(async () => {
    // Right after an update the saved copy of the app can still be missing (the update clears the old one): make sure it's there, so the app also opens offline.
    if (navigator.serviceWorker.controller) for (const u of ['/', '/manifest.json', '/icon.png']) if (!await caches.match(u)) await fetch(u);
  }).catch(() => {});""")
