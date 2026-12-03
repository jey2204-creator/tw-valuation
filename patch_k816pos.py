#!/usr/bin/env python3
"""2026-12-04 🔝 009816成份股 移到 🏆 0050成份股 後面（原本在 🎯 00981A成份股 後面）；世杰 06:14 要求，直接上正式版。
順序變成：ETF → 0050成份股 → 009816成份股 → 00981A成份股 → 高價股前50。首頁＋掃描頁一起改。
用法：python3 patch_k816pos.py（只能對 v1204c 跑一次；頁尾換成 v1204d）
"""
import re


def patch(f, edits, ver):
    s = open(f, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (f, s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(ver[0], ver[1], s)
    assert nv == 1, (f, nv)
    open(f, 'w', encoding='utf-8').write(s)
    print('ok', f)


patch('index.html', [
    ("const AUTO_IDS=['etf','e50','a981','k816','hp50',", "const AUTO_IDS=['etf','e50','k816','a981','hp50',", 1),
    ("...e50Theme(),...a981Theme(),...k816Theme(),...hp50Theme()", "...e50Theme(),...k816Theme(),...a981Theme(),...hp50Theme()", 2),
    ("ids.splice(ids.indexOf('k816'),1);let k=ids.indexOf('a981');if(k<0)k=ids.indexOf('e50');ids.splice(k<0?0:k+1,0,'k816')}   // 2026-12-04：009816成份股 接在 00981A 後面",
     "ids.splice(ids.indexOf('k816'),1);const k=ids.indexOf('e50');ids.splice(k<0?0:k+1,0,'k816')}   // 2026-12-04：009816成份股 接在 0050 後面（00981A 前面）", 1),
], (r'<span style="opacity:\.5">v1204c</span>', '<span style="opacity:.5">v1204d</span>'))
patch('scan.html', [
    ("const AUTO_IDS=['etf','e50','a981','k816','hp50',", "const AUTO_IDS=['etf','e50','k816','a981','hp50',", 1),
    ("th=T.themes||[];let k=th.findIndex(t=>t.id==='a981');if(k<0)k=th.findIndex(t=>t.id==='e50');th.splice(k+1,0,{id:'k816',",
     "th=T.themes||[],k=th.findIndex(t=>t.id==='e50');th.splice(k+1,0,{id:'k816',", 1),
], (r'v1204c', 'v1204d'))
