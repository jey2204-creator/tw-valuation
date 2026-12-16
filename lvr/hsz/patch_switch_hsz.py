#!/usr/bin/env python3
"""其他行情板(含全台總覽)的切換鈕加「竹竹苗」(放在新北右邊)。用法：python3 patch_switch_hsz.py <index.html>…(就地修改)
路徑含 /beta/ 的檔案，連結指向 hsz/beta/；其餘指向 hsz/。已經有竹竹苗連結的檔案會報錯(避免重複)。2026-12-16。"""
import sys, re
P = 'https://jey2204-creator.github.io/lvr-board/hsz/'
for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read()
    if '切換到竹竹苗行情板' in s:
        sys.exit(f'{f} 已經有竹竹苗連結')
    beta = '/beta/' in f.replace('\\', '/')
    link = f'<a href="{P + "beta/" if beta else P}" data-prod="{P}" data-beta="{P}beta/" title="切換到竹竹苗行情板">竹竹苗</a>'
    s2, n = re.subn(r'(title="切換到新北行情板">新北</a>|<span aria-current="page">新北</span>)', lambda m: m.group(1) + link, s)
    if n != 1:
        sys.exit(f'{f} 新北切換鈕應該剛好一個，實際 {n}')
    open(f, 'w', encoding='utf-8').write(s2)
    print('ok', f)
