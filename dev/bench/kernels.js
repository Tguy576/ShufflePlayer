// The WebAssembly kernels of 1.26.1.15 against the JavaScript versions they replace: same result? how much faster? (no browser needed)
const fs=require('fs'),P=__dirname+'/../',html=fs.readFileSync(P+'../web/player.html','utf8');
const body=n=>{const a=html.indexOf('function '+n+'(');let d=0,i=html.indexOf('{',a);for(;;i++){const c=html[i];if(c==='{')d++;else if(c==='}'&&!--d)break}return html.slice(a,i+1)};
const x=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(P+'wasm/dsp.wasm')),{}).exports,mem=()=>x.memory.buffer;
for(let n=4,o;n<=8192;n*=2){const r=new Float32Array(mem(),x.big(0),12288),i=new Float32Array(mem(),x.big(1),12288);for(let w=0;w<3;w++)for(let k=0;k<n/4;k++){const a=2*Math.PI*k*(w+1)/n;r[3*n/4+w*n/4+k]=Math.cos(a);i[3*n/4+w*n/4+k]=-Math.sin(a)}}
const win=n=>{const w=new Float32Array(mem(),x.big(2),n);for(let i=0;i<n;i++)w[i]=.5-.5*Math.cos(2*Math.PI*i/n)};
const room=b=>{const at=(x.heap()+63)&~63,s=at+b-mem().byteLength;if(s>0)x.memory.grow(Math.ceil(s/65536));return at};
const file=process.argv[2]||P+'tmp/songs/w/vibeace.wav',raw=fs.readFileSync(file),pcm=new Int16Array(raw.buffer.slice(raw.byteOffset+raw.indexOf('data')+8,raw.byteOffset+raw.indexOf('data')+8+Math.floor((raw.length-raw.indexOf('data')-8)/4)*4));
let bad=0;const time=f=>{let b=1e9,r;for(let i=0;i<4;i++){const t=performance.now();r=f();b=Math.min(b,performance.now()-t)}return[b,r]},say=(ok,n,j,w,t)=>{if(!ok)bad++;console.log(ok?'ok   ':'WRONG',n.padEnd(40),j.toFixed(1).padStart(8),'→',w.toFixed(1).padStart(6),'ms',(j/w).toFixed(1).padStart(6)+'x ',t)};
// ---- speed
let answer;const js=new Function('self','postMessage',`(${body('stretchWorker')})()`),self={};js(self,m=>{answer=m.pcm});
for(const [f,sec,pitch] of [[.5,8],[.04,.6],[.4,40],[.8,12],[1.06,16],[2,30],[5,60],[5,60,0],[.4,6,0],[.04,.6,0],[1.3,20,0]].map(a=>a.length>2?a:[...a,1])){
  const nc=2,n=Math.round(sec*44100),a0=44100*15,src=pcm.slice((a0-8192)*2,(a0+n+8192)*2),total=src.length/2,out=Math.round(n/f);
  const [tj,j]=time(()=>{self.onmessage({data:{id:1,pcm:src,nc,at:8192,n,f,pitch:!!pitch}});return answer});
  const [tw,w]=time(()=>{const N=f<1?4096:2048,cut=Math.min(1,1/f),half=Math.ceil(8/cut),H=Math.ceil((half+1)/4)*4,taps=2*H,steps=Math.ceil(16384/half),at=room(src.byteLength+out*4+(steps*taps*4)+256),o=(at+src.byteLength+63)&~63,tb=(o+out*4+63)&~63;new Int16Array(mem(),at,src.length).set(src);
    if(pitch){win(N);x.vocoder(at,nc,total,8192,f,o,out,N)}else{const T=new Float32Array(mem(),tb,steps*taps);for(let s=0;s<steps;s++)for(let k=0;k<taps;k++){const d=Math.abs(k-H+1-s/steps),y=Math.PI*d*cut;T[s*taps+k]=d>half?0:(d===0?1:Math.sin(y)/y)*(.5+.5*Math.cos(Math.PI*d/half))}x.resample(at,nc,total,8192,f,o,out,tb,taps,steps)}
    return new Int16Array(mem(),o,out*2).slice()});
  if(pitch){   // the method makes tiny rounding differences grow (the old version differs as much from itself when its input is nudged by one step), so: the first 0.1 s sample by sample, all of it by loudness per moment and band
    const lev=u=>{const N=2048,o=[];for(let t=0;t+N*2<u.length;t+=N*8){const re=new Float64Array(N),im=new Float64Array(N);for(let i=0;i<N;i++)re[i]=u[t+i*2]*(.5-.5*Math.cos(2*Math.PI*i/N));for(let b=0;b<24;b++){let E=0;const fr=40*2**(b/2.7),w0=2*Math.PI*fr/44100;for(const m of [.93,1,1.07]){const c=2*Math.cos(w0*m);let s1=0,s2=0;for(let i=0;i<N;i++){const s=re[i]+c*s1-s2;s2=s1;s1=s}E+=s1*s1+s2*s2-c*s1*s2}o.push(10*Math.log10(E+1e4))}}return o},A=lev(j),B=lev(w),md=(x,y)=>{const d=x.map((v,i)=>Math.abs(v-y[i])).sort((a,b)=>a-b);return d[d.length>>1]};

    let e=0,p=0;for(let i=0;i<8820;i++){e+=(j[i]-w[i])**2;p+=j[i]**2}const st=10*Math.log10(p/(e+1e-9)),m=md(A,B);say(st>75&&m<.2&&w.length===j.length,`speed ${f}x, pitch kept, ${(out/44100).toFixed(0)} s of sound`,tj,tw,`starts ${st.toFixed(0)} dB below the music, loudness per moment and band within ${m.toFixed(3)} dB`);continue}
  let e=0,p=0,top=0;for(let i=0;i<j.length;i++){const d=j[i]-w[i];e+=d*d;p+=j[i]*j[i];top=Math.max(top,Math.abs(d))}const db=10*Math.log10(p/(e+1e-9));say(db>45&&w.length===j.length,`speed ${f}x, pitch ${pitch?'kept':'follows'}, ${(out/44100).toFixed(0)} s of sound`,tj,tw,`difference ${db.toFixed(0)} dB below the music, at most ${top}`)}
// ---- waveform
{const nc=2,len=pcm.length/2,L=new Float32Array(len),R=new Float32Array(len);for(let i=0;i<len;i++){L[i]=pcm[i*2]/32768;R[i]=pcm[i*2+1]/32768}const per=44100/200,n=Math.ceil(len/per);
 const [tj,j]=time(()=>{const out=new Float32Array(n);for(let i=0;i<n;i++){const a=Math.floor(i*per),b=Math.min(len,Math.floor((i+1)*per));let m=0;for(const ch of [L,R])for(let j=a;j<b;j+=2){const v=ch[j]<0?-ch[j]:ch[j];if(v>m)m=v}out[i]=m}return out});
 const run=(ch,bytes)=>{const out=new Float32Array(n),B=290;for(let i=0;i<n;i+=B){const e=Math.min(n,i+B),a=Math.floor(i*per),b=Math.min(len,Math.floor(e*per)+1),at=room(700000);ch(at,a,b,i,e);out.set(new Float32Array(mem(),at+600000,e-i),i)}return out};
 const [tw,w]=time(()=>run((at,a,b,i,e)=>{new Float32Array(mem(),at,b-a).set(L.subarray(a,b));new Float32Array(mem(),at+280000,b-a).set(R.subarray(a,b));x.peaks(at,at+280000,a,len,per,i,e,at+600000)}));say(j.every((v,i)=>v===w[i]),'waveform of 100 s',tj,tw,'the same to the last digit: '+j.every((v,i)=>v===w[i]));
 const [ts,s]=time(()=>run((at,a,b,i,e)=>{new Int16Array(mem(),at,(b-a)*2).set(pcm.subarray(a*2,b*2));x.peaks16(at,2,a,len,per,i,e,at+600000)}));say(s.every((v,i)=>v>=j[i]&&v<j[i]+.35),'… from the finished file',tj,ts,'never lower; higher by at most '+Math.max(...s.map((v,i)=>v-j[i])).toFixed(3))}
process.exitCode=bad?1:0;
