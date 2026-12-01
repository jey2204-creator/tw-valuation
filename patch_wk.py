#!/usr/bin/env python3
"""2026-12-01 掃描頁：K 線區間列加「週K」鈕（小卡＋放大卡改畫週 K）

用法：python3 patch_wk.py            → 讀 scan.html，輸出 beta_scan_wk.html
      python3 patch_wk.py prod       → 直接改 scan.html（已套用過會因 assert 中止）

起因：世杰 12/1 18:45 貼高價股前50掃描頁截圖說「想看週線」；選 🅰️（小卡切週K），18:47 說「照 🅰️ 做 beta」。
做法（只改前端，資料沿用 chip_s 分片 130 日＝約 26 週）：
  - 第 1 行「1月 2月 3月」後面加「週K」；點哪個就是哪個（週K 與 1/2/3 月互斥），記在 localStorage scanWk。
  - 週 K＝同一週（週一～週五）的日 K 合併：開＝第一天開、高低＝最高最低、收＝最後一天收、量與投信/外資＝加總。
  - 小卡畫最近 20 週；均線改 4 週（紫）／13 週（灰）；紅虛線改前 10 週最高（空模式綠虛線＝前 10 週最低）。
  - 本週還沒走完那根畫虛線外框（跟盤中即時 K 棒同款）。
  - 放大卡：區間鈕變 8週／16週／26週，圖例跟著換；處置底色、注意點、上榜點都併到所在那一週。
  - 排序、篩選、紅框、量比等數字仍照日線算（不變）。海外龍頭小卡一起變週 K。
"""
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
SRC = 'scan.html'
OUT = 'scan.html' if PROD else 'beta_scan_wk.html'
VER = 'v1201b'

s = open(SRC, encoding='utf-8').read()
assert 'function wkR(' not in s, '已套用過'


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:90])
    s = s.replace(old, new)


# 1) 按鈕
rep('<button data-n="60">3月</button></span></div>',
    '<button data-n="60">3月</button><button data-n="w" title="週K：一根＝一週 (4 週線、13 週線)">週K</button></span></div>')
# 2) 點擊／記憶
rep("else if(b.dataset.n){N=+b.dataset.n;try{localStorage.setItem('scanN',String(N))}catch(e){}}",
    "else if(b.dataset.n){if(b.dataset.n==='w')WK=1;else{WK=0;N=+b.dataset.n}try{localStorage.setItem('scanN',String(N));localStorage.setItem('scanWk',WK?'1':'0')}catch(e){}}")
rep("if([20,40,60].includes(n))N=n;",
    "if([20,40,60].includes(n))N=n;WK=localStorage.getItem('scanWk')==='1'?1:0;")
rep("else if(b.dataset.n)b.setAttribute('aria-pressed',String(+b.dataset.n===N))",
    "else if(b.dataset.n)b.setAttribute('aria-pressed',String(b.dataset.n==='w'?!!WK:!WK&&+b.dataset.n===N))")

# 3) 週 K 轉換
rep('function drawK(cv,r,NN,opt){\n',
    r'''// ---- 2026-12-01 週K：同一週（週一起算）的日 K 合併成一根；本週還沒走完的那根標 pt（畫虛線外框） ----
let WK=0;const WKN=20;
function wkKey(d){d=String(d);const x=new Date(+d.slice(0,4),+d.slice(4,6)-1,+d.slice(6));x.setDate(x.getDate()-(x.getDay()+6)%7);return x.getFullYear()*1e4+(x.getMonth()+1)*100+x.getDate()}
function wkR(r){if(r._wk)return r._wk;const W=[];let k0=null;
  r.bars.forEach(b=>{const k=wkKey(b.d);if(k!==k0){W.push({d:b.d,ds:[],o:b.o,h:b.h,l:b.l,c:b.c,v:0,t:null,f:null,m240:null});k0=k}const w=W[W.length-1];w.d=b.d;w.ds.push(String(b.d));w.h=Math.max(w.h,b.h);w.l=Math.min(w.l,b.l);w.c=b.c;w.v+=b.v||0;if(b.t!=null)w.t=(w.t||0)+b.t;if(b.f!=null)w.f=(w.f||0)+b.f;if(b.m240!=null)w.m240=b.m240;if(b.live)w.live=b.live});
  const t=tpe(),lw=W[W.length-1];if(lw&&t.dow>=1&&t.dow<=5&&wkKey(lw.d)===wkKey(t.ymd)&&!(t.dow===5&&t.min>=13*60+30&&String(lw.d)===t.ymd))lw.pt=1;
  const n=W.length,P=W.slice(Math.max(0,n-11),n-1),hp=P.map(x=>x.h),lp=P.map(x=>x.l).filter(x=>x>0),at=d=>W.find(x=>x.ds.includes(String(d)));
  const nd={};Object.entries(r.nd||{}).forEach(([d,k])=>{const w=at(d);if(w&&!nd[w.d])nd[w.d]=k});
  const fd={};Object.entries(r.fd||{}).forEach(([d,k])=>{const w=at(d);if(w)fd[w.d]=Math.max(fd[w.d]||0,k)});
  return r._wk={...r,wk:1,bars:W,nd,fd,hi20:hp.length?Math.max(...hp):null,lo20:lp.length?Math.min(...lp):null}}
function drawK(cv,r,NN,opt){if(WK){r=wkR(r);NN=opt.mini?WKN:Math.round(NN/5)}
''')
rep("const lines={};[20,60].forEach(w=>lines[w]=vis.map((x,j)=>ma(w,s+j)));",
    "const WS=r.wk?[4,13]:[20,60],lines={};WS.forEach(w=>lines[w]=vis.map((x,j)=>ma(w,s+j)));")
rep("[20,60].forEach(w=>{g.strokeStyle=MC[w];g.lineWidth=w===60?1.5:1.15;",
    "WS.forEach((w,wi)=>{g.strokeStyle=wi?MC[60]:MC[20];g.lineWidth=wi?1.5:1.15;")
rep("const inb=r.dp.some(([a,b])=>x.d>=a&&x.d<b);",
    "const inb=r.dp.some(([a,b])=>(x.ds||[x.d]).some(dd=>dd>=a&&dd<b));")
rep("const j=vis.findIndex(x=>x.d===NDATE);",
    "const j=vis.findIndex(x=>(x.ds||[x.d]).includes(NDATE));")
rep("if(lb&&lb.live){const j=m-1",
    "if(lb&&(lb.live||lb.pt)){const j=m-1")

# 4) 放大卡：區間鈕與圖例
rep('aria-pressed="${shN===40}">2月</button>', 'aria-pressed="${shN===40}">${WK?\'8週\':\'2月\'}</button>')
rep('aria-pressed="${shN===80}">4月</button>', 'aria-pressed="${shN===80}">${WK?\'16週\':\'4月\'}</button>')
rep('aria-pressed="${shN===130}">6月</button>', 'aria-pressed="${shN===130}">${WK?\'26週\':\'6月\'}</button>')
rep('<div class="leg"><span><i style="background:var(--ma20)"></i>20日</span><span><i style="background:var(--ma60)"></i>60日</span>',
    '<div class="leg">${WK?\'<span><b>週K</b></span>\':\'\'}<span><i style="background:var(--ma20)"></i>${WK?\'4週\':\'20日\'}</span><span><i style="background:var(--ma60)"></i>${WK?\'13週\':\'60日\'}</span>')
rep("前20日${sideS()&&!r.ov&&r.lo20>0?'低':'高'}</span>",
    "${WK?'前10週':'前20日'}${sideS()&&!r.ov&&r.lo20>0?'低':'高'}</span>${WK?'<span><i style=\"width:8px;height:9px;border:1px dashed var(--fg)\"></i>本週未完</span>':''}")

# 5) 頁尾說明＋版本
rep('$(\'foot\').innerHTML=`小卡＝近 ${N} 根日K (',
    '$(\'foot\').innerHTML=`${WK?\'<b>週K 模式</b>：小卡＝近 \'+WKN+\' 根週K (一根＝一週，週一～週五合併)，紫線＝4 週線、灰線＝13 週線、紅虛線＝前 10 週最高 (空模式綠虛線＝前 10 週最低)，投信/外資柱＝每週合計 (籌碼只有近 60 個交易日≈12 週，更早的週沒有柱)；最右邊虛線框＝本週還沒走完；K 線資料 130 日≈26 週，13 週線從第 13 週才開始畫。排序、篩選、紅框、量比仍照日線算。以下為日K說明：\':\'\'}小卡＝近 ${N} 根日K (')
rep('<span style="opacity:.5">v1201a</span>', f'<span style="opacity:.5">{VER}</span>')

open(OUT, 'w', encoding='utf-8').write(s)
print('wrote', OUT)
