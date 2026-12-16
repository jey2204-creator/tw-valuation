#!/usr/bin/env python3
"""各行情板的切換鈕加「全台」(放在最前面)。用法：python3 patch_switch_tw.py <index.html>…(就地修改)
路徑含 /beta/ 的檔案，連結指向 tw/beta/；其餘指向 tw/。已經有全台連結的檔案會報錯(避免重複)。2026-12-16。"""
import sys, re
P = 'https://jey2204-creator.github.io/lvr-board/tw/'
for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read()
    if '切換到全台總覽' in s:
        sys.exit(f'{f} 已經有全台連結')
    beta = '/beta/' in f.replace('\\', '/')
    link = f'<a href="{P + "beta/" if beta else P}" data-prod="{P}" data-beta="{P}beta/" title="切換到全台總覽">全台</a>'
    s2, n = re.subn(r'(<nav class="cityswitch"[^>]*>)', lambda m: m.group(1) + link, s)
    if n != 1:
        sys.exit(f'{f} 切換鈕應該剛好一個，實際 {n}')
    # 手機上 9 個按鈕一列放不下(原本 8 個時最後一個就被切到)，改成可以換行
    if s2.count('</head>') != 1:
        sys.exit(f'{f} 找不到唯一的 </head>')
    s2 = s2.replace('</head>', '<style>.cityswitch{flex-wrap:wrap;border-radius:16px}</style>\n</head>')
    open(f, 'w', encoding='utf-8').write(s2)
    print('ok', f)
