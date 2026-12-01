#!/usr/bin/env python3
"""2026-12-01 掃描頁：K 線區間列加「月K」（小卡 36 個月、放大卡 2/3/5 年）

用法：python3 patch_mk.py            → 讀 scan.html，輸出 beta_scan_mk.html
      python3 patch_mk.py prod       → 直接改 scan.html（已套用過會因 assert 中止）

起因：世杰 12/1 18:56 貼投信買超前20（週K）截圖說想看月線；K 線分片只有 130 日（約 7 根月K），
     選 🅰️「新增月K資料檔」，18:57 說「照 🅰️ 做 beta」。
資料：data/mk/NN.json（fetch_mk.py＋mk.yml，Yahoo 近 5 年月K）只補 130 日以前的月份；
     分片涵蓋的月份（含盤中即時那根）由前端用日K合併。月與月之間開盤／前月收盤 <0.65 或 >1.55 視為分割，之前的月份概略還原。
畫面：均線 6 個月（紫）／12 個月（灰）；紅虛線＝前 12 個月最高（空模式綠虛線＝最低）；
     籌碼只有 60 日 → 月K不畫投信/外資柱，改畫月成交量柱；本月還沒走完那根虛線外框；座標軸標年份。
     排序、篩選、紅框、量比仍照日線算。
"""
import re
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
SRC = 'scan.html'
OUT = 'scan.html' if PROD else 'beta_scan_mk.html'
VER = 'v1201m'

s = open(SRC, encoding='utf-8').read()
assert 'function mkR(' not in s, '已套用過'


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:90])
    s = s.replace(old, new)


# 1) 按鈕＋狀態（WK：0 日K／1 週K／2 月K）
rep('<button data-n="w" title="週K：一根＝一週 (4 週線、13 週線)">週K</button>',
    '<button data-n="w" title="週K：一根＝一週 (4 週線、13 週線)">週K</button><button data-n="m" title="月K：一根＝一個月 (6 月線、12 月線)">月K</button>')
rep("if(b.dataset.n==='w')WK=1;else{WK=0;N=+b.dataset.n}",
    "if(b.dataset.n==='w')WK=1;else if(b.dataset.n==='m')WK=2;else{WK=0;N=+b.dataset.n}")
rep("localStorage.setItem('scanWk',WK?'1':'0')", "localStorage.setItem('scanWk',String(WK))")
rep("WK=localStorage.getItem('scanWk')==='1'?1:0;", "WK=+localStorage.getItem('scanWk')||0;if(WK!==1&&WK!==2)WK=0;")
rep("String(b.dataset.n==='w'?!!WK:!WK&&+b.dataset.n===N)",
    "String(b.dataset.n==='w'?WK===1:b.dataset.n==='m'?WK===2:!WK&&+b.dataset.n===N)")

# 2) 月K 轉換
rep('function drawK(cv,r,NN,opt){if(WK){r=wkR(r);NN=opt.mini?WKN:Math.round(NN/5)}',
    r'''// ---- 2026-12-01 月K：130 日以前的月份讀 data/mk/NN.json（Yahoo），之後的月份用日K合併（含即時那根） ----
let MKS={},MKTM=0;const MKN=36;
function mkLoad(g){if(MKS[g]!==undefined)return;MKS[g]=0;fetch('data/mk/'+g+'.json?t='+Math.floor(Date.now()/36e5)).then(r=>r.ok?r.json():null).catch(()=>null).then(j=>{MKS[g]=j&&j.m?j:null;clearTimeout(MKTM);MKTM=setTimeout(()=>{if(WK!==2)return;const top=scrollY;render();scrollTo(0,top);if(openI>=0)fillSheet()},80)})}
function mkR(r){if(r._mk)return r._mk;const g=String(r.c).slice(0,2);if(!r.ov){if(MKS[g]===undefined)mkLoad(g);if(MKS[g]===0)return null}
  const S=r.ov?null:MKS[g],y=S&&S.d&&S.d[r.c],key=d=>String(d).slice(0,6),D=r.bars,f0=D.length?key(D[0].d):'999999',W=[];
  if(y)S.m.forEach((m,i)=>{const v=y[i];if(v&&m<=f0)W.push({d:m+'01',ds:[],o:v[0],h:v[1],l:v[2],c:v[3],v:v[4],t:null,f:null,m240:null})});
  const hasF0=W.length&&W[W.length-1].d.slice(0,6)===f0;let k0=null;
  D.forEach(b=>{const k=key(b.d);if(k===f0&&hasF0)return;if(k!==k0){W.push({d:String(b.d),ds:[],o:b.o,h:b.h,l:b.l,c:b.c,v:0,t:null,f:null,m240:null});k0=k}const w=W[W.length-1];w.d=String(b.d);w.ds.push(String(b.d));w.h=Math.max(w.h,b.h);w.l=Math.min(w.l,b.l);w.c=b.c;w.v+=b.v||0;if(b.live)w.live=b.live});
  let sp=false;for(let i=1;i<W.length;i++){const k=W[i].o/W[i-1].c;if(k<0.65||k>1.55){sp=true;for(let j=0;j<i;j++){const b=W[j];b.o*=k;b.h*=k;b.l*=k;b.c*=k;b.v=Math.round(b.v/k)}}}
  const t=tpe(),lw=W[W.length-1];if(lw&&key(lw.d)===t.ymd.slice(0,6)){const x=new Date(+t.ymd.slice(0,4),+t.ymd.slice(4,6),0);while(x.getDay()%6===0)x.setDate(x.getDate()-1);const lastWd=x.getFullYear()+String(x.getMonth()+1).padStart(2,'0')+String(x.getDate()).padStart(2,'0');if(!(t.ymd>=lastWd&&String(lw.d)===t.ymd&&t.min>=13*60+30&&!lw.live))lw.pt=1}
  const n=W.length,P=W.slice(Math.max(0,n-13),n-1),hp=P.map(x=>x.h),lp=P.map(x=>x.l).filter(x=>x>0),at=d=>W.find(x=>x.ds.includes(String(d)));
  const nd={};Object.entries(r.nd||{}).forEach(([d,k])=>{const w=at(d);if(w&&!nd[w.d])nd[w.d]=k});
  const fd={};Object.entries(r.fd||{}).forEach(([d,k])=>{const w=at(d);if(w)fd[w.d]=Math.max(fd[w.d]||0,k)});
  return r._mk={...r,mk:1,nw:true,split:r.split||sp,bars:W,nd,fd,hi20:hp.length?Math.max(...hp):null,lo20:lp.length?Math.min(...lp):null}}
function drawK(cv,r,NN,opt){if(WK===2){const m=mkR(r);if(!m){const c2=cv.getContext('2d');c2&&c2.clearRect(0,0,cv.width,cv.height);return}r=m;NN=opt.mini?MKN:({40:24,80:36,130:60}[NN]||36)}else if(WK){r=wkR(r);NN=opt.mini?WKN:Math.round(NN/5)}''')
rep("const WS=r.wk?[4,13]:[20,60]", "const WS=r.mk?[6,12]:r.wk?[4,13]:[20,60]")
# 月K 不畫投信/外資柱（籌碼只有 60 日），小卡改畫量
rep("const ov=!!r.ov,volH=mini?(ov?16:0):Math.round(Hh*0.14),instH=ov?0:mini?8:Math.round(Hh*0.12),gap=mini?2:5;",
    "const ov=!!r.ov,nI=ov||!!r.mk,volH=mini?(nI?16:0):Math.round(Hh*0.14),instH=nI?0:mini?8:Math.round(Hh*0.12),gap=mini?2:5;")
rep("const priceH=Hh-top-volH-(volH?gap:0)-(ov?(mini?2:0):(instH+gap)*2)-axisH;",
    "const priceH=Hh-top-volH-(volH?gap:0)-(nI?(mini?2:0):(instH+gap)*2)-axisH;")
rep("(ov?[]:[['t','投'],['f','外']])", "(nI?[]:[['t','投'],['f','外']])")
rep("const mm=x.d.slice(0,6);if(mm!==lastM){lastM=mm;if(j>0)g.fillText(+x.d.slice(4,6)+'月',X(j),Hh-1)}",
    "const mm=x.d.slice(0,r.mk?4:6);if(mm!==lastM){lastM=mm;if(j>0)g.fillText(r.mk?x.d.slice(0,4):+x.d.slice(4,6)+'月',X(j),Hh-1)}")

rep("g.fillText(ov?ovVol(vmax):fmt(vmax),", "g.fillText(ov?ovVol(vmax):r.mk&&vmax>=1e4?shNum(vmax):fmt(vmax),")
# 日期選單被 6 顆鈕擠成「11…」→ 有日期選單時區間／模式鈕縮內距、字小一點
rep("/* 2026-11-07 估值掃描：模式鈕", "/* 2026-12-01 月K：有名單日期選單時區間／模式鈕縮內距（不然日期被擠成「11…」） */\n.sb .r:has(#ndSel:not([hidden])) .per button,.sb .r:has(#ndSel:not([hidden])) .mode button{padding:0 4px;font-size:12.5px}\n/* 2026-11-07 估值掃描：模式鈕")
# 3) 放大卡
rep("${WK?'8週':'2月'}", "${WK===2?'2年':WK?'8週':'2月'}")
rep("${WK?'16週':'4月'}", "${WK===2?'3年':WK?'16週':'4月'}")
rep("${WK?'26週':'6月'}", "${WK===2?'5年':WK?'26週':'6月'}")
rep("${WK?'<span><b>週K</b></span>':''}", "${WK?'<span><b>'+(WK===2?'月K':'週K')+'</b></span>':''}")
rep("${WK?'4週':'20日'}", "${WK===2?'6月':WK?'4週':'20日'}")
rep("${WK?'13週':'60日'}", "${WK===2?'12月':WK?'13週':'60日'}")
rep("${WK?'前10週':'前20日'}", "${WK===2?'前12月':WK?'前10週':'前20日'}")
rep("</i>本週未完</span>", "</i>本'+(WK===2?'月':'週')+'未完</span>")
rep('<span><i style="background:var(--ma240);height:0;border-top:2px dashed var(--ma240)"></i>240日</span>',
    '${WK===2?\'\':\'<span><i style="background:var(--ma240);height:0;border-top:2px dashed var(--ma240)"></i>240日</span>\'}')

# 4) 頁尾
rep("${WK?'<b>週K 模式</b>",
    "${WK===2?'<b>月K 模式</b>：小卡＝近 '+MKN+' 根月K，紫線＝6 個月線 (半年線)、灰線＝12 個月線 (年線)、紅虛線＝前 12 個月最高 (空模式綠虛線＝最低)；籌碼只有近 60 個交易日，月K不畫投信/外資柱、改畫月成交量；最右邊虛線框＝本月還沒走完。最近約 6 個月用日K合併 (含盤中即時)，更早的月份來自 Yahoo 月K (近 5 年，已做分割調整、未還原除息)，放大卡可看 2/3/5 年。排序、篩選、紅框、量比仍照日線算。以下為日K說明：':WK?'<b>週K 模式</b>")
s, k = re.subn(r'v1201[a-z]</span>`', VER + '</span>`', s)
assert k == 1, k

open(OUT, 'w', encoding='utf-8').write(s)
print('wrote', OUT)
