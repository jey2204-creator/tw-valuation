/* 每 10 天資料 → recent.js(2026-12-29)。
   用法:node mkrecent.js <build.js> <每季 main.json> <每季 land.json> <每 10 天 main.json> <每 10 天 land.json> <每 10 天 summary.json> <線上 data.js> <輸出 recent.js> [--force]
   做法:把「每季原始檔＋每 10 天各期(併成下一季的假季別)＋比行情板新的每季檔」一起交給 build.js(加 --force，只借用它的解析與跨筆邏輯:
   嘉義市分區、地段、車位坪數推估、預售轉約分組)，再挑出線上 data.js 沒有的成交，輸出 window.RECENTB(格式和 BUILTIN 相同，多 pb、gp、periods 等)。
   build.js 的每季筆數門檻不適用，檢查改在這裡做;不通過就不輸出(--force 只供試算)。「RECENTB」這個字串要保留。 */
"use strict";
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const A=process.argv.slice(2).filter(x=>x!=='--force'),FORCE=process.argv.includes('--force');
function fail(m){console.log(JSON.stringify({ok:false,error:m}));process.exit(1);}
if(A.length<8)fail('用法:node mkrecent.js <build.js> <main.json> <land.json> <recent main.json> <recent land.json> <recent summary.json> <data.js> <recent.js>');
const [BUILD,BM,BL,RM,RL,RS,DATAJS,OUT]=A;
const rd=p=>JSON.parse(fs.readFileSync(p,'utf8'));
let base,bland,rmain,rland,rsum;try{base=rd(BM);bland=rd(BL);rmain=rd(RM);rland=rd(RL);rsum=rd(RS);}catch(e){fail('讀不到輸入檔:'+e.message);}
if(!rsum.ok)fail('每 10 天抓檔的 summary 不是 ok');
const sNum=s=>{const q=s.split('S');return (+q[0])*4+(+q[1]);},sOf=n=>{const y=Math.floor((n-1)/4);return y+'S'+(n-y*4);};
const label=s=>{const q=s.split('S');return q[0]+'年第'+q[1]+'季';};
/* 每季檔的季別 */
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
const pubAll=Object.keys(pubs).sort(),pubUse=pubAll.filter(p=>p>cut),pubDrop=pubAll.filter(p=>p<=cut);
/* 簡單 CSV 解析(只用來取編號) */
function parseCSV(text){const rows=[];let row=[],f="",q=false;for(let i=0;i<text.length;i++){const c=text[i];if(q){if(c==='"'){if(text[i+1]==='"'){f+='"';i++;}else q=false;}else f+=c;}else if(c==='"')q=true;else if(c===','){row.push(f);f="";}else if(c==='\n'){row.push(f);f="";rows.push(row);row=[];}else if(c!=='\r')f+=c;}if(f!==""||row.length){row.push(f);rows.push(row);}return rows;}
const idPub={};
function join(src,suffixRe){const out={};
  pubUse.forEach(p=>{Object.keys(src).forEach(k=>{const m=new RegExp('^p'+p+'_([A-Z]_lvr_land_[AB]'+suffixRe+'\\.csv)$').exec(k);if(!m)return;const fn=m[1];let t=src[k];if(t.charCodeAt(0)===0xFEFF)t=t.slice(1);if(!t.endsWith('\n'))t+='\n';
    const nl1=t.indexOf('\n'),head=t.slice(0,nl1).replace(/\r$/,'');
    if(!suffixRe){const tb=parseCSV(t),ii=tb[0].indexOf('編號');if(ii<0)fail(k+' 沒有「編號」欄');tb.slice(2).forEach(r=>{if(r[ii]&&!idPub[r[ii]])idPub[r[ii]]=p;});}
    if(!out[fn])out[fn]={head,text:t};else{if(out[fn].head!==head)fail(k+' 的欄位和前一期不同，官方格式可能改了');const nl2=t.indexOf('\n',nl1+1);out[fn].text+=t.slice(nl2+1);}});});
  return out;}
const jm=join(rmain,''),jl=join(rland,'_land');
const cm=Object.assign({},base),cl=Object.assign({},bland);
Object.keys(rmain).forEach(k=>{if(/^\d+S\d_/.test(k))cm[k]=rmain[k];});Object.keys(rland).forEach(k=>{if(/^\d+S\d_/.test(k))cl[k]=rland[k];});
Object.keys(jm).forEach(fn=>{cm[pseudo+'_'+fn]=jm[fn].text;});Object.keys(jl).forEach(fn=>{cl[pseudo+'_'+fn]=jl[fn].text;});
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'mkrecent-')),tm=path.join(tmp,'m.json'),tl=path.join(tmp,'l.json'),tf=path.join(tmp,'full.js');
fs.writeFileSync(tm,JSON.stringify(cm));fs.writeFileSync(tl,JSON.stringify(cl));
const r=cp.spawnSync(process.execPath,['--max-old-space-size=4000',path.resolve(BUILD),tm,tl,tf,'--force'],{encoding:'utf8',maxBuffer:1<<26});
if(r.status!==0||!fs.existsSync(tf))fail('build.js 失敗:'+String(r.stdout||r.stderr).slice(0,300));
const load=p=>{const w={};new Function('window',fs.readFileSync(p,'utf8'))(w);return w.BUILTIN;};
const ON=load(DATAJS),FULL=load(tf),D=FULL.dict;
try{fs.rmSync(tmp,{recursive:true,force:true});}catch(e){}
const onId=new Map();ON.rows.forEach(a=>onId.set(a[0],a[26]||0));
const fullId=new Set(FULL.rows.map(a=>a[0]));
let missing=0;onId.forEach((v,k)=>{if(!fullId.has(k))missing++;});
const fresh=FULL.rows.filter(a=>!onId.has(a[0]));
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
/* 各期說明 */
const pinfo=pubUse.map(p=>{const x=(rsum.periods||[]).find(q=>q.pub===p)||{};return {pub:p,desc:x.desc||''};});
const dnum=(y,m,d)=>(+y+1911)*10000+(+m)*100+(+d);
let regTo=0,preTo=0;pinfo.forEach(p=>{let m=/登記日期.*?至\s*(\d+)年(\d+)月(\d+)日之買賣/.exec(p.desc);if(m)regTo=Math.max(regTo,dnum(m[1],m[2],m[3]));m=/交易日期.*?至\s*(\d+)年(\d+)月(\d+)日之預售/.exec(p.desc);if(m)preTo=Math.max(preTo,dnum(m[1],m[2],m[3]));});
/* 檢查 */
const problems=[],now=new Date(Date.now()+8*3600e3),today=now.getUTCFullYear()*10000+(now.getUTCMonth()+1)*100+now.getUTCDate();
const med=v=>{if(!v.length)return 0;v=v.slice().sort((a,b)=>a-b);const m=v.length>>1;return v.length%2?v[m]:(v[m-1]+v[m])/2;};
if(missing)problems.push('線上 data.js 有 '+missing+' 筆不在這次重建的結果裡:每季原始檔和線上 data.js 不是同一批');
if(ON.seasons.split('至').pop()!==label(sOf(baseMax)))problems.push('線上 data.js 的最新季別('+ON.seasons+')和每季原始檔('+sOf(baseMax)+')不同');
const nPer=pubUse.length;
if(!nPer&&!extraList.length&&rows.length)problems.push('沒有期數卻有新成交');
if(nPer&&(rows.length<nPer*60||rows.length>nPer*3000))problems.push('新成交 '+rows.length+' 筆，以 '+nPer+' 期來說不合理');
const byC={},perPC={};rows.forEach((a,i)=>{const c=nd.c[a[1]];(byC[c]=byC[c]||[]).push(a);if(pb[i]>=0&&!a[3])perPC[pb[i]+'|'+c]=(perPC[pb[i]+'|'+c]||0)+1;});
pubUse.forEach((p,i)=>{nd.c.forEach(c=>{if(!perPC[i+'|'+c])problems.push(p+' 這一期的 '+c+' 沒有任何成屋成交');});});
let maxD=0,nRecent=0;const lim=pubUse.length?+pubUse[pubUse.length-1]:today,limYm=Math.floor(lim/100),mi=ym=>Math.floor(ym/100)*12+ym%100;
rows.forEach(a=>{if(a[7]>maxD)maxD=a[7];if(mi(limYm)-mi(Math.floor(a[7]/100))<=6)nRecent++;});
if(maxD>today)problems.push('有成交日 '+maxD+' 晚於今天');
if(rows.length&&nRecent/rows.length<0.7)problems.push('只有 '+Math.round(nRecent/rows.length*100)+'% 的新成交在最近 6 個月內');
const stat={};nd.c.forEach(c=>{const L=byC[c]||[],sec=L.filter(a=>a.length>18&&a[18]>=0).length,u=L.filter(a=>nd.t[a[4]]!=='土地'&&nd.t[a[4]]!=='車位'&&!(a[16]&1)&&a[12]>0).map(a=>a[12]/10000),m=med(u);
  stat[c]={rows:L.length,presale:L.filter(a=>a[3]).length,sectionPct:L.length?+(sec/L.length*100).toFixed(1):0,medianWanPerPing:+m.toFixed(1),n:u.length};
  if(L.length>=50&&sec/L.length<0.85)problems.push(c+' 只有 '+stat[c].sectionPct+'% 對得到地段');
  if(u.length>=30&&!(m>=8&&m<=60))problems.push(c+' 單價中位數 '+m.toFixed(1)+' 萬/坪 不合理');});
const cy=byC['嘉義市']||[],un=cy.filter(a=>nd.d[a[2]]==='未分區').length;
if(cy.length>=50&&un/cy.length>0.15)problems.push('嘉義市未分區 '+Math.round(un/cy.length*100)+'% 超過 15%');
const summary={ok:!problems.length,base:ON.seasons,pseudo,periods:pubUse,dropped:pubDrop,extraSeasons:extraList,rows:rows.length,byCounty:stat,maxDate:maxD,regTo,preTo,gidNew:gnew-9000000,gp:gp.length,unassignedCityPct:cy.length?+(un/cy.length*100).toFixed(1):0};
if(problems.length){summary.problems=problems;if(!FORCE){console.log(JSON.stringify(summary));process.exit(1);}}
const asof=now.toISOString().slice(0,10);
fs.writeFileSync(OUT,'window.RECENTB='+JSON.stringify({v:1,asof,base:ON.seasons,periods:pinfo,extra:extraList.map(label),regTo,preTo,dict:nd,rows,pb,gp}).replace(/</g,'\\u003c')+';');
summary.bytes=fs.statSync(OUT).size;console.log(JSON.stringify(summary));
