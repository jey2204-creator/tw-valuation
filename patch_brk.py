#!/usr/bin/env python3
"""2026-12-01 美股站新增「🧓 波克夏 13F」主題（us/data/brk.json），跟道瓊 30 同款指數主題，排在道瓊後面（那斯達克 100 → 費半 → 道瓊 30 → 波克夏 13F → 低軌衛星…）。
權重＝13F 申報市值占比；細分欄前面加本季變化（🆕新買／⬆️加碼／⬇️減碼，持平不標）。非主題股由 fetch_us.py 補進 index_x.json。
用法：python3 patch_brk.py → us/index_test_brk.html；python3 patch_brk.py prod → 改 us/index.html
"""
import sys
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
s=open('us/index.html',encoding='utf-8').read()
def rep(old,new,n=1):
    global s
    assert s.count(old)==n,(s.count(old),old[:70]);s=s.replace(old,new)
rep("let SOX={w:{}},NDX={w:{}},DJI={w:{}},IXC=SOX;",
    "let SOX={w:{}},NDX={w:{}},DJI={w:{}},BRK={w:{}},IXC=SOX;\n"
    "const brkTheme=x=>ixTheme(BRK,'brk','🧓 波克夏 13F',x).map(t=>({...t,stocks:t.stocks.map(([u,r])=>[u,((BRK.chg||{})[u]?BRK.chg[u]+' ':'')+r])}));\n")
rep("  IXC=t.id==='ndx'?NDX:t.id==='dji'?DJI:SOX;","  IXC=t.id==='ndx'?NDX:t.id==='dji'?DJI:t.id==='brk'?BRK:SOX;")
rep("  g.unshift(...ixTheme(DJI,'dji','🏭 道瓊 30',{uso:true}));",
    "  g.unshift(...brkTheme({uso:true}));\n  g.unshift(...ixTheme(DJI,'dji','🏭 道瓊 30',{uso:true}));")
rep("那斯達克 100 → 費半 → 道瓊 30 → 低軌衛星…","那斯達克 100 → 費半 → 道瓊 30 → 波克夏 13F → 低軌衛星…")
rep("...ixTheme(DJI,'dji','🏭 道瓊 30',{}));","...ixTheme(DJI,'dji','🏭 道瓊 30',{}),...brkTheme({}));")
rep("const DEF_ORDER=['ndx','sox','dji',","const DEF_ORDER=['ndx','sox','dji','brk',")
# 摘要：權重標題改「持股權重」、加 13F 說明與警語
rep("return `<br>指數權重（${IXC.lbl","return `<br>${t.id==='brk'?'持股權重':'指數權重'}（${IXC.lbl")
rep("${t.id==='dji'?'⚠️ 道瓊是股價加權",
    "${t.id==='brk'?`📋 ${BRK.note||''}（${+BRK.filed.slice(5,7)}/${+BRK.filed.slice(8)} 申報，持股總值 ${fmt(BRK.total,0)} 億美元）<br>⚠️ 13F 是季末持股、晚 45 天才公布，看到的是 2～4 個月前的部位，不是即時訊號；波克夏現由 Greg Abel 任執行長，小部位不一定代表巴菲特本人看法；只含美股，不含日本商社等海外持股。`:t.id==='dji'?'⚠️ 道瓊是股價加權")
rep("${t.idx?t.id==='dji'?",
    "${t.idx?t.id==='brk'?'權重＝13F 申報市值 ÷ 全部持股市值（季末收盤計價，每季 13F 出來後手動改 brk.json）；Alphabet A＋C、Lennar A＋B、Liberty Live 兩系列合併成一列。細分欄前面的 🆕／⬆️／⬇️＝對比上一季的股數變化，沒標＝持平。':t.id==='dji'?")
rep("  try{const r=await fetch('data/dji.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)DJI=j}}catch(e){}",
    "  try{const r=await fetch('data/dji.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)DJI=j}}catch(e){}\n"
    "  try{const r=await fetch('data/brk.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)BRK=j}}catch(e){}")
rep("const ROLE={","const ROLE={OXY:'石油',MCO:'信評',CB:'產物保險',KHC:'食品',DAL:'航空',DVA:'洗腎服務',SIRI:'衛星廣播',KR:'超市',VRSN:'網域註冊',LLYVK:'演唱會（Live Nation）',ALLY:'車貸銀行',NYT:'新聞媒體',BSP:'軟體併購',NUE:'鋼鐵',LPX:'建材',COF:'信用卡銀行',M:'百貨',NVR:'住宅建商',JEF:'投資銀行',\n  ")
# 個股列：權重後面標本季變化（緊湊與一般模式都標）
rep("t.idx&&k!=='cap'&&soxW(id)!=null?fmt(soxW(id),2)+'%':","t.idx&&k!=='cap'&&soxW(id)!=null?fmt(soxW(id),2)+'%'+(t.id==='brk'&&(BRK.chg||{})[id]?' '+BRK.chg[id]:''):")
rep("<span class=\"cap\">權重 ${fmt(soxW(id),2)}%</span>`:''}","<span class=\"cap\">權重 ${fmt(soxW(id),2)}%${t.id==='brk'&&(BRK.chg||{})[id]?' '+BRK.chg[id]:''}</span>`:''}")
if prod:
    open('us/index.html','w',encoding='utf-8').write(s);print('prod ok');sys.exit()
s=s.replace('<title>','<title>[測試] ',1)
open('us/index_test_brk.html','w',encoding='utf-8').write(s);print('test ok')
