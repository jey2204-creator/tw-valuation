#!/usr/bin/env python3
"""首頁「⭐ 自選」區塊可收合：點標題收起/展開，狀態記在手機 (store favFold)，預設展開（2026-12-02）
收起時只留標題列（顯示「▸ N檔」），估值/動能切換鈕與更新提示照留。
用法：python3 patch_fold.py index.html beta_fold.html   （搬正式版：python3 patch_fold.py prod）"""
import sys
src, dst = ('index.html', 'index.html') if sys.argv[1] == 'prod' else (sys.argv[1], sys.argv[2])
s = open(src, encoding='utf-8').read()
def rep(o, n):
    global s
    assert s.count(o) == 1, (s.count(o), o[:80]); s = s.replace(o, n)
rep('<h2 class="sec"><span>⭐ 自選 <small class="asof" id="favAsof"></small>',
    '<h2 class="sec"><span><button type="button" class="ffold" id="favFold" aria-expanded="true" aria-controls="favBox">⭐ 自選<i id="favFoldI">▾</i></button> <small class="asof" id="favAsof"></small>')
rep('#thSec{scroll-margin-top:',
    '.ffold{-webkit-appearance:none;appearance:none;border:0;background:none;margin:0;padding:5px 4px 5px 0;font:inherit;color:inherit;letter-spacing:inherit;cursor:pointer;white-space:nowrap}\n'
    '.ffold i{font-style:normal;font-weight:500;letter-spacing:0;margin-left:3px}\n'
    '#home.favc #favBox,#home.favc #favAsof{display:none}\n'
    '#thSec{scroll-margin-top:')
rep("  if(fav.length)table($('favTbl'),fav.map(id=>[id,'']));\n  paintSeg();",
    "  if(fav.length)table($('favTbl'),fav.map(id=>[id,'']));\n  favFoldPaint();\n  paintSeg();")
rep("function renderHome(){loadUsig();",
    "function favFoldPaint(){const c=!!store.get('favFold'),n=(store.get('fav')||[]).length,b=$('favFold');if(!b)return;\n"
    "  $('home').classList.toggle('favc',c);b.setAttribute('aria-expanded',c?'false':'true');b.title=c?'展開自選':'收起自選';$('favFoldI').textContent=c?`▸ ${n}檔`:'▾'}\n"
    "document.addEventListener('click',e=>{if(!e.target.closest('#favFold'))return;store.set('favFold',store.get('favFold')?0:1);favFoldPaint()});\n"
    "function renderHome(){loadUsig();")
rep('v1202b</span>', 'v1202c</span>')
if dst.startswith('beta') and s.count('<title>') == 1 and '[beta]' not in s:
    s = s.replace('<title>', '<title>[beta] ')
open(dst, 'w', encoding='utf-8').write(s); print('ok')
