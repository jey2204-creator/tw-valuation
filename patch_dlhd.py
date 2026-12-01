#!/usr/bin/env python3
"""2026-12-01 掃描頁：小卡不再顯示「延」標，改在統計列寫一次「⏳ 延遲約20分」

用法：python3 patch_dlhd.py        → 讀 scan.html，輸出 beta_scan_dl.html
      python3 patch_dlhd.py prod   → 直接改 scan.html（已套用過會因 assert 中止）

起因：世杰 12/1 12:32 貼週轉率前50截圖，第一行「延」標把股名擠成「定穎…」「萬…」「宣…」；
     12:36 「延」消失後股名就完整。12:38 選「① 標頭寫一次報價延遲，小卡上不放」。
做法：liveTag() 遇到 Yahoo 延遲報價回傳空字串；統計列「最新 12/1」後面加
     「⏳ 延遲約20分」（整份都是延遲）或「⏳ N 檔延遲約20分」（部分）。「未」「○」小標照舊。
"""
import sys
PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
SRC = 'scan.html'
OUT = 'scan.html' if PROD else 'beta_scan_dl.html'
VER = 'v1201a'
s = open(SRC, encoding='utf-8').read()
assert 'dlZ(' not in s, '已套用過'

def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:80])
    s = s.replace(old, new)

rep("""if(lb&&lb.live)return lb.live==='yahoo'?`<span class="lv dl" title="Yahoo 延遲約 20 分 ${esc((lb.lt||'').slice(0,5))}">延</span>`:'';   // 2026-11-13 即時不標""",
    """if(lb&&lb.live)return '';   // 2026-11-13 即時不標；2026-12-01 Yahoo 延遲也不標（改在統計列寫一次 dlZ，避免擠掉股名）""")
rep("function render(){ovPaint();",
    """// 2026-12-01：延遲報價改在統計列標一次（小卡不再放「延」）
function dlZ(){const n=ROWS.filter(r=>{const lb=r.bars[r.bars.length-1];return lb&&lb.live==='yahoo'}).length;if(!n)return '';
  return `・<span style="color:var(--warm)" title="這些小卡今天的 K 棒來自 Yahoo，延遲約 20 分 (證交所來源暫時拿不到)">⏳ ${n===ROWS.length?'':`<b>${n}</b> 檔`}延遲約20分</span>`}
function render(){ovPaint();""")
rep("檔${missTxt}・最新 ${md(DK)}", "檔${missTxt}・最新 ${md(DK)}${dlZ()}")
rep("小卡右上小標只標例外：<b>延</b>＝Yahoo 延遲約 20 分、<b>未</b>",
    "統計列 <b>⏳ 延遲約20分</b>＝今天 K 棒來自 Yahoo、延遲約 20 分 (前面有檔數＝只有部分小卡延遲)；小卡右上小標只標例外：<b>未</b>")
import re
old = re.findall(r'<span style="opacity:\.5">v\d{4}[a-z]</span>', s)
assert len(old) == 1, old
s = s.replace(old[0], f'<span style="opacity:.5">{VER}</span>')
open(OUT, 'w', encoding='utf-8').write(s)
print('wrote', OUT)
