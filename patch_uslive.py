#!/usr/bin/env python3
"""2026-12-07 掃描頁：🇺🇸 美股指數盤中即時棒＋置頂指數卡隱藏開關。
世杰 18:08 說「美股開盤時間（台北晚上 10:30～清晨 5 點）的即時走勢、置頂卡的隱藏開關 加給我看」（接續 12/7 美股三大指數小卡，v1207a）。
  盤中棒：Worker yh_^ixic／yh_^sox／yh_^dji（Yahoo，itrust/live/worker.js 同一次 commit 放行）。
      美股盤中（UTC 13:25～21:05，夏令＝台北 21:30～05:00、冬令＝22:30～05:00）每 60 秒問一次；其他時間 10 分鐘一次
      （收盤後、fetch_idx 排程還沒更新前，先接上最後那根）。報價日 > 日K 最後一天才接；小卡左上角盤中改標「美股盤中 23:15」。
  隱藏開關：統計列「置頂 🇺🇸美股 📈大盤」點一下隱藏／顯示（記在這支手機 localStorage scanPinHide）；
      隱藏大盤只是不顯示，個股強弱照算；隱藏美股就不問盤中報價。
用法：python3 patch_uslive.py       → beta_scan_usl.html
      python3 patch_uslive.py prod  → scan.html
只能對 v1207a 的 scan.html 跑一次；頁尾版本換成 v1207b。首頁（index.html）沒有動。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'

FN = r"""
// ---- 2026-12-07 b：🇺🇸 美股指數盤中棒（Worker yh_^ixic…，Yahoo）＋置頂指數卡隱藏開關 ----
const USLV=new Map();let uslAt=0,uslBusy=false;const PHIDE=Object.assign({us:false,tw:false},store.get('scanPinHide')||{});
function usOpen(){const d=new Date(),u=d.getUTCDay(),m=d.getUTCHours()*60+d.getUTCMinutes();return u>=1&&u<=5&&m>=13*60+25&&m<=21*60+5}   // 美東 9:30～16:00（含夏令／冬令的範圍）
function uslWant(){if(document.visibilityState!=='visible'||MODE==='v'||!IXUS.length||PHIDE.us)return false;return Date.now()-uslAt>(usOpen()?55e3:6e5)}
async function usLive(){if(uslBusy||!uslWant())return;uslBusy=true;uslAt=Date.now();
  try{const ctl=new AbortController(),to=setTimeout(()=>ctl.abort(),15000);const res=await fetch(LIVE_API+'/?s='+IXUS.map(c=>'yh_'+encodeURIComponent('^'+c.toLowerCase())).join(',')+'&src=yahoo',{signal:ctl.signal,cache:'no-store'});clearTimeout(to);
    const j=await res.json();let ch=0;(j&&j.q||[]).forEach(q=>{const c=String(q&&q.c||'').replace('^','').toUpperCase();if(!IXN[c]||!IXN[c][4]||q.z==null||!q.d)return;
      const o=USLV.get(c);if(!o||o.z!==q.z||o.d!==q.d||o.t!==q.t)ch++;USLV.set(c,{...q,c,v:q.v?q.v/1e8:0,src:'yahoo'})});
    if(ch&&typeof CUR_IDS!=='undefined'&&CUR_IDS&&CUR_IDS.some(c=>USLV.has(c)))lvRepaint()}catch(e){}
  uslBusy=false}
setInterval(()=>usLive(),30000);document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')usLive()});
function pinSw(){if(MODE==='v')return '';const g=[];if(IXUS.length)g.push(['us','🇺🇸美股']);if(IXOK)g.push(['tw','📈大盤']);if(!g.length)return '';
  return '・置頂 '+g.map(([k,t])=>`<button class="psw" data-psw="${k}" aria-pressed="${!PHIDE[k]}" title="點一下${PHIDE[k]?'顯示':'隱藏'}${t}指數小卡">${t}</button>`).join(' ')}
document.addEventListener('click',e=>{const b=e.target&&e.target.closest&&e.target.closest('.psw');if(!b)return;e.preventDefault();e.stopPropagation();const k=b.dataset.psw;PHIDE[k]=!PHIDE[k];store.set('scanPinHide',PHIDE);render();if(k==='us')usLive()},true);
"""

edits = [
    ("const IXUS=[];\n", "const IXUS=[];\n" + FN.lstrip('\n'), 1),
    # build：美股有盤中報價（日期比日K 新）就暫時塞進 LIVE 讓 build0 接上今天那根
    ("function build(c){const r=build0(c);if(!r||!IXN[c])return r;",
     "function build(c){const uq=IXN[c]&&IXN[c][4]&&USLV.get(c),sh=SHARD[c.slice(0,2)],ul=!!(uq&&sh&&sh.days&&String(uq.d)>String(sh.days[sh.days.length-1]));if(ul)LIVE.set(c,uq);let r;try{r=build0(c)}finally{if(ul)LIVE.delete(c)}if(!r||!IXN[c])return r;", 1),
    ("if(L.live){const q=LIVE.get(c)", "if(L.live&&!IXN[c][4]){const q=LIVE.get(c)", 1),
    ("r.us=IXN[c][4]||0;", "r.us=IXN[c][4]||0;r.ult=r.us&&L.live&&usOpen()?String(L.lt||'').slice(0,5):'';", 1),
    ("美股 ${md(r.d)}</span>", "${r.ult?'美股盤中 '+r.ult:'美股 '+md(r.d)}</span>", 1),
    # 統計列「⏳ N 檔延遲約20分」不算美股指數
    ("function dlZ(){const n=ROWS.filter(r=>{const lb=r.bars[r.bars.length-1];return lb&&lb.live==='yahoo'}).length;",
     "function dlZ(){const n=ROWS.filter(r=>{const lb=r.bars[r.bars.length-1];return !r.us&&lb&&lb.live==='yahoo'}).length;", 1),
    # 隱藏開關
    ("function rowsK(){const S=sideS();let R=ROWS.filter(r=>r.pin||(",
     "function rowsK(){const S=sideS();let R=ROWS.filter(r=>!(r.us&&PHIDE.us)&&!(r.ix&&!r.us&&PHIDE.tw)).filter(r=>r.pin||(", 1),
    ("${rsZ(RS)}・點小卡放大<span id=\"pfS\"></span>", "${rsZ(RS)}${pinSw()}・點小卡放大<span id=\"pfS\"></span>", 1),
    (".km.pin{background:color-mix(in srgb,var(--accent) 6%,var(--card))}",
     ".km.pin{background:color-mix(in srgb,var(--accent) 6%,var(--card))}\n.cnt .psw{font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--line);border-radius:9px;padding:0 6px;margin:0 1px;line-height:1.5}.cnt .psw[aria-pressed=false]{opacity:.45;text-decoration:line-through}", 1),
    ("render();nxPaint();liveKick();if(MODE==='v')valKick();", "render();nxPaint();liveKick();usLive();if(MODE==='v')valKick();", 1),
    ("量＝量比，費半沒有量；不算強弱)", "量＝量比，費半沒有量；不算強弱；美股盤中 (台北約 21:30／22:30～05:00) 接 Yahoo 即時棒，左上角標「美股盤中 時:分」)；統計列「置頂 🇺🇸美股 📈大盤」點一下可隱藏／顯示 (記在這支手機；隱藏大盤時個股強弱照算)", 1),
]

if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_usl.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1207a', 'v1207b', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
