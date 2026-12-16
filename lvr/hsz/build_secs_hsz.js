// 竹竹苗地段中心點：node build_secs_hsz.js <secs_raw.json[,第二輪,…]> <towns.js> <輸出 secs.js> [對不到位置的清單.json]
// 由 build_secs_ntp.js 改寫(2026-12-16)：三個縣市；新竹市的鍵是「新竹市|地段」(官方成交資料沒有分區，和嘉義・雲林板的嘉義市相同)，其餘是「縣市|鄉鎮市區|地段」，臺一律寫成台，和 index.html 的 secAssign 一致。
// secs_raw.json 來自 workflow lvr_secs_hsz.yml(分支 lvr-secs-hsz)，格式 [[經度,緯度,縣市,鄉鎮市區,地段],...]。同一地段的取樣點取平均，換算成 towns.js 的畫面座標(約 9.9 單位＝1 公里)。
const fs=require("fs");global.window={};eval(fs.readFileSync(process.argv[3],"utf8"));
const CITY="新竹市",KM=9.9,nm=s=>String(s).replace(/臺/g,"台");
const T=window.TOWNS,raw=[].concat.apply([],process.argv[2].split(",").map(f=>JSON.parse(fs.readFileSync(f,"utf8")))),acc={};
const key=(c,d,s)=>nm(c===CITY?c+"|"+s:c+"|"+d+"|"+s);
raw.forEach(([lo,la,c,d,s])=>{const k=key(c,d,s),a=acc[k]||(acc[k]=[0,0,0]);a[0]+=(lo-T.lon0)*T.kx+T.pad;a[1]+=(T.lat1-la)*T.ky+T.pad;a[2]++;});
const cen={};Object.keys(acc).sort().forEach(k=>{const a=acc[k];cen[k]=[+(a[0]/a[2]).toFixed(1),+(a[1]/a[2]).toFixed(1)];});
// 對不到位置的地段(選填第 5 個參數 [["縣市","鄉鎮市區","地段"],...])：異體字(褔→福)、改名(新＋原名)、跨鄉鎮(同縣市只有另一個鄉鎮有同名地段，離邊界 3 公里內)
let alias=[];
if(process.argv[5]){const need=JSON.parse(fs.readFileSync(process.argv[5],"utf8")),names={};
  Object.keys(cen).forEach(k=>{const p=k.split("|");if(p.length===3)(names[p[0]+"|"+p[2]]=names[p[0]+"|"+p[2]]||[]).push(p[1]);});
  const rings={};T.list.forEach(t=>{rings[t.c+"|"+t.d]=t.p.split("M").filter(Boolean).map(s=>s.replace(/Z/g,"").split("L").map(q=>q.trim().split(/[ ,]+/).map(Number)));});
  const dist=(c,d,p)=>{let m=1e9;(rings[c+"|"+d]||[]).forEach(r=>r.forEach(q=>{m=Math.min(m,Math.hypot(q[0]-p[0],q[1]-p[1]));}));return m/KM;};
  need.forEach(([c,d,s0])=>{const s=nm(s0),k=key(c,d,s);if(cen[k])return;
    const v=s.replace(/褔/g,"福");if(v!==s&&cen[key(c,d,v)]){cen[k]=cen[key(c,d,v)];alias.push([c,d,s0,"異體字",v]);return;}
    if(cen[key(c,d,"新"+s)]){cen[k]=cen[key(c,d,"新"+s)];alias.push([c,d,s0,"改名","新"+s]);return;}
    if(c===CITY)return;
    const o=(names[c+"|"+s]||[]).filter(x=>x!==d);if(o.length===1){const p=cen[key(c,o[0],s)],km=dist(c,d,p);if(km<=3){cen[k]=p;alias.push([c,d,s0,"跨鄉鎮",o[0]+" "+s+"(離"+d+"邊界 "+km.toFixed(1)+" 公里)"]);}}});
  fs.writeFileSync(process.argv[4]+".alias.json",JSON.stringify(alias,null,0));}
fs.writeFileSync(process.argv[4],"/* 新竹市、新竹縣、苗栗縣各地段的中心點(畫面座標，與 towns.js 相同)。國土測繪中心 TownVillagePointQuery 取樣 "+raw.length+" 個點("+new Date().toISOString().slice(0,10)+")，同一地段取平均。鍵：新竹市為「新竹市|地段」，其餘為「縣市|鄉鎮市區|地段」。 */\nwindow.SECS="+JSON.stringify({v:2,cen})+";\n");
console.log("alias",alias.length,"sections",Object.keys(cen).length,"points",raw.length,"bytes",fs.statSync(process.argv[4]).size);
