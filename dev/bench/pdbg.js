for (let i = 0; i < 300 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100));
backup = () => {}; pingPc = () => {}; sync = async () => {}; const W = ms => new Promise(r => setTimeout(r, ms)), ev = [], t0 = performance.now(), nm = id => (allFolder().songs.find(s => s.id === id) || {}).file;
const real = lib.folders.find(f => f.name === 'Real'), id = n => real.songs.find(s => s.file.includes(' ' + n)).id; st.folders[real.id].mode = 'order'; S().leveling = false; S().trans = 'normal'; st.settings.eq = {on: true, gains: [6, 4, 2, 0, -2, 0, 2, 4, 5, 6], preset: 'x'};
const g0 = goNext; goNext = r => { ev.push([Math.round(performance.now() - t0), 'goNext ' + r, nm(track && track.sid), audio.currentTime, audio.duration]); g0(r); };
for (const e of ['ended', 'error', 'pause', 'playing', 'emptied', 'loadedmetadata']) audio.addEventListener(e, () => ev.push([Math.round(performance.now() - t0), e, nm(track && track.sid), +audio.currentTime.toFixed(2), audio.duration, audio.error && audio.error.message]));
playFrom(real.id, id(1)); for (let i = 0; i < 11; i++) { await W(1000); ev.push([Math.round(performance.now() - t0), 'tick', nm(track.sid), +audio.currentTime.toFixed(1), upNext && nm(upNext.sid), upNext && upNext.processed, jobRunning]); }
return ev;
