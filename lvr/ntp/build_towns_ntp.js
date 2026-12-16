// 新北 29 區輪廓 → towns.js（主圖＋右下角核心市區放大圖：板橋、三重、中和、永和、新莊、蘆洲）。由 build_towns_tnn.js 改寫（2026-12-16）。中間空白是台北市。
// 用法：node build_towns_ntp.js towns.js [IX IY IW IH]
const fs=require("fs"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const fc=tj.feature(t,t.objects.towns),K=fc.features.filter(f=>f.properties.COUNTYNAME==="新北市");
const LON0=121.2827,LAT1=25.3003,KX=900,KY=KX/Math.cos(24.987*Math.PI/180),PAD=10;
const P=([lo,la])=>[(lo-LON0)*KX+PAD,(LAT1-la)*KY+PAD];
const W=900,H=642;
const CORE=["板橋區","三重區","中和區","永和區","新莊區","蘆洲區"];
function rings(f){const g=f.geometry;return (g.type==="Polygon"?[g.coordinates]:g.coordinates).map(p=>p.map(r=>r.map(P)));}
function area(r){let a=0;for(let i=0;i<r.length-1;i++)a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return a/2;}
function cen(r){let a=0,x=0,y=0;for(let i=0;i<r.length-1;i++){const c=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];a+=c;x+=(r[i][0]+r[i+1][0])*c;y+=(r[i][1]+r[i+1][1])*c;}return [x/(3*a),y/(3*a)];}
function simp(r,tol){const o=[r[0]];for(let i=1;i<r.length-1;i++){const q=o[o.length-1];if(Math.hypot(r[i][0]-q[0],r[i][1]-q[1])>=tol)o.push(r[i]);}o.push(r[r.length-1]);return o;}
function entry(f,tf,tol,extra){
  let polys=rings(f).map(p=>p.map(r=>r.map(tf)));
  let big=null,ba=0,tot=0,d="";
  polys.forEach(p=>{const A=Math.abs(area(p[0]));tot+=A;if(A>ba){ba=A;big=p[0];}
    p.forEach(r=>{const s=simp(r,tol);if(s.length<4)return;d+="M"+s.map(q=>(+q[0].toFixed(1))+" "+(+q[1].toFixed(1))).join("L")+"Z";});});
  const c=cen(big);return Object.assign({c:"新北市",d:f.properties.TOWNNAME,p:d,x:Math.round(c[0]),y:Math.round(c[1]),a:Math.round(tot)},extra||{});
}
const list=K.map(f=>{const e=entry(f,q=>q,0.5);if(CORE.includes(e.d))e.a=Math.min(e.a,899);else e.a=Math.max(e.a,900);return e;});
let b=[1e9,1e9,-1e9,-1e9];K.filter(f=>CORE.includes(f.properties.TOWNNAME)).forEach(f=>rings(f).forEach(p=>p[0].forEach(q=>{b[0]=Math.min(b[0],q[0]);b[1]=Math.min(b[1],q[1]);b[2]=Math.max(b[2],q[0]);b[3]=Math.max(b[3],q[1]);})));
const A=process.argv.slice(3).map(Number);
const IW=A[2]||220,IH=A[3]||200,IX=A.length?A[0]:W-IW-8,IY=A.length?A[1]:H-IH-8,Z=Math.min((IW-16)/(b[2]-b[0]),(IH-34)/(b[3]-b[1]));
const ox=IX+(IW-(b[2]-b[0])*Z)/2,oy=IY+26+((IH-34)-(b[3]-b[1])*Z)/2;
const tf=q=>[(q[0]-b[0])*Z+ox,(q[1]-b[1])*Z+oy];
K.filter(f=>CORE.includes(f.properties.TOWNNAME)).forEach(f=>{const e=entry(f,tf,0.6,{z:1});e.a=Math.max(e.a,900);list.push(e);});
const deco="<g pointer-events='none'><rect x='"+IX+"' y='"+IY+"' width='"+IW+"' height='"+IH+"' rx='6' fill='none' stroke='var(--line)' stroke-width='1'/><text x='"+(IX+IW/2)+"' y='"+(IY+17)+"' style='fill:var(--muted)'>市區放大("+Z.toFixed(1)+" 倍)</text>"+
 "<rect x='"+(b[0]-2).toFixed(1)+"' y='"+(b[1]-2).toFixed(1)+"' width='"+(b[2]-b[0]+4).toFixed(1)+"' height='"+(b[3]-b[1]+4).toFixed(1)+"' fill='none' stroke='var(--muted)' stroke-width='0.8' stroke-dasharray='3 3'/></g>";
const out={w:W,h:H,kx:KX,ky:+KY.toFixed(4),lon0:LON0,lat1:LAT1,pad:PAD,list,deco};
fs.writeFileSync(process.argv[2],"/* 新北市 29 區界線，取自 npm 套件 taiwan-atlas 2021.9.20（內政部國土測繪中心開放資料），已簡化並換算成畫面座標；list 最後 "+CORE.length+" 筆（z:1）是市區放大圖。座標換算：x=(經度-"+LON0+")×"+KX+"+"+PAD+"；y=("+LAT1+"-緯度)×"+KY.toFixed(4)+"+"+PAD+"。 */\nwindow.TOWNS="+JSON.stringify(out)+";\n");
console.log(W,H,"zoom",Z.toFixed(2),"core bbox",b.map(v=>v.toFixed(0)),"inset",IX,IY,IW,IH,list.length,fs.statSync(process.argv[2]).size);
let s="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 "+W+" "+H+"' width='"+W+"' height='"+H+"'><rect width='100%' height='100%' fill='#fff'/>";
list.forEach(e=>{s+="<path d='"+e.p+"' fill='#8ab' fill-opacity='0.5' stroke='#fff' stroke-width='0.8'/>";});
list.forEach(e=>{if(e.a>=900)s+="<text x='"+e.x+"' y='"+(e.y+4)+"' font-size='11' text-anchor='middle'>"+e.d.replace(/區$/,"")+"</text>";});
s+=deco.replace(/style='fill:var\(--muted\)'/,"font-size='11' text-anchor='middle' fill='#666'").replace(/var\(--line\)/g,"#999").replace(/var\(--muted\)/g,"#666")+"</svg>";fs.writeFileSync("preview.svg",s);
