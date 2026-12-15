#!/usr/bin/env python3
"""切換鈕的「台南」移到「高雄」右邊(2026-12-15 世杰要求)。用法:python3 move_switch_tnn.py <index.html>…(就地修改)。
已經在高雄右邊的檔案不動。"""
import sys, re
T = r'(?:<a href="[^"]*"(?: data-prod="[^"]*")? data-beta="[^"]*" title="切換到台南行情板">台南</a>|<span aria-current="page">台南</span>)'
K = r'(?:<a href="[^"]*"(?: data-prod="[^"]*")? data-beta="[^"]*" title="切換到高雄行情板">高雄</a>|<span aria-current="page">高雄</span>)'
for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read()
    nav = re.search(r'<nav class="cityswitch".*?</nav>', s, re.S)
    if not nav: sys.exit(f'{f} 找不到切換鈕')
    n = nav.group(0)
    t = re.findall(T, n); k = re.findall(K, n)
    if len(t) != 1 or len(k) != 1: sys.exit(f'{f} 台南 {len(t)} 個、高雄 {len(k)} 個，應各一個')
    if k[0] + t[0] in n:
        print('already', f); continue
    n2 = n.replace(t[0], '', 1).replace(k[0], k[0] + t[0], 1)
    s = s.replace(n, n2, 1)
    open(f, 'w', encoding='utf-8').write(s)
    print('ok', f)
