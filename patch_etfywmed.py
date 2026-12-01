#!/usr/bin/env python3
"""2026-12-01 23:29 📦 ETF 說明列「殖 X%」中位數排除被標 ⚠️ (etf.json yw) 的（世杰：把被標 ⚠️ 的排除後再算）。直接上正式版 index.html，頁尾 v1201i。（已跑過，不能再跑）"""
import re
R = [("const y=median(ids.map(i=>etfPx(i,8)).filter(v=>v>0));return y==null?'':`・殖 <strong>${fmt(y,1)}%</strong>`",
      "const W=ids.filter(c=>ETFJ.yw&&ETFJ.yw[c]).length,y=median(ids.filter(c=>!(ETFJ.yw&&ETFJ.yw[c])).map(i=>etfPx(i,8)).filter(v=>v>0));return y==null&&!W?'':`・殖 <strong>${y==null?'—':fmt(y,1)+'%'}</strong>${W?`<span style=\"font-size:.85em;color:var(--muted)\"> (不含⚠️ ${W} 檔)</span>`:''}`"),
     ("說明列的殖利率中位數不含不配息的)", "說明列的殖利率中位數不含不配息的、也不含被標 ⚠️ 的)")]
s = open('index.html', encoding='utf-8').read()
for a, b in R:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
s, nv = re.subn(r'<span style="opacity:\.5">v1[12]\d\d[a-z]</span>', '<span style="opacity:.5">v1201i</span>', s)
assert nv == 1, nv
open('index.html', 'w', encoding='utf-8').write(s)
print('ok index.html')
