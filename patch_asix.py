#!/usr/bin/env python3
"""2026-12-07 掃描頁：美股置頂卡後面加 🇰🇷 KOSPI → 🇯🇵 日經225，統計列加「🌏日韓」開關。
世杰 20:09 問「我想看韓股指數跟日股指數、建議怎麼做」→ Claude 提 ① 加兩張＋開關（推薦）／② 指數縮成一排左右滑／③ 換掉道瓊；
20:12 選「照 ① 出 beta、🇰🇷 KOSPI → 🇯🇵 日經」。
  順序：🇺🇸 那指 → 費半 → S&P500 → 道瓊 → 🇰🇷 KOSPI → 🇯🇵 日經 → 📈 加權 → 櫃買 →（📦 ETF 本身）。
  資料＝idx.json 的 "as"（fetch_idx.py 用 Yahoo ^KS11／^N225，各自的交易日）；盤中＝Worker yh_^ks11／yh_^n225（台北 8:00～14:30，Yahoo 延遲約 15～20 分）。
  跟美股一樣：不編號、不算統計、不算強弱、不標「昨」；左上角標「韓股 12/7」或「韓股盤中 10:15」。
用法：python3 patch_asix.py       → beta_scan_asix.html
      python3 patch_asix.py prod  → scan.html
只能對 v1207c 的 scan.html 跑一次；頁尾版本換成 v1207d。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'

FN = r"""const IXAS=[],IXF={IXIC:'🇺🇸',SOX:'🇺🇸',GSPC:'🇺🇸',DJI:'🇺🇸',KS11:'🇰🇷',N225:'🇯🇵'};
// 2026-12-07 d：🇰🇷 KOSPI、🇯🇵 日經（idx.json 的 as；各自的交易日）→ 假分片 KS／N2
function ixAs(j){const A=j&&j.as;if(!A)return;['KS11','N225'].forEach(c=>{const u=A[c],g=c.slice(0,2);if(!u||!u.days||!u.d||u.d.filter(Boolean).length<30)return;
  SHARD[g]={ix:1,days:u.days,d:{[c]:u.d.map(r=>r?[r[0],r[1],null,null,null,null,null,null,r[2],r[3],r[4],null]:null)}};NAME[c]=IXN[c][0];MKT[c]=IXN[c][2];IXAS.push(c);
  if(u.mk&&u.mk.m&&u.mk.d)MKS[g]={m:u.mk.m,d:{[c]:u.mk.d}}})}
function asOpen(){const d=new Date(),u=d.getUTCDay(),m=d.getUTCHours()*60+d.getUTCMinutes();return u>=1&&u<=5&&m<=6*60+40}   // 日韓 9:00～15:30（台北 8:00～14:30）
function uslCodes(){return [...(PHIDE.us?[]:IXUS),...(PHIDE.as?[]:IXAS)]}
"""

edits = [
    ("GSPC:['S&P500',4,'美股','標普',1],DJI:['道瓊指數',4,'美股','道瓊',1]};let IXOK=false;const IXUS=[];",
     "GSPC:['S&P500',4,'美股','標普',1],DJI:['道瓊指數',4,'美股','道瓊',1],KS11:['KOSPI',3.5,'韓股','KOSPI',1],N225:['日經225',3.5,'日股','日經',1]};let IXOK=false;const IXUS=[];" + FN, 1),
    (";ixUs(j)}", ";ixUs(j);ixAs(j)}", 1),
    ("ids.unshift(...IXUS,...(IXOK?['T00','O00']:[]));", "ids.unshift(...IXUS,...IXAS,...(IXOK?['T00','O00']:[]));", 1),
    ("r.ult=r.us&&L.live&&usOpen()?", "r.ult=r.us&&L.live&&(IXAS.includes(c)?asOpen():usOpen())?", 1),
    ("${r.ult?'美股盤中 '+r.ult:'美股 '+md(r.d)}", "${r.ult?IXN[r.c][2]+'盤中 '+r.ult:IXN[r.c][2]+' '+md(r.d)}", 1),
    ("${r.us?'<span class=\"rk\" title=\"美股指數 (不列入排名與統計)\">🇺🇸</span>'",
     "${r.us?'<span class=\"rk\" title=\"'+IXN[r.c][2]+'指數 (不列入排名與統計)\">'+(IXF[r.c]||'🇺🇸')+'</span>'", 1),
    ("):r.us?`<span>🇺🇸 <b>美股指數</b>",
     "):r.us&&IXAS.includes(r.c)?`<span>${IXF[r.c]} <b>${IXN[r.c][2]}指數</b>・${md(r.d)}・台北 8:00～14:30 交易 (Yahoo 盤中延遲約 15～20 分)・不列入排名與統計，也不拿來算個股強弱</span>`:r.us?`<span>🇺🇸 <b>美股指數</b>", 1),
    # 開關與盤中報價
    ("Object.assign({us:false,tw:false}", "Object.assign({us:false,as:false,tw:false}", 1),
    ("function uslWant(){if(document.visibilityState!=='visible'||MODE==='v'||!IXUS.length||PHIDE.us)return false;return Date.now()-uslAt>(usOpen()?55e3:6e5)}",
     "function uslWant(){if(document.visibilityState!=='visible'||MODE==='v'||!uslCodes().length)return false;return Date.now()-uslAt>(usOpen()||asOpen()?55e3:6e5)}", 1),
    ("'/?s='+IXUS.map(", "'/?s='+uslCodes().map(", 1),
    ("if(IXUS.length)g.push(['us','🇺🇸美股']);", "if(IXUS.length)g.push(['us','🇺🇸美股']);if(IXAS.length)g.push(['as','🌏日韓']);", 1),
    ("!(r.us&&PHIDE.us)", "!(r.us&&PHIDE[IXAS.includes(r.c)?'as':'us'])", 1),
    ("if(k==='us')usLive()", "if(k!=='tw'){uslAt=0;usLive()}", 1),
    ("「置頂 🇺🇸美股 📈大盤」", "「置頂 🇺🇸美股 🌏日韓 📈大盤」", 1),
    ("<b>🇺🇸 那斯達克、費半、S&amp;P500、道瓊</b>", "<b>🇺🇸 那斯達克、費半、S&amp;P500、道瓊、🇰🇷 KOSPI、🇯🇵 日經</b>", 1),
]

if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_asix.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1207c', 'v1207d', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
