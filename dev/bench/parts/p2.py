# ---------- 3. sorted lists ----------
i = s.index("// Songs of a folder in the order chosen for it.\nfunction songsSorted"); j = s.index("function foldersSorted()")
s = s[:i] + """// Songs of a folder in the order chosen for it. The finished order is kept, and only worked out again when something it
// depends on changed (a name, a play count, a chance, the songs…). Don't change the list it returns: it's shared.
const SORTED = new WeakMap();   // a folder's song list -> the last result per sort
function songsSorted(folder) {
  const f = fState(folder.id) || {}, sort = f.sort || 'az', songs = folder.songs;
  const plays = f.plays || {}, last = f.last || {};
  let key = null, za = false;
  if (sort === 'chanceHigh' || sort === 'chanceLow') {
    const probs = chances(f, ['order', 'repeat'].includes(modeOf(f)) ? 'smart' : undefined);
    key = sort === 'chanceHigh' ? s => -(probs[s.id] || 0) : s => probs[s.id] || 0;
  } else if (sort === 'custom') {
    const pos = new Map((f.order || []).map((id, i) => [id, i])); key = s => pos.has(s.id) ? pos.get(s.id) : 1e9;
  } else if (sort === 'za') za = true;
  else key = {short: s => s.duration || 0, long: s => -(s.duration || 0), newest: s => -(s.added || 0), oldest: s => s.added || 0,
    most: s => -(plays[s.id] || 0), least: s => plays[s.id] || 0, recent: s => -(last[s.id] || 0)}[sort] || null;
  let by = SORTED.get(songs); if (!by) SORTED.set(songs, by = new Map());
  const old = by.get(sort), n = songs.length;
  if (old && old.src.length === n) {
    const r = nameRanks(songs); let i = 0;
    while (i < n && old.src[i] === songs[i] && old.r[i] === r[i] && (!key || old.k[i] === key(songs[i]))) i++;
    if (i === n) return old.out;
  }
  const x = sortSongs(songs, key, za); by.set(sort, {src: songs.slice(), out: x.out, r: x.r, k: x.k});
  return x.out;
}
""" + s[j:]
R("""  const nm = (a, b) => a.name.localeCompare(b.name, undefined, {numeric: true, sensitivity: 'base'});
  const cmp = {
    az: nm""", """  const nm = (a, b) => COLL.compare(a.name, b.name);
  const cmp = {
    az: nm""")

# ---------- 4. long lists: only the rows near the screen exist ----------
R("""function refreshViews() {
  if (openFolderId""", """// WHY: a folder of 2,000 songs used to be 2,000 rows of 9 elements, all built again on every tap, search letter and sync. Now only
// the rows on (and near) the screen exist; blank space above and below keeps the scrolling exactly as long as before, and rows are
// added and dropped as you scroll. Rows that didn't change are left alone, so a refresh can't swallow a tap. Every row in a list
// has to be the same height. Lists up to 80 rows are simply built in full, as are lists you can drag into order.
class RowList {
  constructor(box, sc) {   // sc: what scrolls (nothing: the page)
    Object.assign(this, {box, sc, n: 0, a: 0, z: 0, els: [], h: 0, raf: 0, full: false, items: []});
    box.style.overflowAnchor = 'none';   // (some browsers move the page along when rows above it are swapped)
    (sc || window).addEventListener('scroll', () => this.look(), {passive: true});
  }
  clear(html) { this.n = this.a = this.z = 0; this.els = []; this.items = []; this.box.style.padding = this.pad = ''; this.box.innerHTML = html || ''; }
  // make(item, i, old): the row for this item; it may hand back old (the row that's there now) if nothing in it changed
  show(items, make, o = {}) {
    if (!this.els.length || this.els[0].parentNode !== this.box) { this.box.textContent = ''; this.els = []; }
    Object.assign(this, {items, make, n: items.length, full: !!o.full || items.length <= 80});
    if (!this.els.length && !this.full) this.box.style.padding = this.pad = `0 0 ${this.n * (this.h || 55)}px`;   // the full length straight away, so the page doesn't jump to the top
    const [a, z] = this.full ? [0, this.n] : o.top ? [0, Math.min(this.n, Math.ceil(innerHeight / (this.h || 55)) + 2)] : this.range(6);
    this.fill(a, z, true);
    if (this.measure() && !o.top) this.fill(...this.range(6), false);   // the rows are a different height now (selecting, car mode, text size)
    if (!this.full) { cancelAnimationFrame(this.raf); this.raf = requestAnimationFrame(() => this.look()); }   // then the rows just off the screen
  }
  measure() {   // how high a row really is; true if that changed
    const el = this.els[1]; if (this.full || !el) return false;
    const h = el.getBoundingClientRect().height; if (!h || Math.abs(h - this.h) < 0.05) return false;
    this.h = h; this.space(); return true;
  }
  space() { const h = this.h || 55, p = this.full ? '' : `${this.a * h}px 0 ${(this.n - this.z) * h}px`; if (this.pad !== p) this.box.style.padding = this.pad = p; }
  range(over) {   // the rows on the screen, and this many more on both sides
    const h = this.h || 55, r = this.box.getBoundingClientRect(), sc = this.sc;
    const top = sc === this.box ? sc.scrollTop : sc ? sc.getBoundingClientRect().top - r.top : -r.top, vh = sc ? sc.clientHeight : innerHeight;
    const a = Math.max(0, Math.min(this.n - 1, Math.floor(top / h))), z = Math.max(a + 1, Math.min(this.n, Math.ceil((top + vh) / h)));
    return [Math.max(0, a - over), Math.min(this.n, z + over)];
  }
  look() {   // while scrolling: more rows when fewer than 15 are left on a side
    if (this.full || !this.n || !this.box.offsetParent) return;
    this.measure(); const [a, z] = this.range(15); if (a >= this.a && z <= this.z) return;
    this.fill(...this.range(35), false);
  }
  fill(a, z, fresh) {
    const old = this.els, a0 = this.a, els = [], keep = new Set();
    for (let i = a; i < z; i++) {
      const was = old[i - a0], el = was && !fresh ? was : this.make(this.items[i], i, was); els.push(el); if (el === was) keep.add(el);
    }
    for (const el of old) if (!keep.has(el)) el.remove();
    let at = this.box.firstChild, bag = null;
    for (const el of els) {   // new rows go in together, between the ones that stayed
      if (el === at) { if (bag) { this.box.insertBefore(bag, at); bag = null; } at = at.nextSibling; } else (bag ||= document.createDocumentFragment()).appendChild(el);
    }
    if (bag) this.box.insertBefore(bag, at);
    Object.assign(this, {els, a, z});
    this.space();
  }
}
// Each song's % chance, worked out only when it's on show (Settings → Show shuffle chances).
let probsNow = {};
const NO_PROBS = {};
function shownProbs(fid) {
  if (!st || !st.folders[fid] || !document.body.classList.contains('chances')) return NO_PROBS;
  return probsNow[fid] ||= chances(st.folders[fid]);
}
let songRows = null, libRows = null, libHead = null;   // the open folder's list; the Songs view on the main menu

function refreshViews() {
  if (openFolderId""")
R("""  const list = $('folderList'); list.innerHTML = '';
  if (!lib.folders.length) {""", """  const list = $('folderList'), sorted = foldersSorted();
  // Nothing in the list changed: leave it as it is.
  const sig = JSON.stringify([syncing && !lib.folders.length, (st && st.folderSort) || 'az', st && st.allPos, wantDownloads(),
    sorted.map(f => [f.id, f.name, f.count, isAll(f) ? f.bytes : 0, coverUrls[f.id] || 0])]);
  if (sig === showLibrary.sig && list.firstChild) {
    const cur = track && track.fid; for (const b of list.children) if (b.dataset.id) b.querySelector('.fname').classList.toggle('playing', b.dataset.id === cur);
    if (selecting) setSelecting(false);
    renderStatus(); runSearch(); return;
  }
  showLibrary.sig = sig; list.innerHTML = '';
  if (!lib.folders.length) {""")
R("  for (const f of foldersSorted()) {\n    const b = document.createElement('button'); b.className = 'folder';", "  for (const f of sorted) {\n    const b = document.createElement('button'); b.className = 'folder';")
R("""  if (!keepScroll) window.scrollTo(0, 0);
  coverStyle($('fCover')""", """  coverStyle($('fCover')""")
i = s.index("  const probs = st && st.folders[fid] ? chances(st.folders[fid]) : {};\n  const list = $('songList')"); j = s.index("// One song's row (a folder's list")
s = s[:i] + """  probsNow = {};
  const rows = songRows ||= new RowList($('songList'));
  // In the order chosen for this folder (A–Z by the names you see, unless changed).
  const all = songsSorted(d), shown = q ? all.filter(s => dispName(s).toLowerCase().includes(q)) : all;   // the name you see, not the file name
  const canDrag = custom && !q && !selecting;
  if (!shown.length) rows.clear(!d.songs.length ? '<div class="empty">This folder is empty.<br>Add songs from your PC at /manage.</div>' : '<div class="empty">No songs here match.</div>');
  else rows.show(shown, (s, i, old) => songRow(fid, s, i, fst, shownProbs(fid), canDrag, old), {full: canDrag, top: !keepScroll});
  if (canDrag) enableDrag($('songList'), ids => {
    fst.order = ids; saveState(); backupSoon(); showFolder(fid, true);
    if (track && track.fid === fid && modeOf(fst) === 'order') prepareNext();
  });
  if (!keepScroll && window.scrollY) window.scrollTo(0, 0);
}
""" + s[j:]
i = s.index("function songRow(fid, s, i, fst, probs, canDrag) {"); j = s.index("function markDownloaded(id) {")
s = s[:i] + """const ROW = document.createElement('template');
ROW.innerHTML = '<div class="song" role="button"><span class="ckbox"></span><span class="n"></span><span class="t"></span><span class="c"></span><span class="d"></span><button class="more" aria-label="Song options">⋯</button></div>';
const MIC = document.createElement('template'); MIC.innerHTML = `<span class="lyrmic" title="Has lyrics">${MIC_SVG}</span>`;
function rowTap() {   // one handler shared by every row
  const {fid, id} = this.dataset;
  if (selecting) { picked.has(id) ? picked.delete(id) : picked.add(id); showBulk(); haptic(); return; }
  if (!justDragged) playFrom(fid, id);
}
function rowMenu(e) { e.stopPropagation(); const r = this.parentNode; openSongMenu(r.dataset.fid, r.dataset.id); }
function songRow(fid, s, i, fst, probs, canDrag, old) {
  const id = s.id, notHere = wantDownloads() && !cached.has(id), name = dispName(s), mic = hasLyr(s), pin = !!(fst.pins && fst.pins[id] > 0);
  const banned = isBanned(id), later = !banned && isNotNow(id);
  const badges = (isFav(id) ? '★' : '') + (banned ? '🚫' : later ? '💤' : '') + (skipOf(id) ? '✂' : '') + ((st.songFx || {})[id] ? '🎚' : '');
  const time = notHere ? '↓' : (s.duration ? fmt(s.duration) : '–:––');
  const sig = `${fid}|${id}|${i}|${+mic}${+pin}${+notHere}${+!!canDrag}|${badges}|${time}|${name}`;
  let b = old;
  if (canDrag || !b || b.sig !== sig) {   // a new row: a copy of a ready-made one, filled in
    b = ROW.content.firstElementChild.cloneNode(true); b.sig = sig;
    b.dataset.id = id; b.dataset.fid = fid;
    const [, n, t, , d, more] = b.children;
    if (notHere) b.classList.add('missing');
    if (banned) b.classList.add('banned'); else if (later) b.classList.add('notnow');
    n.textContent = i + 1; t.textContent = name; d.textContent = time;
    if (pin) t.insertAdjacentHTML('afterbegin', '<span class="pin" title="Permanent chance">📌 </span>');
    if (badges) t.insertAdjacentHTML('afterbegin', `<span class="badge">${badges}</span>`);
    if (mic) t.after(MIC.content.firstElementChild.cloneNode(true));
    if (canDrag) more.insertAdjacentHTML('beforebegin', '<span class="drag" aria-label="Drag to move">≡</span>');
    b.onclick = rowTap; more.onclick = rowMenu;
  }
  // these change without the row being made again
  b.classList.toggle('picked', picked.has(id)); b.classList.toggle('cur', !!track && track.fid === fid && track.sid === id);
  const c = b.querySelector('.c'), p = probs === NO_PROBS ? '' : fmtChance(probs[id] || 0); if (c.textContent !== p) c.textContent = p;
  return b;
}
""" + s[j:]
R("""function refreshChances() {
  if (!st) return;
  const probs = {};
  document.querySelectorAll('.song').forEach(el => {
    const fid = el.dataset.fid; if (!st.folders[fid]) return;
    probs[fid] ||= chances(st.folders[fid]);
    el.querySelector('.c').textContent = fmtChance(probs[fid][el.dataset.id] || 0);
  });
}""", """function refreshChances() {
  probsNow = {};
  if (!st || !document.body.classList.contains('chances')) return;   // not on show: nothing to work out
  document.querySelectorAll('.song').forEach(el => {
    const fid = el.dataset.fid; if (!st.folders[fid]) return;
    el.querySelector('.c').textContent = fmtChance(shownProbs(fid)[el.dataset.id] || 0);
  });
}""")
R("""  document.body.classList.toggle('chances', !!s.showChances);
""", """  const had = document.body.classList.contains('chances');
  document.body.classList.toggle('chances', !!s.showChances);
  if (s.showChances && !had) refreshChances();
""")
# Songs view
R("""  box.innerHTML = '';
  if (!searching) return;
""", """  if (!songsView || !searching) box.innerHTML = '';
  if (!searching) return;
""")
R("""    const all = allFolder(); if (!all) return;
    const fst = fState(all.id) || {}, probs = st && st.folders[all.id] ? chances(st.folders[all.id]) : {};
    const hits = songsSorted(all).filter(s => !q || dispName(s).toLowerCase().includes(q));
    const head = document.createElement('div'); head.className = 'muted-note songsview-note';
""", """    const all = allFolder(); if (!all) { box.innerHTML = ''; return; }
    const fst = fState(all.id) || {}, list = songsSorted(all), hits = q ? list.filter(s => dispName(s).toLowerCase().includes(q)) : list;
    if (!libRows) { libHead = document.createElement('div'); libHead.className = 'muted-note songsview-note'; libRows = new RowList(document.createElement('div')); }
    if (libHead.parentNode !== box) box.replaceChildren(libHead, libRows.box);
    probsNow = {}; const head = libHead;
""")
R("""    box.appendChild(head);
    if (!hits.length) box.insertAdjacentHTML('beforeend', `<div class="empty">${q ? 'No songs match.' : 'No songs yet.'}</div>`);
    hits.forEach((s, i) => box.appendChild(songRow(all.id, s, i, fst, probs, false)));
    markCurrent();
    return;""", """    if (!hits.length) libRows.clear(`<div class="empty">${q ? 'No songs match.' : 'No songs yet.'}</div>`);
    else libRows.show(hits, (s, i, old) => songRow(all.id, s, i, fst, shownProbs(all.id), false, old));
    return;""")
R("""  const ids = [...document.querySelectorAll('#songList .song')].map(el => el.dataset.id);
""", """  const ids = songRows ? songRows.items.map(s => s.id) : [];   // every song in the list, also the ones off the screen
""")
# dragging: only rows that move are touched
R("""      const update = () => {
        const dy""", """      const moved = new Float64Array(rows.length);
      const update = () => {
        const dy""")
R("""          r.style.transform = shift ? `translateY(${shift}px)` : '';
        });""", """          if (moved[i] !== shift) { moved[i] = shift; r.style.transform = shift ? `translateY(${shift}px)` : ''; }
        });""")

# ---------- 5. status line, menus, layers ----------
R("""function renderStatus() {
  const total = new Set(lib.folders.flatMap(f => f.songs.map(s => s.id))).size;""", """function renderStatus(all) {   // all: also the lines inside Settings (only worked out while Settings is open)
  const total = libIx().uniq.size;""")
R("""  $('syncNow').disabled = syncing;
  $('storageInfo')""", """  $('syncNow').disabled = syncing;
  if (!all && !$('settings').classList.contains('on')) return;
  $('storageInfo')""")
R("""  const seen = new Set(); let b = 0;
  for (const f of lib.folders) for (const s of f.songs) if (cached.has(s.id) && !seen.has(s.id)) { seen.add(s.id); b += s.bytes; }
  return b;""", """  let b = 0; for (const s of libIx().uniq.values()) if (cached.has(s.id)) b += s.bytes;
  return b;""")
R("""  fillNewSettings();
  renderStatus();
  const log""", """  fillNewSettings();
  renderStatus(true);
  const log""")
R("""function syncLayerLock() {
  document.body""", """// The screens and pop-ups themselves never come and go, so they're looked up once (this runs on every tap that changes anything).
const LAYER_ELS = document.querySelectorAll(LAYERS.replaceAll('.on', ''));
const layerOpen = () => { for (const el of LAYER_ELS) if (el.classList.contains('on')) return true; return false; };
function syncLayerLock() {
  document.body""")
R("  const open = !!document.querySelector(LAYERS);\n", "  const open = layerOpen();\n")
# settings search: each setting's words are read once per visit
R("""function settingText(el) {
  let t = el""", """let settingWords = new Map();   // read once each time Settings opens or the search box is tapped, not again for every letter
$('setSearch').addEventListener('focus', () => { settingWords = new Map(); });
function settingText(el) {
  let w = settingWords.get(el); if (w === undefined) settingWords.set(el, w = settingTextNow(el));
  return w;
}
function settingTextNow(el) {
  let t = el""")
R("fillSettings(); $('setSearch').value = ''; filterSettings();", "fillSettings(); $('setSearch').value = ''; settingWords = new Map(); filterSettings();")
# patch notes: read only when that page is opened
R("const PATCH_NOTES = [", "let patchNotes = () => { const all = [")
i = s.index("let patchNotes = () => { const all = ["); j = s.index("\nlet pnDetailed", i); assert s[j-2:j] == "];", s[j-5:j]
s = s[:j] + " patchNotes = () => all; return all; };   // (made the first time the page is opened, not at every start)" + s[j:]
R("pnNewest ? [...PATCH_NOTES].reverse() : PATCH_NOTES;", "pnNewest ? [...patchNotes()].reverse() : patchNotes();")

# ---------- 6. Admin, pickers, other pages ----------
R("""  const list = $('adminList'); list.innerHTML = '';
  if (!f) return;
  if (!f.songs.length) list.innerHTML = '<div class="empty">No songs in this folder yet.</div>';""",
"""  if (!adminRows) { const a = document.createElement('div'), b = document.createElement('div'); $('adminList').replaceChildren(a, b);
    adminRows = [new RowList(a, $('admin')), new RowList(b, $('admin'))]; }   // matches by name, then by file name (those rows are taller)
  const [A, B] = adminRows;
  if (!f) { A.clear(); B.clear(); return; }
  if (!f.songs.length) { A.clear('<div class="empty">No songs in this folder yet.</div>'); B.clear(); $('adminFound').textContent = ''; return; }""")
i = s.index("  let songs = [...f.songs].sort(byName); const fileOnly = new Set();"); j = s.index("$('adminFolderSel').onchange")
s = s[:i] + """  let byName_ = sortedByName(f.songs), byFile = [];
  if (q) {
    const rest = [], hit = []; for (const s of byName_) (dispName(s).toLowerCase().includes(q) ? hit : rest).push(s);
    byName_ = hit; byFile = rest.filter(s => (s.file || '').toLowerCase().includes(q));
    $('adminFound').textContent = byName_.length || byFile.length ? `${byName_.length} by name` + (byFile.length ? ` · ${byFile.length} more by file name` : '') : '';
  } else $('adminFound').textContent = '';
  const notOnPc = new Set(pendingAdds.filter(a => !a.link).map(a => a.id)), everywhere = isAll(f);
  const make = fileOnly => s => {
    const row = document.createElement('div'); row.className = 'adrow';
    row.innerHTML = '<div class="nm"><span></span><small></small></div><button class="adel" aria-label="Delete song">🗑</button>';
    row.querySelector('span').textContent = dispName(s);
    const inN = foldersWith(s.id).length;
    if (fileOnly) { const fo = document.createElement('small'); fo.className = 'fileonly'; fo.textContent = 'File: ' + s.file; row.querySelector('.nm').appendChild(fo); }
    row.querySelector('small').textContent = `${fmtSize(s.bytes)}${s.duration ? ' · ' + fmt(s.duration) : ''}${everywhere ? ` · in ${inN} folder${inN === 1 ? '' : 's'}` : ''}${notOnPc.has(s.id) ? ' · not on PC yet' : ''}`;
    row.querySelector('.adel').onclick = () => confirmDelete(f, s);
    return row;
  };
  if (byName_.length) A.show(byName_, make(false)); else A.clear(byFile.length ? '' : '<div class="empty">No songs match.</div>');
  if (byFile.length) B.show(byFile, make(true)); else B.clear();
}
""" + s[j:]
R("let adminFolder = null;\n", "let adminFolder = null, adminRows = null;\n")
R("""  const shown = () => [...all.songs].sort(byName).filter(x => !q || dispName(x).toLowerCase().includes(q));   // your names, not file names
  const draw = () => {
    list.innerHTML = '';
    const items = shown();
    if (!items.length) list.innerHTML = '<div class="muted-note" style="padding:10px 0">No songs match.</div>';
    for (const x of items) {
""", """  const sorted = sortedByName(all.songs), rows = new RowList(list, list);
  const shown = () => q ? sorted.filter(x => dispName(x).toLowerCase().includes(q)) : sorted;   // your names, not file names
  const draw = () => {
    const items = shown();
    if (!items.length) rows.clear('<div class="muted-note" style="padding:10px 0">No songs match.</div>');
    else rows.show(items, x => {
""")
R("""      cb.onchange = () => { cb.checked ? ids.add(x.id) : ids.delete(x.id); save(); };
      list.appendChild(r);
    }
  };""", """      cb.onchange = () => { cb.checked ? ids.add(x.id) : ids.delete(x.id); save(); };
      return r;
    });
  };""")
R("""    for (const b of songs.slice(i + 1)) {
      if (b.bytes > a.bytes * 1.01) break;""", """    for (let j = i + 1; j < songs.length; j++) {
      const b = songs[j]; if (b.bytes > a.bytes * 1.01) break;""")
