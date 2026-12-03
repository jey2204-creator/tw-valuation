#!/usr/bin/env python3
"""2026-12-04 自動主題「🎯 00981A成份股」（首頁產業主題表接在 🏆 0050成份股 後面＋掃描頁同名名單）。
世杰 04:36「我想看00981A成份股」→ 05:14 選「照 ① 出 beta」（比照 0050 做自動主題；② 每日持股變化標記、③ 任意 ETF 查成份股沒選）。
資料：data/a981.json（fetch_a981.py，a981.yml 每個交易日抓；成份股已依權重由大到小排好）。
用法：python3 patch_a981.py       → beta_a981.html＋beta_scan_a981.html
      python3 patch_a981.py prod  → index.html＋scan.html
只能對舊版（index v1203b、scan v1203c）跑一次；頁尾版本換成 v1204a。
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


A981T = ("// ---- 00981A 成份股自動主題（2026-12-04）：data/a981.json 由 a981.yml 每個交易日抓；成份股已依權重由大到小排好，備註＝權重\n"
         "function a981Theme(){if(!A981||!(A981.stocks||[]).length)return [];const a=A981.asof||'',md=a?`${+a.slice(4,6)}/${+a.slice(6)}`:'';\n"
         "  return [{id:'a981',name:`🎯 00981A成份股${md?` (${md})`:''}`,auto:true,a981:true,desc:'主動統一台股增長 (00981A) 目前持有的股票，依權重由大到小排序',stocks:A981.stocks.map(([c,w])=>[c,w!=null?`權重${(+w).toFixed(2)}%`:''])}]}\n")
A981SUM = ("  else if(t.a981)$('tSum').innerHTML=`<span class=\"asof\">🔄 持股日 ${A981.asof.slice(0,4)}/${A981.asof.slice(4,6)}/${A981.asof.slice(6)}・每個交易日自動更新</span><br>"
           "主動統一台股增長 (00981A) 的持股，依權重排序；股票合計 ${A981.tot!=null?(+A981.tot).toFixed(2)+'%':'—'}${A981.fut?`、台指期 ${(+A981.fut).toFixed(2)}%`:''}。"
           "<b>持股是前一個交易日的，不是即時</b>。"
           "${(()=>{const n=A981.stocks.filter(x=>x[1]!=null&&+x[1]<0.01).length;return n?`權重 0.00% 的 ${n} 檔只持有幾張。`:''})()}"
           "中位數不等於 00981A 本身的表現。"
           "${(()=>{const c=A981.chg;if(!c||!c.d)return '';const U=d=>Date.UTC(+d.slice(0,4),+d.slice(4,6)-1,+d.slice(6));if((U(A981.asof)-U(c.d))/864e5>10)return '';"
           "const nm=a=>(a||[]).map(nameOf).join('、')||'無';return `<br>🔁 最近進出 ${+c.d.slice(4,6)}/${+c.d.slice(6)}：新進 <strong>${nm(c.in)}</strong>・出清 <strong>${nm(c.out)}</strong>`})()}<br>`+$('tSum').innerHTML;\n")

index_edits = [
    ("const AUTO_IDS=['etf','e50','hp50',", "const AUTO_IDS=['etf','e50','a981','hp50',", 1),
    ("let E50=null,HP50=null,ETFJ=null;", "let E50=null,HP50=null,ETFJ=null,A981=null;", 1),
    ("id==='e50'||id==='hp50'||id==='etf';", "id==='e50'||id==='a981'||id==='hp50'||id==='etf';", 1),
    ("// ---- 高價股前50 自動主題（2026-11-21）", A981T + "// ---- 高價股前50 自動主題（2026-11-21）", 1),
    ("...e50Theme(),...hp50Theme()", "...e50Theme(),...a981Theme(),...hp50Theme()", 2),
    ("  else if(t.hp50)$('tSum').innerHTML=", A981SUM + "  else if(t.hp50)$('tSum').innerHTML=", 1),
    # 手機有手動排過主題順序時：00981A 接在 0050 後面（高價股前50 往後推一格）
    ("  if(c.order.length&&!c.order.includes('etf')&&ids.includes('etf')){",
     "  if(c.order.length&&!c.order.includes('a981')&&ids.includes('a981')){ids.splice(ids.indexOf('a981'),1);const k=ids.indexOf('e50');ids.splice(k<0?0:k+1,0,'a981')}   // 2026-12-04：00981A成份股 接在 0050 後面\n"
     "  if(c.order.length&&!c.order.includes('etf')&&ids.includes('etf')){", 1),
    ("t.e50?'・換股時自動更新':", "t.a981?'・持股每日自動更新':t.e50?'・換股時自動更新':", 1),
    ("  try{const r=await fetch('data/e50.json?t='+Math.floor(Date.now()/3e5));if(r.ok)E50=await r.json()}catch(e){}\n",
     "  try{const r=await fetch('data/e50.json?t='+Math.floor(Date.now()/3e5));if(r.ok)E50=await r.json()}catch(e){}\n"
     "  try{const r=await fetch('data/a981.json?t='+Math.floor(Date.now()/3e5));if(r.ok)A981=await r.json()}catch(e){}\n", 1),
]
index_beta = [(":'scan.html#'+encodeURIComponent(t.id);RANK=", ":(t.a981?'beta_scan_a981.html#':'scan.html#')+encodeURIComponent(t.id);RANK=", 1)]

scan_edits = [
    ("const AUTO_IDS=['etf','e50','hp50',", "const AUTO_IDS=['etf','e50','a981','hp50',", 1),
    ("  const [ETFJ,HP50,E50,AJ0,L,T,TOP,NT0,PV]=await Promise.all([",
     "  const [A981,ETFJ,HP50,E50,AJ0,L,T,TOP,NT0,PV]=await Promise.all([fetch('data/a981.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null),", 1),
    # 排在 0050 後面、高價股前50 前面（放在 hp50 那行之後插入，才會落在兩者中間）
    ("stocks:HP50.stocks.map(x=>[x[0],''])});T.themes=th}\n",
     "stocks:HP50.stocks.map(x=>[x[0],''])});T.themes=th}\n"
     "  // 00981A 成份股（2026-12-04，與首頁同一份 data/a981.json，已依權重排好）：當一般主題處理，「榜序」＝權重由大到小\n"
     "  if(A981&&(A981.stocks||[]).length){const a=A981.asof||'',th=T.themes||[],k=th.findIndex(t=>t.id==='e50');th.splice(k+1,0,{id:'a981',name:`🎯 00981A成份股${a?` (${+a.slice(4,6)}/${+a.slice(6)})`:''}`,stocks:A981.stocks.map(x=>[x[0],''])});T.themes=th}\n", 1),
    ("t.id==='e50'||t.id==='hp50'||t.id==='fire'||", "t.id==='e50'||t.id==='a981'||t.id==='hp50'||t.id==='fire'||", 1),
    ("(sel.id==='e50'||sel.id==='hp50'||sel.id==='etf')", "(sel.id==='e50'||sel.id==='a981'||sel.id==='hp50'||sel.id==='etf')", 1),
]

if __name__ == '__main__':
    patch('index.html', 'index.html' if prod else 'beta_a981.html', index_edits,
          (r'<span style="opacity:\.5">v1203b</span>', '<span style="opacity:.5">v1204a</span>'), index_beta)
    patch('scan.html', 'scan.html' if prod else 'beta_scan_a981.html', scan_edits, (r'v1203c', 'v1204a'))
