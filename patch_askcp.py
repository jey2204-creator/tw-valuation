#!/usr/bin/env python3
"""問AI：點按鈕時先把問題複製到剪貼簿（2026-12-02）
Google App 接走連結時偶爾把問題丟掉（App 冷啟動時）→ 落空就直接在 App 貼上。
  python3 patch_askcp.py beta  → 由 scan.html 產生 beta_scan_cp.html（正式版不動）
  python3 patch_askcp.py prod  → 套到 scan.html／index.html／ask.html（只能跑一次，重跑會 assert 中止）
"""
import sys
HELP = ("\nfunction askCp(u){try{const q=new URL(u,location.href).searchParams.get('q');"
        "if(q&&navigator.clipboard)navigator.clipboard.writeText(q).catch(()=>{})}catch(e){}}\n"
        "document.addEventListener('click',e=>{const a=e.target&&e.target.closest&&e.target.closest('a.askai');if(a)askCp(a.getAttribute('href'))});")
ANCH = "return 'ask.html?q='+encodeURIComponent(q)}"

def rd(f): return open(f, encoding='utf-8').read()
def wr(f, s): open(f, 'w', encoding='utf-8').write(s)
def one(s, a, b):
    assert s.count(a) == 1, a[:60]
    return s.replace(a, b)

def scan(s, ver):
    assert 'function askCp(' not in s, '已套用過'
    s = one(s, ANCH, ANCH + HELP)
    return one(s, 'v1202h', ver)

def index(s, ver):
    assert 'function askCp(' not in s, '已套用過'
    s = one(s, ANCH, ANCH + HELP)
    s = one(s, "window.open(askUrl(nameOf(id),id,ch,d),'_blank','noopener');return}",
            "const u=askUrl(nameOf(id),id,ch,d);askCp(u);window.open(u,'_blank','noopener');return}")
    return one(s, 'v1202i', ver)

def ask(s):
    return one(s, "正常會自動跳到 Google AI 並帶入問題。如果跳到 Google App 而且沒有問題：回到這頁按「複製問題」，再到 App 貼上。",
               "正常會自動跳到 Google AI 並帶入問題。點「🔍AI」時問題已自動複製：如果跳到 Google App 而且沒有問題，直接在 App 貼上送出即可。")

mode = sys.argv[1] if len(sys.argv) > 1 else ''
if mode == 'beta':
    wr('beta_scan_cp.html', scan(rd('scan.html'), 'v1202i'))
elif mode == 'prod':
    wr('scan.html', scan(rd('scan.html'), 'v1202i'))
    wr('index.html', index(rd('index.html'), 'v1202j'))
    wr('ask.html', ask(rd('ask.html')))
else:
    sys.exit(__doc__)
print('ok', mode)
