#!/usr/bin/env node
// 成屋成交用基地地號對到「預售備查建案」(2026-12-18;2026-12-29 補齊全部縣市代碼、新竹市比照嘉義市不比鄉鎮)。先建後售的建案在成交資料裡沒有建案名，用這個對照表補上建案名與建設公司。
// node build_pjres.js <codes 例:iqp> main.json land.json buildcase.json pjres.js [report.json]
// 規則:成屋(A 檔、含建物、有建築完成年月)的土地地號，和同縣市同鄉鎮(嘉義市、新竹市不比鄉鎮)備查建案的「坐落基地」同地段、同母號，
//       而且建築完成日在該建案建照核發日之後 6 年內 → 候選。子號也相同的優先(透天完工後會分割出新子號，所以子號不同也收)。
//       一筆成交只剩唯一一個備查建案名才對上;同一個建案對到的戶數(不同門牌)超過備查戶數＋容許值(max(3,20%))整組不收。
// 輸出 window.PJRES={asof,n,p:[[縣市,鄉鎮市區,備查建案名,正規化名,對到幾戶,備查戶數],...],r:{成交編號:p 的索引}}
const fs=require('fs');
const [,,codes,fMain,fLand,fBc,fOut,fRep]=process.argv;
if(!fOut){console.log(JSON.stringify({ok:false,error:'用法:node build_pjres.js <codes> main.json land.json buildcase.json pjres.js [report.json]'}));process.exit(1);}
const CN={i:'嘉義市',q:'嘉義縣',p:'雲林縣',e:'高雄市',b:'台中市',h:'桃園市',d:'台南市',a:'台北市',f:'新北市',
  o:'新竹市',j:'新竹縣',k:'苗栗縣',n:'彰化縣',m:'南投縣',g:'宜蘭縣',c:'基隆市',t:'屏東縣',u:'花蓮縣',v:'台東縣',x:'澎湖縣',w:'金門縣',z:'連江縣'};
const NOTOWN={'嘉義市':1,'新竹市':1};   // 成交資料的鄉鎮市區欄不是區名的縣市:不比鄉鎮
function csv(t){const R=[];let r=[],c='',q=false;for(let i=0;i<t.length;i++){const ch=t[i];if(q){if(ch==='"'){if(t[i+1]==='"'){c+='"';i++;}else q=false;}else c+=ch;}else if(ch==='"')q=true;else if(ch===','){r.push(c);c='';}else if(ch==='\n'){r.push(c);R.push(r);r=[];c='';}else if(ch!=='\r')c+=ch;}if(c||r.length){r.push(c);R.push(r);}return R;}
function rows(t,skip){const R=csv(t.charCodeAt(0)===0xFEFF?t.slice(1):t),h=R[0];return R.slice(skip).filter(x=>x.length>=h.length-1).map(x=>{const o={};h.forEach((k,i)=>o[k]=x[i]||'');return o;});}
function hw(s){return String(s||'').replace(/[！-～]/g,c=>String.fromCharCode(c.charCodeAt(0)-0xFEE0));}
function norm(s){return hw(s).replace(/[\s　·•‧．.\-_,，、()（）]/g,'').toUpperCase().replace(/臺/g,'台');}   // 必須和 index.html 的 bldNorm 相同
function parc(s){const o=[],re=/([^\s,;、，；0-9]+?段(?:[^\s,;、，；0-9]+?小段)?)\s*([0-9]+)(?:-([0-9]+))?\s*地?號?/g;let m;s=hw(s);while((m=re.exec(s)))o.push([m[1],+m[2],+(m[3]||0)]);return o;}
const d7=s=>/^\d{7}$/.test(s)?+s:0;                                   // 民國 yyymmdd
const addY=(d,y)=>d+y*10000;
const bc=JSON.parse(fs.readFileSync(fBc,'utf8')),mn=JSON.parse(fs.readFileSync(fMain,'utf8')),ld=JSON.parse(fs.readFileSync(fLand,'utf8'));
const use=k=>{const c=k.toLowerCase();return CN[c]&&codes.toLowerCase().indexOf(c)>=0?CN[c]:null;};
// 備查建案
const ents=[],idx={};let noParc=0;
Object.keys(bc).forEach(k=>{const c=use(k[0]);if(!c)return;
  rows(bc[k],1).forEach(r=>{const name=(r['建案名稱']||'').trim(),d=(r['鄉鎮市區']||'').trim();if(!name||d==='TOWN')return;const p=parc(r['坐落基地']);if(!p.length){noParc++;return;}
    const e={c,d,name,nk:norm(name),hh:/^\d+$/.test(r['層棟戶數'])?+r['層棟戶數']:0,permit:d7(r['建照核發日期']),decl:d7(r['申報備查日期']),reg:d7(r['第1次登記日期']),p};
    const i=ents.push(e)-1;p.forEach(x=>{const key=c+'|'+x[0]+'|'+x[1];(idx[key]=idx[key]||[]).push(i);});});});
// 成屋成交的地號
const tp={};
Object.keys(ld).forEach(k=>{const m=/_([A-Za-z])_lvr_land_A_land\.csv$/.exec(k);if(!m)return;const c=use(m[1]);if(!c)return;
  rows(ld[k],2).forEach(r=>{const n=r['地號'];if(/^\d{8}$/.test(n))(tp[r['編號']]=tp[r['編號']]||[]).push([r['土地位置'].trim(),+n.slice(0,4),+n.slice(4)]);});});
// 成屋成交
const G={},amb=[];let nA=0,nLand=0,nCand=0;
Object.keys(mn).forEach(k=>{const m=/_([A-Za-z])_lvr_land_A\.csv$/.exec(k);if(!m)return;const c=use(m[1]);if(!c)return;
  rows(mn[k],2).forEach(r=>{const tt=r['交易標的'];if(tt==='土地'||tt==='車位')return;const cd=d7(r['建築完成年月']);if(!cd)return;nA++;
    const L=tp[r['編號']];if(!L)return;nLand++;const d=r['鄉鎮市區'];
    const hit={};L.forEach(x=>(idx[c+'|'+x[0]+'|'+x[1]]||[]).forEach(i=>{const e=ents[i];if(!NOTOWN[c]&&e.d!==d)return;
      const lo=e.permit||(e.decl?addY(e.decl,-1):0);if(!lo||cd<lo||cd>addY(lo,6))return;
      const ex=e.p.some(y=>y[0]===x[0]&&y[1]===x[1]&&y[2]===x[2])?1:0;hit[i]=Math.max(hit[i]||0,ex);}));
    let ids=Object.keys(hit).map(Number);if(!ids.length)return;nCand++;
    const exs=ids.filter(i=>hit[i]);if(exs.length)ids=exs;
    let names=[...new Set(ids.map(i=>ents[i].nk))];
    if(names.length>1){/* 同一塊地分期備查:取第 1 次登記日(沒有就用建照日)離完工日最近的那一期，差距要明顯(另一期至少遠 180 天) */
      const dist=i=>{const e=ents[i],ref=e.reg||e.permit||e.decl;return Math.abs(days(ref)-days(cd));};
      const best={};ids.forEach(i=>{const n=ents[i].nk,v=dist(i);if(best[n]===undefined||v<best[n])best[n]=v;});
      const srt=Object.keys(best).sort((a,b)=>best[a]-best[b]);
      if(best[srt[1]]-best[srt[0]]>=180)names=[srt[0]];else{amb.push({c,d,addr:hw(r['土地位置建物門牌']),done:cd,cand:ids.map(i=>ents[i].name)});return;}}
    const nk=names[0],e=ents[ids.filter(i=>ents[i].nk===nk)[0]],gk=c+'|'+(NOTOWN[c]?'':d)+'|'+nk;
    const g=G[gk]||(G[gk]={c,d:e.d,name:e.name,nk,ids:{},doors:{},rows:[],exact:0});
    ids.filter(i=>ents[i].nk===nk).forEach(i=>g.ids[i]=1);g.doors[hw(r['土地位置建物門牌'])]=1;g.rows.push(r['編號']);if(exs.length)g.exact++;});});
function days(d){const y=Math.floor(d/10000)+1911,m=Math.floor(d/100)%100||1,dd=d%100||1;return Date.UTC(y,m-1,dd)/864e5;}
const p=[],rmap={},over=[],list=[];
Object.keys(G).sort().forEach(k=>{const g=G[k],hh=Object.keys(g.ids).reduce((t,i)=>t+ents[i].hh,0),nd=Object.keys(g.doors).length,tol=Math.max(3,Math.ceil(hh*0.2));
  if(!hh||nd>hh+tol){over.push({c:g.c,d:g.d,name:g.name,hh,doors:nd,rows:g.rows.length,why:hh?'對到 '+nd+' 戶超過備查 '+hh+' 戶':'備查沒有戶數'});return;}
  const i=p.push([g.c,g.d,g.name,g.nk,nd,hh])-1;g.rows.forEach(id=>rmap[id]=i);list.push({c:g.c,d:g.d,name:g.name,hh,doors:nd,rows:g.rows.length,exactLot:g.exact});});
const d=new Date(),asof=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
const ok=ents.length>=100&&nA>=1000&&nLand>=nA*0.8&&p.length>=1;
const rep={ok,asof,buildcase:ents.length,noParcel:noParc,resaleRows:nA,withLand:nLand,candidates:nCand,projects:p.length,rows:Object.keys(rmap).length,ambiguous:amb.length,overCount:over.length};
fs.writeFileSync(fOut,'/* 成屋成交 → 預售備查建案(用基地地號對)，由 build_pjres.js 產生，請勿手動修改。 */\nwindow.PJRES='+JSON.stringify({asof,n:p.length,p,r:rmap})+';\n');
if(fRep)fs.writeFileSync(fRep,JSON.stringify({summary:rep,projects:list.sort((x,y)=>y.rows-x.rows),overCount:over,ambiguous:amb},null,1));
console.log(JSON.stringify(rep));
if(!ok)process.exit(1);
