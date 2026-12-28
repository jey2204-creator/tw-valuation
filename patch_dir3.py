#!/usr/bin/env python3
"""個股頁「董監持股」卡加「前十大股東」(年報)。
2026/12/28 世杰貼台勝科截圖問「有亞太投資嗎？」(不是董監、持股不到 10% 所以卡片上沒有) → 說「要、做給我看」。
資料：fetch_top10.py → data/top10/<代號前兩碼>.json (公開資訊觀測站年報前十大股東 PDF，一年一次)。

用法：python3 patch_dir3.py        → beta_dir.html
      python3 patch_dir3.py prod   → index.html (只能跑一次，錨點找不到會中止)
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

rep('''<div class="tbl"><table id="tbDir"></table></div></details>''',
    '''<div class="tbl"><table id="tbDir"></table></div></details>
  <details class="ind" id="dirTop" hidden><summary><span id="dirTopSum">前十大股東</span><span>▾</span></summary><div class="tbl"><table id="tbTop"></table></div><p class="foot" id="fTop" style="padding:0 10px 6px"></p></details>''')
rep('#dirMore summary{padding:7px 10px;font-size:13px}',
    '#dirMore summary,#dirTop summary{padding:7px 10px;font-size:13px}#dirTop .tbl{padding:0 6px 4px}#tbTop{font-size:12px}#tbTop th,#tbTop td{padding:4px 3px}#tbTop th:first-child,#tbTop td:first-child{text-align:left;font-family:inherit;max-width:14em;overflow:hidden;text-overflow:ellipsis}#tbTop tr.in td{color:var(--muted)}#tbTop td i{font-style:normal;font-size:10px;border:1px solid var(--line);border-radius:4px;padding:0 3px;margin-left:3px}#dirTopSum{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}')
# 載入：跟董監分片一起抓，失敗不影響
rep("let DIRD=null,DIRM=null,DIRID=null,DIRIO=null,DIRL=null;", "let DIRD=null,DIRM=null,DIRT=null,DIRID=null,DIRIO=null,DIRL=null;")
rep("const g=String(id).slice(0,2);let v=null,m=null;",
    "const g=String(id).slice(0,2);let v=null,m=null,tp=null;\n"
    "    const tpP=/^\\d\\d$/.test(g)?fetch(`data/top10/${g}.json?t=${Math.floor(Date.now()/3e5)}`).then(r=>r.ok?r.json():null).then(j=>j&&j[id]||null).catch(()=>null):Promise.resolve(null);")
rep("    if(DIRID!==id)return;DIRL=null;\n    if(!v){$('tDir')", "    tp=await tpP;\n    if(DIRID!==id)return;DIRL=null;\n    if(!v){$('tDir')")
rep("DIRD=v;DIRM=m;renderDir();", "DIRD=v;DIRM=m;DIRT=tp;renderDir();")
rep("$('dirMore').hidden=true;$('dirMore').open=false;", "$('dirMore').hidden=true;$('dirMore').open=false;$('dirTop').hidden=true;$('dirTop').open=false;DIRT=null;")
rep("  const ym=String(o.ym||'');\n",
    "  // 年報前十大股東：董監已經列在上面的標「董」變灰，重點是不在董監名單裡的大股東\n"
    "  const T=DIRT&&DIRT.r&&DIRT.r.length?DIRT:null;$('dirTop').hidden=!T;\n"
    "  if(T){const nz=x=>String(x).toUpperCase().replace(/臺/g,'台').replace(/日商|美商|英商|株式會社|CORPORATION|CORP\\.?|CO\\.?,?LTD\\.?|INC\\.?|股份有限公司|有限公司|[(（]股[)）]公司|公司|[\\s,.，、()（）]/g,''),ins=new Set(R.filter(r=>r[5]==='d'||r[5]==='i').map(r=>nz(r[1]))),sn=x=>String(x).replace(/^.*?(受託保管|託管)/,'').replace(/股份有限公司|[(（]股[)）]公司|有限公司/g,'');\n"
    "    const X=T.r.map(r=>({n:r[0],s:r[1],p:r[2],in:ins.has(nz(r[0]))})),out=X.filter(x=>!x.in)[0],mt=String(T.mt||'');\n"
    "    $('dirTopSum').innerHTML=(out?'前十大':'前十大股東')+(out?`・非董監最大 <strong>${sn(out.n).slice(0,8)}</strong> ${fmt(out.p,out.p<10?2:1)}%`:'');\n"
    "    $('tbTop').innerHTML='<tr><th>股東</th><th>持股</th><th>占股本</th></tr>'+X.map(x=>`<tr class=\"${x.in?'in':''}\"><td title=\"${x.n}\">${sn(x.n)}${x.in?'<i>董</i>':''}</td><td>${zh(x.s)}</td><td>${fmt(x.p,2)}%</td></tr>`).join('');\n"
    "    $('fTop').textContent=`${mt.slice(0,4)} 年報 (${+mt.slice(4,6)}/${+mt.slice(6)} 股東會)，停止過戶日的名冊，一年更新一次；灰字「董」＝已列在上面的董監。持股數是當時的，之後的買賣不會反映。`}\n"
    "  const ym=String(o.ym||'');\n")
rep('opacity:.5">v1228a</span>', 'opacity:.5">v1228b</span>')
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_dir.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
