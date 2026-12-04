#!/usr/bin/env python3
"""2026-12-04 掃描頁：ETF 成份股名單的左上角（第一張）放「ETF 本身」。
世杰 09:14 貼「🎯 00981A成份股」截圖說「左上角放ETF 00981A」、問建議怎麼做 → 09:38 選「照 ③ 出 beta」
（① 只做 00981A、② 統計列加一行漲跌對比沒選；③＝① ＋ 0050／009816／DRAM 成份股名單一起比照）。
  0050成份股 → 0050、009816成份股 → 009816、00981A成份股 → 00981A：台股小卡，📦 釘在第一張
      不編號、不算進「50/50 檔」和站上月線…那些統計；切換排序、按篩選鈕都不會動到它；估值模式不顯示（ETF 沒有本益比）。
      K 線來自 rank.json 的 xk（跟 📦 ETF 名單同一份），盤中即時報價照常。
  DRAM成份股 → 美股 DRAM：走既有的 🌏 海外小卡「📦 排第一張」（跟 12/3 記憶體主題同一套），只有收盤價。
用法：python3 patch_pin.py       → beta_scan_pin.html
      python3 patch_pin.py prod  → scan.html
只能對 v1204e 的 scan.html 跑一次；頁尾版本換成 v1204f。首頁（index.html）沒有動。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'

FN = ("// ---- 2026-12-04：ETF 成份股名單的第一張＝ETF 本身（📦，不編號、不計入統計與篩選；DRAM 走海外小卡的 etf 欄位）----\n"
      "const PINE={e50:'0050',k816:'009816',a981:'00981A'},pinC=()=>cur&&cur.kind==='t'?PINE[cur.id]||'':'';\n"
      "function rows(){const pc=pinC();ROWS.forEach(r=>{r.pin=!!pc&&r.c===pc});return MODE==='v'?rowsV():rowsK()}\n")

edits = [
    # 樣式：跟海外小卡一樣的淡底色，一眼看出不是成份股
    (".km.hot{border-color:var(--up);box-shadow:0 0 0 1px var(--up) inset}",
     ".km.hot{border-color:var(--up);box-shadow:0 0 0 1px var(--up) inset}\n.km.pin{background:color-mix(in srgb,var(--accent) 6%,var(--card))}", 1),
    ("function rows(){return MODE==='v'?rowsV():rowsK()}\n", FN, 1),
    # 名單：把 ETF 本身放進要讀日K／即時報價的代號最前面
    ("(THEMES.find(t=>t.id===sel.id)||{stocks:[]}).stocks.map(x=>x[0]):(IND[sel.id]||[]);\n",
     "(THEMES.find(t=>t.id===sel.id)||{stocks:[]}).stocks.map(x=>x[0]):(IND[sel.id]||[]);\n"
     "  {const pc=sel.kind==='t'&&!PL?PINE[sel.id]:'';if(pc&&!ids.includes(pc))ids.unshift(pc)}   // 2026-12-04：成份股名單第一張＝ETF 本身\n", 1),
    # K 線模式：篩選不濾掉它、排序固定最前
    ("function rowsK(){const S=sideS();let R=ROWS.filter(r=>(!etfOn()",
     "function rowsK(){const S=sideS();let R=ROWS.filter(r=>r.pin||((!etfOn()", 1),
    ("&&(!FL.vr12||(r.vr!=null&&r.vr>=1.2)));\n  const ck=CHGK();const key={li:",
     "&&(!FL.vr12||(r.vr!=null&&r.vr>=1.2))));\n  const ck=CHGK();const key={li:", 1),
    ("    return R.sort((a,b)=>nul(a)-nul(b)||key(a)-key(b)||(a.chg??0)-(b.chg??0))}   // 反向",
     "    return R.sort((a,b)=>(b.pin|0)-(a.pin|0)||nul(a)-nul(b)||key(a)-key(b)||(a.chg??0)-(b.chg??0))}   // 反向", 1),
    ("  return R.sort((a,b)=>key(b)-key(a)||(b.chg??0)-(a.chg??0))}\n// 注意／處置標記",
     "  return R.sort((a,b)=>(b.pin|0)-(a.pin|0)||key(b)-key(a)||(b.chg??0)-(a.chg??0))}\n// 注意／處置標記", 1),
    # 估值模式：ETF 沒有本益比 → 不顯示
    ("function rowsV(){let R=ROWS.filter(r=>{const v=VAL[r.c];",
     "function rowsV(){let R=ROWS.filter(r=>{if(r.pin)return false;const v=VAL[r.c];", 1),
    ("function valCnt(){const all=ROWS.length,",
     "function valCnt(){const A=ROWS;ROWS=A.filter(r=>!r.pin);try{valCnt0()}finally{ROWS=A}}   // 2026-12-04：估值模式的檔數統計不算釘在第一張的 ETF 本身\nfunction valCnt0(){const all=ROWS.length,", 1),
    # 統計列：檔數、站上月線…都不算它
    ("  const R=rows();const all=ROWS.length,nSt=ROWS.filter(r=>r.stale).length;",
     "  const R=rows();const RS=ROWS.filter(r=>!r.pin),np=R.length&&R[0].pin?1:0,all=RS.length,nSt=RS.filter(r=>r.stale).length;", 1),
    ("`<b>${R.length}</b>/${all} 檔${missTxt}", "`<b>${R.length-np}</b>/${all} 檔${missTxt}", 1),
    ("<b>${ROWS.filter(r=>r.d20!=null&&r.d20<0).length}</b> 檔跌破月線・<b>${ROWS.filter(r=>r.d60!=null&&r.d60<0).length}</b> 檔跌破季線・投信連賣≥3 <b>${ROWS.filter(r=>r.ts<=-3).length}</b> 檔・外資連賣≥3 <b>${ROWS.filter(r=>r.fs<=-3).length}</b> 檔",
     "<b>${RS.filter(r=>r.d20!=null&&r.d20<0).length}</b> 檔跌破月線・<b>${RS.filter(r=>r.d60!=null&&r.d60<0).length}</b> 檔跌破季線・投信連賣≥3 <b>${RS.filter(r=>r.ts<=-3).length}</b> 檔・外資連賣≥3 <b>${RS.filter(r=>r.fs<=-3).length}</b> 檔", 1),
    ("<b>${ROWS.filter(r=>r.d20!=null&&r.d20>=0).length}</b> 檔站上月線・<b>${ROWS.filter(r=>r.d60!=null&&r.d60>=0).length}</b> 檔站上季線・投信連買≥3 <b>${ROWS.filter(r=>r.ts>=3).length}</b> 檔・外資連買≥3 <b>${ROWS.filter(r=>r.fs>=3).length}</b> 檔",
     "<b>${RS.filter(r=>r.d20!=null&&r.d20>=0).length}</b> 檔站上月線・<b>${RS.filter(r=>r.d60!=null&&r.d60>=0).length}</b> 檔站上季線・投信連買≥3 <b>${RS.filter(r=>r.ts>=3).length}</b> 檔・外資連買≥3 <b>${RS.filter(r=>r.fs>=3).length}</b> 檔", 1),
    ("if(!R.length){$('grid').innerHTML=`<div class=\"empty\">${all?'沒有符合篩選條件的股票'",
     "if(!R.length||(np&&R.length===1&&!all)){$('grid').innerHTML=`<div class=\"empty\">${all?'沒有符合篩選條件的股票'", 1),
    # 小卡：📦 取代名次、成份股名次不被它佔掉、淡底色、左上角小標
    ("`<article class=\"km${sideS()?(brkL(r)&&r.chg<0?' cold':''):(r.brk&&r.chg>0?' hot':'')}${fvCls(r.c)}\"",
     "`<article class=\"km${sideS()?(brkL(r)&&r.chg<0?' cold':''):(r.brk&&r.chg>0?' hot':'')}${fvCls(r.c)}${r.pin?' pin':''}\"", 1),
    ("${r.pin?' pin':''}\" data-i=\"${i}\" data-c=\"${esc(r.c)}\" role=\"button\" tabindex=\"0\">\n    <div class=\"km-h\"><span class=\"rk\">${i+1}</span>${nmB(r.n)}",
     "${r.pin?' pin':''}\" data-i=\"${i}\" data-c=\"${esc(r.c)}\" role=\"button\" tabindex=\"0\">\n    <div class=\"km-h\">${r.pin?'<span class=\"rk\" title=\"這個名單的 ETF 本身 (不是成份股，不列入排名與統計)\">📦</span>':`<span class=\"rk\">${i+1-np}</span>`}${nmB(r.n)}", 1),
    ("${sideS()?shTag(r):a9Tag(r)||k8Tag(r)||dmTag(r)}<canvas class=\"km-cv\"></canvas></article>`).join('');fitS();",
     "${sideS()?shTag(r):r.pin?'<span class=\"km-x\">ETF本身</span>':a9Tag(r)||k8Tag(r)||dmTag(r)}<canvas class=\"km-cv\"></canvas></article>`).join('');fitS();", 1),
    # 放大卡：投信／外資那行換成說明（ETF 沒有法人籌碼）
    (":`<span>投信 5日<b class=\"${cls(r.t5)}\">${lot(r.t5)}</b> 20日",
     ":r.pin?`<span>📦 <b>${esc((THEMES.find(t=>t.id===cur.id)||{}).name||'').replace(/ \\(.*$/,'').replace(/^\\S+ /,'')}的 ETF 本身</b>・不是成份股，不列入排名與統計；盤中價格可能有折溢價，跟成份股的漲跌不會完全一樣</span>`:`<span>投信 5日<b class=\"${cls(r.t5)}\">${lot(r.t5)}</b> 20日", 1),
    # DRAM成份股：美股 DRAM 走海外小卡的 📦 第一張
    ("us:by('us').map(x=>x[0].slice(2)),jp:pr('jp'),kr:pr('kr'),cn:pr('cn'),etf:[],ov:S.filter(x=>dmM(x[0])!=='tw').map(x=>[x[0],nt(x)])});T.themes=th}",
     "us:['DRAM',...by('us').map(x=>x[0].slice(2)).filter(x=>x!=='DRAM')],jp:pr('jp'),kr:pr('kr'),cn:pr('cn'),etf:['usDRAM'],ov:[['usDRAM','不列入持股排名・美股只有收盤價'],...S.filter(x=>dmM(x[0])!=='tw').map(x=>[x[0],nt(x)])]});T.themes=th}   // 2026-12-04：第一張＝ETF 本身", 1),
    ("${dmOn()?'🌏 海外成份股':'🌏 海外龍頭'} ${R.length}</button>",
     "${dmOn()?'🌏 海外成份股':'🌏 海外龍頭'} ${dmOn()?R.filter(x=>!x.etf).length:R.length}</button>", 1),
    ("${r.etf?'族群 ETF':(dmOn()?'DRAM 第 '", "${r.etf?(dmOn()?'ETF 本身':'族群 ETF'):(dmOn()?'DRAM 第 '", 1),
    ("r.etf?`<span>📦 <b>族群 ETF</b>${r.nt?'・'+esc(r.nt):''}</span>`",
     "r.etf?`<span>📦 <b>${dmOn()?'DRAM成份股的 ETF 本身':'族群 ETF'}</b>${r.nt?'・'+esc(r.nt):''}</span>`", 1),
    # 頁尾說明
    ("<b>📦＝族群 ETF</b>，固定排第一張、不列入排名",
     "<b>📦＝族群 ETF</b>，固定排第一張、不列入排名；0050／009816／00981A／DRAM 成份股名單的第一張 📦＝<b>ETF 本身</b> (淡藍底，不編號、不算進檔數和月線季線統計，排序和篩選都不會動到它，估值模式不顯示)", 1),
]


if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_pin.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1204e', 'v1204f', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
