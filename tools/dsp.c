// Shuffle Player audio kernels (WebAssembly SIMD). No libc.
// The app holds the finished version (DSP_WASM in web/player.html). This file is only here to read or rebuild it:
// clang --target=wasm32 -O3 -msimd128 -nostdlib -ffreestanding -fno-builtin -Wl,--no-entry -Wl,--strip-all -Wl,--export-memory -Wl,-z,stack-size=16384 -o dsp.wasm dsp.c
#include <wasm_simd128.h>
#define N 2048
#define H 1024
typedef float F; typedef v128_t V;
extern unsigned char __heap_base;
__attribute__((export_name("heap"))) unsigned heap(void) { return ((unsigned)&__heap_base + 63) & ~63u; }
static F twr[5][3][512] __attribute__((aligned(16))), twi[5][3][512] __attribute__((aligned(16)));   // radix-4 twiddles per pass
static F win[N] __attribute__((aligned(16))), gM[H + 4] __attribute__((aligned(16))), gS[H + 4] __attribute__((aligned(16)));
static F ar[N] __attribute__((aligned(16))), ai[N] __attribute__((aligned(16))), br[N] __attribute__((aligned(16))), bi[N] __attribute__((aligned(16)));
static F accM[N] __attribute__((aligned(16))), accS[N] __attribute__((aligned(16)));
static double co[10][5] __attribute__((aligned(16)));   // equalizer bands: b0 b1 b2 a1 a2
__attribute__((export_name("tables"))) F *tables(int which, int pass, int w) {
  switch (which) { case 0: return twr[pass][w]; case 1: return twi[pass][w]; case 2: return win; case 3: return gM; case 4: return gS; case 5: return ar; case 7: return (F *)co; default: return ai; }
}
#define L(p) wasm_v128_load(p)
#define ST(p, v) wasm_v128_store(p, v)
#define ADD wasm_f32x4_add
#define SUB wasm_f32x4_sub
#define MUL wasm_f32x4_mul
// Forward complex FFT of 2,048 points (Stockham: 5 radix-4 passes and a radix-2). Input xr/xi, result back in xr/xi.
static void fft(F *restrict xr, F *restrict xi, F *restrict yr, F *restrict yi) {
  F *ir = xr, *ii = xi, *or_ = yr, *oi = yi;
  int n = N, s = 1;
  for (int pass = 0; pass < 5; pass++, n >>= 2, s <<= 2) {
    const int n1 = n >> 2;
    const F *w1r = twr[pass][0], *w1i = twi[pass][0], *w2r = twr[pass][1], *w2i = twi[pass][1], *w3r = twr[pass][2], *w3i = twi[pass][2];
    if (s == 1) {
      for (int p = 0; p < n1; p += 4) {
        V a = L(ir + p), b = L(ir + p + n1), c = L(ir + p + 2 * n1), d = L(ir + p + 3 * n1);
        V ai_ = L(ii + p), bi_ = L(ii + p + n1), ci_ = L(ii + p + 2 * n1), di_ = L(ii + p + 3 * n1);
        V t0r = ADD(a, c), t0i = ADD(ai_, ci_), t1r = SUB(a, c), t1i = SUB(ai_, ci_), t2r = ADD(b, d), t2i = ADD(bi_, di_), t3r = SUB(b, d), t3i = SUB(bi_, di_);
        V y0r = ADD(t0r, t2r), y0i = ADD(t0i, t2i), u2r = SUB(t0r, t2r), u2i = SUB(t0i, t2i);
        V u1r = ADD(t1r, t3i), u1i = SUB(t1i, t3r), u3r = SUB(t1r, t3i), u3i = ADD(t1i, t3r);   // -j(b-d) forward
        V wr = L(w1r + p), wi = L(w1i + p), y1r = SUB(MUL(u1r, wr), MUL(u1i, wi)), y1i = ADD(MUL(u1r, wi), MUL(u1i, wr));
        wr = L(w2r + p); wi = L(w2i + p); V y2r = SUB(MUL(u2r, wr), MUL(u2i, wi)), y2i = ADD(MUL(u2r, wi), MUL(u2i, wr));
        wr = L(w3r + p); wi = L(w3i + p); V y3r = SUB(MUL(u3r, wr), MUL(u3i, wi)), y3i = ADD(MUL(u3r, wi), MUL(u3i, wr));
#define TR(A, B, C, D, o) { V q0 = wasm_i32x4_shuffle(A, B, 0, 4, 1, 5), q1 = wasm_i32x4_shuffle(A, B, 2, 6, 3, 7), q2 = wasm_i32x4_shuffle(C, D, 0, 4, 1, 5), q3 = wasm_i32x4_shuffle(C, D, 2, 6, 3, 7); \
  ST((o), wasm_i64x2_shuffle(q0, q2, 0, 2)); ST((o) + 4, wasm_i64x2_shuffle(q0, q2, 1, 3)); ST((o) + 8, wasm_i64x2_shuffle(q1, q3, 0, 2)); ST((o) + 12, wasm_i64x2_shuffle(q1, q3, 1, 3)); }
        TR(y0r, y1r, y2r, y3r, or_ + 4 * p) TR(y0i, y1i, y2i, y3i, oi + 4 * p)
      }
    } else {
      for (int p = 0; p < n1; p++) {
        V W1r = wasm_f32x4_splat(w1r[p]), W1i = wasm_f32x4_splat(w1i[p]), W2r = wasm_f32x4_splat(w2r[p]), W2i = wasm_f32x4_splat(w2i[p]), W3r = wasm_f32x4_splat(w3r[p]), W3i = wasm_f32x4_splat(w3i[p]);
        const F *Ar = ir + s * p, *Ai = ii + s * p, *Br = Ar + s * n1, *Bi = Ai + s * n1, *Cr = Br + s * n1, *Ci = Bi + s * n1, *Dr = Cr + s * n1, *Di = Ci + s * n1;
        F *Or = or_ + s * 4 * p, *Oi = oi + s * 4 * p;
        for (int q = 0; q < s; q += 4) {
          V a = L(Ar + q), b = L(Br + q), c = L(Cr + q), d = L(Dr + q), ai_ = L(Ai + q), bi_ = L(Bi + q), ci_ = L(Ci + q), di_ = L(Di + q);
          V t0r = ADD(a, c), t0i = ADD(ai_, ci_), t1r = SUB(a, c), t1i = SUB(ai_, ci_), t2r = ADD(b, d), t2i = ADD(bi_, di_), t3r = SUB(b, d), t3i = SUB(bi_, di_);
          ST(Or + q, ADD(t0r, t2r)); ST(Oi + q, ADD(t0i, t2i));
          V u2r = SUB(t0r, t2r), u2i = SUB(t0i, t2i), u1r = ADD(t1r, t3i), u1i = SUB(t1i, t3r), u3r = SUB(t1r, t3i), u3i = ADD(t1i, t3r);
          ST(Or + s + q, SUB(MUL(u1r, W1r), MUL(u1i, W1i))); ST(Oi + s + q, ADD(MUL(u1r, W1i), MUL(u1i, W1r)));
          ST(Or + 2 * s + q, SUB(MUL(u2r, W2r), MUL(u2i, W2i))); ST(Oi + 2 * s + q, ADD(MUL(u2r, W2i), MUL(u2i, W2r)));
          ST(Or + 3 * s + q, SUB(MUL(u3r, W3r), MUL(u3i, W3i))); ST(Oi + 3 * s + q, ADD(MUL(u3r, W3i), MUL(u3i, W3r)));
        }
      }
    }
    F *t = ir; ir = or_; or_ = t; t = ii; ii = oi; oi = t;
  }
  // after 5 passes the data is in y; the last radix-2 pass writes it back to x
  for (int q = 0; q < H; q += 4) {
    V a = L(ir + q), b = L(ir + H + q), c = L(ii + q), d = L(ii + H + q);
    ST(or_ + q, ADD(a, b)); ST(or_ + H + q, SUB(a, b)); ST(oi + q, ADD(c, d)); ST(oi + H + q, SUB(c, d));
  }
}
__attribute__((export_name("fft_test"))) void fft_test(int inv) { if (inv) fft(ai, ar, bi, br); else fft(ar, ai, br, bi); }
static void clr(void) { for (int i = 0; i < N; i += 4) { ST(accM + i, wasm_f32x4_splat(0)); ST(accS + i, wasm_f32x4_splat(0)); } }
__attribute__((export_name("adv_reset"))) void adv_reset(void) { clr(); }
#define ONE(k) { int nk = N - (k); F zr = ar[k], zi = ai[k], yr = ar[nk], yi = ai[nk], mr = (zr + yr) * .5f * gM[k], mi = (zi - yi) * .5f * gM[k], sr = (zi + yi) * .5f * gS[k], si = (yr - zr) * .5f * gS[k]; \
      ar[k] = mr - si; ai[k] = mi + sr; ar[nk] = mr + si; ai[nk] = sr - mi; }
#define REV(v) wasm_i32x4_shuffle(v, v, 3, 2, 1, 0)
// One slice: 2,048 samples in; 1,024 finished samples out (ol = 0: nothing finished yet)
static inline void slice(const F *l, const F *r, F *ol, F *or2) {
  const V half = wasm_f32x4_splat(0.5f), inv = wasm_f32x4_splat(1.0f / N);
  for (int i = 0; i < N; i += 4) { V a = L(l + i), b = L(r + i), w = MUL(L(win + i), half); ST(ar + i, MUL(ADD(a, b), w)); ST(ai + i, MUL(SUB(a, b), w)); }
  fft(ar, ai, br, bi);
  ar[0] *= gM[0]; ai[0] *= gS[0]; ar[H] *= gM[H]; ai[H] *= gS[H];
  ONE(1) ONE(2) ONE(3)
  for (int k = 4; k < H; k += 4) {
    F *pr = ar + N - k - 3, *pi = ai + N - k - 3;
    V zr = L(ar + k), zi = L(ai + k), yr = REV(L(pr)), yi = REV(L(pi)), m = MUL(L(gM + k), half), g = MUL(L(gS + k), half);
    V mr = MUL(ADD(zr, yr), m), mi = MUL(SUB(zi, yi), m), sr = MUL(ADD(zi, yi), g), si = MUL(SUB(yr, zr), g);
    ST(ar + k, SUB(mr, si)); ST(ai + k, ADD(mi, sr)); V a = ADD(mr, si), b = SUB(sr, mi); ST(pr, REV(a)); ST(pi, REV(b));
  }
  fft(ai, ar, bi, br);   // swapped = the inverse
  for (int i = 0; i < N; i += 4) { V w = MUL(L(win + i), inv); ST(accM + i, ADD(L(accM + i), MUL(L(ar + i), w))); ST(accS + i, ADD(L(accS + i), MUL(L(ai + i), w))); }
  if (ol) for (int i = 0; i < H; i += 4) { V a = L(accM + i), b = L(accS + i); ST(ol + i, ADD(a, b)); ST(or2 + i, SUB(a, b)); }
  for (int i = 0; i < H; i += 4) { ST(accM + i, L(accM + H + i)); ST(accS + i, L(accS + H + i)); ST(accM + H + i, wasm_f32x4_splat(0)); ST(accS + H + i, wasm_f32x4_splat(0)); }
}
// A stretch of the song. inL/inR: (hops + 2) * 1,024 samples, starting 1,024 before the output; outL/outR: hops * 1,024.
__attribute__((export_name("adv"))) void adv(const F *inL, const F *inR, F *outL, F *outR, int hops) {
  clr();
  for (int f = 0; f <= hops; f++) slice(inL + f * H, inR + f * H, f ? outL + (f - 1) * H : 0, f ? outR + (f - 1) * H : 0);
}
// Live: one slice after another (keeps its own overlap)
__attribute__((export_name("adv_frame"))) void adv_frame(const F *l, const F *r, F *ol, F *or2) { slice(l, r, ol, or2); }
// Float samples -> 16-bit, exactly like the JavaScript version (x * 32767 in double precision, cut off towards zero).
static inline V cv(V x) {
  const V k = wasm_f64x2_splat(32767.0), one = wasm_f32x4_splat(1), neg = wasm_f32x4_splat(-1);
  V lo = wasm_i32x4_trunc_sat_f64x2_zero(wasm_f64x2_mul(wasm_f64x2_promote_low_f32x4(x), k));
  V hi = wasm_i32x4_trunc_sat_f64x2_zero(wasm_f64x2_mul(wasm_f64x2_promote_low_f32x4(wasm_i64x2_shuffle(x, x, 1, 1)), k));
  V v = wasm_i64x2_shuffle(lo, hi, 0, 2);
  v = wasm_v128_bitselect(wasm_i32x4_splat(32767), v, wasm_f32x4_ge(x, one));
  return wasm_v128_bitselect(wasm_i32x4_splat(-32768), v, wasm_f32x4_le(x, neg));
}
static inline short cv1(F x) { return x >= 1 ? 32767 : x <= -1 ? -32768 : x != x ? 0 : (short)(int)((double)x * 32767.0); }
__attribute__((export_name("pcm"))) void pcm(const F *a, const F *b, short *o, int n) {   // b = 0: mono
  int i = 0;
  if (b) { for (; i + 4 <= n; i += 4) { V l = cv(L(a + i)), r = cv(L(b + i)); ST(o + 2 * i, wasm_v128_or(wasm_v128_and(l, wasm_i32x4_splat(0xffff)), wasm_i32x4_shl(r, 16))); }
    for (; i < n; i++) { o[2 * i] = cv1(a[i]); o[2 * i + 1] = cv1(b[i]); } }
  else { for (; i + 8 <= n; i += 8) ST(o + i, wasm_i16x8_narrow_i32x4(cv(L(a + i)), cv(L(a + i + 4)))); for (; i < n; i++) o[i] = cv1(a[i]); }
}

// ---------- volume, normal equalizer, limiter ----------
// The same steps as the browser's own nodes: gain, one second-order filter per band, and its dynamics compressor
// (threshold -2 dB, no knee, ratio 20, attack 3 ms, release 150 ms, 6 ms look-ahead, make-up gain ^0.6).
typedef union { double d; unsigned long long u; } DU;
static double lg2(double x) {   // log2, about 13 digits
  DU v = {x}; int e = (int)(v.u >> 52) - 1023; v.u = (v.u & 0xFFFFFFFFFFFFFull) | (1023ull << 52); double m = v.d; if (m > 1.4142135623730951) { m *= .5; e++; }
  double s = (m - 1) / (m + 1), z = s * s;
  return e + 2.8853900817779268 * s * (1 + z * (1. / 3 + z * (1. / 5 + z * (1. / 7 + z * (1. / 9 + z * (1. / 11 + z * (1. / 13 + z / 15)))))));
}
static double ex2(double x) {   // 2^x
  if (x < -1000) return 0; double n = __builtin_floor(x + .5), r = (x - n) * 0.6931471805599453;
  double p = 1 + r * (1 + r * (1. / 2 + r * (1. / 6 + r * (1. / 24 + r * (1. / 120 + r * (1. / 720 + r * (1. / 5040 + r * (1. / 40320 + r * (1. / 362880 + r / 3628800)))))))));
  DU v; v.u = (unsigned long long)(1023 + (long long)n) << 52; return p * v.d;
}
static inline F todb(F x) { return (F)(6.020599913279624 * lg2(x)); }
static inline F fromdb(F d) { return (F)ex2(d * 0.16609640474436813); }
static double asn(double x) {   // arcsine / (pi/2), for 0..1
  int far = x > .5; double z = far ? (1 - x) * .5 : x * x, r = far ? __builtin_sqrt(z) : x, t = r, sum = r;
  for (int n = 1; n < 24; n++) { t *= z * (2 * n - 1) / (2 * n); sum += t / (2 * n + 1); }
  sum *= 0.6366197723675814; return far ? 1 - 2 * sum : sum;
}
// l, r: n samples (n a multiple of 32), changed in place. bands: how many filters are set in co. sr: samples per second. limit 0: no limiter (for measuring).
__attribute__((export_name("chain"))) void chain(F *l, F *r, int n, F g, int bands, F sr, int limit) {
  typedef v128_t D; D z1[10], z2[10], c[10][5];
  for (int b = 0; b < bands; b++) { z1[b] = z2[b] = wasm_f64x2_splat(0); for (int k = 0; k < 5; k++) c[b][k] = wasm_f64x2_splat(co[b][k]); }
  static F dl[1024], dr[1024]; for (int i = 0; i < 1024; i++) dl[i] = dr[i] = 0;
  int wr = (int)(0.006f * sr), rd = 0;                       // look-ahead
  F det = 0, gain = 1, maxAtt = -1;
  const F thr = fromdb(-2), slope = 1.f / 20, at = 0.003f * sr, rel = sr * 0.15f, sat = 0.0025f * sr;
  const F master = (F)ex2(-0.6 * lg2(fromdb(-2 + slope * 2)));
  const F y1 = rel * .09f, y2 = rel * .16f, y3 = rel * .42f, y4 = rel * .98f;
  const F kA = 0.9999999999999998f * y1 + 1.8432219684323923e-16f * y2 - 1.9373394351676423e-16f * y3 + 8.824516011816245e-18f * y4;
  const F kB = -1.5788320352845888f * y1 + 2.3305837032074286f * y2 - 0.9141194204840429f * y3 + 0.1623677525612032f * y4;
  const F kC = 0.5334142869106424f * y1 - 1.272736789213631f * y2 + 0.9258856042207512f * y3 - 0.18656310191776226f * y4;
  const F kD = 0.08783463138207234f * y1 - 0.1694162967925622f * y2 + 0.08588057951595272f * y3 - 0.00429891410546283f * y4;
  const F kE = -0.042416883008123074f * y1 + 0.1115693827987602f * y2 - 0.09764676325265872f * y3 + 0.028494263462021576f * y4;
  const F quiet = fromdb(2 / sat) - 1;
  const D G = wasm_f64x2_splat(g);
  for (int o = 0; o < n; o += 32) {
    F *pl = l + o, *pr = r + o;
    if (bands) {
      for (int i = 0; i < 32; i++) {
        D x = wasm_f64x2_mul(wasm_f64x2_promote_low_f32x4(wasm_f32x4_make(pl[i], pr[i], 0, 0)), G);
        for (int b = 0; b < bands; b++) {
          const D *k = c[b]; D y = wasm_f64x2_add(wasm_f64x2_mul(k[0], x), z1[b]);
          z1[b] = wasm_f64x2_add(wasm_f64x2_sub(wasm_f64x2_mul(k[1], x), wasm_f64x2_mul(k[3], y)), z2[b]);
          z2[b] = wasm_f64x2_sub(wasm_f64x2_mul(k[2], x), wasm_f64x2_mul(k[4], y)); x = y;
        }
        V f = wasm_f32x4_demote_f64x2_zero(x); pl[i] = wasm_f32x4_extract_lane(f, 0); pr[i] = wasm_f32x4_extract_lane(f, 1);
      }
      for (int b = 0; b < bands; b++) {   // long silence: let the last traces end at 0 (they'd get very slow)
        D tiny = wasm_f64x2_splat(1e-30); z1[b] = wasm_v128_and(z1[b], wasm_f64x2_gt(wasm_f64x2_abs(z1[b]), tiny)); z2[b] = wasm_v128_and(z2[b], wasm_f64x2_gt(wasm_f64x2_abs(z2[b]), tiny));
      }
    } else for (int i = 0; i < 32; i += 4) { V m = wasm_f32x4_splat(g); ST(pl + i, MUL(L(pl + i), m)); ST(pr + i, MUL(L(pr + i), m)); }
    if (!limit) continue;
    // limiter: how fast to move, once per 32 samples
    F want = (F)asn(det), rate, diff = want > 0 ? todb(gain / want) : 1e9f;
    if (want > gain) {
      maxAtt = -1; F x = diff < -12 ? -12 : diff > 0 ? 0 : diff; x = .25f * (x + 12); F x2 = x * x;
      rate = fromdb(5 / (kA + kB * x + kC * x2 + kD * x2 * x + kE * x2 * x2));
    } else {
      if (diff > 1e8f) diff = 1;
      if (maxAtt == -1 || maxAtt < diff) maxAtt = diff;
      rate = 1 - (F)ex2(lg2(.25f / (maxAtt > .5f ? maxAtt : .5f)) / at);
    }
    F a[32] __attribute__((aligned(16))), gs[32] __attribute__((aligned(16))); V top = wasm_f32x4_splat(0);
    for (int i = 0; i < 32; i += 4) { V m = wasm_f32x4_max(wasm_f32x4_abs(L(pl + i)), wasm_f32x4_abs(L(pr + i))); ST(a + i, m); top = wasm_f32x4_max(top, m); }
    if (wasm_v128_any_true(wasm_f32x4_ge(top, wasm_f32x4_splat(thr)))) {
      for (int i = 0; i < 32; i++) {
        F v = a[i], att = 1, up = quiet;
        if (v >= thr) { F db = todb(v), out = fromdb(-2 + slope * (db + 2)); att = out / v; F ad = -todb(att); if (ad > 2) up = fromdb(ad / sat) - 1; }
        det += (att - det) * (att > det ? up : 1); if (det > 1) det = 1;
        a[i] = det;
      }
    } else { F e = det + (1 - det) * quiet; if (e != det) for (int i = 0; i < 32; i++) { det += (1 - det) * quiet; if (det > 1) det = 1; } }
    if (rate < 1) for (int i = 0; i < 32; i++) gs[i] = gain += (want - gain) * rate;
    else for (int i = 0; i < 32; i++) { gain *= rate; if (gain > 1) gain = 1; gs[i] = gain; }
    const V mg = wasm_f32x4_splat(master), hp = wasm_f32x4_splat(1.5707963267948966f);
    for (int i = 0; i < 32; i += 4) {   // sin(pi/2 * gain), then onto the delayed sound
      V x = MUL(L(gs + i), hp), z = MUL(x, x), p = wasm_f32x4_splat(-2.5052108e-8f);
      p = ADD(MUL(p, z), wasm_f32x4_splat(2.7557319e-6f)); p = ADD(MUL(p, z), wasm_f32x4_splat(-1.9841270e-4f)); p = ADD(MUL(p, z), wasm_f32x4_splat(8.3333333e-3f)); p = ADD(MUL(p, z), wasm_f32x4_splat(-1.6666667e-1f));
      ST(gs + i, MUL(ADD(x, MUL(MUL(x, z), p)), mg));
    }
    for (int i = 0; i < 32; i++) { dl[wr] = pl[i]; dr[wr] = pr[i]; pl[i] = dl[rd] * gs[i]; pr[i] = dr[rd] * gs[i]; wr = (wr + 1) & 1023; rd = (rd + 1) & 1023; }
  }
}

// ---------- added in 1.26.1.15: measuring a song, waveforms, changing the speed ----------
#define BIG 8192
#define A16 __attribute__((aligned(16)))
static F tw_r[3 * BIG / 2] A16, tw_i[3 * BIG / 2] A16;   // twiddles for every size n (a power of 2): 3 lists of n/4 from 3n/4 on
static F xr[BIG] A16, xi[BIG] A16, yr_[BIG] A16, yi_[BIG] A16, wbig[BIG] A16;
__attribute__((export_name("big"))) F *big(int which) { switch (which) { case 0: return tw_r; case 1: return tw_i; default: return wbig; } }
// Forward transform of n points (2,048 to 8,192). Returns 1 when the result is in y instead of x.
static int fftn(F *ar_, F *ai0, F *br_, F *bi0, int size) {
  F *ir = ar_, *ii = ai0, *or_ = br_, *oi = bi0; int n = size, s = 1, side = 0;
  for (; n >= 4; n >>= 2, s <<= 2, side ^= 1) {
    const int n1 = n >> 2; const F *wr = tw_r + 3 * n1, *wi = tw_i + 3 * n1;
    if (s == 1) for (int p = 0; p < n1; p += 4) {
      V a = L(ir + p), b = L(ir + p + n1), c = L(ir + p + 2 * n1), d = L(ir + p + 3 * n1), e = L(ii + p), f = L(ii + p + n1), g = L(ii + p + 2 * n1), h = L(ii + p + 3 * n1);
      V t0r = ADD(a, c), t0i = ADD(e, g), t1r = SUB(a, c), t1i = SUB(e, g), t2r = ADD(b, d), t2i = ADD(f, h), t3r = SUB(b, d), t3i = SUB(f, h);
      V u2r = SUB(t0r, t2r), u2i = SUB(t0i, t2i), u1r = ADD(t1r, t3i), u1i = SUB(t1i, t3r), u3r = SUB(t1r, t3i), u3i = ADD(t1i, t3r);
      V y0r = ADD(t0r, t2r), y0i = ADD(t0i, t2i), r = L(wr + p), i = L(wi + p), y1r = SUB(MUL(u1r, r), MUL(u1i, i)), y1i = ADD(MUL(u1r, i), MUL(u1i, r));
      r = L(wr + n1 + p); i = L(wi + n1 + p); V y2r = SUB(MUL(u2r, r), MUL(u2i, i)), y2i = ADD(MUL(u2r, i), MUL(u2i, r));
      r = L(wr + 2 * n1 + p); i = L(wi + 2 * n1 + p); V y3r = SUB(MUL(u3r, r), MUL(u3i, i)), y3i = ADD(MUL(u3r, i), MUL(u3i, r));
      TR(y0r, y1r, y2r, y3r, or_ + 4 * p) TR(y0i, y1i, y2i, y3i, oi + 4 * p)
    } else for (int p = 0; p < n1; p++) {
      V W1r = wasm_f32x4_splat(wr[p]), W1i = wasm_f32x4_splat(wi[p]), W2r = wasm_f32x4_splat(wr[n1 + p]), W2i = wasm_f32x4_splat(wi[n1 + p]), W3r = wasm_f32x4_splat(wr[2 * n1 + p]), W3i = wasm_f32x4_splat(wi[2 * n1 + p]);
      const F *Ar = ir + s * p, *Ai = ii + s * p; const int q1 = s * n1; F *Or = or_ + s * 4 * p, *Oi = oi + s * 4 * p;
      for (int q = 0; q < s; q += 4) {
        V a = L(Ar + q), b = L(Ar + q1 + q), c = L(Ar + 2 * q1 + q), d = L(Ar + 3 * q1 + q), e = L(Ai + q), f = L(Ai + q1 + q), g = L(Ai + 2 * q1 + q), h = L(Ai + 3 * q1 + q);
        V t0r = ADD(a, c), t0i = ADD(e, g), t1r = SUB(a, c), t1i = SUB(e, g), t2r = ADD(b, d), t2i = ADD(f, h), t3r = SUB(b, d), t3i = SUB(f, h);
        V u2r = SUB(t0r, t2r), u2i = SUB(t0i, t2i), u1r = ADD(t1r, t3i), u1i = SUB(t1i, t3r), u3r = SUB(t1r, t3i), u3i = ADD(t1i, t3r);
        ST(Or + q, ADD(t0r, t2r)); ST(Oi + q, ADD(t0i, t2i));
        ST(Or + s + q, SUB(MUL(u1r, W1r), MUL(u1i, W1i))); ST(Oi + s + q, ADD(MUL(u1r, W1i), MUL(u1i, W1r)));
        ST(Or + 2 * s + q, SUB(MUL(u2r, W2r), MUL(u2i, W2i))); ST(Oi + 2 * s + q, ADD(MUL(u2r, W2i), MUL(u2i, W2r)));
        ST(Or + 3 * s + q, SUB(MUL(u3r, W3r), MUL(u3i, W3i))); ST(Oi + 3 * s + q, ADD(MUL(u3r, W3i), MUL(u3i, W3r)));
      }
    }
    F *t = ir; ir = or_; or_ = t; t = ii; ii = oi; oi = t;
  }
  if (n == 2) {
    const int h = size >> 1; side ^= 1;
    for (int q = 0; q < h; q += 4) { V a = L(ir + q), b = L(ir + h + q), c = L(ii + q), d = L(ii + h + q); ST(or_ + q, ADD(a, b)); ST(or_ + h + q, SUB(a, b)); ST(oi + q, ADD(c, d)); ST(oi + h + q, SUB(c, d)); }
  }
  return side;
}
static inline F sum4(V v) { return wasm_f32x4_extract_lane(v, 0) + wasm_f32x4_extract_lane(v, 1) + wasm_f32x4_extract_lane(v, 2) + wasm_f32x4_extract_lane(v, 3); }
// One moment of 8,192 samples (the window is in big(2)): the power of the centre (out 0-29) and the sides (30-59) in 30 bands; band t = transform bins edge[t] to edge[t + 1] - 1.
__attribute__((export_name("even"))) void even(const F *l, const F *r, const int *edge, double *out) {
  const V half = wasm_f32x4_splat(.5f);
  for (int i = 0; i < BIG; i += 4) { V a = L(l + i), b = L(r + i), w = MUL(L(wbig + i), half); ST(xr + i, MUL(ADD(a, b), w)); ST(xi + i, MUL(SUB(a, b), w)); }
  const int side = fftn(xr, xi, yr_, yi_, BIG); const F *zr = side ? yr_ : xr, *zi = side ? yi_ : xi;
  for (int t = 0; t < 30; t++) {
    int k = edge[t], e = edge[t + 1]; V m = wasm_f32x4_splat(0), s = m; F ms = 0, ss = 0;
    for (; k + 4 <= e; k += 4) { V a = L(zr + k), b = L(zi + k), c = REV(L(zr + BIG - k - 3)), d = REV(L(zi + BIG - k - 3)), p = ADD(a, c), q = SUB(b, d), u = ADD(b, d), v = SUB(a, c);
      m = ADD(m, ADD(MUL(p, p), MUL(q, q))); s = ADD(s, ADD(MUL(u, u), MUL(v, v))); }
    for (; k < e; k++) { F a = zr[k], b = zi[k], c = zr[BIG - k], d = zi[BIG - k]; ms += (a + c) * (a + c) + (b - d) * (b - d); ss += (b + d) * (b + d) + (a - c) * (a - c); }
    out[t] = (double)sum4(m) + ms; out[30 + t] = (double)sum4(s) + ss;
  }
}
// Waveforms: the loudest of every second sample in bars i0 to i1 - 1 (per = samples per bar; the samples given start at number from). r = 0: mono.
__attribute__((export_name("peaks"))) void peaks(const F *l, const F *r, int from, int len, double per, int i0, int i1, F *out) {
  for (int i = i0; i < i1; i++) {
    int a = (int)(i * per), b = (int)((i + 1) * per); if (b > len) b = len; F top = 0;
    for (int c = 0; c < (r ? 2 : 1); c++) { const F *p = (c ? r : l) - from; int j = a; V m = wasm_f32x4_splat(0);
      for (; j + 8 <= b; j += 8) m = wasm_f32x4_max(m, wasm_f32x4_abs(wasm_i32x4_shuffle(L(p + j), L(p + j + 4), 0, 2, 4, 6)));
      F x[4] A16; ST(x, m); for (int k = 0; k < 4; k++) if (x[k] > top) top = x[k];
      for (; j < b; j += 2) { F v = p[j] < 0 ? -p[j] : p[j]; if (v > top) top = v; } }
    out[i - i0] = top;
  }
}
// The same from 16-bit samples (nc channels, one after the other): every sample
__attribute__((export_name("peaks16"))) void peaks16(const short *s, int nc, int from, int len, double per, int i0, int i1, F *out) {
  for (int i = i0; i < i1; i++) {
    int a = (int)(i * per), b = (int)((i + 1) * per); if (b > len) b = len; int j = (a - from) * nc, e = (b - from) * nc, top = 0; V m = wasm_i16x8_splat(0);
    for (; j + 8 <= e; j += 8) m = wasm_u16x8_max(m, wasm_i16x8_abs(L(s + j)));
    unsigned short x[8] A16; ST(x, m); for (int k = 0; k < 8; k++) if (x[k] > top) top = x[k];
    for (; j < e; j++) { int v = s[j] < 0 ? -s[j] : s[j]; if (v > top) top = v; }
    out[i - i0] = top / 32768.f;
  }
}
// ---- another speed, same pitch: the phase vocoder of stretchWorker (see there), four notes at a time ----
#define VH 2052
static F vl1[VH] A16, vl2[VH] A16, vr1[VH] A16, vr2[VH] A16, vzr[VH + 8] A16, vzi[VH + 8] A16, oaL[4096] A16, oaR[4096] A16, A_r[4096] A16, A_i[4096] A16;
static inline double rnd(double x) { return __builtin_floor(x + .5); }
static void take(const short *pcm, int nc, int total, double pos, int n, F *re, F *im) {
  const int p = (int)rnd(pos); const F sc = 1.f / 32768;
  for (int i = 0; i < n; i++) { const int k = p + i; if (k < 0 || k >= total) { re[i] = im[i] = 0; continue; } const F w = wbig[i] * sc; re[i] = pcm[k * nc] * w; im[i] = nc > 1 ? pcm[k * nc + 1] * w : 0; }
}
static inline short s16(F v) { v = __builtin_floorf(v + .5f); return v > 32767 ? 32767 : v < -32768 ? -32768 : (short)v; }
__attribute__((export_name("vocoder"))) void vocoder(const short *pcm, int nc, int total, int at, double f, short *res, int out, int n) {   // n: 2,048 or 4,096; its window is in big(2)
  const int hop = n / 4, h = n / 2; int first = 1; const F k32 = 32768.f / n / 1.5f; const V half = wasm_f32x4_splat(.5f), one = wasm_f32x4_splat(1), tiny = wasm_f32x4_splat(1e-14f);
  for (int i = 0; i < 4096; i++) oaL[i] = oaR[i] = 0;
  for (int o = -h; o < out; o += hop) {
    const double pos = at + (double)(o + h) * f - h; take(pcm, nc, total, pos, n, A_r, A_i); int sd = fftn(A_r, A_i, yr_, yi_, n);
    if (sd) for (int i = 0; i < n; i += 4) { ST(A_r + i, L(yr_ + i)); ST(A_i + i, L(yi_ + i)); }
    if (!first) {
      take(pcm, nc, total, pos - hop, n, xr, xi); sd = fftn(xr, xi, yr_, yi_, n); const F *br = sd ? yr_ : xr, *bi_ = sd ? yi_ : xi; F *zr = vzr + 1, *zi = vzi + 1;
#define ZED(k) { const int m = (n - (k)) & (n - 1); const F lr = (br[k] + br[m]) * .5f, li = (bi_[k] - bi_[m]) * .5f, rr = (bi_[k] + bi_[m]) * .5f, ri = (br[m] - br[k]) * .5f; \
        zr[k] = vl1[k] * lr + vl2[k] * li + vr1[k] * rr + vr2[k] * ri; zi[k] = vl2[k] * lr - vl1[k] * li + vr2[k] * rr - vr1[k] * ri; }
      ZED(0) int k = 1;
      for (; k + 4 <= h; k += 4) { const V a = L(br + k), b = L(bi_ + k), c = REV(L(br + n - k - 3)), d = REV(L(bi_ + n - k - 3)), lr = MUL(ADD(a, c), half), li = MUL(SUB(b, d), half), rr = MUL(ADD(b, d), half), ri = MUL(SUB(c, a), half);
        const V p1 = L(vl1 + k), p2 = L(vl2 + k), q1 = L(vr1 + k), q2 = L(vr2 + k);
        ST(zr + k, ADD(ADD(MUL(p1, lr), MUL(p2, li)), ADD(MUL(q1, rr), MUL(q2, ri)))); ST(zi + k, ADD(SUB(MUL(p2, lr), MUL(p1, li)), SUB(MUL(q2, rr), MUL(q1, ri)))); }
      for (; k <= h; k++) ZED(k)
      vzr[0] = vzi[0] = 0; zr[h + 1] = zi[h + 1] = 0;   // (nothing beyond the lowest and the highest note)
    }
    { const F *zr = vzr + 1, *zi = vzi + 1;
#define ONEK(k) { const int m = (n - (k)) & (n - 1); F ur = 1, ui = 0; if (!first) { ur = zr[k] + zr[(k) - 1] + zr[(k) + 1]; ui = zi[k] + zi[(k) - 1] + zi[(k) + 1]; F g = __builtin_sqrtf(ur * ur + ui * ui); if (g > 1e-14f) { ur /= g; ui /= g; } else { ur = 1; ui = 0; } } \
        const F lr = (A_r[k] + A_r[m]) * .5f, li = (A_i[k] - A_i[m]) * .5f, rr = (A_i[k] + A_i[m]) * .5f, ri = (A_r[m] - A_r[k]) * .5f, l1 = lr * ur - li * ui, l2 = lr * ui + li * ur, r1 = rr * ur - ri * ui, r2 = rr * ui + ri * ur; \
        vl1[k] = l1; vl2[k] = l2; vr1[k] = r1; vr2[k] = r2; A_r[k] = l1 - r2; A_i[k] = l2 + r1; if (m != (k)) { A_r[m] = l1 + r2; A_i[m] = r1 - l2; } }
      ONEK(0) int k = 1;
      for (; k + 4 <= h; k += 4) {
        V ur = one, ui = wasm_f32x4_splat(0);
        if (!first) { ur = ADD(L(zr + k), ADD(L(zr + k - 1), L(zr + k + 1))); ui = ADD(L(zi + k), ADD(L(zi + k - 1), L(zi + k + 1))); const V g = wasm_f32x4_sqrt(ADD(MUL(ur, ur), MUL(ui, ui))), ok = wasm_f32x4_gt(g, tiny), iv = wasm_f32x4_div(one, g);
          ur = wasm_v128_bitselect(MUL(ur, iv), one, ok); ui = wasm_v128_and(MUL(ui, iv), ok); }
        F *pr = A_r + n - k - 3, *pi = A_i + n - k - 3; const V a = L(A_r + k), b = L(A_i + k), c = REV(L(pr)), d = REV(L(pi)), lr = MUL(ADD(a, c), half), li = MUL(SUB(b, d), half), rr = MUL(ADD(b, d), half), ri = MUL(SUB(c, a), half);
        const V l1 = SUB(MUL(lr, ur), MUL(li, ui)), l2 = ADD(MUL(lr, ui), MUL(li, ur)), r1 = SUB(MUL(rr, ur), MUL(ri, ui)), r2 = ADD(MUL(rr, ui), MUL(ri, ur));
        ST(vl1 + k, l1); ST(vl2 + k, l2); ST(vr1 + k, r1); ST(vr2 + k, r2); ST(A_r + k, SUB(l1, r2)); ST(A_i + k, ADD(l2, r1)); const V e = ADD(l1, r2), g = SUB(r1, l2); ST(pr, REV(e)); ST(pi, REV(g));
      }
      for (; k <= h; k++) ONEK(k)
    }
    first = 0; sd = fftn(A_i, A_r, yi_, yr_, n); const F *zr = sd ? yr_ : A_r, *zi = sd ? yi_ : A_i;   // swapped = the inverse
    const V sc = wasm_f32x4_splat(k32);
    for (int i = 0; i < n; i += 4) { const V w = MUL(L(wbig + i), sc); ST(oaL + i, ADD(L(oaL + i), MUL(L(zr + i), w))); ST(oaR + i, ADD(L(oaR + i), MUL(L(zi + i), w))); }
    for (int i = 0; i < hop; i++) { const int k = o + i; if (k < 0 || k >= out) continue; res[k * nc] = s16(oaL[i]); if (nc > 1) res[k * nc + 1] = s16(oaR[i]); }   // nothing is added to these any more
    for (int i = 0; i < n - hop; i += 4) { ST(oaL + i, L(oaL + i + hop)); ST(oaR + i, L(oaR + i + hop)); }
    for (int i = n - hop; i < n; i += 4) { ST(oaL + i, wasm_f32x4_splat(0)); ST(oaR + i, wasm_f32x4_splat(0)); }
  }
}
// ---- another speed, the pitch follows it: resampling. tab: steps lists of taps weights (taps a multiple of 8), one per position between two samples ----
__attribute__((export_name("resample"))) void resample(const short *pcm, int nc, int total, int at, double f, short *res, int out, const F *tab, int taps, int steps) {
  const int half = taps / 2;
  for (int i = 0; i < out; i++) {
    const double x = at + i * f; int ip = (int)__builtin_floor(x), ph = (int)rnd((x - ip) * steps); if (ph == steps) { ph = 0; ip++; }
    const F *w = tab + ph * taps; const int k0 = ip - half + 1;
    if (k0 >= 0 && k0 + taps <= total) {
      V a = wasm_f32x4_splat(0), b = a, g = a; const short *s = pcm + k0 * nc;
      if (nc == 2) for (int k = 0; k < taps; k += 4) { const V v = L(s + k * 2), q = L(w + k); a = ADD(a, MUL(wasm_f32x4_convert_i32x4(wasm_i32x4_shr(wasm_i32x4_shl(v, 16), 16)), q)); b = ADD(b, MUL(wasm_f32x4_convert_i32x4(wasm_i32x4_shr(v, 16)), q)); g = ADD(g, q); }
      else for (int k = 0; k < taps; k += 4) { const V v = wasm_i32x4_load16x4(s + k), q = L(w + k); a = ADD(a, MUL(wasm_f32x4_convert_i32x4(v), q)); g = ADD(g, q); }
      const F y = 1 / sum4(g); res[i * nc] = s16(sum4(a) * y); if (nc == 2) res[i * nc + 1] = s16(sum4(b) * y);
    } else { F a = 0, b = 0, g = 0; for (int k = 0; k < taps; k++) { const int j = k0 + k; if (j < 0 || j >= total) continue; a += pcm[j * nc] * w[k]; if (nc == 2) b += pcm[j * nc + 1] * w[k]; g += w[k]; }
      if (g == 0) g = 1; res[i * nc] = s16(a / g); if (nc == 2) res[i * nc + 1] = s16(b / g); }
  }
}
