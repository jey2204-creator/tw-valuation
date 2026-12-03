#!/usr/bin/env python3
"""2026-12-03 21:33 📦 ETF 美國類加 009805 台新美國電力基建、009815 大華美國MAG7+（世杰 21:20「我想看009815」、21:31「我想看009805」→ 選 ① 放進美國類當保留檔，兩檔一起）。
名單在 fetch_rank.py ETF_THEME（00924 後面）；這支只改首頁的主題說明、頁尾名單說明，並在選「美國」類時多一句這兩檔的提醒。
掃描頁膠囊是資料驅動，不用改。
用法：python3 patch_etfus2.py       → beta_etfm.html
      python3 patch_etfus2.py prod  → index.html
頁尾版本用正規式換成 v1203b。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
R = [("＋00713、00940、00892、00924＋全球 009826＋跨國產業 009828'", "＋00713、00940、00892、00924、009805、009815＋全球 009826＋跨國產業 009828'"),
     ("名單＝各類規模前 5 大＋00713、00940、00892、00924 (", "名單＝各類規模前 5 大＋00713、00940、00892、00924、009805、009815 ("),
     ("美國類 12/1 加入 00924；名單固定)", "美國類 12/1 加入 00924、12/3 加入 009805、009815；名單固定)"),
     ("00712 是美國不動產 (REITs)，不是股票型。':''}",
      "00712 是美國不動產 (REITs)，不是股票型。<br>🇺🇸 <b>009805、009815 是 12/3 加進來的保留檔</b> (規模約 85 億、44 億，不在美國類規模前 5)：<b>009805 美國電力基建</b>追蹤 NYSE FactSet 美國電力基建息收指數，可以跟台股電力、重電主題對照；<b>009815 美國MAG7+</b> 以美股科技七巨頭為主、另含台積電 ADR 等，跟 00757 (FANG+)、00662 (NASDAQ) 重疊高，2026/1/26 才上櫃、還沒有年線。':''}")]
src = 'index.html'
s = open(src, encoding='utf-8').read()
for a, b in R:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
s, nv = re.subn(r'<span style="opacity:\.5">v1[12]\d\d[a-z]</span>', '<span style="opacity:.5">v1203b</span>', s)
assert nv == 1, nv
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_etfm.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
