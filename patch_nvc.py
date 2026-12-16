#!/usr/bin/env python3
"""2026-12-16 美股站新增「⚡ 輝達危機」事件主題（us/data/nvc.json），排在波克夏 13F 後面。
成份股依 nvc.json 分組（⚪ 基準／🟢 受益／🟡 誰贏都賺／🔴 受害），細分欄前面標組別。
主題頁摘要下方加「危機對照表」：事件日（11/12）前一交易日收盤起算漲跌、相對 NVDA（點）、近 60 日 β（對 NVDA）、判讀；資料全用 data/ohlc 日 K，前端即時算。
台股這邊：台積電、世芯-KY、創意、聯發科。
用法：python3 patch_nvc.py → us/index_test_nvc.html；python3 patch_nvc.py prod → 改 us/index.html
"""
import sys
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
s=open('us/index.html',encoding='utf-8').read()
def rep(old,new,n=1):
    global s
    assert s.count(old)==n,(s.count(old),old[:70]);s=s.replace(old,new)

rep("let SOX={w:{}},NDX={w:{}},DJI={w:{}},BRK={w:{}},SPX={w:{}},IXC=SOX;",
    "let SOX={w:{}},NDX={w:{}},DJI={w:{}},BRK={w:{}},SPX={w:{}},NVC=null,IXC=SOX;\n"
    "const nvcTheme=x=>NVC&&Array.isArray(NVC.g)?[{id:'nvc',name:NVC.name||'⚡ 輝達危機',stocks:NVC.g.flatMap(g=>Object.entries(g.s).map(([u,r])=>[u,g.lb+'・'+r])),tw:(NVC.tw||[]).map(x=>[x[0],TWN[x[0]]||x[1]||x[0]]),dem:false,...x}]:[];\n")
# 主題順序：波克夏 13F 後面
rep("  g.unshift(...brkTheme({uso:true}));","  g.unshift(...nvcTheme({uso:true}));\n  g.unshift(...brkTheme({uso:true}));")
rep("...spxTheme({}),...brkTheme({}));","...spxTheme({}),...brkTheme({}),...nvcTheme({}));")
rep("const DEF_ORDER=['ndx','sox','dji','spx','brk',","const DEF_ORDER=['ndx','sox','dji','spx','brk','nvc',")
rep("  try{const r=await fetch('data/brk.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)BRK=j}}catch(e){}",
    "  try{const r=await fetch('data/brk.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)BRK=j}}catch(e){}\n"
    "  try{const r=await fetch('data/nvc.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&Array.isArray(j.g))NVC=j}}catch(e){}")
# 版面：摘要下方放危機對照表
rep('  <p class="tsum" id="tSum"></p>\n',
    '  <p class="tsum" id="tSum"></p>\n  <div id="tNvc" hidden></div>\n')
rep("#tTwSec h2.sec{margin-top:22px}",
    "#tTwSec h2.sec{margin-top:22px}\n"
    "#tNvc{margin:8px 0 10px}#tNvc .twcmp td{font-size:12.5px}#tNvc .twcmp td:first-child{color:var(--fg)}#tNvc .twcmp td:first-child small{white-space:nowrap}\n"
    "#tNvc .gh td{border-top:1px solid var(--line);font-family:var(--f-body);font-size:11px;color:var(--muted);font-weight:600;text-align:left;padding-top:6px}\n"
    "#tNvc .nv{font-size:11.5px;font-family:var(--f-body);font-weight:600}#tNvc .nsum{font-size:12.5px;margin:6px 2px 0;line-height:1.6}#tNvc .nft{font-size:11px;color:var(--muted);margin:4px 2px 0;line-height:1.55}")
rep("  IXC=t.id==='ndx'?NDX:t.id==='dji'?DJI:t.id==='brk'?BRK:t.id==='spx'?SPX:SOX;",
    "  IXC=t.id==='ndx'?NDX:t.id==='dji'?DJI:t.id==='brk'?BRK:t.id==='spx'?SPX:SOX;nvcRender(t);")
# 危機對照表
rep("function twRender(t){",
r"""// ⚡ 輝達危機：事件日前一交易日收盤起算、相對 NVDA、近 N 日 β（對 NVDA，日報酬）
function nvcRender(t){const el=$('tNvc');if(t.id!=='nvc'||!NVC){el.hidden=true;el.innerHTML='';return}el.hidden=false;
  el.innerHTML='<div class="twcmp"><span class="meta">危機對照計算中…</span></div>';
  const B=NVC.base||'NVDA',ev=NVC.ev,N=NVC.beta||60,all=NVC.g.flatMap(g=>Object.keys(g.s));
  Promise.all(all.map(id=>getO(id))).then(os=>{if(CUR_T!=='nvc')return;const O=Object.fromEntries(all.map((id,i)=>[id,os[i]]));
    const since=o=>{const k=o&&o.k;if(!k||k.length<2)return null;let i=k.length-1;while(i>=0&&k[i][0]>=ev)i--;if(i<0||!(k[i][4]>0))return null;const l=k[k.length-1];return {v:(l[4]/k[i][4]-1)*100,b:k[i][0],l:l[0]}};
    const rets=o=>{const k=(o&&o.k)||[],m={};for(let i=1;i<k.length;i++)if(k[i-1][4]>0)m[k[i][0]]=k[i][4]/k[i-1][4]-1;return m};
    const rb=rets(O[B]),bd=Object.keys(rb).sort().slice(-N);
    const beta=id=>{if(id===B)return {b:1,c:1};const ri=rets(O[id]),d=bd.filter(x=>ri[x]!=null);if(d.length<N*.8)return null;
      const x=d.map(z=>rb[z]),y=d.map(z=>ri[z]),mx=x.reduce((a,b)=>a+b,0)/x.length,my=y.reduce((a,b)=>a+b,0)/y.length;
      let sxy=0,sxx=0,syy=0;x.forEach((v,j)=>{sxy+=(v-mx)*(y[j]-my);sxx+=(v-mx)**2;syy+=(y[j]-my)**2});return sxx&&syy?{b:sxy/sxx,c:sxy/Math.sqrt(sxx*syy)}:null};
    const S=Object.fromEntries(all.map(id=>[id,since(O[id])])),bv=S[B]?S[B].v:null;
    const verdict=(k,r)=>r==null||k==='base'?'':k==='win'?(r>0?'<span class="nv vu">✅ 跑贏</span>':'<span class="nv vd">❌ 沒跑贏</span>'):k==='lose'?(r<0?'<span class="nv vd">✅ 受傷</span>':'<span class="nv vu">❓ 沒受傷</span>'):(r>0?'<span class="nv vu">較穩</span>':'<span class="nv vd">一起跌</span>');
    const gm=k=>median(NVC.g.filter(g=>g.k===k).flatMap(g=>Object.keys(g.s)).map(id=>S[id]&&bv!=null?S[id].v-bv:null));
    let rows='';NVC.g.forEach(g=>{rows+=`<tr class="gh"><td colspan="5">${esc(g.lb)}</td></tr>`;Object.keys(g.s).forEach(id=>{const s=S[id],r=s&&bv!=null&&id!==B?s.v-bv:null,be=beta(id);
      rows+=`<tr data-id="${id}" style="cursor:pointer"><td><b>${id}</b><small>${esc(shortOf(stockOf(id))||'')}</small></td><td><span class="${sgc(s&&s.v)}">${s?pct(s.v,1):'—'}</span></td>`+
        `<td><span class="${sgc(r)}">${id===B?'基準':r==null?'—':(r>0?'+':'')+fmt(r,1)}</span></td>`+
        `<td>${be?fmt(be.b,2):'—'}<small>${be&&id!==B?'相關 '+fmt(be.c,2):''}</small></td><td>${verdict(g.k,r)}</td></tr>`})});
    const L=(S[B]||{}).l||'',bs=(S[B]||{}).b||'';const w=gm('win'),lo=gm('lose');
    el.innerHTML=`<div class="twcmp"><table><thead><tr><th>⚡ 危機對照</th><th>${md8(bs)}起</th><th>vs ${B}</th><th>β${N}</th><th>判讀</th></tr></thead><tbody>${rows}</tbody></table></div>`+
      `<p class="nsum">📊 ${esc(NVC.evLbl||md8(ev))}以來 ${B} <b class="${sgc(bv)}">${pct(bv,1)}</b>・🟢 受益組相對 ${B} 中位數 <b class="${sgc(w)}">${w==null?'—':(w>0?'+':'')+fmt(w,1)+' 點'}</b>・🔴 受害組 <b class="${sgc(lo)}">${lo==null?'—':(lo>0?'+':'')+fmt(lo,1)+' 點'}</b>${w!=null?`<br>${w>3?'🟢 受益論點目前有被市場驗證':w<-3?'🔴 受益組沒跑贏輝達：市場還在「一起殺」，不是「換股」':'🟡 受益組跟輝達差不多：還看不出換股效應'}`:''}</p>`+
      `<p class="nft">起算＝${md8(bs)}（${esc(NVC.evLbl||'')}前一交易日）收盤，算到 ${md8(L)}；vs ${B}＝自己的漲跌 − ${B} 的漲跌（百分點）。β${N}＝近 ${N} 個交易日日報酬對 ${B} 的 β：1＝跟輝達同幅度、0＝不受輝達影響、負＝反向；受益股的 β 越低，代表越能跟輝達脫鉤。相關＝相關係數（−1～1）。判讀只看股價有沒有照劇本走，不是買賣訊號；分組手動維護在 nvc.json。點列開個股。</p>`;
    el.querySelectorAll('tr[data-id]').forEach(r=>r.onclick=()=>location.hash='#'+r.dataset.id)})}
function twRender(t){""")
if prod:
    open('us/index.html','w',encoding='utf-8').write(s);print('prod ok');sys.exit()
s=s.replace('<title>','<title>[測試] ',1)
open('us/index_test_nvc.html','w',encoding='utf-8').write(s);print('test ok')
