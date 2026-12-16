#!/usr/bin/env python3
"""把切換鈕裡的某個板移到另一個板的左邊。用法：python3 move_switch.py <要移的板名> <放在誰的左邊> <index.html>…(就地修改)
例：python3 move_switch.py 彰投 桃園 beta/index.html(世杰 2026-12-16 要求彰投放在桃園左邊)。只動切換鈕那一段，其餘不變。"""
import re, sys
name, before = sys.argv[1], sys.argv[2]
el = lambda n: r'(?:<a [^>]*>%s</a>|<span aria-current="page">%s</span>)' % (re.escape(n), re.escape(n))
for f in sys.argv[3:]:
    s = open(f, encoding='utf-8').read()
    m = re.search(r'<nav class="cityswitch"[^>]*>.*?</nav>', s, flags=re.S)
    if not m:
        sys.exit(f'{f} 找不到切換鈕')
    nav = m.group(0)
    a = re.findall(el(name), nav); b = re.findall(el(before), nav)
    if len(a) != 1 or len(b) != 1:
        sys.exit(f'{f} {name} {len(a)} 個、{before} {len(b)} 個，應該各一個')
    nav2 = nav.replace(a[0], '', 1)
    nav2 = nav2.replace(b[0], a[0] + b[0], 1)
    open(f, 'w', encoding='utf-8').write(s[:m.start()] + nav2 + s[m.end():])
    print('ok', f, '|'.join(re.findall(r'>([^<>]+)</(?:a|span)>', nav2)))
