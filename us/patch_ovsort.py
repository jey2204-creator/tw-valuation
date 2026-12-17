# 財報對照「驚喜率一覽」加 📅 日期｜💰 市值 排序切換
# python3 patch_ovsort.py       → 產生 us/earnings_test.html
# python3 patch_ovsort.py prod  → 改正式 us/earnings.html
import sys, pathlib
P = pathlib.Path(__file__).parent
src = (P / 'earnings.html').read_text(encoding='utf-8')

def rep(old, new, s):
    assert s.count(old) == 1, old[:60]
    return s.replace(old, new)

s = src
# CSS
s = rep(".ovn{margin:0 0 8px;line-height:1.6}",
        ".ovn{margin:0 0 8px;line-height:1.6}\n"
        ".seg{margin-left:auto;display:inline-flex;border:1px solid var(--line);border-radius:999px;overflow:hidden}"
        ".seg button{font:inherit;font-size:11.5px;font-weight:600;border:0;background:var(--card);color:var(--muted);padding:3px 9px;cursor:pointer}"
        ".seg button.on{background:var(--accent);color:#fff}h2 .seg+.nfo{margin-left:2px}", s)

# 市值：最新季稀釋股數 × 收盤（data/{T}.json），跟著美元／台幣切換
s = rep("  const revS=c=>",
"""  // 市值＝最新季稀釋股數 × 收盤（每日追蹤股的 data/{T}.json；新上市沒資料的排最後）
  const ADR={TSM:5}, CAP={};
  let FX={on:false,rate:32}; try{Object.assign(FX,JSON.parse(localStorage.getItem('fx'))||{})}catch(e){}
  const fxOn=()=>FX.on&&FX.rate>0;
  const capT=m=>{if(m==null)return '';const a=fxOn()?m*FX.rate/100:m/100;return (fxOn()?'≈':'$')+(a>=1e4?(a/1e4).toFixed(2)+'兆':a.toFixed(a<10?1:0)+'億')};
  let OVS='date'; try{OVS=localStorage.getItem('us_earn_sort')==='cap'?'cap':'date'}catch(e){}
  const ovList=()=>OVS!=='cap'?LIST:LIST.map((c,i)=>[c,i]).sort((x,y)=>((CAP[y[0].ticker]??-1)-(CAP[x[0].ticker]??-1))||(x[1]-y[1])).map(x=>x[0]);
  const capReady=Promise.all(LIST.map(async c=>{try{const r=await fetch('data/'+encodeURIComponent(c.ticker)+'.json?t='+T);if(!r.ok)return;
    const d=await r.json(),q=(d.q||[]).filter(x=>x[8]>0),l=d.last||{};if(!q.length||!(l.close>0))return;
    CAP[c.ticker]=q[q.length-1][8]/(ADR[c.ticker]||1)*l.close;}catch(e){}}));
  const revS=c=>""", s)

# 列：公布日後面加市值
s = rep("return `<div class=\"when${r.pending?' est':''}\">${md}${h?' '+h:''}${r.notYet?' · 待公布':(r.stale?' · 待更新':'')}</div>`;};",
        "const cp=CAP[c.ticker]!=null?`<span style=\"color:var(--muted);font-weight:400\"> · ${capT(CAP[c.ticker])}</span>`:'';\n"
        "      return `<div class=\"when${r.pending?' est':''}\">${md}${h?' '+h:''}${r.notYet?' · 待公布':(r.stale?' · 待更新':'')}${cp}</div>`;};", s)
s = rep("const rows=LIST.map((c,i)=>", "const rows=ovList().map((c,i)=>", s)
s = rep('<h2>📋 驚喜率一覽<button type="button" class="nfo"',
        '<h2>📋 驚喜率一覽<span class="seg" role="group" aria-label="排序"><button type="button" data-ovs="date"${OVS===\'date\'?\' class="on"\':\'\'}>📅 日期</button><button type="button" data-ovs="cap"${OVS===\'cap\'?\' class="on"\':\'\'}>💰 市值</button></span><button type="button" class="nfo"', s)
s = rep("「自動」= 只有自動層，尚無分析。${autoNote()}",
        "「自動」= 只有自動層，尚無分析。💰 市值＝最新季稀釋股數 × 最新收盤${fxOn()?'（台幣以固定匯率 '+FX.rate+' 換算，跟估值看板的幣別設定）':''}，剛掛牌還沒有季資料的（如 ANT）顯示在最後；排序會記在這支手機。${autoNote()}", s)
# 下方長條圖跟一覽同順序
s = rep("const CAP=40, real=[LIST.map(revS),LIST.map(epsS),LIST.map(rxS)];",
        "const L=ovList(), CAPX=40, real=[L.map(revS),L.map(epsS),L.map(rxS)];", s)
s = rep("const clip=a=>a.map(v=>v==null?null:Math.max(-CAP,Math.min(CAP,v)));",
        "const clip=a=>a.map(v=>v==null?null:Math.max(-CAPX,Math.min(CAPX,v)));", s)
s = rep("el.parentElement.style.height=(90+LIST.length*58)+'px';", "el.parentElement.style.height=(90+L.length*58)+'px';", s)
s = rep("data:{labels:LIST.map(c=>c.ticker),datasets:[", "data:{labels:L.map(c=>c.ticker),datasets:[", s)
s = rep("min:-CAP-15,max:CAP+15,ticks:{callback:v=>Math.abs(v)>CAP?'':v+'%'}",
        "min:-CAPX-15,max:CAPX+15,ticks:{callback:v=>Math.abs(v)>CAPX?'':v+'%'}", s)
# 點切換
s = rep("  // ---------- 路由：#TICKER 或 #（總覽） ----------",
"""  document.addEventListener('click',e=>{const b=e.target.closest('[data-ovs]');if(!b||b.dataset.ovs===OVS)return;OVS=b.dataset.ovs;
    try{localStorage.setItem('us_earn_sort',OVS)}catch(_){}if(current==='ALL')render();});
  // ---------- 路由：#TICKER 或 #（總覽） ----------""", s)
s = rep("  route();\n})();", "  route();\n  capReady.then(()=>{if(current==='ALL'){const y=scrollY;render();scrollTo(0,y);}});\n})();", s)

prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
out = P / ('earnings.html' if prod else 'earnings_test.html')
out.write_text(s, encoding='utf-8')
print('wrote', out)
