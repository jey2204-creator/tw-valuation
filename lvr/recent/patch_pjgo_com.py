#!/usr/bin/env python3
"""成交明細:社區名(例:經國新城R)也可以點，跳到那個社區的銷控表並切到那一區(2026-12-30，12 個台灣板通用;要先套 patch_pjgo.py)。
關鍵字用去掉分區代號的社區名(經國新城R → 經國新城)，銷控表出來後自動按那一區的分區鈕。目前只有嘉義・雲林板有社區名。
用法:python3 patch_pjgo_com.py <舊 index.html> <新 index.html>"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit('對不到(%d 次，應該 %d 次):%s' % (c, n, a[:70]))
    s = s.replace(a, b)
if 'data-pz' in s:
    sys.exit('這個檔已經套過了')
rep(''':r.com?"<b>"+esc(r.com)+"</b> ":r.pjr?pjrTag(r,1):"")''',
    ''':r.com?"<b class='pjgo' role='button' tabindex='0' data-pg='"+esc(r.com.replace(/(未\\d*|[A-Z][A-Z0-9]*)$/,"")||r.com)+"' data-pz='"+esc(r.com)+"' title='點一下看這個社區的銷控表'>"+esc(r.com)+"</b> ":r.pjr?pjrTag(r,1):"")''')
rep('function pjGo(n){if(!n)return;', 'function pjGo(n,z){if(!n)return;if(z)XKA.v="g";')
rep('''x.hidden=false;}x.scrollIntoView({behavior:"smooth",block:"start"});}}''',
    '''x.hidden=false;}if(z){var bs=x.querySelectorAll("button[data-xaz]");for(var i=0;i<bs.length;i++)if(bs[i].getAttribute("data-xaz")===z){bs[i].click();break;}}x.scrollIntoView({behavior:"smooth",block:"start"});}}''')
rep('pjGo(g.getAttribute("data-pg"))', 'pjGo(g.getAttribute("data-pg"),g.getAttribute("data-pz")||"")', 2)
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
