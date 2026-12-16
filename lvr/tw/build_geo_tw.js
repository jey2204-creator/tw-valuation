// 全台總覽頁的地圖 → geo.js。用法：node build_geo_tw.js geo.js
// 1) 縣市圖(22 縣市；金門、連江放左上角的小框，澎湖在原位) 2) 各縣市的鄉鎮市區輪廓(全域座標，頁面依縣市範圍放大)
// 界線取自 npm 套件 taiwan-atlas 2021.9.20(內政部國土測繪中心開放資料)。
const fs=require("fs"),tj=require("topojson-client");
const T=require("taiwan-atlas/towns-10t.json"),C=require("taiwan-atlas/counties-10t.json");
const towns=tj.feature(T,T.objects.towns).features,counties=tj.feature(C,C.objects.counties).features;
const nm=s=>String(s).replace(/臺/g,"台");
const polys=f=>(f.geometry.type==="Polygon"?[f.geometry.coordinates]:f.geometry.coordinates);
function area(r){let a=0;for(let i=0;i<r.length-1;i++)a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return a/2;}
function cen(r){let a=0,x=0,y=0;for(let i=0;i<r.length-1;i++){const c=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];a+=c;x+=(r[i][0]+r[i+1][0])*c;y+=(r[i][1]+r[i+1][1])*c;}return a?[x/(3*a),y/(3*a)]:r[0];}
function simp(r,tol){const o=[r[0]];for(let i=1;i<r.length-1;i++){const q=o[o.length-1];if(Math.hypot(r[i][0]-q[0],r[i][1]-q[1])>=tol)o.push(r[i]);}o.push(r[r.length-1]);return o;}
// 排除離本島太遠的小島(東沙、南沙、釣魚台、烏坵)，不然範圍會被拉得很大
const keep=(county,r)=>{const [lo,la]=r[0];if(lo<118||lo>122.2||la<21.5)return false;if(county==="金門縣"&&lo>118.6)return false;return true;};
function shape(f,county,tf,tol,minA,dp){
  let d="",big=null,ba=0,bb=[1e9,1e9,-1e9,-1e9];
  polys(f).forEach(p=>{if(!keep(county,p[0]))return;const R=p.map(r=>r.map(tf));const A=Math.abs(area(R[0]));if(A<minA)return;
    if(A>ba){ba=A;big=R[0];}
    R[0].forEach(q=>{bb[0]=Math.min(bb[0],q[0]);bb[1]=Math.min(bb[1],q[1]);bb[2]=Math.max(bb[2],q[0]);bb[3]=Math.max(bb[3],q[1]);});
    R.forEach((r,i)=>{if(i&&Math.abs(area(r))<minA)return;const s=simp(r,tol);if(s.length<4)return;d+="M"+s.map(q=>(+q[0].toFixed(dp))+" "+(+q[1].toFixed(dp))).join("L")+"Z";});});
  if(!big)return null;const c=cen(big);return {p:d,x:+c[0].toFixed(dp),y:+c[1].toFixed(dp),bb};
}
/* 1) 縣市圖 */
const W=620,H=830,LON0=119.25,LAT1=25.34,KX=215,KY=KX/Math.cos(23.6*Math.PI/180),PAD=6;
const P=([lo,la])=>[(lo-LON0)*KX+PAD,(LAT1-la)*KY+PAD];
function inset(county,box,title){ // 把整個縣放進小框
  const f=counties.find(f=>nm(f.properties.COUNTYNAME)===county);let b=[1e9,1e9,-1e9,-1e9];
  polys(f).forEach(p=>{if(!keep(county,p[0]))return;p[0].forEach(q=>{b[0]=Math.min(b[0],q[0]);b[1]=Math.min(b[1],q[1]);b[2]=Math.max(b[2],q[0]);b[3]=Math.max(b[3],q[1]);});});
  const ky=1/Math.cos((b[1]+b[3])/2*Math.PI/180),w=b[2]-b[0],h=(b[3]-b[1])*ky,Z=Math.min((box[2]-16)/w,(box[3]-30)/h);
  const ox=box[0]+(box[2]-w*Z)/2,oy=box[1]+22+((box[3]-30)-h*Z)/2;
  return {tf:([lo,la])=>[(lo-b[0])*Z+ox,(b[3]-la)*ky*Z+oy],deco:"<rect x='"+box[0]+"' y='"+box[1]+"' width='"+box[2]+"' height='"+box[3]+"' rx='6' fill='none' stroke='var(--line)'/><text x='"+(box[0]+box[2]/2)+"' y='"+(box[1]+15)+"' text-anchor='middle' style='fill:var(--muted)'>"+title+"</text>"};
}
const INS={"連江縣":inset("連江縣",[8,8,128,128],"連江(馬祖)"),"金門縣":inset("金門縣",[144,8,128,128],"金門")};
const clist=[];let deco="<g pointer-events='none'>";
counties.forEach(f=>{const c=nm(f.properties.COUNTYNAME),I=INS[c];const s=shape(f,c,I?I.tf:P,I?0.25:0.7,I?0.03:2.5,1);
  clist.push({c,p:s.p,x:Math.round(s.x),y:Math.round(s.y),i:I?1:0});if(I)deco+=I.deco;});
deco+="</g>";
/* 2) 鄉鎮市區(全域座標) */
const GX=1000,GLON=118,GLAT=26.5;
const G=([lo,la])=>[(lo-GLON)*GX,(GLAT-la)*GX/Math.cos(la*0+23.9*Math.PI/180)];
const byC={};towns.forEach(f=>{const c=nm(f.properties.COUNTYNAME);(byC[c]=byC[c]||[]).push(f);});
const tlist=[],cbox={};
Object.keys(byC).forEach(c=>{
  let b=[1e9,1e9,-1e9,-1e9];byC[c].forEach(f=>polys(f).forEach(p=>{if(!keep(c,p[0]))return;p[0].forEach(q0=>{const q=G(q0);b[0]=Math.min(b[0],q[0]);b[1]=Math.min(b[1],q[1]);b[2]=Math.max(b[2],q[0]);b[3]=Math.max(b[3],q[1]);});}));
  const size=Math.max(b[2]-b[0],b[3]-b[1]),tol=size/420,minA=tol*tol*0.3,dp=size<300?2:1;
  cbox[c]=b.map(v=>+v.toFixed(1));
  byC[c].forEach(f=>{const s=shape(f,c,G,tol,minA,dp);if(!s){console.error("no shape",c,f.properties.TOWNNAME);return;}
    tlist.push({c,d:nm(f.properties.TOWNNAME),p:s.p,x:s.x,y:s.y});});
});
const out={w:W,h:H,counties:clist,deco,towns:tlist,cbox};
fs.writeFileSync(process.argv[2],"/* 全台總覽頁地圖：縣市與鄉鎮市區界線，取自 npm 套件 taiwan-atlas 2021.9.20(內政部國土測繪中心開放資料)，已簡化並換算成畫面座標。東沙、南沙、釣魚台、烏坵沒有畫。 */\nwindow.TWGEO="+JSON.stringify(out)+";\n");
console.log("counties",clist.length,"towns",tlist.length,"bytes",fs.statSync(process.argv[2]).size);
let s="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 "+W+" "+H+"' width='"+W+"' height='"+H+"'><rect width='100%' height='100%' fill='#fff'/>";
clist.forEach(e=>{s+="<path d='"+e.p+"' fill='#8ab' fill-opacity='0.5' stroke='#fff' stroke-width='0.8'/><text x='"+e.x+"' y='"+(e.y+4)+"' font-size='10' text-anchor='middle'>"+e.c.slice(0,2)+"</text>";});
s+=deco.replace(/style='fill:var\(--muted\)'/g,"font-size='11' fill='#666'").replace(/var\(--line\)/g,"#999")+"</svg>";fs.writeFileSync("preview_c.svg",s);
function prev(c){const b=cbox[c],m=(Math.max(b[2]-b[0],b[3]-b[1]))*0.04;let s="<svg xmlns='http://www.w3.org/2000/svg' viewBox='"+(b[0]-m)+" "+(b[1]-m)+" "+(b[2]-b[0]+2*m)+" "+(b[3]-b[1]+2*m)+"' width='600'><rect x='-9999' y='-9999' width='99999' height='99999' fill='#fff'/>";
  const fs2=(b[2]-b[0]+2*m)/55;tlist.filter(t=>t.c===c).forEach(e=>{s+="<path d='"+e.p+"' fill='#8ab' fill-opacity='0.5' stroke='#fff' stroke-width='"+fs2/12+"'/><text x='"+e.x+"' y='"+e.y+"' font-size='"+fs2+"' text-anchor='middle'>"+e.d.slice(0,2)+"</text>";});return s+"</svg>";}
["屏東縣","嘉義市","連江縣","新竹縣"].forEach((c,i)=>fs.writeFileSync("preview_t"+i+".svg",prev(c)));
