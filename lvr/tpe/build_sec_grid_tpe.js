// 台北地段取樣點：taiwan-atlas 判斷點是否在區內，依行政區用不同間距（公尺）。輸出 [[經度,緯度],...]
// 台北現行地段多是「段＋小段」，小段面積小，所以 12 區一律 100 公尺。
const fs=require("fs"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const K=tj.feature(t,t.objects.towns).features.filter(f=>f.properties.COUNTYNAME==="台北市");
const SP={};["中正區","大同區","中山區","松山區","大安區","萬華區","信義區","內湖區","南港區","文山區","士林區","北投區"].forEach(d=>SP[d]=100);
function inRing(x,y,r){let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const [xi,yi]=r[i],[xj,yj]=r[j];if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;}return c;}
function inPoly(x,y,g){const ps=g.type==="Polygon"?[g.coordinates]:g.coordinates;return ps.some(p=>inRing(x,y,p[0])&&!p.slice(1).some(h=>inRing(x,y,h)));}
const out=[],per={};
K.forEach(f=>{const d=f.properties.TOWNNAME,m=SP[d];if(!m)throw d;const g=f.geometry;let b=[999,999,-999,-999];
  (g.type==="Polygon"?[g.coordinates]:g.coordinates).forEach(p=>p[0].forEach(([x,y])=>{b[0]=Math.min(b[0],x);b[1]=Math.min(b[1],y);b[2]=Math.max(b[2],x);b[3]=Math.max(b[3],y);}));
  const dy=m/111320,dx=m/(111320*Math.cos(25.07*Math.PI/180));let n=0;
  for(let y=Math.ceil(b[1]/dy)*dy;y<=b[3];y+=dy)for(let x=Math.ceil(b[0]/dx)*dx;x<=b[2];x+=dx)if(inPoly(x,y,g)){out.push([+x.toFixed(5),+y.toFixed(5)]);n++;}
  per[d]=n;});
fs.writeFileSync(process.argv[2],JSON.stringify(out));console.log(out.length,JSON.stringify(per));
