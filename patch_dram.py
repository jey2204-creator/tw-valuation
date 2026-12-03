#!/usr/bin/env python3
"""2026-12-04 自動主題「💾 DRAM成份股」（美股 ETF「DRAM」＝Roundhill Memory ETF 的持股）＋持股變化標記。
世杰 06:17「我想看ETF DREM成份股」→ 06:19 選「③ 出 beta」（自動主題＋swap 併回實質權重＋新進／加碼／減碼／出清；
① 只做自動主題、② 掛在記憶體主題 DRAM 放大卡裡沒選）。
資料：data/dram.json（fetch_dram.py，dram.yml 每天抓；一家公司一列，實質權重＝現股＋swap，已依實質權重由大到小排好）。
跟 00981A／009816 不一樣的地方：成份股大多是海外股（韓、美、日、陸），台股只有 2 檔。
  首頁主題頁：說明區放「完整成份股表」（名次、公司、市場、實質權重、現股＋swap、部位變化）；下面的排行表只有台股那幾檔。
  掃描頁：海外成份股走既有的 🌏 海外小卡（這個名單標題改叫「海外成份股」、不標 👑），台股走一般小卡；
          小卡 K 線左上角小標＝實質權重＋部位變化（加2.1%／減1.5%／新進）。
部位變化＝等值股數跟前一個持股日比的百分比（海外股沒有「張」，所以用 %）；不到 0.05% 不標。
用法：python3 patch_dram.py       → beta_dramc.html＋beta_scan_dramc.html（網址加 ?demo 用示範數字看樣子；正式版沒有示範）
      python3 patch_dram.py prod  → index.html＋scan.html
只能對 v1204d（index、scan）跑一次；頁尾版本換成 v1204e。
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


# 兩頁共用
COMMON = ("const dmMk={us:'美',kr:'韓',jp:'日',cn:'陸'},dmM=k=>/^(us|kr|jp|cn)/.test(k)?k.slice(0,2):'tw',dmPc=d=>(Math.abs(d)>=10?Math.abs(d).toFixed(0):Math.abs(d).toFixed(1))+'%';\n")
# beta 專用：?demo → 套一組示範數字（不是真的持股變化）
DEMO = ("function dramDemo(J){J.demo=true;J.prev='20261202';J.all=1.8;const D={kr005930:1.8,usMU:4.6,kr000660:1.8,cn688825:-3.2,usSTX:1.8,usWDC:1.8,usSNDK:-12.5,jp285A:1.8,'2408':6.4,'2344':1.8};"
        "J.nw=['cn603986'];J.out=['usP'];J.stocks=J.stocks.map(r=>[r[0],r[1],r[2],r[3],J.nw.includes(r[0])?null:(D[r[0]]??0)])}\n")

DRAMT = ("// ---- DRAM 成份股自動主題（2026-12-04）：data/dram.json 由 dram.yml 抓；美股 ETF「DRAM」的持股，swap 已併回實質權重。排行表只放台股成份股，完整名單在說明區的表\n"
         + COMMON +
         "const dmNm=k=>{const m=dmM(k);return m==='tw'?nameOf(k):((DRAMJ.nm||{})[k]||[])[1]||k.slice(2)};\n"
         "function dmChg(k,d){if(!DRAMJ.prev)return '';if((DRAMJ.nw||[]).includes(k))return '<b style=\"color:var(--up)\">🆕新進</b>';return d>=.05?`<b style=\"color:var(--up)\">⬆${dmPc(d)}</b>`:d<=-.05?`<b style=\"color:var(--down)\">⬇${dmPc(d)}</b>`:''}\n"
         "function dramTheme(){if(!DRAMJ||!(DRAMJ.stocks||[]).length)return [];const a=DRAMJ.asof||'',md=a?`${+a.slice(4,6)}/${+a.slice(6)}`:'';\n"
         "  return [{id:'dram',name:`💾 DRAM成份股${md?` (${md})`:''}`,auto:true,dram:true,desc:'美股 ETF「DRAM」(Roundhill 記憶體 ETF) 目前的持股；這裡只列其中的台股，完整名單在主題頁上方',"
         "stocks:DRAMJ.stocks.filter(r=>dmM(r[0])==='tw'&&LIST.some(s=>s[0]===r[0])).map(([c,w,,,d])=>{const g=dmChg(c,d),p=`${(+w).toFixed(2)}%`;return [c,g?`<span style=\"white-space:nowrap\">${p} ${g}</span>`:'權重'+p]})}]}\n"
         "function dramTbl(scanUrl){const J=DRAMJ,mx=Math.max(...J.stocks.map(r=>r[1]),1);\n"
         "  return `<span style=\"display:grid;grid-template-columns:auto minmax(0,1fr) auto auto auto;column-gap:7px;row-gap:1px;align-items:center;margin:6px 0 4px;font-size:12.5px;line-height:21px;color:var(--fg)\">`"
         "+`<span style=\"color:var(--muted);font-size:11px\">#</span><span style=\"color:var(--muted);font-size:11px\">公司</span><span style=\"color:var(--muted);font-size:11px;text-align:right\">實質權重</span><span style=\"color:var(--muted);font-size:11px;text-align:right\">現股＋swap</span><span style=\"color:var(--muted);font-size:11px;text-align:right\">${J.prev?'部位變化':''}</span>`"
         "+J.stocks.map(([k,w,ws,ww,d],i)=>{const m=dmM(k),tw=m==='tw',nm=esc(dmNm(k)),cd=esc(((J.nm||{})[k]||[])[0]||k);\n"
         "    return `<span class=\"num\" style=\"color:var(--muted)\">${i+1}</span><a href=\"${tw?'#'+k:scanUrl}\" style=\"color:inherit;text-decoration:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;background:linear-gradient(90deg,color-mix(in srgb,var(--accent) 16%,transparent) ${(w/mx*100).toFixed(1)}%,transparent 0);border-radius:3px;padding:0 3px\"><b>${nm}</b> <small style=\"color:var(--muted)\">${tw?'台':dmMk[m]} ${cd}</small></a>`"
         "+`<b class=\"num\" style=\"text-align:right\">${(+w).toFixed(2)}%</b><span class=\"num\" style=\"text-align:right;color:var(--muted);font-size:11.5px;white-space:nowrap\">${ww>0?(ws>0?`${(+ws).toFixed(1)}＋${(+ww).toFixed(1)}`:`全 swap`):'現股'}</span><span class=\"num\" style=\"text-align:right;white-space:nowrap;font-size:11.5px\">${dmChg(k,d)}</span>`}).join('')+'</span>'}\n"
         "function dramChg(){const J=DRAMJ,m=d=>`${+d.slice(4,6)}/${+d.slice(6)}`;if(!J.prev)return '🔁 持股變化 (新進/加碼/減碼/出清) 從下一個持股日開始顯示。';\n"
         "  const up=J.stocks.filter(r=>r[4]>=.05).sort((a,b)=>b[4]-a[4]),dn=J.stocks.filter(r=>r[4]<=-.05).sort((a,b)=>a[4]-b[4]),nw=J.nw||[],out=J.out||[],onm=k=>({usP:'Pure Storage'})[k]||(dmM(k)==='tw'?nameOf(k):k.replace(/^(us|kr|jp|cn)/,''));\n"
         "  const top=(v,s)=>v.slice(0,3).map(r=>`${esc(dmNm(r[0]))} ${s}${dmPc(r[4])}`).join('、')+(v.length>3?'…':'');\n"
         "  if(!up.length&&!dn.length&&!nw.length&&!out.length)return `🔁 ${m(J.asof)} 對比 ${m(J.prev)}：持股沒有變動。`;\n"
         "  return `${J.demo?'<b style=\"color:var(--up)\">⚠️ 示範數字，不是真的持股變化</b><br>':''}🔁 <b>${m(J.asof)} 對比 ${m(J.prev)}</b>：`+[J.all!=null?`整體部位 <strong style=\"color:var(--${J.all>0?'up':J.all<0?'down':'fg'})\">${J.all>0?'+':''}${(+J.all).toFixed(1)}%</strong>`:'',nw.length?`🆕 新進 <strong>${nw.map(k=>esc(dmNm(k))).join('、')}</strong>`:'',out.length?`出清 <strong>${out.map(k=>esc(onm(k))).join('、')}</strong>`:'',"
         "up.length?`<span style=\"color:var(--up)\">⬆ 加碼 ${up.length} 家</span> (${top(up,'+')})`:'',dn.length?`<span style=\"color:var(--down)\">⬇ 減碼 ${dn.length} 家</span> (${top(dn,'-')})`:''].filter(Boolean).join('・')"
         "+'。<b>跟「整體部位」差不多的是申購／買回帶動的被動調整</b>，差很多的才是經理人真的在調。'}\n")
DRAMSUM = ("  else if(t.dram)$('tSum').innerHTML=`<span class=\"asof\">🔄 持股日 ${DRAMJ.asof.slice(0,4)}/${DRAMJ.asof.slice(4,6)}/${DRAMJ.asof.slice(6)}・每天自動更新</span><br>"
           "美股 ETF <b>DRAM</b> (Roundhill 記憶體 ETF，主動式) 的持股共 <strong>${DRAMJ.n}</strong> 家，<b>實質權重＝現股＋swap</b> (美光、長鑫大多用 swap 持有，一般網站的前十大沒有併)；合計 ${(+DRAMJ.tot).toFixed(1)}%，另有國庫券／現金 ${(+DRAMJ.cash).toFixed(1)}% (swap 的保證金)。點海外公司開掃描頁看 K 線。"
           "${dramTbl(DRAM_SCAN)}${dramChg()}<br><span style=\"font-size:11.5px\">⬇ 下面的排行表只有其中的台股 ${ids.length} 檔：</span>`+$('tSum').innerHTML;\n")

index_edits = [
    ("const AUTO_IDS=['etf','e50','k816','a981','hp50',", "const AUTO_IDS=['etf','e50','k816','a981','dram','hp50',", 1),
    ("let E50=null,HP50=null,ETFJ=null,A981=null,K816=null;", "let E50=null,HP50=null,ETFJ=null,A981=null,K816=null,DRAMJ=null;const DRAM_SCAN='scan.html#dram';", 1),
    ("id==='a981'||id==='k816'||id==='hp50'||id==='etf';", "id==='a981'||id==='k816'||id==='dram'||id==='hp50'||id==='etf';", 1),
    ("// ---- 高價股前50 自動主題（2026-11-21）", DRAMT + "// ---- 高價股前50 自動主題（2026-11-21）", 1),
    ("...k816Theme(),...a981Theme(),...hp50Theme()", "...k816Theme(),...a981Theme(),...dramTheme(),...hp50Theme()", 2),
    ("  else if(t.hp50)$('tSum').innerHTML=", DRAMSUM + "  else if(t.hp50)$('tSum').innerHTML=", 1),
    # 手機有手動排過主題順序時：DRAM成份股 接在 00981A（沒有就 009816、0050）後面
    ("  if(c.order.length&&!c.order.includes('etf')&&ids.includes('etf')){",
     "  if(c.order.length&&!c.order.includes('dram')&&ids.includes('dram')){ids.splice(ids.indexOf('dram'),1);let k=ids.indexOf('a981');if(k<0)k=ids.indexOf('k816');if(k<0)k=ids.indexOf('e50');ids.splice(k<0?0:k+1,0,'dram')}   // 2026-12-04：DRAM成份股 接在 00981A 後面\n"
     "  if(c.order.length&&!c.order.includes('etf')&&ids.includes('etf')){", 1),
    ("t.a981||t.k816?'・持股每日自動更新':", "t.dram?`・DRAM 共 ${DRAMJ.n} 家，這裡是其中的台股・持股每日自動更新`:t.a981||t.k816?'・持股每日自動更新':", 1),
    # 首頁產業主題表第二行小字：「12/3・11家・台股2檔」
    ("style=\"${n<5?'color:var(--warm)':''}\">${n}檔</span>", "style=\"${n<5&&!t.dram?'color:var(--warm)':''}\">${t.dram&&DRAMJ?DRAMJ.n+'家・台股':''}${n}檔</span>", 1),
    ("if(r.ok)K816=await r.json()}catch(e){}\n",
     "if(r.ok)K816=await r.json()}catch(e){}\n"
     "  try{const r=await fetch('data/dram.json?t='+Math.floor(Date.now()/3e5));if(r.ok)DRAMJ=await r.json()}catch(e){}\n", 1),
]
index_beta = [
    ("const DRAM_SCAN='scan.html#dram';", "const DRAM_SCAN='beta_scan_dramc.html'+(/[?&]demo/.test(location.search)?'?demo':'')+'#dram';", 1),
    (":'scan.html#'+encodeURIComponent(t.id);RANK=", ":(t.dram?DRAM_SCAN:'scan.html#'+encodeURIComponent(t.id));RANK=", 1),
    ("// ---- 高價股前50 自動主題（2026-11-21）", DEMO + "// ---- 高價股前50 自動主題（2026-11-21）", 1),
    ("if(r.ok)DRAMJ=await r.json()}catch(e){}\n", "if(r.ok)DRAMJ=await r.json();if(DRAMJ&&/[?&]demo/.test(location.search))dramDemo(DRAMJ)}catch(e){}\n", 1),
]

SCAN_FN = ("// DRAM 成份股（2026-12-04）：小卡 K 線左上角小標＝實質權重＋部位變化；統計列摘要。只在 💾 DRAM成份股 名單顯示（台股小卡限做多那一面）\n"
           + COMMON +
           "const dmOn=()=>cur&&cur.kind==='t'&&cur.id==='dram'&&window.DRAMJ;\n"
           "function dmTag(r){if(!dmOn())return '';const x=DRAMJ.stocks.find(s=>s[0]===r.c);if(!x)return '';const d=x[4],g=!DRAMJ.prev?'':(DRAMJ.nw||[]).includes(r.c)?'<b style=\"color:var(--up)\">新進</b>':d>=.05?`<b style=\"color:var(--up)\">加${dmPc(d)}</b>`:d<=-.05?`<b style=\"color:var(--down)\">減${dmPc(d)}</b>`:'';\n"
           "  return `<span class=\"km-x\">${(+x[1]).toFixed(1)}%${g?' '+g:''}</span>`}\n"
           "function dmZ(){if(!dmOn())return '';const J=DRAMJ,up=J.stocks.filter(r=>r[4]>=.05).length,dn=J.stocks.filter(r=>r[4]<=-.05).length,nw=J.nw||[],out=J.out||[];\n"
           "  return `💾 DRAM ${md(J.asof)} 持股 <b>${J.n}</b> 家・小標＝實質權重 (現股＋swap)・合計 ${(+J.tot).toFixed(1)}%<br>`+(J.prev?`${J.demo?'<b style=\"color:var(--up)\">⚠️ 示範數字</b>・':''}🔁 ${md(J.asof)} 對比 ${md(J.prev)}：${J.all!=null?`整體 <b>${J.all>0?'+':''}${(+J.all).toFixed(1)}%</b>・`:''}🆕 新進 <b>${nw.length}</b>・<span style=\"color:var(--up)\">⬆ 加碼 <b>${up}</b></span>・<span style=\"color:var(--down)\">⬇ 減碼 <b>${dn}</b></span>${out.length?'・出清 '+out.map(k=>esc(k.replace(/^(us|kr|jp|cn)/,''))).join('、'):''}<br>`:'')}\n")
scan_edits = [
    ("const AUTO_IDS=['etf','e50','k816','a981','hp50',", "const AUTO_IDS=['etf','e50','k816','a981','dram','hp50',", 1),
    ("  const [K816,A981,ETFJ,HP50,E50,AJ0,L,T,TOP,NT0,PV]=await Promise.all([",
     "  const [DRAM0,K816,A981,ETFJ,HP50,E50,AJ0,L,T,TOP,NT0,PV]=await Promise.all([fetch('data/dram.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null),", 1),
    ("stocks:K816.stocks.map(x=>[x[0],''])});T.themes=th}\n",
     "stocks:K816.stocks.map(x=>[x[0],''])});T.themes=th}\n"
     "  // DRAM 成份股（2026-12-04，與首頁同一份 data/dram.json，已依實質權重排好）：接在 00981A（沒有就 009816、0050）後面。\n"
     "  //   台股成份股＝一般小卡；海外成份股＝🌏 海外小卡（us／jp／kr／cn＋ov 排序，K 線來自 data/ovs.json）\n"
     "  if(DRAM0&&(DRAM0.stocks||[]).length){window.DRAMJ=DRAM0;const J=DRAM0,a=J.asof||'',th=T.themes||[],N=J.nm||{},S=J.stocks,by=m=>S.filter(x=>dmM(x[0])===m);let k=th.findIndex(t=>t.id==='a981');if(k<0)k=th.findIndex(t=>t.id==='k816');if(k<0)k=th.findIndex(t=>t.id==='e50');\n"
     "    const nt=x=>`實質權重 ${(+x[1]).toFixed(2)}%${x[3]>0?(x[2]>0?` (現股 ${(+x[2]).toFixed(1)}＋swap ${(+x[3]).toFixed(1)})`:' (全部用 swap 持有)'):''}${J.prev&&x[4]!=null&&Math.abs(x[4])>=.05?`・部位 ${x[4]>0?'+':'−'}${dmPc(x[4])}`:''}`,pr=m=>by(m).map(x=>[x[0].slice(2),(N[x[0]]||[])[1]||x[0].slice(2)]);\n"
     "    th.splice(k+1,0,{id:'dram',cnt:S.length,name:`💾 DRAM成份股${a?` (${+a.slice(4,6)}/${+a.slice(6)})`:''}`,stocks:by('tw').map(x=>[x[0],'']),us:by('us').map(x=>x[0].slice(2)),jp:pr('jp'),kr:pr('kr'),cn:pr('cn'),etf:[],ov:S.filter(x=>dmM(x[0])!=='tw').map(x=>[x[0],nt(x)])});T.themes=th}\n", 1),
    # 名單鈕、「全部▾」面板上的數字：DRAM 顯示全部家數（不是只有台股那 2 檔）
    ("font-size:11px\"> ${t.stocks.length}", "font-size:11px\"> ${t.cnt||t.stocks.length}", 1),
    ("n:dm?dm[1]:t.name,c:t.stocks.length,", "n:dm?dm[1]:t.name,c:t.cnt||t.stocks.length,", 1),
    ("t.id==='a981'||t.id==='k816'||t.id==='hp50'||t.id==='fire'||", "t.id==='a981'||t.id==='k816'||t.id==='dram'||t.id==='hp50'||t.id==='fire'||", 1),
    ("sel.id==='a981'||sel.id==='k816'||sel.id==='hp50'||sel.id==='etf')", "sel.id==='a981'||sel.id==='k816'||sel.id==='dram'||sel.id==='hp50'||sel.id==='etf')", 1),
    ("function shTag(r){", SCAN_FN + "function shTag(r){", 1),
    ("${sideS()?shTag(r):a9Tag(r)||k8Tag(r)}", "${sideS()?shTag(r):a9Tag(r)||k8Tag(r)||dmTag(r)}", 1),
    ("const rz=ecBar()+rkZ()+a9Z()+k8Z();", "const rz=ecBar()+rkZ()+a9Z()+k8Z()+dmZ();", 1),
    # 🌏 海外小卡：這個名單叫「海外成份股」、不標 👑、左上角小標
    ("🌏 海外龍頭 ${R.length}</button>", "${dmOn()?'🌏 海外成份股':'🌏 海外龍頭'} ${R.length}</button>", 1),
    (":r.rk===0?'<span class=\"rk\" title=\"這個主題的全球龍頭\">👑</span>':''}", ":r.rk===0&&!dmOn()?'<span class=\"rk\" title=\"這個主題的全球龍頭\">👑</span>':''}", 1),
    ("${r.etf?'族群 ETF':'龍頭排序第 '+(r.rk+1)}・${esc(r.nt)}\"", "${r.etf?'族群 ETF':(dmOn()?'DRAM 第 '+(r.rk+1)+' 大持股':'龍頭排序第 '+(r.rk+1))}・${esc(r.nt)}\"", 1),
    ("\n    <canvas class=\"km-cv\"></canvas></article>`).join('')}</div>`);", "\n    ${dmTag(r)}<canvas class=\"km-cv\"></canvas></article>`).join('')}</div>`);", 1),
    ("r.nt?`<span>${r.rk===0?'👑 ':'🌏 '}龍頭排序第 <b>${r.rk+1}</b>・${esc(r.nt)}</span>`:''",
     "r.nt?(dmOn()?`<span>💾 DRAM 第 <b>${r.rk+1}</b> 大持股・${esc(r.nt)}</span>`:`<span>${r.rk===0?'👑 ':'🌏 '}龍頭排序第 <b>${r.rk+1}</b>・${esc(r.nt)}</span>`):''", 1),
]
scan_beta = [
    ("function shTag(r){", DEMO + "function shTag(r){", 1),
    ("{window.DRAMJ=DRAM0;const J=DRAM0,", "{if(/[?&]demo/.test(location.search))dramDemo(DRAM0);window.DRAMJ=DRAM0;const J=DRAM0,", 1),
]

if __name__ == '__main__':
    patch('index.html', 'index.html' if prod else 'beta_dramc.html', index_edits,
          (r'<span style="opacity:\.5">v1204d</span>', '<span style="opacity:.5">v1204e</span>'), index_beta)
    patch('scan.html', 'scan.html' if prod else 'beta_scan_dramc.html', scan_edits, (r'v1204d', 'v1204e'), scan_beta)
