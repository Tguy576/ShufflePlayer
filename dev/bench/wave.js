// The waveform while dragging: same bars after sliding? how long does a frame take? node wave.js
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const one=async(n,p)=>{const g=await(await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,serviceWorkers:'block'})).newPage(),errs=[];g.on('pageerror',e=>errs.push(e.message));await g.goto(`http://localhost:${p}/`);
const r=await g.evaluate(`(async()=>{const S=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<300&&(typeof st==='undefined'||syncing||!st||lib.folders.length<10);i++)await S(100);st.skips={};const s=lib.folders.find(f=>f.name==='Real').songs[0],out={};
openSkip(s);for(let i=0;i<200&&!ce.peaks;i++)await S(50);await S(300);cancelAnimationFrame(ce.raf);
// uneven, song-like bars (the test songs are nearly flat)
let q=1;for(let i=0;i<ce.peaks.length;i++){q=(q*16807)%2147483647;ce.peaks[i]=.1+.9*(q%1000)/1000*Math.abs(Math.sin(i/300))}
ce.drawnPeaks=null;ce.b=[0,60,120,r2(ce.dur)];ce.skip=[false,true,false];
const row=(id,h0)=>{const c=$(id),x=c.getContext('2d').getImageData(0,h0*2,c.width,140);const o=[];for(let i=0;i<c.width;i++){let k=0;for(let y=0;y<70;y++)if(x.data[(y*c.width+i)*4+1]>90||x.data[(y*c.width+i)*4]>66)k++;o.push(k)}return o};
const flicker=(draw,E,id,h0)=>{let bad=0,all=0;E.pps=40;E.t=140;draw();let a=row(id,h0);for(let k=1;k<=30;k++){const dx=k*.5;E.t=140+dx/40;draw();const z=row(id,h0),sh=Math.round(dx*2);for(let i=100;i<300;i++){all++;if(Math.abs(a[i+sh]-z[i])>2)bad++}}return (bad/all*100).toFixed(1)+' % of the picture changed while sliding'};
out['cut: slide']=flicker(ceDraw,ce,'ceCanvas',52);
const time=(draw,E)=>{const ts=[];for(let k=0;k<600;k++){E.t=100+k*.013;const a=performance.now();draw();ts.push(performance.now()-a)}ts.sort((x,y)=>x-y);return ts.reduce((x,y)=>x+y)/600};
ce.t=100;out['cut: ms per frame']=time(ceDraw,ce).toFixed(3);
if(typeof ceWave!=='undefined'){const m=ceWave.made;for(let k=0;k<400;k++){ce.t=100+k*.01;ceDraw()}out.stripsMadeWhileSliding=ceWave.made-m;ce.pps=40;await S(200);ceDraw();const m2=ceWave.made;for(let k=0;k<60;k++){ce.pps=40+k*.5;ceDraw()}out.stripsMadeWhilePinching=ceWave.made-m2;await S(200);ce.drawn=null;ceDraw();out.sharpAfter=ceWave.pps===ce.pps;out.strips=ceWave.strips.size}
const pk=ce.peaks,d=ce.dur;ce.peaks=pk;$('cutEd').classList.remove('on');
Object.assign(te,{song:s,peaks:pk,dur:d,pps:40,lines:Array.from({length:60},(_,i)=>({raw:i,text:'line '+i})),times:Array.from({length:60},(_,i)=>i*3.5),sel:3,multi:new Set(),del:false,undo:[]});$('timeEd').classList.add('on');teSize();te.times=te.times.map(()=>null);
out['lyrics: slide']=flicker(teDraw,te,'teCanvas',76);te.times=te.times.map((_,i)=>i*3.5);out['lyrics: ms per frame']=time(teDraw,te).toFixed(3);return out})()`);console.log(n,JSON.stringify(r,null,1),errs.join());};
await Promise.all([one('ORIGINAL',8101),one('NEW',8102)]);await b.close()})();
