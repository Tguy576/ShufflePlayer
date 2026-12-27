for (let i = 0; i < 100 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100));
const s1 = lib.folders.find(f => f.name === 'Real').songs[0], blob = await (await fetch(songPath(s1))).blob();
const buf = await decodeSong(blob), pk = b => { let m = 0, r = 0; const x = b.getChannelData(0); for (let i = 0; i < x.length; i++) { m = Math.max(m, Math.abs(x[i])); r += x[i] * x[i]; } return [b.length, b.sampleRate, b.numberOfChannels, m, Math.sqrt(r / x.length)]; };

const parts = advS().parts; const D = await dsp(); const w = []; 
const H=1024; const W = new Worker(URL.createObjectURL(new Blob([DSP_WORKER], {type:'application/javascript'})));
const r = await new Promise(res => { W.onmessage = e => res(['msg', e.data.bad || 'ok ' + e.data.l.length]); W.onerror = e => res(['err', e.message, e.lineno, e.filename]); W.onmessageerror = e => res(['msgerr']); W.postMessage({mod: D.mod}); const l = new Float32Array(50*H), q = new Float32Array(50*H), c = advCurves(parts, 2048, 44100); setTimeout(() => res('timeout'), 4000); W.postMessage({id: 1, hops: 48, l, r: q, gM: c.gM, gS: c.gS}, [l.buffer, q.buffer]); });
return {r, parts: JSON.stringify(parts).slice(0,300)};
