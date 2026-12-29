#!/usr/bin/env python3
"""董監持股卡「前十大股東」：標「董」的列改顯示最新申報的持股，並標出年報後的增減。
2026/12/29 世杰貼台勝科截圖問「資料正確嗎？」(SUMCO 上面 14.7 萬張、下面年報 15.8 萬張，日期不同) → 對這個改法說「要做」。

用法：python3 patch_dir5.py        → beta_dir.html
      python3 patch_dir5.py prod   → index.html (只能跑一次，錨點找不到會中止)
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

rep("ins=new Set(R.filter(r=>r[5]==='d'||r[5]==='i').map(r=>nz(r[1]))),", "ins=new Map(R.filter(r=>r[5]==='d'||r[5]==='i').map(r=>[nz(r[1]),r[3]])),")
rep("const X=T.r.map(r=>({n:r[0],s:r[1],p:r[2],in:ins.has(nz(r[0]))})),out=X.filter(x=>!x.in)[0],mt=String(T.mt||'');",
    "// 董監那幾列：持股換成上面最新申報的股數 (s)，s0＝年報當時；差 0.5% 以上才標增減\n"
    "    const X=T.r.map(r=>{const k=nz(r[0]),inn=ins.has(k),cur=inn?ins.get(k):r[1],d=inn?cur-r[1]:0;return {n:r[0],s:cur,s0:r[1],p:inn&&sh?cur/sh*100:r[2],in:inn,d:Math.abs(d)>=Math.max(1000,r[1]*0.005)?d:0}}).sort((a,b)=>b.s-a.s),out=X.filter(x=>!x.in)[0],mt=String(T.mt||'');")
rep("<td>${zh(x.s)}</td><td>${fmt(x.p,2)}%</td></tr>`).join('');",
    "<td>${zh(x.s)}${x.d?`<br><small class=\"${x.d>0?'up':'dn'}\">年報後 ${x.d>0?'+':'−'}${zh(Math.abs(x.d))}</small>`:''}</td><td>${fmt(x.p,2)}%</td></tr>`).join('');")
rep("灰字「董」＝已列在上面的董監。持股數是當時的，之後的買賣不會反映。`+(MV?'市值是用當時的股數 × 今天股價估的。':'')}",
    "灰字「董」＝上面的董監，持股已換成最新申報的數字，小字是年報之後的增減 (紅增、綠減)。其他股東是年報當時的持股，之後的買賣不會反映。`+(MV?'市值是用股數 × 今天股價估的。':'')}")
rep("#tbTop tr.in td{color:var(--muted)}", "#tbTop tr.in td{color:var(--muted)}#tbTop td small{font-size:10px;font-family:inherit}#tbTop td small.up{color:var(--up)}#tbTop td small.dn{color:var(--down)}")
rep('opacity:.5">v1228c</span>', 'opacity:.5">v1229a</span>')
rep("${sn(x.n)}${x.in?'<i>董</i>':''}</td>", "${x.in?'<i>董</i>':''}${sn(x.n)}</td>")
rep("#tbTop td i{font-style:normal;font-size:10px;border:1px solid var(--line);border-radius:4px;padding:0 3px;margin-left:3px}", "#tbTop td i{font-style:normal;font-size:10px;border:1px solid var(--line);border-radius:4px;padding:0 3px;margin-right:4px}")
rep("#tbTop th:first-child,#tbTop td:first-child{text-align:left;font-family:inherit;max-width:14em;", "#tbTop th:first-child,#tbTop td:first-child{text-align:left;font-family:inherit;max-width:11.5em;")
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_dir.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
