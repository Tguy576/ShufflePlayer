// minihit.js [port]: the tap area of the mini player. It must stay just around the mini player, also when the keyboard was up while a song changed and
// the phone doesn't say that it went away. (The keyboard is played by a shorter window, and "doesn't say" by holding back the resize event.)
const {chromium}=require('playwright'),port=process.argv[2]||8102;
const ua='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1';
(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});let bad=0;const W=402,H=874;
 const c=await b.newContext({viewport:{width:W,height:H},hasTouch:true,isMobile:true,serviceWorkers:'block',userAgent:ua}),g=await c.newPage();
 await g.addInitScript(`addEventListener('resize',e=>{if(window.__quiet)e.stopImmediatePropagation()},true)`);
 await g.goto(`http://localhost:${port}/`);
 await g.evaluate(`(async()=>{const S=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<300&&(typeof st==='undefined'||syncing||!st||lib.folders.length<10);i++)await S(100);backup=()=>{};const f=lib.folders.find(f=>f.name==='Real');st.active=f.id;st.folders[f.id].current=f.songs[0].id;await loadCurrent(false);await S(500)})()`);
 // the topmost and lowest spot in the middle of the screen where a tap would open the player, and the same for where the mini player is drawn
 const look=()=>g.evaluate(`(()=>{const hit=y=>{const e=document.elementFromPoint(150,y);return !!e&&!!e.closest('#mini,#miniHit')},ys=[];for(let y=0;y<innerHeight;y++)if(hit(y))ys.push(y);const m=$('mini').getBoundingClientRect();return {from:ys[0],to:ys.at(-1),mini:[Math.round(m.top),Math.round(m.bottom)],screen:innerHeight}})()`);
 const check=async(name)=>{const r=await look(),room=r.mini[0]-r.from,ok=room>=14&&room<=18&&r.to===r.screen-1;if(!ok)bad++;console.log(ok?'ok   ':'WRONG',name.padEnd(48),`${room} px of tap area above the mini player`,JSON.stringify(r))};
 await check('normal');
 const kb=async(h,quiet)=>{await g.evaluate(`window.__quiet=${quiet}`);await g.setViewportSize({width:W,height:h});await g.waitForTimeout(250)};
 const songChange=()=>g.evaluate(`(async()=>{await loadCurrent(false);await new Promise(r=>setTimeout(r,200))})()`);
 await kb(538,false);await check('keyboard up');await kb(H,false);await check('keyboard away');
 await kb(538,true);await songChange();await check('keyboard up, a song changed');await kb(H,true);await check('keyboard away, but the phone does not say so');
 await kb(538,true);await kb(H,true);await check('again, no song change');
 await kb(402,false);await check('small screen');await kb(H,false);
 await g.evaluate(`document.body.classList.add('car')`);await g.waitForTimeout(200);await check('bigger mini player (car mode)');await g.evaluate(`document.body.classList.remove('car')`);await g.waitForTimeout(200);await check('normal size again');
 // and with a real tap: 100 px above it does not open the player, on the margin and below it does
 for(const [name,y,open] of [['tap 100 px above',r=>r.mini[0]-100,false],['tap 8 px above',r=>r.mini[0]-8,true],['tap on it',r=>r.mini[0]+20,true],['tap below it',r=>r.screen-3,true]]){await g.evaluate(`$('np').classList.remove('on')`);await g.waitForTimeout(450);await kb(538,true);await songChange();await kb(H,true);const r=await look();await g.touchscreen.tap(150,y(r));await g.waitForTimeout(150);const on=await g.evaluate(`$('np').classList.contains('on')`),ok=on===open;if(!ok)bad++;console.log(ok?'ok   ':'WRONG',name.padEnd(48),on?'opens the player':'does not open the player');await g.evaluate(`document.querySelectorAll('.overlay.on').forEach(o=>o.classList.remove('on'))`)}
 await b.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAILED',e.message.slice(0,500));process.exit(1)});
