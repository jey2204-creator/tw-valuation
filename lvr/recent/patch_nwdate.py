#!/usr/bin/env python3
"""「新」標籤從標記欄移到交易日旁邊(2026-12-30，12 個台灣板通用;要先套 patch_recent.py、patch_baddate.py)。
原因:電腦版標記欄多一顆「新」之後，後面的標籤(N 次、含增建、只有建物…)被擠出右邊界。
同一支也把標記欄改成可以換行(只移「新」量測後不夠:表格本來就比畫面寬 20～160px)。
用法:python3 patch_nwdate.py <舊 index.html> <新 index.html>"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit('對不到(%d 次，應該 %d 次):%s' % (c, n, a[:70]))
    s = s.replace(a, b)
if 'nwPill(r)+"</td><td"' in s:
    sys.exit('這個檔已經套過了')
rep('.pill.nw{color:#fff;background:var(--chart);border-color:var(--chart)}',
    '.pill.nw{color:#fff;background:var(--chart);border-color:var(--chart);margin-left:4px;padding:0 5px;font-size:11px;vertical-align:1px}')
rep('var marks=bdPill(r)+nwPill(r)+firstPill(r)+', 'var marks=bdPill(r)+firstPill(r)+')
rep('''    return hd+"<tr><td>"+roc(r.date)+"</td><td"+(oneD?" class='dd'":"")+">"''',
    '''    return hd+"<tr><td style='white-space:nowrap'>"+roc(r.date)+nwPill(r)+"</td><td"+(oneD?" class='dd'":"")+">"''')
# 標記欄可以換行:標籤放不下時折到下一行，不再把表格撐到比畫面寬
rep('.rsort{display:none}', "#rows td.mk{white-space:normal;min-width:66px}\n#rows td.mk .pill{margin-bottom:2px}\n.rsort{display:none}")
# 電腦版也縮小欄位間距、樓層用短寫法(11/11樓);要放在 #rows .fsm{display:none} 後面才蓋得過去
rep('#rows .fsm{display:none}', '#rows .fsm{display:none}\n@media (min-width:641px){#rows td,#rows th{padding-left:4px;padding-right:4px}#rows .flg{display:none}#rows .fsm{display:inline}#rows td:nth-child(11){white-space:normal;min-width:60px;max-width:120px}}')
rep('''<td>"+marks''', '''<td class='mk'>"+marks''')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
