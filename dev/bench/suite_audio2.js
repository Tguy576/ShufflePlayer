// Playback, equalizer, animation. Real 4-minute stereo MP3s, 44.1 kHz.
const ms = {}, out = {}, n_ = {}, NEW = typeof flushSaves === 'function';
for (let i = 0; i < 300 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100));
backup = () => {}; backupSoon = () => {}; pingPc = () => {}; sync = async () => {};
// runs fn, returns its result; records the total time and the longest time the page couldn't react
async function A(name, fn, runs = 2, prep) {
  let best = 1e9, bl = 1e9, r;
  for (let k = 0; k < runs; k++) { if (prep) await prep(); let last = performance.now(), gap = 0, on = true; const c = new MessageChannel();
    c.port1.onmessage = () => { const t = performance.now(); gap = Math.max(gap, t - last); last = t; if (on) c.port2.postMessage(0); }; c.port2.postMessage(0);
    await new Promise(r => setTimeout(r, 30)); gap = 0; last = performance.now();
    const a = performance.now(); r = await fn(); const t = performance.now() - a; await new Promise(r => setTimeout(r, 5)); on = false; best = Math.min(best, t); bl = Math.min(bl, gap); }
  ms[name] = best; ms[name + ' · longest freeze'] = bl; return r;
}
async function Q(name, fn) { let k = 1, t = 0; for (;;) { const a = performance.now(); for (let i = 0; i < k; i++) fn(i); t = performance.now() - a; if (t > 60 || k > 3e6) break; k *= t < 3 ? 8 : 3; } ms[name] = t / k; n_[name] = k; }
const sha = async b => [...new Uint8Array(await crypto.subtle.digest('SHA-1', b instanceof Blob ? await b.arrayBuffer() : b))].map(x => x.toString(16).padStart(2, '0')).join('');
const pick = async u => { const b = await (await fetch(u)).blob(), p = new Int16Array(await b.arrayBuffer(), 44), o = []; for (let i = 1001; i < p.length; i += 7919) o.push(p[i]); return {size: b.size, o}; };
const songs = lib.folders.find(f => f.name === 'Real').songs, s1 = songs.find(s => /1/.test(s.file)), s2 = songs.find(s => /2/.test(s.file));
const blob = await (await fetch(songPath(s1))).blob(), blob2 = await (await fetch(songPath(s2))).blob();
const PART = typeof ONLYPART === 'undefined' ? 'all' : ONLYPART;
S().leveling = false; S().trans = 'normal'; st.settings.eq = {on: false, gains: Array(10).fill(0), preset: 'Flat'}; st.settings.volume = 100;
const buf = await decodeSong(blob);
const parts = advS().parts; ADV_PARTS.forEach((p, i) => { parts[p.id].db = [3, -6, 2, 0, -3, 4, 1][i % 7]; parts[p.id].sub = p.bars.map((_, j) => (i % 2 ? (j % 3) * 2 - 2 : 0)); });
const spec = {adv: parts};

const wipe = () => { if (NEW) { for (const d of doneSongs.values()) URL.revokeObjectURL(d.url); doneSongs.clear(); } };
const setEq = m => { st.settings.eq = {on: m === 'eq', gains: m === 'eq' ? [6, 4, 2, 0, -2, 0, 2, 4, 5, 6] : Array(10).fill(0), preset: 'x'}; st.settings.adv = {on: m === 'adv', parts}; S().leveling = m === 'level'; };
if (NEW && !await chainOk()) throw new Error('kernel check failed');
for (const [m, label] of [['eq', 'normal EQ'], ['adv', 'advanced EQ'], ['level', 'volume leveling']]) {
  setEq(m); out['needs ' + m] = needsProcessing(s1.id);
  const u = await A(`Make a whole song ready, ${label}`, () => processSong(blob, s1.id, true), 2, () => { wipe(); { const c = typeof evenCache !== 'undefined' ? evenCache : levelCache; for (const k in c) delete c[k]; } }); out['song ' + m] = await pick(u);
  await A(`The same song again (⏮, Repeat song), ${label}`, () => processSong(blob, s1.id, true), 2);
}
setEq('adv'); wipe(); { const c = typeof evenCache !== 'undefined' ? evenCache : levelCache; for (const k in c) delete c[k]; }
const real = lib.folders.find(f => f.name === 'Real'); let q0 = null;
await A('Tap a song with advanced EQ: ready to sound', async () => { const u = await quickStartUrl(real, s2, 0); q0 = u; return u; }, 1, async () => {});
await new Promise(r => { const t = Date.now(), f = () => (!jobRunning || Date.now() - t > 40000) ? r() : setTimeout(f, 100); f(); });
quick = null; setEq('eq');
{ const x = buf.getChannelData(0); let m = 0; for (let i = 0; i < x.length; i++) m = Math.max(m, Math.abs(x[i])); if (!(m > .05)) throw new Error('silent test song'); }
if (NEW && crewOff) throw new Error('the workers failed');
return {ms, n: n_, out, ua: navigator.userAgent.slice(0, 60)};
