#!/usr/bin/env python3
"""自選股逐檔隱藏（2026-12-02）：編輯自選頁每列加 👁（隱藏）/🙈（顯示）。
隱藏的股票：首頁 ⭐ 自選、⭐ 自選股主題、掃描頁「★ 自選」都不顯示；編輯自選頁反灰沉到最下面，加入天數/漲跌照算；
仍算在 50 檔名額內；store favHide=[代號…]，跟雲端同步（fh）與設定碼備份（favHide）。
用法：python3 patch_favhide.py        → beta_favh.html＋beta_scan_favh.html（互相連）
      python3 patch_favhide.py prod   → index.html＋scan.html"""
import sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'


def patch(src, dst, reps, beta_reps=()):
    s = open(src, encoding='utf-8').read()
    for o, n in list(reps) + ([] if prod else list(beta_reps)):
        assert s.count(o) == 1, (src, s.count(o), o[:90])
        s = s.replace(o, n)
    if not prod and s.count('<title>') == 1 and '[beta]' not in s:
        s = s.replace('<title>', '<title>[beta] ')
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)


I = [
    # --- 共用：隱藏名單（順手清掉已不在自選的）、看得到的自選 ---
    ("function favTheme(){const f=(store.get('fav')||[]).filter(x=>/^\\d{4,6}[A-Z]?$/.test(x));",
     "// ---- 自選逐檔隱藏（2026-12-02）：favHide=[代號…]；隱藏的仍在 fav 裡（佔名額、加入日照算），只是首頁/自選股主題/掃描頁不顯示 ----\n"
     "function favHid(){const f=store.get('fav')||[],h=store.get('favHide')||[],o=h.filter(x=>f.includes(x));if(o.length!==h.length)store.set('favHide',o);return new Set(o)}\n"
     "function favVis(){const H=favHid();return (store.get('fav')||[]).filter(x=>!H.has(x))}\n"
     "function favTheme(){const f=favVis().filter(x=>/^\\d{4,6}[A-Z]?$/.test(x));"),
    # --- 自選股主題頁摘要 ---
    ("`<span class=\"asof\">⭐ 自選 ${ids.length}/${FAVMAX} 檔・${store.get('syncCode')",
     "`<span class=\"asof\">⭐ 自選 ${(store.get('fav')||[]).length}/${FAVMAX} 檔${favHid().size?`・已隱藏 ${favHid().size} 檔`:''}・${store.get('syncCode')"),
    ("'還沒有自選：按右上「✏️ 編輯」搜尋加入，或在個股頁按「☆ 加入自選」。'}<br>`",
     "favHid().size?'自選都隱藏了：按右上「✏️ 編輯」，在要看的股票按 🙈 就會回來。':'還沒有自選：按右上「✏️ 編輯」搜尋加入，或在個股頁按「☆ 加入自選」。'}<br>`"),
    # --- 首頁 ⭐ 自選 ---
    ("function favFoldPaint(){const c=!!store.get('favFold'),n=(store.get('fav')||[]).length,",
     "function favFoldPaint(){const c=!!store.get('favFold'),n=favVis().length,"),
    ("  $('favBox').innerHTML=fav.length?'<div class=\"panel\"><div class=\"tbl\"><table class=\"lst\" id=\"favTbl\"></table></div></div>':'<p class=\"dtip\">在個股頁點「☆ 加入自選」，就會出現在這裡。</p>';\n"
     "  if(fav.length)table($('favTbl'),fav.map(id=>[id,'']));\n",
     "  const fvis=favVis(),fhn=fav.length-fvis.length,fhl=fhn?`<a class=\"fhn\" href=\"#f\">🙈 已隱藏 ${fhn} 檔 ›</a>`:'';\n"
     "  $('favBox').innerHTML=fvis.length?'<div class=\"panel\"><div class=\"tbl\"><table class=\"lst\" id=\"favTbl\"></table></div></div>'+fhl:fhn?`<p class=\"dtip\">自選 ${fhn} 檔都隱藏了。</p>`+fhl:'<p class=\"dtip\">在個股頁點「☆ 加入自選」，就會出現在這裡。</p>';\n"
     "  if(fvis.length)table($('favTbl'),fvis.map(id=>[id,'']));\n"),
    ("  paintSeg();try{aiPending(fav)}catch(e){}", "  paintSeg();try{aiPending(fvis)}catch(e){}"),
    # --- 編輯自選頁：列 ---
    ("  const f=store.get('fav')||[];$('fCnt').textContent=`${f.length}/${FAVMAX} 檔`;\n"
     "  $('fRows').innerHTML=f.length?f.map(id=>`<div class=\"erow\" data-id=\"${id}\">",
     "  const f0=store.get('fav')||[],H=favHid(),f=[...f0.filter(x=>!H.has(x)),...f0.filter(x=>H.has(x))];$('fCnt').textContent=`${f.length}/${FAVMAX} 檔${H.size?`・已隱藏 ${H.size}`:''}`;\n"
     "  $('fRows').innerHTML=f.length?f.map(id=>`<div class=\"erow${H.has(id)?' off':''}\" data-id=\"${id}\">"),
    ("</a><button type=\"button\" class=\"ib\" data-del aria-label=\"移除 ${esc(nameOf(id))}\">✕</button>",
     "</a><button type=\"button\" class=\"ib fhb\" data-fh aria-pressed=\"${H.has(id)}\" aria-label=\"${H.has(id)?'顯示':'隱藏'} ${esc(nameOf(id))}\" title=\"${H.has(id)?'已隱藏，點一下顯示':'點一下隱藏'}\">${H.has(id)?'🙈':'👁'}</button>"
     "<button type=\"button\" class=\"ib\" data-del aria-label=\"移除 ${esc(nameOf(id))}\">✕</button>"),
    # --- 編輯自選頁：👁 點擊；✕ 與復原記得隱藏狀態 ---
    ("$('fRows').addEventListener('click',e=>{const b=e.target.closest('button[data-del]');if(!b)return;\n",
     "$('fRows').addEventListener('click',e=>{const b=e.target.closest('button[data-fh]');if(!b)return;\n"
     "  const id=b.closest('.erow').dataset.id,H=favHid(),on=!H.has(id);on?H.add(id):H.delete(id);store.set('favHide',[...H]);favUndo=null;applyCfg();renderFav();\n"
     "  $('fMsg').textContent=on?`已隱藏 ${nameOf(id)} (首頁、自選股主題、掃描頁不顯示；按 🙈 恢復)`:`已顯示 ${nameOf(id)}`});\n"
     "$('fRows').addEventListener('click',e=>{const b=e.target.closest('button[data-del]');if(!b)return;\n"),
    ("  favUndo=[id,i,(store.get('favMeta')||{})[id]];store.set('fav',f.filter(x=>x!==id));renderFav();",
     "  favUndo=[id,i,(store.get('favMeta')||{})[id],favHid().has(id)];store.set('fav',f.filter(x=>x!==id));renderFav();"),
    ("store.set('fav',f);favUndo=null;$('fMsg').textContent='已復原';renderFav()});",
     "store.set('fav',f);if(favUndo[3])store.set('favHide',[...favHid(),id]);favUndo=null;$('fMsg').textContent='已復原';renderFav()});"),
    ('<p class="take">搜尋加入股票 (排在最後面)；按住右邊 ⠿ 拖曳調整順序；按 ✕ 移除。</p>',
     '<p class="take">搜尋加入股票 (排在最後面)；按住右邊 ⠿ 拖曳調整順序；按 👁 暫時隱藏 (再按 🙈 恢復)；按 ✕ 移除。</p>'),
    # --- 樣式 ---
    (".erow.off .grow{opacity:.45}",
     ".erow.off .grow{opacity:.45}\n#fRows .erow{gap:5px}#fRows .ib{min-width:30px;width:30px;height:32px;padding:0}#fRows .drag{margin-left:-2px}.ib.fhb{font-size:15px}.erow.off .fhb{background:var(--bg)}\n"
     ".fhn{display:block;font-size:12px;color:var(--muted);text-decoration:none;padding:6px 2px 0;text-align:right}"),
    # --- 設定碼備份 ---
    ("$('bk').value=JSON.stringify({...cfgGet(),fav:store.get('fav')||[]});",
     "$('bk').value=JSON.stringify({...cfgGet(),fav:store.get('fav')||[],favHide:[...favHid()]});"),
    ("if(Array.isArray(c.fav))store.set('fav',c.fav.filter(x=>/^\\d{4,6}[A-Z]?$/.test(x)).slice(0,FAVMAX));renderOrder();",
     "if(Array.isArray(c.fav)){store.set('fav',c.fav.filter(x=>/^\\d{4,6}[A-Z]?$/.test(x)).slice(0,FAVMAX));store.set('favHide',Array.isArray(c.favHide)?c.favHide.filter(x=>typeof x==='string'):[]);favHid()}renderOrder();"),
    # --- 雲端同步：多帶 fh ---
    ("const local=()=>({fav:store.get('fav')||[],cfg:store.get('themeCfg')||null,fm:store.get('favMeta')||{}});",
     "const local=()=>({fav:store.get('fav')||[],cfg:store.get('themeCfg')||null,fm:store.get('favMeta')||{},fh:store.get('favHide')||[]});"),
    ("if(code&&(k==='fav'||k==='themeCfg'||k==='favMeta')){", "if(code&&(k==='fav'||k==='themeCfg'||k==='favMeta'||k==='favHide')){"),
    ("      raw('fav',fav);if(cfg)raw('themeCfg',cfg);",
     "      if(Array.isArray(R.fh)&&!merged)raw('favHide',R.fh.filter(x=>fav.includes(x)));   // 舊版上傳的沒有 fh → 保留本機；兩邊都改過 → 以本機為準\n"
     "      raw('fav',fav);if(cfg)raw('themeCfg',cfg);"),
    # 多一顆 👁 之後小字放不下：編輯自選頁「加入 15 天」縮成「15天」（跟自選股主題頁一樣），兩顆鈕縮成 30px
    ("n<=0?'今天加入':lead?`加入 ${n} 天`:`${n}天`", "n<=0?'今天加入':`${n}天`"),
    ('v1202h</span>', 'v1202i</span>'),
]
I_BETA = [("'scan.html#'+encodeURIComponent(t.id);RANK=", "(t.favt?'beta_scan_favh.html#':'scan.html#')+encodeURIComponent(t.id);RANK=")]

E = [
    ("  const fav=(store.get('fav')||[]).filter(x=>/^\\d{4,6}[A-Z]?$/.test(x));if(fav.length)",
     "  const fvH=new Set(store.get('favHide')||[]),fav=(store.get('fav')||[]).filter(x=>/^\\d{4,6}[A-Z]?$/.test(x)&&!fvH.has(x));if(fav.length)"),
    # 在掃描頁把自選移除：一併清掉隱藏紀錄（之後再加回來不會還是隱藏）
    ("store.set('fav',f.filter(x=>x!==c));store.set('favMeta',m);on=false;",
     "store.set('fav',f.filter(x=>x!==c));store.set('favMeta',m);{const h=store.get('favHide')||[];if(h.includes(c))store.set('favHide',h.filter(x=>x!==c))}on=false;"),
    ('v1202g', 'v1202h'),
]
E_BETA = [("document.querySelector('.hd a.home').href=", "document.querySelector('.hd a.home').href=sel.id==='_fav'?'beta_favh.html':")]

patch('index.html', 'index.html' if prod else 'beta_favh.html', I, I_BETA)
patch('scan.html', 'scan.html' if prod else 'beta_scan_favh.html', E, E_BETA)
