// the live advanced equalizer, run through the real AudioWorklet
for (let i = 0; i < 300 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100)); sync = async () => {}; backup = () => {};
const sr = 44100, len = sr * 12, c = new OfflineAudioContext(2, len, sr), b = c.createBuffer(2, len, sr); let s = 7; for (let k = 0; k < 2; k++) { const d = b.getChannelData(k); for (let i = 0; i < len; i++) { s = (s * 16807) % 2147483647; d[i] = .3 * Math.sin(i * .01 * (k + 1)) + .2 * Math.sin(i * .21) + .1 * (s / 1073741823 - 1); } }
await c.audioWorklet.addModule(URL.createObjectURL(new Blob([ADV_WORKLET], {type: 'application/javascript'})));
const N = 1025, gM = new Float64Array(N), gS = new Float64Array(N); for (let i = 0; i < N; i++) { gM[i] = 10 ** ((6 * Math.sin(i / 40)) / 20); gS[i] = 10 ** ((-9 + 6 * Math.cos(i / 90)) / 20); }
let wasm = null; if (typeof DSP_WASM !== 'undefined') wasm = Uint8Array.from(atob(DSP_WASM), x => x.charCodeAt(0));
const n = new AudioWorkletNode(c, 'adv-eq', {numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [2], ...(wasm ? {processorOptions: {wasm}} : {})}); n.port.postMessage({gM, gS}); const src = c.createBufferSource(); src.buffer = b; src.connect(n).connect(c.destination); src.start(); await new Promise(r => setTimeout(r, 300));
const t = performance.now(), o = await c.startRendering(), ms = performance.now() - t; const out = []; for (let k = 0; k < 2; k++) { const d = o.getChannelData(k); for (let i = sr; i < len; i += 97) out.push(Math.round(d[i] * 1e7) / 1e7); }
return {ms: Math.round(ms * 10) / 10, wasm: !!wasm, out};
