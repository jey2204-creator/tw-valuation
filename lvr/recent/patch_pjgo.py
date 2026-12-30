#!/usr/bin/env python3
"""成交明細:點建案名直接跳到那個建案的銷控表(2026-12-30，12 個台灣板通用;要先套 patch_recent.py、patch_nwdate.py)。
- 預售的建案名、成屋對到的備查建案名都可以點(社區名不變)。點了＝資料類型切「全部」、關鍵字填建案名，畫面捲到銷控表。
- 畫不出銷控表時在原位置顯示一句說明。
- 按上方「只看…」的 ✕ 會回到點之前的資料類型、關鍵字、已展開的筆數與捲動位置;之後自己改過關鍵字就不還原。
用法:python3 patch_pjgo.py <舊 index.html> <新 index.html>"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit('對不到(%d 次，應該 %d 次):%s' % (c, n, a[:70]))
    s = s.replace(a, b)
if 'pjGo(' in s:
    sys.exit('這個檔已經套過了')
rep('.rsort{display:none}', "#xkb{scroll-margin-top:64px}\n.pjgo{cursor:pointer;text-decoration:underline dotted;text-underline-offset:3px}\n.pjgo:hover{color:var(--accent)}\n.rsort{display:none}")
rep('var rDay=0;try{rDay=localStorage.getItem("lvrRDay")==="1"?1:0;}catch(e){}',
    '''var rDay=0;try{rDay=localStorage.getItem("lvrRDay")==="1"?1:0;}catch(e){}
/* 點建案名跳銷控表(2026-12-30):PGSAVE 記住點之前的狀態，按 ✕ 時還原 */
var PGSAVE=null;
function pjGo(n){if(!n)return;if(!PGSAVE)PGSAVE={k:$("fKind").value,kw:$("fKw").value,ck:pickCk,si:pickSi,pj:pickPj,sh:shown,y:window.pageYOffset};
  pickPj=null;pickCk="";pickSi=-1;$("fKind").value="";$("fKw").value=n;applyFilters();
  var x=$("xkb");if(x){if(x.hidden){x.innerHTML="<p class='xnote'>「"+esc(n)+"」的成交筆數太少，畫不出銷控表(預售申報要 5 筆以上，或成屋 3 筆以上)。下面是這個建案的成交明細。</p>";x.hidden=false;}x.scrollIntoView({behavior:"smooth",block:"start"});}}''')
rep('''<td class='addr'>"+((r.proj||r.com)?"<b>"+esc(r.proj||r.com)+"</b> ":r.pjr?pjrTag(r):"")+esc(r.short||hw(r.addr))+mapLink(r)+"</td><td>"+esc(r.type)+"</td><td class='num"+(r.age==null?"":" u-yr")''',
    '''<td class='addr'>"+(r.proj?"<b class='pjgo' role='button' tabindex='0' data-pg='"+esc(r.proj)+"' title='點一下看這個建案的銷控表'>"+esc(r.proj)+"</b> ":r.com?"<b>"+esc(r.com)+"</b> ":r.pjr?pjrTag(r,1):"")+esc(r.short||hw(r.addr))+mapLink(r)+"</td><td>"+esc(r.type)+"</td><td class='num"+(r.age==null?"":" u-yr")''')
rep('''function pjrTag(r){var b=bldFind(r.c,r.pjd,r.pjr);return "<b title='成屋成交沒有建案名，''',
    '''function pjrTag(r,go){var b=bldFind(r.c,r.pjd,r.pjr);return "<b"+(go?" class='pjgo' role='button' tabindex='0' data-pg='"+esc(r.pjr)+"'":"")+" title='"+(go?"點一下看這個建案的銷控表。":"")+"成屋成交沒有建案名，''')
rep('''if(e.target.id==="pickClear"){$("fKw").value="";pickCk="";pickSi=-1;pickPj=null;applyFilters();}''',
    '''if(e.target.id==="pickClear"){var S=PGSAVE;PGSAVE=null;if(S){$("fKind").value=S.k;$("fKw").value=S.kw;pickCk=S.ck;pickSi=S.si;pickPj=S.pj;applyFilters();if(S.sh>shown){shown=S.sh;renderRows();}window.scrollTo(0,S.y);}else{$("fKw").value="";pickCk="";pickSi=-1;pickPj=null;applyFilters();}}''')
rep('''  $("rSortD").addEventListener("click",function(){sortDir=-sortDir;renderRows();});''',
    '''  $("rSortD").addEventListener("click",function(){sortDir=-sortDir;renderRows();});
  $("rows").addEventListener("click",function(e){var g=e.target.closest("[data-pg]");if(g)pjGo(g.getAttribute("data-pg"));});
  $("rows").addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){var g=e.target.closest("[data-pg]");if(g){e.preventDefault();pjGo(g.getAttribute("data-pg"));}}});
  $("fKw").addEventListener("input",function(){PGSAVE=null;});''')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
