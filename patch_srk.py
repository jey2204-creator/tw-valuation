#!/usr/bin/env python3
"""掃描頁加「🩳 券資比前50」名單（2026-12-01）
用法：python3 patch_srk.py scan.html beta_scan_srk.html   （搬正式版：python3 patch_srk.py prod）
資料：data/srk.json（fetch_short.py srk()；券資比%＝融券餘額÷融資餘額×100、融資餘額 ≥ 500 張、不含 ETF；上市、上櫃各前 50、近 30 個交易日）。
網頁讀進來併到 rank.json 的 hist[日期][L|O].s，沿用排行那一套（日期選單、合 市 櫃、🆕 新上榜、連 N 天、K 棒標上榜日）。
小卡標籤＝券資比%，有停券預告（股東會／除權息前的強制回補）時前面加「回M/D」；放大卡多「融券 N 張 (增減)・融資 N 張・最後回補日」。
"""
import sys
if sys.argv[1] == 'prod':
    src = dst = 'scan.html'
else:
    src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:90])
    s = s.replace(old, new)


COL = '#0e8f83'
rep("const RKEY={vtop:'v',qtop:'q',ttop:'t'},", "let SDAYS=[];const RKEY={vtop:'v',qtop:'q',ttop:'t',srtop:'s'},")
rep("  const RKP=fetch('data/rank.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null);",
    "  const RKP=fetch('data/rank.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null),SKP=fetch('data/srk.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null);")
# 併進 rank.json 的 hist：hist[日期][L|O].s
rep("    let at=0;while(at<THEMES.length&&(THEMES[at].id==='_fav'||THEMES[at].id==='fire'))at++;",
    "    {const sj=await SKP;if(sj&&sj.d&&sj.days){SDAYS=sj.days.filter(d=>sj.d[d]);SDAYS.forEach(d=>{const h=RK.hist[d]||(RK.hist[d]={L:{},O:{}});['L','O'].forEach(m=>{(h[m]=h[m]||{}).s=(sj.d[d][m]||[]).map(x=>[x[0],x[1]]);(window.SRX=window.SRX||{})[d+m]=Object.fromEntries((sj.d[d][m]||[]).map(x=>[x[0],x]))})})}}\n"
    "    let at=0;while(at<THEMES.length&&(THEMES[at].id==='_fav'||THEMES[at].id==='fire'))at++;")
rep("    if(rkList('t',RDAYS[0]).length)THEMES.splice(at+2,0,{id:'ttop',name:`🔄 週轉率前50 (${md(RDAYS[0])})`,stocks:rkList('t',RDAYS[0]).map(x=>[x[0],''])})}}",
    "    if(rkList('t',RDAYS[0]).length)THEMES.splice(at+2,0,{id:'ttop',name:`🔄 週轉率前50 (${md(RDAYS[0])})`,stocks:rkList('t',RDAYS[0]).map(x=>[x[0],''])});\n"
    "    if(SDAYS.length&&rkList('s',SDAYS[0]).length){const k=THEMES.findIndex(t=>t.id==='ttop');THEMES.splice(k>=0?k+1:at+2,0,{id:'srtop',name:`🩳 券資比前50 (${md(SDAYS[0])})`,stocks:rkList('s',SDAYS[0]).map(x=>[x[0],''])})}}}")
rep("t:'🔄 週轉率前50'}", "t:'🔄 週轉率前50',s:'🩳 券資比前50'}")
rep("t:'#8a63d2'};let TOPK", f"t:'#8a63d2',s:'{COL}'}};let TOPK")
rep("return RKE||k==='t'?(o[k]||[])", "return RKE||k==='t'||k==='s'?(o[k]||[])")
rep("const rkFmt=(k,x)=>k==='t'?", "const rkFmt=(k,x)=>k==='s'?(x>=10?Math.round(x):x.toFixed(1))+'%':k==='t'?")
# 日期選單只列有券資比的日子
rep("DAYS=isF?FDAYS:isR?RDAYS:", "isS=isR&&sel.id==='srtop',DAYS=isF?FDAYS:isS?SDAYS:isR?RDAYS:")
rep("D0=(isF?FDAYS[0]:isR?RDAYS[0]:", "D0=(isF?FDAYS[0]:isS?SDAYS[0]:isR?RDAYS[0]:")
rep("||(isT&&!DAYS.includes(NDATE)))NDATE=D0;", "||((isT||isS)&&!DAYS.includes(NDATE)))NDATE=D0;")
rep("<option value=\"${d}\">📅 ${md(d)} 排行</option>", "<option value=\"${d}\">📅 ${md(d)} ${isS?'券資比':'排行'}</option>")
# 名單列
rep("function rkHist(id,D){const k=RKEY[id],ds=RDAYS.filter(d=>d<=D),",
    "function rkHist(id,D){const k=RKEY[id],ds=(k==='s'?SDAYS:RDAYS).filter(d=>d<=D),")
rep("  if(k==='t'){const fd=(FH&&FH.d[D])||{},att=",
    "  if(k==='s'){if(!SHT)shLoad().then&&SHP&&SHP.then(()=>{if(TOPK==='s')render()});const X=m=>(window.SRX||{})[D+m]||{};\n"
    "    return rkList(k,D).map(([c,x],i)=>{const n=stk(c),e=X('L')[c]||X('O')[c]||[],sb=e[2],dv=e[3],mb=e[4];\n"
    "      return {c,k,n,rank:i+1,x,sb,dv,mb,val:rkFmt(k,x),r:`${md(D)} ${RMN[RKM]}券資比第 ${i+1} 名・${x.toFixed(1)}% (融券 ${fmt(sb)} 張${dv?' '+(dv>0?'+':'')+fmt(dv):''}÷融資 ${fmt(mb)} 張)・連續 ${n} 天上榜`}})}\n"
    "  if(k==='t'){const fd=(FH&&FH.d[D])||{},att=")
rep("if(RK&&(TOPK==='v'||TOPK==='q'||TOPK==='t'))RDAYS.forEach", "if(RK&&(TOPK==='v'||TOPK==='q'||TOPK==='t'||TOPK==='s'))(TOPK==='s'?SDAYS:RDAYS).forEach")
# 停券預告（最後回補日）：short.json r[代號]=[起日,迄日,原因]，起日還沒過才標
rep("function shLoad(){",
    "function srRb(c){const r=SHT&&SHT.r&&SHT.r[c];if(!r||!r[0])return null;const t=new Date(Date.now()+8*36e5).toISOString().slice(0,10).replace(/-/g,'');return r[0]>=t?r:null}\n"
    "function srEx(m){const r=srRb(m.c);return (m.dv?'・券'+(m.dv>0?'+':'')+fmt(m.dv):'')+(r?'・回補 '+md(r[0])+(r[2]?' ('+esc(r[2])+')':''):'')}\n"
    "function shLoad(){")
# 小卡標籤
rep("${m.k==='t'?(m.fi?'🔥':'')+({y:'注',o:'快',r:'處',g:'畢'}[m.nt]||''):''}${m.val||'榜'+m.n}</span>",
    "${m.k==='t'?(m.fi?'🔥':'')+({y:'注',o:'快',r:'處',g:'畢'}[m.nt]||''):m.k==='s'&&srRb(m.c)?'回'+md(srRb(m.c)[0])+' ':''}${m.val||'榜'+m.n}</span>")
# 放大卡
rep("'・連 '+nm.n+' 天上榜'+(nm.fi?'・🔥':'')", "'・連 '+nm.n+' 天上榜'+(nm.k==='s'?srEx(nm):'')+(nm.fi?'・🔥':'')")
# 統計列
rep("function rkZ(){if(PMAP&&TOPK==='t'){",
    "function rkZ(){if(PMAP&&TOPK==='s'){const v=Object.values(PMAP),o=v.filter(x=>MKT[x.c]==='上櫃').length,up=v.filter(x=>x.dv>0).length,rb=v.filter(x=>srRb(x.c));\n"
    "    return `🩳 前${v.length}・<b>${RMN[RKM]}</b> (市${v.length-o}・櫃${o})・🆕 新上榜 <b>${v.filter(x=>x.n===1).length}</b>・券增 <b>${up}</b>・<span title=\"停券預告：最後回補日前要強制回補\">回補預告 <b>${rb.length}</b></span>${rb.length?`<br>回補：${rb.slice(0,8).map(x=>esc(NAME[x.c]||x.c)+' '+md(srRb(x.c)[0])).join('、')}${rb.length>8?'…':''}`:''}<br>`}\n"
    "  if(PMAP&&TOPK==='t'){")
rep("<b>🔄 週轉率前50</b>＝",
    "<b>🩳 券資比前50</b>＝融券餘額÷融資餘額最高的 50 檔 (融資餘額 ≥ 500 張才入榜、不含 ETF；融資融券是前一晚公布的收盤後數字)，小卡標籤是券資比，前面的 <b>回M/D</b>＝停券預告的最後回補日 (股東會/除權息前要強制回補)；券資比高可能是軋空燃料，也可能是法人/主力看空，要配合融券增減與股價有沒有守住一起看。<b>🔄 週轉率前50</b>＝")
rep("(k==='t'?'#8a63d2':css(", f"(k==='s'?'{COL}':k==='t'?'#8a63d2':css(")
rep("v1201m", "v1201n")

if dst.startswith('beta') and s.count('<title>') == 1 and '[beta]' not in s:
    s = s.replace('<title>', '<title>[beta] ')
open(dst, 'w', encoding='utf-8').write(s)
print('ok')
