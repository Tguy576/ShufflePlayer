// Shuffle Player audio kernels (WebAssembly SIMD). No libc.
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
__attribute__((export_name("tables"))) F *tables(int which, int pass, int w) {
  switch (which) { case 0: return twr[pass][w]; case 1: return twi[pass][w]; case 2: return win; case 3: return gM; case 4: return gS; case 5: return ar; default: return ai; }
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
