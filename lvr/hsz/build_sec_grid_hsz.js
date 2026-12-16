// 竹竹苗(新竹市、新竹縣、苗栗縣)地段取樣點：taiwan-atlas 判斷點是否在鄉鎮內，依鄉鎮用不同間距(公尺)。輸出 [[經度,緯度],...]
// 由 build_sec_grid_ntp.js 改寫(2026-12-16)。用法：node build_sec_grid_hsz.js <輸出.json>(需要 npm 的 taiwan-atlas、topojson-client)
const fs=require("fs"),t=require("taiwan-atlas/towns-10t.json"),tj=require("topojson-client");
const CS=["新竹市","新竹縣","苗栗縣"],nm=s=>s.replace(/臺/g,"台");
const K=tj.feature(t,t.objects.towns).features.filter(f=>CS.includes(nm(f.properties.COUNTYNAME)));
const SP={};const G=(m,a)=>a.forEach(d=>SP[d]=m);
G(150,["新竹市東區","新竹市北區","新竹市香山區","新竹縣竹北市"]);
G(200,["新竹縣竹東鎮","新竹縣湖口鄉","新竹縣新豐鄉","苗栗縣頭份市","苗栗縣竹南鎮","苗栗縣苗栗市"]);
G(300,["新竹縣新埔鎮","新竹縣芎林鄉","新竹縣寶山鄉","苗栗縣後龍鎮","苗栗縣苑裡鎮","苗栗縣公館鄉"]);
G(450,["新竹縣關西鎮","新竹縣橫山鄉","新竹縣北埔鄉","新竹縣峨眉鄉","苗栗縣通霄鎮","苗栗縣造橋鄉","苗栗縣頭屋鄉","苗栗縣銅鑼鄉","苗栗縣三義鄉","苗栗縣西湖鄉","苗栗縣卓蘭鎮","苗栗縣三灣鄉"]);
G(700,["苗栗縣大湖鄉","苗栗縣獅潭鄉","苗栗縣南庄鄉"]);
G(1500,["新竹縣尖石鄉","新竹縣五峰鄉","苗栗縣泰安鄉"]);
function inRing(x,y,r){let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const [xi,yi]=r[i],[xj,yj]=r[j];if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;}return c;}
function inPoly(x,y,g){const ps=g.type==="Polygon"?[g.coordinates]:g.coordinates;return ps.some(p=>inRing(x,y,p[0])&&!p.slice(1).some(h=>inRing(x,y,h)));}
const out=[],per={};
K.forEach(f=>{const d=nm(f.properties.COUNTYNAME)+f.properties.TOWNNAME,m=SP[d];if(!m)throw d;const g=f.geometry;let b=[999,999,-999,-999];
  (g.type==="Polygon"?[g.coordinates]:g.coordinates).forEach(p=>p[0].forEach(([x,y])=>{b[0]=Math.min(b[0],x);b[1]=Math.min(b[1],y);b[2]=Math.max(b[2],x);b[3]=Math.max(b[3],y);}));
  const dy=m/111320,dx=m/(111320*Math.cos(24.6*Math.PI/180));let n=0;
  for(let y=Math.ceil(b[1]/dy)*dy;y<=b[3];y+=dy)for(let x=Math.ceil(b[0]/dx)*dx;x<=b[2];x+=dx)if(inPoly(x,y,g)){out.push([+x.toFixed(5),+y.toFixed(5)]);n++;}
  per[d]=n;});
fs.writeFileSync(process.argv[2],JSON.stringify(out));console.log(out.length,JSON.stringify(per));
