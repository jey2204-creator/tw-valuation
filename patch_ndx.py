#!/usr/bin/env python3
"""2026-11-30 美股站新增「📈 那斯達克 100」指數主題（101 個代號，us/data/ndx.json 權重表），跟費半同款：可跟產業主題重疊、主題頁多權重欄。
67 檔不屬於任何產業主題的成份股由 fetch_us.py 每日追蹤、另存 us/data/index_x.json（指數成份補檔）：
前端併進 IDX 並標 x:1 → 有股價／本益比／K 線，但首頁財報卡、財報公布日、美−台落差不算它們（只看產業主題股）。
用法：python3 patch_ndx.py → us/index_test_ndx.html（us/index_test.html 留給還在驗收的 DELL 財報測試頁）；python3 patch_ndx.py prod → 改 us/index.html
"""
import sys
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
s=open('us/index.html',encoding='utf-8').read()
def rep(old,new,n=1):
    global s
    assert s.count(old)==n,(s.count(old),old[:70]);s=s.replace(old,new)
# 權重表：IXC＝目前主題頁用的那份（費半或那斯達克 100）
rep("let SOX={w:{}};const soxW=id=>SOX.w[id];","let SOX={w:{}},NDX={w:{}},IXC=SOX;const soxW=id=>IXC.w[id];\nconst ixTheme=(J,id,name,x)=>{const k=Object.keys(J.w).sort((a,b)=>J.w[b]-J.w[a]);return k.length?[{id,name,stocks:k.map(u=>[u,ROLE[u]||'']),tw:[],dem:false,idx:true,...x}]:[]};")
rep("  const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.push({id:'sox',name:'🏛️ 費城半導體',stocks:sw.map(u=>[u,ROLE[u]||'']),tw:[],dem:false,idx:true,uso:true});",
    "  g.push(...ixTheme(NDX,'ndx','📈 那斯達克 100',{uso:true}));\n  const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.push({id:'sox',name:'🏛️ 費城半導體',stocks:sw.map(u=>[u,ROLE[u]||'']),tw:[],dem:false,idx:true,uso:true});")
rep("  const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.push({id:'sox',name:'🏛️ 費城半導體',stocks:sw.map(u=>[u,ROLE[u]||'']),tw:[],dem:false,idx:true});",
    "  g.push(...ixTheme(NDX,'ndx','📈 那斯達克 100',{}));\n  const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.push({id:'sox',name:'🏛️ 費城半導體',stocks:sw.map(u=>[u,ROLE[u]||'']),tw:[],dem:false,idx:true});")
rep("const DEF_ORDER=['sox',","const DEF_ORDER=['ndx','sox',")
# 主題頁：先決定用哪份權重
rep("  document.title=`${t.name.replace(/^\\S+\\s/,'')} 美股估值看板`;$('tName').textContent=t.name;","  IXC=t.id==='ndx'?NDX:SOX;\n  document.title=`${t.name.replace(/^\\S+\\s/,'')} 美股估值看板`;$('tName').textContent=t.name;")
rep("指數權重（Nasdaq ${SOX.asof?+SOX.asof.slice(5,7)+'/'+ +SOX.asof.slice(8):''}）","指數權重（${IXC.lbl||'Nasdaq '+(IXC.asof?+IXC.asof.slice(5,7)+'/'+ +IXC.asof.slice(8):'')}）")
rep("⚠️ 30 檔混了 AI、類比、設備、代工不同循環，上面的本益比／PEG 中位數只當參考；估值請回各產業主題看。",
    "${t.id==='ndx'?`⚠️ ${ids.length} 個代號橫跨科技、消費、生技、公用事業，上面的本益比／PEG 中位數只當參考；這頁看的是權重股誰在帶、上漲家數夠不夠廣，估值請回各產業主題看。`:'⚠️ 30 檔混了 AI、類比、設備、代工不同循環，上面的本益比／PEG 中位數只當參考；估值請回各產業主題看。'}")
rep("權重＝Nasdaq 公布的指數權重（${SOX.asof||''}，手動更新）。","權重＝${IXC.lbl?'指數權重（'+IXC.lbl+'，':'Nasdaq 公布的指數權重（'+(IXC.asof||'')+'，'}手動更新）。")
# 載入：ndx.json＋指數成份補檔 index_x.json（併進 IDX、標 x:1）
rep("  try{const r=await fetch('data/sox.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)SOX=j}}catch(e){}",
    "  try{const r=await fetch('data/sox.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)SOX=j}}catch(e){}\n"
    "  try{const r=await fetch('data/ndx.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)NDX=j}}catch(e){}\n"
    "  try{const r=await fetch('data/index_x.json?t='+Date.now());if(r.ok){const h=new Set(IDX.map(s=>s.id));(await r.json()).forEach(s=>{if(!h.has(s.id))IDX.push({...s,x:1})})}}catch(e){}   // 指數成份補檔：有完整數字，但不算進財報卡與美−台落差")
rep("const hot=new Set(IDX.map(s=>s.id))","const hot=new Set(IDX.filter(s=>!s.x).map(s=>s.id))",2)
rep("loadTw(),...IDX.map(s=>getO(s.id)","loadTw(),...IDX.filter(s=>!s.x).map(s=>getO(s.id)")
# 67 檔補檔的細分標籤
rep("const ROLE={","const ROLE={AAPL:'iPhone／服務',TSLA:'電動車／機器人',WMT:'量販零售',GOOG:'Google（C 股）',COST:'會員制量販',PANW:'資安平台',NFLX:'串流影音',AMGN:'生技製藥',CRWD:'端點資安',GILD:'生技製藥',PEP:'飲料零食',TMUS:'電信',SHOP:'電商平台',VRTX:'生技製藥',ADP:'薪資服務',SBUX:'咖啡連鎖',BKNG:'線上訂房',STX:'硬碟 HDD',MAR:'飯店',WDC:'硬碟 HDD',ADBE:'創意軟體',REGN:'生技製藥',CSX:'鐵路貨運',INTU:'財稅軟體',FTNT:'網路資安',MNST:'能量飲料',CTAS:'制服租賃',MRNA:'mRNA 疫苗',CMCSA:'有線電視／寬頻',CDNS:'EDA',SNPS:'EDA／IP',MDLZ:'零食',ABNB:'短租平台',MELI:'拉美電商',ORLY:'汽車零件零售',ROST:'折扣零售',HON:'工業自動化',AEP:'電力公用事業',DASH:'外送平台',FAST:'工業扣件通路',DDOG:'雲端監控',PCAR:'重型卡車',IDXX:'動物診斷',ADSK:'設計軟體',PDD:'中國電商',HONA:'航太（漢威分拆）',FANG:'頁岩油',CCEP:'可樂裝瓶',XEL:'電力公用事業',PYPL:'線上支付',KDP:'飲料',BKR:'油田服務',EXC:'電力公用事業',ROP:'工業軟體',FER:'基建／收費公路',TTWO:'遊戲',TRI:'資訊服務',PAYX:'薪資服務',MSTR:'比特幣持有',WDAY:'人資軟體',GEHC:'醫療影像',ODFL:'零擔貨運',DXCM:'血糖監測',CPRT:'事故車拍賣',NBIS:'AI 雲端（Neocloud）',AXON:'執法科技',ALNY:'RNAi 製藥',\n  ")
if prod:
    open('us/index.html','w',encoding='utf-8').write(s);print('prod ok');sys.exit()
s=s.replace('<title>','<title>[測試] ',1)
open('us/index_test_ndx.html','w',encoding='utf-8').write(s);print('test ok')
