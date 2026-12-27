// The kernel's volume + equalizer + limiter against the browser's own, same input
const x = dspTables((await WebAssembly.instantiate(Uint8Array.from(atob(LIMWASM), c => c.charCodeAt(0)), {})).instance.exports);
const F = Math.fround;
function coefs(g, sr) { const o = []; g.forEach((db, i) => { if (!db) return; const w = Math.PI * (EQ_BANDS[i] / (sr / 2)), k = Math.cos(w), sn = Math.sin(w), A = 10 ** (db / 40); let b0, b1, b2, a0, a1, a2;
  if (i === 0 || i === g.length - 1) { const s = i ? -1 : 1, al = .5 * sn * Math.SQRT2, k2 = 2 * Math.sqrt(A) * al, p = A + 1, m = A - 1; b0 = A * (p - s * m * k + k2); b1 = s * 2 * A * (m - s * p * k); b2 = A * (p - s * m * k - k2); a0 = p + s * m * k + k2; a1 = -s * 2 * (m + s * p * k); a2 = p + s * m * k - k2; }
  else { const al = sn / (2 * F(1.4)); b0 = 1 + al * A; b1 = -2 * k; b2 = 1 - al * A; a0 = 1 + al / A; a1 = -2 * k; a2 = 1 - al / A; }
  o.push(b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0); }); return o; }
const sr = 44100, n = 44096 * 30, res = {};
const mk = f => { const b = new AudioBuffer({length: n, numberOfChannels: 2, sampleRate: sr}); for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); let s = 7 + c; for (let i = 0; i < n; i++) { s = (s * 1103515245 + 12345) % 2147483648; d[i] = f(i / sr, c, s / 1073741824 - 1); } } return b; };
const music = mk((t, c, r) => (.3 * Math.sin(691 * t) + .25 * Math.sin(1383 * t + c) + .15 * Math.sin(6000 * t) + .2 * r) * (.55 + .45 * Math.sin(3 * t + c)) * (t % 7 > 6.3 ? 0 : 1));
for (const [name, g, gains] of [['volume only, quiet', .5, null], ['flat, loud', 2.5, null], ['EQ, normal', .5, [6, 4, 2, 0, -2, 0, 2, 4, 5, 6]], ['EQ, very loud', 2, [12, 8, 5, 3, 0, 2, 4, 6, 10, 12]], ['cuts', .9, [-6, -4, -2, 3, 5, 5, 3, -3, -6, -9]]]) {
  let t = performance.now(); const nat = await renderChain(music, gains, g), tn = performance.now() - t;
  const c = gains ? coefs(gains, sr) : [], at = dspRoom(x, n * 8), b = x.memory.buffer, L = new Float32Array(b, at, n), R = new Float32Array(b, at + n * 4, n); new Float64Array(b, x.tables(7, 0, 0), 50).set(c);
  L.set(music.getChannelData(0)); R.set(music.getChannelData(1)); t = performance.now(); x.chain(at, at + n * 4, n, g, c.length / 5, sr); const tw = performance.now() - t;
  let m = 0, e = 0, p = 0, w = 0, pk = 0; for (const [a, y] of [[nat.getChannelData(0), L], [nat.getChannelData(1), R]]) for (let i = 0; i < n; i++) { const d = Math.abs(a[i] - y[i]); if (d > m) { m = d; w = i; } e += d * d; p += a[i] * a[i]; pk = Math.max(pk, Math.abs(a[i])); }
  res[name] = `native ${tn.toFixed(0)} ms, kernel ${tw.toFixed(0)} ms, peak ${pk.toFixed(2)}, biggest difference ${(m * 32767).toFixed(3)} steps at sample ${w}, ${(10 * Math.log10(p / e)).toFixed(0)} dB down`;
}
return res;
