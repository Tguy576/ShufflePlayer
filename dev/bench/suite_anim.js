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
const real = lib.folders.find(f => f.name === 'Real'); const setEq = m => { st.settings.eq = {on: true, gains: [6, 4, 2, 0, -2, 0, 2, 4, 5, 6], preset: 'x'}; };

// ---- animation: one frame while nothing on it changes, and while playing
const F = async (name, fn) => Q(name, fn);
document.querySelectorAll('.on').forEach(e => e.id === 'libView' || 0);
Object.assign(ce, {song: s1, peaks: cePeaks(buf), undo: [], sel: null}); $('cutEd').classList.add('on'); ceSize(); ce.dur = buf.duration; ce.b = [0, 60, 120, ce.dur]; ce.skip = [false, true, false]; ce.pps = 80; ce.t = 30;
await F('✂ Cut editor: one frame, nothing moving', () => ceDraw());
await F('✂ Cut editor: one frame, playing', i => { ce.t = 30 + (i % 500) * .016; ceDraw(); });
$('cutEd').classList.remove('on');
Object.assign(te, {song: s1, peaks: ce.peaks, dur: ce.dur, lines: Array.from({length: 60}, (_, i) => ({raw: i, text: 'line of the lyrics number ' + i})), times: Array.from({length: 60}, (_, i) => i * 3.5), sel: 3, multi: new Set(), del: false, undo: [], raw: [], listNow: -2}); $('timeEd').classList.add('on'); teSize(); te.pps = 80; te.t = 30; teList();
await F('Lyrics timing editor: one frame, nothing moving', () => teDraw());
await F('Lyrics timing editor: list of lines', () => teListShow());
$('timeEd').classList.remove('on');
track = {fid: real.id, sid: s1.id, title: 'x', duration: 240, folderName: 'Real'};
lyrics[lyrKey(s1.id)] = {text: Array.from({length: 80}, (_, i) => `[${Math.floor(i * 3 / 60)}:${String(i * 3 % 60).padStart(2, '0')}.00]word word ${i}`).join('\n'), t: 1}; $('lyr').classList.add('on'); renderLyrics();
await F('Lyrics screen: one frame', () => lyrTick());
$('lyr').classList.remove('on');
let tt = 0; await F('Seek bar and time (4 times a second)', () => { tt += .25; setSeek(tt % 240, 240); });
setEq('eq'); $('eq').classList.add('on'); buildEqColumns(); renderEq();
await F('Normal EQ screen: one slider step', i => { eqS().gains[3] = (i % 24) / 2 - 6; renderEq(); });
specRaf = null; analyser = null; { const raf = window.requestAnimationFrame; window.requestAnimationFrame = () => 1; await F('Live spectrum: one frame, no sound', () => drawSpectrum());
  const C = new (window.AudioContext || window.webkitAudioContext)(); actx = C; analyser = C.createAnalyser(); analyser.fftSize = 4096; previewBuf = {buf}; let k = 0;
  analyser.getByteFrequencyData = a => { k++; for (let i = 0; i < a.length; i++) a[i] = (i * 7 + k * 3) % 200; };
  await F('Live spectrum: one frame, playing', () => drawSpectrum()); window.requestAnimationFrame = raf; analyser = null; previewBuf = null; actx = null; }
$('eq').classList.remove('on');
{ const x = buf.getChannelData(0); let m = 0; for (let i = 0; i < x.length; i++) m = Math.max(m, Math.abs(x[i])); if (!(m > .05)) throw new Error('silent test song'); }
if (NEW && crewOff) throw new Error('the workers failed');
return {ms, n: n_, out, ua: navigator.userAgent.slice(0, 60)};
