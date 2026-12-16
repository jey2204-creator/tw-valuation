// 新北地段取樣點：taiwan-atlas 判斷點是否在區內，依行政區用不同間距（公尺）。輸出 [[經度,緯度],...]
// 由 build_sec_grid_tpe.js 改寫（2026-12-16）。核心市區 100 公尺、近郊 150～200、山區與海岸 300、烏來 1,000。
const fs=require("fs"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const K=tj.feature(t,t.objects.towns).features.filter(f=>f.properties.COUNTYNAME==="新北市");
const SP={};const G=(m,a)=>a.forEach(d=>SP[d+"區"]=m);G(100,["板橋","三重","中和","永和","新莊","蘆洲"]);G(150,["土城","樹林","泰山","五股","鶯歌","林口","汐止"]);G(200,["新店","淡水","三峽","八里"]);G(300,["深坑","三芝","石門","金山","萬里","瑞芳","貢寮","雙溪","平溪","石碇","坪林"]);G(1000,["烏來"]);
function inRing(x,y,r){let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const [xi,yi]=r[i],[xj,yj]=r[j];if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;}return c;}
function inPoly(x,y,g){const ps=g.type==="Polygon"?[g.coordinates]:g.coordinates;return ps.some(p=>inRing(x,y,p[0])&&!p.slice(1).some(h=>inRing(x,y,h)));}
const out=[],per={};
K.forEach(f=>{const d=f.properties.TOWNNAME,m=SP[d];if(!m)throw d;const g=f.geometry;let b=[999,999,-999,-999];
  (g.type==="Polygon"?[g.coordinates]:g.coordinates).forEach(p=>p[0].forEach(([x,y])=>{b[0]=Math.min(b[0],x);b[1]=Math.min(b[1],y);b[2]=Math.max(b[2],x);b[3]=Math.max(b[3],y);}));
  const dy=m/111320,dx=m/(111320*Math.cos(24.99*Math.PI/180));let n=0;
  for(let y=Math.ceil(b[1]/dy)*dy;y<=b[3];y+=dy)for(let x=Math.ceil(b[0]/dx)*dx;x<=b[2];x+=dx)if(inPoly(x,y,g)){out.push([+x.toFixed(5),+y.toFixed(5)]);n++;}
  per[d]=n;});
fs.writeFileSync(process.argv[2],JSON.stringify(out));console.log(out.length,JSON.stringify(per));
