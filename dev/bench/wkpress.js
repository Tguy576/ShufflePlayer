// The Play repair in the Safari-like engine. Needs something on port 8140 that never answers (see dev/README.md).
return await (async()=>{const S=ms=>new Promise(r=>setTimeout(r,ms)),until=async(f,ms)=>{const t=performance.now();while(performance.now()-t<ms){if(f())return Math.round(performance.now()-t);await S(20)}return null};
for(let i=0;i<200&&(typeof st==='undefined'||syncing||!st||lib.folders.length<5);i++)await S(100);
Object.defineProperty(navigator,'userAgent',{value:'iPhone Mobile',configurable:true});backup=()=>{};pingPc=()=>{};LP=null;st.settings.keepReady='8h';localStorage.removeItem('sp-log');
const f=lib.folders.find(f=>f.name==='Real'),F=st.folders[f.id];st.active=f.id;F.mode='order';F.current=f.songs[0].id;F.position=38;await loadCurrent(true);
const saved=await(await fetch(currentUrl)).blob(),pu=playableUrl;playableUrl=async(a,b)=>b.id===f.songs[0].id?URL.createObjectURL(saved):pu(a,b);swapTo(URL.createObjectURL(saved),38,true);
let hang=0;const sil=silence(),was=nat.src;nat.src={get:was.get,set(v){if(this===audio&&hang>0&&v!==sil){hang--;v='http://localhost:8140/x?'+Math.random()}return was.set.call(this,v)}};
let l=-1,a=0;setInterval(()=>{const t=audio.currentTime;a=!held&&!audio.paused&&audio.readyState>1&&t!==l&&l>=0?a+1:0;l=t},60);const on=()=>a>=2,o={};
o.start=await until(on,9000);o.normal=[];
for(let i=0;i<8;i++){await S(500);pausePressed();await S(700);if(!held)o.noHold=1;const p=posNow();resumePressed();o.normal.push(await until(on,6000));if(Math.abs(posNow()-p)>1.5)o.moved=[p,posNow()]}
await S(2500);o.logAfterNormal=(readLS('sp-log')||[]).map(x=>x.msg);
for(const n of [1,2]){pausePressed();await S(1500);const p=posNow();hang=n;resumePressed();await S(300);o['hang'+n]=[await until(on,16000),Math.abs(posNow()-p)<1.5];await S(900)}
pausePressed();await S(1500);HTMLMediaElement.prototype.pause.call(audio);await S(300);o.silenceOff=audio.paused;
o.log=(readLS('sp-log')||[]).reverse().map(x=>x.msg.replace(/ – .*/,''));return o})()
