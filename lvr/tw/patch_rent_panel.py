#!/usr/bin/env python3
"""全台總覽頁加「租金」面板(rent.js;內政部租賃實價登錄的彙總，build_rent.py 產生)。
用法:python3 lvr/tw/patch_rent_panel.py <tw/beta/index.html 或 tw/index.html>
已經套過就不動(看 id="rentPanel")。要先套過 patch_onsale_panel.py(面板放在「在售建案」下面)。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if 'id="rentPanel"' in s:
    print("已經有面板，不動"); sys.exit(0)
if 'id="onsalePanel"' not in s:
    print("要先套 patch_onsale_panel.py"); sys.exit(1)

CSS = """#rtTiles{margin:0 0 12px}
#rtTiles .tile{border-left-color:var(--s6);background:var(--bg)}
#rentPanel .bar{margin:0 0 10px}
#rentPanel h3{font-family:var(--display);font-weight:600;font-size:15px;margin:18px 0 4px;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#rentPanel h3 button{font-family:var(--body);font-size:12.5px;padding:2px 10px;border-radius:99px;min-height:28px;border-color:var(--line)}
#rtChart path.l{fill:none;stroke-width:1.6;stroke-linejoin:round;stroke-linecap:round;opacity:.55}
#rtChart path.l.on{stroke-width:2.8;opacity:1}
#rtChart circle{stroke:var(--panel);stroke-width:1.5}
#rtChart line.g{stroke:var(--line)}
#rtChart line.cur{stroke:var(--muted);stroke-dasharray:3 3}
#rtChart text.na{fill:var(--muted);text-anchor:middle}
#rtRead{font-size:12.5px;color:var(--muted);min-height:20px;margin:4px 0 12px;display:flex;flex-wrap:wrap;gap:2px 12px}
#rtRead b{color:var(--ink);font-weight:500}
#rtRead i{display:inline-block;width:12px;height:3px;margin-right:4px;vertical-align:middle}
#rtTbl td:nth-child(2),#rtTown td.w{white-space:normal;min-width:4.5em}
#rtTbl td small,#rtTown td small{color:var(--muted);font-size:11.5px}
#rtTown td.w span{color:var(--muted)}
"""
HTML = """  <section class="panel" id="rentPanel" aria-label="租金">
    <div class="scope"><h2>租金(租賃實價登錄)</h2></div>
    <p class="note" id="rtInfo" style="margin:-4px 0 10px"></p>
    <div class="bar">
      <div class="grp" id="rtCls"><span>租約</span><button type="button" data-c="mk">一般</button><button type="button" data-c="sh">社會住宅</button><button type="button" data-c="all">全部</button></div>
      <div class="grp" id="rtTyp"><span>房型</span><button type="button" data-t="suite">套房雅房</button><button type="button" data-t="r2">2 房</button><button type="button" data-t="r3">3 房</button><button type="button" data-t="house">透天</button></div>
    </div>
    <div class="tiles" id="rtTiles"></div>
    <h3 id="rtChartH"></h3>
    <svg id="rtChart" role="img" aria-label="每季月租中位數"></svg>
    <div id="rtRead"></div>
    <div class="tscroll"><table id="rtTbl"><thead></thead><tbody></tbody></table></div>
    <h3 id="rtTownH"></h3>
    <p class="note" id="rtTownN" style="margin:0 0 8px"></p>
    <div class="tscroll"><table id="rtTown"><thead></thead><tbody></tbody></table></div>
    <p class="note" style="margin:10px 0 0">月租 = 租約上的每月租金，取中位數(一半的租約比它高、一半比它低)。<b>這不是全部的租屋市場</b>:只有仲介成交、包租業轉租、代管的租約要申報，房東自己出租的不在裡面，都會區與新大樓的比例會偏高。「社會住宅」是政府的社宅包租代管，租金有打折，全台約占 6 成，所以預設只看「一般」。租金含不含管理費、車位、水電、家具，每筆不一樣，單筆不能直接比。樣本不到 30 筆的不顯示數字(寫「—」)，小鄉鎮多半看不到。「套房雅房」含獨立套房、分租套房、分租雅房，各縣市的組成不同(學生雅房多的地方會偏低);「透天」是整棟出租。「比前 1 年」是近 1 年和再前 1 年的月租中位數相比，租出去的房子不是同一批，小縣市會跳動。</p>
  </section>

"""
NOTE = """      <li>「租金」面板用內政部租賃實價登錄(每季檔加每 10 天檔)，依租賃日統計;只算住宅，備註是親友、員工的不算。一般與社會住宅分開算。它只涵蓋仲介成交與包租代管的租約，不是全部的租屋市場。</li>
"""
JS = r"""<script src="rent.js"></script>
<script>
/* 租金面板:內政部租賃實價登錄的彙總(build_rent.py)。c[0]=全台、c[1..22]=縣市;cells["租約|房型"]={w:[筆數,月租,元/坪,坪],p:[筆數,月租,元/坪],q:[[筆數,月租,元/坪]…]};t[縣市]=[[鄉鎮,[全部筆數,社宅,套房],{"租約|房型":[筆數,月租,元/坪,坪,前1年筆數,前1年月租]}]…] */
(function(){
"use strict";
var R=window.TWRENT,box=document.getElementById("rentPanel");
if(!box)return;
var $=function(id){return document.getElementById(id);};
if(!R){$("rtInfo").textContent="租金資料沒有載入成功，請重新整理";return;}
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});};
var MIN=30,Q=R.q,NQ=Q.length,C=R.c;
var CN={mk:"一般",sh:"社會住宅",all:"全部"},TN={suite:"套房雅房",r2:"2 房",r3:"3 房",house:"透天"},COL={mk:"var(--s2)",sh:"var(--s3)",all:"var(--s1)"};
var fi=function(v){return v==null?"—":Math.round(v).toLocaleString("en-US");};
var ymT=function(ym){return Math.floor(ym/100)+"/"+("0"+ym%100).slice(-2);};
var st={reg:0,town:null,cls:"mk",typ:"r3",sort:"geo",dir:-1,ts:"rent",td:-1,cur:NQ-1};
try{var sv=JSON.parse(localStorage.getItem("twrt")||"{}");if(CN[sv.cls])st.cls=sv.cls;if(TN[sv.typ])st.typ=sv.typ;
  if(typeof sv.reg==="string")for(var i0=1;i0<C.length;i0++)if(C[i0].name===sv.reg)st.reg=i0;}catch(e){}
var save=function(){try{localStorage.setItem("twrt",JSON.stringify({reg:st.reg?C[st.reg].name:"",cls:st.cls,typ:st.typ}));}catch(e){}};
var cell=function(reg,cls,typ){return C[reg].cells[(cls||st.cls)+"|"+(typ||st.typ)]||{w:[0],p:[0],q:[]};};
var ok=function(a){return !!a&&a[0]>=MIN&&a[1]!=null;};
var chg=function(a,b){return a==null||b==null||!b?null:a/b-1;};
var pct=function(v,d){if(v==null)return "<span class='flat'>—</span>";var x=v*100,cl=Math.abs(x)<0.05?"flat":x>0?"up":"down";return "<span class='"+cl+"'>"+(x>0?"+":"")+x.toFixed(d==null?1:d)+"%</span>";};
var few=function(n){return "<small>"+(n?"只有 "+fi(n)+" 筆":"沒有資料")+"</small>";};
var townRow=function(reg,name){var l=R.t[C[reg].name]||[];for(var i=0;i<l.length;i++)if(l[i][0]===name)return l[i];return null;};
/* 目前選的地區(縣市或鄉鎮)的數字:{n,rent,unit,ping,pn,prent} 或 null */
function pick(reg,town,cls){
  if(town){var tr=townRow(reg,town),a=tr?tr[2][(cls||st.cls)+"|"+st.typ]:null;if(!a)return {n:0};
    return {n:a[0],rent:a[0]>=MIN?a[1]:null,unit:a[0]>=MIN?a[2]:null,ping:a[0]>=MIN?a[3]:null,pn:a[4]||0,prent:a[4]>=MIN?a[5]:null};}
  var c=cell(reg,cls),w=c.w,p=c.p;
  return {n:w[0],rent:ok(w)?w[1]:null,unit:ok(w)?w[2]:null,ping:ok(w)?w[3]:null,pn:p[0],prent:ok(p)?p[1]:null};}
var scopeName=function(){return st.town?C[st.reg].name+st.town:C[st.reg].name;};
function tiles(){var d=pick(st.reg,st.town),nm=esc(scopeName()),h="",tot=st.town?(townRow(st.reg,st.town)||[0,[0,0,0]])[1]:C[st.reg].tot;
  var tile=function(k,v,n){return "<div class='tile'><div class='k'>"+k+"</div><div class='v'>"+v+"</div><div class='n'>"+n+"</div></div>";};
  h+=tile(nm+" "+TN[st.typ]+" 月租中位數",d.rent==null?"—":fi(d.rent)+"<small>元</small>",CN[st.cls]+"租約;近 1 年 "+fi(d.n)+" 筆"+(d.rent==null?"(不到 "+MIN+" 筆不顯示)":""));
  h+=tile("每坪月租",d.unit==null?"—":fi(d.unit)+"<small>元/坪</small>",d.ping==null?"月租 ÷ 建物坪數":"坪數中位數 "+d.ping+" 坪(含公設)");
  h+=tile("比前 1 年",pct(chg(d.rent,d.prent)),d.prent==null?"前 1 年樣本不到 "+MIN+" 筆":"前 1 年 "+fi(d.prent)+" 元("+fi(d.pn)+" 筆)");
  if(st.cls!=="all"){var o=st.cls==="mk"?"sh":"mk",e=pick(st.reg,st.town,o),g=chg(e.rent,d.rent);
    h+=tile("同房型的"+CN[o],e.rent==null?"—":fi(e.rent)+"<small>元</small>",g==null?(e.n?"只有 "+fi(e.n)+" 筆":"沒有資料"):"比"+CN[st.cls]+(g<0?"低 ":"高 ")+Math.abs(g*100).toFixed(0)+"%("+fi(e.n)+" 筆)");}
  h+=tile("社會住宅占比",tot[0]?Math.round(tot[1]/tot[0]*100)+"<small>%</small>":"—","近 1 年住宅租約 "+fi(tot[0])+" 筆;套房雅房占 "+(tot[0]?Math.round(tot[2]/tot[0]*100):0)+"%");
  $("rtTiles").innerHTML=h;}
function qser(reg,cls){return cell(reg,cls).q.map(function(x){return ok(x)?x[1]:null;});}
function spark(a){var v=[],mn=1e12,mx=-1;a.forEach(function(x,i){if(x!=null){v.push([i,x]);mn=Math.min(mn,x);mx=Math.max(mx,x);}});
  if(v.length<2)return "";var W=66,H=22,d="";
  v.forEach(function(p,k){d+=(k?"L":"M")+(1+p[0]/(NQ-1)*(W-2)).toFixed(1)+" "+(mx===mn?H/2:(H-2-(p[1]-mn)/(mx-mn)*(H-4))).toFixed(1);});
  return "<svg class='sp' viewBox='0 0 "+W+" "+H+"' aria-hidden='true'><path d='"+d+"' fill='none' stroke='"+COL[st.cls]+"' stroke-width='1.5' stroke-linejoin='round'/></svg>";}
var GEO={};
function chart(){var el=$("rtChart"),nar=(el.clientWidth||800)<560,FS=nar?13:12,W=nar?520:1000,H=nar?280:300,L=nar?52:62,Rr=nar?12:16,T=14,B=30;
  var keys=st.cls==="all"?["mk","sh","all"]:["mk","sh"],S=keys.map(function(k){return qser(st.reg,k);}),mn=1e12,mx=-1;
  S.forEach(function(a){a.forEach(function(v){if(v!=null){mn=Math.min(mn,v);mx=Math.max(mx,v);}});});
  $("rtChartH").innerHTML=esc(C[st.reg].name)+" "+TN[st.typ]+" 每季月租中位數"+(st.town?"<small style='font-family:var(--body);font-weight:400;font-size:12.5px;color:var(--muted)'>鄉鎮市區樣本太少，沒有每季走勢;這張圖是整個"+esc(C[st.reg].name)+"</small>":"");
  el.setAttribute("viewBox","0 0 "+W+" "+H);
  if(mx<0){el.innerHTML="<text class='na' x='"+W/2+"' y='"+H/2+"' font-size='"+(FS+1)+"'>每季樣本都不到 "+MIN+" 筆，畫不出走勢</text>";$("rtRead").innerHTML="";GEO=null;return;}
  var span=Math.max(mx-mn,mx*0.08),raw=span*1.3/4,pw=Math.pow(10,Math.floor(Math.log(raw)/Math.LN10)),step=[1,2,2.5,5,10].map(function(m){return m*pw;}).filter(function(x){return x>=raw;})[0];
  var lo=Math.max(0,Math.floor((mn-span*0.15)/step)*step),hi=Math.ceil((mx+span*0.1)/step)*step;
  var X=function(i){return L+(W-L-Rr)*(NQ===1?0.5:i/(NQ-1));},Y=function(v){return T+(H-T-B)*(1-(v-lo)/(hi-lo));},h="";
  for(var g=lo;g<=hi+1e-6;g+=step)h+="<line class='g' x1='"+L+"' x2='"+(W-Rr)+"' y1='"+Y(g).toFixed(1)+"' y2='"+Y(g).toFixed(1)+"'/><text x='"+(L-6)+"' y='"+(Y(g)+4).toFixed(1)+"' text-anchor='end' font-size='"+FS+"'>"+fi(g)+"</text>";
  var every=nar?2:1;Q.forEach(function(q,i){if((NQ-1-i)%every===0)h+="<text x='"+(i===NQ-1?W-2:X(i)).toFixed(1)+"' y='"+(H-9)+"' text-anchor='"+(i===NQ-1?"end":"middle")+"' font-size='"+FS+"'>"+q.slice(2)+"</text>";});
  h+="<line class='cur' id='rtCur' y1='"+T+"' y2='"+(H-B)+"' x1='0' x2='0'/>";
  keys.forEach(function(k,j){var a=S[j],d="",pen=false,on=k===st.cls,dots="";
    a.forEach(function(v,i){if(v==null){pen=false;return;}d+=(pen?"L":"M")+X(i).toFixed(1)+" "+Y(v).toFixed(1);pen=true;dots+="<circle cx='"+X(i).toFixed(1)+"' cy='"+Y(v).toFixed(1)+"' r='"+(on?3.6:2.6)+"' fill='"+COL[k]+"'"+(on?"":" opacity='.6'")+"/>";});
    h+="<path class='l"+(on?" on":"")+"' d='"+d+"' stroke='"+COL[k]+"'/>"+dots;});
  el.innerHTML=h;GEO={X:X,W:W,L:L,Rr:Rr,keys:keys};read();}
function read(){if(!GEO){return;}var i=Math.max(0,Math.min(NQ-1,st.cur)),c=$("rtCur");if(c){c.setAttribute("x1",GEO.X(i));c.setAttribute("x2",GEO.X(i));}
  var h="<span><b>"+Q[i].replace("Q"," 年第 ")+" 季</b></span>";
  GEO.keys.forEach(function(k){var x=cell(st.reg,k).q[i]||[0];h+="<span><i style='background:"+COL[k]+"'></i>"+CN[k]+" <b>"+(ok(x)?fi(x[1])+" 元":"—")+"</b>("+fi(x[0])+" 筆"+(ok(x)&&x[2]!=null?"，"+fi(x[2])+" 元/坪":"")+")</span>";});
  $("rtRead").innerHTML=h;}
function head(el,cols,sort,dir,attr){var th="<tr><th class='num'>#</th>";cols.forEach(function(c){var so=c[3]!==0,key=c[0],act=sort===key;
    th+="<th class='"+c[2]+"'"+(so?" tabindex='0' data-"+attr+"='"+key+"'"+(act?" aria-sort='"+(key==="geo"?"other":dir<0?"descending":"ascending")+"'":""):"")+">"+c[1]+(act?(key==="geo"?"(北→南)":dir<0?" ▼":" ▲"):"")+"</th>";});
  el.tHead.innerHTML=th+"</tr>";}
var cmp=function(k,dir){return function(x,y){var a=x.v[k],b=y.v[k];if(typeof a==="string")return a.localeCompare(b,"zh-Hant")*dir;if(a==null&&b==null)return (y.v.n||0)-(x.v.n||0);if(a==null)return 1;if(b==null)return -1;return (a-b)*dir;};};
function table(){var o=st.cls==="mk"?"sh":st.cls==="sh"?"mk":null,rows=[];
  var mk=function(i){var d=pick(i,null),e=o?pick(i,null,o):{};return {i:i,v:{n:d.n,rent:d.rent,unit:d.unit,ping:d.ping,yoy:chg(d.rent,d.prent),oth:e.rent==null?null:e.rent}};};
  for(var i=1;i<C.length;i++)if(C[i].tot[0])rows.push(mk(i));
  if(st.sort!=="geo")rows.sort(cmp(st.sort,st.dir));
  var cols=[["geo","地區",""],["rent","月租(元)","num"],["yoy","比前 1 年","num"],["unit","元/坪","num"],["ping","坪數","num hm"],["n","筆數","num"]];
  if(o)cols.push(["oth",CN[o]+"月租","num hm"]);cols.push(["sp","每季走勢","hm",0]);
  head($("rtTbl"),cols,st.sort,st.dir,"s");
  var line=function(x,k,tot){var v=x.v,i=x.i;return "<tr class='"+(tot?"tot row":"row")+(i===st.reg&&!st.town?" sel":"")+"' data-r='"+i+"'><td class='num rk'>"+(tot?"":k+1)+"</td><td><button type='button' class='nm'>"+esc(C[i].name)+"</button></td>"+
    "<td class='num'>"+(v.rent==null?"—":"<b>"+fi(v.rent)+"</b>")+"</td><td class='num'>"+pct(v.yoy)+"</td><td class='num'>"+fi(v.unit)+"</td><td class='num hm'>"+(v.ping==null?"—":v.ping)+"</td><td class='num'>"+(v.rent==null?few(v.n):fi(v.n))+"</td>"+
    (o?"<td class='num hm'>"+fi(v.oth)+"</td>":"")+"<td class='hm'>"+spark(qser(i))+"</td></tr>";};
  var h=line(mk(0),0,true);rows.forEach(function(x,k){h+=line(x,k,false);});
  $("rtTbl").tBodies[0].innerHTML=h;}
function townTable(){var all=st.reg===0,rows=[],hid=0,key=st.cls+"|"+st.typ;
  var push=function(ci,t){var a=t[2][key]||[0],good=a[0]>=MIN&&a[1]!=null;
    rows.push({c:ci,d:t[0],v:{nm:t[0],n:a[0],rent:good?a[1]:null,unit:good?a[2]:null,ping:good?a[3]:null,yoy:good&&a[4]>=MIN?chg(a[1],a[5]):null}});};
  if(all){for(var i=1;i<C.length;i++)(R.t[C[i].name]||[]).forEach(function(t){push(i,t);});rows=rows.filter(function(x){return x.v.rent!=null;});
    var nAll=rows.length;rows.sort(cmp("rent",-1));rows=rows.slice(0,30);if(st.ts!=="rent"||st.td!==-1)rows.sort(cmp(st.ts,st.td));
    $("rtTownH").innerHTML="全台 "+TN[st.typ]+" 月租最高的 30 個鄉鎮市區";
    $("rtTownN").textContent=CN[st.cls]+"租約、近 1 年樣本滿 "+MIN+" 筆的鄉鎮市區有 "+nAll+" 個，這裡列月租最高的 30 個。點一列:切到那個縣市，上面的方塊換成那個鄉鎮市區。";}
  else{(R.t[C[st.reg].name]||[]).forEach(function(t){push(st.reg,t);});hid=rows.filter(function(x){return !x.v.n;}).length;rows=rows.filter(function(x){return x.v.n>0;});rows.sort(cmp(st.ts,st.td));
    var good=rows.filter(function(x){return x.v.rent!=null;}).length,nm=C[st.reg].name;
    $("rtTownH").innerHTML=esc(nm)+"各鄉鎮市區"+(st.town?"<button type='button' id='rtBack'>回到"+esc(nm)+"</button>":"");
    $("rtTownN").textContent=(nm==="嘉義市"||nm==="新竹市"?nm+"的租賃資料沒有分區，只有整個市的數字。":"樣本滿 "+MIN+" 筆的有 "+good+" 個"+(rows.length>good?"，不到 "+MIN+" 筆的 "+(rows.length-good)+" 個寫「—」":"")+(hid?"，另有 "+hid+" 個沒有這種租約(沒列)":"")+"。點一列，上面的方塊換成那個鄉鎮市區;再點一次取消。");}
  var cols=[["nm","鄉鎮市區","w"],["rent","月租(元)","num"],["yoy","比前 1 年","num"],["unit","元/坪","num"],["ping","坪數","num hm"],["n","筆數","num"]];
  var tb=$("rtTown");head(tb,cols,st.ts,st.td,"t");
  tb.tBodies[0].innerHTML=rows.map(function(x,k){var v=x.v,sel=st.town!=null&&st.reg===x.c&&st.town===x.d;
    return "<tr class='row"+(sel?" sel":"")+"' data-c='"+x.c+"' data-d='"+esc(x.d)+"'><td class='num rk'>"+(k+1)+"</td><td class='w'><button type='button' class='nm'>"+(all?"<span>"+esc(C[x.c].name)+"</span> ":"")+esc(x.d)+"</button></td>"+
      "<td class='num'>"+(v.rent==null?"—":"<b>"+fi(v.rent)+"</b>")+"</td><td class='num'>"+pct(v.yoy)+"</td><td class='num'>"+fi(v.unit)+"</td><td class='num hm'>"+(v.ping==null?"—":v.ping)+"</td><td class='num'>"+(v.rent==null?few(v.n):fi(v.n))+"</td></tr>";}).join("")||"<tr><td colspan='7' class='note'>這個縣市沒有符合的租約</td></tr>";}
function btns(){Array.prototype.forEach.call($("rtCls").querySelectorAll("button"),function(b){var on=b.dataset.c===st.cls;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});
  Array.prototype.forEach.call($("rtTyp").querySelectorAll("button"),function(b){var on=b.dataset.t===st.typ;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});}
function all(){btns();tiles();chart();table();townTable();save();}
$("rtCls").addEventListener("click",function(e){var b=e.target.closest("button[data-c]");if(b){st.cls=b.dataset.c;if(st.sort==="oth"){st.sort="geo";st.dir=-1;}all();}});
$("rtTyp").addEventListener("click",function(e){var b=e.target.closest("button[data-t]");if(b){st.typ=b.dataset.t;all();}});
$("rtTbl").addEventListener("click",function(e){
  var th=e.target.closest("th[data-s]");if(th){var s=th.dataset.s;if(s==="geo"){st.sort="geo";st.dir=-1;}else if(st.sort===s)st.dir=-st.dir;else{st.sort=s;st.dir=-1;}table();return;}
  var tr=e.target.closest("tr[data-r]");if(tr){st.reg=+tr.dataset.r;st.town=null;st.ts="rent";st.td=-1;all();}});
$("rtTown").addEventListener("click",function(e){
  var th=e.target.closest("th[data-t]");if(th){var s=th.dataset.t;if(st.ts===s)st.td=-st.td;else{st.ts=s;st.td=s==="nm"?1:-1;}townTable();return;}
  var tr=e.target.closest("tr[data-c]");if(tr){var c=+tr.dataset.c,d=tr.dataset.d;if(st.reg===c&&st.town===d)st.town=null;else{st.reg=c;st.town=d;}st.ts="rent";st.td=-1;all();}});
$("rtTownH").addEventListener("click",function(e){if(e.target.closest("#rtBack")){st.town=null;all();}});
[$("rtTbl"),$("rtTown")].forEach(function(t){t.addEventListener("keydown",function(e){if((e.key==="Enter"||e.key===" ")&&e.target.matches("th[tabindex]")){e.preventDefault();e.target.click();}});});
var move=function(e){if(!GEO)return;var r=$("rtChart").getBoundingClientRect();if(!r.width)return;var x=(e.clientX-r.left)/r.width*GEO.W,i=Math.round((x-GEO.L)/(GEO.W-GEO.L-GEO.Rr)*(NQ-1));i=Math.max(0,Math.min(NQ-1,i));if(i!==st.cur){st.cur=i;read();}};
$("rtChart").addEventListener("pointermove",move);$("rtChart").addEventListener("pointerdown",move);
var rz;window.addEventListener("resize",function(){clearTimeout(rz);rz=setTimeout(chart,150);});
$("rtInfo").textContent="內政部租賃實價登錄;近 1 年 = 租賃日 "+ymT(R.win[0])+"～"+ymT(R.win[1])+"，前 1 年 = "+ymT(R.prev[0])+"～"+ymT(R.prev[1])+";"+R.fetchedAt.slice(0,10)+" 彙總。只含仲介成交與包租代管的租約。選租約與房型 → 點縣市 → 看鄉鎮市區。";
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
