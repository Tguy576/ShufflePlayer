// A tiny WebDriver client for WebKitGTK (the same engine family as Safari), with an iPhone user agent
const {spawn}=require('child_process'), http=require('http');
const UA='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1';
function req(port,m,path,body){return new Promise((res,rej)=>{const d=body?JSON.stringify(body):'';const r=http.request({port,method:m,path,headers:{'Content-Type':'application/json','Content-Length':Buffer.byteLength(d)}},x=>{let s='';x.on('data',c=>s+=c);x.on('end',()=>{let j;try{j=JSON.parse(s)}catch(e){return rej(new Error(s.slice(0,300)))}if(j.value&&j.value.error)rej(new Error(j.value.error+': '+j.value.message));else res(j.value)})});r.on('error',rej);r.end(d)})}
exports.open=async(port=4600,disp=77)=>{
  const X=spawn('Xvfb',[':'+disp,'-screen','0','800x1000x24'],{stdio:'ignore'}); await new Promise(r=>setTimeout(r,800));
  const env={...process.env,DISPLAY:':'+disp,NO_PROXY:'*',no_proxy:'*',http_proxy:'',https_proxy:'',HTTP_PROXY:'',HTTPS_PROXY:'',WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS:'1',LIBGL_ALWAYS_SOFTWARE:'1'};
  const D=spawn('/usr/bin/WebKitWebDriver',['--port='+port],{env,stdio:process.env.WKLOG?'inherit':'ignore'}); await new Promise(r=>setTimeout(r,800));
  const end=()=>{D.kill();X.kill()}; for(const e of ['SIGTERM','SIGINT'])process.once(e,()=>{end();process.exit(143)});
  const s=await req(port,'POST','/session',{capabilities:{alwaysMatch:{'webkitgtk:browserOptions':{binary:'/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser',args:['--automation','--user-agent='+UA,'--autoplay-policy=allow']}}}});
  const b='/session/'+s.sessionId; await req(port,'POST',b+'/timeouts',{script:900000,pageLoad:120000});
  await req(port,'POST',b+'/window/rect',{width:390,height:900}).catch(()=>{});
  return {goto:u=>req(port,'POST',b+'/url',{url:u}),
    run:(code,...args)=>req(port,'POST',b+'/execute/async',{script:`const done=arguments[arguments.length-1];(async()=>{${code}})().then(r=>done({ok:r===undefined?null:r}),e=>done({err:String(e&&e.stack||e)+' '+(e&&e.message)}))`,args}).then(r=>{if(r&&r.err)throw new Error(r.err);return r.ok}),
    close:async()=>{await req(port,'DELETE',b).catch(()=>{});D.kill();X.kill()}};
};
