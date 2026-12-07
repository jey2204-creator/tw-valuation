#!/usr/bin/env python3
"""2026-12-07 掃描頁：美股置頂卡加 S&P500（保留道瓊）。
世杰 18:34 問「道瓊指數建議更換成 S&P500 嗎？」→ Claude 提 ① 道瓊換 S&P500（推薦）／② 加 S&P500 保留道瓊／③ 維持；18:35 選「② 出 beta」。
  順序：🇺🇸 那斯達克 → 費半 → S&P500 → 道瓊 → 📈 加權 → 櫃買 →（📦 ETF 本身）。資料＝idx.json 的 us.d.GSPC（fetch_idx.py 加 ^GSPC），
  盤中棒＝Worker yh_^gspc（同一次 commit 放行）。
用法：python3 patch_spx.py       → beta_scan_spx.html
      python3 patch_spx.py prod  → scan.html
只能對 v1207b 的 scan.html 跑一次；頁尾版本換成 v1207c。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
edits = [
    ("DJI:['道瓊指數',4,'美股','道瓊',1]}", "GSPC:['S&P500',4,'美股','標普',1],DJI:['道瓊指數',4,'美股','道瓊',1]}", 1),
    ("['IXIC','SOX','DJI'].forEach", "['IXIC','SOX','GSPC','DJI'].forEach", 1),
    ("<b>🇺🇸 那斯達克、費半、道瓊</b>", "<b>🇺🇸 那斯達克、費半、S&amp;P500、道瓊</b>", 1),
]
if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_spx.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1207b', 'v1207c', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
