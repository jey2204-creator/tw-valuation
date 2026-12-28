#!/usr/bin/env python3
"""個股頁「董監持股」卡補兩項 (2026/12/28 世杰對 12/26 beta 說「OK、都補」)：
  1. 🟠 持股不足成數 標籤 (證交所／櫃買「董事、監察人持股不足法定成數彙總表」列名，且用本月持股重算仍不足)
  2. 👪 關係人 (配偶、未成年子女、利用他人名義) 持股與質押一行＋「🟠 關係人質押高」標籤
資料：fetch_dir.py 分片多了 rel、lack。

用法：python3 patch_dir2.py        → beta_dir.html
      python3 patch_dir2.py prod   → index.html (只能跑一次，錨點找不到會中止)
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

rep('''<div class="sx thin" id="dirK" hidden></div>''',
    '''<div class="sx thin" id="dirK" hidden></div>
  <p class="foot" id="dirRel" hidden style="margin:3px 0 0"></p>''')
rep("$('dirK').hidden=true;$('dirK').innerHTML='';$('fDir').textContent='';",
    "$('dirK').hidden=true;$('dirK').innerHTML='';$('dirRel').hidden=true;$('fDir').textContent='';")
# 標籤
rep("const tag=!hold?['','⚪ 董監沒有持股']:plr>=50?['bad','🔴 質押偏高']:plr>=30?",
    "const rel=o.rel||null,rplr=rel&&rel[0]>0?rel[1]/rel[0]*100:null,relBig=rel&&(sh?rel[0]/sh>=0.01:rel[0]>=hold*0.2),lack=o.lack&&(o.lack[0]>0||o.lack[3]>0)?o.lack:null;\n"
    "  const tag=!hold&&!lack?['','⚪ 董監沒有持股']:plr>=50?['bad','🔴 質押偏高']:lack?['mid','🟠 持股不足成數']:plr>=30?")
rep(":dE!=null&&dE<=-20?['mid','🟠 任內減持']:['ok','🟢 沒有警訊'];",
    ":dE!=null&&dE<=-20?['mid','🟠 任內減持']:rplr>=50&&relBig?['mid','🟠 關係人質押高']:['ok','🟢 沒有警訊'];")
rep("'🟢 沒有警訊':'質押比低、持股沒有明顯減少'}[tag[1]];",
    "'🟢 沒有警訊':'質押比低、持股沒有明顯減少','🟠 持股不足成數':lack?(lack[0]>0?`全體董事持股低於法定成數，還差 <strong>${zh(lack[0])}</strong>`:'全體監察人持股低於法定成數'):'','🟠 關係人質押高':`董監本人質押不高，但關係人持股有 <strong>${fmt(rplr||0,0)}%</strong> 拿去質押`}[tag[1]];")
# 關係人一行
rep("  // 明細表\n",
    "  const showRel=rel&&(rel[1]>0||(sh?rel[0]/sh>=0.001:rel[0]>0));$('dirRel').hidden=!showRel;\n"
    "  if(showRel)$('dirRel').innerHTML=`👪 關係人另持 <strong>${zh(rel[0])}</strong>`+(sh?` (${fmt(rel[0]/sh*100,rel[0]/sh<0.01?2:1)}%)`:'')+(rel[1]>0?`・質押 <strong${rplr>=50?' style=\"color:var(--up)\"':''}>${fmt(rplr,0)}%</strong>`:'・沒有質押')+(pct!=null&&sh?`・連董監合計 ${fmt(pct+rel[0]/sh*100,1)}%`:'');\n"
    "  // 明細表\n")
rep("`・本站累積 ${H.length} 個月`)+' <span style=\"opacity:.5\">v1226a</span>';",
    "`・本站累積 ${H.length} 個月`)+(lack&&lack[2]?`・不足成數名單 ${+lack[2].slice(4,6)}/${+lack[2].slice(6)} 出表`:'')+' <span style=\"opacity:.5\">v1228a</span>';")
rep("連續 3 個月減少 🟠。",
    "連續 3 個月減少 🟠。持股不足成數 🟠：公司被主管機關列在「董事、監察人持股不足法定成數」名單 (不常更新)，而且用這個月的董事持股重算仍低於應持有股數；差額沒有算法人代表人分戶與信託股數，會略為高估。👪 關係人＝董監與法人代表人的配偶、未成年子女、利用他人名義持有的股數，只算董監持股以外的部分；夫妻都在名單上時會互相申報，本站只算一邊，是估計值。關係人質押 ≥50% 且持股占股本 1% 以上 🟠。")
if not prod:
    s = s.replace('<title>', '<title>[beta] ', 1)
dst = 'index.html' if prod else 'beta_dir.html'
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst, len(s))
