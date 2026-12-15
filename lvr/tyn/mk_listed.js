// 由 GitHub workflow lvr_companies.yml 的 companies.json 產生 companies_reg.json（給 build_builders_v2.js）與 listed.json（給 add_listed.js）。高雄與嘉義・雲林共用。
// 用法：node mk_listed.js <companies.json> <輸出 companies_reg.json> <輸出 listed.json> [報告.json]
// 關係企業（grp）自動判定（世杰 2026-12-11 同意全自動，每季排程會把新增／消失的標記列在推播裡）：
//   法人董事＝起造人的法人董事本身是上市櫃公司；間接＝法人董事的法人董事是上市櫃公司。
//   起造人名稱含「建築經理」的不放（銀行只是建經的股東，不是建商）。比對用統編；查不到統編的法人用公司全名比對上市櫃名單。
//   建設相關＝交易所產業別 14（建材營造）或在 EXTRA（世杰 2026-12-11：海悅 2348 要算）。
// 市值（2026-12-12 加）：companies.json 的 listed 每筆第 6、7 格＝已發行普通股數、收盤；listed.pxDate＝收盤資料日（西元）。
//   輸出 listed.json 的 mc={股票代號:市值（億元，小數一位）}、mcDate＝收盤資料日（民國 yyymmdd）。舊的 companies.json 沒有這兩格時 mc 是空的。
const fs=require("fs"),A=process.argv.slice(2),J=JSON.parse(fs.readFileSync(A[0],"utf8")),EXTRA=["2348"];
fs.writeFileSync(A[1],JSON.stringify(J.res));
const byId={},byName={},mc={};[["L","上市"],["O","上櫃"]].forEach(([k,mk])=>J.listed[k].forEach(r=>{const e=[mk,r[0],r[1],r[2],r[3],r[4]];if(/^\d{8}$/.test(r[2]))byId[r[2]]=e;if(r[4])byName[r[4]]=e;
  if(r[5]>0&&r[6]>0)mc[r[0]]=Math.round(r[5]*r[6]/1e7)/10;}));
const rows=Object.values(byId).map(e=>[e[0],e[1],e[2],e[3],e[4]]);
const find=(name,id)=>(id&&byId[id])||byName[name]||null;
const grp={},report=[],nameOf={};Object.entries(J.res).forEach(([n,r])=>{nameOf[r[0]]=r[1]||n;});
Object.entries(J.dirs).forEach(([uid,ds])=>{const co=nameOf[uid]||uid;if(byId[uid])return;const out=[],seen={};
  const jn=[...new Set(ds.map(d=>d[2].trim()))];
  jn.forEach(n=>{const h=J.hop[n],e=find(n,h&&h.id);
    if(e){if(!seen[e[1]]){seen[e[1]]=1;out.push([e[0],e[1],e[2],"法人董事",e[5]+"是"+co+"的法人董事",e[4]]);}return;}
    if(!h)return;[...new Set(h.dirs.map(d=>d[2].trim()))].forEach(n2=>{const h2=J.hop[n2],id2=(h2&&h2.id)||J.hop2[n2],e2=find(n2,id2);
      if(e2&&!seen[e2[1]]){seen[e2[1]]=1;out.push([e2[0],e2[1],e2[2],"間接",co+"的法人董事是"+n+"，"+n+"的法人董事之一是"+e2[5],e2[4]]);}});});
  if(!out.length)return;const jk=/建築經理/.test(co);report.push({uid,co,skip:jk?"建築經理":"",rel:out.map(o=>o[3]+" "+o[0]+o[1]+o[2]+"（產業別 "+o[5]+"）")});if(!jk)grp[uid]=out;});
const roc=v=>{let s=String(v||"").replace(/\D/g,"");if(s.length===8)s=String(+s.slice(0,4)-1911)+s.slice(4);return s;};
const asof=roc(J.listed.asof),mcDate=Object.keys(mc).length?roc(J.listed.pxDate):"";
fs.writeFileSync(A[2],JSON.stringify({asof,n:{L:J.listed.L.length,O:J.listed.O.length},extra:EXTRA,rows,grp,mc,mcDate}));
if(A[3])fs.writeFileSync(A[3],JSON.stringify(report,null,1));
console.log(JSON.stringify({asof,L:J.listed.L.length,O:J.listed.O.length,rows:rows.length,grp:Object.keys(grp).length,skippedJianJing:report.filter(r=>r.skip).length,mcap:Object.keys(mc).length,mcDate}));
