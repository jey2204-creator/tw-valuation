#!/usr/bin/env python3
# 成屋用基地地號對備查建案(pjres.js)的頁面修改 (2026-12-18)
# 用法:python3 patch_pjres.py <index.html> <輸出>
# 需要頁面已有 patch_pjland.py(pjland.js)、在售建案面板(patch_onsale.py 系列)。套過一次再套會報「已經套過」。
import sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
if 'pjres.js' in s:
    sys.exit('已經套過 patch_pjres.py')
n = [0]
def rep(a, b, cnt=1):
    global s
    c = s.count(a)
    if c != cnt:
        sys.exit('找不到預期的位置(應有 %d 處，實際 %d 處):%s' % (cnt, c, a[:70]))
    s = s.replace(a, b)
    n[0] += 1

# 1 載入對照檔
rep('<script src="pjland.js"></script>', '<script src="pjland.js"></script>\n<script src="pjres.js"></script>')

# 2 明細上方的建設公司區塊
rep('<h2>成交明細<span id="pick"></span></h2>', '<h2>成交明細<span id="pick"></span></h2>\n    <div id="pjrBox" class="pjr-box" hidden></div>')
rep('.tl-go{font-size:12.5px;margin:8px 0 0}', '.pjr-box{font-size:12.5px;margin:0 0 10px;padding:8px 10px;border:1px solid var(--line,#ddd);border-radius:8px}.pjr-box .pjr-i{margin:6px 0 0;padding-top:6px;border-top:1px dashed var(--line,#ddd)}.pjr-box .pjr-i:first-of-type{border-top:0;padding-top:0}.pjr-box .tl-bld{margin:2px 0 0}.pjr-co{font-weight:400;margin-left:2px}\n.tl-go{font-size:12.5px;margin:8px 0 0}')

# 3 prep:成屋補上備查建案名、建設公司，放進搜尋字串
rep('r.rk="";r.bk="";\n  if(r.t==="土地"||a.indexOf("號")<0||a.indexOf("地號")>=0)return;',
    'r.rk="";r.bk="";\n'
    '  /* 成屋用基地地號對到的預售備查建案(pjres.js):補建案名、建設公司、統編、代表人到搜尋字串 */\n'
    '  var pq=r.k==="a"?pjrOf(r):null;if(pq){r.pjr=pq[2];r.pjd=pq[1];var pb=bldFind(r.c,pq[1],pq[2]);r.s+=" "+pq[2]+(pb?" "+pb.co+bldRegAll(pb.co).map(function(g){return " "+g.id+" "+g.rep;}).join("")+bldLst(pb.co).map(function(t){return " 上市櫃 "+t.mk+" "+t.code+" "+t.ab+(t.con?"":" 跨業");}).join(""):"");}\n'
    '  if(r.t==="土地"||a.indexOf("號")<0||a.indexOf("地號")>=0)return;')

# 4 函式
FN = r'''/* 成屋 → 預售備查建案(pjres.js，2026-12-18):先建後售的建案在成交資料裡沒有建案名，用成交的土地地號對備查的基地地號(同地段、同母號、完工日在建照之後)。
   PJRES={asof,n,p:[[縣市,鄉鎮市區,備查建案名,正規化名,對到幾戶,備查戶數],...],r:{成交編號:p 的索引}} */
function pjrOf(r){var J=window.PJRES;if(!J||!J.r)return null;var i=J.r[r.id];return i==null?null:J.p[i];}
var PJRX=null;
function pjrCnt(c,d,nk){var J=window.PJRES;if(!J||!J.p)return 0;if(!PJRX){PJRX={};J.p.forEach(function(p){PJRX[p[0]+"|"+(p[0]==="嘉義市"?"":p[1])+"|"+p[3]]=p[4];});}return PJRX[c+"|"+(c==="嘉義市"?"":d)+"|"+nk]||0;}
function pjrTag(r){var b=bldFind(r.c,r.pjd,r.pjr);return "<b title='成屋成交沒有建案名，這是用基地地號對到的預售備查建案(推定)'>"+esc(r.pjr)+"</b>"+(b?"<span class='spec pjr-co'>〔"+esc(b.sh)+"〕</span>":"")+" ";}
function coKind(kw){var k=hw(kw);return DATA.some(function(r){return r.k==="b"&&r.s.indexOf(k)>=0;})?"b":"";}
function renderPjr(){var el=$("pjrBox");if(!el)return;var g={},L=[];
  if(window.PJRES&&($("fKw").value.trim()||pickPj||pickCk||pickSi>=0))VIEW.forEach(function(r){if(!r.pjr)return;var k=r.c+"|"+r.pjd+"|"+r.pjr,x=g[k];if(!x){x=g[k]={c:r.c,d:r.pjd,n:r.pjr,rows:0,dr:{},u:[],last:0};L.push(x);}x.rows++;x.dr[hw(r.addr)]=1;if(r.unit>0&&!r.sp)x.u.push(r.unit);if(r.date>x.last)x.last=r.date;});
  if(!L.length){el.hidden=true;el.innerHTML="";return;}
  L.sort(function(a,b){return b.last-a.last;});var MAX=6;
  el.hidden=false;el.innerHTML="<span class='spec'>🏠 下面的成屋成交有 "+L.length+" 個建案是用基地地號對到預售備查資料的(成屋成交本來沒有建案名，這是推定)。</span>"+
    L.slice(0,MAX).map(function(x){var p=pjrOf({id:null})||null,hh=0,J=window.PJRES;J.p.some(function(q){if(q[0]===x.c&&q[1]===x.d&&q[2]===x.n){hh=q[5];p=q;return true;}return false;});
      var bl=bldLine(x.c,x.d,x.n);
      return "<div class='pjr-i'><b>"+esc(x.n)+"</b>("+esc(x.d)+")|目前條件下成屋成交 <b>"+x.rows+"</b> 筆、"+Object.keys(x.dr).length+" 個門牌"+(p?"|全部資料對到 <b>"+p[4]+"</b> 戶"+(hh?"/備查 "+hh+" 戶":""):"")+(x.u.length?"|單價中位數 <b>"+wan(median(x.u),1)+"</b> 萬/坪":"")+"|最近 "+rocYm(Math.floor(x.last/100))+" <button type='button' data-pk='"+esc(x.n)+"'>只看這個建案</button>"+(bl?"<p class='tl-bld'>"+bl+"</p>":"")+"</div>";}).join("")+
    (L.length>MAX?"<p class='spec' style='margin:6px 0 0'>另有 "+(L.length-MAX)+" 個建案沒有列出，把條件縮小就看得到。</p>":"");
  if(!el._b){el._b=1;el.addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;var ds=b.dataset;
    if(ds.cp){var cb=b,ok=function(){cb.textContent="已複製";setTimeout(function(){cb.textContent="複製";},1500);};try{navigator.clipboard.writeText(ds.cp).then(ok,function(){});}catch(e2){}}
    else if(ds.co||ds.pk){pickPj=null;pickCk="";pickSi=-1;$("fDist").value="";$("fKind").value="";$("fKw").value=ds.co||ds.pk;applyFilters();}});}
}
function bldNorm(s){'''
rep('function bldNorm(s){', FN)

# 5 明細表、門牌估價的相近成交表:成屋顯示對到的建案名與建設公司(兩處)
rep('((r.proj||r.com)?"<b>"+esc(r.proj||r.com)+"</b> ":"")+esc(r.short||hw(r.addr))+mapLink(r)',
    '((r.proj||r.com)?"<b>"+esc(r.proj||r.com)+"</b> ":r.pjr?pjrTag(r):"")+esc(r.short||hw(r.addr))+mapLink(r)', 2)

# 6 applyFilters 結尾畫區塊
rep('renderFpx(!!pk);renderXkb(!!pk);', 'renderFpx(!!pk);renderXkb(!!pk);renderPjr();')

# 7 「同公司建案」「同代表人建案」:這家公司沒有預售成交時改看全部(成屋)
rep('$("fDist").value="";$("fKind").value="b";$("fKw").value=ds.co;applyFilters();',
    '$("fDist").value="";$("fKw").value=ds.co;$("fKind").value=coKind(ds.co);applyFilters();')

# 8 在售建案:🆕(沒有預售成交)的建案如果有成屋成交，算進去化
rep('var hh=/^\\d+$/.test(e[3])?+e[3]:0;cnt.n++;', 'var hh=/^\\d+$/.test(e[3])?+e[3]:0,rs=pjrCnt(c,e[0],nk);cnt.n++;')
rep('hh:hh,rem:hh||-1,rate:hh?0:9,nod:1});', 'hh:hh,rem:hh?Math.max(0,hh-rs):-1,rate:hh?Math.min(1,rs/hh):9,nod:1,rs:rs});')
rep('(r.nod?(r.hh?"<span class=\'stk\'>0%</span>":"<span class=\'stk na\'>—</span>"):pjCell(o))',
    '(r.nod?(r.hh?"<span class=\'stk\'>"+Math.round(Math.min(1,(r.rs||0)/r.hh)*100)+"%</span>":"<span class=\'stk na\'>—</span>"):pjCell(o))')
rep('"<span class=\'spec on-h\'> 未見成交</span>")',
    '(r.rs?"<span class=\'spec on-h\' title=\'沒有預售成交，但用基地地號對到成屋成交(先建後售或交屋後才登錄)\'> 成屋已登錄 "+r.rs+" 戶</span>":"<span class=\'spec on-h\'> 未見成交</span>"))')
rep('o&&!o.bad?o.sold:(r.nod&&r.hh?0:"")', 'o&&!o.bad?o.sold:(r.nod&&r.hh?(r.rs||0):"")')
rep('r.nod?(r.hh?"0%":""):pjPct(o)', 'r.nod?(r.hh?Math.round(Math.min(1,(r.rs||0)/r.hh)*100)+"%":""):pjPct(o)')
rep('先建後售的新成屋沒有建案名，不在這張表。',
    '🆕 的建案如果用基地地號對得到成屋成交(先建後售)，狀態會寫「成屋已登錄 N 戶」並算進剩餘與去化;沒有申報過預售備查的新成屋仍然不在這張表。')
rep('var key=DATA.length+"|"+(DATA[0]?DATA[0].id:"")+"|"+(window.BUILDERS?window.BUILDERS.asof||1:0);if(ONI&&ONK===key)return ONI;',
    'var key=DATA.length+"|"+(DATA[0]?DATA[0].id:"")+"|"+(window.BUILDERS?window.BUILDERS.asof||1:0)+"|"+(window.PJRES?window.PJRES.asof||1:0);if(ONI&&ONK===key)return ONI;')

# 9 說明
rep('    <li>「同社區」是推定結果:',
    '    <li>成屋對建案名(先建後售):很多透天建案蓋好才賣，成交登錄在成屋、沒有建案名，以前打建設公司名查不到。現在用成屋成交的土地地號去對預售備查的基地地號(同地段、同母號，而且完工日在建照核發之後 6 年內)，對得到的成屋成交會在門牌前面顯示建案名與〔建設公司〕，關鍵字也可以直接打建案名、建設公司、統編或代表人。這是推定:同一塊地分期備查、對到的戶數超過備查戶數的都不對;沒有申報過預售備查的建案對不到。</li>\n    <li>「同社區」是推定結果:')

open(out, 'w', encoding='utf-8').write(s)
print('ok，改了 %d 處' % n[0])
