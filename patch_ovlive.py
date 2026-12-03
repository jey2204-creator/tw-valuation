#!/usr/bin/env python3
"""2026-12-03 掃描頁：🌏 海外龍頭小卡的日股／韓股接盤中棒（Yahoo，延遲約 20 分）（方案 ①）

用法：python3 patch_ovlive.py        → 讀 scan.html，輸出 beta_scan_ovl.html
      python3 patch_ovlive.py prod   → 直接改 scan.html（已套用過會因 assert 中止）

起因：世杰 12/3 09:21 問「日股跟韓股可以即時報價嗎」；09:45 選「照 ① 出 beta」。
做法：
  - Worker（itrust/live/worker.js，已另外改）：多收 yh_<Yahoo 代號>（yh_6981.t／yh_009150.ks／yh_005290.kq），只走 Yahoo。
  - 前端：海外小卡畫好後，平日台北 08:01～14:55 每 60 秒問目前主題的日／韓股（代號取 data/ovs.json 的 sym）；
    報價日 > 日K 最後一根 → 接一根今天的棒（虛線外框），漲跌用 Yahoo 的昨收算；小卡第二行最右改成「延HH:MM」（台北時間）。
    收盤後（14:55～18:00）ovs.json 還沒換成今天那根時補問，最多 6 輪。整輪都不是今天的報價（休市）→ 停 10 分鐘。
  - 美股、陸股不動（美股盤中是台北深夜）。
"""
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
SRC = 'scan.html'
OUT = 'scan.html' if PROD else 'beta_scan_ovl.html'
VER = 'v1203a'

s = open(SRC, encoding='utf-8').read()
assert 'ovLive' not in s, '已套用過'


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:90])
    s = s.replace(old, new)


# 1) 狀態
rep("let OVS,OVR=[],OVK='',OVC=!!store.get('scanOvC'),OVB=null,OVF='a',OVN={};",
    "let OVS,OVR=[],OVK='',OVC=!!store.get('scanOvC'),OVB=null,OVF='a',OVN={};const OVL=new Map(),OVLA=new Map();let OVLV=0,ovlBusy=false,ovlAft=0,ovlOff=0,OVLDBG=null;/* 2026-12-03：日／韓股盤中棒（Yahoo 延遲） */")

# 2) ovBuild：接今天那根
rep("f:null,t:null,m240:x[6]??null}));\n  const n=bars.length,last=bars[n-1],prev=bars[n-2],ma=w=>",
    "f:null,t:null,m240:x[6]??null}));\n"
    "  // 2026-12-03：盤中棒（Yahoo 延遲約 20 分）：報價日 > 日K 最後一根才接；價位離上一根收盤太遠（±40%，可能是分割）就不接\n"
    "  let lv=null;{const q=OVL.get(k),pb=bars[bars.length-1];if(q&&q.d&&q.z!=null&&String(q.d)>String(pb.d)&&q.z>pb.c*0.6&&q.z<pb.c*1.4){const o1=q.o??q.z;bars.push({d:String(q.d),o:o1,h:Math.max(q.h??o1,o1,q.z),l:Math.min(q.l??o1,o1,q.z),c:q.z,v:q.v||0,f:null,t:null,m240:pb.m240,live:'yahoo',lt:q.t});lv=q}}\n"
    "  const n=bars.length,last=bars[n-1],prev=bars[n-2],ma=w=>")
rep("bars,nd:{},fd:{},dp:[],fsince:null,d:last.d,live:false,px:last.c,\n    chg:prev.c?last.c/prev.c-1:null,",
    "bars,nd:{},fd:{},dp:[],fsince:null,d:last.d,live:!!lv,lt:lv?String(lv.t||'').slice(0,5):'',px:last.c,\n    chg:lv&&lv.y?last.c/lv.y-1:prev.c?last.c/prev.c-1:null,")

# 3) ovPaint：重畫鍵加 OVLV、畫完去問、小卡第二行最右
rep("const key=[cur.id,N,CHGP,OVC,OVF,OVS.updated,innerWidth].join('|');if(key===OVK&&!el.hidden)return;OVK=key;",
    "setTimeout(ovLive,0);const key=[cur.id,N,CHGP,OVC,OVF,OVS.updated,innerWidth,OVLV].join('|');if(key===OVK&&!el.hidden)return;OVK=key;")
rep("""${CHGP==='d'||r.d!==LD[r.m]?`<span class="od">${md(r.d)}</span>`:''}</div>""",
    """${CHGP==='d'||r.d!==LD[r.m]?(r.live&&r.d===tpe().ymd&&r.lt?`<span class="od" title="Yahoo 延遲報價 (約 20 分)，資料時間 ${r.lt} (台北)">延${r.lt}</span>`:`<span class="od">${md(r.d)}</span>`):''}</div>""")
rep("""title="${OVMK[m]}股最新資料日 ${dd(m)}">""",
    """title="${OVMK[m]}股最新資料日 ${dd(m)}${A.some(r=>r.m===m&&r.live)?' (盤中，Yahoo 延遲約 20 分)':''}">""")

# 4) 放大卡標籤
rep("""<span class="ntag" style="background:var(--accent)">${r.mk}股・收盤</span>`:''}${ntag}${lvh}""",
    """<span class="ntag" style="background:var(--accent);white-space:nowrap"${r.live?' title="Yahoo 延遲報價 (約 20 分)，資料時間為台北時間"':''}>${r.live?r.mk+'・延'+esc(r.lt||''):r.mk+'股・收盤'}</span>`:''}${ntag}${r.ov?'':lvh}""")

# 5) 問報價
rep("// ---- 畫 K：mini（小卡）與 full（放大卡） ----\n",
    "// ---- 2026-12-03：日／韓股盤中棒。Worker 的 yh_ 代號只走 Yahoo（延遲約 20 分）；日股 08:00～14:30、韓股 08:00～14:30（台北），日股 10:30～11:30 午休 ----\n"
    "function ovlWant(){if(document.visibilityState!=='visible'||MODE==='v'||OVC||!OVS||!cur||Date.now()<ovlOff)return [];const t=tpe();if(!(t.dow>=1&&t.dow<=5)||t.min<8*60+1||t.min>18*60)return [];\n"
    "  const late=t.min>14*60+55;if(late&&ovlAft>=6)return [];const now=Date.now();\n"
    "  return ovIds(cur).map(x=>x[0]).filter(k=>{const o=OVS.s[k];if(!o||(o.m!=='jp'&&o.m!=='kr')||!/^[0-9A-Z]{4,6}\\.(T|KS|KQ)$/i.test(o.sym||'')||!o.b||!o.b.length)return false;\n"
    "    if(String(o.b[o.b.length-1][0])>=t.ymd)return false;if(now-(OVLA.get(k)||0)<55000)return false;const q=OVL.get(k);return late?!(q&&String(q.d)===t.ymd&&String(q.t)>='14:30'):true}).slice(0,40)}\n"
    "async function ovLive(){if(ovlBusy)return;const ids=ovlWant();if(!ids.length)return;ovlBusy=true;const t=tpe(),sel0=cur,now=Date.now(),by={};ids.forEach(k=>{OVLA.set(k,now);by[OVS.s[k].sym.toUpperCase()]=k});\n"
    "  try{const ctl=new AbortController(),to=setTimeout(()=>ctl.abort(),20000);const res=await fetch(LIVE_API+'/?s='+ids.map(k=>'yh_'+OVS.s[k].sym.toLowerCase()).join(',')+'&src=yahoo',{signal:ctl.signal,cache:'no-store'});clearTimeout(to);\n"
    "    const j=await res.json();let ch=0,td=0;(j&&j.q||[]).forEach(q=>{const k=q&&by[String(q.c).toUpperCase()];if(!k)return;const old=OVL.get(k);if(!old||old.z!==q.z||old.h!==q.h||old.l!==q.l||old.v!==q.v||old.d!==q.d||old.t!==q.t)ch++;q._at=Date.now();OVL.set(k,q);if(String(q.d)===t.ymd)td++});\n"
    "    if(t.min>14*60+55)ovlAft++;if(!td&&t.min>8*60+35)ovlOff=Date.now()+6e5;   // 整輪都不是今天的報價（休市／來源沒更新）→ 10 分鐘後再問\n"
    "    OVLDBG={at:new Date().toTimeString().slice(0,8),ask:ids.length,n:j&&j.n,today:td,err:j&&j.err,q:(j&&j.q||[]).map(q=>q&&[q.c,q.d,q.t,q.z,q.y].join('|'))};if(location.search.includes('dbg=1'))liveDbgShow();\n"
    "    if(ch&&cur===sel0){OVLV++;ovPaint();if(openI>=0&&SHR.ov){SHR=OVR;if(openI<SHR.length)fillSheet()}}\n"
    "  }catch(e){OVLDBG={at:new Date().toTimeString().slice(0,8),err:String(e&&e.message||e)}}\n"
    "  ovlBusy=false}\n"
    "setInterval(()=>ovLive(),60000);document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')ovLive()});\n"
    "// ---- 畫 K：mini（小卡）與 full（放大卡） ----\n")

# 6) 除錯輸出
rep("+' 最後='+PF.last+(PF.off>Date.now()?' 暫停中':'')}",
    "+' 最後='+PF.last+(PF.off>Date.now()?' 暫停中':'')+'\\n海外='+(OVLDBG?JSON.stringify(OVLDBG):'還沒問過')+(ovlOff>Date.now()?' 暫停中':'')}")

# 7) 頁尾說明＋版本
rep("Yahoo 收盤價、<b>非即時</b>：",
    "<b>日股/韓股盤中</b> (平日台北 08:00～14:30；日股 10:30～11:30 午休) 會接一根今天的棒 (虛線外框，Yahoo <b>延遲約 20 分</b>，每分鐘更新)，小卡第二行最右的「延09:25」＝這筆報價的時間 (台北)，量比是今天累計量、早盤偏低；美股/陸股與收盤後都是 Yahoo 收盤價、<b>非即時</b>：")
rep('<span style="opacity:.5">v1202i</span>', f'<span style="opacity:.5">{VER}</span>')

open(OUT, 'w', encoding='utf-8').write(s)
print('wrote', OUT)
