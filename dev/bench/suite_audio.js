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
await Q('Advanced EQ: work out the curves (each slider step)', () => advCurves(parts, 2048, 44100));
{ const {gM, gS} = advCurves(parts, 2048, 44100); out.curves = await sha(new Blob([gM, gS])); }
if (NEW) { if (!await chainOk()) throw new Error('kernel check failed'); out.check = undefined; ms['(new) device self-check, dB below the music'] = readLS('sp-dspcheck').db; await dsp(); await advApply(new AudioBuffer({length: 4096, numberOfChannels: 2, sampleRate: 44100}), spec); }   // started up (that takes a few ms, once)
const advOut = await A('Advanced EQ: a whole 4-minute song', () => advApply(buf, spec), 2);
{ const x = advOut.getChannelData(0), y = advOut.getChannelData(1), o = []; let m = 0; for (let i = 777; i < x.length; i += 5003) { o.push(Math.round(x[i] * 32767), Math.round(y[i] * 32767)); m = Math.max(m, Math.abs(x[i])); } if (!(m > .02)) throw new Error('silent equalizer output'); out.advSamples = o; }
const wav = await A('Write the finished song (WAV)', () => toWav(buf), 3); out.wavSha = await sha(wav);
if (NEW) { const js = await advApplyJs(buf, spec); let m = 0, e = 0, p = 0; for (let c = 0; c < 2; c++) { const x = js.getChannelData(c), y = advOut.getChannelData(c); for (let i = 0; i < x.length; i++) { const d = x[i] - y[i]; m = Math.max(m, Math.abs(d)); e += d * d; p += x[i] * x[i]; } } ms['(new) biggest sample difference WASM vs JS, in 16-bit steps'] = m * 32767; ms['(new) difference, dB below the music'] = 10 * Math.log10(p / e); }
const url = URL.createObjectURL(wav); if (NEW) { wavData.set(url, wav); }
await A('Check the finished file\'s length (cut songs)', async () => { out.cutOk = await cutCheck2(url, buf.length, buf.sampleRate); }, 2);
const fu = await A('Fade-in when you press Play again', () => fadeInCopy(url, 100, 0.4), 4); out.fade = await sha(await (await fetch(fu)).blob());
await A('Decode the MP3 (the browser does this)', () => decodeSong(blob), 2);
await A('Measure loudness (leveling)', () => typeof evenMeasure === 'function' ? evenMeasure(buf) : loudnessDb(buf), 2);
for (const [nm, g, eq] of [['normal', .5, [6, 4, 2, 0, -2, 0, 2, 4, 5, 6]], ['very loud', 3, [12, 8, 5, 3, 0, 2, 4, 6, 10, 12]]]) {
  const r = await A('Normal EQ + volume + limiter, ' + nm, () => renderChain(buf, eq, g), 2), x = r.getChannelData(0), o = []; for (let i = 777; i < x.length; i += 5003) o.push(Math.round(x[i] * 32767)); out['chain ' + nm] = o;
  if (NEW) { const q = await renderNative(buf, eq, g); let e = 0, p = 0, m = 0; for (let c = 0; c < 2; c++) { const a = q.getChannelData(c), b = r.getChannelData(c); for (let i = 0; i < a.length; i++) { const d = a[i] - b[i]; e += d * d; p += a[i] * a[i]; if (Math.abs(d) > m) m = Math.abs(d); } } ms['(new) ' + nm + ': dB below the music'] = 10 * Math.log10(p / e); ms['(new) ' + nm + ': biggest difference, 16-bit steps'] = m * 32767; }
}
{ const x = buf.getChannelData(0); let m = 0; for (let i = 0; i < x.length; i++) m = Math.max(m, Math.abs(x[i])); if (!(m > .05)) throw new Error('silent test song'); }
if (NEW && crewOff) throw new Error('the workers failed');
return {ms, n: n_, out, ua: navigator.userAgent.slice(0, 60)};
