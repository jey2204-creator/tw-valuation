#!/usr/bin/env python3
"""個股頁「董監持股」卡加「張數 市值」切換 (2026/12/28 世杰說「我想看持股市值」→ 選「照 ② 出 beta」)。
市值＝股數 × 個股頁最新收盤 (D.last.close)；薄條小字、關係人、董監明細、前十大股東一起換，選擇記在 localStorage dirU。

用法：python3 patch_dir4.py        → beta_dir.html
      python3 patch_dir4.py prod   → index.html (只能跑一次，錨點找不到會中止)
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

rep('董監持股 <small>月｜公司申報</small></h2>',
    '董監持股 <small style="min-width:0;overflow:hidden;text-overflow:ellipsis">月｜申報</small><span class="segm" id="dirSeg" style="margin-left:auto;flex-shrink:0" hidden><button type="button" aria-pressed="true" data-u="z">張數</button><button type="button" aria-pressed="false" data-u="v">市值</button></span></h2>')
rep("let DIRD=null,DIRM=null,DIRT=null,", "let DIRU=(()=>{try{return localStorage.getItem('dirU')==='v'?'v':'z'}catch(e){return 'z'}})(),DIRD=null,DIRM=null,DIRT=null,")
rep("plr=hold>0?pl/hold*100:null,zh=v=>Math.abs(v)>=1e7?fmt(v/1e7,Math.abs(v)>=1e9?0:1)+'萬張':fmt(Math.round(v/1000))+'張';",
    "plr=hold>0?pl/hold*100:null,zh0=v=>Math.abs(v)>=1e7?fmt(v/1e7,Math.abs(v)>=1e9?0:1)+'萬張':fmt(Math.round(v/1000))+'張';\n"
    "  // 張數／市值切換：市值＝股數 × 個股頁最新收盤\n"
    "  const sOk=typeof S!=='undefined'&&S&&S.d&&typeof sv==='function',pxS=sOk?sv(DIRID,'close'):null,px=pxS>0?pxS:(D&&D.id===DIRID&&D.last&&D.last.close>0?D.last.close:null),pxD=pxS>0&&S.pxAsof?`${+S.pxAsof.slice(4,6)}/${+S.pxAsof.slice(6,8)}`:(D&&D.last&&D.last.date?`${+D.last.date.slice(5,7)}/${+D.last.date.slice(8,10)}`:''),MV=DIRU==='v'&&px,mv=v=>{const a=Math.abs(v*px);return a>=1e12?fmt(a/1e12,a>=1e13?1:2)+'兆':a>=1e8?fmt(a/1e8,a>=1e10?0:1)+'億':a>=1e4?fmt(a/1e4,0)+'萬':fmt(a,0)+'元'},zh=MV?mv:zh0;\n"
    "  $('dirSeg').hidden=!px;$('dirSeg').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.u===(MV?'v':'z'))));")
rep("'<tr><th>職稱</th><th>姓名</th><th>持股</th><th>占股本</th><th>質押</th></tr>'", "`<tr><th>職稱</th><th>姓名</th><th>${MV?'市值':'持股'}</th><th>占股本</th><th>質押</th></tr>`")
rep("'<tr><th>股東</th><th>持股</th><th>占股本</th></tr>'", "`<tr><th>股東</th><th>${MV?'市值':'持股'}</th><th>占股本</th></tr>`")
rep("持股數是當時的，之後的買賣不會反映。`}", "持股數是當時的，之後的買賣不會反映。`+(MV?'市值是用當時的股數 × 今天股價估的。':'')}")
rep("+' <span style=\"opacity:.5\">v1228b</span>';", "+(MV?`・市值以 ${pxD} 收盤 ${fmt(px,px<100?2:px<1000?1:0)} 元計`:'')+' <span style=\"opacity:.5\">v1228c</span>';")
rep("$('dir').addEventListener('click',e=>{if(!DIRD||!e.target.closest('[data-dirt],#tDir .pill'))return;",
    "$('dirSeg').addEventListener('click',e=>{const b=e.target.closest('button[data-u]');if(!b||!DIRD)return;DIRU=b.dataset.u;try{localStorage.setItem('dirU',DIRU)}catch(_){}renderDir()});\n"
    "$('dir').addEventListener('click',e=>{if(!DIRD||!e.target.closest('[data-dirt],#tDir .pill'))return;")
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_dir.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
