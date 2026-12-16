// 多縣市板的地段取樣點：node build_sec_grid.js <板代號> <輸出.json>(需要 npm 的 taiwan-atlas、topojson-client)
// 由 build_sec_grid_hsz.js 改成通用版(2026-12-16)：縣市與各鄉鎮的間距(公尺)寫在 boards.json 的 grid。輸出 [[經度,緯度],...]
const fs=require("fs"),path=require("path"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const B=JSON.parse(fs.readFileSync(path.join(__dirname,"boards.json"),"utf8"))[process.argv[2]];if(!B)throw "boards.json 沒有 "+process.argv[2];
const nm=s=>s.replace(/臺/g,"台"),K=tj.feature(t,t.objects.towns).features.filter(f=>B.counties.includes(nm(f.properties.COUNTYNAME)));
function inRing(x,y,r){let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const [xi,yi]=r[i],[xj,yj]=r[j];if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;}return c;}
function inPoly(x,y,g){const ps=g.type==="Polygon"?[g.coordinates]:g.coordinates;return ps.some(p=>inRing(x,y,p[0])&&!p.slice(1).some(h=>inRing(x,y,h)));}
const out=[],per={},used={};
K.forEach(f=>{const d=nm(f.properties.COUNTYNAME)+nm(f.properties.TOWNNAME),m=B.grid.t[d]||B.grid.d;used[d]=1;const g=f.geometry;let b=[999,999,-999,-999];
  (g.type==="Polygon"?[g.coordinates]:g.coordinates).forEach(p=>p[0].forEach(([x,y])=>{b[0]=Math.min(b[0],x);b[1]=Math.min(b[1],y);b[2]=Math.max(b[2],x);b[3]=Math.max(b[3],y);}));
  const dy=m/111320,dx=m/(111320*Math.cos((b[1]+b[3])/2*Math.PI/180));let n=0;
  for(let y=Math.ceil(b[1]/dy)*dy;y<=b[3];y+=dy)for(let x=Math.ceil(b[0]/dx)*dx;x<=b[2];x+=dx)if(inPoly(x,y,g)){out.push([+x.toFixed(5),+y.toFixed(5)]);n++;}
  per[d]=m+"m:"+n;});
const bad=Object.keys(B.grid.t).filter(k=>!used[k]);if(bad.length)throw "boards.json 的 grid 有對不到的鄉鎮："+bad.join("、");
fs.writeFileSync(process.argv[3],JSON.stringify(out));console.log(out.length,K.length,"towns",JSON.stringify(per));
