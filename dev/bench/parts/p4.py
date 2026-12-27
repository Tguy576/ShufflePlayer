import base64
# ---------- 9. equalizer curves ----------
i = s.index("  const gM = new Float64Array(n / 2 + 1), gS = new Float64Array(n / 2 + 1), cap = amp(ADV_MAX);"); j = s.index("function advMaxBoostDb(spec) {")
s = s[:i] + """  const T = advTab(n, sr), K = n / 2 + 1, gM = new Float64Array(K), gS = new Float64Array(K), cap = amp(ADV_MAX);
  T.parts.forEach((p, i) => {
    const keep = amps[i], sub = parts[ADV_PARTS[i].id].sub, {om, os, j0, j1, t} = p; if (!keep) return;
    if (sub.every(v => v === 0)) { for (let k = 0; k < K; k++) { gM[k] += om[k] * keep; gS[k] += os[k] * keep; } return; }
    for (let k = 0; k < K; k++) if (om[k] || os[k]) {
      const a = sub[j0[k]], g = keep * amp(a + (sub[j1[k]] - a) * t[k]); gM[k] += om[k] * g; gS[k] += os[k] * g;
    }
  });
  const {wm, ws} = T;
  for (let k = 0; k < K; k++) { gM[k] = wm[k] > 0 ? Math.min(cap, gM[k] / wm[k]) : 1; gS[k] = ws[k] > 0 ? Math.min(cap, gS[k] / ws[k]) : 1; }
  return {gM, gS};
}
// Which part lives where never changes, so it's worked out once per sample rate: each part's share of every frequency slice, and
// which two sub-equalizer sliders a slice sits between. (All of this used to be done again, 8,200 times over, for every slider step.)
const advTabs = new Map();
function advTab(n, sr) {
  const key = n + '|' + sr; let T = advTabs.get(key); if (T) return T;
  const K = n / 2 + 1, wm = new Float64Array(K), ws = new Float64Array(K);
  const parts = ADV_PARTS.map(P => {
    const p = {om: new Float64Array(K), os: new Float64Array(K), j0: new Uint8Array(K), j1: new Uint8Array(K), t: new Float64Array(K)}, B = P.bars, last = B.length - 1;
    for (let k = 0; k < K; k++) {
      const f = Math.max(10, k * sr / n), w = interpLog(P.prof, f);
      if (w > 0) { wm[k] += p.om[k] = (w * P.mid) ** 2; ws[k] += p.os[k] = (w * P.side) ** 2; }   // squared: each slice belongs mostly to the part that's strongest there
      let i = B.findIndex(b => f <= b);
      if (i > 0) { p.j0[k] = i - 1; p.j1[k] = i; p.t[k] = (logf(f) - logf(B[i - 1])) / (logf(B[i]) - logf(B[i - 1])); }
      else p.j0[k] = p.j1[k] = i === 0 ? 0 : last;
    }
    return p;
  });
  advTabs.set(key, T = {parts, wm, ws}); return T;
}
""" + s[j:]
# ---------- 10. the number-crunching: WebAssembly ----------
R("// Apply the advanced equalizer to a whole buffer.\nasync function advApply(buf, spec) {\n", """// ---------- fast number-crunching ----------
// The advanced equalizer's heavy part and the WAV writing as WebAssembly (source: tools/dsp.c), four samples at a time (SIMD: iOS 16.4
// and newer), a stretch of the song at a time on up to 4 of the phone's cores. Where it isn't available, or if anything goes wrong,
// the JavaScript versions below do the same job. Same result either way (differences far below what 16-bit sound can hold).
const DSP_WASM = '""" + base64.b64encode(open(DEV+'/wasm/dsp.wasm','rb').read()).decode() + """';
function dspTables(x) {   // fill in the constant tables
  const f = (w, p, i, n) => new Float32Array(x.memory.buffer, x.tables(w, p, i), n);
  for (let p = 0, n = 2048; p < 5; p++, n /= 4) for (let w = 0; w < 3; w++) {
    const r = f(0, p, w, 512), i = f(1, p, w, 512);
    for (let k = 0; k < n / 4; k++) { const a = 2 * Math.PI * k * (w + 1) / n; r[k] = Math.cos(a); i[k] = -Math.sin(a); }
  }
  const win = f(2, 0, 0, 2048); for (let i = 0; i < 2048; i++) win[i] = Math.sin(Math.PI * i / 2048);
  return x;
}
function dspRoom(x, bytes) {   // where the samples go; more memory if needed
  const at = x.heap(), short = at + bytes - x.memory.buffer.byteLength; if (short > 0) x.memory.grow(Math.ceil(short / 65536));
  return at;
}
// One piece of a song: advanced equalizer (gM, gS), then volume, normal equalizer bands and limiter (g, co). In: l and r with 1,024
// samples more on both ends. Out: the finished samples in the first part of l and r, without the run-in (skip).
function dspPiece(x, d) {
  const n = d.hops * 1024, m = n + 2048, two = !!d.r, at = dspRoom(x, (m + n) * 8), b = x.memory.buffer, p = i => at + i * 4;
  let L = p(1024), R = p(m + 1024);
  new Float32Array(b, p(0), m).set(d.l); new Float32Array(b, p(m), m).set(two ? d.r : d.l);
  if (d.gM) {
    new Float32Array(b, x.tables(3, 0, 0), 1025).set(d.gM); new Float32Array(b, x.tables(4, 0, 0), 1025).set(d.gS);
    x.adv(p(0), p(m), L = p(2 * m), R = p(2 * m + n), d.hops);
  }
  if (d.co) { new Float64Array(b, x.tables(7, 0, 0), 50).set(d.co); x.chain(L, R, n, d.g, d.co.length / 5, d.sr, d.limit ? 1 : 0); }
  d.l.set(new Float32Array(b, L + d.skip * 4, n - d.skip)); if (two) d.r.set(new Float32Array(b, R + d.skip * 4, n - d.skip));
}
let dspGo = null;   // {mod, x}, or false when it can't be used here
const dsp = async () => {
  if (dspGo !== null) return dspGo;
  try { const mod = await WebAssembly.compile(Uint8Array.from(atob(DSP_WASM), c => c.charCodeAt(0)));
    return dspGo = {mod, x: dspTables((await WebAssembly.instantiate(mod, {})).exports)};
  } catch (e) { return dspGo = false; }
};
const DSP_WORKER = `${dspTables.toString()}
${dspRoom.toString()}
${dspPiece.toString()}
let x = null;
onmessage = e => {
  const d = e.data;
  try {
    if (d.mod) { x = dspTables(new WebAssembly.Instance(d.mod, {}).exports); return; }   // (at once: the first piece may already be waiting)
    dspPiece(x, d); postMessage({id: d.id, l: d.l, r: d.r}, d.r ? [d.l.buffer, d.r.buffer] : [d.l.buffer]);
  } catch (err) { postMessage({id: d.id, bad: String(err)}); }
};`;
let crewOff = false, crew = [], crewUrl = null, crewIdle = 0, crewId = 0;
const crewWait = new Map();
function crewUp(mod) {
  clearTimeout(crewIdle);
  if (crew.length) return;
  crewUrl ||= URL.createObjectURL(new Blob([DSP_WORKER], {type: 'application/javascript'}));
  for (let i = 0, n = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 1)); i < n; i++) {
    const w = new Worker(crewUrl);
    w.onmessage = e => { const go = crewWait.get(e.data.id); if (go) { crewWait.delete(e.data.id); go(e.data); } };
    w.onerror = () => { for (const go of crewWait.values()) go({bad: 'worker'}); crewWait.clear(); };
    w.postMessage({mod}); crew.push(w);
  }
}
const crewDown = () => { crew.forEach(w => w.terminate()); crew = []; };   // idle for a while: give the memory back
// job: {gM, gS} (advanced equalizer) and/or {g, co, limit} (volume, bands, limiter); run: seconds each piece starts early, so the
// filters and the limiter have settled by the time its own part begins
async function dspRun(buf, job, run) {
  const D = await dsp(); if (!D || buf.numberOfChannels > 2) return null;
  const H = 1024, len = buf.length, sr = buf.sampleRate, two = buf.numberOfChannels > 1, L = buf.getChannelData(0), R = two ? buf.getChannelData(1) : null;
  const out = new AudioBuffer({length: len, numberOfChannels: buf.numberOfChannels, sampleRate: sr}), oL = out.getChannelData(0), oR = two ? out.getChannelData(1) : null;
  const all = Math.ceil(len / H), pre = Math.ceil(run * sr / H);
  const cut = (ch, from, n) => { const a = new Float32Array(n), x = Math.max(0, from); if (x < len) a.set(ch.subarray(x, Math.max(x, Math.min(len, from + n))), x - from); return a; };   // (silence before the start and after the end)
  const piece = (h, hops) => { const p = Math.min(h, pre), from = (h - p - 1) * H, n = (hops + p + 2) * H; return {...job, sr, hops: hops + p, skip: p * H, l: cut(L, from, n), r: two ? cut(R, from, n) : null}; };
  const put = (d, h, hops) => { const m = Math.min(hops * H, len - h * H); oL.set(d.l.subarray(0, m), h * H); if (two) oR.set(d.r.subarray(0, m), h * H); };
  if (crewOff) {   // no workers here: the same on this page, with breathers
    for (let h = 0; h < all; h += 512) {
      const hops = Math.min(512, all - h), d = piece(h, hops); dspPiece(D.x, d); put(d, h, hops);
      if (!document.hidden) await yieldNow();
    }
    return out;
  }
  try {
    crewUp(D.mod);
    const per = Math.max(64, Math.min(pre ? 900 : 384, Math.ceil(all / crew.length))), at = []; for (let h = 0; h < all; h += per) at.push(h);
    await pool(crew, crew.length, async w => {
      while (at.length) {
        const h = at.shift(), hops = Math.min(per, all - h), d = piece(h, hops), id = d.id = ++crewId;
        put(await new Promise((res, rej) => {
          const t = setTimeout(() => { crewWait.delete(id); rej(new Error('too slow')); }, 15000);
          crewWait.set(id, r => { clearTimeout(t); r.bad ? rej(new Error(r.bad)) : res(r); });
          w.postMessage(d, two ? [d.l.buffer, d.r.buffer] : [d.l.buffer]);
        }), h, hops);
      }
    });
  } catch (e) { crewOff = true; crewDown(); return dspRun(buf, job, run); }
  finally { clearTimeout(crewIdle); crewIdle = setTimeout(crewDown, 20000); }
  return out;
}
const advApplyFast = (buf, spec) => dspRun(buf, advCurves(spec.adv, 2048, buf.sampleRate), 0);
// The normal equalizer's bands as filter numbers (the Web Audio standard's formulas); bands at 0 dB change nothing and are left out
function eqCo(gains, sr) {
  const o = [];
  (gains || []).forEach((db, i) => {
    if (!db) return;
    const w = 2 * Math.PI * EQ_BANDS[i] / sr, k = Math.cos(w), sn = Math.sin(w), A = 10 ** (db / 40); let b0, b1, b2, a0, a1, a2;
    if (i === 0 || i === gains.length - 1) {   // low and high shelf
      const s = i ? -1 : 1, q = Math.sqrt(2 * A) * sn, p = A + 1, m = A - 1;
      b0 = A * (p - s * m * k + q); b1 = s * 2 * A * (m - s * p * k); b2 = A * (p - s * m * k - q); a0 = p + s * m * k + q; a1 = -s * 2 * (m + s * p * k); a2 = p + s * m * k - q;
    } else { const al = sn / 2.8; b0 = 1 + al * A; b1 = a1 = -2 * k; b2 = 1 - al * A; a0 = 1 + al / A; a2 = 1 - al / A; }
    o.push(b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0);
  });
  return o;
}
// The kernel's limiter and equalizer copy what the browser's own audio parts do. Whether they do so on THIS device is measured, once
// per system version: a second of test sound (quiet, loud, very loud) through both. If they don't agree to within 65 dB below the
// music (you can't hear that), the browser's own parts stay in charge.
let chainGood = null;
function chainOk() { return chainGood ||= chainTest(); }
async function chainTest() {
  const D = await dsp(); if (!D) return false;
  const who = navigator.userAgent + '|1', was = readLS('sp-dspcheck'); if (was && was.who === who) return was.ok;
  let ok = false, db = 0;
  try {
    const sr = 44100, n = 44 * 1024, b = new AudioBuffer({length: n, numberOfChannels: 2, sampleRate: sr}), l = b.getChannelData(0), r = b.getChannelData(1);
    for (let i = 0, s = 1; i < n; i++) { s = (s * 16807) % 2147483647; const v = (i / n) ** 2 * (i % 9000 < 6000 ? 1 : .1);
      l[i] = v * (.6 * Math.sin(i * .011) + .3 * Math.sin(i * .21) + .3 * (s / 1073741824 - 1)); r[i] = v * (.7 * Math.sin(i * .019) + .3 * (s / 1073741824 - 1)); }
    const gains = [5, -3, 4, 0, 2, -4, 3, 6, -2, 5], a = await renderNative(b, gains, 1.4), k = await dspRun(b, {g: Math.fround(1.4), co: eqCo(gains, sr), limit: true}, 3);
    let e = 0, p = 0; for (let c = 0; c < 2; c++) { const x = a.getChannelData(c), y = k.getChannelData(c); for (let i = 0; i < n; i++) { e += (x[i] - y[i]) ** 2; p += x[i] * x[i]; } }
    db = 10 * Math.log10(p / e); ok = p > 1 && db > 65;
  } catch (e) { ok = false; }
  writeLS('sp-dspcheck', {who, ok, db: Math.round(db)}); return ok;
}
const canChain = async buf => buf.numberOfChannels <= 2 && buf.sampleRate >= 44100 && buf.sampleRate <= 48000 && await chainOk();
// Apply the advanced equalizer to a whole buffer.
async function advApply(buf, spec) { return await advApplyFast(buf, spec) || advApplyJs(buf, spec); }
async function advApplyJs(buf, spec) {
""")
R("""  const piece = IS_SAFARI ? len : 200000;
  for (let start = 0, o = at * nc; start < len; start += piece) {""", """  const D = nc <= 2 && await dsp();
  if (D) {   // WebAssembly: the same numbers, a piece at a time with a breather now and then
    const n = 65536, x = D.x, p = dspRoom(x, n * 12), q = p + n * 4, w = q + n * 4;
    for (let start = 0, k = 1; start < len; start += n, k++) {
      const m = Math.min(n, len - start), b = x.memory.buffer;
      new Float32Array(b, p, m).set(chans[0].subarray(start, start + m)); if (nc > 1) new Float32Array(b, q, m).set(chans[1].subarray(start, start + m));
      x.pcm(p, nc > 1 ? q : 0, w, m); out.set(new Int16Array(b, w, m * nc), (at + start) * nc);
      if (k % 24 === 0 && !document.hidden) await yieldNow();
    }
    return new Blob([ab], {type: 'audio/wav'});
  }
  const piece = IS_SAFARI ? len : 200000;
  for (let start = 0, o = at * nc; start < len; start += piece) {""")
R("const url = URL.createObjectURL(await toWav(buf));", "const url = wavUrl(await toWav(buf));")
R("const url = URL.createObjectURL(await toWav(head, Math.round(keptDur * sr)));", "const url = wavUrl(await toWav(head, Math.round(keptDur * sr)));")
R("const url = URL.createObjectURL(await toWav(head, plan.total, Math.round(from * sr)));", "const url = wavUrl(await toWav(head, plan.total, Math.round(from * sr)));")
R("""  const b = await decodeSong(await (await fetch(url)).blob());
  return Math.abs(b.duration - expectFrames / sr) <= 2 / Math.min(sr, b.sampleRate);""", """  // (a WAV file says exactly how long it is, so it doesn't have to be decoded again to find out)
  const b = await blobOf(url), v = new DataView(await b.slice(0, 44).arrayBuffer());
  const bytes = v.getUint32(40, true), nc = v.getUint16(22, true), rate = v.getUint32(24, true);
  return b.size === 44 + bytes && rate === sr && Math.abs(bytes / 2 / nc - expectFrames) <= 2;""")
R("""  const P = await prepSong(blob, sid);
  if (!P) return null;
  const sr = P.buf.sampleRate, dur = P.buf.duration;
  if (P.plain || dur < QUICK_SECS + 15) return finishSong(P, sid);           // short or nothing to do: just make it""",
"""  const doneAs = doneKey(sid), P = await prepSong(blob, sid);
  if (!P) return null;
  const sr = P.buf.sampleRate, dur = P.buf.duration, whole = async () => { const u = await finishSong(P, sid); keepDone(sid, doneAs, u); return u; };
  if (P.plain || dur < QUICK_SECS + 15) return whole();                      // short or nothing to do: just make it""")
R("  queueJob(() => finishSong(P, sid), true).then(full => {", "  queueJob(whole, true).then(full => {")
R("async function quickStartUrl(folder, song, startAt) {\n  const sid = song.id, blob", "async function quickStartUrl(folder, song, startAt) {\n  const ready = takeDone(song.id); if (ready) return ready;\n  const sid = song.id, blob")
# live advanced equalizer: the same WebAssembly inside the audio processor
R("""${fft.toString()}
const fftTabs = {};
class""", """${fft.toString()}
const fftTabs = {};
${dspTables.toString()}
${dspRoom.toString()}
class""")
R("""  constructor() {
    super();
    this.N = 2048;""", """  constructor(o) {
    super();
    this.x = null;
    try { const m = o.processorOptions && o.processorOptions.wasm; if (m) {
      const x = dspTables(new WebAssembly.Instance(new WebAssembly.Module(m), {}).exports), p = dspRoom(x, 6144 * 4), b = x.memory.buffer;
      this.W = [new Float32Array(b, p, 2048), new Float32Array(b, p + 8192, 2048), new Float32Array(b, p + 16384, 1024), new Float32Array(b, p + 20480, 1024)];
      this.wM = new Float32Array(b, x.tables(3, 0, 0), 1025).fill(1); this.wS = new Float32Array(b, x.tables(4, 0, 0), 1025).fill(1); this.p = p; this.x = x;
    } } catch (e) { this.x = null; }
    this.N = 2048;""")
R("if (e.data.gM) { this.gM.set(e.data.gM); this.gS.set(e.data.gS); }", "if (e.data.gM) { this.gM.set(e.data.gM); this.gS.set(e.data.gS); if (this.x) { this.wM.set(e.data.gM); this.wS.set(e.data.gS); } }")
R("  reset() { this.fill = 0;", "  reset() { if (this.x) this.x.adv_reset(); this.fill = 0;")
R("""  frame() {
    const {N, H, re,""", """  frame() {
    if (this.x) {
      const {N, H, W, p} = this; W[0].set(this.inL); W[1].set(this.inR);
      this.x.adv_frame(p, p + 8192, p + 16384, p + 20480);
      this.outQ[0].set(W[2], this.qw); this.outQ[1].set(W[3], this.qw); this.qw = (this.qw + H) % this.outQ[0].length;
      this.inL.copyWithin(0, H); this.inR.copyWithin(0, H); this.fill -= H; return;
    }
    const {N, H, re,""")
R("{numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [2]});", "{numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [2],\n        processorOptions: {wasm: await dsp() ? Uint8Array.from(atob(DSP_WASM), c => c.charCodeAt(0)) : null}});")
# one curve calculation per slider step instead of two or three
R("  const {gM, gS} = advCurves(spec.adv, 2048, 44100);\n  let m = 1;", "  const {gM, gS} = curves || advCurves(spec.adv, 2048, 44100);\n  let m = 1;")
R("amp(-advMaxBoostDb(spec) * 0.85)) * volBake()", "amp(-advMaxBoostDb(spec, sr === 44100 ? {gM, gS} : null) * 0.85)) * volBake()")
R("function advMaxBoostDb(spec) {", "function advMaxBoostDb(spec, curves) {")

R("const fxRender = (buf, gains) => isAdv(gains) ? advApply(buf, gains) : render(buf, (ctx, src) => addEq(ctx, src, gains));",
"""const fxRender = async (buf, gains) => isAdv(gains) ? advApply(buf, gains)
  : (await canChain(buf) && await dspRun(buf, {g: 1, co: eqCo(gains, buf.sampleRate), limit: false}, 1)) || render(buf, (ctx, src) => addEq(ctx, src, gains));""")
R("""async function renderChain(buf, gains, g) {
  if (isAdv(gains))""", """async function renderChain(buf, gains, g) {
  if (await canChain(buf)) {
    const adv = isAdv(gains), out = await dspRun(buf, {...(adv ? advCurves(gains.adv, 2048, buf.sampleRate) : {}), g: Math.fround(g), co: eqCo(adv ? null : gains, buf.sampleRate), limit: true}, 3);
    if (out) return out;
  }
  return renderNative(buf, gains, g);
}
async function renderNative(buf, gains, g) {   // the browser's own audio parts
  if (isAdv(gains))""")
# ---------- 11. drawing: only when something changed ----------
R("""    const g = gains[i], p = gainToPos(g);
    c.querySelector('.eqval')""", """    const g = gains[i], p = gainToPos(g); if (c.shown === g) return; c.shown = g;   // only the column that moved
    c.querySelector('.eqval')""")
i = s.index("function drawSpectrum() {"); j = s.index("// ---------- Space bar: play / pause whatever is on screen (PC) ----------")
s = s[:i] + """let spec = null;   // sizes, bars and colour, worked out when the screen opens or changes size
function specSetup() {
  const cv = $('eqSpectrum'), W = cv.width = cv.clientWidth * devicePixelRatio, H = cv.height = cv.clientHeight * devicePixelRatio;
  spec = {cv, ctx: cv.getContext('2d'), W: cv.width, H: cv.height, rate: 0, data: null, at: null, msg: null, last: null};
}
window.addEventListener('resize', () => { spec = null; });
function drawSpectrum() {
  if (!spec || !spec.W) specSetup();
  const {ctx, W, H} = spec, bars = 64;
  if (!analyser || !previewBuf) {
    const msg = eqS().on ? (track ? 'Loading the live sound…' : 'Play a song to see the live sound') : 'Turn the equalizer on to see the live sound';
    if (spec.msg !== msg) {
      spec.msg = msg; spec.last = null; ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = '#888'; ctx.font = `${13 * devicePixelRatio}px -apple-system, sans-serif`; ctx.textAlign = 'center';
      ctx.fillText(msg, W / 2, H / 2 + 4 * devicePixelRatio);
    }
  } else {
    if (spec.rate !== actx.sampleRate || !spec.data || spec.data.length !== analyser.frequencyBinCount) {   // log-spaced bars, like the sliders
      const n = analyser.frequencyBinCount, nyq = actx.sampleRate / 2, lo = Math.log10(25), hi = Math.log10(18000);
      const f = b => Math.pow(10, lo + (hi - lo) * b / bars);
      spec.data = new Uint8Array(n); spec.rate = actx.sampleRate;
      spec.at = Array.from({length: bars}, (_, b) => { const i1 = Math.floor(f(b) / nyq * n); return [i1, Math.min(n, Math.max(i1 + 1, Math.ceil(f(b + 1) / nyq * n)))]; });
    }
    const {data, at} = spec, bw = W / bars, now_ = new Uint8Array(bars); analyser.getByteFrequencyData(data);
    for (let b = 0; b < bars; b++) { let m = 0; for (let k = at[b][0]; k < at[b][1]; k++) if (data[k] > m) m = data[k]; now_[b] = m; }
    const accent = S().accent, last = spec.last;
    if (!last || last.accent !== accent || now_.some((m, b) => m !== last.m[b])) {
      ctx.clearRect(0, 0, W, H); ctx.fillStyle = accent; ctx.globalAlpha = 0.85;
      for (let b = 0; b < bars; b++) { const h = now_[b] / 255 * H; if (h) ctx.fillRect(b * bw + 1, H - h, bw - 2, h); }
      ctx.globalAlpha = 1; spec.last = {m: now_, accent}; spec.msg = null;
    }
  }
  specRaf = $('eq').classList.contains('on') ? requestAnimationFrame(drawSpectrum) : null;
}

""" + s[j:]
R("  if (!specRaf) drawSpectrum();", "  spec = null; if (!specRaf) drawSpectrum();")
R("""function ceDraw() {
  const c""", """function ceDraw() {
  // 60 times a second while the editor is open, but drawn only when something in the picture changed
  const key = `${ce.t}|${ce.pps}|${ce.W}|${ce.H}|${ce.dur}|${S().accent}|${ce.sel ? ce.sel.kind + ce.sel.i : ''}|${ce.b}|${ce.skip}`;
  if (ce.drawn === key && ce.drawnPeaks === ce.peaks) return;
  ce.drawn = key; ce.drawnPeaks = ce.peaks;
  const c""")
R("  ce.dpr = window.devicePixelRatio || 1;", "  ce.drawn = null; ce.dpr = window.devicePixelRatio || 1;")
R("""function teDraw() {
  const c""", """function teDraw() {
  const key = `${te.t}|${te.pps}|${te.W}|${te.H}|${te.dur}|${S().accent}|${te.sel}|${te.del}|${te.times}|${[...te.multi]}`;   // (see ceDraw)
  if (te.drawn === key && te.drawnPeaks === te.peaks && te.drawnLines === te.lines) return;
  te.drawn = key; te.drawnPeaks = te.peaks; te.drawnLines = te.lines;
  const c""")
R("  te.dpr = window.devicePixelRatio || 1;", "  te.drawn = null; te.dpr = window.devicePixelRatio || 1;")
R("""  const order = te.times.map((t, i) => [t, i]).filter(([t]) => t !== null);
  for (const row of rows) {
    const i = Number(row.dataset.i), t = te.times[i], chip = row.querySelector('.te-chip');
    const prev = order.filter(([, j]) => j < i).at(-1), outOfOrder = t !== null && prev && prev[0] > t;
    chip.textContent""", """  let before = null;   // the last set time above this line
  for (const row of rows) {
    const i = Number(row.dataset.i), t = te.times[i], chip = row.querySelector('.te-chip');
    const outOfOrder = t !== null && before !== null && before > t; if (t !== null) before = t;
    const sig = `${t}|${te.del}|${outOfOrder}|${i === te.sel}|${i === te.listNow}|${te.multi.has(i)}`; if (row.sig === sig) continue; row.sig = sig;
    chip.textContent""")
# lyrics screen
R("""    box.appendChild(d);
  });
  lyrTick(true);
}
function lyrTick(force) {""", """    box.appendChild(d);
  });
  lyrEls = [...box.querySelectorAll('.ly-line')];
  lyrTick(true);
}
let lyrEls = [], lyrBar = '', lyrTxt = '', lyrLen = '';   // the lines on screen, and what the bar shows now
function lyrTick(force) {""")
R("""    $('lySeek').max = dur || 1; $('lySeek').value = Math.min(dur || 0, pos); $('lyNow').textContent = fmt(pos); $('lyLen').textContent = fmt(dur); }""",
"""    const bar = Math.floor(pos * 4) + '|' + dur, a = fmt(pos), b = fmt(dur);   // the bar moves 4 times a second, not 60
    if (force || bar !== lyrBar) { lyrBar = bar; $('lySeek').max = dur || 1; $('lySeek').value = Math.min(dur || 0, pos); }
    if (force || a !== lyrTxt) $('lyNow').textContent = lyrTxt = a;
    if (force || b !== lyrLen) $('lyLen').textContent = lyrLen = b; }""")
R("""  lyrIdx = i;
  const els = $('lyLines').querySelectorAll('.ly-line');
  els.forEach((el, k) => { el.classList.toggle('past', k < i); el.classList.toggle('now', k === i); });""", """  const was = lyrIdx; lyrIdx = i;
  const lo = force || was < -1 ? 0 : Math.max(0, Math.min(was, i)), hi = force || was < -1 ? lyrEls.length : Math.min(lyrEls.length, Math.max(was, i) + 1);
  for (let k = lo; k < hi; k++) { const el = lyrEls[k]; el.classList.toggle('past', k < i); el.classList.toggle('now', k === i); }   // only the lines in between changed""")
R("  const els = $('lyLines').querySelectorAll('.ly-line'), el = els[Math.max(0, lyrIdx)];", "  const el = lyrEls[Math.max(0, lyrIdx)];")
