// loose.js: the ⚠️ on songs that aren't in any folder (All Songs, and the Songs view on the main menu)
const {chromium}=require('playwright'),SHOT=require('path').join(__dirname,'../tmp/');
(async()=>{const b=await chromium.launch(),g=await(await b.newContext({viewport:{width:440,height:956},deviceScaleFactor:2,isMobile:true,hasTouch:true,serviceWorkers:'block'})).newPage(),errs=[]; g.on('pageerror',e=>errs.push(e.message)); g.on('dialog',d=>d.accept());
 await g.goto('http://localhost:8102/'); await g.waitForFunction('typeof st!=="undefined"&&st&&!syncing&&track',null,{timeout:30000}); const E=x=>g.evaluate(x),W=t=>g.waitForTimeout(t);
 const say=(ok,...a)=>console.log(ok?'ok   ':'WRONG',...a);
 await E(`backup=()=>{};pingPc=()=>{};sync=async()=>{};changeSetting('bg','#b57bff');changeSetting('accent','#ff6fb5');applyLook();
  window.inAny=new Set(lib.folders.filter(f=>!isAll(f)).flatMap(f=>f.songs.map(s=>s.id)));
  // every row on show: does it have ⚠️ exactly when no folder holds the song?
  window.look=box=>{const r=[...$(box).querySelectorAll('.song')];return {rows:r.length,marked:r.filter(e=>e.querySelector('.loose')).length,wrong:r.filter(e=>!!e.querySelector('.loose')===inAny.has(e.dataset.id)).length}};0`);
 const total=await E('[allFolder().songs.length,allFolder().songs.filter(s=>!inAny.has(s.id)).length]'); console.log('songs, of which in no folder:',total.join(' / '));
 for(const [name,open,box] of [['All Songs','showFolder(allFolder().id)','songList'],['Songs view',`showLibrary();$('libSeg').querySelector('[data-m=songs]').click()`,'searchResults']]){
  await E(open+';0'); await W(200); const sum={rows:0,marked:0,wrong:0}; for(const y of [0,15000,40000,1e6]){await E(`scrollTo(0,${y})`);await W(200);const r=await E(`look('${box}')`);for(const k in sum)sum[k]+=r[k]} say(sum.marked>0&&!sum.wrong,name,JSON.stringify(sum));
  await E('scrollTo(0,0)'); await W(150);
  const sid=await E(`$('${box}').querySelector('.loose').closest('.song').dataset.id`), has=()=>E(`!!$('${box}').querySelector('.song[data-id="${sid}"] .loose')`), y=()=>E('scrollY');
  await E(`$('${box}').querySelector('.song[data-id="${sid}"]').scrollIntoView({block:'center'})`); await W(150); await g.screenshot({path:SHOT+`loose-${box}.png`}); const a=await has();
  // the way a person does it: ⋯ → Add to folders → tick one → Add; then take it out again
  await g.tap(`#${box} .song[data-id="${sid}"] .more`); await W(300); if(box==='songList')await g.screenshot({path:SHOT+'loose-menu.png'}); await g.tap('#smLink'); await W(300); const fid=await E(`$('ckList').querySelector('.ckrow').dataset.v`); await g.tap('#ckList .ckrow'); await g.tap('#ckOk'); await W(400); const c=await has();
  await E(`deleteSong(folderById('${fid}'),songIn(allFolder(),'${sid}'))`); await W(400); const d=await has(); say(a&&!c&&d,'  before / added to a folder / taken out again:',a,c,d); }
 const f=await E(`(()=>{const f=lib.folders.find(f=>!isAll(f)&&f.songs.length);showFolder(f.id);return look('songList')})()`); say(!f.marked,'inside a normal folder: none',f.marked);
 const only=await E(`(()=>{const F=lib.folders;lib.folders=F.filter(isAll);showFolder(allFolder().id);const n=[$('songList').querySelectorAll('.loose').length,$('songList').querySelectorAll('.song').length];lib.folders=F;return n})()`); say(!only[0]&&only[1]>0,'no folders at all: none',only);
 const t=await E(`(async()=>{const a=allFolder().id,o=[];for(let i=0;i<30;i++){showLibrary();showFolder.last=0;songRows=null;$('songList').innerHTML='';const t=performance.now();showFolder(a);o.push(performance.now()-t)}return o.sort((x,y)=>x-y)[15].toFixed(1)})()`); console.log('opening All Songs:',t,'ms');
 console.log('errors',errs.length?errs:'none'); await b.close()})();
