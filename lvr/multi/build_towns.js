// 多縣市板的鄉鎮市區輪廓 → towns.js：node build_towns.js <板代號> <輸出 towns.js> [預覽.svg](需要 npm 的 taiwan-atlas、topojson-client)
// 由 build_towns_hsz.js 改成通用版(2026-12-16)：鄉鎮名照內政部原字(例如屏東縣「霧臺鄉」，成交資料也是這樣寫，不能改成「台」)；範圍自動抓，寬度最多 800、高度最多 760。很小的離島(面積不到 0.5 平方單位)不畫。
// boards.json 的 townRename：地圖檔與成交資料寫法不同的鄉鎮名(例如成交資料寫「台東市」、地圖檔是「臺東市」)。
// 放大圖(boards.json 的 inset 或 insets，選填)：
//   一般(基宜的基隆市)：主圖上這個縣市的鄉鎮不標名字(a≤899)，另在 box 裡畫放大版(z:1，標名字)。
//   only:true(花東離島的澎湖、金門、連江)：這個縣市不畫在主圖、不算進主圖範圍，只畫在 box 裡(z:2，標名字)；
//     換算參數存在 TOWNS.ins[縣市]=[b0,b1,Z,ox,oy]，build_secs.js 用它把地段位置換到放大框裡。padLeft＝主圖左邊留給放大框的寬度。
// 頁面要配合：地圖兩邊都畫選取框、畫 T.deco，地段行情圖只用 z 不是 1 的項目(patch_index.py 會依設定自動改)。
const fs=require("fs"),path=require("path"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const B=JSON.parse(fs.readFileSync(path.join(__dirname,"boards.json"),"utf8"))[process.argv[2]];if(!B)throw "boards.json 沒有 "+process.argv[2];
const CS=B.counties,nm=s=>s.replace(/臺/g,"台"),INS=B.insets||(B.inset?[B.inset]:[]),ONLY=INS.filter(i=>i.only).map(i=>i.county);
const K=tj.feature(t,t.objects.towns).features.filter(f=>CS.includes(nm(f.properties.COUNTYNAME)));
const polys=f=>(f.geometry.type==="Polygon"?[f.geometry.coordinates]:f.geometry.coordinates);
const keep=(c,r)=>{const [lo,la]=r[0];if(lo<118||lo>122.2||la<21.5)return false;if(c==="金門縣"&&lo>118.6)return false;return true;}; // 東沙、南沙、釣魚台、烏坵不畫
const MAIN=K.filter(f=>!ONLY.includes(nm(f.properties.COUNTYNAME)));
let bb=[999,999,-999,-999];MAIN.forEach(f=>polys(f).forEach(p=>{if(!keep(nm(f.properties.COUNTYNAME),p[0]))return;p[0].forEach(([x,y])=>{bb[0]=Math.min(bb[0],x);bb[1]=Math.min(bb[1],y);bb[2]=Math.max(bb[2],x);bb[3]=Math.max(bb[3],y);});}));
const latm=(bb[1]+bb[3])/2,cosl=Math.cos(latm*Math.PI/180),PAD=10,PL=B.padLeft||0;
const KX=Math.floor(Math.min(780/(bb[2]-bb[0]),740*cosl/(bb[3]-bb[1]))),KY=KX/cosl,LON0=+(bb[0]).toFixed(4),LAT1=+(bb[3]).toFixed(4);
const P=([lo,la])=>[(lo-LON0)*KX+PAD+PL,(LAT1-la)*KY+PAD];
const W=Math.ceil((bb[2]-LON0)*KX+2*PAD+PL),H=Math.max(Math.ceil((LAT1-bb[1])*KY+2*PAD),...INS.map(i=>i.box[1]+i.box[3]+8));
function area(r){let a=0;for(let i=0;i<r.length-1;i++)a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return a/2;}
function cen(r){let a=0,x=0,y=0;for(let i=0;i<r.length-1;i++){const c=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];a+=c;x+=(r[i][0]+r[i+1][0])*c;y+=(r[i][1]+r[i+1][1])*c;}return [x/(3*a),y/(3*a)];}
function simp(r,tol){const o=[r[0]];for(let i=1;i<r.length-1;i++){const q=o[o.length-1];if(Math.hypot(r[i][0]-q[0],r[i][1]-q[1])>=tol)o.push(r[i]);}o.push(r[r.length-1]);return o;}
function entry(f,tf,minA,tol,extra){const c0=nm(f.properties.COUNTYNAME);let big=null,ba=0,tot=0,d="";
  polys(f).forEach(p=>{if(!keep(c0,p[0]))return;const R=p.map(r=>r.map(tf)),A=Math.abs(area(R[0]));if(A<minA)return;tot+=A;if(A>ba){ba=A;big=R[0];}
    R.forEach(r=>{const s=simp(r,tol);if(s.length<4)return;d+="M"+s.map(q=>(+q[0].toFixed(1))+" "+(+q[1].toFixed(1))).join("L")+"Z";});});
  if(!big){console.error("沒有畫：",c0+f.properties.TOWNNAME);return null;}
  const c=cen(big);return Object.assign({c:c0,d:(B.townRename||{})[f.properties.TOWNNAME]||f.properties.TOWNNAME,p:d,x:Math.round(c[0]),y:Math.round(c[1]),a:Math.max(900,Math.round(tot)),_a:Math.round(tot)},extra||{});}
const list=[];MAIN.forEach(f=>{const e=entry(f,P,0.5,0.5);if(e)list.push(e);});
list.sort((a,b)=>CS.indexOf(a.c)-CS.indexOf(b.c));
const small=list.filter(e=>e._a<500).map(e=>e.d+":"+e._a);
let deco="";const ins={};
INS.forEach(IN=>{const [IX,IY,IW,IH]=IN.box,F=K.filter(f=>nm(f.properties.COUNTYNAME)===IN.county);
  let b=[1e9,1e9,-1e9,-1e9];F.forEach(f=>polys(f).forEach(p=>{if(!keep(IN.county,p[0]))return;const R=p[0].map(P);if(!IN.only&&Math.abs(area(R))<5)return;R.forEach(q=>{b[0]=Math.min(b[0],q[0]);b[1]=Math.min(b[1],q[1]);b[2]=Math.max(b[2],q[0]);b[3]=Math.max(b[3],q[1]);});}));
  const Z=Math.min((IW-16)/(b[2]-b[0]),(IH-34)/(b[3]-b[1])),ox=IX+(IW-(b[2]-b[0])*Z)/2,oy=IY+26+((IH-34)-(b[3]-b[1])*Z)/2;
  const tf=q=>{const p=P(q);return [(p[0]-b[0])*Z+ox,(p[1]-b[1])*Z+oy];};
  if(!IN.only)list.forEach(e=>{if(e.c===IN.county)e.a=Math.min(e.a,899);});
  else ins[IN.county]=[+b[0].toFixed(3),+b[1].toFixed(3),+Z.toFixed(5),+ox.toFixed(3),+oy.toFixed(3)];
  F.forEach(f=>{const e=entry(f,tf,IN.only?0.3:3,0.6,{z:IN.only?2:1});if(e){e.a=900;list.push(e);}});
  deco+="<rect x='"+IX+"' y='"+IY+"' width='"+IW+"' height='"+IH+"' rx='6' fill='none' stroke='var(--line)' stroke-width='1'/><text x='"+(IX+IW/2)+"' y='"+(IY+17)+"' style='fill:var(--muted)'>"+(IN.title||IN.county)+(IN.only?"":"("+Z.toFixed(1)+" 倍)")+"</text>";
  if(!IN.only)deco+="<rect x='"+(b[0]-2).toFixed(1)+"' y='"+(b[1]-2).toFixed(1)+"' width='"+(b[2]-b[0]+4).toFixed(1)+"' height='"+(b[3]-b[1]+4).toFixed(1)+"' fill='none' stroke='var(--muted)' stroke-width='0.8' stroke-dasharray='3 3'/>";
  console.log("inset",IN.county,IN.only?"only":"","zoom",Z.toFixed(2),"km≈",(KX*Z/(111.32*cosl)).toFixed(1));});
if(deco)deco="<g pointer-events='none'>"+deco+"</g>";
list.forEach(e=>delete e._a);
const out={w:W,h:H,kx:KX,ky:+KY.toFixed(4),lon0:LON0,lat1:LAT1,pad:PAD,list};if(PL)out.padLeft=PL;if(deco)out.deco=deco;if(Object.keys(ins).length)out.ins=ins;
fs.writeFileSync(process.argv[3],"/* 鄉鎮市區界線("+CS.join("、")+")，取自 npm 套件 taiwan-atlas 2021.9.20(內政部國土測繪中心開放資料)，已簡化並換算成畫面座標。行情板的地圖用。座標換算：x=(經度-"+LON0+")×"+KX+"+"+(PAD+PL)+"；y=("+LAT1+"-緯度)×"+KY.toFixed(4)+"+"+PAD+(Object.keys(ins).length?"；放大框裡的縣市另見 ins":"")+"。 */\nwindow.TOWNS="+JSON.stringify(out)+";\n");
console.log(W,H,"kx",KX,"km≈",(KX/(111.32*cosl)).toFixed(2),"towns",list.length,"bytes",fs.statSync(process.argv[3]).size,"bbox",bb.map(v=>v.toFixed(3)).join(","),"small",small.join(" "));
if(process.argv[4]){const col=["#8ab","#9c9","#e99","#cc8","#b9d","#9cc"];let s="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 "+W+" "+H+"' width='"+W+"' height='"+H+"'><rect width='100%' height='100%' fill='#fff'/>";
  list.forEach(e=>{s+="<path d='"+e.p+"' fill='"+col[CS.indexOf(e.c)%6]+"' fill-opacity='0.5' stroke='#fff' stroke-width='0.8'/>";});
  list.forEach(e=>{if(e.a>=900)s+="<text x='"+e.x+"' y='"+(e.y+4)+"' font-size='11' text-anchor='middle'>"+e.d.replace(/[鄉鎮市區]$/,"")+"</text>";});
  s+=deco.replace(/style='fill:var\(--muted\)'/g,"font-size='11' text-anchor='middle' fill='#666'").replace(/var\(--line\)/g,"#999").replace(/var\(--muted\)/g,"#666");fs.writeFileSync(process.argv[4],s+"</svg>");}
