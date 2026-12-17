/* 竹竹苗(新竹市、新竹縣、苗栗縣)實價登錄行情板 資料建置腳本。由 mk_build_hsz.py 從新北版 build_ntp.js(2026-12-16)產生：解析規則、特殊交易關鍵字、data.js 格式都相同；
   差別：三個縣市(官方代碼 O 新竹市、J 新竹縣、K 苗栗縣)；新竹市的官方資料沒有分區，依每筆成交的土地地段判定東區、北區、香山區(做法和嘉義・雲林板的嘉義市相同，
   GRID 是國土測繪中心取樣得到的「地段 → 各區取樣點數」)，判不出來的列「未分區」；發布前檢查門檻；輸出檔數(NPART)。
   用法：node build_hsz.js <main.json> <land.json> <輸出 data.js>
   輸出固定拆成 NPART 個檔：data.js(字典＋第一段)、data2.js、data3.js…(放在同一個資料夾)。全部都要發布。 */
/* 2026-12-17 預售保留舊季：main.json 裡比最近 20 季更早的季別只有預售 B 檔(抓檔腳本從 110S4 起多抓)，這些「只有預售的季」不做每季筆數檢查，也不算進 seasons 標示(標示＝成屋有檔的第一季)，另外記在 BUILTIN.pre。 */
"use strict";
var NPART=3;
var PING = 0.3025;
var SPECIAL = /親友|親屬|二親等|員工|共有人|特殊關係|關係人|急買|急賣|瑕疵|凶宅|債務|債權|毛胚|協議價購|畸零地|地上權|政府機關|公共設施保留地|塔位|國防部|官兵|零星餘屋|眷改/;
var EXTRA = /增建|加蓋|未登記建物|陽台外推|夾層/;
/* 預售轉約（2026-12-14）：備註關鍵字與讓渡金額解析 */
var XFER=/原買方|轉讓|讓渡|換約|轉售/, XNOT=/退戶|解約後/;
var CND={"零":0,"〇":0,"一":1,"壹":1,"二":2,"貳":2,"兩":2,"三":3,"參":3,"叁":3,"四":4,"肆":4,"五":5,"伍":5,"六":6,"陸":6,"七":7,"柒":7,"八":8,"捌":8,"九":9,"玖":9},CNU={"十":10,"拾":10,"百":100,"佰":100,"千":1000,"仟":1000};
function cnNum(t){var tot=0,sec=0,n=0,ok=false;for(var i=0;i<t.length;i++){var ch=t[i];if(ch in CND){n=CND[ch];ok=true;}else if(ch in CNU){sec+=(n||1)*CNU[ch];n=0;ok=true;}else if(ch==="萬"){tot+=(sec+n)*1e4;sec=0;n=0;}else if(ch==="億"){tot+=(sec+n)*1e8;sec=0;n=0;}else return NaN;}return ok?tot+sec+n:NaN;}
function xferAmt(note){var t=String(note||"").replace(/[０-９]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0);});
  var m=/(?:讓渡|轉讓|轉售)(?:總價金|金額|價金|價格|總價)?(?:為|:|：)?\s*(?:新[台臺]幣)?\s*([0-9][0-9,，.]*)\s*(萬)?/.exec(t);
  if(m){var v=parseFloat(m[1].replace(/[,，]/g,""));if(!isFinite(v)||v<=0)return 0;return m[2]||v<1e5?v*1e4:v;}
  m=/(?:讓渡|轉讓|轉售)(?:總價金|金額|價金|價格|總價)(?:為|:|：)?\s*(?:新[台臺]幣)?([零〇一二三四五六七八九壹貳參叁肆伍陸柒捌玖十拾百佰千仟萬億兩]+)/.exec(t);
  if(m){var w=cnNum(m[1]);return isFinite(w)&&w>=1e5?w:0;}return 0;}

function parseCSV(text){
  var rows=[],row=[],f="",q=false,i=0,n=text.length,c;
  if(text.charCodeAt(0)===0xFEFF)i=1;
  for(;i<n;i++){
    c=text[i];
    if(q){
      if(c==='"'){ if(text[i+1]==='"'){f+='"';i++;} else q=false; }
      else f+=c;
    }else if(c==='"')q=true;
    else if(c===','){row.push(f);f="";}
    else if(c==='\n'){row.push(f);f="";rows.push(row);row=[];}
    else if(c!=='\r')f+=c;
  }
  if(f!==""||row.length){row.push(f);rows.push(row);}
  return rows;
}
function num(s){var v=parseFloat(String(s==null?"":s).replace(/,/g,""));return isFinite(v)?v:0;}
function rocDate(s){ // 1150703 → {y:2026,m:7,d:3}
  s=String(s||"").trim(); if(!/^\d{6,7}$/.test(s))return null;
  var d=+s.slice(-2),m=+s.slice(-4,-2),y=+s.slice(0,-4)+1911;
  if(m<1||m>12)return null; return {y:y,m:m,d:d||1};
}
function toRows(table,kind,county){
  if(table.length<2)return [];
  var head=table[0].map(function(h){return h.replace(/[\s()（）]/g,"");});
  function ix(){for(var a=0;a<arguments.length;a++){var j=head.indexOf(arguments[a]);if(j>=0)return j;}return -1;}
  var c={dist:ix("鄉鎮市區"),tgt:ix("交易標的"),addr:ix("土地位置建物門牌","土地區段位置建物區段門牌"),date:ix("交易年月日"),
    lvl:ix("移轉層次"),tot:ix("總樓層數"),type:ix("建物型態"),built:ix("建築完成年月"),area:ix("建物移轉總面積平方公尺"),
    land:ix("土地移轉總面積平方公尺"),r:ix("建物現況格局-房"),h:ix("建物現況格局-廳"),b:ix("建物現況格局-衛"),
    price:ix("總價元"),unit:ix("單價元平方公尺"),pkType:ix("車位類別"),pkArea:ix("車位移轉總面積平方公尺"),pkPrice:ix("車位總價元"),
    note:ix("備註"),id:ix("編號"),proj:ix("建案名稱"),can:ix("解約情形"),main:ix("主建物面積"),bh:ix("棟及號"),att:ix("附屬建物面積"),bal:ix("陽台面積")};
  if(c.dist<0||c.price<0||c.date<0)return [];
  var out=[];
  for(var i=1;i<table.length;i++){
    var r=table[i]; if(r.length<head.length-2)continue;
    var g=function(j){return j>=0&&r[j]!=null?r[j].trim():"";};
    var dt=rocDate(g(c.date)); if(!dt)continue; // 也會略過英文標題列
    var total=num(g(c.price)); if(total<=0)continue;
    var tgt=g(c.tgt), isLand=tgt==="土地", isPark=tgt==="車位";
    var areaM=num(g(c.area)), pkA=num(g(c.pkArea)), pkP=num(g(c.pkPrice)), pkT=g(c.pkType);
    var unit=0, park=0, pin=false;
    if(isLand){ unit=num(g(c.unit))/PING; }
    else if(!isPark){
      if(pkT||pkA>0||pkP>0){
        if(pkP>0&&pkA>0&&areaM-pkA>0){unit=(total-pkP)/((areaM-pkA)*PING);park=1;}
        else if(pkP>0&&!(pkA>0)&&areaM>0){unit=total/(areaM*PING);park=1;pin=true;} // 車位面積沒分開登記：改成含車位（和內政部網站相同）
        else{unit=num(g(c.unit))/PING;park=2;}
      }else unit=num(g(c.unit))/PING;
      if(!unit&&areaM>0)unit=total/(areaM*PING);
    }
    var mainM=num(g(c.main)), mr=(!isLand&&!isPark&&areaM>0&&mainM>0&&mainM<=areaM*1.001)?Math.round(mainM/areaM*1000):0; // 主建物占比（千分比）
    var bd=rocDate(g(c.built)), age=bd?Math.max(0,dt.y-bd.y):null;
    var note=g(c.note), type=g(c.type).split("(")[0].split("（")[0];
    var rooms=(c.r>=0&&(num(g(c.r))||num(g(c.h))))?num(g(c.r))+"房"+num(g(c.h))+"廳"+num(g(c.b))+"衛":"";
    var lvl=g(c.lvl), tot=g(c.tot);
    var cm=/(\d{6,7})\s*(全部|部分)?解約/.exec(g(c.can)), cdt=cm?rocDate(cm[1]):null; // 解約情形，例如 1130512全部解約
    out.push({id:g(c.id)||(county+g(c.addr)+g(c.date)+total),c:county,d:g(c.dist),k:kind,t:tgt,addr:g(c.addr),proj:g(c.proj),
      date:dt.y*10000+dt.m*100+dt.d,ym:dt.y*100+dt.m,type:type||(isLand?"土地":"其他"),age:age,
      area:(isLand?num(g(c.land)):areaM)*PING,total:total,unit:unit,park:park,rooms:rooms,
      floor:lvl?(lvl.length>8?lvl.slice(0,8)+"…":lvl)+(tot?"／"+tot:""):"",note:note,sp:SPECIAL.test(note),ex:EXTRA.test(note),
      cd:cdt?cdt.y*10000+cdt.m*100+cdt.d:0,cp:!!(cm&&cm[2]==="部分"),cv:c.can>=0,pin:pin,mr:mr,pp:(!isLand&&!isPark&&pkP>0)?Math.round(pkP/1000):0,
      _bh:g(c.bh),_lv:lvl,xf:kind==="b"&&XFER.test(note)&&!XNOT.test(note),xa:kind==="b"?xferAmt(note):0,_A:areaM,_M:mainM,_F:num(g(c.att)),_B:num(g(c.bal)),pkA:(!isLand&&!isPark)?pkA:0,pkT:(!isLand&&!isPark)?pkT:"",hasPk:!!(pkT||pkA>0||pkP>0),pkS:(!isLand&&!isPark&&pkA>0)?1:0});
  }
  return out;
}
function median(a){if(!a.length)return 0;var s=a.slice().sort(function(x,y){return x-y;}),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2;}

var fs=require('fs');
function fail(msg){console.log(JSON.stringify({ok:false,error:msg}));process.exit(1);}
var args=process.argv.slice(2).filter(function(a){return a!=='--force';});if(args.length<3)fail('用法：node build_ntp.js <main.json> <land.json> <輸出 data.js>');
var raw,land;try{raw=JSON.parse(fs.readFileSync(args[0],'utf8'));land=JSON.parse(fs.readFileSync(args[1],'utf8'));}catch(e){fail('讀不到輸入檔或不是 JSON：'+e.message);}
var hw=function(s){return String(s||'').replace(/[０-９]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0);});};
var C={O:'新竹市',J:'新竹縣',K:'苗栗縣'},CNAMES=['新竹市','新竹縣','苗栗縣'],rows=[],seen={},perSeason={},perCS={},seasons={},seasonsA={};
Object.keys(raw).sort().forEach(function(k){var m=/^(\d+)S(\d)_([OJK])_lvr_land_([AB])\.csv$/.exec(k);if(!m)return;var s=m[1]+'S'+m[2];seasons[s]=1;if(m[4]==='A')seasonsA[s]=1;
  toRows(parseCSV(raw[k]),m[4].toLowerCase(),C[m[3]]).forEach(function(r){if(seen[r.id])return;seen[r.id]=1;rows.push(r);perSeason[s]=(perSeason[s]||0)+1;perCS[r.c+s]=(perCS[r.c+s]||0)+1;});
  raw[k]=null;});
rows.forEach(function(r){if(!r.d)r.d='未分區';}); // 官方資料少數幾筆沒有鄉鎮市區
var sList=Object.keys(seasons).sort(function(a,b){var x=a.split('S'),y=b.split('S');return (x[0]-y[0])||(x[1]-y[1]);});
if(!sList.length)fail('輸入檔裡沒有任何季別資料');
/* sFull＝成屋 A 檔也有的季(完整季)；更早、只有預售的季是 sPre */
var sFull=sList.filter(function(s){return seasonsA[s];}),sPre=sList.filter(function(s){return !seasonsA[s];});
if(!sFull.length)fail('輸入檔裡沒有任何成屋季別');
/* 地段：每筆成交取土地明細裡出現最多次的地段名 */
var idSec={};
Object.keys(land).forEach(function(k){parseCSV(land[k]).slice(2).forEach(function(r){if(r[0]&&r[1])(idSec[r[0]]=idSec[r[0]]||[]).push(r[1].trim());});land[k]=null;});
/* 新竹市分區：每筆成交的土地地段 → 東區／北區／香山區。少數票 ≥ 25% 的地段視為跨區不直接判定；對照表沒有的小段用同一大段其他小段推定；
   地段判不出來時，同一條路已判定的成交 ≥ 5 筆且九成以上同區就用路名推定；否則列「未分區」。 */
var GRID={"曲溪段":{"北區":22,"香山區":1,"東區":7},"成德段":{"北區":25,"香山區":2},"聚吉段":{"北區":9},"中雅段":{"北區":14},"南門段四小段":{"北區":4,"東區":4},"崙子段":{"北區":57,"香山區":3},"南勢段":{"北區":3},"西門段三小段":{"北區":2},"西門段二小段":{"北區":3},"南門段三小段":{"北區":1,"東區":2},"民富段":{"北區":31},"東門段三小段":{"北區":1,"東區":2},"虎林段":{"北區":5,"香山區":60},"西門段一小段":{"北區":4},"中山段三小段":{"北區":3},"中山段二小段":{"北區":2},"中山段一小段":{"北區":4,"東區":1},"新雅段":{"北區":25,"香山區":1},"北門段":{"北區":19},"筧橋段":{"北區":173,"香山區":4},"武陵段":{"北區":29},"光華段":{"北區":13,"東區":7},"福林段":{"北區":31},"民主段":{"北區":5,"東區":10},"自由段":{"北區":24},"士林段":{"北區":5},"新航段":{"北區":2,"香山區":63},"舊社段":{"北區":22},"金雅段":{"北區":10},"前溪段":{"北區":6,"東區":42},"溪橋段":{"北區":1,"東區":23},"古賢段":{"北區":27},"海埔段":{"北區":27,"香山區":136},"港北段":{"北區":51},"港南段":{"北區":1,"香山區":28},"東濱段":{"北區":17},"中寮段":{"北區":14},"康樂段":{"北區":11},"西濱段":{"北區":9},"康朗段":{"北區":15},"海濱段":{"北區":19},"南寮段":{"北區":9},"南華段":{"北區":15},"十塊寮段蟹仔埔小段":{"北區":50},"竹港段":{"北區":23},"新港段":{"北區":18},"見樂段":{"香山區":81},"中隘段":{"香山區":63},"內湖段":{"香山區":67},"麗園段":{"香山區":68},"南興段":{"香山區":46},"南港段":{"香山區":94},"湖港段":{"香山區":28},"延壽段":{"香山區":97},"五福段":{"香山區":24},"大湖段":{"香山區":88},"茄苳段":{"香山區":80},"鹽水段":{"香山區":39},"東香段":{"香山區":107,"東區":1},"海山段":{"香山區":103},"長興段":{"香山區":31},"香村段":{"香山區":91},"青山段":{"香山區":81},"明湖段":{"香山區":2,"東區":69},"朝山段":{"香山區":30},"師院段":{"香山區":93},"美城段":{"香山區":57,"東區":3},"朝山段一小段":{"香山區":2},"美山段":{"香山區":30},"柑林段":{"香山區":47},"醫專段":{"香山區":45},"力行段":{"香山區":96},"大庄段":{"香山區":44},"香美段":{"香山區":12},"香中段":{"香山區":17},"三姓段":{"香山區":17},"仁愛段":{"香山區":30},"信義段":{"香山區":22},"香濱段":{"香山區":28},"唐高段":{"香山區":12},"香雅段":{"香山區":57},"忠孝段":{"香山區":21},"中興段":{"香山區":18},"和平段":{"香山區":12},"樹下段":{"香山區":29},"虎山段":{"香山區":20},"華江段":{"香山區":20},"富山段":{"香山區":1},"風空段":{"東區":33},"科技段":{"東區":96},"南湖段":{"東區":29},"翠湖段":{"東區":29},"高峰段":{"東區":45},"雅溪段":{"東區":44},"科園段科園小段":{"東區":50},"金山段":{"東區":20},"柴橋段":{"東區":13},"古峰段":{"東區":48},"科學段一小段":{"東區":10},"科學段二小段":{"東區":37},"科學段三小段":{"東區":11},"高翠段":{"東區":30},"東橋段":{"東區":8},"科園段龍山小段":{"東區":13},"介壽段":{"東區":7},"仙宮段":{"東區":79},"仙水段":{"東區":8},"關東段":{"東區":8},"新莊段":{"東區":29},"大學段":{"東區":30},"長春段":{"東區":17},"育賢段":{"東區":20},"光武段":{"東區":22},"光鎮段":{"東區":4},"成功段":{"東區":60},"國道段":{"東區":15},"建華段":{"東區":9},"新興段":{"東區":22},"光復段":{"東區":56},"復興段":{"東區":26},"竹蓮段":{"東區":28},"新興段一小段":{"東區":4},"東山段二小段":{"東區":14},"東山段一小段":{"東區":26},"千甲段":{"東區":47},"南門段二小段":{"東區":3},"東明段":{"東區":28},"南門段一小段":{"東區":1},"東光段":{"東區":32},"隆恩段":{"東區":51},"東門段二小段":{"東區":4},"榮光段三小段":{"東區":2},"榮光段二小段":{"東區":3},"中央段":{"東區":14},"台肥段":{"東區":11},"東門段一小段":{"東區":1},"榮光段一小段":{"東區":2},"親仁段一小段":{"東區":1},"親仁段二小段":{"東區":3},"水源段":{"東區":55},"復中段":{"東區":12},"中華段":{"東區":16},"民主段一小段":{"東區":5},"光�讏�":{"東區":1}};
var CITY='新竹市',DN=['東區','北區','香山區'];
var sd={};Object.keys(GRID).forEach(function(s){var e=GRID[s],tot=0,best=null;DN.forEach(function(d){var v=e[d]||0;tot+=v;if(best===null||v>(e[best]||0))best=d;});if(!tot)return;sd[s]=(tot-(e[best]||0))/tot>=0.25?null:best;});
var parent=function(s){return s.slice(0,s.indexOf('段')+1);};
function secDist(s){s=s.replace(/臺/g,'台');if(s in sd)return sd[s];var set={};Object.keys(sd).forEach(function(x){if(parent(x)===parent(s)&&sd[x])set[sd[x]]=1;});var ks=Object.keys(set);return ks.length===1?ks[0]:undefined;}
var road=function(a){var m=/^(?:新竹市){1,2}(.+?(?:路|街|大道)(?:[一二三四五六七八九十]段)?)/.exec(a);return m?m[1]:'';};
var city=rows.filter(function(r){return r.c===CITY;}),st={sec:0,road:0,none:0},rd={};
city.forEach(function(r){var v={};(idSec[r.id]||[]).forEach(function(s){var d=secDist(s);if(d)v[d]=(v[d]||0)+1;});var e=Object.keys(v).sort(function(a,b){return v[b]-v[a];});r._d=e.length?e[0]:null;});
city.forEach(function(r){if(r._d){var k=road(r.addr);if(k){rd[k]=rd[k]||{};rd[k][r._d]=(rd[k][r._d]||0)+1;}}});
city.forEach(function(r){if(r._d){r.d=r._d;st.sec++;}else{var k=road(r.addr),e=k&&rd[k],tot=0,best=null;if(e)DN.forEach(function(d){var v=e[d]||0;tot+=v;if(best===null||v>(e[best]||0))best=d;});
  if(e&&tot>=5&&e[best]/tot>=0.9){r.d=best;st.road++;}else{r.d='未分區';st.none++;}}delete r._d;});
rows.forEach(function(r){var a=idSec[r.id];if(!a||!a.length)return;var c={},b=null;a.forEach(function(s){c[s]=(c[s]||0)+1;if(b===null||c[s]>c[b])b=s;});r.sn=b;});
idSec=null;
/* 車位坪數推估：有車位但車位面積登記為 0 的成屋——2＝同棟主建物、陽台、附屬建物都相同、沒車位的戶，總面積差；3＝同棟其他戶的中位數。 */
var bkey=function(r){var m=/^(.*?號)/.exec(hw(r.addr).replace(/之\d+號/,'號'));return m?r.c+m[1]:'';};
var bld={};rows.forEach(function(r){if(r.k!=='a'||!(r._M>0))return;var k=bkey(r);if(!k)return;(bld[k]=bld[k]||[]).push(r);});
var near=function(a,b){return Math.abs(a-b)<0.05;},pkInf={two:0,three:0};
Object.keys(bld).forEach(function(k){var L=bld[k],np=L.filter(function(r){return !r.hasPk;}),vals=[];
  L.forEach(function(r){if(r.pkS===1)vals.push(r.pkA);});
  L.forEach(function(r){if(!r.hasPk||r.pkA>0)return;var d=[];np.forEach(function(q){if(near(q._M,r._M)&&near(q._B,r._B)&&near(q._F,r._F)&&r._A-q._A>=3.3&&r._A-q._A<=50)d.push(r._A-q._A);});
    if(d.length){r.pkA=median(d);r.pkS=2;vals.push(r.pkA);pkInf.two++;}});
  if(vals.length)L.forEach(function(r){if(r.hasPk&&!(r.pkA>0)){r.pkA=median(vals);r.pkS=3;pkInf.three++;}});});
bld=null;
/* 預售轉約：同一建案、同一戶（棟及號＋移轉層次）的申報分組 */
var xg={},gid=0,xst={note:0,sus:0,resale:0,amt:0};
rows.forEach(function(r){if(r.k!=='b'||!r._bh)return;var k=r.c+'|'+r.d+'|'+r.proj+'|'+hw(r._bh).replace(/\s+/g,'')+'|'+r._lv;(xg[k]=xg[k]||[]).push(r);});
Object.keys(xg).forEach(function(k){var L=xg[k].sort(function(a,b){return a.date-b.date||(a.id<b.id?-1:1);});
  if(L.length>=2||L.some(function(r){return r.xf;})){gid++;L.forEach(function(r){r.gid=gid;});}
  for(var i=1;i<L.length;i++){var p=L[i-1],r=L[i];if(p.date===r.date&&p.total===r.total)continue;if(p.cd>0){r.xr=true;xst.resale++;}else{r.xs=true;xst.sus++;}}});
rows.forEach(function(r){if(r.xf){xst.note++;if(!r.gid){gid++;r.gid=gid;}}if(r.xa)xst.amt++;});
xg=null;
/* 檢查 */
var cnt={},mx=0,latest=0;rows.forEach(function(r){cnt[r.ym]=(cnt[r.ym]||0)+1;if(cnt[r.ym]>mx)mx=cnt[r.ym];});Object.keys(cnt).forEach(function(m){if(cnt[m]>=mx*0.05&&+m>latest)latest=+m;});
var mi=function(ym){return Math.floor(ym/100)*12+ym%100;};
var recent=rows.filter(function(r){return mi(latest)-mi(r.ym)<12&&r.ym<=latest&&r.t!=='土地'&&r.t!=='車位'&&!r.sp&&r.unit>0;});
var last=sList[sList.length-1];
var p=last.split('S'),lastStartYm=(+p[0]+1911)*100+((+p[1]-1)*3+1);
var track=rows.filter(function(r){return r.k==='b'&&r.cv;}),cancels=track.filter(function(r){return r.cd>0;});
var badCancel=cancels.filter(function(r){return r.cd<r.date||Math.floor(r.cd/100)>latest+100;}).length;
/* 門檻：min 每季最少筆數、lastMin 最新一季最少筆數、med 近 12 個月單價中位數合理範圍（萬／坪）、recentMin 近 12 個月有效成交最少筆數 */
var LIM={'新竹市':{min:600,lastMin:700,med:[20,80],recentMin:1200},'新竹縣':{min:1400,lastMin:1500,med:[18,75],recentMin:2000},'苗栗縣':{min:1000,lastMin:1100,med:[12,55],recentMin:1400}},TOTAL=[120000,400000];
var byCounty={},problems=[];
CNAMES.forEach(function(c){var all=rows.filter(function(r){return r.c===c;}),rc=recent.filter(function(r){return r.c===c;}),n=all.length,m=median(rc.map(function(r){return r.unit;}))/10000,L=LIM[c];
  var minS=null,minN=Infinity;sFull.forEach(function(s){var v=perCS[c+s]||0;if(v<minN){minN=v;minS=s;}});
  var secPct=+(all.filter(function(r){return r.sn;}).length/Math.max(1,n)*100).toFixed(1);
  byCounty[c]={rows:n,lastSeasonRows:perCS[c+last]||0,minSeason:minS,minSeasonRows:minN,recent12mMedianWanPerPing:+m.toFixed(1),recent12mCount:rc.length,sectionPct:secPct};
  if(!n){problems.push(c+' 完全沒有資料（檔案可能沒抓到）');return;}
  sFull.forEach(function(s){if((perCS[c+s]||0)<L.min)problems.push(c+' '+s+' 只有 '+(perCS[c+s]||0)+' 筆，少於 '+L.min);});
  if((perCS[c+last]||0)<L.lastMin)problems.push(c+' 最新一季 '+last+' 只有 '+(perCS[c+last]||0)+' 筆，少於 '+L.lastMin);
  if(!(m>=L.med[0]&&m<=L.med[1]))problems.push(c+' 近 12 個月單價中位數 '+m.toFixed(1)+' 萬／坪 不在 '+L.med[0]+'～'+L.med[1]+' 的合理範圍');
  if(rc.length<L.recentMin)problems.push(c+' 近 12 個月有效成交只有 '+rc.length+' 筆，少於 '+L.recentMin);
  if(secPct<90)problems.push(c+' 只有 '+secPct+'% 的成交對得到地段，少於 90%（土地明細檔 *_land.csv 可能沒抓到）');});
var dists={};rows.forEach(function(r){var k=r.c+r.d;dists[k]=(dists[k]||0)+1;});
var summary={ok:true,seasons:sFull.length,first:sFull[0],last:last,rows:rows.length,lastSeasonRows:perSeason[last]||0,latestTradeMonth:latest,districts:Object.keys(dists).length,cityUnassignedPct:+(st.none/Math.max(1,city.length)*100).toFixed(2),cityBy:st,byCounty:byCounty,presaleTrackable:track.length,cancels:cancels.length,cancelPct:+(cancels.length/Math.max(1,track.length)*100).toFixed(2)};
if(sFull.length<16)problems.push('季數只有 '+sFull.length+'，少於 16');
/* 只有預售的季：要排在所有完整季之前、季別連續、每季至少要有預售成交 */
if(sPre.length){summary.presaleFirst=sPre[0];summary.presaleOnlySeasons=sPre.length;summary.presaleOnlyRows=sPre.reduce(function(n,s){return n+(perSeason[s]||0);},0);
  if(sList.indexOf(sFull[0])!==sPre.length)problems.push('只有預售的季('+sPre.join('、')+')沒有全部排在完整季之前，可能有成屋檔沒抓到');
  sPre.forEach(function(s){if(!(perSeason[s]>0))problems.push('只有預售的季 '+s+' 沒有任何預售成交');});}
for(var gi=1;gi<sList.length;gi++){var ga=sList[gi-1].split('S'),gb=sList[gi].split('S');if((+gb[0])*4+(+gb[1])-((+ga[0])*4+(+ga[1]))!==1)problems.push('季別不連續：'+sList[gi-1]+' 之後是 '+sList[gi]);}
if(rows.length<TOTAL[0]||rows.length>TOTAL[1])problems.push('總筆數 '+rows.length+' 不在 '+TOTAL[0]+'～'+TOTAL[1]+' 的合理範圍');
if(latest<lastStartYm)problems.push('最新交易月份 '+latest+' 早於最新一季的起始月 '+lastStartYm);
if(summary.districts<34||summary.districts>38)problems.push('鄉鎮市區數 '+summary.districts+' 不合理(新竹市 3 區＋新竹縣 13＋苗栗縣 18＝34，另有各縣市的未分區)');
if(summary.cityUnassignedPct>5)problems.push('新竹市未分區比例 '+summary.cityUnassignedPct+'% 超過 5%');
if(track.length<1000)problems.push('有「解約情形」欄位的預售成交只有 '+track.length+' 筆，少於 1,000（官方欄位名稱可能改了）');
if(cancels.length<20)problems.push('解約紀錄只有 '+cancels.length+' 筆，少於 20（「解約情形」欄位格式可能改了）');
if(summary.cancelPct>15)problems.push('解約率 '+summary.cancelPct+'% 超過 15%，不合理');
if(badCancel>cancels.length*0.1)problems.push('有 '+badCancel+' 筆解約日早於成交日或晚於最新月份，日期解析可能有誤');
if(problems.length&&process.argv.indexOf('--force')<0){summary.ok=false;summary.problems=problems;console.log(JSON.stringify(summary));process.exit(1);}
var dict={c:CNAMES.slice(),d:[],t:[],y:[],s:[],p:[],h:[]},dix={c:{},d:{},t:{},y:{},s:{},p:{},h:{}};dict.c.forEach(function(v,i){dix.c[v]=i;});
var ix=function(k,v){var i=dix[k][v];if(i===undefined){i=dict[k].length;dict[k].push(v);dix[k][v]=i;}return i;};
/* 列格式與嘉義・雲林版、高雄版相同（見 build_khh.js 的說明）。 */
var out=rows.map(function(r){var a=[r.id,ix('c',r.c),ix('d',r.d),r.k==='b'?1:0,ix('t',r.t),hw(r.addr),r.proj||0,r.date,ix('y',r.type),r.age==null?-1:r.age,Math.round(r.area*10)/10,r.total,Math.round(r.unit),r.park,r.rooms.replace(/房|廳/g,'-').replace('衛',''),hw(r.floor),(r.sp?1:0)|(r.ex?2:0)|(r.cp?4:0)|(r.cv?8:0)|(r.pin?16:0)|(r.xf?32:0)|(r.xs?64:0)|(r.xr?128:0)];
  var pk10=r.pkA>0?Math.round(r.pkA*PING*10):0,b10=Math.round(r._B*PING*10),f10=Math.round(r._F*PING*10),ext=pk10||r.pkT||b10||f10;
  if(r.cd||r.sn||r.mr||r.pp||ext)a.push(r.cd||0);if(r.sn||r.mr||r.pp||ext)a.push(r.sn?ix('s',r.sn):-1);if(r.mr||r.pp||ext){a.push(r.mr);a.push(r.pp);}
  if(ext){a.push(pk10);a.push(r.pkT?ix('p',r.pkT):-1);a.push(b10);a.push(f10);a.push(pk10?r.pkS:0);}
  if(r.gid||r.xa){if(a.length<18)a.push(r.cd||0);if(a.length<19)a.push(r.sn?ix('s',r.sn):-1);if(a.length<21){a.push(r.mr);a.push(r.pp);}if(a.length<26)a.push(0,-1,0,0,0);a.push(r.gid||0);a.push(r.xa?Math.round(r.xa/1000):0);}
  /* 2026-12-15 銷控表：預售的棟及號放在索引 28（dict.h），前面不足的格子補 0／−1 */
  if(r.k==='b'&&r._bh){if(a.length<18)a.push(r.cd||0);if(a.length<19)a.push(r.sn?ix('s',r.sn):-1);if(a.length<21){a.push(r.mr);a.push(r.pp);}if(a.length<26)a.push(0,-1,0,0,0);if(a.length<28){a.push(r.gid||0);a.push(r.xa?Math.round(r.xa/1000):0);}a.push(ix('h',hw(r._bh).replace(/\s+/g,'')));}
  return a;});
rows=null;
var label=function(s){var q=s.split('S');return q[0]+'年第'+q[1]+'季';};
var body=sPre.length?{seasons:label(sFull[0])+'至'+label(last),pre:label(sPre[0]),dict:dict,rows:[]}:{seasons:label(sFull[0])+'至'+label(last),dict:dict,rows:[]},per=Math.ceil(out.length/NPART),enc=function(o){return JSON.stringify(o).replace(/</g,'\\u003c');},files=[],maxB=0;
for(var pi=0;pi<NPART;pi++){var part=out.slice(pi*per,(pi+1)*per),fn=pi?args[2].replace(/\.js$/,(pi+1)+'.js'):args[2];
  if(pi===0){body.rows=part;fs.writeFileSync(fn,'window.BUILTIN='+enc(body)+';');}
  else fs.writeFileSync(fn,'window.BUILTIN.rows=window.BUILTIN.rows.concat('+enc(part)+');');
  var sz=fs.statSync(fn).size;files.push([fn.replace(/^.*\//,''),sz]);if(sz>maxB)maxB=sz;}
if(maxB>30*1024*1024){console.log(JSON.stringify({ok:false,error:'單一資料檔 '+maxB+' 位元組，接近發布上限 32MB，請把 NPART 調大並在 index.html 加上對應的 script'}));process.exit(1);}
summary.sections=dict.s.length;summary.units={rows:out.filter(function(a){return a.length>28;}).length,names:dict.h.length};summary.parkAreaInferred=pkInf;summary.presaleTransfer=xst;summary.perSeason=perSeason;summary.files=files;summary.byDistrict=dists;if(problems.length)summary.problems=problems;console.log(JSON.stringify(summary));
