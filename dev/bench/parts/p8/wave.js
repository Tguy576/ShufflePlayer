// ---------- the waveform picture (all timeline editors) ----------
// WHY: it used to be drawn again for every tiny movement, each time with bars measured at new places, so it flickered while you
// dragged it. Now it's drawn once (in strips, as far as you've scrolled) and the finished picture is slid along. It's only drawn
// again when you zoom; while you're pinching, the picture is stretched, and drawn sharp when your fingers rest.
const WAVE_W = 480;   // px per strip; a multiple of the 3 px between bars
function waveNew() { return {key: '', pps: 0, want: 0, at: 0, strips: new Map(), made: 0}; }
function waveClear(P) { for (const c of P.strips.values()) c.width = c.height = 0; P.strips.clear(); P.key = ''; }
function wavePlace(P, peaks, pps, half, dpr) {   // call once per drawing, before waveDraw. true = a sharp version is still to come
  const key = [half, dpr].join('|'), t = performance.now();
  if (P.peaks !== peaks || P.key !== key || !P.pps) { waveClear(P); P.peaks = peaks; P.key = key; P.pps = P.want = pps; }
  if (P.want !== pps) { P.want = pps; P.at = t; }
  if (P.pps !== pps && (t - P.at > 130 || pps / P.pps > 2.2 || pps / P.pps < 0.45)) { waveClear(P); P.key = key; P.pps = pps; }
  P.half = half; P.dpr = dpr; return P.pps !== pps;
}
function waveStrip(P, i, colour) {
  const k = i + colour; let c = P.strips.get(k); if (c) { P.strips.delete(k); P.strips.set(k, c); return c; }
  const {peaks, pps, half, dpr} = P, x0 = i * WAVE_W; c = document.createElement('canvas'); P.made++;
  c.width = Math.round((x0 + WAVE_W) * dpr) - Math.round(x0 * dpr); c.height = Math.ceil(half * 2 * dpr);
  const g = c.getContext('2d'); g.scale(dpr, dpr); g.fillStyle = colour;
  for (let x = 0; x < WAVE_W; x += 3) {   // one bar every 3 px, its height = the loudest moment under it
    const p0 = Math.floor((x0 + x) / pps * ce.rate), p1 = Math.min(peaks.length, Math.max(p0 + 1, Math.ceil((x0 + x + 3) / pps * ce.rate))); if (p0 >= peaks.length) break;
    let m = 0; for (let p = p0; p < p1; p++) if (peaks[p] > m) m = peaks[p];
    const h = Math.max(1, Math.pow(m, 0.7) * half); g.fillRect(x, half - h, 2, h * 2);
  }
  P.strips.set(k, c);
  if (P.strips.size > 40) { const [old, oc] = P.strips.entries().next().value; oc.width = oc.height = 0; P.strips.delete(old); }   // memory: the ones not seen for longest
  return c;
}
function waveDraw(P, g, start, pps, y, x0, x1, colour, alpha) {   // start = where 0:00 is; x0–x1 = the stretch to show
  const d = P.dpr, z = pps / P.pps, w = WAVE_W * z; if (x1 <= x0) return;
  g.save(); g.beginPath(); g.rect(x0, y - 1, x1 - x0, P.half * 2 + 2); g.clip(); g.globalAlpha = alpha;
  const s = Math.round(start * d);
  for (let i = Math.max(0, Math.floor((x0 - start) / w)); i <= Math.floor((x1 - start) / w); i++) {
    const c = waveStrip(P, i, colour), px = z === 1 ? (s + Math.round(i * WAVE_W * d)) / d : start + i * w;
    g.drawImage(c, px, y, c.width / d * z, c.height / d);
  }
  g.restore();
}
const ceWave = waveNew(), teWave = waveNew();
