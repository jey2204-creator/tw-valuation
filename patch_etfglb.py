#!/usr/bin/env python3
"""2026-12-01 10:25 📦 ETF 加「🌍 全球」類＝009826 貝萊德世界股票（世杰：「我想看009826」→ 選 ① 新增全球類出 beta）。
名單在 fetch_rank.py ETF_THEME（排在美國後、日本前）；這支只改首頁的類別圖示、全球類提醒、說明文字。掃描頁膠囊是資料驅動，不用改。
用法：python3 patch_etfglb.py       → beta_etfg.html
      python3 patch_etfglb.py prod  → index.html
頁尾版本用正規式換成 v1201a。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
R = [("'美國':'🇺🇸','日本'", "'美國':'🇺🇸','全球':'🌍','日本'"),
     ("${ETC==='國外'||ETC==='美國'?", "${ETC==='全球'?'<br>🌍 <b>009826 是全球股票 ETF (台版 VT)</b>：追蹤標普 TIP 世界股票指數，約 40 國、大中小型股都有，美國約占 6 成；<b>不配息</b> (累積型)，殖利率、除息欄一直是「—」是正常的；2026/8/3 才上市。':''}${ETC==='國外'||ETC==='美國'||ETC==='全球'?"),
     ("債券、美國、日本、韓國、中國、主動式、槓桿)＋00713、00940、00892'", "債券、美國、日本、韓國、中國、主動式、槓桿)＋00713、00940、00892＋全球 009826'"),
     ("債券→美國→日本→韓國→中國)", "債券→美國→全球→日本→韓國→中國)"),
     ("(主動、槓桿兩類 11/22 加入，用 11/20 規模挑的，名單固定)", "(主動、槓桿兩類 11/22 加入，用 11/20 規模挑的；全球類 12/1 加入 009826；名單固定)")]
src = 'index.html'
s = open(src, encoding='utf-8').read()
for a, b in R:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
s, nv = re.subn(r'<span style="opacity:\.5">v1[12]\d\d[a-z]</span>', '<span style="opacity:.5">v1201a</span>', s)
assert nv == 1, nv
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_etfg.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
