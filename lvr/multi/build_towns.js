// 多縣市板的鄉鎮市區輪廓 → towns.js：node build_towns.js <板代號> <輸出 towns.js> [預覽.svg](需要 npm 的 taiwan-atlas、topojson-client)
// 由 build_towns_hsz.js 改成通用版(2026-12-16)：範圍自動抓，寬度最多 800、高度最多 760。很小的離島(面積不到 0.5 平方單位)不畫。
const fs=require("fs"),path=require("path"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const B=JSON.parse(fs.readFileSync(path.join(__dirname,"boards.json"),"utf8"))[process.argv[2]];if(!B)throw "boards.json 沒有 "+process.argv[2];
const CS=B.counties,nm=s=>s.replace(/臺/g,"台");
const K=tj.feature(t,t.objects.towns).features.filter(f=>CS.includes(nm(f.properties.COUNTYNAME)));
const polys=f=>(f.geometry.type==="Polygon"?[f.geometry.coordinates]:f.geometry.coordinates);
const keep=r=>{const [lo,la]=r[0];return lo>=118&&lo<=122.2&&la>=21.5;};
let bb=[999,999,-999,-999];K.forEach(f=>polys(f).forEach(p=>{if(!keep(p[0]))return;p[0].forEach(([x,y])=>{bb[0]=Math.min(bb[0],x);bb[1]=Math.min(bb[1],y);bb[2]=Math.max(bb[2],x);bb[3]=Math.max(bb[3],y);});}));
const latm=(bb[1]+bb[3])/2,cosl=Math.cos(latm*Math.PI/180),PAD=10;
const KX=Math.floor(Math.min(780/(bb[2]-bb[0]),740*cosl/(bb[3]-bb[1]))),KY=KX/cosl,LON0=+(bb[0]).toFixed(4),LAT1=+(bb[3]).toFixed(4);
const P=([lo,la])=>[(lo-LON0)*KX+PAD,(LAT1-la)*KY+PAD];
const W=Math.ceil((bb[2]-LON0)*KX+2*PAD),H=Math.ceil((LAT1-bb[1])*KY+2*PAD);
function area(r){let a=0;for(let i=0;i<r.length-1;i++)a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return a/2;}
function cen(r){let a=0,x=0,y=0;for(let i=0;i<r.length-1;i++){const c=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];a+=c;x+=(r[i][0]+r[i+1][0])*c;y+=(r[i][1]+r[i+1][1])*c;}return [x/(3*a),y/(3*a)];}
function simp(r,tol){const o=[r[0]];for(let i=1;i<r.length-1;i++){const q=o[o.length-1];if(Math.hypot(r[i][0]-q[0],r[i][1]-q[1])>=tol)o.push(r[i]);}o.push(r[r.length-1]);return o;}
const list=[];K.forEach(f=>{let big=null,ba=0,tot=0,d="";
  polys(f).forEach(p=>{if(!keep(p[0]))return;const R=p.map(r=>r.map(P)),A=Math.abs(area(R[0]));if(A<0.5)return;tot+=A;if(A>ba){ba=A;big=R[0];}
    R.forEach(r=>{const s=simp(r,0.5);if(s.length<4)return;d+="M"+s.map(q=>(+q[0].toFixed(1))+" "+(+q[1].toFixed(1))).join("L")+"Z";});});
  if(!big){console.error("沒有畫：",f.properties.COUNTYNAME+f.properties.TOWNNAME);return;}
  const c=cen(big);list.push({c:nm(f.properties.COUNTYNAME),d:nm(f.properties.TOWNNAME),p:d,x:Math.round(c[0]),y:Math.round(c[1]),a:Math.max(900,Math.round(tot)),_a:Math.round(tot)});});
list.sort((a,b)=>CS.indexOf(a.c)-CS.indexOf(b.c));
const small=list.filter(e=>e._a<500).map(e=>e.d+":"+e._a);list.forEach(e=>delete e._a);
const out={w:W,h:H,kx:KX,ky:+KY.toFixed(4),lon0:LON0,lat1:LAT1,pad:PAD,list};
fs.writeFileSync(process.argv[3],"/* 鄉鎮市區界線("+CS.join("、")+")，取自 npm 套件 taiwan-atlas 2021.9.20(內政部國土測繪中心開放資料)，已簡化並換算成畫面座標。行情板的地圖用。座標換算：x=(經度-"+LON0+")×"+KX+"+"+PAD+"；y=("+LAT1+"-緯度)×"+KY.toFixed(4)+"+"+PAD+"。 */\nwindow.TOWNS="+JSON.stringify(out)+";\n");
console.log(W,H,"kx",KX,"km≈",(KX/(111.32*cosl)).toFixed(2),"towns",list.length,"bytes",fs.statSync(process.argv[3]).size,"bbox",bb.map(v=>v.toFixed(3)).join(","),"small",small.join(" "));
if(process.argv[4]){const col=["#8ab","#9c9","#e99","#cc8","#b9d","#9cc"];let s="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 "+W+" "+H+"' width='"+W+"' height='"+H+"'><rect width='100%' height='100%' fill='#fff'/>";
  list.forEach(e=>{s+="<path d='"+e.p+"' fill='"+col[CS.indexOf(e.c)%6]+"' fill-opacity='0.5' stroke='#fff' stroke-width='0.8'/>";});
  list.forEach(e=>{s+="<text x='"+e.x+"' y='"+(e.y+4)+"' font-size='11' text-anchor='middle'>"+e.d.replace(/[鄉鎮市區]$/,"")+"</text>";});fs.writeFileSync(process.argv[4],s+"</svg>");}
