#!/usr/bin/env python3
"""2026-12-01 23:20 📦 ETF 殖利率加「⚠️」單次配息標記（世杰：00830 殖 13% 是 1 次 9 元大額配息，不能當穩定殖利率 → 出 beta）。
資料：fetch_rank.py build_etf 的 etf.json `yw`＝{代號:[類型, 日期, 金額, 占近 12 月合計%]}；
  'y'＝近 12 月只配 1 次且殖利率 ≥ 8%（年配大額，例 00830、00949、00951）；'x'＝殖利率 ≥ 8%、配 2 次以上、最大一次 ≥ 第二大那次 2 倍（12/1 沒有符合的；00735 4.6% 不標）。
畫面：週欄下方「殖13%⚠️」改橘色（取整數，避免欄位變寬）、點住看說明；說明列多一句列出本頁被標的；頁尾說明加規則。
用法：python3 patch_etfyw.py       → beta_etfy.html
      python3 patch_etfyw.py prod  → index.html
頁尾版本用正規式換成 v1201h。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
R = [("const y=etfPx(c,8),n=etfPx(c,9);return y==null?'':y>0?`<span class=\"sub\" style=\"color:var(--fg)\" title=\"近 12 月配息 ${n} 次合計 ÷ 最新收盤\">殖${fmt(y,1)}%</span>`",
      "const y=etfPx(c,8),n=etfPx(c,9),w=ETFJ.yw&&ETFJ.yw[c];return y==null?'':y>0?(w?`<span class=\"sub\" style=\"color:var(--warm)\" title=\"${w[0]==='y'?'近 12 月只配 1 次 (年配)':'單次大額配息'}：${+w[1].slice(4,6)}/${+w[1].slice(6)} 配 ${w[2]} 元，占近 12 月合計 ${w[3]}%；多半是前一年大漲的資本利得配出來的，明年不一定配得出一樣多\">殖${fmt(y,0)}%<span style=\"font-size:.8em\">⚠️</span></span>`:`<span class=\"sub\" style=\"color:var(--fg)\" title=\"近 12 月配息 ${n} 次合計 ÷ 最新收盤\">殖${fmt(y,1)}%</span>`)"),
     ("不代表明年配得出一樣多；", "不代表明年配得出一樣多；<b>「殖13%⚠️」橘色</b>＝殖利率靠單次大額配息撐起來：殖利率 ≥ 8% 且近 12 月只配 1 次 (年配)，或配 2 次以上但最大那次 ≥ 第二大那次 2 倍 (點住看日期、金額、占比；階梯式調高、月配不會被標)；"),
     ("${ETC==='槓桿'?'<br>⚡", "${(()=>{const W=ids.filter(c=>ETFJ.yw&&ETFJ.yw[c]);return W.length?'<br>⚠️ <b>殖利率靠單次大額配息</b>：'+W.map(c=>{const w=ETFJ.yw[c];return `${c} ${+w[1].slice(4,6)}/${+w[1].slice(6)} 配 ${w[2]} 元`}).join('、')+' (多半是前一年大漲的資本利得，明年不一定配得出一樣多，別當成穩定殖利率)':''})()}${ETC==='槓桿'?'<br>⚡")]
src = 'index.html'
s = open(src, encoding='utf-8').read()
for a, b in R:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
s, nv = re.subn(r'<span style="opacity:\.5">v1[12]\d\d[a-z]</span>', '<span style="opacity:.5">v1201h</span>', s)
assert nv == 1, nv
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_etfy.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
