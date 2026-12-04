#!/usr/bin/env python3
"""2026-12-05 掃描頁：左上角放「加權指數／櫃買指數」小卡＋個股「強弱於大盤」標記（當日＋區間）＋「贏盤」篩選鈕。
世杰 01:36 貼「0050成份股」掃描頁截圖說「想看大盤指數對個股的影響、左上角放加權跟櫃買」、問建議怎麼做
→ 01:42 選「② 出 beta、兩個都要」（① 只放指數小卡、③ 只在統計列加一行沒選；強弱標記當日與區間都要）。
  📈 加權指數、櫃買指數：K 線模式每個名單的最前面兩張（ETF 成份股名單＝加權 → 櫃買 → 📦 ETF 本身）。
      不編號、不算進檔數與月線季線統計；排序、篩選都不會動到；估值模式不顯示。
      日K＝data/idx.json（fetch_idx.py，證交所／櫃買中心），盤中那根＝Worker 的 tse_t00／otc_o00（跟個股同一批問）。
  強弱＝個股漲幅 − 大盤漲幅（百分點）；上市股比加權、上櫃股比櫃買。
      日＝當日；區間＝跟著 K 線範圍（1月／2月／3月＝近 20／40／60 個交易日，週K＝近 100 日，月K＝近 120 日），個股用還原價。
      小卡 K 線左上角「強/弱 日+1.2 2月−3.4」：兩個都贏＝紅底「強」、兩個都輸＝綠底「弱」、一贏一輸只列數字。
      篩選列多一顆「贏盤」（空模式＝「輸盤」）：看區間；統計列多「贏大盤 日 N・2月 M 檔」。
用法：python3 patch_idx.py       → beta_scan_idx.html
      python3 patch_idx.py prod  → scan.html
只能對 v1204f 的 scan.html 跑一次；頁尾版本換成 v1205a。首頁（index.html）沒有動。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'

FN = r"""// ---- 2026-12-05：📈 加權／櫃買指數小卡（每個名單最前面兩張）＋個股強弱於大盤（日＋區間）。日K＝data/idx.json，盤中那根＝Worker tse_t00／otc_o00 ----
const IXN={T00:['加權指數',3,'上市','加權'],O00:['櫃買指數',2,'上櫃','櫃買']};let IXOK=false;
function ixInit(j){if(!j||!j.days||!j.d)return;Object.keys(IXN).forEach(c=>{const a=j.d[c],g=c.slice(0,2);if(!a||a.filter(Boolean).length<30)return;
  SHARD[g]={ix:1,days:j.days,d:{[c]:a.map(r=>r?[r[0],r[1],null,null,null,null,null,null,r[2],r[3],r[4],null]:null)}};NAME[c]=IXN[c][0];MKT[c]=IXN[c][2];IXOK=true;
  if(j.mk&&j.mk.m&&j.mk.d&&j.mk.d[c])MKS[g]={m:j.mk.m,d:{[c]:j.mk.d[c]}}})}
// 指數那一列：成交「金額」(億元) 當量；盤中那根的金額來自 MIS (單位百萬元) → 換成億，數量級不對就不畫；沒有投信／外資
function build(c){const r=build0(c);if(!r||!IXN[c])return r;const B=r.bars,L=B[B.length-1],P=B.slice(-6,-1).map(x=>x.v).filter(x=>x>0),av=P.length?P.reduce((a,x)=>a+x,0)/P.length:0;r.ix=IXN[c][1];
  if(L.live){const q=LIVE.get(c),raw=q&&q.v;let v=0;if(raw>0&&av>0)for(const k of [100,1e5,1]){const x=raw/k;if(x>av*.002&&x<av*4){v=x;break}}L.v=v}
  r.vol=null;r.amt=L.v||null;r.vr=av&&L.v?L.v/av:null;r.ts=r.fs=0;r.t5=r.f5=r.t20=r.f20=null;return r}
const rsN=()=>WK===2?120:WK===1?100:N,rsLbl=()=>WK===2?'6月':WK===1?'20週':N===20?'1月':N===60?'3月':'2月';
const rsR=x=>Math.round(x*1000)/1000||0;   // 四捨五入到 0.1 個百分點（−0.04 → 0，不會出現「−0.0」）
const rsF=x=>(x>0?'+':x<0?'−':'')+Math.abs(x*100).toFixed(Math.abs(x)>=.0995?0:1);
function rsCalc(){const IX={};ROWS.forEach(r=>{if(r.ix)IX[r.c]=r});const n=rsN(),adj=(c,a,z)=>((window.ADJ||{})[c]||[]).reduce((k,[d,f])=>String(a)<d&&d<=String(z)?k*f:k,1);
  ROWS.forEach(r=>{r.rsd=r.rsp=r.rsx=null;if(r.ix)return;const x=IX[MKT[r.c]==='上櫃'?'O00':'T00'];if(!x||String(r.d)!==String(x.d))return;   // 個股跟指數的最新日不同 (一邊還是昨收) 就不比
    const xb=x.bars,xl=xb[xb.length-1],rl=r.bars[r.bars.length-1],X={nm:IXN[x.c][3],di:x.chg,ps:null,pi:null};
    if(r.chg!=null&&x.chg!=null)r.rsd=rsR(r.chg-x.chg);
    const i0=xb.length-1-n;if(i0>=0&&xb[i0].c){const d0=String(xb[i0].d);let b=null;for(const y of r.bars){if(String(y.d)<=d0)b=y;else break}
      if(b&&b.rc&&rl.rc){X.ps=rl.rc/(b.rc*adj(r.c,b.d,rl.d))-1;X.pi=xl.c/xb[i0].c-1;r.rsp=rsR(X.ps-X.pi)}}
    r.rsx=X})}
function rsTag(r,two){if(r.pin||(r.rsd==null&&r.rsp==null))return '';const a=r.rsd,b=r.rsp,s=(a==null||a>0)&&(b==null||b>0)?1:(a==null||a<0)&&(b==null||b<0)?-1:0;
  return `<span class="km-x rs${two?' r2':''}" title="個股漲幅 − ${r.rsx.nm}指數漲幅 (百分點)">${s?`<b style="background:var(--${s>0?'up':'down'})">${s>0?'強':'弱'}</b>`:''}${a!=null?`<i class="${cls(a)}">日${rsF(a)}</i>`:''}${b!=null?`<i class="${cls(b)}">${rsLbl()}${rsF(b)}</i>`:''}</span>`}
function rsZ(RS){if(!IXOK||!RS.some(r=>r.rsx))return '';const S=sideS(),w=x=>x!=null&&(S?x<0:x>0);
  return `・<span title="個股漲幅 − 大盤漲幅 (上市股比加權、上櫃股比櫃買)；日＝當日，${rsLbl()}＝目前 K 線範圍 (近 ${rsN()} 個交易日，還原價)">${S?'輸':'贏'}大盤 日 <b>${RS.filter(r=>w(r.rsd)).length}</b>・${rsLbl()} <b>${RS.filter(r=>w(r.rsp)).length}</b> 檔</span>`}
function rsLine(r){const X=r.rsx;if(r.ov||r.ix||!X||(r.rsd==null&&r.rsp==null))return '';const g=x=>`<b class="${cls(x)}">${x>0?'贏':x<0?'輸':'平'} ${Math.abs(x*100).toFixed(1)} 點</b>`;
  return `<span>📈 對${X.nm}指數：${r.rsd!=null?`當日 ${g(r.rsd)} (大盤 ${pct(X.di,2)})`:''}${r.rsd!=null&&r.rsp!=null?'・':''}${r.rsp!=null?`近${rsLbl()} ${g(r.rsp)} (個股 ${pct(X.ps)}、大盤 ${pct(X.pi)})`:''}</span>`}
function rows(){const pc=pinC();ROWS.forEach(r=>{r.pin=r.ix||(!!pc&&r.c===pc)});rsCalc();return MODE==='v'?rowsV():rowsK()}
"""

edits = [
    # 樣式：強弱小標（跟既有 km-x 同一格；那格已經有別的小標時排到第二行）
    (".km.pin{background:color-mix(in srgb,var(--accent) 6%,var(--card))}",
     ".km.pin{background:color-mix(in srgb,var(--accent) 6%,var(--card))}\n.km-x.rs i{font-style:normal;margin-right:3px}.km-x.rs i:last-child{margin-right:0}.km-x.r2{margin-top:15px}\n.sb .r:has(#rkM:not([hidden])):has(.f[data-f=rs]:not([hidden])) button,.sb .r:has(#fAll:not([hidden])):has(.f[data-f=rs]:not([hidden])) button{padding:0 2px;letter-spacing:-.03em}\n@media (max-width:390px){.sb .r:has(#rkM:not([hidden])):has(.f[data-f=rs]:not([hidden])) button{font-size:11px}}", 1),
    # 篩選鈕
    ("FL={ma20:false,ma60:false,ts3:false,fs3:false,vr12:false}", "FL={ma20:false,ma60:false,ts3:false,fs3:false,vr12:false,rs:false}", 1),
    ("<button class=\"f\" data-f=\"vr12\" title=\"量比 ≥1.2\">量≥1.2</button>",
     "<button class=\"f\" data-f=\"vr12\" title=\"量比 ≥1.2\">量≥1.2</button><button class=\"f\" data-f=\"rs\" hidden>贏盤</button>", 1),
    ("['fs3','外買3','外賣3','外資連買 ≥3 天','外資連賣 ≥3 天']]",
     "['fs3','外買3','外賣3','外資連買 ≥3 天','外資連賣 ≥3 天'],['rs','贏盤','輸盤','區間漲幅贏大盤 (區間＝目前 K 線範圍；上市股比加權、上櫃股比櫃買)','區間漲幅輸大盤 (區間＝目前 K 線範圍；上市股比加權、上櫃股比櫃買)']]", 1),
    ("document.querySelector('#sortBar .per').hidden=V;",
     "document.querySelector('#sortBar .per').hidden=V;{const rb=document.querySelector('#sortBar .f[data-f=rs]');if(!IXOK)rb.hidden=true}", 1),
    # 讀 data/idx.json
    ("  const RKP=fetch('data/rank.json?t='",
     "  const IXP=fetch('data/idx.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null);\n  const RKP=fetch('data/rank.json?t='", 1),
    ("  {const rj=await RKP;if(rj&&rj.hist&&rj.days&&rj.days.length){RK=rj;",
     "  ixInit(await IXP);paintBar();   // 2026-12-05：加權／櫃買指數日K\n  {const rj=await RKP;if(rj&&rj.hist&&rj.days&&rj.days.length){RK=rj;", 1),
    # build → build0＋指數那一列的後處理；rows() 換成新版（釘選＋強弱）
    ("function build(c){const s=SHARD[c.slice(0,2)];if(!s||!s.d||!s.d[c])return null;", "function build0(c){const s=SHARD[c.slice(0,2)];if(!s||!s.d||!s.d[c])return null;", 1),
    ("function rows(){const pc=pinC();ROWS.forEach(r=>{r.pin=!!pc&&r.c===pc});return MODE==='v'?rowsV():rowsK()}\n", FN, 1),
    # 名單：最前面放兩個指數（讀日K、問即時報價都跟著名單走）
    ("  {const pc=sel.kind==='t'&&!PL?PINE[sel.id]:'';if(pc&&!ids.includes(pc))ids.unshift(pc)}   // 2026-12-04：成份股名單第一張＝ETF 本身\n",
     "  {const pc=sel.kind==='t'&&!PL?PINE[sel.id]:'';if(pc&&!ids.includes(pc))ids.unshift(pc)}   // 2026-12-04：成份股名單第一張＝ETF 本身\n"
     "  if(IXOK)ids.unshift('T00','O00');   // 2026-12-05：每個名單最前面＝加權、櫃買指數\n", 1),
    ("$('grid').innerHTML=`<div class=\"empty\">讀取 ${ids.length} 檔日K…</div>`", "$('grid').innerHTML=`<div class=\"empty\">讀取 ${ids.length-(IXOK?2:0)} 檔日K…</div>`", 1),
    ("MISS=ids.filter(c=>!ROWS.some(r=>r.c===c));", "MISS=ids.filter(c=>!IXN[c]&&!ROWS.some(r=>r.c===c));", 1),
    # 篩選：贏盤／輸盤（看區間）
    ("&&(!FL.vr12||(r.vr!=null&&r.vr>=1.2))));\n  const ck=CHGK();const key={li:",
     "&&(!FL.vr12||(r.vr!=null&&r.vr>=1.2))&&(!FL.rs||(r.rsp!=null&&(S?r.rsp<0:r.rsp>0)))));\n  const ck=CHGK();const key={li:", 1),
    # ETF 分類的「全 N」不算指數
    ("<button data-ec=\"a\" aria-pressed=\"${ETFC==='a'}\">全<small>${ROWS.length}</small></button>",
     "<button data-ec=\"a\" aria-pressed=\"${ETFC==='a'}\">全<small>${ROWS.filter(r=>!r.ix).length}</small></button>", 1),
    # 最新日／昨收：以個股為準（指數資料比個股早更新時，不會把整面個股標成昨收）
    ("  const DK=ROWS.reduce((m,r)=>r.d>m?r.d:m,'');ROWS.forEach(r=>r.stale=r.d<DK);",
     "  const DK=(A=>A.reduce((m,r)=>r.d>m?r.d:m,''))(ROWS.some(r=>!r.ix)?ROWS.filter(r=>!r.ix):ROWS);ROWS.forEach(r=>r.stale=r.d<DK);", 1),
    ("const RS=ROWS.filter(r=>!r.pin),np=R.length&&R[0].pin?1:0,all=RS.length,", "const RS=ROWS.filter(r=>!r.pin),np=R.filter(r=>r.pin).length,all=RS.length,", 1),
    ("if(!R.length||(np&&R.length===1&&!all)){$('grid').innerHTML=`<div class=\"empty\">${all?'沒有符合篩選條件的股票'",
     "if(!R.length||(np&&R.length===np&&!all)){$('grid').innerHTML=`<div class=\"empty\">${all?'沒有符合篩選條件的股票'", 1),
    ("・點小卡放大<span id=\"pfS\"></span>`:'';pfPaint();", "${rsZ(RS)}・點小卡放大<span id=\"pfS\"></span>`:'';pfPaint();", 1),
    # 小卡
    ("    <div class=\"km-h\">${r.pin?'<span class=\"rk\" title=\"這個名單的 ETF 本身 (不是成份股，不列入排名與統計)\">📦</span>':`<span class=\"rk\">${i+1-np}</span>`}${nmB(r.n)}${/^00/.test(r.c)&&[...r.n].length>4?'':`<span class=\"cd\">${esc(r.c)}</span>`}",
     "    <div class=\"km-h\">${r.ix?'<span class=\"rk\" title=\"大盤指數 (不列入排名與統計)\">📈</span>':r.pin?'<span class=\"rk\" title=\"這個名單的 ETF 本身 (不是成份股，不列入排名與統計)\">📦</span>':`<span class=\"rk\">${i+1-np}</span>`}${nmB(r.n)}${r.ix||(/^00/.test(r.c)&&[...r.n].length>4)?'':`<span class=\"cd\">${esc(r.c)}</span>`}", 1),
    ("${VQP==='a'?'值'+amtFmt(r.amt):VQP==='q'?'量'+volFmt(r.vol):'量'+(r.vr==null?'—':r.vr.toFixed(1)+'×')}</span>${/^00/.test(r.c)?`<span class=\"tg n cdt\" title=\"ETF 代號 (ETF 沒有投信/外資籌碼)\">${esc(r.c)}</span>`:badge(r.ts,'投')+badge(r.fs,'外')}</div>",
     "${VQP==='a'||(r.ix&&VQP==='q')?'值'+amtFmt(r.amt):VQP==='q'?'量'+volFmt(r.vol):'量'+(r.vr==null?'—':r.vr.toFixed(1)+'×')}</span>${r.ix?`<span class=\"tg n cdt\" title=\"指數點數\">${fmt(r.px,r.px>=1000?0:1)}</span>`:/^00/.test(r.c)?`<span class=\"tg n cdt\" title=\"ETF 代號 (ETF 沒有投信/外資籌碼)\">${esc(r.c)}</span>`:badge(r.ts,'投')+badge(r.fs,'外')}</div>", 1),
    ("    ${sideS()?shTag(r):r.pin?'<span class=\"km-x\">ETF本身</span>':a9Tag(r)||k8Tag(r)||dmTag(r)}<canvas class=\"km-cv\"></canvas></article>`).join('');fitS();",
     "    ${r.ix?`<span class=\"km-x\">${IXN[r.c][2]}大盤</span>`:(X=>X+rsTag(r,!!X))(sideS()?shTag(r):r.pin?'<span class=\"km-x\">ETF本身</span>':a9Tag(r)||k8Tag(r)||dmTag(r))}<canvas class=\"km-cv\"></canvas></article>`).join('');fitS();", 1),
    # 放大卡
    ("<span>量 <b>${r.ov?ovVol(last.v):fmt(last.v)}</b>${r.ov?'股':'張'} (",
     "<span>${r.ix?'成交':'量'} <b>${r.ov?ovVol(last.v):r.ix&&!last.v?'—':fmt(last.v)}</b>${r.ix?(last.v?'億':''):r.ov?'股':'張'} (", 1),
    (":r.pin?`<span>📦 <b>${esc((THEMES.find(t=>t.id===cur.id)||{}).name||'')",
     ":r.ix?`<span>📈 <b>${IXN[r.c][2]}大盤指數</b>・不列入排名與統計。個股小卡 K 線左上角的「日／${rsLbl()}」＝個股漲幅 − 大盤漲幅 (百分點；上市股比加權、上櫃股比櫃買)，兩個都贏標紅底「強」、都輸標綠底「弱」</span>`:r.pin?`<span>📦 <b>${esc((THEMES.find(t=>t.id===cur.id)||{}).name||'')", 1),
    ("\n      <span><b>${r.arr}</b>・距月線<b class=\"${cls(r.d20)}\">", "\n      ${rsLine(r)}<span><b>${r.arr}</b>・距月線<b class=\"${cls(r.d20)}\">", 1),
    ("href=\"${esc(askUrl(r.n,r.c,r.chg==null?null:r.chg*100,r.d?md(r.d):''))}\">🔍AI</a>`}",
     "href=\"${esc(askUrl(r.n,r.ix?'':r.c,r.chg==null?null:r.chg*100,r.d?md(r.d):''))}\">🔍AI</a>`}", 1),
    (":`<a href=\"index.html#${esc(r.c)}\">財報・估值 →</a>`}</div>`;", ":r.ix?'<a href=\"macro.html\">總經對照 →</a>':`<a href=\"index.html#${esc(r.c)}\">財報・估值 →</a>`}</div>`;", 1),
    # 即時：指數的假分片不算進「分片最新日」
    ("Object.values(SHARD).forEach(s=>{if(s&&s.days&&s.days.length)m=", "Object.values(SHARD).forEach(s=>{if(s&&!s.ix&&s.days&&s.days.length)m=", 1),
    # 頁尾說明
    ("排序和篩選都不會動到它，估值模式不顯示)",
     "排序和篩選都不會動到它，估值模式不顯示)；每個名單最前面兩張 <b>📈 加權指數、櫃買指數</b>＝大盤 (同樣不編號、不算進統計；量＝成交金額，盤中那根的金額是估算)。個股小卡 K 線左上角<b>「日±x　2月±y」＝個股漲幅 − 大盤漲幅</b> (百分點；上市股比加權、上櫃股比櫃買；日＝當日，後面那個跟著 K 線範圍：1月/2月/3月＝近 20/40/60 個交易日、週K＝近 100 日、月K＝近 120 日，已還原除權息)，兩個都贏標紅底「強」、兩個都輸標綠底「弱」；篩選「贏盤」(空模式是「輸盤」) 看的是後面那個區間；個股還是昨收、或指數今天的報價沒拿到時不標", 1),
]


if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_idx.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1204f', 'v1205a', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
