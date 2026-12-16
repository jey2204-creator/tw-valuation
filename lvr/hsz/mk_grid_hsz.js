// 新竹市「地段 → 各區取樣點數」對照表：node mk_grid_hsz.js <secs_raw.json> <輸出 grid.json>(需要 npm 的 taiwan-atlas、topojson-client)
// secs_raw.json 來自 workflow lvr_secs_hsz.yml(分支 lvr-secs-hsz)，格式 [[經度,緯度,縣市,鄉鎮市區,地段],...]。結果給 mk_build_hsz.py 寫進 build_hsz.js。
// 國土測繪中心的查詢對新竹市只回「新竹市」不回區名，所以用取樣點的座標對 taiwan-atlas 的東區、北區、香山區界線(同樣源自國土測繪中心)判斷在哪一區。
const fs=require("fs"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const K=tj.feature(t,t.objects.towns).features.filter(f=>f.properties.COUNTYNAME==="新竹市");
function inRing(x,y,r){let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const [xi,yi]=r[i],[xj,yj]=r[j];if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;}return c;}
function inPoly(x,y,g){const ps=g.type==="Polygon"?[g.coordinates]:g.coordinates;return ps.some(p=>inRing(x,y,p[0])&&!p.slice(1).some(h=>inRing(x,y,h)));}
const raw=JSON.parse(fs.readFileSync(process.argv[2],"utf8")),g={};let miss=0;
raw.forEach(([lo,la,c,d,s])=>{if(c!=="新竹市")return;const f=K.find(f=>inPoly(lo,la,f.geometry));if(!f){miss++;return;}s=s.replace(/臺/g,"台");const dn=f.properties.TOWNNAME;(g[s]=g[s]||{})[dn]=(g[s][dn]||0)+1;});
fs.writeFileSync(process.argv[3],JSON.stringify(g));
const ds={};let cross=[];Object.keys(g).forEach(s=>{const e=g[s],tot=Object.values(e).reduce((a,b)=>a+b,0),m=Math.max(...Object.values(e));Object.keys(e).forEach(d=>ds[d]=(ds[d]||0)+e[d]);if((tot-m)/tot>=0.25)cross.push(s+JSON.stringify(e));});
console.log("sections",Object.keys(g).length,"points by district",JSON.stringify(ds),"not in any district",miss,"cross-district",cross.length,cross.join(" "));
