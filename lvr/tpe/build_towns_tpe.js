// 台北 12 區輪廓 → towns.js（只有主圖，沒有放大圖：台北 12 區大小差不多）。由 build_towns_tyn.js 改寫。
const fs=require("fs"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const fc=tj.feature(t,t.objects.towns),K=fc.features.filter(f=>f.properties.COUNTYNAME==="台北市");
const LON0=121.4572,LAT1=25.2102,KX=2400,KY=KX/Math.cos(25.085*Math.PI/180),PAD=10;
const P=([lo,la])=>[(lo-LON0)*KX+PAD,(LAT1-la)*KY+PAD];
const W=521,H=682;
const CORE=[];
function rings(f){const g=f.geometry;return (g.type==="Polygon"?[g.coordinates]:g.coordinates).map(p=>p.map(r=>r.map(P)));}
function area(r){let a=0;for(let i=0;i<r.length-1;i++)a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return a/2;}
function cen(r){let a=0,x=0,y=0;for(let i=0;i<r.length-1;i++){const c=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];a+=c;x+=(r[i][0]+r[i+1][0])*c;y+=(r[i][1]+r[i+1][1])*c;}return [x/(3*a),y/(3*a)];}
function simp(r,tol){const o=[r[0]];for(let i=1;i<r.length-1;i++){const q=o[o.length-1];if(Math.hypot(r[i][0]-q[0],r[i][1]-q[1])>=tol)o.push(r[i]);}o.push(r[r.length-1]);return o;}
function entry(f,tf,tol,extra){
  let polys=rings(f).map(p=>p.map(r=>r.map(tf)));
  let big=null,ba=0,tot=0,d="";
  polys.forEach(p=>{const A=Math.abs(area(p[0]));tot+=A;if(A>ba){ba=A;big=p[0];}
    p.forEach(r=>{const s=simp(r,tol);if(s.length<4)return;d+="M"+s.map(q=>(+q[0].toFixed(1))+" "+(+q[1].toFixed(1))).join("L")+"Z";});});
  const c=cen(big);return Object.assign({c:"台北市",d:f.properties.TOWNNAME,p:d,x:Math.round(c[0]),y:Math.round(c[1]),a:Math.round(tot)},extra||{});
}
const list=K.map(f=>{const e=entry(f,q=>q,0.5);if(CORE.includes(e.d))e.a=Math.min(e.a,899);else e.a=Math.max(e.a,900);return e;}); // 市區各區的名字只標在放大圖；其他區都標名字
const deco="";
const out={w:W,h:H,kx:KX,ky:+KY.toFixed(4),lon0:LON0,lat1:LAT1,pad:PAD,list,deco};
fs.writeFileSync(process.argv[2],"/* 台北市 12 區界線，取自 npm 套件 taiwan-atlas 2021.9.20（內政部國土測繪中心開放資料），已簡化並換算成畫面座標；座標換算：x=(經度-"+LON0+")×"+KX+"+"+PAD+"；y=("+LAT1+"-緯度)×"+KY.toFixed(4)+"+"+PAD+"。 */\nwindow.TOWNS="+JSON.stringify(out)+";\n");
console.log(W,H,list.length,fs.statSync(process.argv[2]).size);
let s="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 "+W+" "+H+"' width='"+W+"' height='"+H+"'><rect width='100%' height='100%' fill='#fff'/>";
list.forEach(e=>{s+="<path d='"+e.p+"' fill='#8ab' fill-opacity='0.5' stroke='#fff' stroke-width='0.8'/>";});
list.forEach(e=>{if(e.a>=900)s+="<text x='"+e.x+"' y='"+(e.y+4)+"' font-size='11' text-anchor='middle'>"+e.d.replace(/區$/,"")+"</text>";});
s+="</svg>";fs.writeFileSync("preview.svg",s);
