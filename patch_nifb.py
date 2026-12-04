#!/usr/bin/env python3
"""只出個體財報的公司 (台灣高鐵 2633、星宇航空 2646…) 沒有「歸屬母公司淨利」科目 → 三率圖淨利率整條空白。
2026/12/04 世杰貼 #2633 三率截圖問「正常嗎」→ 選「照 ① 出 beta」：抓不到就改用稅後淨利 (沒有子公司時兩者相同)。

用法：python3 patch_nifb.py        → beta_nifb.html
      python3 patch_nifb.py prod   → index.html (只能跑一次，錨點找不到會中止)
"""
import sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
s = open('index.html', encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit(f'錨點出現 {c} 次 (預期 {n})：{old[:60]}')
    s = s.replace(old, new)

# 1) 個股頁即時查詢：季資料的淨利，逐季備援
rep("const q=[];Object.keys(qd).sort().forEach(d=>{const o=qd[d],rv_=o.Revenue,ni=o.EquityAttributableToOwnersOfParent;",
    "let nifb=0;const q=[];Object.keys(qd).sort().forEach(d=>{const o=qd[d],rv_=o.Revenue;let ni=o.EquityAttributableToOwnersOfParent;"
    "if(ni==null){ni=o.IncomeAfterTaxes!=null?o.IncomeAfterTaxes:o.NetIncome;if(ni!=null)nifb++}")
rep("np:buildNp(fs,q),last:{", "np:buildNp(fs,q),nifb:nifb||undefined,last:{")
rep("'live5_'", "'live6_'")

# 2) 三率卡頁尾
rep('<p class="foot">淨利率以歸屬母公司淨利計算</p>', '<p class="foot" id="fMar">淨利率以歸屬母公司淨利計算</p>')
rep("const pc=v=>v==null?'—':v+'%';$('tMar').innerHTML=",
    "const pc=v=>v==null?'—':v+'%';$('fMar').textContent=D.nifb?'本公司財報沒有「歸屬母公司淨利」科目 (只出個體財報)，淨利率改用稅後淨利計算':'淨利率以歸屬母公司淨利計算';$('tMar').innerHTML=")

# 3) 10年財報：NI 逐季備援
rep("  if(location.search.includes('dbg'))window.__y10dbgI=",
    "  let NIFB=0;Object.keys(NIT).forEach(d=>{if(NI[d]==null){NI[d]=NIT[d];NIFB++}});\n  if(location.search.includes('dbg'))window.__y10dbgI=")
rep("const k='y10v10_'+id,c=store.get(k);", "const k='y10v11_'+id,c=store.get(k);")
rep("||x.startsWith('y10v10_')).forEach", "||x.startsWith('y10v10_')||x.startsWith('y10v11_')).forEach")
rep("foot='淨利率以歸屬母公司淨利計算；毛利率長期穩定",
    "foot=(D&&D.nifb?'淨利率以稅後淨利計算 (本公司沒有「歸屬母公司淨利」科目)':'淨利率以歸屬母公司淨利計算')+'；毛利率長期穩定")

rep('<span style="opacity:.5">v1204e</span>', '<span style="opacity:.5">v1204f</span>')
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_nifb.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
