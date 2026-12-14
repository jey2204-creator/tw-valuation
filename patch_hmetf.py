#!/usr/bin/env python3
"""12/3 主題加了美股 ETF 陣列 (themes.json 的 etf 欄位)，跟 📦 ETF 自動主題的旗標 etf:true 撞名，
有掛 ETF 的 11 個主題 (低軌衛星、記憶體、電力…) 被當成 ETF 主題：
  熱力圖不顯示、不抓即時報價、首頁主題表基本面變「—」、編輯主題頁標成固定名單。
2026/12/14 世杰貼熱力圖截圖問「低軌衛星為何不見？」→ 選「先出 beta」。
修法：只有 etf===true 才算 ETF 自動主題。

用法：python3 patch_hmetf.py        → beta_hmetf.html
      python3 patch_hmetf.py prod   → index.html (只能跑一次，錨點找不到會中止)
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

rep("THEMES.filter(t=>!isAuto(t.id)&&!t.favt&&!t.etf&&t.stocks", "THEMES.filter(t=>!isAuto(t.id)&&!t.favt&&t.etf!==true&&t.stocks", 2)  # 熱力圖格子＋即時報價名單
rep("function themeStat(t){if(t.etf)return etfStat(t);", "function themeStat(t){if(t.etf===true)return etfStat(t);")       # 首頁主題表
rep("t.etf?'・固定名單・每日更新報價'", "t.etf===true?'・固定名單・每日更新報價'")                                               # 編輯主題頁
rep('<span style="opacity:.5">v1204f</span>', '<span style="opacity:.5">v1214a</span>')
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_hmetf.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
