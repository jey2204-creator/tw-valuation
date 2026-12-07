#!/usr/bin/env python3
"""2026-12-07 掃描頁：加權、櫃買指數小卡前面，再釘三張美股指數小卡（🇺🇸 那斯達克、費半、道瓊）。
世杰 17:37 說「我想看那斯達克 費半 道瓊指數」、問建議怎麼做 → 17:38 選「① 出 beta」（12/7 17:59 改成釘在加權前面；② 獨立名單、③ 只加文字沒選）。
  資料＝data/idx.json 的 "us"（fetch_idx.py 用 Yahoo ^IXIC／^SOX／^DJI 抓日K＋月K；日期＝美東交易日）。
  美股收盤＝台北清晨 5 點，台股盤中看到的是「前一晚」收盤 → 小卡左上角標「美股 12/4」，不標「昨」、不算強弱、不問台股即時報價。
  量＝量比（成交股數；費半沒有量 → 量—）。不編號、不算進檔數與統計；估值模式不顯示（跟加權／櫃買一樣）。
用法：python3 patch_usix.py       → beta_scan_usix.html
      python3 patch_usix.py prod  → scan.html
只能對 v1205a 的 scan.html 跑一次；頁尾版本換成 v1207a。首頁（index.html）沒有動。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'

edits = [
    ("const IXN={T00:['加權指數',3,'上市','加權'],O00:['櫃買指數',2,'上櫃','櫃買']};let IXOK=false;",
     "const IXN={T00:['加權指數',3,'上市','加權'],O00:['櫃買指數',2,'上櫃','櫃買'],IXIC:['那斯達克',4,'美股','那指',1],SOX:['費半指數',4,'美股','費半',1],DJI:['道瓊指數',4,'美股','道瓊',1]};let IXOK=false;const IXUS=[];\n"
     "// 2026-12-07：🇺🇸 美股三大指數（idx.json 的 us；Yahoo 日K＋月K，日期＝美東交易日）→ 假分片 IX／SO／DJ\n"
     "function ixUs(j){const u=j&&j.us;if(!u||!u.days||!u.d)return;['IXIC','SOX','DJI'].forEach(c=>{const a=u.d[c],g=c.slice(0,2);if(!a||a.filter(Boolean).length<30)return;\n"
     "  SHARD[g]={ix:1,days:u.days,d:{[c]:a.map(r=>r?[r[0],r[1],null,null,null,null,null,null,r[2],r[3],r[4],null]:null)}};NAME[c]=IXN[c][0];MKT[c]='美股';IXUS.push(c);\n"
     "  if(u.mk&&u.mk.m&&u.mk.d&&u.mk.d[c])MKS[g]={m:u.mk.m,d:{[c]:u.mk.d[c]}}})}", 1),
    ("if(j.mk&&j.mk.m&&j.mk.d&&j.mk.d[c])MKS[g]={m:j.mk.m,d:{[c]:j.mk.d[c]}}})}",
     "if(j.mk&&j.mk.m&&j.mk.d&&j.mk.d[c])MKS[g]={m:j.mk.m,d:{[c]:j.mk.d[c]}}});ixUs(j)}", 1),
    # 指數那一列：美股沒有成交金額 → 量比
    ("r.vol=null;r.amt=L.v||null;", "r.vol=null;r.amt=IXN[c][4]?null:L.v||null;r.us=IXN[c][4]||0;", 1),
    # 名單最前面：那指、費半、道瓊、加權、櫃買
    ("  if(IXOK)ids.unshift('T00','O00');   // 2026-12-05：每個名單最前面＝加權、櫃買指數\n",
     "  if(IXOK||IXUS.length)ids.unshift(...IXUS,...(IXOK?['T00','O00']:[]));   // 2026-12-07：每個名單最前面＝美股三大指數，接著加權、櫃買指數（12/5）\n", 1),
    ("$('grid').innerHTML=`<div class=\"empty\">讀取 ${ids.length-(IXOK?2:0)} 檔日K…</div>`", "$('grid').innerHTML=`<div class=\"empty\">讀取 ${ids.filter(c=>!IXN[c]).length} 檔日K…</div>`", 1),
    # 美股的日期本來就比台股早一天 → 不標「昨」
    ("ROWS.forEach(r=>r.stale=r.d<DK);", "ROWS.forEach(r=>r.stale=!r.us&&r.d<DK);", 1),
    # 不問台股即時報價
    ("function lvOK(c){return !!MKT[c]&&", "function lvOK(c){return !!MKT[c]&&MKT[c]!=='美股'&&", 1),
    # 釘選的小卡（美股三個→加權→櫃買→📦）照名單順序，不跟著排序跑（以前加權／櫃買也會被排序對調）
    ("(b.pin|0)-(a.pin|0)||", "(b.pin|0)-(a.pin|0)||(a.pin&&b.pin?a.li-b.li:0)||", 2),
    # 小卡
    ("${r.ix?'<span class=\"rk\" title=\"大盤指數 (不列入排名與統計)\">📈</span>'",
     "${r.us?'<span class=\"rk\" title=\"美股指數 (不列入排名與統計)\">🇺🇸</span>':r.ix?'<span class=\"rk\" title=\"大盤指數 (不列入排名與統計)\">📈</span>'", 1),
    ("${VQP==='a'||(r.ix&&VQP==='q')?'值'+amtFmt(r.amt)",
     "${r.us?'量'+(r.vr==null?'—':r.vr.toFixed(1)+'×'):VQP==='a'||(r.ix&&VQP==='q')?'值'+amtFmt(r.amt)", 1),
    ("${r.ix?`<span class=\"km-x\">${IXN[r.c][2]}大盤</span>`",
     "${r.us?`<span class=\"km-x\" title=\"美股收盤日 (美東)；台北清晨 5 點收盤\">美股 ${md(r.d)}</span>`:r.ix?`<span class=\"km-x\">${IXN[r.c][2]}大盤</span>`", 1),
    # 放大卡
    ("<span>${r.ix?'成交':'量'} <b>${r.ov?ovVol(last.v):r.ix&&!last.v?'—':fmt(last.v)}</b>${r.ix?(last.v?'億':''):",
     "<span>${r.ix&&!r.us?'成交':'量'} <b>${r.ov?ovVol(last.v):r.ix&&!last.v?'—':r.us?last.v.toFixed(1):fmt(last.v)}</b>${r.ix?(last.v?(r.us?'億股':'億'):''):", 1),
    (":r.ix?`<span>📈 <b>${IXN[r.c][2]}大盤指數</b>",
     ":r.us?`<span>🇺🇸 <b>美股指數</b>・${md(r.d)} 美東收盤 (台北隔天清晨約 5 點收盤，台股盤中看到的是前一晚)・不列入排名與統計，也不拿來算個股強弱</span>`:r.ix?`<span>📈 <b>${IXN[r.c][2]}大盤指數</b>", 1),
    # 頁尾說明
    ("每個名單最前面兩張 <b>📈 加權指數、櫃買指數</b>＝大盤 (同樣不編號、不算進統計；量＝成交金額，盤中那根的金額是估算)。",
     "每個名單最前面三張 <b>🇺🇸 那斯達克、費半、道瓊</b> (Yahoo，美股前一晚收盤，左上角是美東日期；量＝量比，費半沒有量；不算強弱)，接著兩張 <b>📈 加權指數、櫃買指數</b>＝大盤 (同樣不編號、不算進統計；量＝成交金額，盤中那根的金額是估算)。", 1),
]

if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_usix.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1205a', 'v1207a', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
