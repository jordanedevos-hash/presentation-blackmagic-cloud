const sharp=require('sharp'),fs=require('fs'),path=require('path');
const UP='/root/.claude/uploads/47e91243-136e-57c5-8b9c-5cf8d2c2fb11';
const SRC={butterfly:UP+'/9d28e8a4-Tableaux_Colette_The_lier28.jpeg',crowned:UP+'/f6485d9e-page0.jpeg',ladder:UP+'/b369f229-page4.jpeg',laby:UP+'/ddbc6f24-page2.jpeg'};
const b64=b=>'data:image/jpeg;base64,'+b.toString('base64');
const out=p=>p.jpeg({quality:84,mozjpeg:true}).toBuffer();
async function load(s){const buf=await sharp(s).rotate().toBuffer();const m=await sharp(buf).metadata();return{buf,w:m.width,h:m.height};}
(async()=>{
  const bf=await load(SRC.butterfly),cr=await load(SRC.crowned),la=await load(SRC.ladder),lb=await load(SRC.laby);
  const hero=b64(await out(sharp(bf.buf).resize(1100,1100,{fit:'cover',position:'centre'})));
  const crCut=await sharp(cr.buf).extract({left:0,top:0,width:cr.w,height:Math.round(cr.h*0.74)}).toBuffer();
  const img1=b64(await out(sharp(crCut).trim({threshold:26}).resize({width:1100})));
  const img2=b64(await out(sharp(la.buf).trim({threshold:26}).resize({width:1100})));
  const img3=b64(await out(sharp(lb.buf).trim({threshold:26}).resize({width:1100})));
  let html=fs.readFileSync(path.join(__dirname,'template2.html'),'utf8');
  html=html.replace('__IMG_HERO__',hero).replace('__IMG_1__',img1).replace('__IMG_2__',img2).replace('__IMG_3__',img3);
  fs.writeFileSync(path.join(__dirname,'index2.html'),html);
  console.log('index2.html',(html.length/1024/1024).toFixed(2),'MB');
})().catch(e=>{console.error(e.message);process.exit(1);});
