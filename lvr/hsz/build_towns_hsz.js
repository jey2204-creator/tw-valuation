// 竹竹苗(新竹市 3 區、新竹縣 13 鄉鎮市、苗栗縣 18 鄉鎮市)輪廓 → towns.js。由 build_towns_ntp.js 改寫(2026-12-16)，沒有放大圖。
// 用法：node build_towns_hsz.js towns.js(需要 npm 的 taiwan-atlas、topojson-client)
const fs=require("fs"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const CS=["新竹市","新竹縣","苗栗縣"],nm=s=>s.replace(/臺/g,"台");
const K=tj.feature(t,t.objects.towns).features.filter(f=>CS.includes(nm(f.properties.COUNTYNAME)));
const LON0=120.6218,LAT1=24.9464,KX=1000,KY=KX/Math.cos(24.6*Math.PI/180),PAD=10;
const P=([lo,la])=>[(lo-LON0)*KX+PAD,(LAT1-la)*KY+PAD];
const W=812,H=744;
function rings(f){const g=f.geometry;return (g.type==="Polygon"?[g.coordinates]:g.coordinates).map(p=>p.map(r=>r.map(P)));}
function area(r){let a=0;for(let i=0;i<r.length-1;i++)a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return a/2;}
function cen(r){let a=0,x=0,y=0;for(let i=0;i<r.length-1;i++){const c=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];a+=c;x+=(r[i][0]+r[i+1][0])*c;y+=(r[i][1]+r[i+1][1])*c;}return [x/(3*a),y/(3*a)];}
function simp(r,tol){const o=[r[0]];for(let i=1;i<r.length-1;i++){const q=o[o.length-1];if(Math.hypot(r[i][0]-q[0],r[i][1]-q[1])>=tol)o.push(r[i]);}o.push(r[r.length-1]);return o;}
let mx=[0,0];
const list=K.map(f=>{let big=null,ba=0,tot=0,d="";
  rings(f).forEach(p=>{const A=Math.abs(area(p[0]));tot+=A;if(A>ba){ba=A;big=p[0];}
    p.forEach(r=>{r.forEach(q=>{mx[0]=Math.max(mx[0],q[0]);mx[1]=Math.max(mx[1],q[1]);});const s=simp(r,0.5);if(s.length<4)return;d+="M"+s.map(q=>(+q[0].toFixed(1))+" "+(+q[1].toFixed(1))).join("L")+"Z";});});
  const c=cen(big);return {c:nm(f.properties.COUNTYNAME),d:f.properties.TOWNNAME,p:d,x:Math.round(c[0]),y:Math.round(c[1]),a:Math.max(900,Math.round(tot))};});
list.sort((a,b)=>CS.indexOf(a.c)-CS.indexOf(b.c));
const out={w:W,h:H,kx:KX,ky:+KY.toFixed(4),lon0:LON0,lat1:LAT1,pad:PAD,list};
fs.writeFileSync(process.argv[2],"/* 鄉鎮市區界線(新竹市、新竹縣、苗栗縣)，取自 npm 套件 taiwan-atlas 2021.9.20(內政部國土測繪中心開放資料)，已簡化並換算成畫面座標。行情板的地圖用。座標換算：x=(經度-"+LON0+")×"+KX+"+"+PAD+"；y=("+LAT1+"-緯度)×"+KY.toFixed(4)+"+"+PAD+"。 */\nwindow.TOWNS="+JSON.stringify(out)+";\n");
console.log(W,H,"max",mx.map(v=>v.toFixed(0)),list.length,fs.statSync(process.argv[2]).size);
let s="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 "+W+" "+H+"' width='"+W+"' height='"+H+"'><rect width='100%' height='100%' fill='#fff'/>";
list.forEach(e=>{s+="<path d='"+e.p+"' fill='"+({"新竹市":"#e99","新竹縣":"#8ab","苗栗縣":"#9c9"})[e.c]+"' fill-opacity='0.5' stroke='#fff' stroke-width='0.8'/>";});
list.forEach(e=>{s+="<text x='"+e.x+"' y='"+(e.y+4)+"' font-size='11' text-anchor='middle'>"+e.d.replace(/[鄉鎮市]$/,"")+"</text>";});
fs.writeFileSync("/home/claude/hsz/preview.svg",s+"</svg>");
