#!/usr/bin/env python3
"""每 10 天資料(recent.js)＋成交明細「每日成交」檢視(2026-12-29，嘉義・雲林板;12-30 改成 12 個台灣板通用)。
用法:python3 patch_recent.py <舊 index.html> <新 index.html>
每一處都要剛好對到(次數不對就停)。"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
N = [0]
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit('對不到(%d 次，應該 %d 次):%s' % (c, n, a[:70]))
    s = s.replace(a, b); N[0] += 1
if 'recent.js' in s:
    sys.exit('這個檔已經套過了')

# 1 載入 recent.js(檔案不存在時頁面照舊)
rep('<script src="data.js"></script>', '<script src="data.js"></script>\n<script src="recent.js"></script>')

# 2 樣式
rep('.rsort{display:none}', '''.pill.nw{color:#fff;background:var(--chart);border-color:var(--chart)}
.rview{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 6px;font-size:12.5px;color:var(--muted)}
.rview button{font:inherit;font-size:12.5px;padding:2px 10px;border:1px solid var(--line);border-radius:14px;background:transparent;color:var(--ink);cursor:pointer;min-height:26px}
.rview button.on{background:var(--accent);border-color:var(--accent);color:#fff}
#rows tr.dayh td.dh{flex:1 1 100%;background:var(--chart-soft);color:var(--ink)!important;font-weight:600;padding:5px 8px!important;text-align:left!important;font-size:13px}
#rows tr.dayh td.dh small{font-weight:400;color:var(--muted);margin-left:8px;font-size:12px}
.rsort{display:none}''')

# 3 檢視切換鈕
rep('<div class="rsort"><label for="rSortK">排序</label>',
    '<div class="rview" id="rView"><span>檢視</span><button type="button" data-rv="0">逐筆</button><button type="button" data-rv="1">每日成交</button><span id="rDayInfo"></span></div>\n    <div class="rsort"><label for="rSortK">排序</label>')

# 4 把 recent.js 併進內建資料
rep('sortKey="date",sortDir=-1,shown=100,VIEW=[];',
    '''sortKey="date",sortDir=-1,shown=100,VIEW=[];
/* 每 10 天資料(recent.js，2026-12-29):內政部每月 1、11、21 日發布、還沒進每季檔的成交。只有和這份 data.js 同一季別基準時才併入;r._n＝發布日 */
var RCT=null;(function(){try{var B=window.RECENTB;if(!BASE||!B||!B.rows||!B.rows.length||!window.BUILTIN.dict||B.base!==window.BUILTIN.seasons)return;
  var ids={};BASE.forEach(function(r){ids[r.id]=r;});var P=B.periods||[];
  var add=expand(B).filter(function(r,i){var p=B.pb&&B.pb[i]>=0?P[B.pb[i]]:null;r._n=p?p.pub:"1";return !ids[r.id];});
  (B.gp||[]).forEach(function(g){var r=ids[g[0]];if(r&&!r.xg)r.xg=g[1];});
  if(!add.length)return;BASE=BASE.concat(add);RCT={n:add.length,regTo:B.regTo||0,preTo:B.preTo||0,asof:B.asof||"",last:P.length?P[P.length-1].pub:""};}catch(e){}})();
var rDay=0;try{rDay=localStorage.getItem("lvrRDay")==="1"?1:0;}catch(e){}
function nwPill(r){return r._n?"<span class='pill nw' title='每 10 天資料"+(r._n.length===8?":內政部 "+roc(+r._n)+" 發布":"")+"，更正與解約要等每季更新'>新</span>":"";}
function dayLabel(d){return roc(d)+"("+"日一二三四五六".charAt(new Date(Math.floor(d/10000),Math.floor(d/100)%100-1,d%100).getDay())+")";}''')

# 5 資料說明
import re
m5 = re.findall(r'"登記的[^"]{1,40}資料":""\)', s)
if len(m5) != 1:
    sys.exit('資料說明那一句對不到(%d 次)' % len(m5))
rep(m5[0], m5[0][:-len(':"")')] + '''+(RCT?"，含每 10 天資料 "+RCT.n.toLocaleString()+" 筆("+(RCT.regTo?"成屋登記到 "+roc(RCT.regTo):"")+(RCT.preTo?"、預售成交到 "+roc(RCT.preTo):"")+"，明細標「新」)":""):"")''')

# 6 成交明細:新標籤、每日分組
rep('''  var oneD=!!$("fDist").value;
  var body=s.slice(0,shown).map(function(r){
    var marks=firstPill(r)+''',
    '''  var oneD=!!$("fDist").value;
  var DAY=rDay&&sortKey==="date"?{}:null,nDay=0,pd=null;
  if(DAY)s.forEach(function(r){var o=DAY[r.date];if(!o){o=DAY[r.date]={n:0,t:0,a:0,b:0,l:0};nDay++;}o.n++;o.t+=r.total;if(r.t==="土地")o.l++;else if(r.k==="b")o.b++;else o.a++;});
  var body=s.slice(0,shown).map(function(r){
    var hd="";if(DAY&&r.date!==pd){pd=r.date;var o=DAY[pd],pt=[];if(o.a)pt.push("成屋 "+o.a);if(o.b)pt.push("預售 "+o.b);if(o.l)pt.push("土地 "+o.l);hd="<tr class='dayh'><td class='dh' colspan='12'>"+dayLabel(pd)+"<small>"+o.n+" 筆・總價合計 "+wan(o.t)+" 萬"+(pt.length>1?"・"+pt.join("、"):pt.length?"・都是"+pt[0].split(" ")[0]:"")+"</small></td></tr>";}
    var marks=nwPill(r)+firstPill(r)+''')
rep('''    return "<tr><td>"+roc(r.date)+"</td><td"+(oneD?" class='dd'":"")+">"''',
    '''    return hd+"<tr><td>"+roc(r.date)+"</td><td"+(oneD?" class='dd'":"")+">"''')
rep('''  rSortSync();
}
function flShort(f){''',
    '''  rSortSync();
  var rv=$("rView");if(rv){[].forEach.call(rv.querySelectorAll("button"),function(b){b.className=(+b.getAttribute("data-rv")===rDay)?"on":"";});
    $("rDayInfo").textContent=!rDay?"":DAY?(nDay?"共 "+nDay.toLocaleString()+" 天有成交，平均每天 "+(s.length/nDay).toFixed(1)+" 筆":""):"(要依交易日排序才會分日)";}
}
function flShort(f){''')

# 7 事件
rep('''  $("rSortD").addEventListener("click",function(){sortDir=-sortDir;renderRows();});''',
    '''  $("rSortD").addEventListener("click",function(){sortDir=-sortDir;renderRows();});
  if($("rView"))$("rView").addEventListener("click",function(e){var b=e.target.closest("button[data-rv]");if(!b)return;rDay=+b.getAttribute("data-rv");try{localStorage.setItem("lvrRDay",String(rDay));}catch(e2){}if(rDay&&sortKey!=="date"){sortKey="date";sortDir=-1;}renderRows();});''')

# 8 頁尾說明
rep('    <li>用基地地號對建案名:',
    '    <li>每 10 天資料:內政部每月 1、11、21 日發布一期。行情板在每季更新之間，會先把這些還沒進每季檔的成交接進來，明細標「新」。成屋是登記後 11~20 天公開、預售是成交後 41~50 天公開，所以看不到最近兩三週的成交，最近 1~2 個月的筆數也還不完整。這批資料是發布當時的內容，之後的更正與解約要等每季更新。成交明細的「每日成交」檢視依交易日分組，列出每天的筆數與總價合計。</li>\n    <li>用基地地號對建案名:')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', N[0], dst)
