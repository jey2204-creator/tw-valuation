/* 行情板「建設公司」對照檔建置腳本（通用版，2026-12-11；取代嘉義・雲林的 build_builders.js 與高雄的 build_builders_khh.js）。
   來源：內政部「預售備查建案下載」（110/7/1 起申報備查的預售屋建案，每月 1 日重新產製）。
   用法：node build_builders_v2.js <縣市代碼> <buildcase.json> <輸出 builders.js> [公司登記.json]
         node build_builders_v2.js <縣市代碼> <buildcase.json> --names <輸出 names.json>
   縣市代碼：e＝高雄市；iqp＝嘉義市、嘉義縣、雲林縣；b＝台中市（2026-12-14 加）；h＝桃園市（2026-12-15 加）；d＝台南市（2026-12-15 加）；a＝台北市（2026-12-15 加）；f＝新北市（2026-12-16 加）。buildcase.json 是 {"<代碼>_lvr_buildcase.csv": CSV 文字}。
   公司登記.json：{公司名:[統編,登記名稱,資本總額,實收資本額,代表人,核准設立日,公司地址,公司現況,是否近似]}（GitHub workflow lvr_companies.yml 的 companies.json 裡的 res，由 mk_listed.js 取出）。
   公司名的拆法 parts() 必須和 index.html 的 bldParts、repo 裡 lvr/fetch_companies.py 的 parts() 相同；norm() 必須和 bldNorm 相同。
   輸出：window.BUILDERS={asof,latest,n,by:{縣市:{正規化建案名:[[鄉鎮市區,公司,起造人原文,戶數,備查日,首次登記日],...]}},co:{公司名:[統編,資本總額,實收資本額,代表人,核准設立日,公司地址,公司現況,是否近似]}} */
"use strict";
var fs=require("fs");
function parseCSV(text){var rows=[],row=[],f="",q=false,i=0,n=text.length,c;if(text.charCodeAt(0)===0xFEFF)i=1;
  for(;i<n;i++){c=text[i];if(q){if(c==='"'){if(text[i+1]==='"'){f+='"';i++;}else q=false;}else f+=c;}else if(c==='"')q=true;else if(c===','){row.push(f);f="";}else if(c==='\n'){row.push(f);f="";rows.push(row);row=[];}else if(c!=='\r')f+=c;}
  if(f!==""||row.length){row.push(f);rows.push(row);}return rows;}
function fail(m){console.log(JSON.stringify({ok:false,error:m}));process.exit(1);}
/* 與 index.html 的 bldNorm 必須完全相同 */
function norm(s){return String(s||"").replace(/[\uFF01-\uFF5E]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0);}).replace(/[\s\u3000·•‧．.\-_,，、()（）]/g,"").toUpperCase().replace(/臺/g,"台");}
/* 起造人 → 公司名：去掉「負責人／代表人：某某」與公司名後面的人名；自然人起造人原樣保留 */
function company(raw){
  var s=String(raw||"").replace(/[\uFF01-\uFF5E]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0);}).replace(/\s+/g," ").trim();
  var t=s.replace(/[\s(（:：,，、]*(法定代表人|代表人|負責人).*$/,"").trim();
  var j=t.lastIndexOf("公司");
  if(j>=0){var tail=t.slice(j+2);if(!/公司|企業|建設|開發/.test(tail))t=t.slice(0,j+2)+(/等/.test(tail)?"等":"");}
  return t.replace(/[\s(（]+$/,"")||s;
}
/* 一個起造人欄可能寫了好幾家公司，拆成一家一家；「有份公司」是官方資料的錯字 */
function parts(s){s=String(s||"").replace(/等$/,"").replace(/有份公司/g,"有限公司");return s.match(/[^.\/、]+?公司/g)||[s];}
var ALL={e:["高雄市",500],i:["嘉義市",50],q:["嘉義縣",50],p:["雲林縣",50],b:["台中市",500],h:["桃園市",500],d:["台南市",500],a:["台北市",500],f:["新北市",500],o:["新竹市",150],j:["新竹縣",250],k:["苗栗縣",250],n:["彰化縣",150],m:["南投縣",60],t:["屏東縣",100],c:["基隆市",40],g:["宜蘭縣",100],u:["花蓮縣",40],v:["台東縣",20],x:["澎湖縣",5],w:["金門縣",5],z:["連江縣",0]};
var args=process.argv.slice(2),codes=String(args.shift()||"").toLowerCase();if(args.length<2||!codes||codes.split("").some(function(k){return !ALL[k];}))fail("用法：node build_builders_v2.js <縣市代碼 e、iqp、b、h 或 d> <buildcase.json> <輸出 builders.js> [公司登記.json]");
var raw;try{raw=JSON.parse(fs.readFileSync(args[0],"utf8"));}catch(e){fail("讀不到輸入檔或不是 JSON："+e.message);}
var C={},MINS={};codes.split("").forEach(function(k){C[k]=ALL[k][0];MINS[ALL[k][0]]=ALL[k][1];});
var by={},cnt={},total=0,maxDecl="",noBuilder=0;
Object.keys(C).forEach(function(k){
  var t=raw[k+"_lvr_buildcase.csv"];if(!t)fail("輸入檔缺少 "+k+"_lvr_buildcase.csv");
  var rows=parseCSV(t),h=rows[0]||[];
  var ix=function(n){var j=h.indexOf(n);if(j<0)fail(k+"_lvr_buildcase.csv 找不到欄位「"+n+"」（官方欄位可能改了）");return j;};
  var c={town:ix("鄉鎮市區"),name:ix("建案名稱"),b:ix("起造人"),hh:ix("層棟戶數"),decl:ix("申報備查日期"),reg:ix("第1次登記日期")};
  var m=by[C[k]]={};cnt[C[k]]=0;
  for(var i=1;i<rows.length;i++){var r=rows[i];if(r.length<h.length-2)continue;
    var name=(r[c.name]||"").trim(),town=(r[c.town]||"").trim();if(!name||town==="TOWN")continue;
    var braw=(r[c.b]||"").replace(/\s+/g," ").trim();if(!braw){noBuilder++;continue;}
    var decl=(r[c.decl]||"").trim();if(/^\d{7}$/.test(decl)&&decl>maxDecl)maxDecl=decl;
    var key=norm(name),e=[town,company(braw),braw,(r[c.hh]||"").trim(),decl,(r[c.reg]||"").trim()];
    var a=m[key]||(m[key]=[]);
    if(!a.some(function(x){return x[0]===e[0]&&x[1]===e[1]&&x[4]===e[4];}))a.push(e);
    cnt[C[k]]++;total++;}
});
var problems=[];
Object.keys(cnt).forEach(function(c){if(cnt[c]<MINS[c])problems.push(c+" 只有 "+cnt[c]+" 筆備查建案，少於 "+MINS[c]);});
if(!/^\d{7}$/.test(maxDecl))problems.push("找不到有效的申報備查日期");
var summary={ok:!problems.length,total:total,byCounty:cnt,latestDeclare:maxDecl,noBuilder:noBuilder};
if(problems.length){summary.problems=problems;console.log(JSON.stringify(summary));process.exit(1);}
var coAll={};Object.keys(by).forEach(function(c){Object.keys(by[c]).forEach(function(k){by[c][k].forEach(function(e){parts(e[1]).forEach(function(p){coAll[p]=1;});});});});
if(args[1]==="--names"){var names=Object.keys(coAll).sort();fs.writeFileSync(args[2],JSON.stringify(names));summary.names=names.length;console.log(JSON.stringify(summary));process.exit(0);}
var co=null,coHit=0;
if(args[2]){var reg;try{reg=JSON.parse(fs.readFileSync(args[2],"utf8"));}catch(e){fail("讀不到公司登記檔："+e.message);}
  co={};Object.keys(coAll).forEach(function(p){var r=reg[p];if(r&&!co[p]){co[p]=[r[0],r[2]||0,r[3]||0,r[4]||"",r[5]||"",r[6]||"",r[7]||"",r[8]?1:0];coHit++;}});
  summary.companies=Object.keys(coAll).length;summary.companiesWithId=coHit;
  if(coHit<summary.companies*0.7){summary.ok=false;summary.problems=["只有 "+coHit+"／"+summary.companies+" 家公司查到統編，少於七成（公司登記檔可能不完整）"];console.log(JSON.stringify(summary));process.exit(1);}}
var d=new Date(),asof=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
fs.writeFileSync(args[1],"/* 預售屋建案備查資料（內政部），由 build_builders_v2.js 產生，請勿手動修改。 */\nwindow.BUILDERS="+JSON.stringify(co?{asof:asof,latest:maxDecl,n:total,by:by,co:co}:{asof:asof,latest:maxDecl,n:total,by:by}).replace(/</g,"\\u003c")+";\n");
summary.bytes=fs.statSync(args[1]).size;console.log(JSON.stringify(summary));
