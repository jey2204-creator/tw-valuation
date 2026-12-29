/* 嘉義＋雲林實價登錄行情板 資料建置腳本（自動更新用）。請勿手動修改。2026-12-09 加入預售屋解約情形、雲林縣；2026-12-10 加入地段（地段行情圖用）；2026-12-11 特殊交易關鍵字加入國防部、官兵、零星餘屋、眷改（新榮路35巷國防部餘屋價售官兵約 51 筆，單價 5.4～5.7 萬／坪）；2026-12-12 車位有價格但車位面積登記為 0 時，單價改用總價÷總面積（和內政部網站相同，含車位），旗標 16；同日加主建物占比（千分比，索引 19）與車位總價（千元，索引 20）；2026-12-14 加車位坪數（登記或推估）、車位類別、陽台、附屬建物（索引 21～25，坪數拆解用）；2026-12-17 預售保留舊季：main.json 裡比最近 20 季更早的季別只有預售 B 檔(fetch_lvr.py 從 110S4 起多抓)，這些「只有預售的季」不做每季筆數檢查，也不算進 seasons 標示(標示＝成屋有檔的第一季，舊資料 hist.js 的排程靠它判斷缺口)，另外記在 BUILTIN.pre。 */

"use strict";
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
        else if(pkP>0&&!(pkA>0)&&areaM>0){unit=total/(areaM*PING);park=1;pin=true;} // 車位面積沒分開登記：扣了車位價卻沒扣坪數會偏低約 15～20%，改成含車位（和內政部網站相同）
        else{unit=num(g(c.unit))/PING;park=2;}
      }else unit=num(g(c.unit))/PING;
      if(!unit&&areaM>0)unit=total/(areaM*PING);
    }
    var mainM=num(g(c.main)), mr=(!isLand&&!isPark&&areaM>0&&mainM>0&&mainM<=areaM*1.001)?Math.round(mainM/areaM*1000):0; // 主建物占比（千分比），和內政部網站的「主建物佔比」相同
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

/* ===== 建置：node build.js <main.json> <land.json> <輸出 data.js> ===== */
var fs=require('fs');
var GRID={"竹村段":{"西區":9,"?":1},"頭港段":{"?":1,"西區":10},"溪厝段":{"西區":12},"竹村段貨轉小段":{"西區":3},"何庄段":{"西區":12},"鳥岫段":{"西區":13},"大溪段":{"西區":7},"溪東段":{"西區":10},"育人段":{"西區":9},"下埤段":{"西區":10},"北湖段":{"西區":13},"劉厝段玉山小段":{"西區":7},"劉厝段劉厝小段":{"西區":3,"?":1},"大溪厝段":{"西區":2},"港子坪段":{"西區":12},"陳厝段":{"西區":1},"車店段":{"?":1,"西區":61},"港子坪段港坪小段":{"西區":2},"劉厝段":{"西區":4},"竹圍子段三小段":{"西區":3},"北園段":{"西區":24},"竹圍子段":{"西區":89},"湖子內段湖內小段":{"西區":5},"車店段車店小段":{"西區":45},"竹圍子段二小段":{"西區":6},"竹圍子段一小段":{"西區":2},"湖子內段新民小段":{"西區":6},"湖子內段":{"西區":2},"北社尾段":{"西區":24},"北社尾段保安小段":{"西區":27},"湖內段":{"西區":5},"荖藤段":{"東區":11,"西區":1},"湖子內段湖美小段":{"西區":10},"下路頭段":{"西區":21,"東區":22},"末廣段四小段":{"西區":5},"白川段":{"西區":9},"埤子頭段":{"西區":91,"東區":1},"黑金段":{"西區":26},"埤子頭段新厝小段":{"西區":14},"新厝段":{"西區":6,"東區":1},"湖東段":{"西區":1},"新白川段":{"西區":9},"新富段八小段":{"西區":6},"榮段七小段":{"西區":2},"遠東段":{"東區":13,"?":1},"導明段":{"西區":20,"東區":1},"新富段五小段":{"西區":4},"西門段五小段":{"西區":4},"榮段四小段":{"西區":5},"大業段":{"東區":4},"湖子內段興安小段":{"東區":4},"永安段":{"西區":10},"榮段二小段":{"西區":10},"新富段二小段":{"西區":6},"西門段二小段":{"西區":3},"檜段三小段":{"西區":3,"東區":27},"台斗坑段":{"西區":5,"東區":32},"同興段":{"東區":10},"中庄段":{"西區":2,"東區":4},"南門段六小段":{"東區":5,"西區":1},"元段六小段":{"東區":5},"崇文段":{"東區":8,"西區":2},"北門段五小段":{"東區":4},"檜段四小段":{"東區":5},"興村段":{"東區":4},"南門段二小段":{"東區":7},"南田段":{"東區":20},"雲檜段":{"東區":35},"北門段二小段":{"東區":5},"元段三小段":{"東區":4},"頂安段":{"東區":1},"安寮段":{"東區":10},"宣信段":{"東區":20},"中山段六小段":{"東區":5},"民族段五小段":{"東區":4},"興業段":{"東區":12},"東門段七小段":{"東區":3},"新太平段":{"東區":38},"頂庄段":{"東區":7},"軍輝段":{"東區":3},"立仁段":{"東區":4},"新興段":{"東區":27},"頂寮段":{"東區":5},"民族段二小段":{"東區":4},"東門段四小段":{"東區":8},"中山段三小段":{"東區":7},"彌陀段":{"東區":36},"草地尾段":{"東區":12},"東川段":{"東區":47},"中山段一小段":{"東區":7},"盧厝段":{"東區":47},"山下段":{"東區":5},"後庄段":{"東區":14},"長竹段":{"東區":24},"短竹段":{"東區":17},"崎頂段":{"東區":10},"八掌段":{"東區":15},"蘭潭段":{"東區":25},"鹿寮段":{"東區":13},"盧東段":{"東區":16},"仁義段":{"東區":13},"竹圍子段中興小段":{"西區":6},"竹圍子段友愛小段":{"西區":5},"末廣段五小段":{"西區":2},"垂楊段":{"西區":5},"末廣段三小段":{"西區":2},"西門段九小段":{"西區":3},"末廣段二小段":{"西區":2},"西門段七小段":{"西區":4},"培元段":{"西區":7},"新富段七小段":{"西區":3},"榮段六小段":{"西區":3},"新富段六小段":{"西區":3},"西門段六小段":{"西區":2},"榮段五小段":{"西區":3},"新富段四小段":{"西區":3},"西門段四小段":{"西區":3},"榮段三小段":{"西區":5},"西門段三小段":{"西區":3},"新富段三小段":{"西區":3},"檜段七小段":{"西區":1},"新富段一小段":{"西區":5},"西門段一小段":{"西區":2},"北門段七小段":{"西區":3},"檜段六小段":{"東區":2},"北門段六小段":{"東區":4},"檜段五小段":{"東區":2},"南門段五小段":{"東區":3},"元段五小段":{"東區":3},"北門段四小段":{"東區":3},"南門段四小段":{"東區":3},"元段四小段":{"東區":3},"北門段三小段":{"東區":4},"南門段三小段":{"東區":1},"檜段二小段":{"東區":1},"元段二小段":{"東區":3},"北門段一小段":{"東區":1},"檜段一小段":{"東區":1},"元段一小段":{"東區":1},"南門段一小段":{"東區":2},"東門段八小段":{"東區":2},"中山段七小段":{"東區":3},"東門段六小段":{"東區":1},"芳安段":{"東區":9},"民族段四小段":{"東區":4},"中山段五小段":{"東區":4},"東門段五小段":{"東區":2},"民族段三小段":{"東區":3},"中山段四小段":{"東區":3},"民族段一小段":{"東區":2},"東門段建國小段":{"東區":8},"中山段二小段":{"東區":3},"彌陀段日新小段":{"東區":4}};
function fail(msg){console.log(JSON.stringify({ok:false,error:msg}));process.exit(1);}
var args=process.argv.slice(2);if(args.length<3)fail('用法：node build.js <main.json> <land.json> <輸出 data.js>');
var raw,land;try{raw=JSON.parse(fs.readFileSync(args[0],'utf8'));land=JSON.parse(fs.readFileSync(args[1],'utf8'));}catch(e){fail('讀不到輸入檔或不是 JSON：'+e.message);}
var hw=function(s){return String(s||'').replace(/[０-９]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0);});};
/* 納入的縣市。順序就是頁面「縣市」選單的順序。 */
var C={I:'嘉義市',Q:'嘉義縣',P:'雲林縣'},CNAMES=['嘉義市','嘉義縣','雲林縣'],rows=[],seen={},perSeason={},perCS={},seasons={},seasonsA={};
Object.keys(raw).sort().forEach(function(k){var m=/^(\d+)S(\d)_([IQP])_lvr_land_([AB])\.csv$/.exec(k);if(!m)return;var s=m[1]+'S'+m[2];seasons[s]=1;if(m[4]==='A')seasonsA[s]=1;
  toRows(parseCSV(raw[k]),m[4].toLowerCase(),C[m[3]]).forEach(function(r){if(seen[r.id])return;seen[r.id]=1;rows.push(r);perSeason[s]=(perSeason[s]||0)+1;perCS[r.c+s]=(perCS[r.c+s]||0)+1;});});
var sList=Object.keys(seasons).sort(function(a,b){var x=a.split('S'),y=b.split('S');return (x[0]-y[0])||(x[1]-y[1]);});
if(!sList.length)fail('輸入檔裡沒有任何季別資料');
/* sFull＝成屋 A 檔也有的季(完整季)；更早、只有預售的季是 sPre */
var sFull=sList.filter(function(s){return seasonsA[s];}),sPre=sList.filter(function(s){return !seasonsA[s];});
if(!sFull.length)fail('輸入檔裡沒有任何成屋季別');
var sd={};Object.keys(GRID).forEach(function(s){var e=GRID[s],E=e['東區']||0,W=e['西區']||0;if(!E&&!W)return;sd[s]=Math.min(E,W)/(E+W)>=0.25?null:(E>W?'東區':'西區');});
var parent=function(s){return s.slice(0,s.indexOf('段')+1);},idSec={};
Object.keys(land).forEach(function(k){parseCSV(land[k]).slice(2).forEach(function(r){if(r[0]&&r[1])(idSec[r[0]]=idSec[r[0]]||[]).push(r[1].trim());});});
function secDist(s){if(s in sd)return sd[s];var set={};Object.keys(sd).forEach(function(x){if(parent(x)===parent(s)&&sd[x])set[sd[x]]=1;});var ks=Object.keys(set);return ks.length===1?ks[0]:undefined;}
var road=function(a){var m=/^(?:嘉義市){1,2}(.+?(?:路|街|大道)(?:[一二三四五六七八九十]段)?)/.exec(a);return m?m[1]:'';};
var city=rows.filter(function(r){return r.c==='嘉義市';}),st={sec:0,road:0,none:0},rd={};
city.forEach(function(r){var v={};(idSec[r.id]||[]).forEach(function(s){var d=secDist(s);if(d)v[d]=(v[d]||0)+1;});var e=Object.keys(v).sort(function(a,b){return v[b]-v[a];});r._d=e.length?e[0]:null;});
city.forEach(function(r){if(r._d){var k=road(r.addr);if(k){rd[k]=rd[k]||{'東區':0,'西區':0};rd[k][r._d]++;}}});
city.forEach(function(r){if(r._d){r.d=r._d;st.sec++;}else{var k=road(r.addr),e=k&&rd[k];if(e&&e['東區']+e['西區']>=5&&Math.max(e['東區'],e['西區'])/(e['東區']+e['西區'])>=0.9){r.d=e['東區']>e['西區']?'東區':'西區';st.road++;}else{r.d='未分區';st.none++;}}delete r._d;});
/* 地段：每筆成交取土地明細裡出現最多次的地段名（地段行情圖用；三個縣市都需要土地明細檔） */
rows.forEach(function(r){var a=idSec[r.id];if(!a||!a.length)return;var c={},b=null;a.forEach(function(s){c[s]=(c[s]||0)+1;if(b===null||c[s]>c[b])b=s;});r.sn=b;});
/* 車位坪數推估（2026-12-14）：有車位但車位面積登記為 0 的成屋——
   2＝同棟有主建物、陽台、附屬建物都相同、沒車位的戶，總面積差＝車位面積；3＝同棟其他戶登記或推估的車位面積中位數。 */
var bkey=function(r){var m=/^(.*?號)/.exec(hw(r.addr).replace(/之\d+號/,'號'));return m?r.c+m[1]:'';};
var bld={};rows.forEach(function(r){if(r.k!=='a'||!(r._M>0))return;var k=bkey(r);if(!k)return;(bld[k]=bld[k]||[]).push(r);});
var near=function(a,b){return Math.abs(a-b)<0.05;},pkInf={two:0,three:0};
Object.keys(bld).forEach(function(k){var L=bld[k],np=L.filter(function(r){return !r.hasPk;}),vals=[];
  L.forEach(function(r){if(r.pkS===1)vals.push(r.pkA);});
  L.forEach(function(r){if(!r.hasPk||r.pkA>0)return;var d=[];np.forEach(function(q){if(near(q._M,r._M)&&near(q._B,r._B)&&near(q._F,r._F)&&r._A-q._A>=3.3&&r._A-q._A<=50)d.push(r._A-q._A);});
    if(d.length){r.pkA=median(d);r.pkS=2;vals.push(r.pkA);pkInf.two++;}});
  if(vals.length)L.forEach(function(r){if(r.hasPk&&!(r.pkA>0)){r.pkA=median(vals);r.pkS=3;pkInf.three++;}});});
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
/* 解約：cv＝該筆所在的檔案有「解約情形」欄位（可追蹤），cd＝解約日 */
var track=rows.filter(function(r){return r.k==='b'&&r.cv;}),cancels=track.filter(function(r){return r.cd>0;});
var badCancel=cancels.filter(function(r){return r.cd<r.date||Math.floor(r.cd/100)>latest+100;}).length;
/* 各縣市的門檻：min 每季最少筆數、lastMin 最新一季最少筆數、med 近 12 個月單價中位數合理範圍（萬／坪）、recentMin 近 12 個月有效成交最少筆數 */
var LIM={'嘉義市':{min:400,lastMin:500,med:[12,50],recentMin:800},'嘉義縣':{min:700,lastMin:900,med:[12,50],recentMin:700},'雲林縣':{min:1000,lastMin:1200,med:[10,45],recentMin:1100}};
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
  if(secPct<90)problems.push(c+' 只有 '+secPct+'% 的成交對得到地段，少於 90%（該縣市的土地明細檔 *_land.csv 可能沒抓到，請確認用的是新版 fetch-steps.md）');});
var summary={ok:true,seasons:sFull.length,first:sFull[0],last:last,rows:rows.length,lastSeasonRows:perSeason[last]||0,latestTradeMonth:latest,cityUnassignedPct:+(st.none/Math.max(1,city.length)*100).toFixed(2),byCounty:byCounty,presaleTrackable:track.length,cancels:cancels.length,cancelPct:+(cancels.length/Math.max(1,track.length)*100).toFixed(2)};
if(sFull.length<16)problems.push('季數只有 '+sFull.length+'，少於 16');
/* 只有預售的季：要排在所有完整季之前、季別連續、每季三縣市合計至少 300 筆預售 */
if(sPre.length){summary.presaleFirst=sPre[0];summary.presaleOnlySeasons=sPre.length;summary.presaleOnlyRows=sPre.reduce(function(n,s){return n+(perSeason[s]||0);},0);
  if(sList.indexOf(sFull[0])!==sPre.length)problems.push('只有預售的季('+sPre.join('、')+')沒有全部排在完整季之前，可能有成屋檔沒抓到');
  sPre.forEach(function(s){if((perSeason[s]||0)<300)problems.push('只有預售的季 '+s+' 只有 '+(perSeason[s]||0)+' 筆，少於 300');});}
for(var gi=1;gi<sList.length;gi++){var ga=sList[gi-1].split('S'),gb=sList[gi].split('S');if((+gb[0])*4+(+gb[1])-((+ga[0])*4+(+ga[1]))!==1)problems.push('季別不連續：'+sList[gi-1]+' 之後是 '+sList[gi]);}
if(rows.length<80000||rows.length>300000)problems.push('總筆數 '+rows.length+' 不在 80,000～300,000 的合理範圍');
if(latest<lastStartYm)problems.push('最新交易月份 '+latest+' 早於最新一季的起始月 '+lastStartYm);
if(summary.cityUnassignedPct>5)problems.push('嘉義市未分區比例 '+summary.cityUnassignedPct+'% 超過 5%');
if(track.length<1000)problems.push('有「解約情形」欄位的預售成交只有 '+track.length+' 筆，少於 1,000（官方欄位名稱可能改了）');
if(cancels.length<20)problems.push('解約紀錄只有 '+cancels.length+' 筆，少於 20（「解約情形」欄位格式可能改了）');
if(summary.cancelPct>15)problems.push('解約率 '+summary.cancelPct+'% 超過 15%，不合理');
if(badCancel>cancels.length*0.1)problems.push('有 '+badCancel+' 筆解約日早於成交日或晚於最新月份，日期解析可能有誤');
if(problems.length&&process.argv.indexOf('--force')<0){summary.ok=false;summary.problems=problems;console.log(JSON.stringify(summary));process.exit(1);}
var dict={c:CNAMES.slice(),d:[],t:[],y:[],s:[],p:[],h:[]},dix={c:{},d:{},t:{},y:{},s:{},p:{},h:{}};dict.c.forEach(function(v,i){dix.c[v]=i;});
var ix=function(k,v){var i=dix[k][v];if(i===undefined){i=dict[k].length;dict[k].push(v);dix[k][v]=i;}return i;};
/* 每列第 17 格（索引 16）的旗標：1 特殊交易、2 含增建、4 部分解約、8 可追蹤解約、16 單價含車位（車位面積沒分開登記）；第 18 格（索引 17）是解約日（西元 yyyymmdd，沒有解約為 0）；
   第 19 格（索引 18）是地段在 dict.s 的索引（沒有地段為 -1）；第 20 格（索引 19）主建物占比（千分比，沒有為 0）；第 21 格（索引 20）車位總價（千元，沒有為 0）。
   第 22 格（索引 21）車位坪數×10（0＝沒有）；第 23 格（索引 22）車位類別在 dict.p 的索引（−1＝沒有）；第 24 格（索引 23）陽台坪數×10；第 25 格（索引 24）附屬建物坪數×10；
   第 26 格（索引 25）車位坪數來源：0 沒有、1 登記、2 同棟同格局推估、3 同棟中位數推估。
   後面的格子都是 0／沒有時就省略，所以列可能是 17、18、19、21 或 26 格。 */
var out=rows.map(function(r){var a=[r.id,ix('c',r.c),ix('d',r.d),r.k==='b'?1:0,ix('t',r.t),hw(r.addr),r.proj||0,r.date,ix('y',r.type),r.age==null?-1:r.age,Math.round(r.area*10)/10,r.total,Math.round(r.unit),r.park,r.rooms.replace(/房|廳/g,'-').replace('衛',''),hw(r.floor),(r.sp?1:0)|(r.ex?2:0)|(r.cp?4:0)|(r.cv?8:0)|(r.pin?16:0)|(r.xf?32:0)|(r.xs?64:0)|(r.xr?128:0)];var pk10=r.pkA>0?Math.round(r.pkA*PING*10):0,b10=Math.round(r._B*PING*10),f10=Math.round(r._F*PING*10),ext=pk10||r.pkT||b10||f10;
  if(r.cd||r.sn||r.mr||r.pp||ext)a.push(r.cd||0);if(r.sn||r.mr||r.pp||ext)a.push(r.sn?ix('s',r.sn):-1);if(r.mr||r.pp||ext){a.push(r.mr);a.push(r.pp);}
  if(ext){a.push(pk10);a.push(r.pkT?ix('p',r.pkT):-1);a.push(b10);a.push(f10);a.push(pk10?r.pkS:0);}
  if(r.gid||r.xa){if(a.length<18)a.push(r.cd||0);if(a.length<19)a.push(r.sn?ix('s',r.sn):-1);if(a.length<21){a.push(r.mr);a.push(r.pp);}if(a.length<26)a.push(0,-1,0,0,0);a.push(r.gid||0);a.push(r.xa?Math.round(r.xa/1000):0);}
  /* 2026-12-15 銷控表：預售的棟及號放在索引 28（dict.h），前面不足的格子補 0／−1 */
  if(r.k==='b'&&r._bh){if(a.length<18)a.push(r.cd||0);if(a.length<19)a.push(r.sn?ix('s',r.sn):-1);if(a.length<21){a.push(r.mr);a.push(r.pp);}if(a.length<26)a.push(0,-1,0,0,0);if(a.length<28){a.push(r.gid||0);a.push(r.xa?Math.round(r.xa/1000):0);}a.push(ix('h',hw(r._bh).replace(/\s+/g,'')));}
  return a;});
var label=function(s){var q=s.split('S');return q[0]+'年第'+q[1]+'季';};
fs.writeFileSync(args[2],'window.BUILTIN='+JSON.stringify(sPre.length?{seasons:label(sFull[0])+'至'+label(last),pre:label(sPre[0]),dict:dict,rows:out}:{seasons:label(sFull[0])+'至'+label(last),dict:dict,rows:out}).replace(/</g,'\\u003c')+';');
summary.sections=dict.s.length;summary.units={rows:out.filter(function(a){return a.length>28;}).length,names:dict.h.length};summary.parkAreaInferred=pkInf;summary.presaleTransfer=xst;summary.bytes=fs.statSync(args[2]).size;if(problems.length)summary.problems=problems;console.log(JSON.stringify(summary));
