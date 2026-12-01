#!/usr/bin/env python3
"""2026-12-01 11:38 📦 ETF 加「🧩 跨國產業」類＝009828 中信台日韓PCB（世杰：「我想看009828」→ 選 ① 新增跨國產業類出 beta）。
名單在 fetch_rank.py ETF_THEME（排在全球後、日本前）；這支只改首頁的類別圖示、跨國產業類提醒、說明文字。掃描頁膠囊是資料驅動，不用改。
用法：python3 patch_etfpcb.py       → beta_etfx.html
      python3 patch_etfpcb.py prod  → index.html
頁尾版本用正規式換成 v1201b。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
R = [("'全球':'🌍','日本'", "'全球':'🌍','跨國產業':'🧩','日本'"),
     ("${ETC==='國外'||ETC==='美國'||ETC==='全球'?",
      "${ETC==='跨國產業'?'<br>🧩 <b>009828 是台日韓 PCB 產業鏈 ETF</b>：追蹤 NYSE TIP 台日韓 PCB 指數，30 檔 PCB 板廠、CCL、載板、上游材料；<b>不配息</b> (累積型)，殖利率、除息欄「—」正常；<b>不做匯率避險</b>，漲跌也受日圓、韓元影響；2026/9/2 上市，內扣約 0.94%。台日韓大致同時段交易，日漲跌可以跟台股 PCB 主題對照；它跟 PCB 主題的台股成份股重疊度高。':''}${ETC==='國外'||ETC==='美國'||ETC==='全球'?"),
     ("＋00713、00940、00892＋全球 009826'", "＋00713、00940、00892＋全球 009826＋跨國產業 009828'"),
     ("債券→美國→全球→日本→韓國→中國)", "債券→美國→全球→跨國產業→日本→韓國→中國)"),
     ("全球類 12/1 加入 009826；名單固定)", "全球類 12/1 加入 009826、跨國產業類 12/1 加入 009828；名單固定)")]
src = 'index.html'
s = open(src, encoding='utf-8').read()
for a, b in R:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
s, nv = re.subn(r'<span style="opacity:\.5">v1[12]\d\d[a-z]</span>', '<span style="opacity:.5">v1201b</span>', s)
assert nv == 1, nv
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_etfx.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
