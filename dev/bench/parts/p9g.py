# 1.26.1.14 BETA: "Even out song volumes" evens out each equalizer section by itself.
# Before: one number for the whole song, measured after your equalizer. With a big bass boost that number was nearly all bass, so songs with much
# bass got their voices turned down with it, and a song could go down by 15 dB at most, so loud songs stayed louder than the rest.
# Now each song is measured once, before the equalizer (how much sound it has in 30 narrow bands, centre and sides). From that it's worked out, without
# touching the sound, how much each of the 10 sections must change to match an ordinary, balanced song. Your equalizer comes on top, and what it does
# to the volume is worked out for that ordinary song too, so it's the same for every song.
CUT("// Volume leveling measures the song's loudness after your EQ.", "const fxRender =", r"""// ---------- even volumes, section by section ----------
// EVEN_REF: how loud each equalizer section is in ordinary, balanced music (dB). Every song is brought to this, then your equalizer is added.
const EVEN_REF = [-10, 0, 0, -2.5, -5, -8, -11, -14, -18, -27], EVEN_UP = [9, 9, 9, 9, 9, 9, 9, 9, 9, 4], EVEN_DOWN = [15, 15, 15, 15, 15, 15, 15, 15, 12, 6];   // at most this much per section (dB): what a song hardly has isn't blown up, and the very top says more about the MP3 than about the music
const EVEN_HZ = [...Array(30)].map((_, t) => 31.25 * 2 ** ((t - 1) / 3));   // three narrow bands per section
const pow10 = db => 10 ** (db / 10), dB10 = p => 10 * Math.log10(p + 1e-12);
const EVEN_EAR = EVEN_HZ.map(f => {   // how loud each band sounds to people: the K curve of the broadcast standard (BS.1770)
  const at = (b, a) => { const w = 2 * Math.PI * f / 48000, c = Math.cos(w), s = Math.sin(w), c2 = Math.cos(2 * w), s2 = Math.sin(2 * w), m = x => (x[0] + x[1] * c + x[2] * c2) ** 2 + (x[1] * s + x[2] * s2) ** 2; return m(b) / m(a); };
  return at([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]) * at([1, -2, 1], [1, -1.99004745483398, .99007225036621]);
});
// Measured once per song (and per ✂ cut), then remembered: 30 numbers for the centre and 30 for the sides, in half dB.
const evenCache = readLS('sp-even') || {}; try { localStorage.removeItem('sp-levels'); } catch (e) {}   // (sp-levels: the old measurements)
const evenKey = sid => `${sid}|${JSON.stringify(skipOf(sid) || 0)}`;
async function evenMeasure(buf) {   // up to 150 moments spread over the song; quiet ones don't count
  const N = 8192, sr = buf.sampleRate, L = buf.getChannelData(0), R = buf.numberOfChannels > 1 ? buf.getChannelData(1) : L, F = Math.min(150, Math.max(1, Math.floor(buf.length / N)));
  const re = new Float64Array(N), im = new Float64Array(N), win = Float64Array.from({length: N}, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / N)), T = new Int8Array(N / 2).fill(-1), got = [];
  for (let k = 1; k < N / 2; k++) { const t = Math.round(3 * Math.log2(k * sr / N / 31.25)) + 1; T[k] = t < 0 || t > 29 ? -1 : t; }
  for (let j = 0; j < F; j++) {
    const at = Math.max(0, Math.round((buf.length - N) * (F > 1 ? j / (F - 1) : .5))), p = new Float64Array(60); let ear = 0;
    for (let i = 0; i < N; i++) { const l = L[at + i] || 0, r = R[at + i] || 0; re[i] = (l + r) * .5 * win[i]; im[i] = (l - r) * .5 * win[i]; }
    fft(re, im, false);
    for (let k = 1; k < N / 2; k++) if (T[k] >= 0) {   // centre and sides out of the one transform
      const n = N - k, a = re[k], b = im[k], c = re[n], d = im[n]; p[T[k]] += (a + c) ** 2 + (b - d) ** 2; p[30 + T[k]] += (b + d) ** 2 + (a - c) ** 2;
    }
    for (let t = 0; t < 30; t++) ear += (p[t] += 1e-9) * EVEN_EAR[t] + (p[30 + t] += 1e-9) * EVEN_EAR[t];
    got.push({p, ear}); if (j % 12 === 11 && !document.hidden) await yieldNow();
  }
  const mean = x => x.reduce((a, g) => a + g.ear, 0) / x.length, loud = got.filter(g => g.ear > mean(got) * .1);
  return [...Array(60)].map((_, t) => Math.round(2 * dB10(loud.reduce((a, g) => a + g.p[t], 0) / loud.length / N / N / .75)));   // (.75: one side of the spectrum, the window, two halves above)
}
async function songSpec(base, sid) {
  const key = evenKey(sid); if (evenCache[key]) return evenCache[key];
  const s = evenCache[key] = await evenMeasure(base), keys = Object.keys(evenCache); if (keys.length > 600) delete evenCache[keys[0]];
  saveSoon('sp-even', () => evenCache); return s;
}
// What an equalizer does to each of the 60 bands (as power)
function evenEq(gains) {
  if (!gains) return Array(60).fill(1);
  if (isAdv(gains)) { const {gM, gS} = advCurves(gains.adv, 2048, 44100), at = (g, f) => { const k = f * 2048 / 44100, i = Math.floor(k), v = g[i] + (g[Math.min(1024, i + 1)] - g[i]) * (k - i); return v * v; };
    return [...EVEN_HZ.map(f => at(gM, f)), ...EVEN_HZ.map(f => at(gS, f))]; }
  const co = eqCo(gains, 44100), one = EVEN_HZ.map(f => { let g = 1; const w = 2 * Math.PI * f / 44100, c = Math.cos(w), s = Math.sin(w), c2 = Math.cos(2 * w), s2 = Math.sin(2 * w);
    for (let i = 0; i < co.length; i += 5) g *= ((co[i] + co[i + 1] * c + co[i + 2] * c2) ** 2 + (co[i + 1] * s + co[i + 2] * s2) ** 2) / ((1 + co[i + 3] * c + co[i + 4] * c2) ** 2 + (co[i + 3] * s + co[i + 4] * s2) ** 2);
    return g; });
  return [...one, ...one];
}
const EVEN_SONG = [...EVEN_REF, ...EVEN_REF.map(v => v - 10)].flatMap(v => Array(3).fill(pow10(v) / 3.3));   // the ordinary song, in the same 60 bands (its sides 10 dB below its centre)
const evenSum = (p, eq, ear) => { let a = 0; for (let t = 0; t < 60; t++) a += p[t] * (eq ? eq[t] : 1) * (ear ? ear[t % 30] : 1); return a; };
const EVEN_LOUD = dB10(evenSum(EVEN_SONG, null, EVEN_EAR));
// {even: dB per section to even this song out, change: dB for the whole song (your equalizer's extra loudness taken off again)}
const evenDone = new WeakMap();   // the song's own part of the sum doesn't change while you slide
function evenOut(spec, gains) {
  let d = evenDone.get(spec); if (!d) evenDone.set(spec, d = evenSong(spec));
  const yours = Math.max(-12, dB10(evenSum(EVEN_SONG, evenEq(gains))) - dB10(evenSum(EVEN_SONG)));   // the same for every song
  return {even: d.even, change: Math.min(20, d.up - EVEN_LOUD + LEVEL_TARGETS[S().levelTarget] + 0.8) - yours};
}
function evenSong(spec) {
  const p = spec.map(h => pow10(h / 2)), sec = (eq, b) => { let a = 0; for (const o of [0, 30]) for (let t = b * 3; t < b * 3 + 3; t++) a += p[o + t] * eq[o + t]; return dB10(a); };
  const none = Array(60).fill(1), was = EVEN_REF.map((_, b) => sec(none, b)), even = Array(10).fill(0); let eq = none, up = 0;
  for (let n = 0; n < 12; n++) {   // neighbouring sections overlap, so get there in a few steps
    up = EVEN_LOUD - dB10(evenSum(p, eq, EVEN_EAR));   // as loud as the ordinary song, to people's ears
    for (let b = 0; b < 10; b++) { const want = Math.max(-EVEN_DOWN[b], Math.min(EVEN_UP[b], EVEN_REF[b] - up - was[b])); even[b] = Math.max(-EVEN_DOWN[b] - 3, Math.min(EVEN_UP[b] + 3, even[b] + (want - (sec(eq, b) - was[b])) * .7)); }
    eq = evenEq(even);
  }
  up = EVEN_LOUD - dB10(evenSum(p, eq, EVEN_EAR));
  return {even: even.map(v => Math.round(v * 10) / 10), up};
}
""")
CUT("const fxRender =", "async function levelFor(", """const levelKnown = sid => !S().leveling || !!evenCache[evenKey(sid)];
""")
CUT("async function levelFor(", "// Everything in one pass: volume, EQ", """async function levelFor(base, sid, gains) {
  if (!S().leveling) return {even: null, change: !gains ? 0 : -(isAdv(gains) ? advMaxBoostDb(gains) : Math.max(0, ...gains)) * 0.85};   // EQ only: make room for boosts
  const E = evenOut(await songSpec(base, sid), gains); levelOf[sid] = E.change; return E;
}
""")
# the evening-out goes through the same 10 filters as the equalizer: added up, so it costs nothing extra
R("async function renderChain(buf, gains, g) {", "const addUp = (a, b) => a && b ? a.map((v, i) => v + b[i]) : a || b || null;\nasync function renderChain(buf, gains, g, even) {")
R("co: eqCo(adv ? null : gains, buf.sampleRate), limit: true}, 3);", "co: eqCo(adv ? even : addUp(gains, even), buf.sampleRate), limit: true}, 3);")
R("  return renderNative(buf, gains, g);\n}\nasync function renderNative(buf, gains, g) {", "  return renderNative(buf, gains, g, even);\n}\nasync function renderNative(buf, gains, g, even) {")
R("  if (isAdv(gains)) { buf = await advApply(buf, gains); gains = null; }", "  if (isAdv(gains)) { buf = await advApply(buf, gains); gains = null; } gains = addUp(gains, even);")
R("  const change = await levelFor(buf, sid, gains);\n  const g = amp(change)", "  const {change, even} = await levelFor(buf, sid, gains);\n  const g = amp(change)")
R("  return {buf, ranges, gains, g, plain:", "  return {buf, ranges, gains, g, even, plain:")
R("await renderChain(P.buf, P.gains, P.g);", "await renderChain(P.buf, P.gains, P.g, P.even);")
R("!levelKnown(sid, gains) ||", "!levelKnown(sid) ||")
R("  const change = await levelFor(buf, sid, gains), g = amp(change)", "  const {change, even} = await levelFor(buf, sid, gains), g = amp(change)")
R("await renderChain(part, gains, g);", "await renderChain(part, gains, g, even);")
R("await renderChain(part, P.gains, P.g);", "await renderChain(part, P.gains, P.g, P.even);")
R("const change = levelKnown(s.id, gains) ? await levelFor(buf, s.id, gains) : await", "const {change, even} = levelKnown(s.id) ? await levelFor(buf, s.id, gains) : await")
R("heard = await renderChain(buf, gains, g);", "heard = await renderChain(buf, gains, g, even);")
# live: the same sums, so what you hear while sliding is what you get
R("previewBuf = null, previewLevel = 0,", "previewBuf = null, previewSpec = null,")
R("function liveGraphGain() { return (S().leveling ? amp(previewLevel) :", "function liveGraphGain(E) { return (E ? amp(E.change) :")
R("      previewBuf = {sid, buf};\n", "")
CUT("      // Measure this song's leveling so the live version", "    } catch (e) { return; } finally { if (previewLoading === sid)", """      const spec = S().leveling ? await songSpec(buf, sid) : null;   // (first: nothing is heard before it's as loud as it should be)
      if (!track || track.sid !== sid || !$('eq').classList.contains('on')) return;
      previewSpec = spec; previewBuf = {sid, buf};
""")
R("  const t = actx.currentTime;\n  gains.forEach((g, i) => instant", "  const t = actx.currentTime, E = S().leveling && previewSpec ? evenOut(previewSpec, gains) : null, head = liveGraphGain(E);\n  addUp(gains, E && E.even).forEach((g, i) => instant")
R("  const head = liveGraphGain();\n", "")
R("L.node.connect(L.gain); addLimiter(L.ctx, L.gain)", "L.even = EQ_BANDS.map((f, i) => { const n = L.ctx.createBiquadFilter(); n.type = i === 0 ? 'lowshelf' : i === EQ_BANDS.length - 1 ? 'highshelf' : 'peaking'; n.frequency.value = f; n.Q.value = 1.4; return n; });\n      L.even.reduce((a, n) => a.connect(n), L.node).connect(L.gain); addLimiter(L.ctx, L.gain)")
CUT("      const lv = S().leveling ? (levelOf[sid] ??", "      if (!$('advEq')", "      const spec = S().leveling ? await songSpec(buf, sid) : null;\n")
R("L.buf = {sid, buf, level: lv};", "L.buf = {sid, buf, spec};")
R("  const g = (S().leveling && L.buf ? amp(L.buf.level) :", "  const E = S().leveling && L.buf && L.buf.spec ? evenOut(L.buf.spec, spec) : null, t = L.ctx.currentTime;\n  L.even.forEach((n, i) => { const v = E ? E.even[i] : 0; instant ? (n.gain.value = v) : n.gain.setTargetAtTime(v, t, 0.02); });\n  const g = (E ? amp(E.change) :")
R("<small>Plays every song at about the same loudness, so quiet songs come up and loud ones come down.</small>", "<small>Plays every song equally loud, with each equalizer section (bass, voices, treble…) evened out by itself. Your equalizer is added on top, the same for every song.</small>")
R("if (typeof levelCache !== 'undefined') { for (const k of Object.keys(levelCache)) if (k.startsWith(id + '|')) delete levelCache[k]; saveSoon('sp-levels', () => levelCache); }", "for (const k of Object.keys(evenCache)) if (k.startsWith(id + '|')) { delete evenCache[k]; saveSoon('sp-even', () => evenCache); }")
R("// Average loudness in dB, ignoring silence (so quiet intros/gaps don't count).\n", "")
CUT("async function loudnessDb(buf) {", "async function toWav(buf", "")
R("const APP_VERSION = '2026.12.31.1\'", "const APP_VERSION = '2026.12.31.2'"); R("const APP_NAME = '1.26.1.13 BETA'", "const APP_NAME = '1.26.1.14 BETA'")
_n15 = {"v": "1.26.1.14 BETA", "name": "Every section evened out", "items": [
 {"t": "\"Even out song volumes\" now evens out each equalizer section by itself: bass, voices, treble and the rest.", "d": "Each song is measured once, in the same 10 sections as the equalizer, and brought to the same balance. Your equalizer is added on top, the same for every song. A section a song hardly has is lifted by 9 dB at most, so silence doesn't turn into rumble or hiss."},
 {"t": "Fixed: with a big bass boost some songs were louder than others.", "d": "A song could be turned down by 15 dB at most, which a big boost needs more than. And songs with a lot of bass got their voices turned down with it."},
 {"t": "Equalizer screens: what you hear while sliding is now exactly as loud as the finished song.", "d": ""}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n15, ensure_ascii=False) + "]; patchNotes = () => all;")
