// 列出成交資料裡對不到 secs.js 位置的地段：node need.js <data.js 所在資料夾> <secs.js> <輸出 need.json>
const fs=require("fs");global.window={};fs.readdirSync(process.argv[2]).filter(f=>/^data\d*\.js$/.test(f)).sort().forEach(f=>eval(fs.readFileSync(process.argv[2]+"/"+f,"utf8")));eval(fs.readFileSync(process.argv[3],"utf8"));
const B=window.BUILTIN,D=B.dict,cen=window.SECS.cen,nm=s=>s.replace(/臺/g,"台"),cnt={},tot={n:0,hit:0,par:0};
const par=s=>s.slice(0,s.indexOf("段")+1);const pk={};Object.keys(cen).forEach(k=>{const p=k.split("|");pk[p.slice(0,-1).join("|")+"|"+par(p[p.length-1])]=1;});
B.rows.forEach(r=>{const si=r[18];if(si==null||si<0)return;const c=D.c[r[1]],d=D.d[r[2]],s=D.s[si];tot.n++;const k=nm(c+"|"+d+"|"+s);if(cen[k]){tot.hit++;return;}
  if(pk[nm(c+"|"+d)+"|"+par(nm(s))])tot.par++;const q=c+"|"+d+"|"+s;cnt[q]=(cnt[q]||0)+1;});
const L=Object.keys(cnt).sort((a,b)=>cnt[b]-cnt[a]);fs.writeFileSync(process.argv[4],JSON.stringify(L.map(k=>k.split("|"))));
console.log(JSON.stringify(tot),"pct",(tot.hit/tot.n*100).toFixed(2),"missing sections",L.length,L.slice(0,25).map(k=>k+":"+cnt[k]).join(" "));
