# ===== 1.26.1.15: speed. The features added since 1.26.1.5 were timed (bench/speed.js); this makes the slow ones fast. =====
import json as _j
# ---- the kernels' bigger tables (only filled in where they're used)
R("function dspRoom(x, bytes) {", """function dspBig(x) {   // tables for the bigger transforms (measuring a song, changing the speed)
  if (x.bigDone === undefined) { const r = new Float32Array(x.memory.buffer, x.big(0), 12288), i = new Float32Array(x.memory.buffer, x.big(1), 12288);
    for (let n = 4; n <= 8192; n *= 2) for (let w = 0; w < 3; w++) for (let k = 0; k < n / 4; k++) { const a = 2 * Math.PI * k * (w + 1) / n, at = 3 * n / 4 + w * n / 4 + k; r[at] = Math.cos(a); i[at] = -Math.sin(a); }
    x.bigDone = 1; }
  return x;
}
function dspWin(x, n) { const w = new Float32Array(x.memory.buffer, x.big(2), n); for (let i = 0; i < n; i++) w[i] = .5 - .5 * Math.cos(2 * Math.PI * i / n); }
function dspRoom(x, bytes) {""")
R("return dspGo = {mod, x: dspTables((await WebAssembly.instantiate(mod, {})).exports)};", "return dspGo = {mod, x: dspTables({...(await WebAssembly.instantiate(mod, {})).exports})};")
# ---- measuring a song
R("  for (let j = 0; j < F; j++) {\n    const at = Math.max(0, Math.round((buf.length - N) * (F > 1 ? j / (F - 1) : .5))), p = new Float64Array(60); let ear = 0;\n",
"""  const D = await dsp(), x = D && dspBig(D.x);
  const edge = [...Array(31)].map((_, t) => Math.min(N / 2, Math.max(1, Math.ceil(31.25 * 2 ** ((t - 1.5) / 3) * N / sr))));   // band t starts at the first k with T[k] = t
  const spot0 = j => Math.max(0, Math.round((buf.length - N) * (F > 1 ? j / (F - 1) : .5)));
  if (x) for (let j = 0; j < F;) {   // WebAssembly: a few moments at a time, then a breather
    dspWin(x, N); const m = dspRoom(x, N * 8 + 1024) + 63 & ~63, b = x.memory.buffer, l = new Float32Array(b, m, N), r = new Float32Array(b, m + N * 4, N), out = new Float64Array(b, m + N * 8, 60); new Int32Array(b, m + N * 8 + 512, 31).set(edge);
    for (const stop = Math.min(F, j + 40); j < stop; j++) {
      const at = spot0(j), n = Math.min(N, buf.length - at); if (n < N) { l.fill(0); r.fill(0); } l.set(L.subarray(at, at + n)); r.set(R.subarray(at, at + n));
      x.even(m, m + N * 4, m + N * 8 + 512, m + N * 8); const p = Float64Array.from(out); let ear = 0;
      for (let t = 0; t < 30; t++) ear += (p[t] += 1e-9) * EVEN_EAR[t] + (p[30 + t] += 1e-9) * EVEN_EAR[t];
      got.push({p, ear});
    }
    if (j < F && !document.hidden) await yieldNow();
  } else for (let j = 0; j < F; j++) {
    const at = spot0(j), p = new Float64Array(60); let ear = 0;
""")
# ---- the song unpacked a moment ago is used again, as long as the browser still has it (this never keeps it in memory by itself)
R("async function decodeSong(blob) {", """let rawSong = null;   // {key, ref}
async function decodeOf(blob, sid) {   // decodeSong for a whole song
  const key = [sid, blob.size, ((lib && lib.audio_rev) || {})[sid] || ''].join('|'), had = rawSong && rawSong.key === key && rawSong.ref.deref(); if (had) return had;
  const buf = await decodeSong(blob); if (window.WeakRef) rawSong = {key, ref: new WeakRef(buf)}; return buf;
}
async function decodeSong(blob) {""")
R("  let buf = await decodeSong(blob);\n  if (buf.duration > PROCESS_MAX", "  let buf = await (S().trans === 'fade' ? decodeSong(blob) : decodeOf(blob, sid));   // (fading changes the samples: not on a shared copy)\n  if (buf.duration > PROCESS_MAX")
CUT("      let buf = await decodeSong(await songBlob(folder, song));\n      const k = skipOf(sid), rg = k ? keepRanges(k, buf.duration) : null;\n      if (rg) buf = cutBuffer(buf, rg);   //", " the same timeline as the playing file", "      let buf = await decodeOf(await songBlob(folder, song), sid);\n      const k = skipOf(sid), rg = k ? keepRanges(k, buf.duration) : null;\n      if (rg) buf = cutBuffer(buf, rg);   //")
R("      let buf = await decodeSong(await songBlob(folder, song));\n", "      let buf = await decodeOf(await songBlob(folder, song), sid);\n")
R("  if (mode === 'normal') return buf;\n", "  if (mode === 'normal') return buf;\n  if (rawSong && rawSong.ref.deref() === buf) rawSong = null;   // (it's about to be changed)\n")
# ---- waveforms: WebAssembly, in pieces; and from the finished file when there is one
R("    blob = await blobOf(url);\n    if (url !== reuse) freeUrl(url);", "    blob = await blobOf(url); if (wavData.has(url)) file = await wavInfo(url, blob);   // (made by the app: nothing to unpack)\n    if (url !== reuse) freeUrl(url);")
R("  let blob, buf, ranges = null;\n", "  let blob, buf, file = null, ranges = null;\n")
R("  try { buf = await decodeSong(blob); } catch (e) { $('teLoading')", "  let pk; try { if (!file) buf = await decodeSong(blob); pk = await cePeaks(file || buf); } catch (e) { $('teLoading')")
R("te.dur = buf.duration; te.peaks = cePeaks(buf); buf = null;", "te.dur = file ? file.frames / file.sr : buf.duration; te.peaks = pk; buf = null;")
R("function cePeaks(buf) {\n  const rate = ce.rate, sr = buf.sampleRate, n = Math.ceil(buf.duration * rate), per = sr / rate;\n", """async function cePeaks(buf) {   // buf: the samples, or a finished song {blob, nc, sr, frames}
  const rate = ce.rate, file = !!buf.blob, sr = file ? buf.sr : buf.sampleRate, len = file ? buf.frames : buf.length, n = Math.ceil(len / sr * rate), per = sr / rate, D = (file || buf.numberOfChannels <= 2) && await dsp();
  if (D || file) {
    const out = new Float32Array(n), x = D && D.x, two = !file && buf.numberOfChannels > 1, B = file ? 8000 : 280; let max = 0, t = performance.now();
    for (let i = 0; i < n; i += B) {
      const e = Math.min(n, i + B), a = Math.floor(i * per), b = Math.min(len, Math.floor(e * per) + 1), m = b - a;
      if (file) {   // (read a few MB at a time)
        const s = new Int16Array(await buf.blob.slice(44 + a * buf.nc * 2, 44 + b * buf.nc * 2).arrayBuffer());
        if (x) { const p = dspRoom(x, s.length * 2 + 64 + (e - i) * 4) + 63 & ~63, q = p + s.length * 2 + 3 & ~3; new Int16Array(x.memory.buffer, p, s.length).set(s); x.peaks16(p, buf.nc, a, len, per, i, e, q); out.set(new Float32Array(x.memory.buffer, q, e - i), i); }
        else for (let k = i; k < e; k++) { let v = 0; for (let j = (Math.floor(k * per) - a) * buf.nc, z = (Math.min(len, Math.floor((k + 1) * per)) - a) * buf.nc; j < z; j++) { const w = s[j] < 0 ? -s[j] : s[j]; if (w > v) v = w; } out[k] = v / 32768; }
      } else {
        const p = dspRoom(x, m * 8 + 64 + (e - i) * 4) + 63 & ~63, q = p + m * 4, o = q + (two ? m * 4 : 0), M = x.memory.buffer;
        new Float32Array(M, p, m).set(buf.getChannelData(0).subarray(a, b)); if (two) new Float32Array(M, q, m).set(buf.getChannelData(1).subarray(a, b));
        x.peaks(p, two ? q : 0, a, len, per, i, e, o); out.set(new Float32Array(M, o, e - i), i);
        if (performance.now() - t > 8 && !document.hidden) { await yieldNow(); t = performance.now(); }
      }
    }
    for (let i = 0; i < n; i++) if (out[i] > max) max = out[i];
    if (max > 0) for (let i = 0; i < n; i++) out[i] /= max;
    return out;
  }
""")
# ---- the ✂ and A–B editor
R("async function openSkip(s, loop = false) {", """const wavInfo = async (base, blob) => { const v = new DataView(await blob.slice(0, 44).arrayBuffer()), nc = v.getUint16(22, true); return {base, blob, nc, sr: v.getUint32(24, true), frames: Math.floor((blob.size - 44) / 2 / nc)}; };
const pics = new Map();   // the waveforms of the last few songs (200 KB each): opening the editor again shows it at once
function picKeep(k, v) { pics.delete(k); pics.set(k, v); if (pics.size > 6) pics.delete(pics.keys().next().value); }
async function openSkip(s, loop = false) {""")
R("""  let blob, buf;
  try { blob = await songBlob(null, s); } catch (e) { $('ceLoading').textContent = "Couldn't load""", """  let blob, buf, info = null; const done = !skipOf(s.id) && S().trans === 'normal' && doneSongs.get(doneKey(s.id)), pic = doneKey(s.id), same = () => ce.song === s && ce.loop === loop && $('cutEd').classList.contains('on');
  // Already finished with exactly your sound settings (it's playing, or was just now)? Then that file is what you'd hear here: nothing to unpack or process.
  if (done && wavData.has(done.url)) try { info = await wavInfo(done.url, wavData.get(done.url)); } catch (e) { info = null; }
  const plain = !info && !songGains(s.id) && !S().leveling && volBake() * songVol(s.id) === 1;   // (no sound settings: the file itself is what you hear)
  if (info) { if (!pics.has(pic)) picKeep(pic, {peaks: await cePeaks(info), dur: info.frames / info.sr}); blob = info.blob; if (loop) pieceSrc = info; if (!same()) return; }
  if (!info) try { blob = await songBlob(null, s); } catch (e) { $('ceLoading').textContent = "Couldn't load""")
R("""  try { buf = await decodeSong(blob); } catch (e) { $('ceLoading').textContent = "This song couldn't be read."; return; }
  if (ce.song !== s || !$('cutEd').classList.contains('on')) return;
""", """  if (!same()) return;
  const known = info || plain ? pics.get(pic) : null;
  if (!known) try { buf = await decodeOf(blob, s.id); } catch (e) { $('ceLoading').textContent = "This song couldn't be read."; return; }
  if (!same()) return;
""")
R("  let heard = null;\n  try {\n    const gains = songGains(s.id), k0", "  let heard = null;\n  if (!known && !plain) try {\n    const gains = songGains(s.id), k0")
R("  } catch (e) { heard = null; }\n  if (ce.song !== s || !$('cutEd').classList.contains('on')) return;\n  if (heard) { buf = heard; blob = await toWav(heard); }\n  ce.dur = buf.duration; ce.peaks = cePeaks(buf); buf = null;\n",
"""  } catch (e) { heard = null; }
  if (!same()) return;
  if (heard) { buf = heard; blob = await toWav(heard); }
  const peaks = known ? known.peaks : await cePeaks(buf), W = info || (heard ? await wavInfo('', blob) : null); if (!same()) return;
  ce.dur = known ? known.dur : buf.duration; ce.peaks = peaks; picKeep(pic, {peaks, dur: ce.dur});
  if (loop && !info && track && track.sid === s.id) pieceWarm(plain ? buf : null); buf = null;   // so the part is ready the moment you tap Finish
""")
R("  ce.peaks = null; waveClear(ceWave); $('cutEd').classList.remove('on');\n", "  ce.peaks = null; waveClear(ceWave); $('cutEd').classList.remove('on');\n  setTimeout(() => { if (!LP) pieceSrc = null; });   // (cancelled: nothing stays in memory)\n")
# one picture per strip instead of 160 little ones
R("const h = Math.max(1, Math.pow(m, 0.7) * half); g.fillRect(x, half - h, 2, h * 2);\n  }\n", "const h = Math.max(1, Math.pow(m, 0.7) * half); g.rect(x, half - h, 2, h * 2);\n  }\n  g.fill();\n")
# ---- ✂ editor: Play sounds like the finished song (before: it looked 60 times a second whether a cut was reached, then jumped: 0.1 s late)
R("ce.peaks = peaks; picKeep(pic, {peaks, dur: ce.dur});", "ce.peaks = peaks; picKeep(pic, {peaks, dur: ce.dur}); ce.blob = blob; ce.wav = W;")
R("palette: false, loop, gone: []});\n", "palette: false, loop, gone: []}); cePreDrop();\n")
R("  ce.peaks = null; waveClear(ceWave); $('cutEd').classList.remove('on');\n", "  cePreDrop(); ce.peaks = null; waveClear(ceWave); $('cutEd').classList.remove('on');\n")
CUT("function ceStartPlay() {", "const stopPreviewClip = ceStopPlay;", """function ceStartPlay() {
  if (!ce.audio || !ce.peaks) return;
  if (ce.t >= ce.dur - 0.05) ce.t = ce.b[0];
  ce.playFrom = ce.t; ce.want = false; const F = ce.pre && ce.pre.key === cePreKey() ? ce.pre : null;
  if (F !== ce.file || ce.audio.error) ceLoad(F, ce.t); else if (ce.goTo !== null) ce.goTo = ce.t; else ceSeek(ce.t);
  ce.audio.playbackRate = 1; ce.want = true; cePlayNow();
}
function cePlayNow() {   // (loading another version cancels a play that hadn't begun yet: only the newest one counts)
  const job = ce.playJob = {};
  ce.audio.play().then(() => { if (ce.playJob === job) { ce.playing = true; ceShow(); } }).catch(() => { if (ce.playJob === job && !(ce.audio && ce.audio.error && ce.tries < 3)) { ce.want = ce.playing = false; toast("Couldn't play. Tap ▶ again."); ceShow(); } });
}
function ceStopPlay() { ce.want = false; ce.playJob = null; if (ce.audio) ce.audio.pause(); ce.playing = false; }
// The song without the parts that are cut, joined exactly like the finished one (4 ms fades). It's only a list of pieces of the song's samples, so
// making it takes a few ms and hardly any memory. Made while you're not touching anything, so it's there when you press Play; until then
// (and for songs over 12 minutes) Play jumps over the cuts in the whole song.
function cePlan(t) {   // what plays: the parts that stay, and the one you start in
  const N = ceN(), out = []; for (const [x, y, on] of [[0, ce.b[0], false], ...ce.skip.slice(0, N).map((no, i) => [ce.b[i], ce.b[i + 1], !no]), [ce.b[N], ce.dur, false]]) {
    if (y - x < 0.0005 || !(on || t >= x && t < y)) continue;
    const last = out.at(-1); if (last && x - last[1] < 0.0005) last[1] = y; else out.push([x, y]); }
  return out;
}
const cePreKey = () => JSON.stringify(cePlan(ce.want ? ce.playFrom : ce.t));
const ceSeek = t => { ce.audio.currentTime = ce.file ? toCutTime(ce.file.ranges, t) : t; };
function ceLoad(F, t, tries = 0) {   // F: a cut version, null = the whole song
  const a = ce.audio; ce.file = F; ce.goTo = t; ce.tries = tries;
  a.onloadedmetadata = () => { a.onloadedmetadata = null; const g = ce.goTo; ce.goTo = null; if (g !== null) ceSeek(g); };
  a.onerror = () => {   // a file that won't load (seen when versions follow each other quickly): again, and otherwise the whole song
    if (ce.audio !== a || ce.file !== F) return; const g = ce.goTo === null ? ce.t : ce.goTo;
    if (tries < 2) setTimeout(() => { if (ce.audio === a && ce.file === F && a.error) ceLoad(F, ce.goTo === null ? g : ce.goTo, tries + 1); }, 60);
    else if (F) ceLoad(null, g); else { ce.tries = 3; if (ce.want) { ce.want = ce.playing = false; toast("Couldn't play. Tap ▶ again."); ceShow(); } }
  };
  a.src = F ? F.url : ce.url; if (ce.want) cePlayNow(); else a.load();
}
function cePreDrop() { clearTimeout(ce.preT); if (ce.pre) URL.revokeObjectURL(ce.pre.url); if (ce.mp3) URL.revokeObjectURL(ce.mp3); Object.assign(ce, {pre: null, file: null, goTo: null, preFor: '', wav: null, wavJob: null, blob: null, mp3: null}); }
function cePreWatch() {   // every frame: did what should play change?
  if (ce.loop || !ce.audio || ceDrag) return;
  const t = ce.want ? ce.playFrom : ce.t, k = ce.b.join() + ce.skip.join() + (t < ce.b[0] ? 'start' : t >= ce.b[ceN()] ? 'end' : ceSegAt(t)); if (k === ce.preFor) return;
  ce.preFor = k; clearTimeout(ce.preT); ce.preT = setTimeout(() => cePreMake().catch(e => console.warn('No cut version for the editor', e)), 100);
}
async function cePreMake() {
  const key = cePreKey(), ranges = JSON.parse(key), old = ce.pre, song = ce.song, job = ce.preJob = {}, ok = () => ce.preJob === job && ce.song === song && ce.audio && ce.peaks && !ce.loop;
  if (!ok() || (ce.file ? ce.file.key : '') === key) return;
  if (ranges.length < 2) { if (ce.file) ceLoad(null, ce.t); ce.pre = null; if (old) URL.revokeObjectURL(old.url); return; }   // nothing to jump over
  if (ce.dur > 720) return;
  if (!ce.wav) { const w = await (ce.wavJob ||= decodeOf(ce.blob, song.id).then(toWav).then(b => wavInfo('', b))); if (!ok()) return; if (!ce.wav) { ce.wav = w; ce.mp3 = ce.url; ce.url = URL.createObjectURL(w.blob); } }   // (from here on the whole song is played from these samples too, never from the MP3)
  const {blob, nc, sr, frames} = ce.wav, at = i => 44 + i * nc * 2, bits = [], F4 = Math.round(sr * 0.004), lag = ce.blob === blob ? Math.floor(sr * 0.006) : 0; let n = 0;   // (lag: the limiter hands the sound on 6 ms later, so that's where the cuts are in a processed song)
  for (const [x, y] of ranges) {
    const a = x > 0 ? Math.round(x * sr) + lag : 0, b = Math.min(frames, Math.round(y * sr) + lag), f = Math.min(F4, (b - a) >> 1); if (b <= a) continue; n += b - a;
    const h = new Int16Array(await blob.slice(at(a), at(a + f)).arrayBuffer()), z = new Int16Array(await blob.slice(at(b - f), at(b)).arrayBuffer());
    for (let j = 0; j < f; j++) for (let c = 0; c < nc; c++) { if (a > 0) h[j * nc + c] *= j / f; if (b < frames) z[(f - 1 - j) * nc + c] *= j / f; }
    bits.push(h, blob.slice(at(a + f), at(b - f)), z);
  }
  if (!ok() || key !== cePreKey()) return;
  const head = new DataView(await blob.slice(0, 44).arrayBuffer()), bytes = n * nc * 2; head.setUint32(4, 36 + bytes, true); head.setUint32(40, bytes, true);
  if (!ok() || key !== cePreKey()) return;
  ce.pre = {key, ranges, url: URL.createObjectURL(new Blob([head.buffer, ...bits], {type: 'audio/wav'}))};
  ceLoad(ce.pre, ce.t); if (old) URL.revokeObjectURL(old.url);
}
""")
R("  let t = a.currentTime;\n  if (a.ended || t >= ce.dur - 0.02) { ceStopPlay(); ce.t = ce.dur; return; }", "  if (ce.goTo !== null) return;   // on its way to the right spot\n  const F = ce.file; let t = F ? toOrigTime(F.ranges, a.currentTime) : a.currentTime;\n  if (a.ended || t >= ce.dur - 0.02) { ceStopPlay(); ce.t = F ? F.ranges.at(-1)[1] : ce.dur; return; }")
R("  if (t < ce.b[0] && !inSame(0, ce.b[0])) {", "  if (!F && t < ce.b[0] && !inSame(0, ce.b[0])) {")
R("    a.currentTime = t = ce.b[j];\n  }\n  ce.t = t;", "    t = ce.b[j]; if (!F) a.currentTime = t;   // (the cut version has nothing to jump over)\n  }\n  ce.t = t;")
R("    ceDraw();\n    ce.raf = requestAnimationFrame(tick);", "    cePreWatch(); ceDraw();\n    ce.raf = requestAnimationFrame(tick);")
# ---- A–B: the song's samples stay ready during a session, and are got ready before they're needed
CUT("async function pieceSource(base) {", "function piecePlan(", """let pieceGet = null;   // {base, p}: being made
async function pieceSource(base, buf) {   // the song as plain samples (buf: when it's already unpacked)
  if (pieceSrc && pieceSrc.base === base) return pieceSrc;
  if (pieceGet && pieceGet.base === base) return pieceGet.p;
  const me = pieceGet = {base, p: (async () => {
    let blob = wavData.get(base); if (!blob) { blob = buf || await blobOf(base); blob = await toWav(buf || (track ? await decodeOf(blob, track.sid) : await decodeSong(blob))); }
    return wavInfo(base, blob);
  })()};
  try { const r = await me.p; if (pieceGet === me && (LP || $('cutEd').classList.contains('on'))) pieceSrc = r; return r; } finally { if (pieceGet === me) pieceGet = null; }
}
// WHY: every change of speed used to unpack the whole song again. Now that's done once, while you're still in the editor or
// reaching for the speed slider, and it's kept until the session ends or the song changes (songs of up to 12 minutes).
const pieceKeep = p => p && p.blob.size < 130e6;
function pieceWarm(buf) {
  const base = held ? held.url : currentUrl; if (!base || !track || (quick && quick.url === base) || (track.duration || 0) > 720) return;
  pieceSource(base, buf).catch(() => {}); dsp().then(() => { if (LP) stretchUp(); });
}
""")
R("  if (!w0) { pieceSrc = null; const was", "  if (!w0) { if (pieceSrc && (pieceSrc.base !== base || !pieceKeep(pieceSrc))) pieceSrc = null; const was")
# less than 0.05 s before B the next piece starts at A: it's ready before B now, so don't wait for B (the song itself hardly moves at these speeds)
R("  if (rem <= 0.012) {\n    if (part)", "  if (rem <= 0.012 || R && !pieceOn && piece && piece.base === currentUrl && !piece.whole && t >= b - 0.055 && t >= piece.to && piece.from <= R.a + 0.01) {\n    if (part)")
R("  if (quickly && f !== 1 && P > 25)", "  if (quickly && f !== 1 && P > 45)")
R("  LP = null; saveLP(); partDelete(); pieceSrc = null;", "  LP = null; saveLP(); partDelete(); pieceSrc = null; stretchDown();")
R("$('lpSpeed').onclick = () => { haptic();", "$('lpSpeed').onclick = () => { haptic(); pieceWarm();")
R("function setLpSpeed(v, ms = 300) {", "function setLpSpeed(v, ms = 150) {")
R("LP.speed = v; lpSpeedShow(); applyRate(); pieceSoon(300); };", "LP.speed = v; lpSpeedShow(); applyRate(); pieceSoon(150); };")
# the worker: the kernels when they work here, else the JavaScript version as before
R("function stretchWorker() {\n  let N = 0,", """function stretchFast(x, d) {
  const {pcm, nc, at, n, f, pitch} = d, total = pcm.length / nc, out = Math.max(1, Math.round(n / f)), cut = Math.min(1, 1 / f), half = Math.ceil(8 / cut), H = Math.ceil((half + 1) / 4) * 4, taps = 2 * H, steps = Math.ceil(16384 / half);
  const p = dspRoom(x, pcm.length * 2 + out * nc * 2 + (pitch ? 0 : steps * taps * 4) + 256) + 63 & ~63, o = p + pcm.length * 2 + 63 & ~63, tb = o + out * nc * 2 + 63 & ~63, M = x.memory.buffer;
  new Int16Array(M, p, pcm.length).set(pcm);
  if (pitch) { const N = f < 1 ? 4096 : 2048; dspWin(x, N); x.vocoder(p, nc, total, at, f, o, out, N); }
  else {
    const T = new Float32Array(M, tb, steps * taps);
    for (let s = 0; s < steps; s++) for (let k = 0; k < taps; k++) { const d = Math.abs(k - H + 1 - s / steps), y = Math.PI * d * cut; T[s * taps + k] = d > half ? 0 : (d === 0 ? 1 : Math.sin(y) / y) * (.5 + .5 * Math.cos(Math.PI * d / half)); }
    x.resample(p, nc, total, at, f, o, out, tb, taps, steps);
  }
  return new Int16Array(M, o, out * nc).slice();
}
function stretchWorker() {
  let x = null, N = 0,""")
R("  self.onmessage = e => {\n    const {id, pcm, nc, at, n, f, pitch} = e.data,", """  self.onmessage = e => {
    if (e.data.mod) { try { x = dspBig(new WebAssembly.Instance(e.data.mod, {}).exports); } catch (err) { x = null; } return; }
    if (x && e.data.nc <= 2) try { const r = stretchFast(x, e.data); postMessage({id: e.data.id, pcm: r}, [r.buffer]); return; } catch (err) { x = null; }   // (went wrong: the slow way from here on)
    const {id, pcm, nc, at, n, f, pitch} = e.data,""")
CUT("function stretchStop() {", "// The equalizer screens play a live version", """// Something still being made that nobody wants any more: a short bit is quicker to finish than to start the worker again.
function stretchStop() { if (!stretchWait.size) return; const w = [...stretchWait.values()]; stretchWait.clear(); if (stretcher && w.some(j => j[2] > 30)) stretchDown(); for (const [, no] of w) no(new Error('stopped')); }
function stretchDown() { if (stretcher && !stretchWait.size) { stretcher.terminate(); stretcher = null; } }   // gives its memory back
function stretchUp() {
  if (stretcher) return;
  stretcher = new Worker(URL.createObjectURL(new Blob([[dspBig, dspWin, dspRoom, stretchFast].join('\\n') + '\\n(' + stretchWorker + ')()'], {type: 'application/javascript'})));
  if (dspGo) stretcher.postMessage({mod: dspGo.mod});   // (always after dsp())
  stretcher.onmessage = e => { const w = stretchWait.get(e.data.id); stretchWait.delete(e.data.id); if (w) w[0](e.data); };
  stretcher.onerror = e => { for (const w of stretchWait.values()) w[1](new Error(e.message)); stretchWait.clear(); stretcher = null; };
}
function stretch(job) {
  return new Promise((ok, no) => { const id = ++stretchId; stretchWait.set(id, [ok, no, job.n / job.f / 44100]);
    dsp().then(() => { if (!stretchWait.has(id)) return; stretchUp(); stretcher.postMessage({...job, id}, [job.pcm.buffer]); }).catch(no); });
}
""")
R("const APP_VERSION = '2026.12.31.2'", "const APP_VERSION = '2026.12.31.3'"); R("const APP_NAME = '1.26.1.14 BETA'", "const APP_NAME = '1.26.1.15 BETA'")
_n16 = {"v": "1.26.1.15 BETA", "name": "The new features, faster", "items": [
 {"t": "A–B: a new speed is heard much sooner.", "d": "The song was unpacked again for every change. Now that happens once, before you need it, and the speed change itself is worked out about 8 times faster."},
 {"t": "A–B and ✂ editor: opens much sooner for the song that's playing, with the equalizer or even volumes on.", "d": "It used to process the whole song again first. Opening the same song again is quicker too."},
 {"t": "✂ editor: Play now sounds exactly like the finished song.", "d": "You used to hear about 0.1 s of each cut part before it jumped. Now the join is seamless, as it already was in the player."},
 {"t": "Even out song volumes: measuring a new song no longer holds up the screen.", "d": ""},
 {"t": "Going from the regular to the advanced equalizer is quicker.", "d": "The song isn't unpacked a second time when it was only just used."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n16, ensure_ascii=False) + "]; patchNotes = () => all;")
