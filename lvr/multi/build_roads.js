// 多縣市板主要道路(通用版，2026-12-16)：node build_roads.js <roads_raw.json（Overpass 回應）> <towns.js> <輸出 roads.js>
// 由新北版 build_roads_ntp.js 改寫(2026-12-16)，只改了檔頭說明；裁切範圍依 towns.js(新竹市、新竹縣、苗栗縣)。
// 輸出格式相同：window.ROADS={v:1,ts,r:[[等級,"x,y x,y"]],lb:[[等級,文字,x,y,是否街名]]}；等級 0 國道、1 快速道路、2 省道（primary）、3 市道／縣道（secondary）、4 次要幹道（tertiary）。
const fs=require('fs');global.window={};eval(fs.readFileSync(process.argv[3],'utf8'));const T=window.TOWNS;
const raw=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),ts=(raw.osm3s&&raw.osm3s.timestamp_osm_base||new Date().toISOString());
const CL={motorway:0,trunk:1,primary:2,secondary:3,tertiary:4};
const polys=T.list.filter(t=>!t.z).map(t=>{const rings=[];t.p.split('M').filter(Boolean).forEach(s=>{rings.push(s.replace(/Z/g,'').split('L').map(q=>q.trim().split(/[ ,]+/).map(Number)));});
  let b=[1e9,1e9,-1e9,-1e9];rings.forEach(r=>r.forEach(([x,y])=>{b=[Math.min(b[0],x),Math.min(b[1],y),Math.max(b[2],x),Math.max(b[3],y)]}));return {t,rings,b};});
function inRing(x,y,r){let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const [xi,yi]=r[i],[xj,yj]=r[j];if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;}return c;}
function townAt(x,y){for(const P of polys){if(x<P.b[0]||x>P.b[2]||y<P.b[1]||y>P.b[3])continue;let c=false;P.rings.forEach(r=>{if(inRing(x,y,r))c=!c;});if(c)return P.t;}return null;}
function dp(p,tol){if(p.length<3)return p;const keep=new Uint8Array(p.length);keep[0]=keep[p.length-1]=1;const st=[[0,p.length-1]];
  while(st.length){const [a,b]=st.pop();let md=0,mi=-1;const [x0,y0]=p[a],[x1,y1]=p[b],dx=x1-x0,dy=y1-y0,L=Math.hypot(dx,dy)||1e-9;
    for(let i=a+1;i<b;i++){const d=Math.abs(dy*(p[i][0]-x0)-dx*(p[i][1]-y0))/L;if(d>md){md=d;mi=i;}}
    if(md>tol){keep[mi]=1;st.push([a,mi],[mi,b]);}}
  return p.filter((_,i)=>keep[i]);}
// 換算＋裁切（先裁切再簡化，端點保持原座標才能首尾相接）
let segs=[];
raw.elements.forEach(e=>{if(e.type!=='way'||!e.geometry)return;const c=CL[e.tags&&e.tags.highway];if(c===undefined)return;
  const ref=(e.tags.ref||'').trim(),name=(e.tags.name||'').trim();
  const p=e.geometry.map(g=>[+(((g.lon-T.lon0)*T.kx+T.pad+(T.padLeft||0))).toFixed(1),+(((T.lat1-g.lat)*T.ky+T.pad)).toFixed(1)]);  // padLeft：主圖左邊留給放大框(2026-12-16)
  const ins=p.map(([x,y])=>!!townAt(x,y));
  let cur=[];for(let i=0;i<p.length;i++){const keep=ins[i]||ins[i-1]||ins[i+1];if(keep)cur.push(p[i]);else{if(cur.length>1)segs.push({c,ref,name,p:cur});cur=[];}}
  if(cur.length>1)segs.push({c,ref,name,p:cur});});
const key=s=>s.c+'|'+s.ref+'|'+s.name,pk=q=>q[0]+','+q[1];
const groups={};segs.forEach(s=>(groups[key(s)]=groups[key(s)]||[]).push(s));
let merged=[];
Object.values(groups).forEach(G=>{let L=G.map(s=>s.p.slice());let changed=true;
  while(changed){changed=false;const ends=new Map();
    L.forEach((p,i)=>{[pk(p[0]),pk(p[p.length-1])].forEach(k=>{if(!ends.has(k))ends.set(k,[]);ends.get(k).push(i);});});
    const used=new Set(),out=[];
    for(let i=0;i<L.length;i++){if(used.has(i))continue;let p=L[i];used.add(i);
      let grew=true;while(grew){grew=false;
        for(const [end,rev] of [[p[p.length-1],false],[p[0],true]]){const cand=(ends.get(pk(end))||[]).find(j=>!used.has(j));if(cand===undefined)continue;
          let q=L[cand];used.add(cand);changed=true;grew=true;
          if(!rev){ if(pk(q[0])!==pk(end))q=q.slice().reverse(); p=p.concat(q.slice(1)); }
          else { if(pk(q[q.length-1])!==pk(end))q=q.slice().reverse(); p=q.concat(p.slice(1)); }
          break;}}
      out.push(p);}
    L=out;}
  L.forEach(p=>merged.push({c:G[0].c,ref:G[0].ref,name:G[0].name,p:dp(p,G[0].c<=1?0.3:0.22)}));});
merged=merged.filter(s=>{let L=0;for(let i=1;i<s.p.length;i++)L+=Math.hypot(s.p[i][0]-s.p[i-1][0],s.p[i][1]-s.p[i-1][1]);s.L=L;return s.p.length>1&&L>=0.4;});
function lab(s){const r=s.ref.split(';')[0].trim();
  if(s.c===0)return r?'國'+r:'';if(s.c===1||s.c===2)return r?(/^\d/.test(r)?'台'+r:r):'';if(s.c===3)return r||'';return '';}
const LB=[];
merged.forEach(s=>{const t=lab(s);let nm=(s.c>=2&&s.name)?s.name.split(';')[0]:'';if(/橋$|匝道|交流道|隧道$/.test(nm))nm='';
  [[t,10,0],[nm,45,1]].forEach(([txt,step,isNm])=>{if(!txt)return;let acc=step/2;
    for(let i=1;i<s.p.length;i++){const [x0,y0]=s.p[i-1],[x1,y1]=s.p[i];const d=Math.hypot(x1-x0,y1-y0);
      while(acc<=d){const f=acc/d,x=x0+(x1-x0)*f,y=y0+(y1-y0)*f;
        LB.push([isNm?Math.max(s.c,2):s.c,txt,+x.toFixed(1),+y.toFixed(1),isNm]);acc+=step;}
      acc-=d;}});});
merged.forEach(s=>{if(!(s.c>=2&&s.name)||/橋$|匝道|交流道|隧道$/.test(s.name)||s.L<2.5)return;const m=s.p[Math.floor(s.p.length/2)];
  const nm=s.name.split(';')[0];if(LB.some(l=>l[4]===1&&l[1]===nm&&Math.hypot(l[2]-m[0],l[3]-m[1])<12))return;LB.push([Math.max(s.c,2),nm,m[0],m[1],1]);});
const R=merged.map(s=>[s.c,s.p.map(q=>q[0]+','+q[1]).join(' ')]);
const cnt=[0,0,0,0,0];R.forEach(r=>cnt[r[0]]++);
const out='/* '+[...new Set(T.list.map(t=>t.c))].join('、')+'主要道路（國道、快速道路、省道、市道／縣道、次要幹道），資料 © OpenStreetMap 貢獻者（ODbL），'+ts.slice(0,10)+' 取得，已簡化、換算成畫面座標並裁切到這些縣市。行情板的地段行情圖用；道路很少變動，不需每季更新。 */\nwindow.ROADS='+JSON.stringify({v:1,ts:ts.slice(0,10),r:R,lb:LB})+';\n';
fs.writeFileSync(process.argv[4],out);
console.log('ways',raw.elements.length,'segs',segs.length,'merged',R.length,'cnt',cnt,'labels',LB.length,'names',LB.filter(l=>l[4]).length,'bytes',Buffer.byteLength(out));
