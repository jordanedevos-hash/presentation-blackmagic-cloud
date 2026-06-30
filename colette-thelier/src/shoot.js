const { chromium } = require('playwright-core');
const path = require('path');

const EXE = '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const URL = 'file://' + path.join(__dirname,'index.html') + '?still';
const proxy = process.env.HTTPS_PROXY || process.env.https_proxy || process.env.HTTP_PROXY;

(async()=>{
  const args = ['--ignore-certificate-errors','--font-render-hinting=none','--force-color-profile=srgb'];
  const launchOpts = { executablePath: EXE, args };
  if(proxy){ launchOpts.proxy = { server: proxy }; }
  const browser = await chromium.launch(launchOpts);

  async function shoot(name, width, height, dsf, full){
    const ctx = await browser.newContext({ viewport:{width,height}, deviceScaleFactor:dsf });
    const page = await ctx.newPage();
    await page.goto(URL, { waitUntil:'load', timeout:60000 });
    try{ await page.evaluate(()=>document.fonts && document.fonts.ready); }catch(e){}
    await page.waitForTimeout(1200);
    await page.screenshot({ path: path.join(__dirname,name), fullPage: !!full });
    console.log('shot', name);
    await ctx.close();
  }

  await shoot('shot-hero.png', 1440, 880, 2, false);
  await shoot('shot-desktop-full.png', 1440, 900, 1.4, true);
  await shoot('shot-mobile-full.png', 402, 850, 2, true);

  await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
