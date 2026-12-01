#!/usr/bin/env python3
"""2026-12-01 標普前 100 主題加「➕觀察」列：spx.json 的 obs 陣列（不在權重前 100 的股票）接在 100 檔後面，
標「➕觀察」、權重欄空白；主題中位數、財報動能、美−台落差、首頁主題表、權重統計都不算觀察列（itemsOf／sigOf／gapOf 排除 t.obs）。
掃描頁：觀察列接在最後，權重標籤改成「觀察」。
用法：python3 patch_spxobs.py → us/index_test_spxobs.html、us/scan_test_spxobs.html；python3 patch_spxobs.py prod → 改 us/index.html、us/scan.html
"""
import sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'


def patch(path, reps):
    s = open(path, encoding='utf-8').read()
    for old, new, *n in reps:
        n = n[0] if n else 1
        assert s.count(old) == n, (path, s.count(old), old[:70])
        s = s.replace(old, new)
    return s


OBS = "(t.obs&&t.obs.has(x[0]))"
idx = patch('us/index.html', [
    ("const itemsOf=t=>t.stocks.map(([id])=>stockOf(id));",
     "const notObs=t=>x=>!(t.obs&&t.obs.has(x[0]));   // 觀察列（標普前 100 的 ➕觀察）不算進主題統計\n"
     "const itemsOf=t=>t.stocks.filter(notObs(t)).map(([id])=>stockOf(id));\n"
     "const spxTheme=x=>ixTheme(SPX,'spx','🗽 標普前 100',x).map(t=>({...t,stocks:[...t.stocks,...(SPX.obs||[]).filter(u=>SPX.w[u]==null).map(u=>[u,ROLE[u]||''])],obs:new Set(SPX.obs||[])}));"),
    ("...ixTheme(SPX,'spx','🗽 標普前 100',{uso:true})", "...spxTheme({uso:true})"),
    ("...ixTheme(SPX,'spx','🗽 標普前 100',{})", "...spxTheme({})"),
    ("function sigOf(t){const ids=t.stocks.map(x=>x[0]),", "function sigOf(t){const ids=t.stocks.filter(notObs(t)).map(x=>x[0]),"),
    ("function gapOf(t){const u=t.stocks.map(x=>M1[x[0]])", "function gapOf(t){const u=t.stocks.filter(notObs(t)).map(x=>M1[x[0]])"),
    # 緊湊模式第 2 行、完整模式名稱下：觀察列標「➕觀察」
    ("sv=k==='sal'&&sal(id,'med')!=null?'薪'+salK(sal(id,'med')).replace('≈',''):t.idx&&k!=='cap'",
     "sv=k==='sal'&&sal(id,'med')!=null?'薪'+salK(sal(id,'med')).replace('≈',''):t.obs&&t.obs.has(id)&&k!=='cap'?'➕觀察':t.idx&&k!=='cap'"),
    ("${t.idx&&soxW(id)!=null?`<span class=\"cap\">權重 ${fmt(soxW(id),2)}%",
     "${t.obs&&t.obs.has(id)?'<span class=\"cap\">➕觀察</span>':''}${t.idx&&soxW(id)!=null?`<span class=\"cap\">權重 ${fmt(soxW(id),2)}%"),
    ("t.id==='spx'?`⚠️ 前 100 檔占整個標普 500 約 ${fmt(SPX.tot||0,0)}%，",
     "t.id==='spx'?`${t.obs&&t.obs.size?`➕觀察 ${t.stocks.length-it.length} 檔（不在權重前 100）列在最後，不算進上面的中位數、權重與上漲家數。<br>`:''}⚠️ 前 100 檔占整個標普 500 約 ${fmt(SPX.tot||0,0)}%，"),
])
scan = patch('us/scan.html', [
    ("    const k=Object.keys(W).sort((a,b)=>W[b]-W[a]);return k.length?[{id,name:J.name&&id==='brk'?J.name:name,stocks:k,w:W,idx:true,uso:true}]:[]};",
     "    const k=Object.keys(W).sort((a,b)=>W[b]-W[a]),ob=(J.obs||[]).filter(u=>W[u]==null);   // obs＝觀察列（標普前 100），接在最後\n"
     "    return k.length?[{id,name:J.name&&id==='brk'?J.name:name,stocks:[...k,...ob],w:W,obs:new Set(ob),idx:true,uso:true}]:[]};"),
    ("function wtag(r){return cur.w&&",
     "function wtag(r){if(cur.obs&&cur.obs.has(r.c))return '<span class=\"tg o\" title=\"不在權重前 100，觀察名單\">觀察</span>';return cur.w&&"),
])
if prod:
    open('us/index.html', 'w', encoding='utf-8').write(idx)
    open('us/scan.html', 'w', encoding='utf-8').write(scan)
    print('prod ok'); sys.exit()
idx = idx.replace('<title>', '<title>[測試] ', 1).replace("scan.html#", "scan_test_spxobs.html#")
scan = scan.replace('<title>', '<title>[測試] ', 1).replace("const IDXP='index.html';", "const IDXP='index_test_spxobs.html';")
open('us/index_test_spxobs.html', 'w', encoding='utf-8').write(idx)
open('us/scan_test_spxobs.html', 'w', encoding='utf-8').write(scan)
print('test ok')
