#!/usr/bin/env python3
"""個股頁用 ‹ › 換股「停在同一張圖」：換股後上面的卡 (籌碼／大戶／董監) 資料晚一點才補進來、高度改變，會把目前這張卡往下推。
2026/12/30 世杰貼截圖：三率按下一檔，位置跑掉 (上面露出董監卡的下半截)。
改法：定位後 6 秒內持續盯著這張卡，位置被推走就再對齊一次；手指一碰畫面 (或滾輪、鍵盤) 就停止，不搶使用者的捲動。

用法：python3 patch_keep.py        → beta_keep.html
      python3 patch_keep.py prod   → index.html (只能跑一次，錨點找不到會中止)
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

rep("function pnGo(d){",
"""// 2026-12-30：定位後盯 6 秒，上面的卡補資料把它推走就再對齊；使用者一碰畫面就停
let PINT=null;
function pinStop(){if(PINT){clearInterval(PINT);PINT=null}}
function pinSec(sec){pinStop();goSec(sec);const t0=Date.now();
  PINT=setInterval(()=>{const s=$(sec);if(Date.now()-t0>6000||!s||!s.offsetParent||document.body.dataset.view!=='stock'){pinStop();return}
    const nb=document.querySelector('nav.chips'),want=nb.offsetHeight+6,at=s.getBoundingClientRect().top;
    const end=scrollY+innerHeight>=document.documentElement.scrollHeight-2;   // 已捲到最底、卡片還在下面 → 再捲也沒用
    if(at-want<-2||(at-want>2&&!end))goSec(sec)},120)}
['touchstart','wheel','mousedown','keydown'].forEach(ev=>addEventListener(ev,pinStop,{passive:true,capture:true}));
function pnGo(d){""")
rep("load(h).then(()=>{if(k)requestAnimationFrame(()=>goSec(k))})}else{setTimeout(()=>Object.values(charts).forEach(c=>c.resize()),0);k?goSec(k):scrollTo(0,0)}}",
    "pinStop();load(h).then(()=>{if(k)requestAnimationFrame(()=>pinSec(k))})}else{setTimeout(()=>Object.values(charts).forEach(c=>c.resize()),0);k?pinSec(k):scrollTo(0,0)}}")
rep("D=null;load(id).then(()=>{if(k)requestAnimationFrame(()=>goSec(k))})}", "D=null;load(id).then(()=>{if(k)requestAnimationFrame(()=>pinSec(k))})}")

if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_keep.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
