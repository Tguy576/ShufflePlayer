for (let i = 0; i < 100 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100));
const s1 = lib.folders.find(f => f.name === 'Real').songs[0], blob = await (await fetch(songPath(s1))).blob();
const buf = await decodeSong(blob), pk = b => { let m = 0, r = 0; const x = b.getChannelData(0); for (let i = 0; i < x.length; i++) { m = Math.max(m, Math.abs(x[i])); r += x[i] * x[i]; } return [b.length, b.sampleRate, b.numberOfChannels, m, Math.sqrt(r / x.length)]; };
const parts = {}; ADV_PARTS.forEach((p, i) => parts[p.id] = {db: 3, sub: p.bars.map(() => 0)});
return {blob: blob.size, type: blob.type, buf: pk(buf), js: pk(await advApplyJs(buf, {adv: parts})), fast: pk(await advApply(buf, {adv: parts})), off: crewOff, dsp: !!dspGo, crew: crew.length};
