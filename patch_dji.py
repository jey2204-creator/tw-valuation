#!/usr/bin/env python3
"""2026-12-01 美股站新增「🏭 道瓊 30」指數主題（us/data/dji.json），跟那斯達克 100／費半同款，排在費半後面（那斯達克 100 → 費半 → 道瓊 30 → 低軌衛星…）。
道瓊是股價加權：權重＝股價 ÷ 30 檔股價合計，前端依最新收盤自動算（dji.json 的 pw:true）。18 檔不在任何主題的由 fetch_us.py 補進 index_x.json。
用法：python3 patch_dji.py → us/index_test_dji.html（us/index_test.html 留給待驗收的 DELL）；python3 patch_dji.py prod → 改 us/index.html
"""
import sys
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
s=open('us/index.html',encoding='utf-8').read()
def rep(old,new,n=1):
    global s
    assert s.count(old)==n,(s.count(old),old[:70]);s=s.replace(old,new)
rep("let SOX={w:{}},NDX={w:{}},IXC=SOX;","let SOX={w:{}},NDX={w:{}},DJI={w:{}},IXC=SOX;")
rep("  IXC=t.id==='ndx'?NDX:SOX;","  IXC=t.id==='ndx'?NDX:t.id==='dji'?DJI:SOX;")
rep("  { const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.unshift(",
    "  g.unshift(...ixTheme(DJI,'dji','🏭 道瓊 30',{uso:true}));\n  { const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.unshift(")
rep("指數主題排在台股同步主題最前面：那斯達克 100 → 費半 → 低軌衛星…","指數主題排在台股同步主題最前面：那斯達克 100 → 費半 → 道瓊 30 → 低軌衛星…")
rep("  g.push(...ixTheme(NDX,'ndx','📈 那斯達克 100',{}));","  g.push(...ixTheme(NDX,'ndx','📈 那斯達克 100',{}),...ixTheme(DJI,'dji','🏭 道瓊 30',{}));")
rep("const DEF_ORDER=['ndx','sox',","const DEF_ORDER=['ndx','sox','dji',")
# 摘要警語與頁尾權重說明
rep("${t.id==='ndx'?`⚠️ ${ids.length} 個代號","${t.id==='dji'?'⚠️ 道瓊是股價加權：股價高的（例如 GS、CAT）權重大，跟公司市值大小無關；30 檔橫跨金融、消費、醫療、工業，上面的本益比／PEG 中位數只當參考，估值請回各產業主題看。':t.id==='ndx'?`⚠️ ${ids.length} 個代號")
rep("${t.idx?`權重＝${IXC.lbl?","${t.idx?t.id==='dji'?'權重＝股價 ÷ 30 檔股價合計（道瓊是股價加權，依最新收盤自動算，不必手動更新；換股才要改 dji.json）。':`權重＝${IXC.lbl?")
# 載入 dji.json；IDX 都到齊後依收盤算股價權重
rep("  try{const r=await fetch('data/ndx.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)NDX=j}}catch(e){}",
    "  try{const r=await fetch('data/ndx.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)NDX=j}}catch(e){}\n"
    "  try{const r=await fetch('data/dji.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)DJI=j}}catch(e){}")
rep("(await r.json()).forEach(s=>{if(!h.has(s.id))IDX.push({...s,x:1})})}}catch(e){}",
    "(await r.json()).forEach(s=>{if(!h.has(s.id))IDX.push({...s,x:1})})}}catch(e){}\n"
    "  if(DJI.pw){const c=Object.keys(DJI.w).map(id=>[id,stockOf(id).close]).filter(x=>x[1]>0),sm=c.reduce((a,x)=>a+x[1],0);if(sm&&c.length===Object.keys(DJI.w).length)DJI.w=Object.fromEntries(c.map(([id,p])=>[id,p/sm*100]))}   // 道瓊股價加權：權重＝股價÷30 檔合計（有缺收盤就沿用 dji.json）")
rep("const ROLE={","const ROLE={GS:'投資銀行',CAT:'工程機械',HD:'居家修繕零售',AXP:'信用卡',SHW:'塗料',UNH:'健康保險',V:'支付網路',MCD:'速食連鎖',TRV:'產物保險',BA:'飛機製造',JNJ:'製藥／醫材',CVX:'石油',MMM:'工業多角化',PG:'日用品',DIS:'娛樂媒體',MRK:'製藥',KO:'飲料',NKE:'運動用品',\n  ")
if prod:
    open('us/index.html','w',encoding='utf-8').write(s);print('prod ok');sys.exit()
s=s.replace('<title>','<title>[測試] ',1)
open('us/index_test_dji.html','w',encoding='utf-8').write(s);print('test ok')
