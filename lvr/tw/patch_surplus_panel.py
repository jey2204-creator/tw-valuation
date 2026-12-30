#!/usr/bin/env python3
"""全台總覽頁加「待售新成屋」面板(內政部不動產資訊平台，surplus.js;縣市＋鄉鎮市區，每季)。
用法:python3 lvr/tw/patch_surplus_panel.py <tw/beta/index.html 或 tw/index.html>
要先套過 patch_trans_panel.py(「相當於幾個月的買賣量」會用 trans.js)。已經套過就不動(看 id="surpPanel")。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if 'id="surpPanel"' in s:
    print("已經有面板，不動"); sys.exit(0)
if 'id="transPanel"' not in s:
    print("要先套 patch_trans_panel.py"); sys.exit(1)

CSS = """#spTiles{margin:0 0 12px}
#spTiles .tile{border-left-color:var(--s3);background:var(--bg)}
#spChart rect.b{fill:var(--s3);opacity:.6}
#spChart rect.o{fill:var(--s3);opacity:.26}
#spChart rect.b.cur{opacity:1}
#spChart rect.o.cur{opacity:.5}
#spChart text.vl{fill:var(--ink);text-anchor:middle}
#spRead{font-size:12.5px;color:var(--muted);min-height:20px;margin:4px 0 12px;display:flex;flex-wrap:wrap;gap:2px 12px}
#spRead b{color:var(--ink);font-weight:500}
#surpPanel h3{font-family:var(--display);font-weight:600;font-size:15px;margin:18px 0 4px;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#surpPanel h3 button{font-family:var(--body);font-size:12.5px;padding:2px 10px;border-radius:99px;min-height:28px;border-color:var(--line)}
#spTbl td:nth-child(2),#spTown td.w{white-space:normal;min-width:4.5em}
#spTown td.cn{color:var(--muted)}
"""
HTML = """  <section class="panel" id="surpPanel" aria-label="待售新成屋">
    <div class="scope"><h2>待售新成屋</h2>
      <div class="grp" id="spRange"><button type="button" data-r="24">6 年</button><button type="button" data-r="0">15 年</button></div>
    </div>
    <p class="note" id="spInfo" style="margin:-4px 0 10px"></p>
    <div class="tiles" id="spTiles"></div>
    <svg id="spChart" role="img" aria-label="每季待售新成屋宅數"></svg>
    <div id="spRead"></div>
    <div class="tscroll"><table id="spTbl"><thead></thead><tbody></tbody></table></div>
    <h3 id="spTownH"></h3>
    <p class="note" id="spTownN" style="margin:0 0 8px"></p>
    <div class="tscroll"><table id="spTown"><thead></thead><tbody></tbody></table></div>
    <p class="note" style="margin:10px 0 0">待售新成屋 = 蓋好並完成第一次登記、屋齡 5 年內、還沒有賣出過戶的住宅(內政部的定義)，只算住宅，單位是「宅」。它不含還沒蓋好的預售屋，也看不出是哪個建案。「相當於幾個月的買賣量」= 待售新成屋 ÷ 當時近 12 個月的每月平均買賣移轉棟數;買賣移轉含中古屋與店面廠辦，所以這個數字只能拿來比縣市之間誰重誰輕，不是真的幾個月賣得完。點縣市看該縣市的鄉鎮市區，點鄉鎮市區看它的走勢。</p>
  </section>

"""
NOTE = """      <li>「待售新成屋」面板用的是內政部不動產資訊平台的統計(每季一個數字、半年公布一次，落後約 7 個月)，是蓋好還沒賣出的新成屋存量，和實價登錄的成交筆數、買賣移轉棟數都是不同的資料。2019 年以前是舊算法，和現行算法在重疊的 2020 年差不到 2%。</li>
"""
JS = r"""<script src="surplus.js"></script>
<script>
/* 待售新成屋面板:內政部不動產資訊平台(每季;縣市＋鄉鎮市區)。split 以前是原方法，之後是現行方法。 */
(function(){
"use strict";
var S=window.TWSURP,T=window.TWTRANS,box=document.getElementById("surpPanel");
if(!box)return;
var $=function(id){return document.getElementById(id);};
if(!S){$("spInfo").textContent="待售新成屋資料沒有載入成功，請重新整理";return;}
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});};
var N=S.n,ORD=S.order,QY=[],QK=[];(function(){var y=S.first[0],k=S.first[1];for(var i=0;i<N;i++){QY.push(y);QK.push(k);k++;if(k>4){k=1;y++;}}})();
var QL=function(i){return QY[i]+"Q"+QK[i];};
var st={range:0,reg:0,town:null,sort:"geo",dir:-1,ts:"v",td:-1,cur:N-1};
try{var sv=JSON.parse(localStorage.getItem("twsp")||"{}");if([24,0].indexOf(sv.range)>=0)st.range=sv.range;if(typeof sv.reg==="string"&&ORD.indexOf(sv.reg)>=0)st.reg=ORD.indexOf(sv.reg);}catch(e){}
var save=function(){try{localStorage.setItem("twsp",JSON.stringify({range:st.range,reg:ORD[st.reg]}));}catch(e){}};
var fi=function(v){return v==null?"—":Math.round(v).toLocaleString("en-US");};
var cls=function(v){return v>0.05?"up":v<-0.05?"down":"flat";};
var pct=function(v,dg){if(v==null||!isFinite(v))return "<span class='flat'>—</span>";var d=dg==null?1:dg;return "<span class='"+cls(v)+"'>"+(v>0?"+":"")+v.toFixed(d)+"%</span>";};
var dif=function(v){if(v==null)return "<span class='flat'>—</span>";return "<span class='"+cls(v)+"'>"+(v>0?"+":"")+fi(v)+"</span>";};
var MINB=30; /* 基期少於 30 宅不算百分比 */
var chg=function(a,b){return a==null||b==null||b<MINB?null:(a/b-1)*100;};
var sub=function(a,b){return a==null||b==null?null:a-b;};
var towns=function(r){return r>0?(S.t[ORD[r]]||[]):[];};
var townArr=function(){if(!st.town)return null;var l=S.t[st.town.g]||[];for(var i=0;i<l.length;i++)if(l[i][0]===st.town.n)return l[i][1];return null;};
var ser=function(){return townArr()||S.c[st.reg];};
var selName=function(){return st.town?st.town.g+st.town.n:ORD[st.reg];};
function stat(a){var i=N-1,o={v:a[i]};
  o.d1=sub(a[i],a[i-1]);o.qoq=chg(a[i],a[i-1]);o.dy=sub(a[i],a[i-4]);o.yoy=chg(a[i],a[i-4]);o.v5=a[i-20];o.y5=chg(a[i],a[i-20]);
  var pk=-1,pi=0;for(var j=0;j<N;j++)if(a[j]!=null&&a[j]>=pk){pk=a[j];pi=j;}o.pk=pk;o.pi=pi;o.pkD=pk>=MINB?(a[i]/pk-1)*100:null;
  return o;}
/* 相當於幾個月的買賣量:待售新成屋 ÷ 到該季季底為止近 12 個月的每月平均買賣移轉棟數 */
function avgBuy(r,qi){if(!T||!T.buy)return null;var ti=T.order.indexOf(ORD[r]);if(ti<0)return null;
  var j=(QY[qi]-Math.floor(T.first/100))*12+(QK[qi]*3-T.first%100);if(j<11||j>=T.n)return null;
  var a=T.buy[ti],s=0;for(var k=j-11;k<=j;k++)s+=a[k];return s>0?s/12:null;}
function months(r,qi){var b=avgBuy(r,qi),v=S.c[r][qi];return b==null||v==null?null:v/b;}
function tiles(){var a=ser(),o=stat(a),nm=selName(),h="",i=N-1;
  var tile=function(k,v,n){return "<div class='tile'><div class='k'>"+k+"</div><div class='v'>"+v+"</div><div class='n'>"+n+"</div></div>";};
  h+=tile(esc(nm)+" "+QL(i)+" 待售新成屋",fi(o.v)+"<small>宅</small>","比上季 "+dif(o.d1)+"　比去年同季 "+pct(o.yoy));
  h+=tile("一年增減",dif(o.dy)+"<small>宅</small>","去年同季("+QL(i-4)+") "+fi(a[i-4])+" 宅");
  h+=tile("和 5 年前比",o.y5==null?dif(sub(o.v,o.v5))+"<small>宅</small>":pct(o.y5,0),QL(i-20)+" "+fi(o.v5)+" 宅");
  h+=tile("15 年最高",o.pi===i&&o.pk>0?"<span class='up'>現在</span>":pct(o.pkD,0),o.pi===i&&o.pk>0?"目前就是 "+QL(0)+" 以來最高":"最高 "+fi(o.pk)+" 宅("+QL(o.pi)+")");
  if(st.town){var c=S.c[ORD.indexOf(st.town.g)][i];h+=tile("占"+esc(st.town.g),(c>0?(o.v/c*100).toFixed(1):"—")+"<small>%</small>",esc(st.town.g)+"全區 "+fi(c)+" 宅");}
  else{var m=months(st.reg,i),b=avgBuy(st.reg,i);
    h+=tile("相當於幾個月的買賣量",(m==null?"—":m.toFixed(1))+"<small>個月</small>",b==null?"買賣移轉棟數還沒有那一季的資料":"÷ 近 12 個月買賣移轉月均 "+fi(b)+" 棟");
    if(st.reg>0){var t0=S.c[0][i];h+=tile("占全台",(t0>0?(o.v/t0*100).toFixed(1):"—")+"<small>%</small>","全台 "+fi(t0)+" 宅");}}
  $("spTiles").innerHTML=h;}
function spark(a){var mn=1e12,mx=-1,pts=[];for(var j=0;j<N;j++){var v=a[j]==null?0:a[j];pts.push(v);mn=Math.min(mn,v);mx=Math.max(mx,v);}
  if(mx<=0)return "";var W=84,H=22,r=mx-mn||1,d=pts.map(function(v,i){return (i?"L":"M")+(i/(pts.length-1)*(W-4)+2).toFixed(1)+" "+(H-3-(v-mn)/r*(H-6)).toFixed(1);}).join("");
  return "<svg class='sp' viewBox='0 0 "+W+" "+H+"' aria-hidden='true'><path d='"+d+"' fill='none' stroke='var(--s3)' stroke-width='1.5' stroke-linejoin='round'/></svg>";}
var COLS=[["nm","地區",""],["v","QQ(宅)","num"],["qoq","比上季","num hm"],["yoy","比去年同季","num"],["dy","一年增減(宅)","num hm"],["y5","比 5 年前","num hm"],["share","占全台","num hm"],["mo","幾個月買賣量","num"],["sp","15 年走勢","hm"]];
function head(el,cols,sort,dir,attr){var th="<tr><th class='num'>#</th>";cols.forEach(function(c){var so=c[0]!=="sp",key=c[0]==="nm"&&attr==="s"?"geo":c[0],act=sort===key;
    th+="<th class='"+c[2]+"'"+(so?" tabindex='0' data-"+attr+"='"+key+"'"+(act?" aria-sort='"+(key==="geo"?"other":dir<0?"descending":"ascending")+"'":""):"")+">"+c[1].replace("QQ",QL(N-1))+(act?(key==="geo"?"(北→南)":dir<0?" ▼":" ▲"):"")+"</th>";});
  el.tHead.innerHTML=th+"</tr>";}
var cmp=function(k,dir){return function(a,b){var x=a.o[k],y=b.o[k];if(typeof x==="string")return x.localeCompare(y,"zh-Hant")*dir;if(x==null&&y==null)return 0;if(x==null)return 1;if(y==null)return -1;return (x-y)*dir;};};
function table(){var i=N-1,t0=S.c[0][i],rows=[];
  var mk=function(r){var o=stat(S.c[r]);o.share=t0>0?o.v/t0*100:null;o.mo=months(r,i);return o;};
  for(var r=1;r<ORD.length;r++)rows.push({r:r,o:mk(r)});
  if(st.sort!=="geo")rows.sort(cmp(st.sort,st.dir));
  head($("spTbl"),COLS,st.sort,st.dir,"s");
  var line=function(r,k,o,tot){return "<tr class='"+(tot?"tot row":"row")+(r===st.reg&&!st.town?" sel":"")+"' data-r='"+r+"'><td class='num rk'>"+(tot?"":k+1)+"</td><td><button type='button' class='nm'>"+esc(ORD[r])+"</button></td>"+
    "<td class='num'><b>"+fi(o.v)+"</b></td><td class='num hm'>"+pct(o.qoq)+"</td><td class='num'>"+pct(o.yoy)+"</td><td class='num hm'>"+dif(o.dy)+"</td><td class='num hm'>"+pct(o.y5,0)+"</td>"+
    "<td class='num hm'>"+(tot||o.share==null?"":o.share.toFixed(1)+"%")+"</td><td class='num'>"+(o.mo==null?"—":o.mo.toFixed(1))+"</td><td class='hm'>"+spark(S.c[r])+"</td></tr>";};
  var h=line(0,0,mk(0),true);rows.forEach(function(x,k){h+=line(x.r,k,x.o,false);});
  $("spTbl").tBodies[0].innerHTML=h;}
var TOPN=30;
function townTable(){var i=N-1,all=st.reg===0,rows=[],hid=0,g,l,base;
  var add=function(gn,it,b){var o=stat(it[1]);o.nm=it[0];o.g=gn;o.share=b>0?o.v/b*100:null;rows.push({o:o,a:it[1]});};
  if(all){for(var r=1;r<ORD.length;r++){g=ORD[r];l=S.t[g]||[];for(var k=0;k<l.length;k++)add(g,l[k],S.c[0][i]);}}
  else{g=ORD[st.reg];l=towns(st.reg);base=S.c[st.reg][i];for(var k2=0;k2<l.length;k2++){var a=l[k2][1],on=false;for(var j=N-8;j<N;j++)if(a[j]>0)on=true;if(on)add(g,l[k2],base);else hid++;}}
  var key=st.ts==="nm"?"nm":st.ts;rows.sort(cmp(key,st.td));
  if(all){rows.sort(cmp("v",-1));rows=rows.slice(0,TOPN);if(st.ts!=="v")rows.sort(cmp(key,st.td));}
  var bk=st.town?"<button type='button' id='spBack'>回到"+esc(all?"全台":ORD[st.reg])+"</button>":"";
  $("spTownH").innerHTML=(all?"全台待售新成屋最多的 "+TOPN+" 個鄉鎮市區":esc(g)+"各鄉鎮市區")+bk;
  var note="";
  if(!all&&!l.length)note=esc(g)+"的官方資料沒有分區，只有全市一個數字。";
  else{note="點一列看那個鄉鎮市區的走勢，再點一次回到"+(all?"全台":"縣市")+"。";if(hid)note+="另有 "+hid+" 個鄉鎮市區近 2 年都是 0，沒有列出。";
    if(all)note+="嘉義市、新竹市官方沒有分區，不在這張表裡。";
    if(!all&&S.derived)Object.keys(S.derived).forEach(function(k){if(k.indexOf(g)===0)note+=esc(k.slice(g.length))+"在舊算法的部分季別官方漏列，圖上用「全區 − 其他鄉鎮」補算。";});}
  $("spTownN").textContent=note;
  var tb=$("spTown");
  if(!rows.length){tb.tHead.innerHTML="";tb.tBodies[0].innerHTML="";return;}
  var cols=[["nm","鄉鎮市區","w"],["v","QQ(宅)","num"],["d1","比上季(宅)","num"],["dy","一年增減(宅)","num"],["yoy","比去年同季","num hm"],["y5","比 5 年前","num hm"],["share",all?"占全台":"占全縣市","num hm"],["sp","15 年走勢","hm"]];
  head(tb,cols,st.ts,st.td,"t");
  tb.tBodies[0].innerHTML=rows.map(function(x,k){var o=x.o,sel=st.town&&st.town.g===o.g&&st.town.n===o.nm;
    return "<tr class='row"+(sel?" sel":"")+"' data-g='"+esc(o.g)+"' data-n='"+esc(o.nm)+"'><td class='num rk'>"+(k+1)+"</td><td class='w'><button type='button' class='nm'>"+(all?"<span class='cn'>"+esc(o.g)+"</span> ":"")+esc(o.nm)+"</button></td>"+
      "<td class='num'><b>"+fi(o.v)+"</b></td><td class='num'>"+dif(o.d1)+"</td><td class='num'>"+dif(o.dy)+"</td><td class='num hm'>"+pct(o.yoy)+"</td><td class='num hm'>"+pct(o.y5,0)+"</td>"+
      "<td class='num hm'>"+(o.share==null?"":o.share.toFixed(1)+"%")+"</td><td class='hm'>"+spark(x.a)+"</td></tr>";}).join("");}
var CH={};
function chart(){var a=ser(),nar=($("spChart").clientWidth||800)<560,FS=nar?13:12,W=nar?520:1000,H=nar?300:320,L=nar?44:56,R=nar?10:14,Tp=22,B=30;
  var k=st.range?Math.min(st.range,N):N,i0=N-k,mx=0;for(var j=i0;j<N;j++)mx=Math.max(mx,a[j]||0);
  if(mx<=0){$("spChart").innerHTML="";$("spChart").setAttribute("viewBox","0 0 "+W+" 40");$("spRead").textContent=selName()+" 這段期間都是 0";CH={};return;}
  var step=[1,2,5,10,20,50,100,200,500,1000,2000,5000,10000,20000,50000].filter(function(s){return mx/s<=6;})[0]||100000;mx=Math.ceil(mx/step)*step;
  var bw=(W-L-R)/k,X=function(j){return L+(j-i0)*bw;},Y=function(v){return Tp+(1-v/mx)*(H-Tp-B);};
  var h="";for(var g=0;g<=mx;g+=step)h+="<line x1='"+L+"' x2='"+(W-R)+"' y1='"+Y(g)+"' y2='"+Y(g)+"' stroke='var(--line)'/><text x='"+(L-6)+"' y='"+(Y(g)+4)+"' text-anchor='end' font-size='"+FS+"'>"+g.toLocaleString("en-US")+"</text>";
  var ye=k<=24?1:(nar?3:1);
  for(j=i0;j<N;j++)if(QK[j]===1){h+="<line x1='"+X(j)+"' x2='"+X(j)+"' y1='"+Tp+"' y2='"+(H-B)+"' stroke='var(--line)' stroke-dasharray='2 4'/>";if(QY[j]%ye===0)h+="<text x='"+(X(j)+bw*2)+"' y='"+(H-10)+"' text-anchor='middle' font-size='"+FS+"'>"+(nar&&k>24?"'"+String(QY[j]).slice(2):QY[j])+"</text>";}
  var gap=Math.min(3,bw*0.18);
  for(j=i0;j<N;j++){var v=a[j]||0;h+="<rect class='"+(j<S.split?"o":"b")+"' data-j='"+j+"' x='"+(X(j)+gap/2).toFixed(2)+"' y='"+Y(v).toFixed(1)+"' width='"+Math.max(0.6,bw-gap).toFixed(2)+"' height='"+(H-B-Y(v)).toFixed(1)+"'/>";}
  if(S.split>i0&&S.split<N){var sx=X(S.split);h+="<line x1='"+sx+"' x2='"+sx+"' y1='"+(Tp-10)+"' y2='"+(H-B)+"' stroke='var(--muted)' stroke-dasharray='4 3'/><text x='"+(sx-6)+"' y='"+(Tp-10)+"' text-anchor='end' font-size='"+FS+"'>舊算法</text><text x='"+(sx+6)+"' y='"+(Tp-10)+"' font-size='"+FS+"'>現行算法</text>";}
  h+="<rect x='"+L+"' y='"+Tp+"' width='"+(W-L-R)+"' height='"+(H-Tp-B)+"' fill='transparent'/>";
  $("spChart").setAttribute("viewBox","0 0 "+W+" "+H);$("spChart").innerHTML=h;
  CH={W:W,L:L,R:R,i0:i0,k:k,a:a};readAt(Math.max(i0,Math.min(N-1,st.cur)));}
function readAt(j){var a=CH.a;if(!a)return;st.cur=j;
  var h="<b>"+esc(selName())+" "+QL(j)+"</b><span><i style='display:inline-block;width:8px;height:8px;background:var(--s3);margin-right:4px'></i>待售新成屋 <b>"+fi(a[j])+" 宅</b></span><span>比上季 "+dif(j>=1?sub(a[j],a[j-1]):null)+"</span><span>比去年同季 "+pct(j>=4?chg(a[j],a[j-4]):null)+"</span>";
  if(!st.town){var m=months(st.reg,j);if(m!=null)h+="<span>相當於 <b>"+m.toFixed(1)+" 個月</b>的買賣量</span>";}
  if(j<S.split)h+="<span>(舊算法)</span>";
  $("spRead").innerHTML=h;
  var c=$("spChart").querySelector("rect.cur");if(c)c.classList.remove("cur");c=$("spChart").querySelector("rect[data-j='"+j+"']");if(c)c.classList.add("cur");}
function move(e){if(!CH.a)return;var r=$("spChart").getBoundingClientRect(),x=(e.clientX-r.left)/r.width*CH.W,j=CH.i0+Math.floor((x-CH.L)/(CH.W-CH.L-CH.R)*CH.k);readAt(Math.max(CH.i0,Math.min(N-1,j)));}
function bars(){Array.prototype.forEach.call($("spRange").children,function(b){var on=+b.dataset.r===st.range;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});}
function all(){bars();tiles();st.cur=N-1;chart();table();townTable();save();}
$("spRange").addEventListener("click",function(e){var b=e.target.closest("button[data-r]");if(b){st.range=+b.dataset.r;all();}});
$("spTbl").addEventListener("click",function(e){
  var th=e.target.closest("th[data-s]");if(th){var s=th.dataset.s;if(s==="geo"){st.sort="geo";st.dir=-1;}else if(st.sort===s)st.dir=-st.dir;else{st.sort=s;st.dir=-1;}table();return;}
  var tr=e.target.closest("tr[data-r]");if(tr){st.reg=+tr.dataset.r;st.town=null;st.ts="v";st.td=-1;all();}});
$("spTown").addEventListener("click",function(e){
  var th=e.target.closest("th[data-t]");if(th){var s=th.dataset.t;if(st.ts===s)st.td=-st.td;else{st.ts=s;st.td=s==="nm"?1:-1;}townTable();return;}
  var tr=e.target.closest("tr[data-g]");if(tr){var g=tr.dataset.g,n=tr.dataset.n;st.town=st.town&&st.town.g===g&&st.town.n===n?null:{g:g,n:n};all();}});
$("spTownH").addEventListener("click",function(e){if(e.target.closest("#spBack")){st.town=null;all();}});
[$("spTbl"),$("spTown")].forEach(function(t){t.addEventListener("keydown",function(e){if((e.key==="Enter"||e.key===" ")&&e.target.matches("th[tabindex]")){e.preventDefault();e.target.click();}});});
$("spChart").addEventListener("pointermove",move);$("spChart").addEventListener("pointerdown",move);
var rz;addEventListener("resize",function(){clearTimeout(rz);rz=setTimeout(chart,150);});
var ov=(S.ovl||[]).map(function(x){return Math.abs(x[1]/x[2]-1)*100;}),ovT=ov.length?"，兩種算法在重疊的 "+(+S.ovl[0][0].split("Q")[0]+1911)+" 年差 "+Math.min.apply(null,ov).toFixed(1)+"%～"+Math.max.apply(null,ov).toFixed(1)+"%":"";
$("spInfo").textContent="內政部不動產資訊平台 待售新成屋統計;"+QL(0)+"～"+QL(N-1)+" 共 "+N+" 季，每季一個數字、半年公布一次(落後約 7 個月);淡色柱是舊算法("+QL(S.split-1)+" 以前)"+ovT+";"+S.fetchedAt+" 抓取";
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
