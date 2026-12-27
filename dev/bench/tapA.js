for (let i = 0; i < 300 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100));
backup = () => {}; pingPc = () => {}; sync = async () => {}; const W = ms => new Promise(r => setTimeout(r, ms)), errs = []; let okN = 0;
const real = lib.folders.find(f => f.name === 'Real'), ids = [1, 2, 3].map(n => real.songs.find(s => s.file.includes(' ' + n)).id); S().leveling = false; S().trans = 'normal'; st.settings.eq = {on: true, gains: [6, 4, 2, 0, -2, 0, 2, 4, 5, 6], preset: 'x'};
const adds = []; for (const m of ['src']) { const d = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'src'); Object.defineProperty(audio, 'src', {get() { return d.get.call(this); }, set(v) { adds.push(Math.round(performance.now())); d.set.call(this, v); }}); }
let gap = 2500; const t0 = performance.now();
audio.addEventListener('error', () => { const u = audio.src, c = audio.error && audio.error.code; fetch(u).then(async r => errs.push({t: Math.round(performance.now() - t0), code: c, readable: (await r.blob()).size, current: u === currentUrl, sets: adds.slice(-3).map(x => Math.round(performance.now()) - x)}), e => errs.push({code: c, readable: false, u: u.slice(0, 20), current: u === currentUrl})); }, true);
const go = goNext; goNext = r => { if (r === 'ended' && audio.error) return; go(r); };
for (let k = 0; k < 14 && performance.now() - t0 < 40000; k++) { playFrom(real.id, ids[k % 3]); await W(gap); if (!audio.paused && audio.currentTime > 0) okN++; }
return {okN, errs, ver: APP_VERSION};
