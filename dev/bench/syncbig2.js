for (let i = 0; i < 300 && (syncing || !st || lib.folders.length < 10); i++) await new Promise(r => setTimeout(r, 100));
backup = () => {}; backupSoon = () => {}; pingPc = () => {}; const W = ms => new Promise(r => setTimeout(r, ms)); await W(4000);
const net = [], f0 = window.fetch; window.fetch = (u, o) => { const t = performance.now(), n = String(u.url || u).replace(/^https?:..[^/]+/, '').slice(0, 40); return f0(u, o).then(r => { net.push([n, Math.round(performance.now() - t)]); return r; }, e => { net.push([n, 'FAILED', Math.round(performance.now() - t)]); throw e; }); };
const o = []; for (let k = 0; k < 4; k++) { while (syncing) await W(10); net.length = 0; const a = performance.now(); await sync(); const ms = Math.round(performance.now() - a); await W(1500); o.push({ms, online, net: net.slice(0, 8), n: net.length}); }
return o;
