#!/usr/bin/env python3
"""個股頁「董監持股」卡 (大戶持股卡後面)。
2026/12/26 世杰說個股「想看董監持股」→ 選「照 ① 出 beta」：一列薄條 (董監持股% / 質押比 / 選任以來增減)＋紅綠燈標籤＋明細表預設收起。
資料：fetch_dir.py → data/dir_s/<代號前兩碼>.json (證交所／櫃買開放資料，每月一份)。

用法：python3 patch_dir.py        → beta_dir.html
      python3 patch_dir.py prod   → index.html (只能跑一次，錨點找不到會中止)
"""
import sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
s = open('index.html', encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit(f'錨點出現 {c} 次 (預期 {n})：{old[:60]}')
    s = s.replace(old, new)

# 1) 導覽列
rep('<a href="#tdw">大戶</a>', '<a href="#tdw">大戶</a><a href="#dir">董監</a>')

# 2) 卡片 (大戶持股卡後、三率前)
rep('''<section class="card" id="margin">''',
'''<section class="card" id="dir">
  <h2 style="display:flex;align-items:center;gap:8px;white-space:nowrap">董監持股 <small>月｜公司申報</small></h2>
  <p class="take tight" id="tDir"></p>
  <div class="sx thin" id="dirK" hidden></div>
  <details class="ind" id="dirMore" hidden><summary><span id="dirSum">董監明細</span><span>▾</span></summary><div class="tbl"><table id="tbDir"></table></div></details>
  <p class="foot" id="fDir"></p>
  <p class="foot" id="fDir2" hidden></p>
</section>
<style>#dir .take.tight{margin-bottom:4px}#dirMore summary{padding:7px 10px;font-size:13px}#dirMore .tbl{padding:0 6px 4px}#tbDir{font-size:12px}#tbDir th,#tbDir td{padding:4px 3px}#tbDir th:nth-child(-n+2),#tbDir td:nth-child(-n+2){text-align:left;font-family:inherit}#tbDir td:nth-child(2){max-width:6.5em;overflow:hidden;text-overflow:ellipsis}#tbDir tr.p td{color:var(--muted)}#tbDir tr.b td{font-style:italic}#tbDir td.hi{color:var(--up);font-weight:600}</style>
<section class="card" id="margin">''')

# 3) 進個股頁時初始化
rep('tdwInit(D.id);renderGuide();', 'tdwInit(D.id);dirInit(D.id);renderGuide();')

# 4) 程式
rep('''// ---- 逐日籌碼（chip.json）''',
r'''// ---- 董監持股（每月申報）：讀本站 data/dir_s/<前兩碼>.json 分片（fetch_dir.py；證交所／櫃買開放資料「董監事持股餘額明細」） ----
let DIRD=null,DIRM=null,DIRID=null,DIRIO=null,DIRL=null;
async function loadDir(id){
  if(DIRL===id)return;DIRL=id;
  $('tDir').innerHTML='<div class="y10msg">⏳ 載入董監持股…</div>';
  try{
    const g=String(id).slice(0,2);let v=null,m=null;
    if(/^\d\d$/.test(g)){const r=await fetch(`data/dir_s/${g}.json?t=${Math.floor(Date.now()/3e5)}`);if(r.ok){const j=await r.json();v=j.d&&j.d[id]||null;m=j.m||[]}}
    if(DIRID!==id)return;DIRL=null;
    if(!v){$('tDir').innerHTML='<div class="y10msg">這檔沒有董監持股申報資料 (ETF、興櫃或剛上市)</div>';return}
    DIRD=v;DIRM=m;renderDir();
  }catch(e){DIRL=null;if(DIRID!==id)return;$('tDir').innerHTML=`<div class="y10msg">⚠️ ${e.message}<br><button type="button" id="dirRe">重試</button></div>`;$('dirRe').onclick=()=>loadDir(id)}
}
function dirInit(id){
  if(DIRID===id&&(DIRD||DIRL===id)){if(DIRD)renderDir();return}
  DIRID=id;DIRD=null;DIRL=null;$('dirK').hidden=true;$('dirK').innerHTML='';$('fDir').textContent='';$('dirMore').hidden=true;$('dirMore').open=false;$('fDir2').hidden=true;$('dir').classList.remove('open');
  $('tDir').innerHTML='<div class="y10msg">滑到這裡會自動載入</div>';
  if(DIRIO)DIRIO.disconnect();
  if(!('IntersectionObserver' in window)){loadDir(id);return}
  DIRIO=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)){DIRIO.disconnect();loadDir(id)}},{rootMargin:'600px 0px'});
  DIRIO.observe($('dir'));
}
function renderDir(){
  if(!DIRD)return;
  const o=DIRD,[hold,pl,elect]=o.t,sh=o.sh||(D&&D.shares?D.shares*1e8:null);
  const pct=sh&&hold?hold/sh*100:null,plr=hold>0?pl/hold*100:null,zh=v=>Math.abs(v)>=1e7?fmt(v/1e7,Math.abs(v)>=1e9?0:1)+'萬張':fmt(Math.round(v/1000))+'張';
  // 歷史 (本站每月存一份)：H＝有資料的月份
  const H=(o.h||[]).map((x,i)=>x?{m:DIRM[i],h:x[0],p:x[1]}:null).filter(Boolean),L=H.length-1,pv=L>0?H[L-1]:null;
  const dM=pv&&pv.h?(hold/pv.h-1)*100:null,dMp=pv&&sh?(hold-pv.h)/sh*100:null;
  let st=0;for(let i=L;i>0;i--){if(H[i].h<H[i-1].h)st++;else break}
  const dE=elect>0?(hold/elect-1)*100:null;
  const tag=!hold?['','⚪ 董監沒有持股']:plr>=50?['bad','🔴 質押偏高']:plr>=30?['mid','🟠 質押留意']:st>=3?['mid','🟠 連續減持']:dE!=null&&dE<=-20?['mid','🟠 任內減持']:['ok','🟢 沒有警訊'];
  const short={'⚪ 董監沒有持股':'全體董監申報持股為 0 (常見於外資母公司、法人代表制)','🔴 質押偏高':`董監把 <strong>${fmt(plr,0)}%</strong> 的持股拿去質押，股價急跌時可能被迫賣股`,'🟠 質押留意':`董監質押了 <strong>${fmt(plr,0)}%</strong> 的持股，留意大跌時的追繳壓力`,'🟠 連續減持':`董監持股已連 <strong>${st} 個月</strong>減少`,'🟠 任內減持':`董監持股比選任時少 <strong>${fmt(-dE,0)}%</strong>`,'🟢 沒有警訊':'質押比低、持股沒有明顯減少'}[tag[1]];
  $('tDir').innerHTML=`<span class="pill ${tag[0]}">${tag[1]}</span> ${short}`+(tag[0]==='ok'&&pct!=null&&pct<3?'・持股比低，看變化比看高低有用':'')+` <span class="y10tip" data-dirt>${$('dir').classList.contains('open')?'收起 ▴':'說明 ▾'}</span>`;
  const sg=(v,d=1,u='%')=>v==null?'':(v>0?'+':'')+fmt(v,d)+u;
  $('dirK').hidden=false;$('dirK').innerHTML=[
    ['董監持股',pct==null?zh(hold):fmt(pct,pct<1?2:1)+'%',dMp,dMp==null?(pct==null?'&nbsp;':zh(hold)):'月'+sg(dMp,2,'點')],
    ['質押比',plr==null?'—':plr?fmt(plr,plr<1?2:1)+'%':'0%',null,pl?zh(pl):'沒有質押',plr>=30?(plr>=50?'bad':'mid'):''],
    ['選任以來',dE==null?'—':hold===elect?'0%':sg(dE,Math.abs(dE)<10?1:0),dE,elect?(hold===elect?'沒有變動':(hold>elect?'+':'−')+zh(Math.abs(hold-elect))):'&nbsp;']]
    .map(([a,b,c,i,k])=>`<div class="${sign(c==null||Math.abs(c)<0.005?null:c)}"><span>${a}</span><b${k==='bad'?' style="color:var(--up)"':''}>${b}</b><i>${i}</i></div>`).join('');
  // 明細表
  const R=o.r||[],kn={d:'',i:'',p:'p',b:'b'};
  $('dirMore').hidden=!R.length;$('dirSum').textContent=`董監明細 ${o.n} 人`+(R.some(r=>r[5]==='b')?'＋大股東':'');
  $('tbDir').innerHTML='<tr><th>職稱</th><th>姓名</th><th>持股</th><th>占股本</th><th>質押</th></tr>'+R.map(r=>{const q=r[3]>0?r[4]/r[3]*100:null;
    return `<tr class="${kn[r[5]]}"><td>${r[5]==='p'?'↳代表':r[0]}</td><td title="${r[1]}">${r[1]}</td><td>${r[3]?zh(r[3]):'0'}</td><td>${sh&&r[3]?fmt(r[3]/sh*100,2)+'%':'—'}</td><td class="${q>=50?'hi':''}">${q?fmt(q,0)+'%':'—'}</td></tr>`}).join('');
  const ym=String(o.ym||'');
  $('fDir').innerHTML=`${ym.slice(0,4)}/${ym.slice(4)} 月底申報`+(H.length<2?'・月變化從下個月開始顯示':`・本站累積 ${H.length} 個月`)+' <span style="opacity:.5">v1226a</span>';
  $('fDir2').hidden=!$('dir').classList.contains('open');
  $('fDir2').textContent='董監持股＝全體董事、監察人 (含獨立董事) 本人名下的股數 ÷ 已發行股數，同一人掛兩個職稱只算一次；法人董事派的代表人 (表中 ↳、灰字) 個人持股不計入，斜體是持股 10% 以上的大股東。質押比＝董監設質股數 ÷ 董監持股：≥50% 🔴、30～50% 🟠 (股價大跌會被銀行追繳，補不出來就斷頭賣股)。選任以來＝目前持股對比當選時持股，少 20% 以上 🟠；減資、改選換人也會讓這個數字變動，要搭配明細看。連續 3 個月減少 🟠。大型股、外資或官股主導的公司董監持股本來就低，看變化與質押比，比看持股高低重要。資料落後：公司每月 15 日前申報上個月底的數字，看到時通常已過 2～6 週。資料：證交所、櫃買中心開放資料 (本站每天排程檢查)。';
}
$('dir').addEventListener('click',e=>{if(!DIRD||!e.target.closest('[data-dirt],#tDir .pill'))return;const o=$('dir').classList.toggle('open');$('fDir2').hidden=!o;const t=$('dir').querySelector('[data-dirt]');if(t)t.textContent=o?'收起 ▴':'說明 ▾'});
// ---- 逐日籌碼（chip.json）''')

if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_dir.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
