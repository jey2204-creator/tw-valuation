#!/usr/bin/env python3
"""其他行情板(含全台總覽)的切換鈕加上某個多縣市板。通用版，2026-12-16。用法：python3 patch_switch.py <板代號> <index.html>…(就地修改)
放在 boards.json 裡 after 那個板的右邊。路徑含 /beta/ 的檔案連到 <dir>/beta/，其餘連到 <dir>/。已經有連結的檔案會報錯(避免重複)。"""
import json, os, re, sys
B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boards.json'), encoding='utf-8'))[sys.argv[1]]
P = 'https://jey2204-creator.github.io/lvr-board/%s/' % B['dir']
NAME, AFTER = B['name'], B['after']
for f in sys.argv[2:]:
    s = open(f, encoding='utf-8').read()
    if '切換到%s行情板' % NAME in s:
        sys.exit(f'{f} 已經有{NAME}連結')
    beta = '/beta/' in f.replace('\\', '/')
    link = f'<a href="{P + "beta/" if beta else P}" data-prod="{P}" data-beta="{P}beta/" title="切換到{NAME}行情板">{NAME}</a>'
    s2, n = re.subn(r'(title="切換到%s行情板">%s</a>|<span aria-current="page">%s</span>)' % (AFTER, AFTER, AFTER), lambda m: m.group(1) + link, s)
    if n != 1:
        sys.exit(f'{f} {AFTER}切換鈕應該剛好一個，實際 {n}')
    open(f, 'w', encoding='utf-8').write(s2)
    print('ok', f)
