const DEV=require('path').join(__dirname,'..');
// Offline and sync, on both versions: node sync.js <base|new> <port>
const {chromium}=require('playwright'),{spawn}=require('child_process'),fs=require('fs'),http=require('http');
const [,,n,p]=process.argv, dir=`${DEV}/run/sy-${n}`; let srv; const out={}, t={}; const wait=ms=>new Promise(r=>setTimeout(r,ms));
const ping=()=>new Promise(r=>http.get(`http://localhost:${p}/api/version`,x=>{x.resume();r(true)}).on('error',()=>r(false)));
const start=async()=>{srv=spawn(DEV+'/venv/bin/python',['server.py'],{cwd:dir,stdio:'ignore'});while(!await ping())await wait(100)}, stop=async()=>{srv.kill('SIGCONT');srv.kill('SIGKILL');await new Promise(r=>srv.once('exit',r))};
const lib=()=>new Promise(r=>http.get(`http://localhost:${p}/api/library`,x=>{let s='';x.on('data',c=>s+=c);x.on('end',()=>r(JSON.parse(s)))}));
const norm=l=>JSON.stringify(l.folders.map(f=>[f.name,f.count,f.songs.map(s=>s.file).sort()]).sort());
(async()=>{ const j=JSON.parse(fs.readFileSync(dir+'/server-settings.json'));j.port=+p;fs.writeFileSync(dir+'/server-settings.json',JSON.stringify(j)); await start();
 const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']}); const c=await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true}); const errs=[]; const g=await c.newPage(); g.on('pageerror',e=>errs.push(e.stack.slice(0,300)));
 const E=x=>g.evaluate(x), idle=()=>g.waitForFunction('typeof st!=="undefined"&&st&&!syncing',null,{timeout:60000}); const U=`http://localhost:${p}/`;
 await g.goto(U); await idle(); await g.waitForTimeout(300);
 t.firstDownload=await E(`(async()=>{changeSetting('download',true);while(syncing)await wait(20);const a=performance.now();while(cached.size<403){await sync();await wait(5)}return performance.now()-a})()`);
 out.cached=await E(`(async()=>{const k=await(await caches.open(SONG_CACHE)).keys();return [cached.size,k.length]+''})()`);
 t.syncNothingNew=await E(`(async()=>{let t=0;for(let i=0;i<5;i++){while(syncing)await wait(5);const a=performance.now();await sync();t+=performance.now()-a}return t/5})()`);
 // the PC changes: a new song, a deleted one, a changed list
 fs.copyFileSync(DEV+'/bench/real1.mp3',dir+'/music/All Songs/Brand New.mp3'); const gone=fs.readdirSync(dir+'/music/All Songs').filter(f=>f.endsWith('.mp3')).sort()[7]; fs.unlinkSync(dir+'/music/All Songs/'+gone);
 await E('sync()'); await idle(); out.afterPc=await E(`[!!allFolder().songs.find(s=>s.file==='Brand New.mp3'),!!allFolder().songs.find(s=>s.file===${JSON.stringify(gone)}),cached.size]+''`); const L=await lib(); out.same=norm(L)===norm(await E('lib')); out.stateSame=await E(`lib.folders.every(f=>{const w=Object.keys(st.folders[f.id].weights).sort().join(),s=f.songs.map(x=>x.id).sort().join();return w===s})`);
 await E(`savePosition();0`); await g.waitForTimeout(500);
 // PC frozen (reachable but never answers, like a sleeping PC): open the app
 srv.kill('SIGSTOP'); let a=Date.now(); await g.goto(U,{waitUntil:'commit'}); await g.waitForFunction('typeof st!=="undefined"&&st&&document.querySelectorAll(".folder").length>5',null,{timeout:30000}); t.openPcAsleep=Date.now()-a;
 srv.kill('SIGCONT'); await stop(); a=Date.now(); await g.goto(U,{waitUntil:'commit'}); await g.waitForFunction('typeof st!=="undefined"&&st&&document.querySelectorAll(".folder").length>5'); t.openPcOff=Date.now()-a;
 // offline: play, rename, star, new folder, add to a folder, take out, delete, icon, lyrics
 out.offline=await E(`(async()=>{while(syncing)await wait(20);const all=allFolder(),r=[],byF=n=>all.songs.find(s=>s.file===n),f1=lib.folders.filter(f=>!f.all&&f.name!=='Real').sort((a,b)=>a.name<b.name?-1:1)[0];const sorted=[...all.songs].sort((a,b)=>a.file<b.file?-1:1);
  playFrom(lib.folders.find(f=>f.name==='Real').id,byF('Real Song 2.mp3').id);for(let i=0;i<100&&!(audio.currentTime>.2);i++)await wait(50);r.push('plays offline '+(audio.currentTime>.1)+' '+currentUrl.slice(0,5));
  setSongName(sorted[3].id,'My own name');toggleFav(sorted[4].id);linkSongs([sorted[10].id,sorted[11].id],[f1.id]);await deleteSong(f1,f1.songs.find(s=>s.id!==sorted[10].id&&s.id!==sorted[11].id&&s.file<'M'),true);await deleteSong(all,sorted[20],true);
  setLyrics(sorted[5].id,'[0:01.00] hello from the phone');const cv=document.createElement('canvas');cv.width=cv.height=40;cv.getContext('2d').fillRect(0,0,20,20);const bl=await new Promise(r=>cv.toBlob(r,'image/jpeg'));await setFolderIcon(f1.id,new File([bl],'x.jpg',{type:'image/jpeg'}));
  r.push(online,all.songs.length,!!coverUrls[f1.id],pendingDels.length,pendingAdds.length,Object.keys(pendingCovers).length);window.__f1=f1.id;await wait(400);return r.join()})()`);
 const f1=await E('window.__f1'); await g.goto(U,{waitUntil:'commit'}); await g.waitForFunction('typeof st!=="undefined"&&st&&document.querySelectorAll(".folder").length>5'); out.offlineReload=await E(`[pendingDels.length,pendingAdds.length,Object.keys(pendingCovers).length,allFolder().songs.length,Object.keys(st.favs).length,Object.values(st.songNames).map(x=>x.name||x).join()]+''`);
 // back: everything goes to the PC
 await start(); for(let i=0;i<3;i++){ await E('sync()').catch(()=>{}); await g.waitForTimeout(700); await idle(); } const L2=await lib(); out.pcAfter=norm(L2).length; fs.writeFileSync(`${DEV}/tmp/sy-${n}.txt`,norm(L2)); out.phoneSame=norm(L2)===norm(await E('lib')); out.pending=await E('[pendingDels.length,pendingAdds.length,Object.keys(pendingCovers).length]+""'); out.icon=!!L2.folders.find(f=>f.id===f1).cover+' '+await E(`!!coverUrls['${f1}']`); out.lyr=fs.readdirSync(dir+'/lyrics').some(f=>fs.readFileSync(dir+'/lyrics/'+f,'utf8').includes('hello from the phone')); out.name=JSON.stringify(JSON.parse(fs.readFileSync(dir+'/library-data.json')).song_names).includes('My own name');
 out.icons2=await E(`(async()=>{const u=coverUrls['${f1}'];await loadCovers();const r=await fetch(coverUrls['${f1}']);return r.ok&&(await r.blob()).size>100})()`);
 out.errors=errs.length?errs.join(' // '):'none'; await b.close(); await stop(); console.log(JSON.stringify({n,t,out})); process.exit(0); })().catch(e=>{console.log(n,'FAILED',e.message.slice(0,600),JSON.stringify({t,out}));srv&&srv.kill('SIGKILL');process.exit(1)});
