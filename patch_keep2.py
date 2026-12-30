#!/usr/bin/env python3
"""個股頁圖表捷徑 (營收、三率…) 點了之後也持續對齊 6 秒 (接 patch_keep.py)。
董監卡是捲到附近才抓資料，補完後會把剛跳到的那張卡往下推；這時按 ‹ › 還會把「董監」當成目前的卡。
2026/12/30 世杰說「補」→ 直接上正式版。用法：python3 patch_keep2.py (只能跑一次)
"""
import sys
s = open('index.html', encoding='utf-8').read()
old = "e.preventDefault();goSec(a.getAttribute('href').slice(1))});"
if s.count(old) != 1: sys.exit('錨點對不上')
s = s.replace(old, "e.preventDefault();pinSec(a.getAttribute('href').slice(1))});")
a = "function pinSec(sec){pinStop();goSec(sec);const t0=Date.now();\n  PINT=setInterval(()=>{const s=$(sec);if("
if s.count(a) != 1: sys.exit('錨點對不上 (pinSec)')
s = s.replace(a, "function pinSec(sec){pinStop();goSec(sec);const t0=Date.now();let ly=-1;\n  PINT=setInterval(()=>{if(scrollY!==ly){ly=scrollY;return}   // 還在滑動中 (平滑捲動動畫) 先不插手，停下來才檢查\n    const s=$(sec);if(")
open('index.html', 'w', encoding='utf-8').write(s); print('ok', len(s))
