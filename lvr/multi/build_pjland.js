#!/usr/bin/env node
// 用基地地號把「成交登錄的建案名」對到「預售備查的建案名」(2026-12-12)
// node build_pjland.js <codes 例:iqp、e、b、h 或 d> main.json land.json buildcase.json pjland.js [report.json]
// 規則:成交名在備查裡沒有完全同名(bldNorm 後)的建案，才用地號找;
//       同縣市(＋同鄉鎮，嘉義市不比)的備查建案裡，基地地號和這個建案名的成交土地有重疊、而且名字去掉期別寫法差異後相同或互相包含，
//       只剩唯一一個時才對上。名字完全不像的(同一塊地的另一個建案)不對，只列在 report 的 other。
// 2026-12-14：加台中市（代碼 b）。2026-12-15：加桃園市（代碼 h）、台南市（代碼 d）、台北市（代碼 a）。2026-12-16：加新北市（代碼 f）。
const fs=require('fs');
const [,,codes,fMain,fLand,fBc,fOut,fRep]=process.argv;
const CN={i:'嘉義市',q:'嘉義縣',p:'雲林縣',e:'高雄市',b:'台中市',h:'桃園市',d:'台南市',a:'台北市',f:'新北市',o:'新竹市',j:'新竹縣',k:'苗栗縣',n:'彰化縣',m:'南投縣',t:'屏東縣',c:'基隆市',g:'宜蘭縣',u:'花蓮縣',v:'台東縣',x:'澎湖縣',w:'金門縣',z:'連江縣'};
const NOD={'嘉義市':1,'新竹市':1}; // 官方資料沒有分區的市(2026-12-16 加新竹市)：不比鄉鎮市區
function csv(t){const R=[];let r=[],c='',q=false;for(let i=0;i<t.length;i++){const ch=t[i];if(q){if(ch==='"'){if(t[i+1]==='"'){c+='"';i++;}else q=false;}else c+=ch;}else if(ch==='"')q=true;else if(ch===','){r.push(c);c='';}else if(ch==='\n'){r.push(c);R.push(r);r=[];c='';}else if(ch!=='\r')c+=ch;}if(c||r.length){r.push(c);R.push(r);}return R;}
function rows(t){const R=csv(t),h=R[0];return R.slice(2).filter(x=>x.length>=h.length-1).map(x=>{const o={};h.forEach((k,i)=>o[k]=x[i]||'');return o;});}
function hw(s){return String(s||'').replace(/[！-～]/g,c=>String.fromCharCode(c.charCodeAt(0)-0xFEE0));}
function norm(s){return hw(s).replace(/[\s　·•‧．.\-_,，、()（）]/g,'').toUpperCase().replace(/臺/g,'台');}   // 必須和 index.html 的 bldNorm 相同
const CD={'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'壹':1,'貳':2,'參':3,'肆':4,'伍':5};
const RM={'Ⅰ':1,'Ⅱ':2,'Ⅲ':3,'Ⅳ':4,'Ⅴ':5,'Ⅵ':6,'Ⅶ':7,'Ⅷ':8,'Ⅸ':9,'Ⅹ':10};
const RL={I:1,II:2,III:3,IV:4,V:5,VI:6,VII:7,VIII:8,L:1,LL:2,LLL:3};
function deep(s){s=norm(s).replace(/[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]/g,c=>RM[c]).replace(/NO[:：]?/g,'').replace(/[:：]/g,'').replace(/第/g,'');
  s=s.replace(/[一二三四五六七八九十壹貳參肆伍]+(?=期|$)/g,m=>{if(m.length===1)return CD[m];const t=m.match(/^([二三四五六七八九])?十([一二三四五六七八九])?$/);return t?String((t[1]?CD[t[1]]:1)*10+(t[2]?CD[t[2]]:0)):m;}).replace(/期/g,'');
  s=s.replace(/(VIII|VII|III|LLL|II|LL|IV|VI|I|L|V)$/,m=>RL[m]);return s;}
function parc(s){const o=[],re=/([^\s,;、，；0-9]+?段(?:[^\s,;、，；0-9]+?小段)?)\s*([0-9]+)(?:-([0-9]+))?\s*地?號?/g;let m;s=hw(s);while((m=re.exec(s)))o.push(m[1]+'|'+(+m[2])+'|'+(+(m[3]||0)));return o;}
const bc=JSON.parse(fs.readFileSync(fBc,'utf8')),mn=JSON.parse(fs.readFileSync(fMain,'utf8')),ld=JSON.parse(fs.readFileSync(fLand,'utf8'));
const ents=[],idx={},byName={};let noParc=0;
Object.keys(bc).forEach(k=>{const c=CN[k[0].toLowerCase()];if(!c||codes.toLowerCase().indexOf(k[0].toLowerCase())<0)return;
  rows(bc[k]).forEach(r=>{const p=parc(r['坐落基地']);if(!p.length)noParc++;const e={c,d:r['鄉鎮市區'],name:r['建案名稱'],nk:norm(r['建案名稱']),dk:deep(r['建案名稱']),hh:r['層棟戶數'],decl:r['申報備查日期']};
    const i=ents.push(e)-1;p.forEach(x=>{(idx[c+'|'+x]=idx[c+'|'+x]||[]).push(i);});(byName[c+'|'+e.nk]=byName[c+'|'+e.nk]||[]).push(i);});});
const tx={};
Object.keys(mn).forEach(k=>{if(!/_lvr_land_B\.csv$/i.test(k))return;const c=CN[k.split('_')[1].toLowerCase()];if(!c)return;
  rows(mn[k]).forEach(r=>{if(r['建案名稱'])tx[r['編號']]=[c,r['鄉鎮市區'],r['建案名稱'],r['交易標的']];});});
const tp={};
Object.keys(ld).forEach(k=>{if(!/_lvr_land_B_land\.csv$/i.test(k))return;const c=CN[k.split('_')[1].toLowerCase()];if(!c)return;
  rows(ld[k]).forEach(r=>{const n=r['地號'];if(/^\d{8}$/.test(n))(tp[r['編號']]=tp[r['編號']]||{})[c+'|'+r['土地位置']+'|'+(+n.slice(0,4))+'|'+(+n.slice(4))]=1;});});
const P={};
Object.keys(tx).forEach(id=>{const [c,d,name,tt]=tx[id],key=c+'|'+(NOD[c]?'':d)+'|'+name,x=P[key]||(P[key]={c,d:NOD[c]?'':d,name,n:0,sold:0,hit:{}});x.n++;if(tt!=='車位'&&tt!=='土地')x.sold++;
  const hs={};Object.keys(tp[id]||{}).forEach(p=>(idx[p]||[]).forEach(i=>hs[i]=1));Object.keys(hs).forEach(i=>x.hit[i]=(x.hit[i]||0)+1);});
function qsim(e,t){/* 備查名的 ? 可以是 0 或 1 個任意字 */if(e.indexOf('?')<0)return false;return new RegExp('^'+e.replace(/[.*+^${}()|[\]\\]/g,'\\$&').replace(/\?/g,'.?')+'$').test(t);}
const G={},other=[],amb=[];let nTx=0,exact=0;
const gk=(c,d,nk)=>c+'|'+d+'|'+nk;
Object.keys(P).forEach(key=>{const x=P[key];nTx++;const nk=norm(x.name);
  if(byName[x.c+'|'+nk]){exact++;const g=G[gk(x.c,x.d,nk)]||(G[gk(x.c,x.d,nk)]={c:x.c,d:x.d,nk,mem:[]});g.mem.push({name:x.name,tx:x.n,sold:x.sold,how:'同名'});return;}
  if(x.name.indexOf('?')>=0||x.name.indexOf('？')>=0)return;   // 成交名缺字的交給頁面原本的缺字合併
  let hits=Object.keys(x.hit).map(Number).filter(i=>NOD[x.c]||ents[i].d===x.d);if(!hits.length)return;
  const dk=deep(x.name),sim=hits.filter(i=>{const e=ents[i].dk;return e===dk||qsim(e,dk)||(Math.min(e.length,dk.length)>=3&&(e.indexOf(dk)>=0||dk.indexOf(e)>=0));});
  const eq=sim.filter(i=>ents[i].dk===dk||qsim(ents[i].dk,dk)),pick=eq.length?eq:sim,names=[...new Set(pick.map(i=>ents[i].nk))];
  if(names.length===1){const g=G[gk(x.c,x.d,names[0])]||(G[gk(x.c,x.d,names[0])]={c:x.c,d:x.d,nk:names[0],mem:[]});g.mem.push({name:x.name,tx:x.n,sold:x.sold,how:'名稱相近',hit:Math.max(...pick.map(i=>x.hit[i]))});return;}
  if(names.length>1){amb.push({c:x.c,d:x.d,from:x.name,tx:x.n,cand:names});return;}
  // 名字不像:要有很強的地號證據(至少 5 筆、八成以上的成交都落在這個備查建案的基地上、而且只指向一個備查名)
  const allN=[...new Set(hits.map(i=>ents[i].nk))],best=Math.max(...hits.map(i=>x.hit[i]));
  if(allN.length===1&&x.n>=5&&best>=x.n*0.8){const g=G[gk(x.c,x.d,allN[0])]||(G[gk(x.c,x.d,allN[0])]={c:x.c,d:x.d,nk:allN[0],mem:[]});g.mem.push({name:x.name,tx:x.n,sold:x.sold,how:'同基地',hit:best});return;}
  other.push({c:x.c,d:x.d,from:x.name,tx:x.n,why:'名稱不像而且地號證據不夠',same_land:hits.map(i=>({name:ents[i].name,hit:x.hit[i],hh:ents[i].hh,decl:ents[i].decl}))});});
const a={},m={},list=[];
Object.keys(G).forEach(k=>{const g=G[k];if(!g.mem.some(z=>z.how!=='同名'))return;
  const es=(byName[g.c+'|'+g.nk]||[]).filter(i=>NOD[g.c]||ents[i].d===g.d),hh=es.reduce((t,i)=>t+(/^\d+$/.test(ents[i].hh)?+ents[i].hh:0),0),tol=Math.max(3,Math.ceil(hh*0.2));
  // 「同基地」的成員:合併後的成交數不可以明顯超過備查戶數，否則當成同一塊地上的另一個建案，不合併
  let mem=g.mem.slice();const base=mem.filter(z=>z.how!=='同基地');let sold=base.reduce((t,z)=>t+z.sold,0);
  mem.filter(z=>z.how==='同基地').sort((p,q)=>q.tx-p.tx).forEach(z=>{if(hh&&sold+z.sold<=hh+tol){base.push(z);sold+=z.sold;}else other.push({c:g.c,d:g.d,from:z.name,tx:z.tx,why:hh?'合併後成交 '+(sold+z.sold)+' 筆超過備查 '+hh+' 戶':'備查沒有戶數',same_land:[{name:ents[es[0]].name,hit:z.hit,hh:String(hh)}]});});
  mem=base;if(!mem.some(z=>z.how!=='同名'))return;
  const noq=z=>z.name.indexOf('?')<0&&z.name.indexOf('？')<0,ex=mem.filter(z=>z.how==='同名').sort((p,q)=>q.tx-p.tx),al=mem.filter(z=>z.how!=='同名').sort((p,q)=>q.tx-p.tx),
    canon=(ex.filter(noq)[0]||al.filter(z=>z.how==='名稱相近'&&noq(z))[0]||al.filter(noq)[0]||ex[0]||al[0]).name;   // 顯示名:優先用和備查同名的寫法，但不用帶缺字「?」的
  mem.forEach(z=>{const nz=norm(z.name),kk=g.c+'|'+g.d+'|'+nz;if(z.name!==canon||mem.some(y=>y!==z&&norm(y.name)===nz))m[kk]=canon;});
  const nc=norm(canon);if(nc!==g.nk)a[g.c+'|'+g.d+'|'+nc]=g.nk;
  mem.forEach(z=>{const nz=norm(z.name);if(nz!==g.nk&&!m[g.c+'|'+g.d+'|'+nz])a[g.c+'|'+g.d+'|'+nz]=g.nk;});
  list.push({c:g.c,d:g.d,filing:ents[es[0]].name,hh,sold,show:canon,members:mem.map(z=>({name:z.name,tx:z.tx,how:z.how,hit:z.hit}))});});
const d=new Date(),asof=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
const ok=ents.length>=100&&nTx>=100&&Object.keys(tp).length>=Object.keys(tx).length*0.8;
const srt=o=>{const r={};Object.keys(o).sort().forEach(k=>r[k]=o[k]);return r;};
fs.writeFileSync(fOut,'window.PJLAND='+JSON.stringify({asof,n:list.length,a:srt(a),m:srt(m)})+';\n');
const rep={ok,asof,buildcase:ents.length,noParcel:noParc,txProjects:nTx,exactName:exact,groups:list.length,alias:Object.keys(a).length,rename:Object.keys(m).length,ambiguous:amb.length,otherSameLand:other.length};
if(fRep)fs.writeFileSync(fRep,JSON.stringify({summary:rep,groups:list.sort((x,y)=>y.sold-x.sold),ambiguous:amb,other:other.sort((x,y)=>y.tx-x.tx)},null,1));
console.log(JSON.stringify(rep));
