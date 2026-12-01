#!/usr/bin/env python3
"""2026-12-01 23:03 📦 ETF 美國類加 00924 復華S&P500成長（世杰貼寶傑點兵「美股主要 ETF」前 5 名，只有 00924 不在名單 → 選 ① 加進美國類當保留檔）。
名單在 fetch_rank.py ETF_THEME（00757 後面）；這支只改首頁的主題說明、頁尾名單說明，並在選「美國」類時多一句 00924 跟 00646/00662 重疊的提醒。
掃描頁膠囊是資料驅動，不用改。
用法：python3 patch_etfgrw.py       → beta_etfu.html
      python3 patch_etfgrw.py prod  → index.html
頁尾版本用正規式換成 v1201g。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
R = [("＋00713、00940、00892＋全球 009826＋跨國產業 009828'", "＋00713、00940、00892、00924＋全球 009826＋跨國產業 009828'"),
     ("名單＝各類規模前 5 大＋00713、00940、00892 (", "名單＝各類規模前 5 大＋00713、00940、00892、00924 ("),
     ("跨國產業類 12/1 加入 009828；名單固定)", "跨國產業類 12/1 加入 009828、美國類 12/1 加入 00924；名單固定)"),
     ("${ETC==='國外'||ETC==='美國'||ETC==='全球'?",
      "${ETC==='美國'?'<br>🇺🇸 <b>00924 是 S&P500「成長股」</b>：12/1 加進來當保留檔 (規模約 137 億，不在美國類規模前 5)；前五大持股跟 00646 (S&P500)、00662 (NASDAQ) 高度重疊，主要用來看<b>成長股比大盤強或弱</b> (00924 減 00646 的漲跌差)；近 12 個月沒有配息紀錄，週欄下方顯示「不配息」。00712 是美國不動產 (REITs)，不是股票型。':''}${ETC==='國外'||ETC==='美國'||ETC==='全球'?")]
src = 'index.html'
s = open(src, encoding='utf-8').read()
for a, b in R:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
s, nv = re.subn(r'<span style="opacity:\.5">v1[12]\d\d[a-z]</span>', '<span style="opacity:.5">v1201g</span>', s)
assert nv == 1, nv
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_etfu.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
