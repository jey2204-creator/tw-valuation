#!/usr/bin/env python3
"""首頁頂列最前面加「主題↓」跳轉鈕：點一下直接捲到「產業主題」表（2026-12-02）
自選在動能模式每檔 6 行，要滑過整個自選區才到主題表。
用法：python3 patch_goth.py index.html beta_goth.html   （搬正式版：python3 patch_goth.py prod）"""
import sys
src, dst = ('index.html', 'index.html') if sys.argv[1] == 'prod' else (sys.argv[1], sys.argv[2])
s = open(src, encoding='utf-8').read()
def rep(o, n):
    global s
    assert s.count(o) == 1, (s.count(o), o[:80]); s = s.replace(o, n)
rep('<span class="hnav"><a class="ghost" href="flash.html">快訊</a>',
    '<span class="hnav"><button type="button" class="ghost goth" id="goTh" aria-label="跳到產業主題">主題↓</button><a class="ghost" href="flash.html">快訊</a>')
rep('<h2 class="sec"><span>產業主題 <small>', '<h2 class="sec" id="thSec"><span>產業主題 <small>')
rep('#home .hnav{gap:3px}#home .hnav .ghost{font-size:12px;padding:2px 7px}',
    '#home .hnav{gap:3px}#home .hnav .ghost{font-size:12px;padding:2px 7px}\n'
    '.hnav .goth{font-family:inherit;line-height:inherit;cursor:pointer;background:var(--accent);color:#fff;border-color:var(--accent);font-weight:700;-webkit-appearance:none;appearance:none;white-space:nowrap}\n'
    '#thSec{scroll-margin-top:calc(env(safe-area-inset-top,0px) + 6px)}')
# 自選/主題表還在載入時高度會變 → 點完 4 秒內版面一變就重新對齊，手指一碰就停
rep("addEventListener('hashchange',route);",
    "addEventListener('hashchange',route);\n"
    "(()=>{const b=document.getElementById('goTh'),t=document.getElementById('thSec');if(!b||!t)return;let ro=null,tm=0;\n"
    " const stop=()=>{if(ro){ro.disconnect();ro=null}clearTimeout(tm)};\n"
    " b.addEventListener('click',()=>{stop();const go=()=>t.scrollIntoView({block:'start'});go();\n"
    "  if(window.ResizeObserver){ro=new ResizeObserver(go);ro.observe(document.getElementById('home'));tm=setTimeout(stop,4000)}});\n"
    " ['touchstart','wheel','keydown'].forEach(e=>addEventListener(e,stop,{passive:true}))})();")
rep('v1202a</span>', 'v1202b</span>')
if dst.startswith('beta') and s.count('<title>') == 1 and '[beta]' not in s:
    s = s.replace('<title>', '<title>[beta] ')
open(dst, 'w', encoding='utf-8').write(s); print('ok')
