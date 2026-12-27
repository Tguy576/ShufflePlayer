// eqlook.js <label>: do the numbers above the equalizer sliders touch? Both equalizers, several phone sizes, screenshots in dev/tmp
const {chromium}=require('playwright'),SHOT=require('path').join(__dirname,'../tmp/'),label=process.argv[2]||'new';
(async()=>{const b=await chromium.launch(); await Promise.all([[440,956],[402,874],[390,844],[375,667],[320,568]].map(async([width,height])=>{
 const g=await(await b.newContext({viewport:{width,height},deviceScaleFactor:3,isMobile:true,hasTouch:true,serviceWorkers:'block'})).newPage(),errs=[]; g.on('pageerror',e=>errs.push(e.message)); await g.goto('http://localhost:8102/');
 await g.waitForFunction('typeof st!=="undefined"&&st&&!syncing&&track',null,{timeout:30000});
 await g.evaluate(`backup=()=>{};changeSetting('bg','#b57bff');changeSetting('accent','#ff6fb5');applyLook();
  st.settings.eq={on:true,gains:[14.5,9,13.5,4.5,1.5,4.5,2,2.5,8,3.5],preset:'Bass boost'};openEq()`); await g.waitForTimeout(700); await g.evaluate(`$('toast').style.display='none'`);
 // the smallest space between two neighbours, in px (below 0 = they overlap), measured on the text itself
 const gap=(sel)=>g.evaluate(`(()=>{const o={};for(const c of ['.eqval','.eqpct']){const r=[...document.querySelectorAll('${sel} '+c)].map(e=>{const x=document.createRange();x.selectNodeContents(e);return x.getBoundingClientRect()});
  o[c]=+Math.min(...r.slice(1).map((x,i)=>x.left-r[i].right)).toFixed(1);o[c+' edge']=+Math.min(r[0].left,innerWidth-r.at(-1).right).toFixed(1)}return o})()`);
 const out=[await gap('#eqCols')]; await g.screenshot({path:SHOT+`eq-${label}-${width}.png`});
 await g.evaluate(`st.settings.eq.gains=[19.5,20,-39.5,-38.5,19.5,20,-10.5,-39.5,19.5,-39.5];renderEq()`); out.push(await gap('#eqCols')); await g.screenshot({path:SHOT+`eqmax-${label}-${width}.png`});
 await g.evaluate(`$('eq').classList.remove('on');advSet(a=>{a.on=true;ADV_PARTS.forEach((P,i)=>a.parts[P.id].db=[-39.5,11.5,-38.5,-40,-10.5,12,-39.5,-29.5][i%8])});openAdvEq()`); await g.waitForTimeout(500); out.push(await gap('#advRows')); await g.evaluate(`$('toast').style.display='none'`); await g.screenshot({path:SHOT+`adv-${label}-${width}.png`});
 console.log(label,width,'yours',JSON.stringify(out[0]),'| widest',JSON.stringify(out[1]),'| advanced',JSON.stringify(out[2]),errs.join()); })); await b.close()})();
