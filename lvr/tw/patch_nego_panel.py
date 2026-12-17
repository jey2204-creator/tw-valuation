#!/usr/bin/env python3
"""全台總覽頁加「新案議價率(國泰)」面板與「22 縣市買方條件」表(2026-12-18)。
用法:python3 lvr/tw/patch_nego_panel.py <index.html>(原地改寫;看到 id="negoPanel" 就不重複套)
要先套過 patch_trans_panel.py(面板放在「買賣移轉棟數」上面，買方條件表會用到 trans.js)。
資料:nego.js(window.TWNEGO，build_nego.py 產生)。買方條件表只用頁面已有的 agg.js、trans.js。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if 'id="negoPanel"' in s:
    sys.exit("已經套過 patch_nego_panel.py")
if 'id="transPanel"' not in s:
    sys.exit("請先套 patch_trans_panel.py")

def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit("找不到或次數不對(%d):%s" % (c, old[:80]))
    s = s.replace(old, new)

CSS = r"""#ngTiles{margin:0 0 12px}
#ngTiles .tile{border-left-color:var(--accent);background:var(--bg)}
#ngChart path.o{fill:none;stroke:var(--muted);stroke-width:1;opacity:.28}
#ngChart path.n{fill:none;stroke:var(--chart);stroke-width:2;stroke-linejoin:round}
#ngChart path.s{fill:none;stroke:var(--accent);stroke-width:2.6;stroke-linejoin:round}
#ngChart circle.d{fill:var(--accent);opacity:.38}
#ngChart circle.c{fill:var(--panel);stroke:var(--accent);stroke-width:2}
#ngChart line.cur{stroke:var(--muted);stroke-dasharray:3 3}
#ngRead{font-size:12.5px;color:var(--muted);min-height:20px;margin:4px 0 12px;display:flex;flex-wrap:wrap;gap:2px 12px}
#ngRead b{color:var(--ink);font-weight:500}
#ngRead i{display:inline-block;width:12px;height:3px;margin-right:4px;vertical-align:middle}
#negoPanel h3{font-family:var(--display);font-weight:600;font-size:15px;margin:18px 0 4px}
#ngTbl td:nth-child(1),#bcTbl td:nth-child(2){white-space:normal;min-width:4.5em}
#bcTbl td.na{color:var(--muted)}
"""
rep("@media (max-width:640px){\n  .wrap{", CSS + "@media (max-width:640px){\n  .wrap{")

HTML = r"""  <section class="panel" id="negoPanel" aria-label="新案議價率">
    <div class="scope"><h2>新案議價率(國泰)</h2>
      <div class="grp" id="ngMet"><button type="button" data-m="nego">議價率</button><button type="button" data-m="sale">30 天銷售率</button><button type="button" data-m="deal">可能成交價</button></div>
      <div class="grp" id="ngAvg"><button type="button" data-a="4">近 4 季平均</button><button type="button" data-a="1">單季</button></div>
    </div>
    <p class="note" id="ngInfo" style="margin:-4px 0 10px"></p>
    <div class="tiles" id="ngTiles"></div>
    <svg id="ngChart" role="img" aria-label="每季議價率走勢"></svg>
    <div id="ngRead"></div>
    <div class="tscroll"><table id="ngTbl"><thead></thead><tbody></tbody></table></div>
    <h3>22 縣市買方條件(實價登錄與登記統計)</h3>
    <p class="note" style="margin:0 0 8px">議價率只有七都有。其他縣市沒有開價資料，這張表列的是「買氣強弱」的間接指標，不是議價率;近 12 個月和前 12 個月比。</p>
    <div class="tscroll"><table id="bcTbl"><thead></thead><tbody></tbody></table></div>
    <p class="note" id="bcNote" style="margin:8px 0 0"></p>
    <p class="note" style="margin:10px 0 0">議價率、30 天銷售率、可能成交價轉載自國泰建設公布的「國泰房地產指數季報」(國泰建設與張金鶚教授研究團隊編製)，對象是當季新推的預售與新成屋個案，只有全國與 7 個都會區。議價率 = 開價和可能成交價的差距占開價的比例。每一區每季只有幾個到幾十個新推個案，單季數字跳動很大，所以預設看近 4 季平均。點表格的一列換地區。</p>
  </section>

"""
rep('  <section class="panel" id="transPanel"', HTML + '  <section class="panel" id="transPanel"')

NOTE = "      <li>「新案議價率」面板的議價率、30 天銷售率、可能成交價來自國泰房地產指數季報(每季公布，只有全國與七都)，不是用實價登錄算的;同一面板下方的「買方條件」表才是用本頁的實價登錄彙總與買賣移轉棟數算的。預售單價的年增減會受「這一年賣的是哪些建案」影響，不等於降價或漲價。</li>\n"
rep("      <li>嘉義市、新竹市的官方資料沒有分區", NOTE + "      <li>嘉義市、新竹市的官方資料沒有分區")

JS = r"""<script src="nego.js"></script>
<script>
/* 新案議價率面板(國泰房地產指數季報)＋22 縣市買方條件表(agg.js、trans.js)。和上面兩段各自獨立。 */
(function(){
"use strict";
var G=window.TWNEGO,A=window.TWAGG,T=window.TWTRANS,box=document.getElementById("negoPanel");
if(!box)return;
var $=function(id){return document.getElementById(id);};
if(!G){$("ngInfo").textContent="議價率資料沒有載入成功，請重新整理";return;}
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});};
var Q=G.q,N=Q.length,REG=G.reg;
var MET={nego:["議價率","%",2],sale:["30 天銷售率","%",2],deal:["可能成交價","萬/坪",1]};
var st={met:"nego",avg:4,reg:0,cur:N-1,sort:"geo",dir:-1};
try{var sv=JSON.parse(localStorage.getItem("twng")||"{}");if(MET[sv.met])st.met=sv.met;if(sv.avg===1)st.avg=1;if(typeof sv.reg==="string"&&REG.indexOf(sv.reg)>=0)st.reg=REG.indexOf(sv.reg);}catch(e){}
var save=function(){try{localStorage.setItem("twng",JSON.stringify({met:st.met,avg:st.avg,reg:REG[st.reg]}));}catch(e){}};
var qT=function(q){return q.replace("Q"," 年第 ")+" 季";},qS=function(q){return q.slice(2,4)+"Q"+q.slice(5);};
var fx=function(v,d){return v==null?"—":v.toFixed(d==null?2:d);};
var pp=function(v,d){if(v==null)return "<span class='flat'>—</span>";var t=(v>0?"+":"")+v.toFixed(d==null?2:d);return "<span class='"+(v>0.005?"up":v<-0.005?"down":"flat")+"'>"+t+"</span>";};
var pct=function(v,dg){if(v==null||!isFinite(v))return "<span class='flat'>—</span>";var d=dg==null?1:dg,x=v.toFixed(d),z=+x===0,t=(z?"0":(v>0?"+":"")+x)+"%";return "<span class='"+(z?"flat":v>0?"up":"down")+"'>"+t+"</span>";};
var ser=function(m,r){return G[m][REG[r]];};
/* 到第 i 季為止的近 k 季平均;不足 k 季回 null */
var avg=function(a,i,k){if(i-k+1<0)return null;var s=0;for(var j=i-k+1;j<=i;j++)s+=a[j];return s/k;};
var view=function(m,r){var a=ser(m,r);if(st.avg===1)return a.slice();return a.map(function(_,i){return avg(a,i,4);});};
var CH={};
function info(){var ch=G.chained&&G.chained.length?";可能成交價 "+G.chained.map(qS).join("、")+" 因官方改過算法，是用漲跌幅回推的":"";
  $("ngInfo").textContent=G.src+";"+qT(Q[0])+"～"+qT(G.latest)+" 共 "+N+" 季;每季結束後約 22～30 日公布"+ch+"。";}
function tiles(){var r=st.reg,nm=REG[r],a=ser("nego",r),i=N-1,h="";
  var tile=function(k,v,n){return "<div class='tile'><div class='k'>"+k+"</div><div class='v'>"+v+"</div><div class='n'>"+n+"</div></div>";};
  var a4=avg(a,i,4),p4=avg(a,i-4,4),lo=0,hi=0,rk=1;for(var j=0;j<N;j++){if(a[j]<a[lo])lo=j;if(a[j]>a[hi])hi=j;if(a[j]>a[i])rk++;}
  h+=tile(esc(nm)+" "+qS(G.latest)+" 議價率",fx(a[i])+"<small>%</small>","比上季 "+pp(a[i]-a[i-1])+"　比去年同季 "+pp(a[i]-a[i-4]));
  h+=tile("近 4 季平均",fx(a4)+"<small>%</small>","前 4 季 "+fx(p4)+"%　"+pp(a4-p4));
  h+=tile(N+" 季區間",fx(a[lo],1)+"～"+fx(a[hi],1)+"<small>%</small>","最低 "+qS(Q[lo])+"、最高 "+qS(Q[hi])+";這一季由高到低排第 "+rk);
  var s=ser("sale",r),d=ser("deal",r);
  h+=tile("30 天銷售率",fx(s[i])+"<small>%</small>","比去年同季 "+pp(s[i]-s[i-4])+"　"+N+" 季最高 "+fx(Math.max.apply(null,s),1)+"%");
  h+=tile("可能成交價",fx(d[i],1)+"<small>萬/坪</small>","比去年同季 "+pct((d[i]/d[i-4]-1)*100));
  if(r===0){var best=1,worst=1;for(var k=1;k<REG.length;k++){var v=avg(ser("nego",k),i,4);if(v>avg(ser("nego",best),i,4))best=k;if(v<avg(ser("nego",worst),i,4))worst=k;}
    h+=tile("七都近 4 季平均最高",esc(REG[best].replace(/[縣市]+$/,""))+" "+fx(avg(ser("nego",best),i,4),1)+"<small>%</small>","最低 "+esc(REG[worst].replace(/[縣市]+$/,""))+" "+fx(avg(ser("nego",worst),i,4),1)+"%");}
  $("ngTiles").innerHTML=h;}
function chart(){var m=st.met,nar=($("ngChart").clientWidth||800)<560,FS=nar?13:12,W=nar?520:1000,H=nar?300:320,L=nar?40:50,R=nar?12:16,Tp=16,B=30;
  var V=REG.map(function(_,r){return view(m,r);}),raw=ser(m,st.reg),mn=1e9,mx=-1e9;
  V.forEach(function(a){a.forEach(function(v){if(v!=null){mn=Math.min(mn,v);mx=Math.max(mx,v);}});});
  if(st.avg!==1)raw.forEach(function(v){mn=Math.min(mn,v);mx=Math.max(mx,v);});
  var span=mx-mn||1,step=[0.5,1,2,5,10,20,50].filter(function(x){return span/x<=7;})[0]||100;mn=Math.floor(mn/step)*step;mx=Math.ceil(mx/step)*step;if(m!=="deal")mn=Math.max(0,mn);
  var X=function(j){return L+j/(N-1)*(W-L-R);},Y=function(v){return Tp+(1-(v-mn)/(mx-mn))*(H-Tp-B);};
  var h="",g;for(g=mn;g<=mx+1e-9;g+=step)h+="<line x1='"+L+"' x2='"+(W-R)+"' y1='"+Y(g).toFixed(1)+"' y2='"+Y(g).toFixed(1)+"' stroke='var(--line)'/><text x='"+(L-6)+"' y='"+(Y(g)+4).toFixed(1)+"' text-anchor='end' font-size='"+FS+"'>"+(step<1?g.toFixed(1):g)+"</text>";
  for(var j=0;j<N;j++)if(Q[j].slice(5)==="1"||(!nar&&Q[j].slice(5)==="3"))h+="<text x='"+X(j).toFixed(1)+"' y='"+(H-10)+"' text-anchor='middle' font-size='"+FS+"'>"+(Q[j].slice(5)==="1"?Q[j].slice(0,4):"Q3")+"</text>";
  var path=function(a){var d="",on=false;a.forEach(function(v,j){if(v==null){on=false;return;}d+=(on?"L":"M")+X(j).toFixed(1)+" "+Y(v).toFixed(1);on=true;});return d;};
  V.forEach(function(a,r){if(r!==st.reg&&r!==0)h+="<path class='o' d='"+path(a)+"'/>";});
  if(st.reg!==0)h+="<path class='n' d='"+path(V[0])+"'/>";
  if(st.avg!==1)raw.forEach(function(v,j){h+="<circle class='d' cx='"+X(j).toFixed(1)+"' cy='"+Y(v).toFixed(1)+"' r='"+(nar?3.2:2.8)+"'/>";});
  h+="<path class='s' d='"+path(V[st.reg])+"'/><line class='cur' id='ngCur' y1='"+Tp+"' y2='"+(H-B)+"' x1='0' x2='0'/><circle class='c' id='ngDot' r='4.5' cx='0' cy='0'/>";
  h+="<rect x='"+L+"' y='"+Tp+"' width='"+(W-L-R)+"' height='"+(H-Tp-B)+"' fill='transparent'/>";
  $("ngChart").setAttribute("viewBox","0 0 "+W+" "+H);$("ngChart").setAttribute("aria-label","每季"+MET[m][0]+"走勢");$("ngChart").innerHTML=h;
  CH={W:W,L:L,R:R,X:X,Y:Y,V:V,raw:raw};readAt(Math.min(st.cur,N-1));}
function readAt(j){if(!CH.V)return;var m=st.met,M=MET[m],r=st.reg,v=CH.V[r][j],k=j;
  if(v==null){for(k=j;k<N&&CH.V[r][k]==null;k++);j=k;v=CH.V[r][j];}
  st.cur=j;var c=$("ngCur"),d=$("ngDot");c.setAttribute("x1",CH.X(j));c.setAttribute("x2",CH.X(j));d.setAttribute("cx",CH.X(j));d.setAttribute("cy",CH.Y(v));
  var h="<b>"+qT(Q[j])+"</b><span><i style='background:var(--accent)'></i>"+esc(REG[r])+" "+M[0]+(st.avg===1?"":"近 4 季平均")+" <b>"+fx(v,M[2])+" "+M[1]+"</b></span>";
  if(st.avg!==1)h+="<span>單季 <b>"+fx(CH.raw[j],M[2])+" "+M[1]+"</b></span>";
  if(r!==0&&CH.V[0][j]!=null)h+="<span><i style='background:var(--chart)'></i>全國 <b>"+fx(CH.V[0][j],M[2])+" "+M[1]+"</b></span>";
  h+="<span>當季新推案 <b>"+Math.round(G.amt[REG[r]][j]).toLocaleString("en-US")+" 億元</b></span><span>灰線是其他地區</span>";
  $("ngRead").innerHTML=h;}
function move(e){if(!CH.V)return;var r=$("ngChart").getBoundingClientRect(),x=(e.clientX-r.left)/r.width*CH.W,j=Math.round((x-CH.L)/(CH.W-CH.L-CH.R)*(N-1));readAt(Math.max(0,Math.min(N-1,j)));}
function spark(a){var pts=[],mn=1e9,mx=-1e9;for(var j=3;j<N;j++){var v=avg(a,j,4);pts.push(v);mn=Math.min(mn,v);mx=Math.max(mx,v);}
  var W=84,H=22,r=mx-mn||1,d=pts.map(function(v,i){return (i?"L":"M")+(i/(pts.length-1)*(W-4)+2).toFixed(1)+" "+(H-3-(v-mn)/r*(H-6)).toFixed(1);}).join("");
  return "<svg class='sp' viewBox='0 0 "+W+" "+H+"' aria-hidden='true'><path d='"+d+"' fill='none' stroke='var(--chart)' stroke-width='1.5' stroke-linejoin='round'/></svg>";}
function table(){var i=N-1,th="<tr><th>地區</th><th class='num'>"+qS(G.latest)+" 議價率</th><th class='num hm'>比上季</th><th class='num'>比去年同季</th><th class='num'>近 4 季平均</th><th class='num hm'>前 4 季平均</th><th class='num hm'>"+N+" 季最低～最高</th><th class='num'>30 天銷售率</th><th class='num hm'>可能成交價(萬/坪)</th><th class='num hm'>當季新推案(億元)</th><th class='hm'>議價率走勢</th></tr>";
  $("ngTbl").tHead.innerHTML=th;var h="";
  REG.forEach(function(nm,r){var a=ser("nego",r),s=ser("sale",r),d=ser("deal",r);
    h+="<tr class='"+(r===0?"tot row":"row")+(r===st.reg?" sel":"")+"' data-r='"+r+"'><td><button type='button' class='nm'>"+esc(nm)+"</button></td>"+
      "<td class='num'><b>"+fx(a[i])+"%</b></td><td class='num hm'>"+pp(a[i]-a[i-1])+"</td><td class='num'>"+pp(a[i]-a[i-4])+"</td><td class='num'><b>"+fx(avg(a,i,4))+"%</b></td><td class='num hm'>"+fx(avg(a,i-4,4))+"%</td>"+
      "<td class='num hm'>"+fx(Math.min.apply(null,a),1)+"～"+fx(Math.max.apply(null,a),1)+"</td><td class='num'>"+fx(s[i])+"%</td><td class='num hm'>"+fx(d[i],1)+"</td><td class='num hm'>"+Math.round(G.amt[nm][i]).toLocaleString("en-US")+"</td><td class='hm'>"+spark(a)+"</td></tr>";});
  $("ngTbl").tBodies[0].innerHTML=h;}

/* ---------- 22 縣市買方條件(agg.js 的預售/成屋彙總、trans.js 的登記棟數) ---------- */
var CMAP={"全台":"全國","台北市":"台北市","新北市":"新北市","桃園市":"桃園市","新竹市":"新竹縣市","新竹縣":"新竹縣市","台中市":"台中市","台南市":"台南市","高雄市":"高雄市"};
var GEO=["基隆市","台北市","新北市","桃園市","新竹市","新竹縣","苗栗縣","台中市","南投縣","彰化縣","雲林縣","嘉義市","嘉義縣","台南市","高雄市","屏東縣","宜蘭縣","花蓮縣","台東縣","澎湖縣","金門縣","連江縣"];
var MINC=30,AI={};if(A)A.areas.forEach(function(x){if(!x.d)AI[x.c]=x;});
var chg=function(a,b){return a==null||!(b>0)?null:(a/b-1)*100;};
function cond(c){var o={c:c,ng:null,bn:null,bv:null,bp:null,ap:null,tr:null,sup:null},x=AI[c],g=CMAP[c];
  if(g)o.ng=avg(G.nego[g],N-1,4);
  if(x){var b=x.s.b,a=x.s.a;
    if(b){o.bn=b[0][0];if(b[0][1]>=MINC)o.bv=chg(b[0][0],b[0][1]);if(b[0][0]>=MINC&&b[0][1]>=MINC)o.bp=chg(b[1][0],b[1][1]);}
    if(a&&a[0][0]>=MINC&&a[0][1]>=MINC)o.ap=chg(a[1][0],a[1][1]);}
  if(T){var k=T.order.indexOf(c);if(k>=0){var by=T.buy[k],nw=T["new"][k],n=T.n,s=function(z,e){var t=0;for(var j=e-11;j<=e;j++)t+=z[j];return t;};
    var b12=s(by,n-1),b24=s(by,n-13),n12=s(nw,n-1);if(b24>=MINC)o.tr=chg(b12,b24);if(b12>=100)o.sup=n12/b12*100;}}
  return o;}
var BC=[["nm","地區",""],["ng","議價率(近 4 季)","num"],["bn","預售成交(筆)","num hm"],["bv","預售量年增","num"],["bp","預售單價年增","num hm"],["ap","成屋單價年增","num hm"],["tr","買賣移轉年增","num"],["sup","新屋登記 ÷ 買賣","num hm"]];
function ctable(){if(!A){$("bcTbl").tBodies[0].innerHTML="<tr><td class='note'>彙總資料沒有載入</td></tr>";return;}
  var rows=GEO.map(cond);
  if(st.sort!=="geo")rows.sort(function(a,b){var x=a[st.sort],y=b[st.sort];if(x==null&&y==null)return 0;if(x==null)return 1;if(y==null)return -1;return (x-y)*st.dir;});
  var th="<tr><th class='num'>#</th>";BC.forEach(function(c){var key=c[0]==="nm"?"geo":c[0],act=st.sort===key;
    th+="<th class='"+c[2]+"' tabindex='0' data-s='"+key+"'"+(act?" aria-sort='"+(key==="geo"?"other":st.dir<0?"descending":"ascending")+"'":"")+">"+c[1]+(act?(key==="geo"?"(北→南)":st.dir<0?" ▼":" ▲"):"")+"</th>";});
  $("bcTbl").tHead.innerHTML=th+"</tr>";
  var line=function(o,i,tot){var g=CMAP[o.c],sel=g&&REG.indexOf(g)===st.reg;
    return "<tr class='"+(tot?"tot":"")+(g?" row":"")+(sel?" sel":"")+"'"+(g?" data-g='"+esc(g)+"'":"")+"><td class='num rk'>"+(tot?"":i+1)+"</td><td>"+(g?"<button type='button' class='nm'>"+esc(o.c)+"</button>":esc(o.c))+"</td>"+
      "<td class='num"+(o.ng==null?" na":"")+"'>"+(o.ng==null?"沒有":"<b>"+fx(o.ng)+"%</b>")+"</td><td class='num hm'>"+(o.bn==null?"—":Math.round(o.bn).toLocaleString("en-US"))+"</td><td class='num'>"+pct(o.bv,0)+"</td><td class='num hm'>"+pct(o.bp)+"</td><td class='num hm'>"+pct(o.ap)+"</td>"+
      "<td class='num'>"+pct(o.tr)+"</td><td class='num hm'>"+(o.sup==null?"—":o.sup.toFixed(0)+"%")+"</td></tr>";};
  var h=line(cond("全台"),0,true);rows.forEach(function(o,i){h+=line(o,i,false);});
  $("bcTbl").tBodies[0].innerHTML=h;
  $("bcNote").textContent="議價率:國泰房地產指數近 4 季平均，新竹市、新竹縣共用「新竹縣市」。預售量、預售單價、成屋單價:實價登錄住宅成交(到 "+Math.floor(A.latest/100)+"/"+("0"+A.latest%100).slice(-2)+")，基期少於 30 筆不算;預售單價年增受建案組成影響很大。買賣移轉、新屋登記:內政部建物登記棟數"+(T?"(到 "+Math.floor(T.latest/100)+"/"+("0"+T.latest%100).slice(-2)+")":"")+";「新屋登記 ÷ 買賣」越高，代表新屋完工量相對買氣越大。有底線的縣市可以點，上面的圖會換成該地區。";}
function bars(){Array.prototype.forEach.call($("ngMet").children,function(b){var on=b.dataset.m===st.met;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});
  Array.prototype.forEach.call($("ngAvg").children,function(b){var on=+b.dataset.a===st.avg;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});}
function all(){bars();info();tiles();chart();table();ctable();save();}
$("ngMet").addEventListener("click",function(e){var b=e.target.closest("button[data-m]");if(b){st.met=b.dataset.m;all();}});
$("ngAvg").addEventListener("click",function(e){var b=e.target.closest("button[data-a]");if(b){st.avg=+b.dataset.a;all();}});
$("ngTbl").addEventListener("click",function(e){var tr=e.target.closest("tr[data-r]");if(tr){st.reg=+tr.dataset.r;all();}});
$("bcTbl").addEventListener("click",function(e){
  var th=e.target.closest("th[data-s]");if(th){var s=th.dataset.s;if(s==="geo"){st.sort="geo";st.dir=-1;}else if(st.sort===s)st.dir=-st.dir;else{st.sort=s;st.dir=-1;}ctable();return;}
  var tr=e.target.closest("tr[data-g]");if(tr){st.reg=REG.indexOf(tr.dataset.g);all();box.scrollIntoView({block:"start",behavior:"smooth"});}});
$("bcTbl").addEventListener("keydown",function(e){if((e.key==="Enter"||e.key===" ")&&e.target.matches("th[data-s]")){e.preventDefault();e.target.click();}});
$("ngChart").addEventListener("pointermove",move);$("ngChart").addEventListener("pointerdown",move);
var rz;addEventListener("resize",function(){clearTimeout(rz);rz=setTimeout(chart,150);});
all();
})();
</script>
"""
rep("</body>", JS + "</body>")
open(p, "w", encoding="utf-8").write(s)
print("ok", len(s))
