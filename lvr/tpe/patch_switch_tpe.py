#!/usr/bin/env python3
"""其他行情板的切換鈕加「台北」（放在桃園右邊）。用法：python3 patch_switch_tpe.py <index.html>…（就地修改）
路徑含 /beta/ 的檔案，台北連結指向 tpe/beta/；其餘指向 tpe/。已經有台北連結的檔案會報錯（避免重複）。2026-12-15。"""
import sys, re
P = 'https://jey2204-creator.github.io/lvr-board/tpe/'
for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read()
    if '切換到台北行情板' in s:
        sys.exit(f'{f} 已經有台北連結')
    beta = '/beta/' in f.replace('\\', '/')
    link = f'<a href="{P + "beta/" if beta else P}" data-prod="{P}" data-beta="{P}beta/" title="切換到台北行情板">台北</a>'
    s2, n = re.subn(r'(title="切換到桃園行情板">桃園</a>|<span aria-current="page">桃園</span>)', lambda m: m.group(1) + link, s)
    if n != 1:
        sys.exit(f'{f} 桃園切換鈕應該剛好一個，實際 {n}')
    open(f, 'w', encoding='utf-8').write(s2)
    print('ok', f)
