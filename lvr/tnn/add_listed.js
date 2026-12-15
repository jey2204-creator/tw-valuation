/* 行情板 builders.js 加上「上市櫃」對照（接在 build_builders.js 之後執行）。
   用法：node add_listed.js <builders.js（會被改寫）> <listed_日期.json>
   listed.json：{asof:"民國yyymmdd（出表日期）",n:{L:上市家數,O:上櫃家數},
                 rows:[[市場("上市"|"上櫃"),股票代號,簡稱,統編],...],
                 grp:{建設公司統編:[[市場,股票代號,簡稱,關係("法人董事"|"間接"),說明],...]}（可省略），
                 mc:{股票代號:市值（億元）},mcDate:"民國yyymmdd（收盤資料日）"（可省略；2026-12-12 加）}
   rows＝起造人本身是上市櫃公司（統編比對）。可以是完整名單，也可以是在瀏覽器端先用 builders.js 的統編篩過的；n 一定要填完整名單的家數（用來檢查名單有沒有抓完整）。
   grp＝起造人的法人董事是上市櫃公司（法人董事），或法人董事的法人董事是上市櫃公司（間接）；來源是經濟部商工登記「公司董監事」資料，人工整理後填入。建築經理公司不要放進 grp（銀行是股東，但不是建商）。
   來源：證交所 https://openapi.twse.com.tw/v1/opendata/t187ap03_L（上市）、櫃買中心 https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O（上櫃）。不含興櫃（世杰 2026-12-11 決定）。
   建設相關（世杰 2026-12-11 決定用做法 🅱️）：交易所產業別代碼是 "14"（建材營造），或股票代號列在 listed.json 的 extra（人工補充名單，例如 ["2348"] 海悅，房屋代銷）。
   產業別放在 rows 每筆的第 5 格、grp 每筆的第 6 格（沒填就當成不是建材營造）。
   輸出：BUILDERS.lst={統編:[市場,股票代號,簡稱,建設相關(1/0)]}、BUILDERS.grp={統編:[[市場,股票代號,簡稱,關係,說明,建設相關(1/0)],...]}、BUILDERS.lstAsof、BUILDERS.lstN=[上市家數,上櫃家數]、
         BUILDERS.mc={股票代號:市值億元}（只放 lst、grp 出現的代號）、BUILDERS.mcDate（股號查建案依市值排序用）。 */
"use strict";
var fs=require("fs"),vm=require("vm");
function fail(m){console.log(JSON.stringify({ok:false,error:m}));process.exit(1);}
var a=process.argv.slice(2);if(a.length<2)fail("用法：node add_listed.js <builders.js> <listed.json>");
var src=fs.readFileSync(a[0],"utf8"),sb={window:{}};vm.runInNewContext(src,sb);var B=sb.window.BUILDERS;
if(!B||!B.co)fail("builders.js 沒有 BUILDERS.co（要先用 build_builders.js 帶公司登記檔產生）");
var L;try{L=JSON.parse(fs.readFileSync(a[1],"utf8"));}catch(e){fail("讀不到上市櫃名單："+e.message);}
if(!L.n||!(L.n.L>=800)||!(L.n.O>=600))fail("上市櫃名單家數不合理（上市 "+(L.n&&L.n.L)+"、上櫃 "+(L.n&&L.n.O)+"；應該各約 1,000 與 800 以上），可能沒抓完整");
if(!/^\d{7}$/.test(String(L.asof||"")))fail("名單缺少出表日期 asof（民國 yyymmdd）");
var ids={};Object.keys(B.co).forEach(function(k){if(/^\d{8}$/.test(B.co[k][0]))ids[B.co[k][0]]=k;});
var lst={},hit=[],grp={},ghit=[],gmiss=[],extra={};(L.extra||[]).forEach(function(c){extra[String(c)]=1;});
function con(code,ind){return String(ind||"").trim()==="14"||extra[String(code)]?1:0;}
(L.rows||[]).forEach(function(r){var id=String(r[3]||"").trim();if((r[0]==="上市"||r[0]==="上櫃")&&ids[id]&&!lst[id]){lst[id]=[r[0],String(r[1]),String(r[2]),con(r[1],r[4])];hit.push(r[0]+r[1]+" "+r[2]+"＝"+ids[id]+(lst[id][3]?"（建設相關）":"（跨業）"));}});
Object.keys(L.grp||{}).forEach(function(id){if(!ids[id]){gmiss.push(id);return;}if(lst[id])return;
  var g=(L.grp[id]||[]).filter(function(r){return (r[0]==="上市"||r[0]==="上櫃")&&(r[3]==="法人董事"||r[3]==="間接");}).map(function(r){return [r[0],String(r[1]),String(r[2]),r[3],String(r[4]||""),con(r[1],r[5])];});
  if(g.length){grp[id]=g;ghit.push(ids[id]+"←"+g.map(function(r){return r[3]+" "+r[0]+r[1]+r[2]+(r[5]?"（建設相關）":"（跨業）");}).join("、"));}});
// 市值：只留標記用得到的代號
var mc={},mcMiss=[],codes={},Lmc=L.mc||{};
Object.keys(lst).forEach(function(id){codes[lst[id][1]]=lst[id][2];});
Object.keys(grp).forEach(function(id){grp[id].forEach(function(r){codes[r[1]]=r[2];});});
Object.keys(codes).sort().forEach(function(c){var v=Number(Lmc[c]);if(v>0)mc[c]=v;else mcMiss.push(c+" "+codes[c]);});
var hasMc=Object.keys(mc).length>0;
if(hasMc&&!/^\d{7}$/.test(String(L.mcDate||"")))fail("名單有市值但缺少收盤資料日 mcDate（民國 yyymmdd）");
if(hasMc&&mcMiss.length>Object.keys(codes).length/2)fail("超過一半的上市櫃標記查不到市值（"+mcMiss.join("、")+"），可能收盤或股數沒抓完整");
delete B.lst;delete B.grp;delete B.lstAsof;delete B.lstN;delete B.mc;delete B.mcDate;
B.lst=lst;if(Object.keys(grp).length)B.grp=grp;B.lstAsof=String(L.asof);B.lstN=[L.n.L,L.n.O];
if(hasMc){B.mc=mc;B.mcDate=String(L.mcDate);}
var head=src.slice(0,src.indexOf("window.BUILDERS="));
fs.writeFileSync(a[0],head+"window.BUILDERS="+JSON.stringify(B).replace(/</g,"\\u003c")+";\n");
console.log(JSON.stringify({ok:true,companiesWithId:Object.keys(ids).length,listed:hit,group:ghit,groupNotInBuilders:gmiss,mcap:Object.keys(mc).length,mcapMissing:mcMiss,mcDate:hasMc?L.mcDate:"",bytes:fs.statSync(a[0]).size}));
