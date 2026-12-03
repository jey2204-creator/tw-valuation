#!/usr/bin/env python3
"""2026-12-04 🎯 00981A成份股：每日持股變化標記（方案 ②；世杰 05:30「②做給我看」）。
資料：data/a981.json 多了 prev（比較基準日）、stocks 第 4 格＝股數增減、nw（新進）、out（出清）——fetch_a981.py 每天跟前一個持股日比。
首頁主題頁：股名下方「權重15.61% ⬆736張」（加碼紅、減碼綠、🆕新進）＋說明多一行「🔁 12/4 對比 12/3：…」。
掃描頁：小卡 K 線左上角疊一個小標（加736張／減120張／新進），統計列多一行摘要。
用法：python3 patch_a981d.py       → beta_a981d.html＋beta_scan_a981d.html（網址加 ?demo 用示範數字看樣子；正式版沒有示範）
      python3 patch_a981d.py prod  → index.html＋scan.html
只能對 v1204a（index、scan）跑一次；頁尾換成 v1204b。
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


# 兩頁共用：張數字樣（1000 股＝1 張；不到 10 張留一位小數）
ZH = "const a9Zh=n=>{const z=Math.abs(n)/1000;return (z>=10?Math.round(z).toLocaleString('en-US'):(+z.toFixed(1)))+'張'};"
# beta 專用：?demo → 套一組示範數字（不是真的持股變化）
DEMO = ("function a981Demo(J){J.demo=true;J.prev='20261202';const D={'2383':1260000,'2454':715000,'3037':1104000,'3711':-820000,'2327':-1500000,'6805':300000,'2618':-2400000};"
        "J.nw=['8996'];J.out=[['2376',350000]];J.stocks=J.stocks.map(r=>[r[0],r[1],r[2],J.nw.includes(r[0])?null:(D[r[0]]||0)])}\n")

IDX_FN = (ZH + "\n"
          "function a981Tag(c,d){if(!A981.prev)return '';if((A981.nw||[]).includes(c))return ' <b style=\"color:var(--up)\">🆕新進</b>';"
          "return d>0?` <b style=\"color:var(--up)\">⬆${a9Zh(d)}</b>`:d<0?` <b style=\"color:var(--down)\">⬇${a9Zh(d)}</b>`:''}\n"
          "function a981Chg(){const J=A981,m=d=>`${+d.slice(4,6)}/${+d.slice(6)}`;if(!J.prev)return '<br>🔁 持股變化 (新進/加碼/減碼/出清) 從下一個持股日開始顯示。';\n"
          "  const up=J.stocks.filter(r=>r[3]>0).sort((a,b)=>b[3]-a[3]),dn=J.stocks.filter(r=>r[3]<0).sort((a,b)=>a[3]-b[3]),nw=J.nw||[],out=J.out||[];\n"
          "  const top=(v,s)=>v.slice(0,3).map(r=>`${nameOf(r[0])} ${s}${a9Zh(r[3])}`).join('、')+(v.length>3?'…':'');\n"
          "  if(!up.length&&!dn.length&&!nw.length&&!out.length)return `<br>🔁 ${m(J.asof)} 對比 ${m(J.prev)}：持股沒有變動。`;\n"
          "  return `<br>${J.demo?'<b style=\"color:var(--up)\">⚠️ 示範數字，不是真的持股變化</b><br>':''}🔁 <b>${m(J.asof)} 對比 ${m(J.prev)}</b>：`+[nw.length?`🆕 新進 <strong>${nw.map(nameOf).join('、')}</strong>`:'',out.length?`出清 <strong>${out.map(x=>nameOf(x[0])).join('、')}</strong>`:'',"
          "up.length?`<span style=\"color:var(--up)\">⬆ 加碼 ${up.length} 檔</span> (${top(up,'+')})`:'',dn.length?`<span style=\"color:var(--down)\">⬇ 減碼 ${dn.length} 檔</span> (${top(dn,'-')})`:''].filter(Boolean).join('・')"
          "+'。基金被申購變大時也會被動加碼。'}\n")
OLD_CHG = ("${(()=>{const c=A981.chg;if(!c||!c.d)return '';const U=d=>Date.UTC(+d.slice(0,4),+d.slice(4,6)-1,+d.slice(6));if((U(A981.asof)-U(c.d))/864e5>10)return '';"
           "const nm=a=>(a||[]).map(nameOf).join('、')||'無';return `<br>🔁 最近進出 ${+c.d.slice(4,6)}/${+c.d.slice(6)}：新進 <strong>${nm(c.in)}</strong>・出清 <strong>${nm(c.out)}</strong>`})()}")
A_FETCH = "if(r.ok)A981=await r.json()}catch(e){}\n"
index_edits = [
    ("function a981Theme(){", IDX_FN + "function a981Theme(){", 1),
    ("stocks:A981.stocks.map(([c,w])=>[c,w!=null?`權重${(+w).toFixed(2)}%`:''])}]}",
     "stocks:A981.stocks.map(([c,w,s,d])=>{const g=a981Tag(c,d),p=w!=null?`${(+w).toFixed(2)}%`:'';return [c,g?`<span style=\"white-space:nowrap\">${p}${g}</span>`:(p&&'權重'+p)]})}]}", 1),
    (OLD_CHG, "${a981Chg()}", 1),
]
index_beta = [
    (":'scan.html#'+encodeURIComponent(t.id);RANK=", ":(t.a981?'beta_scan_a981d.html'+(A981.demo?'?demo':'')+'#':'scan.html#')+encodeURIComponent(t.id);RANK=", 1),
    ("function a981Theme(){", DEMO + "function a981Theme(){", 1),
    (A_FETCH, "if(r.ok)A981=await r.json();if(A981&&/[?&]demo/.test(location.search))a981Demo(A981)}catch(e){}\n", 1),
]

SCAN_FN = (ZH + "\n"
           "// 00981A 持股變化（2026-12-04）：小卡 K 線左上角的小標＋統計列摘要；只在 🎯 00981A成份股 名單、做多那一面顯示\n"
           "const a9On=()=>cur&&cur.kind==='t'&&cur.id==='a981'&&window.A981J&&A981J.prev;\n"
           "function a9Tag(r){if(!a9On())return '';const x=A981J.stocks.find(s=>s[0]===r.c);if(!x)return '';if((A981J.nw||[]).includes(r.c))return '<span class=\"km-x\"><b style=\"color:var(--up)\">新進</b></span>';\n"
           "  return x[3]>0?`<span class=\"km-x\"><b style=\"color:var(--up)\">加${a9Zh(x[3])}</b></span>`:x[3]<0?`<span class=\"km-x\"><b style=\"color:var(--down)\">減${a9Zh(x[3])}</b></span>`:''}\n"
           "function a9Z(){if(!a9On())return '';const J=A981J,up=J.stocks.filter(r=>r[3]>0).length,dn=J.stocks.filter(r=>r[3]<0).length,nw=J.nw||[],out=J.out||[];\n"
           "  return `${J.demo?'<b style=\"color:var(--up)\">⚠️ 示範數字</b>・':''}🔁 ${md(J.asof)} 對比 ${md(J.prev)}：🆕 新進 <b>${nw.length}</b>・<span style=\"color:var(--up)\">⬆ 加碼 <b>${up}</b></span>・<span style=\"color:var(--down)\">⬇ 減碼 <b>${dn}</b></span>${out.length?'・出清 '+out.map(x=>esc(NAME[x[0]]||x[0])).join('、'):''}<br>`}\n")
scan_edits = [
    ("function shTag(r){", SCAN_FN + "function shTag(r){", 1),
    ("${sideS()?shTag(r):''}", "${sideS()?shTag(r):a9Tag(r)}", 1),
    ("const rz=ecBar()+rkZ();", "const rz=ecBar()+rkZ()+a9Z();", 1),
    ("  if(A981&&(A981.stocks||[]).length){const a=A981.asof||'',th=T.themes||[],", "  if(A981&&(A981.stocks||[]).length){window.A981J=A981;const a=A981.asof||'',th=T.themes||[],", 1),
]
scan_beta = [
    ("function shTag(r){", DEMO + "function shTag(r){", 1),
    ("{window.A981J=A981;const a=A981.asof||'',", "{if(/[?&]demo/.test(location.search))a981Demo(A981);window.A981J=A981;const a=A981.asof||'',", 1),
]

if __name__ == '__main__':
    patch('index.html', 'index.html' if prod else 'beta_a981d.html', index_edits,
          (r'<span style="opacity:\.5">v1204a</span>', '<span style="opacity:.5">v1204b</span>'), index_beta)
    patch('scan.html', 'scan.html' if prod else 'beta_scan_a981d.html', scan_edits, (r'v1204a', 'v1204b'), scan_beta)
