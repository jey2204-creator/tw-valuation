#!/usr/bin/env python3
"""2026-12-04 自動主題「🔝 009816成份股」（首頁產業主題表接在 🎯 00981A成份股 後面＋掃描頁同名名單），含「跟 0050 的差異」標記。
世杰 05:53「我想看009816成份股」→ 05:55 選「照 ② 出 beta」（比照 00981A 做自動主題，每日加減碼張數換成 0050 差異標記；
① 純自動主題、③ 任意 ETF 查成份股沒選）。
資料：data/k816.json（fetch_k816.py，k816.yml 跟在「更新股票資料」後面抓；成份股已依權重由大到小排好）。
0050 差異不存檔，網頁拿 data/e50.json 現算：不在 0050 的標「0050沒有」；都有的標權重差「比0050+2.59」（百分點，比 0050 重紅、輕綠）。
用法：python3 patch_k816.py       → beta_k816.html＋beta_scan_k816.html
      python3 patch_k816.py prod  → index.html＋scan.html
只能對 v1204b（index、scan）跑一次；頁尾版本換成 v1204c。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'


def patch(src, dst, edits, ver, beta_extra=()):
    s = open(src, encoding='utf-8').read()
    for old, new, n in list(edits) + ([] if prod else list(beta_extra)):
        assert s.count(old) == n, (src, s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(ver[0], ver[1], s)
    assert nv == 1, (src, nv)
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)


K816T = ("// ---- 009816 成份股自動主題（2026-12-04）：data/k816.json 由 k816.yml 抓；已依權重由大到小排好。備註＝權重＋跟 0050 的差異（拿 E50 現算）\n"
         "const k8E=()=>new Map(((E50&&E50.stocks)||[]).map(r=>[r[0],+r[1]]));\n"
         "function k816Theme(){if(!K816||!(K816.stocks||[]).length)return [];const a=K816.asof||'',md=a?`${+a.slice(4,6)}/${+a.slice(6)}`:'',E=k8E();\n"
         "  return [{id:'k816',name:`🔝 009816成份股${md?` (${md})`:''}`,auto:true,k816:true,desc:'凱基台灣TOP50 (009816) 目前持有的成份股，依權重由大到小排序',stocks:K816.stocks.map(([c,w])=>{const p=w!=null?`${(+w).toFixed(2)}%`:'';let g='';\n"
         "    if(E.size&&w!=null){if(!E.has(c))g=' <b style=\"color:var(--accent)\">0050沒有</b>';else{const d=+w-E.get(c);if(Math.abs(d)>=.005)g=` <b style=\"color:var(--${d>0?'up':'down'})\">比0050${d>0?'+':'−'}${Math.abs(d).toFixed(2)}</b>`}}\n"
         "    return [c,g?`<span style=\"white-space:nowrap\">${p}${g}</span>`:(p&&'權重'+p)]})}]}\n"
         "function k816Vs(){const E=k8E();if(!E.size)return '';const K=new Map(K816.stocks.map(r=>[r[0],+r[1]])),ko=[...K.keys()].filter(c=>!E.has(c)),eo=[...E.keys()].filter(c=>!K.has(c)),nm=a=>a.map(nameOf).join('、')||'無';\n"
         "  const df=[...K].filter(([c])=>E.has(c)).map(([c,w])=>[c,w-E.get(c)]).sort((a,b)=>b[1]-a[1]),up=df.filter(x=>x[1]>0).slice(0,3),top=df[df.length-1];\n"
         "  return `<br>🆚 <b>跟 0050 比</b>：重疊 <strong>${K.size-ko.length}</strong> 檔・009816 才有 <strong>${nm(ko)}</strong>・0050 才有 <strong>${nm(eo)}</strong>。`\n"
         "    +(top&&top[1]<0?`最大差別在權重：${nameOf(top[0])} ${K.get(top[0]).toFixed(2)}% (0050 是 ${E.get(top[0]).toFixed(2)}%)`+(up.length?`，多出來的比重分給其他股 (最多：${up.map(x=>`${nameOf(x[0])} +${x[1].toFixed(2)}`).join('、')})`:'')+'。':'')\n"
         "    +'備註「比0050+2.59」＝權重比 0050 多 2.59 個百分點。'}\n")
K816SUM = ("  else if(t.k816)$('tSum').innerHTML=`<span class=\"asof\">🔄 持股日 ${K816.asof.slice(0,4)}/${K816.asof.slice(4,6)}/${K816.asof.slice(6)}・每個交易日自動更新</span><br>"
           "凱基台灣TOP50 (009816) 的持股，依權重排序；股票合計 ${K816.tot!=null?(+K816.tot).toFixed(2)+'%':'—'}${K816.fut?`、台指期 ${(+K816.fut).toFixed(2)}%`:''}。"
           "<b>持股是前一個交易日的，不是即時</b>。中位數不等於 009816 本身的表現。${k816Vs()}"
           "${(()=>{const c=K816.chg;if(!c||!c.d)return '';const U=d=>Date.UTC(+d.slice(0,4),+d.slice(4,6)-1,+d.slice(6));if((U(K816.asof)-U(c.d))/864e5>45)return '';"
           "const nm=a=>(a||[]).map(nameOf).join('、')||'無';return `<br>🔁 最近換股 ${+c.d.slice(4,6)}/${+c.d.slice(6)}：納入 <strong>${nm(c.in)}</strong>・剔除 <strong>${nm(c.out)}</strong>`})()}<br>`+$('tSum').innerHTML;\n")

index_edits = [
    ("const AUTO_IDS=['etf','e50','a981','hp50',", "const AUTO_IDS=['etf','e50','a981','k816','hp50',", 1),
    ("let E50=null,HP50=null,ETFJ=null,A981=null;", "let E50=null,HP50=null,ETFJ=null,A981=null,K816=null;", 1),
    ("id==='a981'||id==='hp50'||id==='etf';", "id==='a981'||id==='k816'||id==='hp50'||id==='etf';", 1),
    ("// ---- 高價股前50 自動主題（2026-11-21）", K816T + "// ---- 高價股前50 自動主題（2026-11-21）", 1),
    ("...a981Theme(),...hp50Theme()", "...a981Theme(),...k816Theme(),...hp50Theme()", 2),
    ("  else if(t.hp50)$('tSum').innerHTML=", K816SUM + "  else if(t.hp50)$('tSum').innerHTML=", 1),
    # 手機有手動排過主題順序時：009816 接在 00981A（沒有就 0050）後面
    ("  if(c.order.length&&!c.order.includes('etf')&&ids.includes('etf')){",
     "  if(c.order.length&&!c.order.includes('k816')&&ids.includes('k816')){ids.splice(ids.indexOf('k816'),1);let k=ids.indexOf('a981');if(k<0)k=ids.indexOf('e50');ids.splice(k<0?0:k+1,0,'k816')}   // 2026-12-04：009816成份股 接在 00981A 後面\n"
     "  if(c.order.length&&!c.order.includes('etf')&&ids.includes('etf')){", 1),
    ("t.a981?'・持股每日自動更新':", "t.a981||t.k816?'・持股每日自動更新':", 1),
    ("if(r.ok)A981=await r.json()}catch(e){}\n",
     "if(r.ok)A981=await r.json()}catch(e){}\n"
     "  try{const r=await fetch('data/k816.json?t='+Math.floor(Date.now()/3e5));if(r.ok)K816=await r.json()}catch(e){}\n", 1),
]
index_beta = [(":'scan.html#'+encodeURIComponent(t.id);RANK=", ":(t.k816?'beta_scan_k816.html#':'scan.html#')+encodeURIComponent(t.id);RANK=", 1)]

SCAN_FN = ("// 009816 跟 0050 的差異（2026-12-04）：不在 0050 的小卡左上角標「0050沒有」＋統計列摘要；只在 🔝 009816成份股 名單、做多那一面顯示\n"
           "const k8On=()=>cur&&cur.kind==='t'&&cur.id==='k816'&&window.K816J&&window.E50S&&E50S.size;\n"
           "function k8Tag(r){return k8On()&&!E50S.has(r.c)?'<span class=\"km-x\"><b class=\"xa\">0050沒有</b></span>':''}\n"
           "function k8Z(){if(!k8On())return '';const K=new Map(K816J.stocks.map(x=>[x[0],+x[1]])),ko=[...K.keys()].filter(c=>!E50S.has(c)),eo=[...E50S.keys()].filter(c=>!K.has(c)),nm=a=>a.map(c=>esc(NAME[c]||c)).join('、')||'無';\n"
           "  return `🆚 0050：重疊 <b>${K.size-ko.length}</b>・009816 才有 <b>${nm(ko)}</b>・0050 才有 <b>${nm(eo)}</b>${K.has('2330')&&E50S.has('2330')?`・台積電 ${K.get('2330').toFixed(2)}% (0050 ${E50S.get('2330').toFixed(2)}%)`:''}<br>`}\n")
scan_edits = [
    ("const AUTO_IDS=['etf','e50','a981','hp50',", "const AUTO_IDS=['etf','e50','a981','k816','hp50',", 1),
    ("  const [A981,ETFJ,HP50,E50,AJ0,L,T,TOP,NT0,PV]=await Promise.all([",
     "  const [K816,A981,ETFJ,HP50,E50,AJ0,L,T,TOP,NT0,PV]=await Promise.all([fetch('data/k816.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null),", 1),
    ("stocks:A981.stocks.map(x=>[x[0],''])});T.themes=th}\n",
     "stocks:A981.stocks.map(x=>[x[0],''])});T.themes=th}\n"
     "  // 009816 成份股（2026-12-04，與首頁同一份 data/k816.json，已依權重排好）：接在 00981A（沒有就 0050）後面，「榜序」＝權重由大到小\n"
     "  if(K816&&(K816.stocks||[]).length){window.K816J=K816;window.E50S=new Map(((E50&&E50.stocks)||[]).map(x=>[x[0],+x[1]]));const a=K816.asof||'',th=T.themes||[];let k=th.findIndex(t=>t.id==='a981');if(k<0)k=th.findIndex(t=>t.id==='e50');"
     "th.splice(k+1,0,{id:'k816',name:`🔝 009816成份股${a?` (${+a.slice(4,6)}/${+a.slice(6)})`:''}`,stocks:K816.stocks.map(x=>[x[0],''])});T.themes=th}\n", 1),
    ("t.id==='a981'||t.id==='hp50'||t.id==='fire'||", "t.id==='a981'||t.id==='k816'||t.id==='hp50'||t.id==='fire'||", 1),
    ("sel.id==='a981'||sel.id==='hp50'||sel.id==='etf')", "sel.id==='a981'||sel.id==='k816'||sel.id==='hp50'||sel.id==='etf')", 1),
    ("function shTag(r){", SCAN_FN + "function shTag(r){", 1),
    ("${sideS()?shTag(r):a9Tag(r)}", "${sideS()?shTag(r):a9Tag(r)||k8Tag(r)}", 1),
    ("const rz=ecBar()+rkZ()+a9Z();", "const rz=ecBar()+rkZ()+a9Z()+k8Z();", 1),
]

if __name__ == '__main__':
    patch('index.html', 'index.html' if prod else 'beta_k816.html', index_edits,
          (r'<span style="opacity:\.5">v1204b</span>', '<span style="opacity:.5">v1204c</span>'), index_beta)
    patch('scan.html', 'scan.html' if prod else 'beta_scan_k816.html', scan_edits, (r'v1204b', 'v1204c'))
