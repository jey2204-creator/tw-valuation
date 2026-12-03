#!/usr/bin/env python3
"""2026-12-03 首頁主題頁：「對應美股」裡的族群 ETF 比照掃描頁（方案 ①）

用法：python3 patch_homeetf.py        → 讀 index.html，輸出 beta_homeetf.html
      python3 patch_homeetf.py prod   → 直接改 index.html；beta 頁改轉址

起因：世杰 12/3 21:07 問 ETF「有在產業主題裡面嗎」；21:10 選「照 ① 出 beta」（② 首頁不顯示 ETF、③ 不動 沒選）。
背景：themes.json 的 us 是首頁與掃描頁共用，12/3 加進去的 10 檔 ETF（etf 欄位＝["usDRAM"] 這種鍵）在首頁變成清單最後一個代號，
      連到沒有個股頁的 us/#DRAM，而且被算進美股財報動能「過半有資料」的檔數。
改動：1) ETF 移到「對應美股」最前面、標 📦，連結改到掃描頁該主題（scan.html#主題）
      2) 美股財報動能燈號／近一月（主題頁那行與首頁主題表的「美🟢」）不把 ETF 算進檔數
      手機改過的主題沒有 etf 欄位 → 沿用內建主題（BASE）的。
      注意：首頁自動主題「📦 ETF」有 etf:true（布林），所以一律用 Array.isArray 判斷。
"""
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
OLDV, VER = 'v1202j', 'v1203a'
s = open('index.html', encoding='utf-8').read()
assert s.count(OLDV) == 1, '版號不是 %s，先確認 index.html 有沒有被別的修改動過' % OLDV
assert 'usEtf=' not in s, '已套用過'
s = s.replace(OLDV, VER)


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:80])
    s = s.replace(old, new)


rep("function usBadge(t,link){const us=t.us||[];if(!us.length)return '';",
    "// 2026-12-03：族群 ETF（themes.json 的 etf 欄位，鍵＝'us'+代號）不算進財報動能；主題頁排最前標 📦\n"
    "const usEtf=t=>new Set(([t.etf,(BASE.find(x=>x.id===t.id)||{}).etf].find(Array.isArray)||[]).map(k=>String(k).slice(2))),usStk=t=>{const e=usEtf(t);return (t.us||[]).filter(u=>!e.has(u))};\n"
    "function usBadge(t,link){const us=usStk(t);if(!us.length)return '';")
rep("function usSigLine(t){const g=usSig(t.us||[]);", "function usSigLine(t){const g=usSig(usStk(t));")
rep("""'對應美股 '+t.us.map(u=>`<a href="us/#${u}">${u}</a>`).join('')+""",
    """'對應美股 '+(e=>t.us.filter(u=>e.has(u)).map(u=>`<a href="scan.html#${t.id}" title="族群 ETF (不是個股)：點了開掃描頁看 K 線">📦 ${u}</a>`).join('')+t.us.filter(u=>!e.has(u)).map(u=>`<a href="us/#${u}">${u}</a>`).join(''))(usEtf(t))+""")

if PROD:
    open('index.html', 'w', encoding='utf-8').write(s)
    open('beta_homeetf.html', 'w', encoding='utf-8').write(
        '<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=index.html"><script>location.replace(\'index.html\'+location.hash)</script>\n')
else:
    open('beta_homeetf.html', 'w', encoding='utf-8').write(s)
print('ok', 'prod' if PROD else 'beta')
