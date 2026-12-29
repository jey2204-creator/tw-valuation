#!/usr/bin/env python3
"""個股頁「資料載入失敗」處理 (① 講清楚＋重試、不留上一檔的圖；② 查不到時用這支手機上次存的資料)。
2026/12/29 世杰貼截圖：底部列已換到潤弘 2597，三率／EPS 卡還是興富發 2542；捲到最上面是「資料載入失敗：Load failed」。
原因：load() 失敗時只在頁面最上方顯示訊息，下面的卡片維持上一檔；另外兩次 load() 重疊時，慢的那次會蓋掉新的。

用法：python3 patch_lfail.py        → beta_lfail.html
      python3 patch_lfail.py prod   → index.html (只能跑一次，錨點找不到會中止)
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

# ---- CSS ----
rep(".err{color:var(--up);font-size:13px}",
    ".err{color:var(--up);font-size:13px}"
    ".err.lf{color:var(--ink,inherit);background:var(--card);border:1px solid var(--line);border-left:4px solid var(--up);border-radius:12px;padding:14px 14px 12px;margin:10px 0;font-size:14px;line-height:1.6}"
    ".err.lf b{display:block;color:var(--up);font-size:15.5px;margin-bottom:4px}"
    ".err.lf small{display:block;color:var(--muted);font-size:12px;margin-top:6px}"
    ".lfbtn{margin-top:10px;font:inherit;font-size:14px;font-weight:700;color:var(--accent);background:transparent;border:1.5px solid var(--accent);border-radius:999px;padding:7px 18px;cursor:pointer}"
    ".lstale{background:color-mix(in srgb,var(--warm) 12%,transparent);border:1px solid color-mix(in srgb,var(--warm) 45%,transparent);border-radius:10px;padding:8px 10px;margin:8px 0;font-size:12.5px;line-height:1.55;display:flex;gap:8px;align-items:center;justify-content:space-between}"
    ".lstale[hidden]{display:none}.lstale .lfbtn{margin-top:0;flex:none;padding:5px 14px;font-size:13px}"
    "body.lfail[data-view=stock] section.card,body.lfail[data-view=stock] nav.chips,body.lfail[data-view=stock] #valStrip,body.lfail[data-view=stock] #pegNote,"
    "body.lfail[data-view=stock] #px,body.lfail[data-view=stock] #asof,body.lfail[data-view=stock] .chgw,body.lfail[data-view=stock] #sal,body.lfail[data-view=stock] #aiL,body.lfail[data-view=stock] #indCmp{display:none!important}")

# ---- HTML：舊資料提示列 ----
rep('<p class="err" id="err" hidden></p>', '<p class="err" id="err" hidden></p>\n<div class="lstale" id="lStale" hidden></div>')

# ---- ② 查不到時用上次存的資料；存不下時先丟最舊的 ----
rep("""  if(c&&Date.now()-c.t<6*3600e3)return c.d;
  const d=await live(id);store.set(k,{t:Date.now(),d});return d;
}""",
"""  if(c&&Date.now()-c.t<6*3600e3)return c.d;
  try{const d=await live(id);liveSave(k,{t:Date.now(),d});return d}
  catch(e){if(c&&c.d&&c.d.riv&&c.d.q&&c.d.rev)return {...c.d,staleAt:c.t||0,staleWhy:lfMsg(e)};throw e}   // 2026-12-29：即時查詢失敗 → 用這支手機上次存的 (標示日期)
}
// 即時查詢結果存 localStorage；空間滿了就從最舊的個股開始丟，直到存得下 (原本存不下就默默放棄)
function liveSave(k,v){let s;try{s=JSON.stringify(v)}catch(e){return}
  for(let n=0;n<60;n++){try{localStorage.setItem(k,s);return}catch(e){
    let ok=null,ot=Infinity;try{for(let i=0;i<localStorage.length;i++){const kk=localStorage.key(i);if(!/^live(6|E1)_/.test(kk)||kk===k)continue;
      const m=/^\\{"t":(\\d+)/.exec(localStorage.getItem(kk)||''),t=m?+m[1]:0;if(t<ot){ot=t;ok=kk}}}catch(_){return}
    if(!ok)return;try{localStorage.removeItem(ok)}catch(_){return}}}}
const lfMsg=e=>{const m=String(e&&e.message||e||'');return /load failed|failed to fetch|networkerror|network request|timed? ?out|abort/i.test(m)?'連不到資料來源 (FinMind)。可能是網路不穩，或免費查詢額度用完 (約 1 小時後恢復)':m};
const lfTime=t=>{const d=new Date(t);return `${d.getMonth()+1}/${d.getDate()} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`};
let LSEQ=0;
function lfRetry(id){const k=document.body.classList.contains('lfail')?null:curSec();D=null;load(id).then(()=>{if(k)requestAnimationFrame(()=>goSec(k))})}
// ① 載入失敗：不留上一檔的圖與數字，只剩「哪一檔失敗、為什麼、重試」
function lfShow(id,e){
  D=null;const nm=nameOf(id);
  {const it=LIST.find(x=>x[0]===id);$('meta').textContent=it?`${it[2]}・${it[3]}`:''}
  $('code').textContent=id;$('nm').textContent=nm;document.title=`${id} ${nm} 載入失敗`;$('asof').textContent='';$('asof').dataset.d='';
  document.body.classList.add('lfail');$('lStale').hidden=true;
  const el=$('err');el.classList.add('lf');
  el.innerHTML=`<b>${esc(nm)} ${esc(id)} 資料載入失敗</b>${esc(lfMsg(e))}<small>這檔在這支手機還沒有存過資料，所以沒有舊資料可以先顯示。底部的 ‹ › 仍可切到其他檔。</small><button type="button" class="lfbtn" id="lfBtn">重試</button>`;
  el.hidden=false;$('lfBtn').onclick=()=>lfRetry(id);scrollTo(0,0);
}
function lfStale(d){
  const el=$('lStale');if(!d.staleAt){el.hidden=true;return}
  const t=lfTime(d.staleAt);
  el.innerHTML=`<span>⚠️ 即時查詢失敗，以下是 <b>${t}</b> 存在這支手機的舊資料 (收盤 ${esc(String(d.last&&d.last.date||'').slice(5).replace('-','/'))})。</span><button type="button" class="lfbtn" id="lsBtn">重試</button>`;
  el.hidden=false;$('lsBtn').onclick=()=>lfRetry(d.id);
  document.querySelectorAll('section.card>h2').forEach(h=>h.dataset.who=`${$('nm').textContent} ${d.id} ⚠️${t.split(' ')[0]} 舊資料`);
}""")

# ---- load()：只認最後一次要求；失敗走 lfShow ----
rep("""async function load(id){
  document.body.classList.add('dim');$('asof').textContent=`載入 ${id} 中…`;$('asof').dataset.d='';$('asof').classList.remove('stale');$('err').hidden=true;
  try{
    const d=await getData(id);""",
"""async function load(id){
  const seq=++LSEQ;   // 2026-12-29：連按 ‹ › 時只認最後一次，慢回來的舊結果直接丟掉
  document.body.classList.add('dim');document.body.classList.remove('lfail');$('asof').textContent=`載入 ${id} 中…`;$('asof').dataset.d='';$('asof').classList.remove('stale');$('err').hidden=true;$('err').classList.remove('lf');$('lStale').hidden=true;
  try{
    const d=await getData(id);
    if(seq!==LSEQ)return;""")
rep("    await injectFlash(d);injectGuide(d);\n", "    await injectFlash(d);if(seq!==LSEQ)return;injectGuide(d);\n")
rep("    header();render();\n", "    header();render();lfStale(d);\n")
rep("""  }catch(e){$('err').textContent='資料載入失敗：'+e.message;$('err').hidden=false;$('asof').textContent=''}""",
    """  }catch(e){if(seq!==LSEQ)return;lfShow(id,e)}""")

# 離開個股頁時收掉失敗畫面
rep("const show=v=>{pnShut();", "const show=v=>{pnShut();if(v!=='stock')document.body.classList.remove('lfail');")

if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_lfail.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
