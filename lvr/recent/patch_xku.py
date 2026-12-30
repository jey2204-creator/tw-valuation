#!/usr/bin/env python3
"""成交明細:成屋門牌後面標出它在預售版銷控表的戶別(例:A8棟)，點了在銷控表上選那一格(2026-12-30，12 個台灣板通用;要先套 patch_pjgo.py)。
對照就是銷控表原本把成屋併進格子時用的那一份(同日同總價配對、門牌規則外推等)，這裡只是記下來顯示:XKU[成交編號]＝"樓層|戶別"。
只有畫面上正在顯示某個預售建案的銷控表、而且那筆成屋有被放進格子時才有標;欄位本身就是「門牌之N」的不標。
用法:python3 patch_xku.py <舊 index.html> <新 index.html>"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit('對不到(%d 次，應該 %d 次):%s' % (c, n, a[:70]))
    s = s.replace(a, b)
if 'XKU' in s:
    sys.exit('這個檔已經套過了')
rep('.rsort{display:none}', ".xku{display:inline-block;font-size:11px;line-height:16px;padding:0 6px;margin-left:4px;border-radius:99px;border:1px solid var(--chart);color:var(--chart);cursor:pointer;white-space:nowrap}\n.xku:hover{background:var(--chart);color:#fff}\n.rsort{display:none}")
rep('var PGSAVE=null;', '''var PGSAVE=null;
/* 門牌對戶別(2026-12-30):renderXkb 把成屋放進預售版銷控表的格子時記下 XKU[編號]＝"樓層|戶別"，明細用來標「A8棟」 */
var XKU={};
function xkuTag(r){var ck=r.k==="a"&&XKU[r.id];if(!ck)return "";var i=ck.indexOf("|"),c=ck.slice(i+1);if(/^門牌/.test(c))return "";return "<span class='xku' role='button' tabindex='0' data-xu='"+esc(ck)+"' title='推定:這個門牌是銷控表的 "+esc(c)+"、"+esc(ck.slice(0,i))+" 樓。點一下在銷控表上選這一格'>"+esc(c)+"</span>";}
function xkuGo(ck){var x=$("xkb");if(!x||x.hidden||!ck)return;var c=ck.slice(ck.indexOf("|")+1),b=xkbBldg(c);XKB.b=b||"*";XKB.sel=ck;renderXkb(true);
  var tds=x.querySelectorAll("td[data-xc]"),hit=null;for(var i=0;i<tds.length;i++)if(tds[i].getAttribute("data-xc")===ck){hit=tds[i];break;}
  if(!hit&&XKB.b!=="*"){XKB.b="*";renderXkb(true);tds=x.querySelectorAll("td[data-xc]");for(var j=0;j<tds.length;j++)if(tds[j].getAttribute("data-xc")===ck){hit=tds[j];break;}}
  x.scrollIntoView({block:"start"});if(hit){var g=hit.closest(".xgrid");if(g){var a=hit.getBoundingClientRect(),q=g.getBoundingClientRect();g.scrollLeft+=a.left-q.left-q.width/2+a.width/2;}}}''')
rep('function renderXkb(on){var el=$("xkb");if(!el)return;', 'function renderXkb(on){var el=$("xkb");if(!el)return;XKU={};')
rep('''(cells[f+"|"+c]=cells[f+"|"+c]||[]).push(r);flo[f]=1;XMn++;});''', '''(cells[f+"|"+c]=cells[f+"|"+c]||[]).push(r);flo[f]=1;XMn++;XKU[r.id]=f+"|"+c;});''')
rep('''+esc(r.short||hw(r.addr))+mapLink(r)+"</td><td>"+esc(r.type)+"</td><td class='num"+(r.age==null?"":" u-yr")''',
    '''+esc(r.short||hw(r.addr))+xkuTag(r)+mapLink(r)+"</td><td>"+esc(r.type)+"</td><td class='num"+(r.age==null?"":" u-yr")''')
rep('''  $("rows").addEventListener("click",function(e){var g=e.target.closest("[data-pg]");''',
    '''  $("rows").addEventListener("click",function(e){var u=e.target.closest("[data-xu]");if(u){xkuGo(u.getAttribute("data-xu"));return;}var g=e.target.closest("[data-pg]");''')
rep('''  $("rows").addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){var g=e.target.closest("[data-pg]");''',
    '''  $("rows").addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){var u=e.target.closest("[data-xu]");if(u){e.preventDefault();xkuGo(u.getAttribute("data-xu"));return;}var g=e.target.closest("[data-pg]");''')
# 明細比銷控表先畫:applyFilters 一開始清掉 XKU(避免上一個建案的標留著)，銷控表畫完如果有對照就把明細再畫一次
rep('function applyFilters(){', 'function applyFilters(){XKU={};')
rep('renderFpx(!!pk);renderXkb(!!pk);renderPjr();', 'renderFpx(!!pk);renderXkb(!!pk);renderPjr();if(Object.keys(XKU).length)renderRows();')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
