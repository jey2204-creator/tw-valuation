// 舊資料 → hist.js＋hist2.js…(2026-12-29，台北板用；資料量大所以分檔)。由 mkhist.js 改:讀進分成多檔的 build 輸出，輸出也分成 NPART 個檔。
// 用法: node mkhist_parts.js <histfull.js(build_xxx.js --force 的輸出，同資料夾的 histfull2.js… 會一起讀)> <輸出 hist.js> [NPART=3]
// 只留成屋(k=a)、住宅大樓／華廈／公寓／套房／透天厝、非土地非車位；地址「巿」改「市」；dict 重新編號。
// hist.js:  window.HISTB={seasons,dict,parts:N,rows:[第 1 段]}
// histK.js: (window.HISTP=window.HISTP||{})[K]=[第 K 段]   ← 頁面的 xkaHist 會依 parts 載入，再照順序接起來
const fs=require('fs'),path=require('path');global.window={};
const src=path.resolve(process.argv[2]),dst=process.argv[3],NPART=+process.argv[4]||3;
require(src);for(let i=2;;i++){const f=src.replace(/\.js$/,i+'.js');if(!fs.existsSync(f))break;require(f);}
const B=window.BUILTIN,D=B.dict;
const KEEP={"住宅大樓":1,"華廈":1,"公寓":1,"套房":1,"透天厝":1};
const nd={c:D.c.slice(),d:[],t:[],y:[],s:[],p:[],h:[]},ix={};
const id=(k,v)=>{ix[k]=ix[k]||{};if(ix[k][v]===undefined){ix[k][v]=nd[k].length;nd[k].push(v);}return ix[k][v];};
const rows=B.rows.filter(a=>!a[3]&&KEEP[D.y[a[8]]]&&D.t[a[4]]!=="土地"&&D.t[a[4]]!=="車位").map(a=>{a=a.slice();
  a[2]=id('d',D.d[a[2]]);a[4]=id('t',D.t[a[4]]);a[8]=id('y',D.y[a[8]]);a[5]=String(a[5]).replace(/巿/g,'市');
  if(a.length>18&&a[18]>=0)a[18]=id('s',D.s[a[18]]);if(a.length>22&&a[22]>=0)a[22]=id('p',D.p[a[22]]);if(a.length>28)a.length=28;return a;});
const enc=o=>JSON.stringify(o).replace(/</g,'\\u003c'),per=Math.ceil(rows.length/NPART),files=[];
for(let i=0;i<NPART;i++){const part=rows.slice(i*per,(i+1)*per),fn=i?dst.replace(/\.js$/,(i+1)+'.js'):dst;
  fs.writeFileSync(fn,i?'(window.HISTP=window.HISTP||{})['+(i+1)+']='+enc(part)+';':'window.HISTB='+enc({seasons:B.seasons,dict:nd,parts:NPART,rows:part})+';');
  files.push([path.basename(fn),fs.statSync(fn).size,part.length]);}
const cnt={},ty={};rows.forEach(a=>{const c=nd.d[a[2]];cnt[c]=(cnt[c]||0)+1;const y=nd.y[a[8]];ty[y]=(ty[y]||0)+1;});
console.log(JSON.stringify({rows:rows.length,byDistrict:cnt,byType:ty,seasons:B.seasons,files}));
