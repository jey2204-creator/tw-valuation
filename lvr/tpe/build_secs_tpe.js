// 台北地段中心點：node build_secs_tpe.js <secs_raw.json[,第二輪 secs_raw2.json,…]> <towns.js> <輸出 secs.js> [對不到位置的清單.json]（多個取樣檔用逗號接起來，會合併）
// 由台南版 build_secs_tnn.js 改寫（2026-12-15；原為高雄版）：縣市改台北市、公里換算改成台北畫布（約 23.8 單位＝1 公里）。台北地段多是「段＋小段」，國土測繪中心回傳的名稱也帶小段，鍵直接用全名。
// secs_raw.json 來自 GitHub workflow lvr_secs_tpe.yml（分支 lvr-secs-tpe），格式 [[經度,緯度,行政區,地段],...]。
// 同一地段的取樣點取平均，換算成 towns.js 的畫面座標。鍵＝「台北市|行政區|地段」（臺一律寫成台），和 index.html 的 secAssign 一致。
const fs=require("fs");global.window={};eval(fs.readFileSync(process.argv[3],"utf8"));
const C="台北市",KM=23.8;
const T=window.TOWNS,raw=[].concat.apply([],process.argv[2].split(",").map(f=>JSON.parse(fs.readFileSync(f,"utf8")))),acc={};
raw.forEach(([lo,la,d,s])=>{const k=(C+"|"+d+"|"+s).replace(/臺/g,"台"),a=acc[k]||(acc[k]=[0,0,0]);a[0]+=(lo-T.lon0)*T.kx+T.pad;a[1]+=(T.lat1-la)*T.ky+T.pad;a[2]++;});
const cen={};Object.keys(acc).sort().forEach(k=>{const a=acc[k];cen[k]=[+(a[0]/a[2]).toFixed(1),+(a[1]/a[2]).toFixed(1)];});
// 跨區與改名的地段（選填第 5 個參數：對不到位置的清單 [["行政區","地段"],...]）
//   A 跨區：同名地段只在「另一個」行政區有位置，而且離成交資料寫的行政區邊界不到 3 公里 → 借用那個位置
//   B 改名：同一行政區有「新＋原名」的地段 → 借用
//   C 異體字（2026-12-15 桃園加）：成交資料寫「褔」、國土測繪中心寫「福」（例：龜山區幸褔段）→ 借用
let alias=[];
if(process.argv[5]){const need=JSON.parse(fs.readFileSync(process.argv[5],"utf8")),names={};Object.keys(cen).forEach(k=>{const p=k.split("|");(names[p[2]]=names[p[2]]||[]).push(p[1]);});
  const rings={};T.list.filter(t=>!t.z).forEach(t=>{rings[t.d]=t.p.split("M").filter(Boolean).map(s=>s.replace(/Z/g,"").split("L").map(q=>q.trim().split(/[ ,]+/).map(Number)));});
  const dist=(d,p)=>{let m=1e9;(rings[d]||[]).forEach(r=>r.forEach(q=>{m=Math.min(m,Math.hypot(q[0]-p[0],q[1]-p[1]));}));return m/KM;};
  need.forEach(([d,s0])=>{const s=s0.replace(/臺/g,"台"),k=C+"|"+d+"|"+s;if(cen[k])return;
    const v=s.replace(/褔/g,"福");if(v!==s&&cen[C+"|"+d+"|"+v]){cen[k]=cen[C+"|"+d+"|"+v];alias.push([d,s0,"異體字",d+" "+v]);return;}
    if(cen[C+"|"+d+"|新"+s]){cen[k]=cen[C+"|"+d+"|新"+s];alias.push([d,s0,"改名",d+" 新"+s]);return;}
    const o=(names[s]||[]).filter(x=>x!==d);if(o.length===1){const p=cen[C+"|"+o[0]+"|"+s],km=dist(d,p);if(km<=3){cen[k]=p;alias.push([d,s0,"跨區",o[0]+" "+s+"（離"+d+"邊界 "+km.toFixed(1)+" 公里）"]);}}});
  fs.writeFileSync(process.argv[4]+".alias.json",JSON.stringify(alias,null,0));}
fs.writeFileSync(process.argv[4],"/* 台北市各地段的中心點（畫面座標，與 towns.js 相同）。國土測繪中心 TownVillagePointQuery 取樣 "+raw.length+" 個點（"+new Date().toISOString().slice(0,10)+"），同一地段取平均。 */\nwindow.SECS="+JSON.stringify({v:2,cen})+";\n");
console.log("alias",alias.length,"sections",Object.keys(cen).length,"points",raw.length,"bytes",fs.statSync(process.argv[4]).size);
