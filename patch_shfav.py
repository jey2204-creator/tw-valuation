#!/usr/bin/env python3
"""2026-12-02 掃描頁：放大卡加 ☆/★ 快速加自選（方案 ①）

用法：python3 patch_shfav.py        → 讀 scan.html，輸出 beta_scan_fav.html
      python3 patch_shfav.py prod   → 直接改 scan.html（已套用過會因 assert 中止）

起因：世杰 12/2 21:42 貼掃描頁截圖說「我想快速加自選股」；21:45 選「照 ① 出 beta」。
做法（只改 scan.html 前端）：
  - 放大卡（K 線與估值兩種）「🔍AI」左邊加 ☆/★ 鈕：點一下加入自選、再點一下移除；底部跳出提示。
  - 跟首頁同一份 localStorage fav（上限 50，12/2 22:00 世杰要求由 30 放寬）；同時寫 favMeta（加入日、最近一根收盤、該收盤日）
    → 首頁自選股主題的「加入天數／加入後漲跌」照常運作；有開雲端同步就把 syncMeta.dirty 設成 true，
    下次開首頁會自動上傳。
  - 同一次瀏覽內移除再加回 → 還原原本的加入日。
  - 已在自選的小卡左上角加一顆小 ★（自選名單本身不標）。
  - ETF、海外龍頭、可轉債等首頁自選不支援的代號不顯示 ☆。
"""
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
SRC = 'scan.html'
OUT = 'scan.html' if PROD else 'beta_scan_fav.html'
VER = 'v1202g'

s = open(SRC, encoding='utf-8').read()
assert 'fvb' not in s, '已套用過'


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:90])
    s = s.replace(old, new)


# 1) CSS
rep(".sh-seg a.askai{", 
    ".sh .sh-seg{gap:3px}.sh .sh-seg button[data-n]{padding:0 6px}.sh .sh-seg a.askai{padding:0 5px}   /* 讓出 ☆ 的寬度，下一檔股名才不會被切 */\n"
    ".sh-seg button.fvb{flex:none;width:27px;padding:0;text-align:center;font-size:15px;line-height:24px;color:#d99a00;background:var(--card);margin-left:auto}\n"
    ".sh-seg button.fvb[aria-pressed=true]{background:#e0a800;border-color:#e0a800;color:#fff}\n"
    ".sh-seg button.fvb+a.askai{margin-left:0}\n"
    ".km.fv::before{content:'★';position:absolute;top:-6px;left:-4px;font-size:10px;line-height:1;color:#e0a800;text-shadow:0 0 2px var(--bg,#fff),0 0 2px var(--bg,#fff);pointer-events:none;z-index:1}\n"
    "#fvT{position:fixed;left:50%;bottom:calc(var(--ovbot,0px) + 50px);transform:translateX(-50%);z-index:99;background:rgba(20,24,32,.92);color:#fff;font:600 13px var(--f-body);padding:8px 14px;border-radius:18px;white-space:nowrap;max-width:92vw;overflow:hidden;text-overflow:ellipsis;pointer-events:none}\n"
    ".sh-seg a.askai{")

# 2) 小卡：K 線模式、估值模式都加 fv class；K 線模式補 data-c
rep("""<article class="km${sideS()?(brkL(r)&&r.chg<0?' cold':''):(r.brk&&r.chg>0?' hot':'')}" data-i="${i}" role="button" tabindex="0">""",
    """<article class="km${sideS()?(brkL(r)&&r.chg<0?' cold':''):(r.brk&&r.chg>0?' hot':'')}${fvCls(r.c)}" data-i="${i}" data-c="${esc(r.c)}" role="button" tabindex="0">""")
rep("""<article class="km${v?'':' vld'}${v&&v.mainPct>=80?' hot':''}" data-i="${i}" data-c="${esc(r.c)}" role="button" tabindex="0">""",
    """<article class="km${v?'':' vld'}${v&&v.mainPct>=80?' hot':''}${fvCls(r.c)}" data-i="${i}" data-c="${esc(r.c)}" role="button" tabindex="0">""")

# 3) 放大卡按鈕＋邏輯
rep("function askA(r){if(r.ov)return ovAsk(r);return `<a class=\"askai\"",
    "// ---- 2026-12-02：放大卡 ☆/★ 快速加自選（跟首頁同一份 fav／favMeta；上限 50） ----\n"
    "const FVMAX=50,FVU={},fvList=()=>(store.get('fav')||[]).filter(x=>/^\\d{4,6}[A-Z]?$/.test(x)),fvOk=c=>/^\\d{4}$/.test(c)&&!isEtfC(c);\n"
    "const fvCls=c=>cur&&cur.id==='_fav'?'':fvList().includes(c)?' fv':'';\n"
    "const fvBtn=c=>{if(!fvOk(c))return '';const on=fvList().includes(c);return `<button type=\"button\" class=\"fvb\" data-c=\"${esc(c)}\" aria-pressed=\"${on}\" aria-label=\"${on?'從自選移除':'加入自選'}\">${on?'★':'☆'}</button>`};\n"
    "function fvToast(t){let el=$('fvT');if(!el){el=document.createElement('div');el.id='fvT';document.body.appendChild(el)}el.textContent=t;el.hidden=false;clearTimeout(fvToast.tm);fvToast.tm=setTimeout(()=>{el.hidden=true},2600)}\n"
    "function fvToggle(c){const r=SHR[openI],f=store.get('fav')||[],m=store.get('favMeta')||{},nm=(r&&r.c===c?r.n:NAME[c])||c;let on;\n"
    "  if(f.includes(c)){if(m[c])FVU[c]=m[c];delete m[c];store.set('fav',f.filter(x=>x!==c));store.set('favMeta',m);on=false;fvToast(`已從自選移除 ${nm} (${f.length-1}/${FVMAX})`)}\n"
    "  else{if(f.length>=FVMAX){fvToast(`自選已滿 ${FVMAX} 檔，先移除不看的再加`);return}\n"
    "    if(FVU[c])m[c]=FVU[c];else{const B=r&&r.c===c?r.bars:null,b=B?[...B].reverse().find(x=>!x.live):null,t=new Date(Date.now()+8*3600e3).toISOString().slice(0,10).replace(/-/g,'');m[c]=[t,b?(b.rc??b.c??null):null,b?String(b.d):null]}\n"
    "    store.set('fav',[...f,c]);store.set('favMeta',m);on=true;fvToast(`已加入自選 ${nm} (${f.length+1}/${FVMAX})`)}\n"
    "  if(store.get('syncCode')){const sm=store.get('syncMeta')||{};sm.dirty=true;store.set('syncMeta',sm)}   // 有開雲端同步：下次開首頁自動上傳\n"
    "  document.querySelectorAll('#sh .fvb').forEach(b=>{if(b.dataset.c!==c)return;b.setAttribute('aria-pressed',on);b.textContent=on?'★':'☆';b.setAttribute('aria-label',on?'從自選移除':'加入自選')});\n"
    "  if(!(cur&&cur.id==='_fav'))document.querySelectorAll('#grid .km').forEach(k=>{if(k.dataset.c===c)k.classList.toggle('fv',on)})}\n"
    "$('sh').addEventListener('click',e=>{const b=e.target.closest('.fvb');if(!b)return;e.preventDefault();fvToggle(b.dataset.c)});\n"
    "function askA(r){if(r.ov)return ovAsk(r);return fvBtn(r.c)+`<a class=\"askai\"")

# 4) 頁尾說明＋版本
rep("紅框＝今天上漲且觸及前 20 日高；",
    "紅框＝今天上漲且觸及前 20 日高；放大卡的 <b>☆</b>＝加入自選 (再點一下 ★ 移除；跟首頁 ⭐ 自選同一份、上限 50 檔；ETF 不能加)，小卡左上角 ★＝已在自選；")
rep('<span style="opacity:.5">v1202f</span>', f'<span style="opacity:.5">{VER}</span>')

open(OUT, 'w', encoding='utf-8').write(s)
print('wrote', OUT)
