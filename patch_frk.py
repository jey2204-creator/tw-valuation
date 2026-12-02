#!/usr/bin/env python3
"""掃描頁加「💵 外資買超前50／💸 外資賣超前50」＋首頁「🌐 外資 ETF」列加「買 › 賣 ›」（2026-12-02）
用法：python3 patch_frk.py beta   → scan.html→beta_scan_frk.html、index.html→beta_frk.html
      python3 patch_frk.py prod   → 直接改 scan.html、index.html（搬正式版）
資料：data/frk.json（fetch_frk.py；不另外抓，用 data/hist 的三大法人＋data/fetf 的 ETF 三大法人算；近 20 個交易日）。
世杰 12/2 19:34 定：預設依金額排、另加「股本%」切換鈕、要含 ETF、首頁入口放「🌐 外資 ETF」那列。
網頁把 frk.json 併到 rank.json 的 hist[日期][L|O].fb／fn（金額）與 fbp／fnp（股本%），沿用排行那一套
（日期選單、合 市 櫃、🆕 新上榜、連 N 天上榜、K 棒標上榜日）；賣超的值存成正數（賣越多越大）方便合併排序。
進「💸 外資賣超前50」自動切到「空」（跟 📉 投信賣超前20 同一個機制）。
"""
import sys
mode = sys.argv[1]
assert mode in ('beta', 'prod')
SCAN_DST = 'scan.html' if mode == 'prod' else 'beta_scan_frk.html'
HOME_DST = 'index.html' if mode == 'prod' else 'beta_frk.html'


def patch(src, dst, edits):
    s = open(src, encoding='utf-8').read()
    for old, new in edits:
        assert s.count(old) == 1, (src, s.count(old), old[:90])
        s = s.replace(old, new)
    if dst.startswith('beta') and s.count('<title>') == 1 and '[beta]' not in s:
        s = s.replace('<title>', '<title>[beta] ')
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)


FETCH = "SKP=fetch('data/srk.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null);"
SR_THEME = "THEMES.splice(k>=0?k+1:at+2,0,{id:'srtop',name:`🩳 券資比前50 (${md(SDAYS[0])})`,stocks:rkList('s',SDAYS[0]).map(x=>[x[0],''])})}}}"
NUM = "(x>=10?Math.round(x):x>=1?x.toFixed(1):x.toFixed(2))"

scan = [
    ("let SDAYS=[];const RKEY={vtop:'v',qtop:'q',ttop:'t',srtop:'s'},",
     "let SDAYS=[],QDAYS=[],FRM='a';const isQ=k=>k==='fb'||k==='fn',RKEY={vtop:'v',qtop:'q',ttop:'t',srtop:'s',fbtop:'fb',fstop:'fn'},"),
    (FETCH, FETCH[:-1] + ",QKP=fetch('data/frk.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null);"),
    # 併進 rank.json 的 hist；ETF 名稱與 K 線（rank.json 的 xk 沒有的）一起補
    ("    let at=0;while(at<THEMES.length&&(THEMES[at].id==='_fav'||THEMES[at].id==='fire'))at++;",
     "    {const qj=await QKP;if(qj&&qj.d&&qj.days&&qj.days.length){QDAYS=qj.days.filter(d=>qj.d[d]);try{if(localStorage.getItem('scanFrM')==='p')FRM='p'}catch(e){}\n"
     "      Object.entries(qj.nm||{}).forEach(([c,[n,m]])=>{if(!NAME[c]){NAME[c]=n;MKT[c]=m}});\n"
     "      if(qj.xk&&qj.xk.days&&qj.xk.days.length){const S=SHARD['00']||(SHARD['00']={days:qj.xk.days,d:{}}),ix=Object.fromEntries(qj.xk.days.map((d,i)=>[d,i]));Object.entries(qj.xk.d||{}).forEach(([c,a])=>{if(!S.d[c])S.d[c]=S.days.map(d=>{const r=a[ix[d]];return r?[r[0],r[1],null,null,null,null,null,null,r[2],r[3],r[4],null]:null})})}\n"
     "      QDAYS.forEach(d=>{const h=RK.hist[d]||(RK.hist[d]={L:{},O:{}});['L','O'].forEach(m=>{const q=qj.d[d][m]||{},r=q.r||{},o=h[m]=h[m]||{};o.fb=(q.b||[]).map(c=>[c,r[c][0]]);o.fn=(q.n||[]).map(c=>[c,-r[c][0]]);o.fbp=(q.bp||[]).map(c=>[c,r[c][2]]);o.fnp=(q.np||[]).map(c=>[c,-r[c][2]]);(window.QRX=window.QRX||{})[d+m]=r})})}}\n"
     "    let at=0;while(at<THEMES.length&&(THEMES[at].id==='_fav'||THEMES[at].id==='fire'))at++;"),
    (SR_THEME, SR_THEME[:-2] +
     "\n    if(QDAYS.length){const k=Math.max(...['qtop','ttop','srtop'].map(i=>THEMES.findIndex(t=>t.id===i)));THEMES.splice(k+1,0,{id:'fbtop',name:`💵 外資買超前50 (${md(QDAYS[0])})`,stocks:rkList('fb',QDAYS[0]).map(x=>[x[0],''])},{id:'fstop',name:`💸 外資賣超前50 (${md(QDAYS[0])})`,stocks:rkList('fn',QDAYS[0]).map(x=>[x[0],''])})}}}"),
    ("t:'🔄 週轉率前50',s:'🩳 券資比前50'}", "t:'🔄 週轉率前50',s:'🩳 券資比前50',fb:'💵 外資買超前50',fn:'💸 外資賣超前50'}"),
    ("s:'#0e8f83'};let TOPK", "s:'#0e8f83',fb:'var(--up)',fn:'var(--down)'};let TOPK"),
    ("const g=m=>{const o=h[m]||{};return RKE||k==='t'||k==='s'?", "const g=m=>{const o=h[m]||{};if(isQ(k))return o[k+(FRM==='p'?'p':'')]||[];return RKE||k==='t'||k==='s'?"),
    ("const key=k+RKM+(RKE?1:0)+D;", "const key=k+RKM+(RKE?1:0)+(isQ(k)?FRM:'')+D;"),
    ("const rkFmt=(k,x)=>k==='s'?", f"const rkFmt=(k,x)=>isQ(k)?{NUM}+(FRM==='p'?'%':'億'):k==='s'?"),
    ("function rkHist(id,D){const k=RKEY[id],ds=(k==='s'?SDAYS:RDAYS).filter(d=>d<=D),",
     "function rkHist(id,D){const k=RKEY[id],ds=(k==='s'?SDAYS:isQ(k)?QDAYS:RDAYS).filter(d=>d<=D),"),
    ("  if(k==='s'){if(!SHT)shLoad()",
     "  if(isQ(k)){const X=m=>(window.QRX||{})[D+m]||{},B=k==='fb',sg=v=>v>0?'+':'';\n"
     "    return rkList(k,D).map(([c,x],i)=>{const n=stk(c),e=X('L')[c]||X('O')[c]||[],amt=e[0]||0,lots=e[1]||0,pc=e[2],cb=e[3]||0,a=Math.abs(amt);\n"
     "      return {c,k,n,rank:i+1,x,amt,lots,pc,cb,val:rkFmt(k,x),r:`${md(D)} ${RMN[RKM]}外資${B?'買':'賣'}超${FRM==='p'?'佔股本':'金額'}第 ${i+1} 名・${sg(amt)}${fmt(amt,a>=100?0:a>=1?1:2)} 億 (${sg(lots)}${fmt(lots)} 張${pc!=null?'・佔股本 '+sg(pc)+pc.toFixed(2)+'%':''})・外資連${cb>0?'買':'賣'} ${Math.abs(cb)} 天・連續 ${n} 天上榜${/^00/.test(c)?'・ETF':''}`}})}\n"
     "  if(k==='s'){if(!SHT)shLoad()"),
    ("if(RK&&(TOPK==='v'||TOPK==='q'||TOPK==='t'||TOPK==='s'))(TOPK==='s'?SDAYS:RDAYS).forEach",
     "if(RK&&(TOPK==='v'||TOPK==='q'||TOPK==='t'||TOPK==='s'||isQ(TOPK)))(TOPK==='s'?SDAYS:isQ(TOPK)?QDAYS:RDAYS).forEach"),
    # 日期選單只列有外資資料的日子
    ("isS=isR&&sel.id==='srtop',DAYS=isF?FDAYS:isS?SDAYS:isR?RDAYS:", "isS=isR&&sel.id==='srtop',isQL=isR&&isQ(RKEY[sel.id]),DAYS=isF?FDAYS:isS?SDAYS:isQL?QDAYS:isR?RDAYS:"),
    ("D0=(isF?FDAYS[0]:isS?SDAYS[0]:isR?RDAYS[0]:", "D0=(isF?FDAYS[0]:isS?SDAYS[0]:isQL?QDAYS[0]:isR?RDAYS[0]:"),
    ("||((isT||isS)&&!DAYS.includes(NDATE)))NDATE=D0;", "||((isT||isS||isQL)&&!DAYS.includes(NDATE)))NDATE=D0;"),
    ("${isS?'券資比':'排行'}</option>", "${isS?'券資比':isQL?'外資':'排行'}</option>"),
    # 進外資賣超名單自動切到「空」
    ("const a=sel.kind==='t'&&sel.id==='isell',b=!!cur&&cur.kind==='t'&&cur.id==='isell';",
     "const a=sel.kind==='t'&&(sel.id==='isell'||sel.id==='fstop'),b=!!cur&&cur.kind==='t'&&(cur.id==='isell'||cur.id==='fstop');"),
    # 統計列＋「依 金額 股本%」切換鈕
    ("function rkZ(){if(PMAP&&TOPK==='s'){",
     "function rkZ(){if(PMAP&&isQ(TOPK)){const v=Object.values(PMAP),o=v.filter(x=>MKT[x.c]==='上櫃').length,e=v.filter(x=>/^00/.test(x.c)).length,sum=v.reduce((a,x)=>a+(x.amt||0),0),B=TOPK==='fb';\n"
     "    return `${B?'💵':'💸'} 前${v.length}・<b>${RMN[RKM]}</b> (市${v.length-o}・櫃${o})<button id=\"frM\" title=\"排行依據：金額 (買賣超股數×收盤) 或佔股本% (點哪個字就選哪個)\">依 <i data-fm=\"a\" class=\"${FRM==='p'?'':'on'}\">金額</i><i data-fm=\"p\" class=\"${FRM==='p'?'on':''}\">股本%</i></button>${FRM==='p'?'≥0.5億・不含ETF':`ETF <b>${e}</b> 檔`}・🆕 新上榜 <b>${v.filter(x=>x.n===1).length}</b>・合計 <b class=\"${B?'up':'dn'}\">${sum>0?'+':''}${fmt(sum,0)}</b> 億<br>`}\n"
     "  if(PMAP&&TOPK==='s'){"),
    ("if(e.target.closest('#rkE')){RKE=!RKE;",
     "{const f=e.target.closest('#frM');if(f){const t=e.target.closest('i[data-fm]'),v=t?t.dataset.fm:FRM==='p'?'a':'p';if(v!==FRM){FRM=v;try{localStorage.setItem('scanFrM',FRM)}catch(x){}pick(cur)}return}}if(e.target.closest('#rkE')){RKE=!RKE;"),
    (".cnt button#rkE{", ".cnt button#rkE,.cnt button#frM{"),
    (".cnt button#rkE i{", ".cnt button#rkE i,.cnt button#frM i{"),
    (".cnt button#rkE i.on{", ".cnt button#rkE i.on,.cnt button#frM i.on{"),
    # 放大卡
    ("(nm.k==='s'?srEx(nm):'')", "(nm.k==='s'?srEx(nm):'')+(isQ(nm.k)&&nm.cb?'・外資連'+(nm.cb>0?'買':'賣')+Math.abs(nm.cb)+'天':'')"),
    # K 棒底下的上榜日小點
    ("(k==='s'?'#0e8f83':k==='t'?'#8a63d2':css(", "(k==='fb'?css('--up'):k==='fn'?css('--down'):k==='s'?'#0e8f83':k==='t'?'#8a63d2':css("),
    ("<b>🩳 券資比前50</b>＝",
     "<b>💵 外資買超前50 / 💸 外資賣超前50</b>＝外資 (外陸資，不含外資自營商) 當天買賣超最多的 50 檔，含 ETF；預設依<b>金額</b>排 (買賣超股數×收盤，估算)，統計列的「依 金額 股本%」點一下可改成依佔股本比例排 (金額 ≥0.5 億才入榜、不含 ETF，中小型股才看得出來)；小卡標籤＝買賣超金額或佔股本%，進賣超名單會自動切到「空」；金額榜幾乎天天是權值股，外資買不代表續漲，要配合位階與連買天數一起看。<b>🩳 券資比前50</b>＝"),
    ("v1202d", "v1202e"),
]
patch('scan.html', SCAN_DST, scan)

S = 'scan.html' if mode == 'prod' else SCAN_DST
home = [
    ('<a class="srlink" href="fetf.html"><b>🌐 外資 ETF</b><span>外資買賣 ETF 排行・多空儀表</span></a>',
     '<div class="srlink rkrow" id="fqRow"><a class="rkmain" href="fetf.html"><b>🌐 外資 ETF</b><span>ETF 排行・儀表・買賣超前50</span></a>'
     f'<a class="rkbt" href="{S}#fbtop" aria-label="外資買超前 50">買</a><a class="rkbt" href="{S}#fstop" aria-label="外資賣超前 50">賣</a></div>'),
    ('v1202c</span>', 'v1202d</span>'),
]
patch('index.html', HOME_DST, home)
