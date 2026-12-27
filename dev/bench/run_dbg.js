// run_ui.js <webkit|chromium> <out prefix> <suite file>
const fs=require('fs'); const [,,eng,pre,suite]=process.argv; const code=fs.readFileSync(suite,'utf8');
(async()=>{ let W,b; if(eng==='webkit') W=await require('./wk.js').open(+(process.env.WP||4600),+(process.env.WD||77)); else b=await require('playwright').chromium.launch({args:['--autoplay-policy=no-user-gesture-required','--js-flags=--expose-gc']});
 for(const [n,p] of [['base',8101],['new',8102]]){ if(process.env.ONLY&&process.env.ONLY!==n)continue; let r; const u=`http://localhost:${p}/`; const t=Date.now();
  try{ if(W){ await W.goto(u); await new Promise(r=>setTimeout(r,1500)); r=await W.run(code); }
  else { const c=await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true}); const g=await c.newPage(); g.on('pageerror',e=>console.log(n,'ERR',e.stack)); await g.goto(u); await g.waitForTimeout(1500); r=await g.evaluate(`(async()=>{${code}})()`); await c.close(); }
  fs.writeFileSync(`${pre}-${n}.json`,JSON.stringify(r)),console.log(JSON.stringify(r)); console.log(eng,n,((Date.now()-t)/1000).toFixed(0)+' s'); }catch(e){console.log(eng,n,'FAILED',e.message.slice(0,1500))} }
 if(W) await W.close(); else await b.close(); })();
