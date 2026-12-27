const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']}); const g=await (await b.newContext({serviceWorkers:'block'})).newPage(); g.on('pageerror',e=>console.log('ERR',e.message)); await g.goto('http://localhost:8102/');
const r=await g.evaluate(`(async()=>{const S=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<300&&(typeof st==='undefined'||syncing||!st||lib.folders.length<10);i++)await S(100);
 const sr=44100,out=[];
 const sine=(secs,f1,f2)=>{const p=new Int16Array(sr*secs*2);for(let i=0;i<p.length/2;i++){p[i*2]=9000*Math.sin(2*Math.PI*f1*i/sr);p[i*2+1]=9000*Math.sin(2*Math.PI*f2*i/sr+1)}return p};
 const freq=(p,c)=>{let n=0,a=-1,z=-1;for(let i=sr;i<p.length/2-sr;i++){if(p[(i-1)*2+c]<0&&p[i*2+c]>=0){const x=i-1+(-p[(i-1)*2+c])/(p[i*2+c]-p[(i-1)*2+c]);if(a<0)a=x;else n++;z=x}}return Math.round(n/(z-a)*sr*10)/10};
 const rms=(p,c)=>{let s=0,k=0;for(let i=sr;i<p.length/2-sr;i++){s+=p[i*2+c]**2;k++}return Math.round(Math.sqrt(s/k))};
 for(const [f,secs,pitch] of [[0.04,2,true],[0.4,8,true],[0.12,4,true],[1.5,12,true],[5,30,true],[0.5,5,false],[5,30,false]]){const pcm=sine(secs+1,440,1000),t=performance.now();const r=await stretch({pcm,nc:2,at:sr/2,n:sr*secs,f,pitch});
  out.push([f,pitch?'pitch kept':'pitch follows','len off by '+(r.pcm.length/2-Math.round(sr*secs/f)),'Hz '+freq(r.pcm,0)+' / '+freq(r.pcm,1),'rms '+rms(r.pcm,0)+' / '+rms(r.pcm,1)+' (in 6364)',Math.round(performance.now()-t)+' ms for '+(secs/f).toFixed(0)+' s'].join(' | '))}
 // real song: energy kept?
 const real=lib.folders.find(f=>f.name==='Real'),buf=await decodeSong(await (await fetch(songPath(real.songs[0]))).blob());
 for(const f of [0.04,0.4,2.5]){const i0=60*sr,n=Math.round(Math.min(20,100*f)*sr),pcm=new Int16Array((n+16384)*2);for(let c=0;c<2;c++){const ch=buf.getChannelData(Math.min(c,buf.numberOfChannels-1));for(let i=0;i<n+16384;i++)pcm[i*2+c]=ch[i0-8192+i]*32767}
  const e=(p,a,z)=>{let s=0;for(let i=a;i<z;i++)s+=p[i]**2;return Math.sqrt(s/(z-a))},x=e(pcm,16384,pcm.length-16384);const r=await stretch({pcm,nc:2,at:8192,n,f,pitch:true});out.push('song '+f+' loudness out/in '+(e(r.pcm,0,r.pcm.length)/x).toFixed(2))}
 return out})()`); console.log(r.join('\n')); await b.close();})();
