#!/usr/bin/env python3
"""首頁「💰 成交排行」列加第四顆「券 ›」→ scan.html#srtop（2026-12-01）
用法：python3 patch_rkhub4.py index.html beta.html   （搬正式版：python3 patch_rkhub4.py prod）"""
import sys
src, dst = ('index.html', 'index.html') if sys.argv[1] == 'prod' else (sys.argv[1], sys.argv[2])
s = open(src, encoding='utf-8').read()
def rep(o, n):
    global s
    assert s.count(o) == 1, (s.count(o), o[:80]); s = s.replace(o, n)
rep('<a class="rkbt" href="scan.html#ttop" aria-label="週轉率前 50">轉</a></div>',
    '<a class="rkbt" href="scan.html#ttop" aria-label="週轉率前 50">轉</a><a class="rkbt" href="scan.html#srtop" aria-label="券資比前 50">券</a></div>')
rep('<span id="rkSub">值/量/週轉率前 50</span>', '<span id="rkSub">值/量/週轉率/券資比前 50</span>')
rep('.hub>.rkrow{padding:0 8px 0 0;gap:6px}', '.hub>.rkrow{padding:0 8px 0 0;gap:5px}')
rep('min-width:38px;height:28px', 'min-width:34px;height:28px')
rep('v1201c</span>', 'v1201d</span>')
if dst.startswith('beta') and s.count('<title>') == 1 and '[beta]' not in s:
    s = s.replace('<title>', '<title>[beta] ')
open(dst, 'w', encoding='utf-8').write(s); print('ok')
