#!/usr/bin/env python3
"""全台總覽頁加「買賣移轉棟數」面板(內政部登記統計，trans.js)。
用法:python3 lvr/tw/patch_trans_panel.py <tw/beta/index.html 或 tw/index.html>
已經套過就不動(看 id="transPanel")。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if 'id="transPanel"' in s:
    print("已經有面板，不動"); sys.exit(0)

CSS = """#trTiles{margin:0 0 12px}
#trTiles .tile{border-left-color:var(--accent);background:var(--bg)}
#trChart rect.b{fill:var(--chart);opacity:.55}
#trChart rect.b.cur{opacity:1}
#trRead{font-size:12.5px;color:var(--muted);min-height:20px;margin:4px 0 12px;display:flex;flex-wrap:wrap;gap:2px 12px}
#trRead b{color:var(--ink);font-weight:500}
#trTbl td:nth-child(2){white-space:normal;min-width:4.5em}
#trTbl tr.row td .nm{text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}
"""
HTML = """  <section class="panel" id="transPanel" aria-label="買賣移轉棟數">
    <div class="scope"><h2>買賣移轉棟數</h2>
      <div class="grp" id="trItem"><button type="button" data-i="buy">買賣移轉</button><button type="button" data-i="new">第一次登記(新成屋)</button></div>
      <div class="grp" id="trRange"><button type="button" data-r="36">3 年</button><button type="button" data-r="120">10 年</button><button type="button" data-r="0">全部</button></div>
    </div>
    <p class="note" id="trInfo" style="margin:-4px 0 10px"></p>
    <div class="tiles" id="trTiles"></div>
    <svg id="trChart" role="img" aria-label="每月棟數"></svg>
    <div id="trRead"></div>
    <div class="tscroll"><table id="trTbl"><thead></thead><tbody></tbody></table></div>
    <p class="note" style="margin:10px 0 0">這是地政機關「登記完成」的棟數(1 個建號算 1 棟)，不是實價登錄的申報筆數:含店面、辦公、廠房等非住宅，也含預售屋完工交屋時的過戶，不含預售簽約。新案集中交屋的月份會衝高，不等於當月買氣;農曆年所在的 1、2 月要合併看。點一列換縣市。</p>
  </section>

"""
NOTE = """      <li>「買賣移轉棟數」面板用的是另一份資料:內政部統計處的建物所有權登記統計(每月公布、落後約 1 個半月)，和上面實價登錄的成交筆數口徑不同，兩邊的數字不會相等。</li>
"""
JS = r"""<script src="trans.js"></script>
<script>
/* 買賣移轉棟數面板:內政部統計處 建物所有權登記(每月)。和上面的實價登錄彙總是兩份獨立資料。 */
(function(){
"use strict";
var T=window.TWTRANS,box=document.getElementById("transPanel");
if(!box)return;
var $=function(id){return document.getElementById(id);};
if(!T){$("trInfo").textContent="買賣移轉棟數資料沒有載入成功，請重新整理";return;}
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});};
var N=T.n,ORD=T.order,YM=[];(function(){var y=Math.floor(T.first/100),m=T.first%100;for(var i=0;i<N;i++){YM.push(y*100+m);m++;if(m>12){m=1;y++;}}})();
var st={item:"buy",range:120,reg:0,sort:"geo",dir:-1,cur:N-1};
try{var sv=JSON.parse(localStorage.getItem("twtr")||"{}");if(sv.item==="new")st.item="new";if([36,120,0].indexOf(sv.range)>=0)st.range=sv.range;if(typeof sv.reg==="string"&&ORD.indexOf(sv.reg)>=0)st.reg=ORD.indexOf(sv.reg);}catch(e){}
var save=function(){try{localStorage.setItem("twtr",JSON.stringify({item:st.item,range:st.range,reg:ORD[st.reg]}));}catch(e){}};
var fi=function(v){return v==null?"—":Math.round(v).toLocaleString("en-US");};
var pct=function(v,dg){if(v==null||!isFinite(v))return "<span class='flat'>—</span>";var d=dg==null?1:dg,t=(v>0?"+":"")+v.toFixed(d)+"%";return "<span class='"+(v>0.05?"up":v<-0.05?"down":"flat")+"'>"+t+"</span>";};
var ymT=function(ym){return Math.floor(ym/100)+"/"+("0"+ym%100).slice(-2);};
var ser=function(r){return T[st.item][r];};
var sum=function(a,i,k){if(i-k+1<0)return null;var s=0;for(var j=i-k+1;j<=i;j++)s+=a[j];return s;};
var chg=function(a,b){return a==null||b==null||b<=0?null:(a/b-1)*100;};
var LM=T.latest%100,LY=Math.floor(T.latest/100),MINB=30; /* 基期少於 30 棟不算增減 */
var chgM=function(a,b){return b!=null&&b<MINB?null:chg(a,b);};
/* 一個地區的各項數字 */
function stat(r){var a=ser(r),i=N-1,o={};
  o.m=a[i];o.mom=chgM(a[i],a[i-1]);o.yoy=chgM(a[i],a[i-12]);
  o.ytd=sum(a,i,LM);o.ytdP=sum(a,i-12,LM);o.ytdY=chgM(o.ytd,o.ytdP);
  o.r12=sum(a,i,12);o.r12P=sum(a,i-12,12);o.r12Y=chgM(o.r12,o.r12P);
  var tot=sum(T[st.item][0],i,12);o.share=tot>0?o.r12/tot*100:null;
  var pk=-1,pi=0;for(var j=11;j<N;j++){var s=sum(a,j,12);if(s>pk){pk=s;pi=j;}}o.pk=pk;o.pi=pi;o.pkD=chg(o.r12,pk);
  return o;}
var itemName=function(){return st.item==="buy"?"買賣移轉":"第一次登記";};
function tiles(){var r=st.reg,o=stat(r),nm=ORD[r],h="";
  var tile=function(k,v,n){return "<div class='tile'><div class='k'>"+k+"</div><div class='v'>"+v+"</div><div class='n'>"+n+"</div></div>";};
  h+=tile(esc(nm)+" "+ymT(T.latest)+" "+itemName(),fi(o.m)+"<small>棟</small>","年增 "+pct(o.yoy)+"　月增 "+pct(o.mom));
  h+=tile(LY+" 年 1～"+LM+" 月累計",fi(o.ytd)+"<small>棟</small>","去年同期 "+fi(o.ytdP)+"　"+pct(o.ytdY));
  h+=tile("近 12 個月",fi(o.r12)+"<small>棟</small>","前 12 個月 "+fi(o.r12P)+"　"+pct(o.r12Y));
  h+=tile("和歷史高峰比",pct(o.pkD),"高峰 "+fi(o.pk)+" 棟(到 "+ymT(YM[o.pi])+" 的 12 個月)");
  if(r>0)h+=tile("占全台",(o.share==null?"—":o.share.toFixed(1))+"<small>%</small>","近 12 個月");
  $("trTiles").innerHTML=h;}
function spark(a){var k=120,pts=[],mn=1e12,mx=-1;for(var j=Math.max(11,N-k);j<N;j++){var s=sum(a,j,12);pts.push(s);mn=Math.min(mn,s);mx=Math.max(mx,s);}
  if(mx<=0)return "";var W=84,H=22,r=mx-mn||1,d=pts.map(function(v,i){return (i?"L":"M")+(i/(pts.length-1)*(W-4)+2).toFixed(1)+" "+(H-3-(v-mn)/r*(H-6)).toFixed(1);}).join("");
  return "<svg class='sp' viewBox='0 0 "+W+" "+H+"' aria-hidden='true'><path d='"+d+"' fill='none' stroke='var(--chart)' stroke-width='1.5' stroke-linejoin='round'/></svg>";}
var COLS=[["nm","地區",""],["m","MM 月(棟)","num"],["mom","月增","num hm"],["yoy","年增","num"],["ytd","1～MM 月累計","num"],["ytdY","累計年增","num"],["r12","近 12 個月","num hm"],["r12Y","12 個月年增","num hm"],["share","占全台","num hm"],["sp","10 年走勢","hm"]];
function table(){var rows=[];for(var r=1;r<ORD.length;r++)rows.push({r:r,o:stat(r)});
  if(st.sort!=="geo")rows.sort(function(a,b){var x=a.o[st.sort],y=b.o[st.sort];if(x==null&&y==null)return 0;if(x==null)return 1;if(y==null)return -1;return (x-y)*st.dir;});
  var th="<tr><th class='num'>#</th>";COLS.forEach(function(c){var so=c[0]!=="sp",key=c[0]==="nm"?"geo":c[0],act=st.sort===key;
    th+="<th class='"+c[2]+"'"+(so?" tabindex='0' data-s='"+key+"'"+(act?" aria-sort='"+(key==="geo"?"other":st.dir<0?"descending":"ascending")+"'":""):"")+">"+c[1].replace("MM",LM)+(act?(key==="geo"?"(北→南)":st.dir<0?" ▼":" ▲"):"")+"</th>";});
  $("trTbl").tHead.innerHTML=th+"</tr>";
  var line=function(r,i,o,tot){return "<tr class='"+(tot?"tot row":"row")+(r===st.reg?" sel":"")+"' data-r='"+r+"'><td class='num rk'>"+(tot?"":i+1)+"</td><td><button type='button' class='nm'>"+esc(ORD[r])+"</button></td>"+
    "<td class='num'><b>"+fi(o.m)+"</b></td><td class='num hm'>"+pct(o.mom,0)+"</td><td class='num'>"+pct(o.yoy,0)+"</td><td class='num'>"+fi(o.ytd)+"</td><td class='num'>"+pct(o.ytdY)+"</td>"+
    "<td class='num hm'>"+fi(o.r12)+"</td><td class='num hm'>"+pct(o.r12Y)+"</td><td class='num hm'>"+(tot||o.share==null?"":o.share.toFixed(1)+"%")+"</td><td class='hm'>"+spark(ser(r))+"</td></tr>";};
  var h=line(0,0,stat(0),true);rows.forEach(function(x,i){h+=line(x.r,i,x.o,false);});
  $("trTbl").tBodies[0].innerHTML=h;}
var CH={};
function chart(){var a=ser(st.reg),nar=($("trChart").clientWidth||800)<560,FS=nar?13:12,W=nar?520:1000,H=nar?300:320,L=nar?44:56,R=nar?10:14,Tp=14,B=30;
  var k=st.range?Math.min(st.range,N):N,i0=N-k,mx=0;for(var j=i0;j<N;j++)mx=Math.max(mx,a[j]);
  if(mx<=0){$("trChart").innerHTML="";$("trChart").setAttribute("viewBox","0 0 "+W+" 40");$("trRead").textContent="沒有資料";return;}
  var step=[1,2,5,10,20,50,100,200,500,1000,2000,5000,10000,20000].filter(function(s){return mx/s<=6;})[0]||50000;mx=Math.ceil(mx/step)*step;
  var bw=(W-L-R)/k,X=function(j){return L+(j-i0)*bw;},Y=function(v){return Tp+(1-v/mx)*(H-Tp-B);};
  var h="";for(var g=0;g<=mx;g+=step)h+="<line x1='"+L+"' x2='"+(W-R)+"' y1='"+Y(g)+"' y2='"+Y(g)+"' stroke='var(--line)'/><text x='"+(L-6)+"' y='"+(Y(g)+4)+"' text-anchor='end' font-size='"+FS+"'>"+g.toLocaleString("en-US")+"</text>";
  var ye=k<=48?1:k<=150?(nar?2:1):(nar?5:2);
  for(j=i0;j<N;j++)if(YM[j]%100===1){var yy=Math.floor(YM[j]/100);h+="<line x1='"+X(j)+"' x2='"+X(j)+"' y1='"+Tp+"' y2='"+(H-B)+"' stroke='var(--line)' stroke-dasharray='2 4'/>";if(yy%ye===0)h+="<text x='"+(X(j)+bw*6)+"' y='"+(H-10)+"' text-anchor='middle' font-size='"+FS+"'>"+(nar&&k>48?"'"+String(yy).slice(2):yy)+"</text>";}
  var gap=bw>4?Math.min(2,bw*0.18):0;
  for(j=i0;j<N;j++)h+="<rect class='b' data-j='"+j+"' x='"+(X(j)+gap/2).toFixed(2)+"' y='"+Y(a[j]).toFixed(1)+"' width='"+Math.max(0.6,bw-gap).toFixed(2)+"' height='"+(H-B-Y(a[j])).toFixed(1)+"'/>";
  var d="",pen=false;for(j=i0;j<N;j++){var s=sum(a,j,12);if(s==null){pen=false;continue;}d+=(pen?"L":"M")+(X(j)+bw/2).toFixed(1)+" "+Y(s/12).toFixed(1);pen=true;}
  h+="<path d='"+d+"' fill='none' stroke='var(--accent)' stroke-width='2.5' stroke-linejoin='round' stroke-linecap='round'/>";
  h+="<rect id='trHit' x='"+L+"' y='"+Tp+"' width='"+(W-L-R)+"' height='"+(H-Tp-B)+"' fill='transparent'/>";
  $("trChart").setAttribute("viewBox","0 0 "+W+" "+H);$("trChart").innerHTML=h;
  CH={W:W,L:L,R:R,i0:i0,k:k,a:a};readAt(Math.max(i0,Math.min(N-1,st.cur)));}
function readAt(j){var a=CH.a;st.cur=j;var s12=sum(a,j,12);
  $("trRead").innerHTML="<b>"+esc(ORD[st.reg])+" "+ymT(YM[j])+"</b><span><i style='display:inline-block;width:8px;height:8px;background:var(--chart);margin-right:4px'></i>"+itemName()+" <b>"+fi(a[j])+" 棟</b></span><span>年增 "+pct(j>=12?chgM(a[j],a[j-12]):null)+"</span><span><i style='display:inline-block;width:12px;height:3px;background:var(--accent);margin-right:4px;vertical-align:middle'></i>近 12 個月平均 <b>"+(s12==null?"—":fi(s12/12)+" 棟/月")+"</b></span><span>近 12 個月合計 <b>"+(s12==null?"—":fi(s12)+" 棟")+"</b></span>";
  var c=$("trChart").querySelector("rect.b.cur");if(c)c.classList.remove("cur");c=$("trChart").querySelector("rect.b[data-j='"+j+"']");if(c)c.classList.add("cur");}
function move(e){if(!CH.a)return;var r=$("trChart").getBoundingClientRect(),x=(e.clientX-r.left)/r.width*CH.W,j=CH.i0+Math.floor((x-CH.L)/(CH.W-CH.L-CH.R)*CH.k);readAt(Math.max(CH.i0,Math.min(N-1,j)));}
function bars(){Array.prototype.forEach.call($("trItem").children,function(b){var on=b.dataset.i===st.item;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});
  Array.prototype.forEach.call($("trRange").children,function(b){var on=+b.dataset.r===st.range;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});}
function all(){bars();tiles();st.cur=N-1;chart();table();save();}
$("trItem").addEventListener("click",function(e){var b=e.target.closest("button[data-i]");if(b){st.item=b.dataset.i;all();}});
$("trRange").addEventListener("click",function(e){var b=e.target.closest("button[data-r]");if(b){st.range=+b.dataset.r;all();}});
$("trTbl").addEventListener("click",function(e){
  var th=e.target.closest("th[data-s]");if(th){var s=th.dataset.s;if(s==="geo"){st.sort="geo";st.dir=-1;}else if(st.sort===s)st.dir=-st.dir;else{st.sort=s;st.dir=-1;}table();return;}
  var tr=e.target.closest("tr[data-r]");if(tr){st.reg=+tr.dataset.r;all();}});
$("trTbl").addEventListener("keydown",function(e){if((e.key==="Enter"||e.key===" ")&&e.target.matches("th[data-s]")){e.preventDefault();e.target.click();}});
$("trChart").addEventListener("pointermove",move);$("trChart").addEventListener("pointerdown",move);
var rz;addEventListener("resize",function(){clearTimeout(rz);rz=setTimeout(chart,150);});
$("trInfo").textContent="內政部統計處 建物所有權登記;"+ymT(T.first)+"～"+ymT(T.latest)+" 共 "+N+" 個月，每月更新;藍柱 = 每月棟數，橘線 = 近 12 個月平均;"+T.fetchedAt+" 抓取";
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
