#!/usr/bin/env python3
"""全台總覽「買賣移轉棟數」面板:加「每月 | 每年」切換;每年模式一年一根柱子，分兩段(深 = 1～最新月，淺 = 其餘月份)。
用法:python3 lvr/tw/patch_trans_year.py <index.html>   (要先套過 patch_trans_panel.py;已套過本檔就不動)
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if 'id="trMode"' in s:
    print("已經套過，不動"); sys.exit(0)
def rep(old, new, name):
    global s
    if s.count(old) != 1:
        print("找不到插入點:" + name, s.count(old)); sys.exit(1)
    s = s.replace(old, new)
rep("#trChart rect.b.cur{opacity:1}\n",
    "#trChart rect.b.cur{opacity:1}\n#trChart rect.d{fill:var(--chart);opacity:.82}\n#trChart rect.l{fill:var(--chart);opacity:.28}\n#trChart rect.d.cur{opacity:1}\n#trChart rect.l.cur{opacity:.45}\n#trChart text.vl{fill:var(--ink);text-anchor:middle}\n", "css")
rep('      <div class="grp" id="trRange">',
    '      <div class="grp" id="trMode"><button type="button" data-m="m">每月</button><button type="button" data-m="y">每年</button></div>\n      <div class="grp" id="trRange">', "html")
rep('var st={item:"buy",range:120,reg:0,sort:"geo",dir:-1,cur:N-1};', 'var st={item:"buy",mode:"m",range:120,reg:0,sort:"geo",dir:-1,cur:N-1};', "state")
rep('if(sv.item==="new")st.item="new";', 'if(sv.item==="new")st.item="new";if(sv.mode==="y")st.mode="y";', "load")
rep('JSON.stringify({item:st.item,range:st.range,reg:ORD[st.reg]})', 'JSON.stringify({item:st.item,mode:st.mode,range:st.range,reg:ORD[st.reg]})', "save")
YEAR = r"""/* 每年模式:一年一根，深色 = 1～最新月(和今年同期)，淺色 = 其餘月份 */
function yrs(a){var Y=[],y0=Math.floor(T.first/100);for(var y=y0;y<=LY;y++){var b=(y-y0)*12,pp=0,q=0;for(var m=0;m<12;m++){var i=b+m;if(i>=N)break;if(m<LM)pp+=a[i];else q+=a[i];}Y.push({y:y,p:pp,q:q,full:b+12<=N});}return Y;}
var shortN=function(v){return v>=10000?(v/10000).toFixed(1)+"萬":Math.round(v).toLocaleString("en-US");};
function chartY(){var Y=yrs(ser(st.reg)),nar=($("trChart").clientWidth||800)<560,FS=nar?13:12,W=nar?520:1000,H=nar?300:320,L=nar?44:56,R=nar?10:14,Tp=22,B=30;
  var k=st.range?Math.min(st.range/12,Y.length):Y.length,i0=Y.length-k,mx=0,j;for(j=i0;j<Y.length;j++)mx=Math.max(mx,Y[j].p+Y[j].q);
  if(mx<=0){$("trChart").innerHTML="";$("trChart").setAttribute("viewBox","0 0 "+W+" 40");$("trRead").textContent="沒有資料";CH={};return;}
  var step=[1,2,5,10,20,50,100,200,500,1000,2000,5000,10000,20000,50000,100000].filter(function(x){return mx/x<=6;})[0]||200000;mx=Math.ceil(mx/step)*step;
  var bw=(W-L-R)/k,gap=Math.min(12,bw*0.22),X=function(j){return L+(j-i0)*bw;},Yv=function(v){return Tp+(1-v/mx)*(H-Tp-B);};
  var h="";for(var g=0;g<=mx;g+=step)h+="<line x1='"+L+"' x2='"+(W-R)+"' y1='"+Yv(g)+"' y2='"+Yv(g)+"' stroke='var(--line)'/><text x='"+(L-6)+"' y='"+(Yv(g)+4)+"' text-anchor='end' font-size='"+FS+"'>"+g.toLocaleString("en-US")+"</text>";
  var ye=k<=10?1:(nar?5:2),lab=bw>=(nar?40:34);
  for(j=i0;j<Y.length;j++){var o=Y[j],x=(X(j)+gap/2).toFixed(1),w=(bw-gap).toFixed(1);
    h+="<rect class='d' data-j='"+j+"' x='"+x+"' y='"+Yv(o.p).toFixed(1)+"' width='"+w+"' height='"+(H-B-Yv(o.p)).toFixed(1)+"'/>";
    if(o.q>0)h+="<rect class='l' data-j='"+j+"' x='"+x+"' y='"+Yv(o.p+o.q).toFixed(1)+"' width='"+w+"' height='"+(Yv(o.p)-Yv(o.p+o.q)).toFixed(1)+"'/>";
    if(lab)h+="<text class='vl' x='"+(X(j)+bw/2).toFixed(1)+"' y='"+(Yv(o.p+o.q)-5).toFixed(1)+"' font-size='"+(FS-1)+"'>"+shortN(o.p+o.q)+"</text>";
    if(o.y%ye===0||j===Y.length-1&&k<=10)h+="<text x='"+(X(j)+bw/2).toFixed(1)+"' y='"+(H-10)+"' text-anchor='middle' font-size='"+FS+"'>"+(nar&&k>10?"'"+String(o.y).slice(2):o.y)+"</text>";}
  h+="<rect id='trHit' x='"+L+"' y='"+Tp+"' width='"+(W-L-R)+"' height='"+(H-Tp-B)+"' fill='transparent'/>";
  $("trChart").setAttribute("viewBox","0 0 "+W+" "+H);$("trChart").innerHTML=h;
  CH={y:Y,W:W,L:L,R:R,i0:i0,k:k};readY(Y.length-1);}
function readY(j){var Y=CH.y,o=Y[j],pv=j>0?Y[j-1]:null,sw=function(op){return "<i style='display:inline-block;width:8px;height:8px;background:var(--chart);opacity:"+op+";margin-right:4px'></i>";};
  var h="<b>"+esc(ORD[st.reg])+" "+o.y+" 年 "+itemName()+"</b>";
  if(LM<12){h+="<span>"+sw(.82)+"1～"+LM+" 月 <b>"+fi(o.p)+" 棟</b> 年增 "+pct(pv?chgM(o.p,pv.p):null)+"</span>";
    h+=o.full?"<span>"+sw(.28)+(LM+1)+"～12 月 <b>"+fi(o.q)+" 棟</b></span><span>全年 <b>"+fi(o.p+o.q)+" 棟</b> 年增 "+pct(pv?chgM(o.p+o.q,pv.p+pv.q):null)+"</span>":"<span>全年還沒過完</span>";}
  else h+="<span>"+sw(.82)+"全年 <b>"+fi(o.p)+" 棟</b> 年增 "+pct(pv?chgM(o.p,pv.p):null)+"</span>";
  $("trRead").innerHTML=h;
  Array.prototype.forEach.call($("trChart").querySelectorAll("rect.cur"),function(c){c.classList.remove("cur");});
  Array.prototype.forEach.call($("trChart").querySelectorAll("rect[data-j='"+j+"']"),function(c){c.classList.add("cur");});}
function chart(){if(st.mode==="y")chartY();else chartM();}
function info(){$("trInfo").textContent="內政部統計處 建物所有權登記;"+ymT(T.first)+"～"+ymT(T.latest)+" 共 "+N+" 個月，每月更新;"+(st.mode==="y"?(LM<12?"深藍 = 每年 1～"+LM+" 月(和今年同期)，淺藍 = "+(LM+1)+"～12 月;柱上數字是全年棟數("+LY+" 年是累計)":"藍柱 = 每年棟數"):"藍柱 = 每月棟數，橘線 = 近 12 個月平均")+";"+T.fetchedAt+" 抓取";}
"""
rep('var CH={};\nfunction chart(){var a=ser(st.reg),nar=', 'var CH={};\n' + YEAR + 'function chartM(){var a=ser(st.reg),nar=', "chart")
rep('function readAt(j){var a=CH.a;st.cur=j;', 'function readAt(j){if(CH.y){readY(j);return;}var a=CH.a;st.cur=j;', "readAt")
rep('function move(e){if(!CH.a)return;var r=$("trChart").getBoundingClientRect(),x=(e.clientX-r.left)/r.width*CH.W,j=',
    'function move(e){if(!CH.a&&!CH.y)return;var r=$("trChart").getBoundingClientRect(),x=(e.clientX-r.left)/r.width*CH.W,j;if(CH.y){j=CH.i0+Math.floor((x-CH.L)/(CH.W-CH.L-CH.R)*CH.k);readY(Math.max(CH.i0,Math.min(CH.y.length-1,j)));return;}j=', "move")
rep('function bars(){Array.prototype.forEach.call($("trItem").children', 'function bars(){Array.prototype.forEach.call($("trMode").children,function(b){var on=b.dataset.m===st.mode;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on);});\n  Array.prototype.forEach.call($("trItem").children', "bars")
rep('function all(){bars();tiles();st.cur=N-1;chart();table();save();}', 'function all(){bars();info();tiles();st.cur=N-1;chart();table();save();}', "all")
rep('$("trRange").addEventListener("click"', '$("trMode").addEventListener("click",function(e){var b=e.target.closest("button[data-m]");if(b){st.mode=b.dataset.m;all();}});\n$("trRange").addEventListener("click"', "listener")
i = s.index('$("trInfo").textContent="內政部統計處 建物所有權登記;"+ymT(T.first)+"～"+ymT(T.latest)+" 共 "+N+" 個月，每月更新;藍柱')
j = s.index("\n", i)
s = s[:i] + s[j + 1:]
open(p, "w", encoding="utf-8").write(s)
print("ok", len(s))
