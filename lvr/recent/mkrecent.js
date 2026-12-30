/* 每 10 天資料 → recent.js(2026-12-29;同日改成 12 個台灣板通用)。
   用法:node mkrecent.js <板的 build 腳本> <每季 main.json> <每季 land.json> <每 10 天 main.json> <每 10 天 land.json> <每 10 天 summary.json> <線上 data.js> <輸出 recent.js> [--codes=IQP] [--force]
   - 線上 data.js 有分段(data2.js、data3.js…)時，同一個資料夾裡的分段會一起讀。
   - --codes:每 10 天的檔是全台一起抓的，用這個參數只取這個板的縣市代碼(不給就全部都用)。
   做法:
   1 先只用每季原始檔跑一次 build 腳本，結果要和線上 data*.js 逐位元組相同(確認腳本與原始檔就是產生線上資料的那一份)。
   2 把「每季原始檔＋每 10 天各期(併成下一季的假季別)＋比行情板新的每季檔」一起交給 build 腳本(加 --force，只借用它的解析與跨筆邏輯:
     分區判定、地段、車位坪數推估、預售轉約分組)，挑出線上沒有的成交，輸出 window.RECENTB(格式和 BUILTIN 相同，多 pb、gp、periods 等)。
   build 腳本的每季筆數門檻不適用，檢查改在這裡做;不通過就不輸出(--force 只供試算)。「RECENTB」這個字串要保留。 */
"use strict";
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const FORCE=process.argv.includes('--force');let CODES='',PJB='',BCF='';
const A=process.argv.slice(2).filter(x=>{if(x==='--force')return false;const m=/^--codes=([A-Za-z]+)$/.exec(x);if(m){CODES=m[1].toUpperCase();return false;}let n=/^--pjres=(.+)$/.exec(x);if(n){PJB=n[1];return false;}n=/^--buildcase=(.+)$/.exec(x);if(n){BCF=n[1];return false;}return true;});
function fail(m){console.log(JSON.stringify({ok:false,error:m}));process.exit(1);}
if(A.length<8)fail('用法:node mkrecent.js <build.js> <main.json> <land.json> <recent main.json> <recent land.json> <recent summary.json> <data.js> <recent.js> [--codes=IQP]');
const [BUILD,BM,BL,RM,RL,RS,DATAJS,OUT]=A;
const rd=p=>JSON.parse(fs.readFileSync(p,'utf8'));
let base,bland,rmain,rland,rsum;try{base=rd(BM);bland=rd(BL);rmain=rd(RM);rland=rd(RL);rsum=rd(RS);}catch(e){fail('讀不到輸入檔:'+e.message);}
if(!rsum.ok)fail('每 10 天抓檔的 summary 不是 ok');
if(CODES){const keep=k=>{const m=/_([A-Z])_lvr_land_/.exec(k);return m&&CODES.indexOf(m[1])>=0;};
  [rmain,rland].forEach(o=>{Object.keys(o).forEach(k=>{if(!keep(k))delete o[k];});});}
const sNum=s=>{const q=s.split('S');return (+q[0])*4+(+q[1]);},sOf=n=>{const y=Math.floor((n-1)/4);return y+'S'+(n-y*4);};
const label=s=>{const q=s.split('S');return q[0]+'年第'+q[1]+'季';};
let baseMax=0;Object.keys(base).forEach(k=>{const m=/^(\d+S\d)_[A-Z]_lvr_land_A\.csv$/.exec(k);if(m)baseMax=Math.max(baseMax,sNum(m[1]));});
if(!baseMax)fail('每季 main.json 裡沒有成屋檔');
/* 比行情板新的每季檔(官方已發布、行情板還沒更新) */
const extra={};Object.keys(rmain).forEach(k=>{const m=/^(\d+S\d)_/.exec(k);if(m)extra[m[1]]=1;});
const extraList=Object.keys(extra).sort((a,b)=>sNum(a)-sNum(b));
extraList.forEach((s,i)=>{if(sNum(s)!==baseMax+1+i)fail('多抓的每季檔 '+s+' 沒有接在 '+sOf(baseMax)+' 後面');});
const realMax=baseMax+extraList.length,pseudo=sOf(realMax+1);
/* 每季檔涵蓋「那一季裡發布的期數」:發布日不晚於最後一個每季檔季末的期數不用 */
const qEnd=n=>{const s=sOf(n).split('S');return String((+s[0]+1911)*10000+(+s[1])*3*100+31);};
const cut=extraList.length?qEnd(realMax):'0';
const pubs={};Object.keys(rmain).forEach(k=>{const m=/^p(\d{8})_/.exec(k);if(m)pubs[m[1]]=1;});
(rsum.periods||[]).forEach(p=>{pubs[p.pub]=1;});
const pubAll=Object.keys(pubs).sort(),pubUse=pubAll.filter(p=>p>cut),pubDrop=pubAll.filter(p=>p<=cut);
function parseCSV(text){const rows=[];let row=[],f="",q=false;for(let i=0;i<text.length;i++){const c=text[i];if(q){if(c==='"'){if(text[i+1]==='"'){f+='"';i++;}else q=false;}else f+=c;}else if(c==='"')q=true;else if(c===','){row.push(f);f="";}else if(c==='\n'){row.push(f);f="";rows.push(row);row=[];}else if(c!=='\r')f+=c;}if(f!==""||row.length){row.push(f);rows.push(row);}return rows;}
const idPub={};
function join(src,suffixRe){const out={};
  pubUse.forEach(p=>{Object.keys(src).forEach(k=>{const m=new RegExp('^p'+p+'_([A-Z]_lvr_land_[AB]'+suffixRe+'\\.csv)$').exec(k);if(!m)return;const fn=m[1];let t=src[k];if(t.charCodeAt(0)===0xFEFF)t=t.slice(1);if(!t.endsWith('\n'))t+='\n';
    const nl1=t.indexOf('\n'),head=t.slice(0,nl1).replace(/\r$/,'');
    if(!suffixRe){const tb=parseCSV(t),ii=tb[0].indexOf('編號');if(ii<0)fail(k+' 沒有「編號」欄');tb.slice(2).forEach(r=>{if(r[ii]&&!idPub[r[ii]])idPub[r[ii]]=p;});}
    if(!out[fn])out[fn]={head,text:t};else{if(out[fn].head!==head)fail(k+' 的欄位和前一期不同，官方格式可能改了');const nl2=t.indexOf('\n',nl1+1);out[fn].text+=t.slice(nl2+1);}});});
  return out;}
const jm=join(rmain,''),jl=join(rland,'_land');
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'mkrecent-'));
const run=(m,l,dir)=>{fs.mkdirSync(dir);const r=cp.spawnSync(process.execPath,['--max-old-space-size=5000',path.resolve(BUILD),m,l,path.join(dir,'data.js'),'--force'],{encoding:'utf8',maxBuffer:1<<26});
  if(r.status!==0||!fs.existsSync(path.join(dir,'data.js')))fail('build 腳本失敗:'+String(r.stdout||r.stderr).slice(0,300));};
const parts=dir=>fs.readdirSync(dir).filter(f=>/^data\d*\.js$/.test(f)).sort((a,b)=>(+(/\d+/.exec(a)||[1])[0])-(+(/\d+/.exec(b)||[1])[0]));
const load=dir=>{const w={};parts(dir).forEach(f=>{new Function('window',fs.readFileSync(path.join(dir,f),'utf8'))(w);});return w.BUILTIN;};
const problems=[];
/* 1 只用每季原始檔重建，要和線上逐位元組相同 */
const ONDIR=path.dirname(path.resolve(DATAJS)),bd=path.join(tmp,'b');
run(path.resolve(BM),path.resolve(BL),bd);
const pa=parts(bd),po=parts(ONDIR);
if(pa.join()!==po.join())problems.push('重建的分段數('+pa.length+')和線上('+po.length+')不同');
else pa.forEach(f=>{if(!fs.readFileSync(path.join(bd,f)).equals(fs.readFileSync(path.join(ONDIR,f))))problems.push('用每季原始檔重建的 '+f+' 和線上不同:build 腳本或每季原始檔不是產生線上資料的那一份');});
/* 2 加上每 10 天資料再建一次 */
Object.keys(rmain).forEach(k=>{if(/^\d+S\d_/.test(k))base[k]=rmain[k];});Object.keys(rland).forEach(k=>{if(/^\d+S\d_/.test(k))bland[k]=rland[k];});
Object.keys(jm).forEach(fn=>{base[pseudo+'_'+fn]=jm[fn].text;});Object.keys(jl).forEach(fn=>{bland[pseudo+'_'+fn]=jl[fn].text;});
const tm=path.join(tmp,'m.json'),tl=path.join(tmp,'l.json'),fd=path.join(tmp,'f');
fs.writeFileSync(tm,JSON.stringify(base));fs.writeFileSync(tl,JSON.stringify(bland));base=bland=rmain=rland=null;
run(tm,tl,fd);
const ON=load(ONDIR),FULL=load(fd),D=FULL.dict;
/* 成屋對備查建案(2026-12-30):--pjres=<build_pjres.js> --buildcase=<buildcase.json> 都有給時，用同一份合併後的原始檔跑 build_pjres.js，
   只取新成交的對照，放進 RECENTB.pj={p:[...],r:{編號:p 的索引}}(頁面載入時併進 PJRES)。失敗不影響 recent.js 其他內容。 */
let PJ=null,pjErr='';
if(PJB&&BCF&&CODES){try{const po=path.join(tmp,'pjres.js'),r2=cp.spawnSync(process.execPath,['--max-old-space-size=5000',path.resolve(PJB),CODES.toLowerCase(),tm,tl,path.resolve(BCF),po,path.join(tmp,'pjrep.json')],{encoding:'utf8',maxBuffer:1<<26});
  if(r2.status!==0||!fs.existsSync(po))pjErr='build_pjres 失敗:'+String(r2.stdout||r2.stderr).slice(0,200);else{const w={};new Function('window',fs.readFileSync(po,'utf8'))(w);PJ=w.PJRES;if(!PJ||!PJ.p||!PJ.r)pjErr='build_pjres 輸出不對';}}catch(e){pjErr=String(e).slice(0,200);}}
try{fs.rmSync(tmp,{recursive:true,force:true});}catch(e){}
const onId=new Map();ON.rows.forEach(a=>onId.set(a[0],a[26]||0));
const fullId=new Set(FULL.rows.map(a=>a[0]));
let missing=0;onId.forEach((v,k)=>{if(!fullId.has(k))missing++;});
/* 成交日晚於最後一期發布日的一定是登錄錯誤(例:高雄 2026-12-21 那期有一筆寫 12/29)，不收，等每季檔 */
const lastPub=pubUse.length?+pubUse[pubUse.length-1]:99999999;let future=0;
const fresh=FULL.rows.filter(a=>{if(onId.has(a[0]))return false;if(a[7]>lastPub){future++;return false;}return true;});
/* 預售轉約分組:組號改成線上 data.js 的組號;全新的組用 9,000,001 起，並記下線上那幾筆要補的組號(gp) */
const grp={};FULL.rows.forEach(a=>{if(a[26])(grp[a[26]]=grp[a[26]]||[]).push(a[0]);});
const gmap={},gp=[];let gnew=9000000;
fresh.forEach(a=>{const g=a[26];if(!g||gmap[g])return;let og=0;grp[g].forEach(id=>{const v=onId.get(id);if(v&&!og)og=v;});
  if(og)gmap[g]=og;else{gmap[g]=++gnew;grp[g].forEach(id=>{if(onId.has(id))gp.push([id,gmap[g]]);});}});
const nd={c:D.c.slice(),d:[],t:[],y:[],s:[],p:[],h:[]},ix={};
const id=(k,v)=>{ix[k]=ix[k]||{};if(ix[k][v]===undefined){ix[k][v]=nd[k].length;nd[k].push(v);}return ix[k][v];};
const pIdx={};pubUse.forEach((p,i)=>{pIdx[p]=i;});
const pb=[],rows=fresh.map(a=>{a=a.slice();pb.push(idPub[a[0]]!==undefined?pIdx[idPub[a[0]]]:-1);
  a[2]=id('d',D.d[a[2]]);a[4]=id('t',D.t[a[4]]);a[8]=id('y',D.y[a[8]]);
  if(a.length>18&&a[18]>=0)a[18]=id('s',D.s[a[18]]);if(a.length>22&&a[22]>=0)a[22]=id('p',D.p[a[22]]);if(a.length>26&&a[26])a[26]=gmap[a[26]];if(a.length>28&&a[28]>=0)a[28]=id('h',D.h[a[28]]);return a;});
let pj=null,pjStat=null;
if(PJ&&!pjErr){const pp=[],pi={},rr={};let young=0,hit=0;
  rows.forEach(a=>{const bld=!a[3]&&nd.t[a[4]]!=='土地'&&nd.t[a[4]]!=='車位';if(bld&&a[9]>=0&&a[9]<=5)young++;const i=PJ.r[a[0]];if(i==null||!PJ.p[i])return;if(pi[i]===undefined){pi[i]=pp.length;pp.push(PJ.p[i]);}rr[a[0]]=pi[i];if(bld&&a[9]>=0&&a[9]<=5)hit++;});
  pj={p:pp,r:rr};pjStat={matched:Object.keys(rr).length,projects:pp.length,young5:young,young5Matched:hit};}
const pinfo=pubUse.map(p=>{const x=(rsum.periods||[]).find(q=>q.pub===p)||{};return {pub:p,desc:x.desc||''};});
const dnum=(y,m,d)=>(+y+1911)*10000+(+m)*100+(+d);
let regTo=0,preTo=0;pinfo.forEach(p=>{let m=/登記日期.*?至\s*(\d+)年(\d+)月(\d+)日之買賣/.exec(p.desc);if(m)regTo=Math.max(regTo,dnum(m[1],m[2],m[3]));m=/交易日期.*?至\s*(\d+)年(\d+)月(\d+)日之預售/.exec(p.desc);if(m)preTo=Math.max(preTo,dnum(m[1],m[2],m[3]));});
/* 檢查 */
const now=new Date(Date.now()+8*3600e3),today=now.getUTCFullYear()*10000+(now.getUTCMonth()+1)*100+now.getUTCDate();
const med=v=>{if(!v.length)return 0;v=v.slice().sort((a,b)=>a-b);const m=v.length>>1;return v.length%2?v[m]:(v[m-1]+v[m])/2;};
if(missing)problems.push('線上 data.js 有 '+missing+' 筆不在這次重建的結果裡');
if(ON.seasons.split('至').pop()!==label(sOf(baseMax)))problems.push('線上 data.js 的最新季別('+ON.seasons+')和每季原始檔('+sOf(baseMax)+')不同');
const nPer=pubUse.length;
if(!nPer&&!extraList.length&&rows.length)problems.push('沒有期數卻有新成交');
if(nPer&&(rows.length<nPer*15||rows.length>nPer*8000))problems.push('新成交 '+rows.length+' 筆，以 '+nPer+' 期來說不合理');
const byC={},perP={};rows.forEach((a,i)=>{const c=nd.c[a[1]];(byC[c]=byC[c]||[]).push(a);if(pb[i]>=0&&!a[3])perP[pb[i]]=(perP[pb[i]]||0)+1;});
pubUse.forEach((p,i)=>{if(!perP[i])problems.push(p+' 這一期沒有任何成屋成交');});
let maxD=0,nRecent=0;const lim=pubUse.length?+pubUse[pubUse.length-1]:today,limYm=Math.floor(lim/100),mi=ym=>Math.floor(ym/100)*12+ym%100;
let nSix=0;rows.forEach(a=>{if(a[7]>maxD)maxD=a[7];const g=mi(limYm)-mi(Math.floor(a[7]/100));if(g<=6)nRecent++;if(g<=72)nSix++;});
if(maxD>today)problems.push('有成交日 '+maxD+' 晚於今天');
/* 新成屋交屋時登錄的是當年簽約日(常是 2～4 年前)，交屋多的縣市有三到四成是舊日期，所以門檻放在 35%；另外九成要在 6 年內 */
if(rows.length&&nRecent/rows.length<0.35)problems.push('只有 '+Math.round(nRecent/rows.length*100)+'% 的新成交在最近 6 個月內');
if(rows.length&&nSix/rows.length<0.9)problems.push('只有 '+Math.round(nSix/rows.length*100)+'% 的新成交在最近 6 年內');
if(future>Math.max(5,rows.length*0.005))problems.push('有 '+future+' 筆成交日晚於發布日，太多了');
const stat={};let unMax=0;nd.c.forEach(c=>{const L=byC[c]||[],sec=L.filter(a=>a.length>18&&a[18]>=0).length,u=L.filter(a=>nd.t[a[4]]!=='土地'&&nd.t[a[4]]!=='車位'&&!(a[16]&1)&&a[12]>0).map(a=>a[12]/10000),m=med(u),un=L.filter(a=>nd.d[a[2]]==='未分區').length;
  stat[c]={rows:L.length,presale:L.filter(a=>a[3]).length,sectionPct:L.length?+(sec/L.length*100).toFixed(1):0,medianWanPerPing:+m.toFixed(1),n:u.length,unassignedPct:L.length?+(un/L.length*100).toFixed(1):0};
  if(nPer&&!L.length&&ON.rows.filter(a=>ON.dict.c[a[1]]===c).length>20000)problems.push(c+' 沒有任何新成交');
  if(L.length>=50&&sec/L.length<0.85)problems.push(c+' 只有 '+stat[c].sectionPct+'% 對得到地段');
  if(u.length>=30&&!(m>=6&&m<=160))problems.push(c+' 單價中位數 '+m.toFixed(1)+' 萬/坪 不合理');
  if(L.length>=50&&un/L.length>0.15)problems.push(c+' 未分區 '+stat[c].unassignedPct+'% 超過 15%');});
const summary={ok:!problems.length,base:ON.seasons,baseRows:ON.rows.length,pseudo,periods:pubUse,dropped:pubDrop,extraSeasons:extraList,rows:rows.length,byCounty:stat,maxDate:maxD,regTo,preTo,recent6mPct:rows.length?Math.round(nRecent/rows.length*100):0,futureDropped:future,gidNew:gnew-9000000,gp:gp.length};
if(problems.length){summary.problems=problems;if(!FORCE){console.log(JSON.stringify(summary));process.exit(1);}}
const asof=now.toISOString().slice(0,10);
fs.writeFileSync(OUT,'window.RECENTB='+JSON.stringify({v:1,asof,base:ON.seasons,periods:pinfo,extra:extraList.map(label),regTo,preTo,dict:nd,rows,pb,gp,pj:pj||undefined}).replace(/</g,'\\u003c')+';');
if(pjStat)summary.pj=pjStat;if(pjErr)summary.pjError=pjErr;summary.bytes=fs.statSync(OUT).size;console.log(JSON.stringify(summary));
