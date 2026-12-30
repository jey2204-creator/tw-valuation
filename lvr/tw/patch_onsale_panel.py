#!/usr/bin/env python3
"""全台總覽頁加「在售建案(預售)」面板(onsale.js;12 個行情板的在售建案彙總)。
用法:python3 lvr/tw/patch_onsale_panel.py <tw/beta/index.html 或 tw/index.html>
已經套過就不動(看 id="onsalePanel")。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if 'id="onsalePanel"' in s:
    print("已經有面板，不動"); sys.exit(0)

CSS = """#osTiles{margin:0 0 12px}
#osTiles .tile{border-left-color:var(--s4);background:var(--bg)}
#onsalePanel h3{font-family:var(--display);font-weight:600;font-size:15px;margin:18px 0 4px;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#onsalePanel h3 button{font-family:var(--body);font-size:12.5px;padding:2px 10px;border-radius:99px;min-height:28px;border-color:var(--line)}
#onsalePanel h3 a{font-family:var(--body);font-weight:400;font-size:13px;color:var(--accent);white-space:nowrap}
#osTbl td:nth-child(2),#osTown td.w,#osPj td.w{white-space:normal;min-width:4.5em}
#osPj td.w small,#osPj td .ty{color:var(--muted);font-size:11.5px}
#osPj td.st{text-align:center;padding-left:4px;padding-right:2px}
#osPj td.lo{color:var(--up)}
#osPj th,#osPj td{padding:6px 5px}
#osMore{margin:10px 0 0;font-size:13px;padding:3px 12px;border-radius:99px;min-height:32px;border-color:var(--line)}
"""
HTML = """  <section class="panel" id="onsalePanel" aria-label="在售建案">
    <div class="scope"><h2>在售建案(預售)</h2></div>
    <p class="note" id="osInfo" style="margin:-4px 0 10px"></p>
    <div class="tiles" id="osTiles"></div>
    <div class="tscroll"><table id="osTbl"><thead></thead><tbody></tbody></table></div>
    <h3 id="osTownH"></h3>
    <p class="note" id="osTownN" style="margin:0 0 8px"></p>
    <div class="tscroll"><table id="osTown"><thead></thead><tbody></tbody></table></div>
    <h3 id="osPjH"></h3>
    <div class="grp" id="osSt" style="margin:0 0 8px"><button type="button" data-f="">全部</button><button type="button" data-f="g">🟢 銷售中</button><button type="button" data-f="y">🟡 趨緩</button><button type="button" data-f="n">🆕 還沒成交</button></div>
    <div class="tscroll"><table id="osPj"><thead></thead><tbody></tbody></table></div>
    <button type="button" id="osMore" hidden></button>
    <p class="note" style="margin:10px 0 0">這是把 12 個縣市行情板的「在售建案」表合在一起，算法和各板相同:推估剩餘 = 預售備查的戶數 − 已申報的預售成交(不含車位、土地，扣掉解約)。🟢 = 3 個月內有成交，🟡 = 4～9 個月，🆕 = 備查 12 個月內還沒有成交;賣到 95% 以上或超過 9 個月沒成交的建案不列。<b>推估剩餘會比實際多</b>:備查戶數含地主戶、保留戶與店面商辦;成交簽約後約 2 個月才公開;🆕 的建案整案算剩餘。它和上面的「待售新成屋」不是同一件事(那是已經蓋好的)，兩個數字不能相加。110 年 7 月以前開賣的建案沒有備查，不在這裡。要看某個建案的成交與銷控表，到該縣市的行情板打建案名。</p>
  </section>

"""
NOTE = """      <li>「在售建案(預售)」面板是 12 個縣市行情板「在售建案」表的彙總(每 10 天跟著新成交更新)，推估剩餘是用備查戶數減掉已申報成交算的，會比實際多，只適合看哪裡案子多、哪些建案賣得慢。</li>
"""
JS = r"""<script src="onsale.js"></script>
<script>
/* 在售建案(預售)面板:12 個行情板 onIndex() 的彙總(build_onsale.py)。rows:[縣市序,鄉鎮,建案,公司,狀態,戶數,剩餘,筆數,單價,最近成交,備查,型態] */
(function(){
"use strict";
var O=window.TWONSALE,box=document.getElementById("onsalePanel");
if(!box)return;
var $=function(id){return document.getElementById(id);};
if(!O){$("osInfo").textContent="在售建案資料沒有載入成功，請重新整理";return;}
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});};
var GEO=O.order,R=O.rows,isBeta=!!document.getElementById("betaBanner");
var fi=function(v){return v==null?"—":Math.round(v).toLocaleString("en-US");};
var pc=function(a){return a.hh>0?Math.round((1-a.rem/a.hh)*100)+"%":"—";};
var ymT=function(ym){return ym?Math.floor(ym/100)+"/"+("0"+ym%100).slice(-2):"—";};
var ICON={g:"🟢",y:"🟡",n:"🆕"},STN={g:"銷售中(3 個月內有成交)",y:"趨緩(4～9 個月沒有成交)",n:"備查 12 個月內還沒有成交"};
var st={reg:-1,town:null,sort:"geo",dir:-1,ts:"rem",td:-1,ps:"rem",pd:-1,f:"",all:false};
try{var sv=JSON.parse(localStorage.getItem("twos")||"{}");if(typeof sv.reg==="string"&&GEO.indexOf(sv.reg)>=0)st.reg=GEO.indexOf(sv.reg);}catch(e){}
var save=function(){try{localStorage.setItem("twos",JSON.stringify({reg:st.reg<0?"":GEO[st.reg]}));}catch(e){}};
var blank=function(){return {p:0,g:0,y:0,n:0,hh:0,rem:0,no:0};};
var add=function(a,r){a.p++;a[r[4]]++;if(r[6]>=0){a.hh+=r[5];a.rem+=r[6];}else a.no++;};
var TOT=blank(),CA=GEO.map(blank);R.forEach(function(r){add(TOT,r);add(CA[r[0]],r);});
var regName=function(){return st.reg<0?"全台":GEO[st.reg];};
var scope=function(){return R.filter(function(r){return (st.reg<0||r[0]===st.reg)&&(!st.town||r[1]===st.town);});};
function tiles(){var a=blank();scope().forEach(function(r){add(a,r);});var nm=regName()+(st.town?st.town:""),h="";
  var tile=function(k,v,n){return "<div class='tile'><div class='k'>"+k+"</div><div class='v'>"+v+"</div><div class='n'>"+n+"</div></div>";};
  h+=tile(esc(nm)+" 在售建案",fi(a.p)+"<small>個</small>","🟢 "+a.g+"　🟡 "+a.y+"　🆕 "+a.n);
  h+=tile("備查總戶數",fi(a.hh)+"<small>戶</small>",a.no?"另有 "+a.no+" 個建案算不出戶數":"預售備查的戶數");
  h+=tile("推估剩餘",fi(a.rem)+"<small>戶</small>","會比實際多(含地主戶、保留戶)");
  h+=tile("整體去化",pc(a),"已申報成交 ÷ 備查戶數");
  if(st.reg>=0&&!st.town)h+=tile("占全台",(TOT.rem>0?(a.rem/TOT.rem*100).toFixed(1):"—")+"<small>%</small>","推估剩餘;全台 "+fi(TOT.rem)+" 戶");
  if(st.town){var c=CA[st.reg];h+=tile("占"+esc(GEO[st.reg]),(c.rem>0?(a.rem/c.rem*100).toFixed(1):"—")+"<small>%</small>","推估剩餘;全縣市 "+fi(c.rem)+" 戶");}
  $("osTiles").innerHTML=h;}
function head(el,cols,sort,dir,attr){var th="<tr><th class='num'>#</th>";cols.forEach(function(c){var so=c[3]!==0,key=c[0],act=sort===key;
    th+="<th class='"+c[2]+"'"+(so?" tabindex='0' data-"+attr+"='"+key+"'"+(act?" aria-sort='"+(key==="geo"?"other":dir<0?"descending":"ascending")+"'":""):"")+">"+c[1]+(act?(key==="geo"?"(北→南)":dir<0?" ▼":" ▲"):"")+"</th>";});
  el.tHead.innerHTML=th+"</tr>";}
var rate=function(a){return a.hh>0?1-a.rem/a.hh:null;};
var cmpA=function(k,dir){return function(x,y){var a=k==="rate"?rate(x.a):x.a[k],b=k==="rate"?rate(y.a):y.a[k];if(typeof a==="string")return a.localeCompare(b,"zh-Hant")*dir;if(a==null&&b==null)return 0;if(a==null)return 1;if(b==null)return -1;return (a-b)*dir;};};
var CCOL=[["geo","地區",""],["p","建案","num"],["g","🟢","num hm"],["y","🟡","num hm"],["n","🆕","num hm"],["hh","備查戶數","num hm"],["rem","推估剩餘","num"],["rate","去化","num"],["share","占全台","num hm",0]];
function table(){var rows=[];GEO.forEach(function(g,i){if(CA[i].p)rows.push({i:i,a:CA[i]});});
  if(st.sort!=="geo")rows.sort(cmpA(st.sort,st.dir));
  head($("osTbl"),CCOL,st.sort,st.dir,"s");
  var line=function(i,k,a,tot){return "<tr class='"+(tot?"tot row":"row")+(i===st.reg&&!st.town?" sel":"")+"' data-r='"+i+"'><td class='num rk'>"+(tot?"":k+1)+"</td><td><button type='button' class='nm'>"+esc(tot?"全台":GEO[i])+"</button></td>"+
    "<td class='num'>"+fi(a.p)+"</td><td class='num hm'>"+a.g+"</td><td class='num hm'>"+a.y+"</td><td class='num hm'>"+a.n+"</td><td class='num hm'>"+fi(a.hh)+"</td><td class='num'><b>"+fi(a.rem)+"</b></td><td class='num'>"+pc(a)+"</td>"+
    "<td class='num hm'>"+(tot||!TOT.rem?"":(a.rem/TOT.rem*100).toFixed(1)+"%")+"</td></tr>";};
  var h=line(-1,0,TOT,true);rows.forEach(function(x,k){h+=line(x.i,k,x.a,false);});
  $("osTbl").tBodies[0].innerHTML=h;}
var TCOL=[["nm","鄉鎮市區","w"],["p","建案","num"],["hh","備查戶數","num hm"],["rem","推估剩餘","num"],["rate","去化","num"],["share","占比","num hm",0]];
function townTable(){var all=st.reg<0,M={},rows=[],base=all?TOT.rem:CA[st.reg].rem;
  R.forEach(function(r){if(!all&&r[0]!==st.reg)return;var k=r[0]+"|"+r[1],a=M[k];if(!a){a=M[k]=blank();a.nm=r[1]||"(沒有分區)";a.c=r[0];a.d=r[1];rows.push({a:a});}add(a,r);});
  rows.sort(cmpA(st.ts,st.td));
  if(all){rows.sort(cmpA("rem",-1));rows=rows.slice(0,30);if(st.ts!=="rem")rows.sort(cmpA(st.ts,st.td));}
  var bk=st.town?"<button type='button' id='osBack'>回到"+esc(regName())+"</button>":"";
  $("osTownH").innerHTML=(all?"全台推估剩餘最多的 30 個鄉鎮市區":esc(GEO[st.reg])+"各鄉鎮市區")+bk;
  $("osTownN").textContent=all?"點一列:先切到那個縣市，下面的建案表只列那個鄉鎮市區。":"點一列，下面的建案表只列那個鄉鎮市區;再點一次取消。"+(GEO[st.reg]==="嘉義市"?"嘉義市的備查資料沒有分東區、西區，還沒成交的建案列在「嘉義市」。":"");
  var tb=$("osTown");head(tb,TCOL,st.ts,st.td,"t");
  tb.tBodies[0].innerHTML=rows.map(function(x,k){var a=x.a,sel=st.town!=null&&st.reg===a.c&&st.town===a.d;
    return "<tr class='row"+(sel?" sel":"")+"' data-c='"+a.c+"' data-d='"+esc(a.d)+"'><td class='num rk'>"+(k+1)+"</td><td class='w'><button type='button' class='nm'>"+(all?"<span style='color:var(--muted)'>"+esc(GEO[a.c])+"</span> ":"")+esc(a.nm)+"</button></td>"+
      "<td class='num'>"+fi(a.p)+"</td><td class='num hm'>"+fi(a.hh)+"</td><td class='num'><b>"+fi(a.rem)+"</b></td><td class='num'>"+pc(a)+"</td><td class='num hm'>"+(base>0?(a.rem/base*100).toFixed(1)+"%":"")+"</td></tr>";}).join("");}
var PCOL=[["st","","st",0],["name","建案","w"],["d","地區","w"],["sh","建設公司","w hm"],["hh","備查戶數","num hm"],["rem","推估剩餘","num"],["rate","去化","num"],["pr","單價(萬/坪)","num"],["last","最近成交","num hm"],["decl","備查","num hm"]];
var PIX={name:2,d:1,sh:3,hh:5,rem:6,pr:8,last:9,decl:10},LIM=30;
function pjTable(){var all=st.reg<0,rows=scope().filter(function(r){return !st.f||r[4]===st.f;});
  var val=function(r,k){if(k==="rate")return r[6]>=0&&r[5]>0?1-r[6]/r[5]:null;if(k==="d")return (all?GEO[r[0]]:"")+r[1];var v=r[PIX[k]];if(k==="rem"&&v<0)return null;if((k==="pr"||k==="last"||k==="decl"||k==="hh")&&!v)return null;return v;};
  rows.sort(function(x,y){var a=val(x,st.ps),b=val(y,st.ps);if(typeof a==="string"||typeof b==="string")return String(a||"").localeCompare(String(b||""),"zh-Hant")*st.pd;if(a==null&&b==null)return 0;if(a==null)return 1;if(b==null)return -1;return (a-b)*st.pd||y[6]-x[6];});
  var n=rows.length,show=st.all?rows:rows.slice(0,LIM),bd=!all&&O.cb?O.cb[GEO[st.reg]]:null,bn="";
  if(bd!=null)Object.keys(O.boards).forEach(function(k){if(O.boards[k][0]===bd)bn=k;});
  $("osPjH").innerHTML=esc(regName()+(st.town?st.town:""))+" 的在售建案("+fi(n)+" 個)"+(bd!=null?"<a href='https://jey2204-creator.github.io/lvr-board/"+bd+(isBeta?"beta/":"")+"' title='到行情板打建案名，看成交明細與銷控表'>到"+esc(bn)+"行情板 ↗</a>":"");
  Array.prototype.forEach.call($("osSt").children,function(b){var on=b.dataset.f===st.f;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});
  var tb=$("osPj");head(tb,PCOL,st.ps,st.pd,"p");
  tb.tBodies[0].innerHTML=show.map(function(r,k){var rt=r[6]>=0&&r[5]>0?1-r[6]/r[5]:null,lo=r[4]==="y"&&rt!=null&&rt<0.5;
    var res=/^(住宅大樓|華廈|公寓|透天厝|套房|)$/.test(r[11]);
    return "<tr><td class='num rk'>"+(k+1)+"</td><td class='st' title='"+STN[r[4]]+"'>"+ICON[r[4]]+"</td><td class='w'>"+esc(r[2])+(res?"":" <span class='ty'>"+esc(r[11])+"</span>")+"</td><td class='w'>"+(all?"<small>"+esc(GEO[r[0]])+"</small> ":"")+esc(r[1])+"</td><td class='w hm'>"+esc(r[3]||"—")+"</td>"+
      "<td class='num hm'>"+(r[5]?fi(r[5]):"—")+"</td><td class='num'><b>"+(r[6]>=0?fi(r[6]):"—")+"</b></td><td class='num"+(lo?" lo":"")+"'>"+(rt==null?"—":Math.round(rt*100)+"%")+"</td><td class='num'>"+(r[8]?r[8].toFixed(1):"—")+"</td><td class='num hm'>"+ymT(r[9])+"</td><td class='num hm'>"+ymT(r[10])+"</td></tr>";}).join("")||"<tr><td colspan='11' class='note'>沒有符合的建案</td></tr>";
  var mb=$("osMore");mb.hidden=n<=LIM;mb.textContent=st.all?"只顯示前 "+LIM+" 個":"顯示全部 "+fi(n)+" 個";}
function all(){tiles();table();townTable();pjTable();save();}
$("osTbl").addEventListener("click",function(e){
  var th=e.target.closest("th[data-s]");if(th){var s=th.dataset.s;if(s==="geo"){st.sort="geo";st.dir=-1;}else if(st.sort===s)st.dir=-st.dir;else{st.sort=s;st.dir=-1;}table();return;}
  var tr=e.target.closest("tr[data-r]");if(tr){st.reg=+tr.dataset.r;st.town=null;st.all=false;all();}});
$("osTown").addEventListener("click",function(e){
  var th=e.target.closest("th[data-t]");if(th){var s=th.dataset.t;if(st.ts===s)st.td=-st.td;else{st.ts=s;st.td=s==="nm"?1:-1;}townTable();return;}
  var tr=e.target.closest("tr[data-c]");if(tr){var c=+tr.dataset.c,d=tr.dataset.d;if(st.reg===c&&st.town===d)st.town=null;else{st.reg=c;st.town=d;}st.all=false;all();}});
$("osTownH").addEventListener("click",function(e){if(e.target.closest("#osBack")){st.town=null;st.all=false;all();}});
$("osPj").addEventListener("click",function(e){var th=e.target.closest("th[data-p]");if(th){var s=th.dataset.p;if(st.ps===s)st.pd=-st.pd;else{st.ps=s;st.pd=(s==="name"||s==="d"||s==="sh")?1:-1;}pjTable();}});
$("osSt").addEventListener("click",function(e){var b=e.target.closest("button[data-f]");if(b){st.f=b.dataset.f;st.all=false;pjTable();}});
$("osMore").addEventListener("click",function(){st.all=!st.all;pjTable();});
[$("osTbl"),$("osTown"),$("osPj")].forEach(function(t){t.addEventListener("keydown",function(e){if((e.key==="Enter"||e.key===" ")&&e.target.matches("th[tabindex]")){e.preventDefault();e.target.click();}});});
$("osInfo").textContent="12 個縣市行情板「在售建案」表的彙總;預售成交到 "+ymT(O.lt)+"(含每 10 天新成交)，"+O.asof+" 彙總;推估剩餘 = 備查戶數 − 已申報成交，會比實際多。點縣市 → 鄉鎮市區 → 看建案。";
all();
})();
</script>
"""
def rep(s, old, new, name):
    if s.count(old) != 1:
        print("找不到插入點:" + name); sys.exit(1)
    return s.replace(old, new)
s = rep(s, "@media (max-width:640px){\n  .wrap{", CSS + "@media (max-width:640px){\n  .wrap{", "css")
s = rep(s, '  <section class="panel" id="chartPanel"', HTML + '  <section class="panel" id="chartPanel"', "html")
s = rep(s, "      <li>嘉義市、新竹市的官方資料沒有分區", NOTE + "      <li>嘉義市、新竹市的官方資料沒有分區", "note")
s = rep(s, "</body>\n</html>", JS + "</body>\n</html>", "js")
open(p, "w", encoding="utf-8").write(s)
print("ok", len(s))
