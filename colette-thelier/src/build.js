const sharp = require('sharp');
const fs = require('fs');
const path = require('path');

const UP = '/root/.claude/uploads/47e91243-136e-57c5-8b9c-5cf8d2c2fb11';
const SRC = {
  butterfly: path.join(UP,'9d28e8a4-Tableaux_Colette_The_lier28.jpeg'),
  crowned:   path.join(UP,'f6485d9e-page0.jpeg'),
  ladder:    path.join(UP,'b369f229-page4.jpeg'),
  laby:      path.join(UP,'ddbc6f24-page2.jpeg'),
};

const b64 = (buf)=>'data:image/jpeg;base64,'+buf.toString('base64');
const out = (p)=>p.jpeg({quality:84,mozjpeg:true}).toBuffer();

// bake EXIF orientation, return {buf, w, h}
async function load(src){
  const buf = await sharp(src).rotate().toBuffer();
  const m = await sharp(buf).metadata();
  return { buf, w:m.width, h:m.height };
}

(async()=>{
  const bf = await load(SRC.butterfly);
  const cr = await load(SRC.crowned);
  const la = await load(SRC.ladder);
  const lb = await load(SRC.laby);

  // hero: butterfly square, centred
  const hero  = b64(await out(sharp(bf.buf).resize(1100,1100,{fit:'cover',position:'centre'})));

  // 01 crowned: cut bottom caption band (~keep top 74%), then trim white mount (two passes)
  const crTop = Math.round(cr.h*0.74);
  const crCut = await sharp(cr.buf).extract({left:0,top:0,width:cr.w,height:crTop}).toBuffer();
  const img1  = b64(await out(sharp(crCut).trim({threshold:26}).resize({width:1200})));

  // 02 ladder: trim white mount
  const img2  = b64(await out(sharp(la.buf).trim({threshold:26}).resize({width:1200})));

  // 03 labyrinth: trim thin frame
  const img3  = b64(await out(sharp(lb.buf).trim({threshold:26}).resize({width:1200})));

  // 04 butterfly full
  const img4  = b64(await out(sharp(bf.buf).resize({width:1300})));

  // about: painterly DETAIL from the butterfly canvas (lower hands/ribbon area)
  const dx = Math.round(bf.w*0.10), dy = Math.round(bf.h*0.38);
  const dw = Math.min(Math.round(bf.w*0.55), bf.w-dx);
  const dh = Math.min(Math.round(bf.h*0.55), bf.h-dy);
  const about = b64(await out(sharp(bf.buf).extract({left:dx,top:dy,width:dw,height:dh}).resize(1100,1300,{fit:'cover',position:'centre'})));

  let html = fs.readFileSync(path.join(__dirname,'template.html'),'utf8');
  html = html
    .replace('__IMG_HERO__',hero)
    .replace('__IMG_1__',img1)
    .replace('__IMG_2__',img2)
    .replace('__IMG_3__',img3)
    .replace('__IMG_4__',img4)
    .replace('__IMG_ABOUT__',about);
  fs.writeFileSync(path.join(__dirname,'index.html'),html);
  console.log('OK index.html', (html.length/1024/1024).toFixed(2),'MB · crowned',cr.w+'x'+cr.h,'butterfly',bf.w+'x'+bf.h);
})().catch(e=>{console.error(e);process.exit(1)});
