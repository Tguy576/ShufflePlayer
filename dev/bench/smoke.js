const DEV=require('path').join(__dirname,'..');
const {chromium}=require('playwright');
(async()=>{ const b=await chromium.launch(); for(const [n,p] of [['base',8101],['new',8102]]){
 const c=await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true}); const g=await c.newPage();
 g.on('pageerror',e=>console.log(n,'ERR',e.stack)); g.on('console',m=>m.type()==='error'&&console.log(n,'console',m.text()));
 await g.goto(`http://localhost:${p}/`); await g.waitForFunction('typeof st!=="undefined"&&st&&lib.folders.length>10&&!syncing',null,{timeout:120000}).catch(e=>console.log(n,'timeout'));
 console.log(n, await g.evaluate(`[lib.folders.length, cached.size, IS_SAFARI, CAN_STORE, wantDownloads(), document.querySelectorAll('.folder').length, $('status')?.textContent]`));
 await g.evaluate(`showFolder(lib.folders.find(f=>f.all).id)`); await g.waitForTimeout(300);
 console.log(n, await g.evaluate(`[document.querySelectorAll('#songList .song').length, document.querySelector('#songList').scrollHeight, getComputedStyle(document.body).position]`));
 await g.screenshot({path:`${DEV}/tmp/${n}-folder.png`}); await c.close(); }
 await b.close(); })();
