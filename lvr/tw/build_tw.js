// 全台總覽頁：agg.json(雲端彙總) → agg.js，並檢查地名對得上地圖。用法：node build_tw.js agg.json geo.js agg.js
"use strict";
const fs=require("fs");const A=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
global.window={};eval(fs.readFileSync(process.argv[3],"utf8"));const G=window.TWGEO;
const problems=[],NOD={"嘉義市":1,"新竹市":1};
if(A.v!==2)problems.push("agg.json 版本不是 2");
const idx={};A.areas.forEach(a=>idx[a.c+"|"+a.d]=a);
const counties=[...new Set(G.towns.map(t=>t.c))];
counties.forEach(c=>{if(!idx[c+"|"])problems.push(c+" 沒有資料");});
if(!idx["全台|"])problems.push("沒有全台合計");
const geoT=new Set(G.towns.map(t=>t.c+"|"+t.d));
const noMap=A.areas.filter(a=>a.d&&!NOD[a.c]&&!geoT.has(a.c+"|"+a.d)).map(a=>a.c+a.d+"("+((a.s.all||[[0]])[0][0])+")");
const noData=G.towns.filter(t=>!NOD[t.c]&&!idx[t.c+"|"+t.d]).map(t=>t.c+t.d);
const realNoMap=noMap.filter(s=>!/未分區/.test(s));
if(realNoMap.length>3)problems.push("有 "+realNoMap.length+" 個鄉鎮市區在地圖上找不到："+realNoMap.join("、"));
const tw=idx["全台|"]&&idx["全台|"].s.all;
if(tw){if(!(tw[1][0]>=15&&tw[1][0]<=60))problems.push("全台近 12 個月單價中位數 "+tw[1][0]+" 不在 15～60 萬/坪");if(tw[0][0]<100000)problems.push("全台近 12 個月成交只有 "+tw[0][0]+" 筆");}
const out={ok:!problems.length,problems,latest:A.latest,first:A.first,last:A.last,rows:A.rows,areas:A.areas.length,noMap,noData,
  tw:tw?{n12:tw[0][0],med12:tw[1][0],medPrev:tw[1][1],med4y:tw[1][4],tot12:tw[2][0]}:null,
  counties:Object.fromEntries(counties.map(c=>{const s=idx[c+"|"]&&idx[c+"|"].s.all;return [c,s?[s[0][0],s[1][0],s[1][1]]:null];}))};
if(out.ok||process.argv.includes("--force")){fs.writeFileSync(process.argv[4],"/* 全台實價登錄彙總("+A.first+"～"+A.last+"，"+A.fetchedAt+" 抓)。每個地區 s[分類]=[5 段 12 個月的筆數, 單價中位數(萬/坪), 總價中位數(萬), 21 季的筆數, 單價中位數]；第 0 段是最近 12 個月。 */\nwindow.TWAGG="+JSON.stringify(A)+";\n");out.bytes=fs.statSync(process.argv[4]).size;}
console.log(JSON.stringify(out));process.exit(out.ok?0:1);
