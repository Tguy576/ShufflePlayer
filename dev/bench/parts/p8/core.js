
// =====================================================================
//  A–B session: the player that only plays the part between your two spots.
//  LP is the session (null = the normal player). It's kept on this device, so
//  it's still there after closing the app; only "End Session" ends it.
//  Spots are in the song's own time, whatever has been cut out of it.
// =====================================================================
let LP = readLS('sp-loop');            // {speed, spots: {song: [a, b]}}; b null = the end of the song
if (LP && (typeof LP.speed !== 'number' || !LP.spots)) LP = null;
const saveLP = () => { if (LP) writeLS('sp-loop', LP); else try { localStorage.removeItem('sp-loop'); } catch (e) {} };
const curSpeed = () => LP ? LP.speed : ((st && st.settings.speed) || 1);
// WHY "pieces": players only sound right between about 0.25x and 2x (Chrome refuses less than 0.0625x, others go silent), and they
// leave a small gap when they jump back. So for other speeds, and for short loops, the part is made into a sound file of its
// own: already slowed down or sped up, and repeated many times in a row, so the loop has no gap. The player's clock is
// translated below, so the rest of the app always sees the song's normal time.
const PIECE_LO = 0.25, PIECE_HI = 2, nat = {};
for (const k of ['src', 'currentTime', 'duration', 'playbackRate']) nat[k] = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, k);
let piece = null, pieceOn = false, pieceNext = null;   // {url, base, f, pitch, whole, ra, rb, from, to, reps, dur}
const pieceLen = p => (p.to - p.from) / p.f;           // seconds in the file for one time through
Object.defineProperty(audio, 'src', {configurable: true, get() { return nat.src.get.call(audio); }, set(u) {
  pieceOn = pieceCovers(u, resumeAt); nat.src.set.call(audio, pieceOn ? piece.url : u);
}});
Object.defineProperty(audio, 'duration', {configurable: true, get() { const d = nat.duration.get.call(audio); return pieceOn && d ? piece.dur : d; }});
Object.defineProperty(audio, 'playbackRate', {configurable: true, get() { return nat.playbackRate.get.call(audio) * (pieceOn ? piece.f : 1); },
  set(r) { nat.playbackRate.set.call(audio, r / (pieceOn ? piece.f : 1)); }});
Object.defineProperty(audio, 'currentTime', {configurable: true, get() {
  const n = nat.currentTime.get.call(audio); if (!pieceOn) return n;
  if (!n) return audio.readyState < 1 || aimAt ? 0 : piece.from;
  return piece.from + (n % pieceLen(piece)) * piece.f;
}, set(t) {
  if (!pieceOn) { nat.currentTime.set.call(audio, t); return; }
  if (t < piece.from - 0.01 || t >= piece.to - 0.001) { pieceMove(t); return; }
  const P = pieceLen(piece), rep = Math.floor(nat.currentTime.get.call(audio) / P);
  nat.currentTime.set.call(audio, Math.min(rep, piece.reps - 1) * P + Math.max(0, t - piece.from) / piece.f);
}});
// The part to repeat, in the playing file's time.
function loopNow() {
  const p = LP && track && LP.spots[track.sid]; if (!p) return null;
  const r = sourceRanges(), at = t => r ? toCutTime(r, t) : t;
  return {a: r ? at(p[0]) : Math.max(p[0], skipStart(track.sid)), b: p[1] === null ? Infinity : at(p[1])};
}
const loopFrom = sid => { const R = loopNow(); return R ? R.a : skipStart(sid); };
function inLoop(t) { const R = loopNow(); return R ? Math.max(R.a, Math.min(t, R.b - 0.02)) : t; }
function pieceCovers(u, t) {
  if (!piece || !LP || !track || u !== piece.base) return false;
  if (!piece.whole) return t >= piece.from - 0.01 && t < piece.to - 0.02;
  const R = loopNow(); return !!R && R.a === piece.ra && R.b === piece.rb;
}
function pieceDrop(p) { if (p) URL.revokeObjectURL(p.url); }
function pieceMove(t) {   // load the file that has this spot: the piece, the next piece, or the song itself until its piece is ready
  const n = pieceNext, playing = swapPending ? swapPending.playing : !audio.paused || audio.ended;
  if (n && n.base === currentUrl && t >= n.from - 0.01 && t < n.to - 0.02) { pieceDrop(piece); piece = n; pieceNext = null; }
  ourPauseUntil = Date.now() + 800; swapPending = {t, playing}; aimAt = 0; resumeAt = t;
  audio.src = currentUrl; audio.load(); if (playing) playNow();
}
let pieceSrc = null, pieceJob = 0, pieceTimer = 0, pieceBusy = false;
async function pieceSource(base) {   // the song as plain samples
  if (pieceSrc && pieceSrc.base === base) return pieceSrc;
  let blob = await blobOf(base);
  if (!wavData.has(base)) blob = await toWav(await decodeSong(blob));
  const v = new DataView(await blob.slice(0, 44).arrayBuffer()), nc = v.getUint16(22, true), sr = v.getUint32(24, true);
  return pieceSrc = {base, blob, nc, sr, frames: Math.floor((blob.size - 44) / 2 / nc)};
}
function piecePlan(t, D, quickly) {   // null = the song itself will do. quickly: only the next 15 s of sound, so the new speed is heard soon
  const s = LP.speed, f = s / Math.min(PIECE_HI, Math.max(PIECE_LO, s)), R = loopNow();
  const a = R ? R.a : 0, b = Math.min(R ? R.b : D, D), cap = f < 1 ? 120 : 300, P = (b - a) / f;
  if (!(b - a > 0.02)) return null;
  if (quickly && f !== 1 && P > 25) { const from = t < a || t >= b - 0.05 ? a : t; return {f, whole: false, from, to: Math.min(b, from + 15 * f), reps: 1}; }
  if (R && P <= cap && (f !== 1 || (b - a) / s <= 60)) return {f, whole: true, ra: R.a, rb: R.b, from: a, to: b, reps: Math.max(1, Math.floor(300 / P))};
  if (f === 1) return null;
  const from = P <= cap || t < a || t >= b - 0.05 ? a : t;
  return {f, whole: false, from, to: Math.min(b, from + cap * f), reps: 1};
}
const pieceFits = (p, w, t) => p.f === w.f && p.pitch === S().keepPitch && p.whole === w.whole && (w.whole ? p.ra === w.ra && p.rb === w.rb : t >= p.from - 0.01 && t < p.to - 0.02);
function pieceSoon(ms = 50) { clearTimeout(pieceTimer); pieceTimer = setTimeout(() => pieceNow(), ms); }
async function pieceNow() {   // make (or drop) the piece for this song, these spots and this speed
  const job = ++pieceJob, base = held ? held.url : currentUrl;
  if (!LP || !track || !base) return;
  if (quick && quick.url === base) return;   // only a bit of the song is ready: comes back here when all of it is
  const D0 = !held && audio.duration || track.duration || 0, w0 = piecePlan(posNow(), D0);
  if (!w0) { pieceSrc = null; const was = piece, on = pieceOn, t = spot(); pieceOn = false; piece = null; if (on) pieceMove(t); pieceDrop(was); return; }
  if (piece && piece.base === base && pieceFits(piece, w0, posNow())) { if (!pieceOn && !held) pieceMove(spot()); return; }
  try {
    stretchStop();   // whatever was still being made is for a speed or a spot that's gone
    const soon = !(pieceOn && Math.abs(piece.f / w0.f - 1) < 0.01 && piece.pitch === S().keepPitch);   // not at this speed yet: first a short piece, then this runs again for the full one
    const p = await pieceMake(base, () => job === pieceJob, () => posNow(), soon); if (!p) return;
    const was = piece, t = inLoop(spot());   // (read the spot first: it's measured with the piece that's playing)
    piece = p; if (pieceNext) { pieceDrop(pieceNext); pieceNext = null; }
    if (!held) pieceMove(t);
    pieceDrop(was);
  } catch (e) { if (e.message !== 'stopped') console.warn('Could not make the piece', e); }
}
async function pieceMake(base, wanted, where, quickly) {
  const src = await pieceSource(base), D = src.frames / src.sr; if (!wanted()) return null;
  const w = piecePlan(where(), D, quickly), pitch = S().keepPitch; if (!w) return null;
  const {sr, nc} = src, i0 = Math.round(w.from * sr), i1 = Math.min(src.frames, Math.round(w.to * sr)), pad = w.f === 1 ? 0 : 4096 * 2;
  const p0 = Math.max(0, i0 - pad), p1 = Math.min(src.frames, i1 + pad);
  const raw = new Int16Array(await src.blob.slice(44 + p0 * nc * 2, 44 + p1 * nc * 2).arrayBuffer());
  const pcm = w.f === 1 ? raw : (await stretch({pcm: raw, nc, at: i0 - p0, n: i1 - i0, f: w.f, pitch})).pcm;
  if (!wanted()) return null;
  const n = pcm.length / nc, fade = w.whole ? Math.min(Math.round(sr * 0.004), n >> 2) : 0;   // 4 ms at both ends, so the join never clicks
  for (let i = 0; i < fade; i++) for (let c = 0; c < nc; c++) { pcm[i * nc + c] *= i / fade; pcm[(n - 1 - i) * nc + c] *= i / fade; }
  // Repeats don't take more memory: the file says "this bit again" (very short loops are first joined into 5 s)
  const join = Math.min(w.reps, Math.max(1, Math.ceil(5 * sr / n))), bit = new Blob(Array(join).fill(pcm)), times = Math.max(1, Math.floor(w.reps / join));
  const bytes = bit.size * times, h = new DataView(new ArrayBuffer(44)), str = (o, t) => { for (let i = 0; i < t.length; i++) h.setUint8(o + i, t.charCodeAt(i)); };
  str(0, 'RIFF'); h.setUint32(4, 36 + bytes, true); str(8, 'WAVEfmt '); h.setUint32(16, 16, true); h.setUint16(20, 1, true); h.setUint16(22, nc, true);
  h.setUint32(24, sr, true); h.setUint32(28, sr * nc * 2, true); h.setUint16(32, nc * 2, true); h.setUint16(34, 16, true); str(36, 'data'); h.setUint32(40, bytes, true);
  const f = (i1 - i0) / n;   // exactly what came out, so the clock never drifts
  return {...w, f: Math.abs(f / w.f - 1) < 0.01 ? w.f : f, pitch, base, reps: join * times, dur: D,
    from: i0 / sr, to: i0 / sr + n * w.f / sr, url: wavUrl(new Blob([h.buffer, ...Array(times).fill(bit)], {type: 'audio/wav'}))};
}
// Checked while playing. true = it jumped.
let loopTimer = 0;
function loopTick() {
  if (!LP || held || !track || seeking) return false;
  const R = loopNow(), t = audio.currentTime, sleepEnd = sleep && sleep.endOfSong;
  if (pieceOn && piece.reps > 1) {   // near the end of the file: back to its first time through, at the same moment
    const n = nat.currentTime.get.call(audio), back = (piece.reps - 1) * pieceLen(piece);
    if (n > back) nat.currentTime.set.call(audio, n - back);
    if (!sleepEnd) return false;
  }
  if (R && t < R.a - 0.08 && t && !aimAt) { goTo(R.a); return true; }
  const b = R ? Math.min(R.b, effEnd(track.sid, audio.duration) || Infinity) : Infinity;
  const part = pieceOn && !piece.whole && piece.to < Math.min(b, audio.duration) - 0.03, stop = part ? piece.to : b;
  const rem = (stop - t) / (audio.playbackRate || 1);
  if (pieceOn && !piece.whole && !pieceNext && !pieceBusy && rem < 40 && (part || R)) {   // get the next piece ready
    const base = piece.base, at = part ? piece.to : R.a; pieceBusy = true;
    pieceMake(base, () => LP && currentUrl === base, () => at).then(p => { if (p) { if (pieceOn && piece.f === p.f) pieceNext = p; else pieceDrop(p); } }).catch(() => {}).finally(() => pieceBusy = false);
  }
  if (rem <= 0.012) {
    if (part) goTo(piece.to);
    else if (sleepEnd) { sleep = null; showSleep(); pausePressed(); if (held) held.pos = R.a; toast('🌙 Sleep timer: stopped at the end of the part'); }
    else goTo(R.a);
    return true;
  }
  if (rem < 0.7 && !loopTimer) loopTimer = setTimeout(() => { loopTimer = 0; if (!audio.paused) loopTick(); }, Math.max(4, rem * 1000 - 6));
  return false;
}
audio.addEventListener('seeked', () => loopTick());
function loopEnded() {   // the file ran out (true = the session carries on by itself)
  if (!LP || !track) return false;
  const R = loopNow();
  if (pieceOn && !piece.whole && piece.to < piece.dur - 0.05 && !(R && piece.to >= R.b - 0.05)) { goTo(piece.to); return true; }
  if (!R) return false;
  if (sleep && sleep.endOfSong) return false;
  goTo(R.a); playNow(); return true;
}
function pieceFailed() {   // the piece couldn't be played: the song itself instead
  if (!pieceOn) return false;
  const t = resumeAt || (swapPending && swapPending.t) || piece.from, was = piece; piece = null; pieceOn = false; pieceMove(t); pieceDrop(was);
  logHiccup("The session's own sound file couldn't be played: used the song itself"); pieceBad++; return true;
}
let pieceBad = 0;   // tries again (loadedmetadata, below), but not for ever
audio.addEventListener('loadedmetadata', () => { if (LP && !held && pieceBad < 3) pieceSoon(); });
function lockScreenTime() {   // the lock screen would show the piece's own clock
  if (!('mediaSession' in navigator) || !navigator.mediaSession.setPositionState) return;
  try {
    if (pieceOn && audio.duration > 0) navigator.mediaSession.setPositionState({duration: audio.duration, position: Math.min(audio.duration, spot()), playbackRate: audio.playbackRate || 1});
    else if (lockScreenTime.on) navigator.mediaSession.setPositionState();
    lockScreenTime.on = pieceOn;
  } catch (e) {}
}
for (const ev of ['seeked', 'ratechange', 'playing']) audio.addEventListener(ev, lockScreenTime);

// ---------- changing the speed of sound itself (off the page's own thread, so nothing freezes) ----------
// Keeping the pitch: a phase vocoder. Each short slice is turned into its notes, and laid down closer together or further
// apart than it was taken, with every note's wave lined up with the slice before it. Both channels are turned
// by the same amount, so the stereo picture stays. Not keeping the pitch: plain resampling.
function stretchWorker() {
  let N = 0, tr, ti, rev, win;
  const setup = n => { N = n; tr = new Float64Array(n); ti = new Float64Array(n); rev = new Uint32Array(n); win = new Float64Array(n);
    for (let h = 4, at = 0; h < n; at += h, h <<= 1) for (let j = 0; j < h; j++) { tr[at + j] = Math.cos(Math.PI * j / h); ti[at + j] = Math.sin(Math.PI * j / h); }
    const bits = Math.log2(n); for (let i = 0; i < n; i++) { let r = 0; for (let b = 0; b < bits; b++) if (i >> b & 1) r |= 1 << (bits - 1 - b); rev[i] = r; win[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / n); } };
  const fft = (re, im, inv) => {
    for (let i = 0; i < N; i++) { const j = rev[i]; if (j > i) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
    const g = inv ? -1 : 1;
    for (let i = 0; i < N; i += 4) {   // the first two rounds together: no multiplying needed
      const ar = re[i] + re[i + 1], ai = im[i] + im[i + 1], br = re[i] - re[i + 1], bi = im[i] - im[i + 1], cr = re[i + 2] + re[i + 3], ci = im[i + 2] + im[i + 3], dr = (re[i + 2] - re[i + 3]) * g, di = (im[i + 2] - im[i + 3]) * g;
      re[i] = ar + cr; im[i] = ai + ci; re[i + 2] = ar - cr; im[i + 2] = ai - ci; re[i + 1] = br + di; im[i + 1] = bi - dr; re[i + 3] = br - di; im[i + 3] = bi + dr; }
    for (let h = 4, at = 0; h < N; at += h, h <<= 1)
      for (let i = 0; i < N; i += h * 2) for (let j = 0; j < h; j++) {
        const wr = tr[at + j], wi = -ti[at + j] * g, a = i + j, b = a + h, br = re[b], bi = im[b], xr = br * wr - bi * wi, xi = br * wi + bi * wr, yr = re[a], yi = im[a];
        re[b] = yr - xr; im[b] = yi - xi; re[a] = yr + xr; im[a] = yi + xi; } };
  self.onmessage = e => {
    const {id, pcm, nc, at, n, f, pitch} = e.data, total = pcm.length / nc, out = Math.max(1, Math.round(n / f)), res = new Int16Array(out * nc);
    const put = (i, v) => { res[i] = v > 32767 ? 32767 : v < -32768 ? -32768 : Math.round(v); };
    if (!pitch || nc > 2) {
      const cut = Math.min(1, 1 / f), half = Math.ceil(8 / cut), res0 = 16384, tab = new Float64Array(res0 + 2);
      for (let i = 0; i <= res0; i++) { const d = i / res0 * half, y = Math.PI * d * cut; tab[i] = (d === 0 ? 1 : Math.sin(y) / y) * (0.5 + 0.5 * Math.cos(Math.PI * d / half)); }
      const per = res0 / half;
      for (let i = 0; i < out; i++) { const x = at + i * f, k0 = Math.max(0, Math.ceil(x - half)), k1 = Math.min(total - 1, Math.floor(x + half));
        for (let c = 0; c < nc; c++) { let v = 0, g = 0;
          for (let k = k0; k <= k1; k++) { const w = tab[Math.round(Math.abs(x - k) * per)]; v += pcm[k * nc + c] * w; g += w; }
          put(i * nc + c, v / (g || 1)); } }
      postMessage({id, pcm: res}, [res.buffer]); return;
    }
    setup(f < 1 ? 4096 : 2048);
    const hop = N / 4, H = N / 2, L = new Float64Array(out + N), Rr = nc > 1 ? new Float64Array(out + N) : L, A = [new Float64Array(N), new Float64Array(N)], B = [new Float64Array(N), new Float64Array(N)];
    const py = new Float64Array(4 * (H + 1)), z = new Float64Array(2 * (H + 1)); let first = true;
    const take = (pos, [re, im]) => { const p = Math.round(pos); for (let i = 0; i < N; i++) { const k = p + i, w = k >= 0 && k < total ? win[i] : 0; re[i] = w ? pcm[k * nc] * w : 0; im[i] = w && nc > 1 ? pcm[k * nc + 1] * w : 0; } fft(re, im, false); };
    for (let o = -H; o < out; o += hop) {
      const pos = at + (o + H) * f - H; take(pos, A); const [ar, ai] = A;
      if (!first) { take(pos - hop, B); const [br, bi] = B;
        for (let k = 0; k <= H; k++) { const m = (N - k) & (N - 1);   // (left and right are packed in one transform)
          const lr = (br[k] + br[m]) / 2, li = (bi[k] - bi[m]) / 2, rr = (bi[k] + bi[m]) / 2, ri = (br[m] - br[k]) / 2, q = k * 4;
          z[k * 2] = py[q] * lr + py[q + 1] * li + py[q + 2] * rr + py[q + 3] * ri; z[k * 2 + 1] = py[q + 1] * lr - py[q] * li + py[q + 3] * rr - py[q + 2] * ri; } }
      for (let k = 0; k <= H; k++) { const m = (N - k) & (N - 1), q = k * 4;
        let ur = 1, ui = 0;
        if (!first) { ur = z[k * 2]; ui = z[k * 2 + 1]; if (k) { ur += z[k * 2 - 2]; ui += z[k * 2 - 1]; } if (k < H) { ur += z[k * 2 + 2]; ui += z[k * 2 + 3]; }
          const g = Math.sqrt(ur * ur + ui * ui); if (g > 1e-9) { ur /= g; ui /= g; } else { ur = 1; ui = 0; } }
        const lr = (ar[k] + ar[m]) / 2, li = (ai[k] - ai[m]) / 2, rr = (ai[k] + ai[m]) / 2, ri = (ar[m] - ar[k]) / 2;
        const l1 = lr * ur - li * ui, l2 = lr * ui + li * ur, r1 = rr * ur - ri * ui, r2 = rr * ui + ri * ur;
        py[q] = l1; py[q + 1] = l2; py[q + 2] = r1; py[q + 3] = r2;
        ar[k] = l1 - r2; ai[k] = l2 + r1; if (m !== k) { ar[m] = l1 + r2; ai[m] = r1 - l2; } }
      fft(ar, ai, true); first = false;
      for (let i = 0; i < N; i++) { const k = o + i; if (k < 0 || k >= out) continue; const w = win[i] / N / 1.5; L[k] += ar[i] * w; if (nc > 1) Rr[k] += ai[i] * w; }
    }
    for (let i = 0; i < out; i++) { put(i * nc, L[i]); if (nc > 1) put(i * nc + 1, Rr[i]); }
    postMessage({id, pcm: res}, [res.buffer]);
  };
}
let stretcher = null, stretchId = 0; const stretchWait = new Map();
function stretchStop() { if (!stretchWait.size) return; stretcher.terminate(); stretcher = null; const w = [...stretchWait.values()]; stretchWait.clear(); for (const [, no] of w) no(new Error('stopped')); }
function stretch(job) {
  if (!stretcher) {
    stretcher = new Worker(URL.createObjectURL(new Blob(['(' + stretchWorker + ')()'], {type: 'application/javascript'})));
    stretcher.onmessage = e => { const w = stretchWait.get(e.data.id); stretchWait.delete(e.data.id); if (w) w[0](e.data); };
    stretcher.onerror = e => { for (const w of stretchWait.values()) w[1](new Error(e.message)); stretchWait.clear(); stretcher = null; };
  }
  return new Promise((ok, no) => { const id = ++stretchId; stretchWait.set(id, [ok, no]); stretcher.postMessage({...job, id}, [job.pcm.buffer]); });
}
// The equalizer screens play a live version of the song. In a session it loops the same part at the same speed.
let livePart = null, livePartFor = '';
function liveSource(ctx, buf, sid, again) {   // -> [source, where to start]
  const n = ctx.createBufferSource(), t = Math.min(spot(), buf.duration - 0.05), plain = () => { n.buffer = buf; return [n, t]; };   // (a source takes a buffer only once)
  if (!LP) return plain();
  const s = LP.speed, R = loopNow(), a = R ? R.a : 0, b = Math.min(R ? R.b : Infinity, buf.duration), key = [sid, a, b, s].join('|');
  if (R) { n.loop = true; n.loopStart = a; n.loopEnd = b; }
  if (s === 1) return plain();
  if (S().keepPitch && R && (b - a) / s <= 120) {
    if (livePart && livePart.key === key) { n.buffer = livePart.buf; n.loopStart = 0; n.loopEnd = livePart.buf.duration; return [n, Math.max(0, Math.min((t - a) / s, livePart.buf.duration - 0.01))]; }
    if (livePartFor !== key) { livePartFor = key;
      const sr = buf.sampleRate, nc = Math.min(2, buf.numberOfChannels), i0 = Math.round(a * sr), len = Math.round((b - a) * sr), p0 = Math.max(0, i0 - 8192), p1 = Math.min(buf.length, i0 + len + 8192), pcm = new Int16Array((p1 - p0) * nc);
      for (let c = 0; c < nc; c++) { const ch = buf.getChannelData(c); for (let i = p0, o = c; i < p1; i++, o += nc) { const v = ch[i] * 32767; pcm[o] = v > 32767 ? 32767 : v < -32768 ? -32768 : v; } }
      stretch({pcm, nc, at: i0 - p0, n: len, f: s, pitch: true}).then(r => { if (livePartFor !== key) return;
        const out = new AudioBuffer({length: r.pcm.length / nc, numberOfChannels: nc, sampleRate: sr});
        for (let c = 0; c < nc; c++) { const ch = out.getChannelData(c); for (let i = 0, o = c; i < ch.length; i++, o += nc) ch[i] = r.pcm[o] / 32767; }
        livePart = {key, buf: out}; again(); }).catch(() => { if (livePartFor === key) livePartFor = ''; }); } }
  n.playbackRate.value = s; return plain();   // meanwhile: the right speed, but the pitch follows it
}
