#!/usr/bin/env python3
"""2026-12-02 首頁：⭐ 自選上限 30 → 50 檔（世杰 22:00「放寬到 50」）

用法：python3 patch_fav50.py   → 直接改 index.html（已套用過會因 assert 中止）
掃描頁的上限在 patch_shfav.py（FVMAX=50）。
"""
import re
VER = 'v1202h'
s = open('index.html', encoding='utf-8').read()
assert 'FAVMAX' not in s, '已套用過'


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:90])
    s = s.replace(old, new)


rep("const FAVT='_fav';", "const FAVT='_fav',FAVMAX=50;   /* 2026-12-02：自選上限 30 → 50 */")
rep("不佔 ⭐自選 30 檔額度", "不佔 ⭐自選 50 檔額度")
rep("⭐ 自選 ${ids.length}/30 檔", "⭐ 自選 ${ids.length}/${FAVMAX} 檔")
rep("else if(f.length>=30){$('fav').textContent='自選已滿 30 檔';", "else if(f.length>=FAVMAX){$('fav').textContent='自選已滿 '+FAVMAX+' 檔';")
rep("$('fCnt').textContent=`${f.length}/30 檔`", "$('fCnt').textContent=`${f.length}/${FAVMAX} 檔`")
rep(".test(x)).slice(0,30));renderOrder()", ".test(x)).slice(0,FAVMAX));renderOrder()")
rep("可連續加；滿 30 檔要先移除", "可連續加；滿 50 檔要先移除")
rep("if(f.length>=30){$('fRes').hidden=true;$('fAddMsg').textContent='自選已滿 30 檔，先按 ✕ 移除不看的再加';return}",
    "if(f.length>=FAVMAX){$('fRes').hidden=true;$('fAddMsg').textContent='自選已滿 '+FAVMAX+' 檔，先按 ✕ 移除不看的再加';return}")
rep("fav=[...fav,...L.fav.filter(x=>!fav.includes(x))].slice(0,30);", "fav=[...fav,...L.fav.filter(x=>!fav.includes(x))].slice(0,50);")
n = len(re.findall(r'\(\$\{f\.length\+1\}/30\)', s))
rep("(${f.length+1}/30)", "(${f.length+1}/${FAVMAX})", n)
rep('<span style="opacity:.5">v1202e</span>', f'<span style="opacity:.5">{VER}</span>')
open('index.html', 'w', encoding='utf-8').write(s)
print('wrote index.html', n)
