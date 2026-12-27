const fs=require('fs'); const N=2048,H=1024;
const fft=require('./jsfft.js');
(async()=>{
const {instance}=await WebAssembly.instantiate(fs.readFileSync('dsp.wasm'),{}); const X=instance.exports; const heap=X.heap();
const mem=()=>X.memory.buffer; const f=(p,n)=>new Float32Array(mem(),p,n);
let n=N; for(let p=0;p<5;p++,n/=4) for(let w=0;w<3;w++){const r=f(X.tables(0,p,w),512),i=f(X.tables(1,p,w),512); for(let k=0;k<n/4;k++){r[k]=Math.cos(2*Math.PI*k*(w+1)/n); i[k]=-Math.sin(2*Math.PI*k*(w+1)/n);}}
const win=f(X.tables(2,0,0),N); for(let i=0;i<N;i++) win[i]=Math.sin(Math.PI*i/N);
const re=new Float64Array(N),im=new Float64Array(N); const ar=f(X.tables(5,0,0),N),ai=f(X.tables(6,0,0),N);
for(const inv of [0,1]){ for(let i=0;i<N;i++){ar[i]=re[i]=Math.random()-.5; ai[i]=im[i]=Math.random()-.5;} re.set(ar); im.set(ai); X.fft_test(inv); fft(re,im,!!inv); let m=0; for(let i=0;i<N;i++) m=Math.max(m,Math.abs(re[i]-ar[i]),Math.abs(im[i]-ai[i])); console.log('fft err',inv,m);}
let t=performance.now(); for(let i=0;i<20000;i++) X.fft_test(0); let a=performance.now()-t; for(let i=0;i<N;i++){re[i]=Math.random();im[i]=0} t=performance.now(); for(let i=0;i<5000;i++) fft(re,im,!!(i&1)), i&1&&re.forEach((v,k)=>0); let b=performance.now()-t; console.log('us/fft wasm',a/20,'js',b/5);
// pcm exactness
const M=1<<20; X.memory.grow(200); const A=f(heap,M),B=f(heap+M*4,M),O=new Int16Array(mem(),heap+M*8,M*2+2);
for(let i=0;i<M;i++){A[i]=(Math.random()-.5)*2.2;B[i]=Math.round((Math.random()-.5)*65534)/32767;} A[0]=1;A[1]=-1;A[2]=1.5;A[3]=-1.5;
const len=M-3; t=performance.now(); X.pcm(heap,heap+M*4,heap+M*8,len); a=performance.now()-t; const J=new Int16Array(M*2); t=performance.now(); for(let i=0,o=0;i<len;i++) for(const c of [A,B]){const x=c[i]; J[o++]=x>=1?32767:x<=-1?-32768:x*32767;} b=performance.now()-t; let d=0; for(let i=0;i<len*2;i++) if(J[i]!==O[i]) d++; console.log('pcm diff',d,'ms',a,b);
X.pcm(heap,0,heap+M*8,len); d=0; for(let i=0;i<len;i++){const x=A[i]; const v=x>=1?32767:x<=-1?-32768:Math.trunc(x*32767); if(v!==O[i]) d++;} console.log('mono diff',d);
})();
