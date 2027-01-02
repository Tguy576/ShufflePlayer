// node pressplay.js [port]: pausing, then pressing Play (as the lock screen and AirPods do) while the phone misbehaves: the song's file doesn't open, the silence
// gets stopped, play is refused. Made after a real case: one "nudged it" in the list and no sound. Also how long a normal Play takes.
const {chromium}=require('playwright'),port=process.argv[2]||8102,UA='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';
const P="const S=ms=>new Promise(r=>setTimeout(r,ms)),until=async(f,ms)=>{const t=performance.now();while(performance.now()-t<ms){if(f())return Math.round(performance.now()-t);await S(20)}return null};";
const cases={
 'normal: pause, play':`act.pause();await S(2500);const p=posNow();act.play();const ms=await until(sounding,5000);return [ms!==null&&ms<1500&&Math.abs(posNow()-p)<1.5,'ms to sound',ms]`,
 'normal: play, pause soon after':`act.pause();await S(2500);act.play();await S(700);act.pause();await S(1500);return [!!held&&!isPlaying(),'paused',!!held]`,
 'normal: pause after 3 s':`act.pause();await S(2500);act.play();await S(3000);act.pause();await S(1500);return [!!held&&!isPlaying(),'paused',!!held]`,
 'the file does not open once':`act.pause();await S(2500);const p=posNow();hang=1;act.play();const ms=await until(sounding,16000);return [ms!==null&&Math.abs(posNow()-p)<1.5,'ms to sound',ms,...log()]`,
 'the file does not open 2 times':`act.pause();await S(2500);const p=posNow();hang=2;act.play();const ms=await until(sounding,16000);return [ms!==null&&Math.abs(posNow()-p)<1.5,'ms to sound',ms,...log()]`,
 'it does not open, Play pressed again':`act.pause();await S(2500);const p=posNow();hang=1;act.play();await S(1700);act.press();const ms=await until(sounding,8000);return [ms!==null&&Math.abs(posNow()-p)<1.5,'ms to sound after 2nd press',ms,...log()]`,
 'it never opens: the next press works':`act.pause();await S(2500);const p=posNow();hang=99;act.play();await S(17000);hang=0;const kept=Math.abs(posNow()-p)<1.5;act.press();const ms=await until(sounding,6000);return [ms!==null&&kept&&Math.abs(posNow()-p)<1.5,'ms to sound after the next press',ms,...log()]`,
 'it does not open, then paused for good':`act.pause();await S(2500);hang=1;act.play();await S(300);pausePressed();await S(6000);return [!isPlaying(),'stays paused',!isPlaying()]`,
 'another song picked meanwhile':`act.pause();await S(2500);hang=1;act.play();await S(1000);goNext('skip');const id=track.sid;await S(6000);return [track.sid===id&&sounding(),'the new song plays',sounding()]`,
 'AirPod out: iOS stops the silence':`act.pause();await S(2500);pauseNow.call(audio);await S(2500);return [!!held&&!audio.paused,'silence plays again',!audio.paused]`,
 'another app plays: silence stays off':`act.pause();await S(2500);navigator.audioSession.set('interrupted');pauseNow.call(audio);await S(4000);return [audio.paused,'left alone',audio.paused]`,
 'after that app or a call: ready again':`act.pause();await S(2500);navigator.audioSession.set('interrupted');pauseNow.call(audio);await S(1500);navigator.audioSession.set('active');await S(2000);const r=!!held&&!audio.paused;act.play();const ms=await until(sounding,5000);return [r&&ms!==null,'ready',r,'ms to sound',ms]`,
 'not saved (from the PC), stuck once':`act.pause();await S(2500);const p=posNow();hang=1;act.play();const ms=await until(sounding,20000);return [ms!==null&&Math.abs(posNow()-p)<1.5,'ms to sound',ms,...log()]`,
 'play is refused, then allowed':`act.pause();await S(2500);const p=posNow(),op=audio.play;audio.play=()=>Promise.reject(new Error('no'));act.play();await S(3000);audio.play=op;const ms=await until(sounding,12000);return [ms!==null&&Math.abs(posNow()-p)<1.5,'ms to sound',ms,...log()]`,
 'gets stuck in the middle of a song':`const p=posNow();await S(300);const x=currentUrl;hang=1;audio.src=x;resumeAt=p;audio.play().catch(()=>{});await S(400);const ms=await until(sounding,20000);await S(500);return [ms!==null&&Math.abs(posNow()-p)<2,'ms to sound',ms,...log()]`,
 'A-B session: file does not open once':`startSession(track.sid,30,60);await S(1500);act.pause();await S(2500);const p=posNow();hang=1;act.play();const ms=await until(sounding,16000);return [ms!==null&&Math.abs(posNow()-p)<1.5,'ms to sound',ms,...log()]`,
};
(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});let bad=0;const all=Object.entries(cases).filter(([n])=>!process.argv[3]||n.includes(process.argv[3]));
 const one=async([name,code])=>{const c=await b.newContext({viewport:{width:402,height:874},userAgent:UA,isMobile:true,hasTouch:true,serviceWorkers:'block'}),g=await c.newPage();let err='';g.on('pageerror',e=>err=e.message);
  await g.addInitScript(()=>{const s=new EventTarget();s.state='active';s.type='auto';s.set=v=>{s.state=v;s.dispatchEvent(new Event('statechange'))};Object.defineProperty(navigator,'audioSession',{value:s,configurable:true});const h=window.__h={};const o=navigator.mediaSession.setActionHandler.bind(navigator.mediaSession);navigator.mediaSession.setActionHandler=(k,f)=>{h[k]=f;return o(k,f)}});
  await g.route('**/never-opens*',()=>{});   // a file that never answers: the player says "playing", and nothing happens
  await g.goto(`http://localhost:${port}/`);await g.waitForFunction('typeof st!=="undefined"&&st&&!syncing&&lib.folders.length>9');
  const r=await g.evaluate(`(async()=>{const STREAM=${/PC/.test(name)};${P}backup=()=>{};pingPc=()=>{};localStorage.removeItem('sp-log');st.settings.keepReady='8h';const f=lib.folders.find(f=>f.name==='Real'),F=st.folders[f.id];st.active=f.id;F.mode='order';F.current=f.songs[0].id;F.position=38;await loadCurrent(true);
   if(!STREAM){const saved=await(await fetch(currentUrl)).blob(),pu=playableUrl;playableUrl=async(a,b)=>b.id===f.songs[0].id?URL.createObjectURL(saved):pu(a,b);swapTo(URL.createObjectURL(saved),38,true)}   // as on the phone: a saved song
   window.hang=0;const sil=silence(),was=nat.src,pauseNow=HTMLMediaElement.prototype.pause;nat.src={get:was.get,set(v){if(this===audio&&hang>0&&v!==sil){hang--;v='/never-opens?'+Math.random()}return was.set.call(this,v)}};
   const act={play:()=>__h.play({action:'play'}),pause:()=>__h.pause({action:'pause'}),press:()=>navigator.mediaSession.playbackState==='playing'?__h.pause({action:'pause'}):__h.play({action:'play'})};
   let l=-1,a=0;setInterval(()=>{const t=audio.currentTime;a=!held&&!audio.paused&&audio.readyState>1&&t!==l&&l>=0?a+1:0;l=t},60);const sounding=()=>a>=2,log=()=>(readLS('sp-log')||[]).reverse().map(x=>x.msg.replace(/ – .*/,''));
   await until(sounding,8000);await S(600);localStorage.removeItem('sp-log');${code}})()`);
  const ok=r[0]&&!err;if(!ok)bad++;console.log(ok?'ok   ':'WRONG',name.padEnd(40),JSON.stringify(r.slice(1)),err);await c.close()};
 for(let i=0;i<all.length;i+=8)await Promise.all(all.slice(i,i+8).map(one));
 await b.close();console.log(bad?'NOT OK':'all ok');process.exitCode=bad?1:0})()
