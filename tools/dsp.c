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
