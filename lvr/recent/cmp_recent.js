/* 比較線上與新的 recent.js。用法:node cmp_recent.js <線上 recent.js(可以不存在)> <新 recent.js>
   印出一行 JSON:{act:"publish"|"same"|"older", ...}。same＝除了產生日期以外完全相同;older＝同一個季別基準下，新檔的期數比線上少、或最新成交日比線上早(不發布)。 */
const fs=require('fs');const ld=p=>{const w={};new Function('window',fs.readFileSync(p,'utf8'))(w);return w.RECENTB;};
const N=ld(process.argv[3]);let O=null;try{if(fs.existsSync(process.argv[2]))O=ld(process.argv[2]);}catch(e){}
const mx=B=>B.rows.reduce((m,a)=>Math.max(m,a[7]),0),lp=B=>B.periods.length?B.periods[B.periods.length-1].pub:'';
const info={rows:N.rows.length,maxDate:mx(N),lastPub:lp(N),regTo:N.regTo,base:N.base};
if(!O){console.log(JSON.stringify(Object.assign({act:'publish',why:'線上沒有'},info)));process.exit(0);}
const strip=B=>JSON.stringify(Object.assign({},B,{asof:''}));
if(strip(O)===strip(N)){console.log(JSON.stringify(Object.assign({act:'same'},info)));process.exit(0);}
if(O.base===N.base&&((lp(N)<lp(O))||(lp(N)===lp(O)&&N.rows.length<O.rows.length*0.98)||mx(N)<mx(O)&&lp(N)<=lp(O))){console.log(JSON.stringify(Object.assign({act:'older',oldRows:O.rows.length,oldLastPub:lp(O),oldMaxDate:mx(O)},info)));process.exit(0);}
console.log(JSON.stringify(Object.assign({act:'publish',oldRows:O.rows.length,oldLastPub:lp(O)},info)));
