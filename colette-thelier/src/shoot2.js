const {chromium}=require('playwright-core');const path=require('path');
const EXE='/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const URL='file://'+path.join(__dirname,'index2.html')+'?still';
const proxy=process.env.HTTPS_PROXY||process.env.https_proxy||process.env.HTTP_PROXY;
(async()=>{
  const o={executablePath:EXE,args:['--ignore-certificate-errors','--force-color-profile=srgb']};if(proxy)o.proxy={server:proxy};
  const b=await chromium.launch(o);
  async function shot(n,w,h,d,full){const c=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:d});const p=await c.newPage();await p.goto(URL,{waitUntil:'load',timeout:60000});try{await p.evaluate(()=>document.fonts&&document.fonts.ready);}catch(e){}await p.waitForTimeout(1200);await p.screenshot({path:path.join(__dirname,n),fullPage:!!full});console.log('shot',n);await c.close();}
  await shot('s2-hero.png',1440,880,2,false);
  await shot('s2-full.png',1440,900,1.4,true);
  await shot('s2-mobile.png',402,850,2,true);
  await b.close();
})().catch(e=>{console.error(e.message);process.exit(1);});
