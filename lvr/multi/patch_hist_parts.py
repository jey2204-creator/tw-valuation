#!/usr/bin/env python3
# 把「101 年起舊資料」(hist.js)開給其他板用，並支援舊資料分成多個檔(2026-12-29，台北板)
# 用法: python3 patch_hist_parts.py <舊 index.html> <新 index.html> <舊資料檔數，例 3>
# 前提:頁面已經有舊資料的程式(XKAH=0 關著；由嘉義・雲林頁面用 patch_index 轉出來的板都有)。
# 檔名:hist.js(window.HISTB，含 parts)、hist2.js、hist3.js…((window.HISTP)[K])，由 mkhist_parts.js 產生，和 index.html 放同一個資料夾。
import sys

src, dst, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
s = open(src, encoding="utf-8").read()
if "XKAHN" in s:
    sys.exit("已經套用過 patch_hist_parts")
if not 1 <= n <= 9:
    sys.exit("檔數要在 1～9")


def rep(old, new, cnt=1):
    global s
    c = s.count(old)
    if c != cnt:
        sys.exit("找不到或不唯一(%d 次): %s" % (c, old[:70]))
    s = s.replace(old, new)


# 1 打開舊資料，記下檔數
rep('XKACSV=null,XKAH=0,HISTD=null,', 'XKACSV=null,XKAH=1,XKAHN=%d,HISTD=null,' % n)

# 2 載入:XKAHN 個檔一起抓，全部到了才接起來；hist.js 寫的 parts 比 XKAHN 多時再補抓
rep('''function xkaHist(){if(!XKAH||HISTST)return;HISTST=1;var s=document.createElement("script");s.src="hist.js";
  s.onload=function(){try{var B=window.HISTB;HISTD=expand0(B).map(inCalc);''',
    '''function xkaHist(){if(!XKAH||HISTST)return;HISTST=1;var dead=0,
  bad=function(){if(dead)return;dead=1;HISTST=3;renderXkb(true);tlHistDone();},
  get=function(a,b,cb){var left=b-a+1;for(var i=a;i<=b;i++){var s=document.createElement("script");s.src=i>1?"hist"+i+".js":"hist.js";s.onload=function(){if(!--left)cb();};s.onerror=bad;document.head.appendChild(s);}},
  fin=function(){if(dead)return;try{var B=window.HISTB,P=window.HISTP||{},np=B.parts||1,i;for(i=2;i<=np;i++)if(!P[i])return get(i,np,fin);
    if(np>1){var R=[B.rows];for(i=2;i<=np;i++)R.push(P[i]);B={seasons:B.seasons,dict:B.dict,rows:Array.prototype.concat.apply([],R)};window.HISTP=null;window.HISTB.rows=[];}
    HISTD=expand0(B).map(inCalc);''')
rep('''ubFix(HISTD,1);HISTST=2;}catch(e){HISTST=3;}renderXkb(true);tlHistDone();};
  s.onerror=function(){HISTST=3;renderXkb(true);tlHistDone();};document.head.appendChild(s);}''',
    '''ubFix(HISTD,1);HISTST=2;}catch(e){HISTST=3;}renderXkb(true);tlHistDone();};
  get(1,XKAHN,fin);}''')

# 3 說明文字:各板舊資料的第一季不一樣(台北從 101 年第 4 季)，不寫死季別
rep('會併入民國 101 年第 3 季起的舊成交(只有住宅大樓、華廈)', '會併入民國 101 年起的舊成交(只有住宅大樓、華廈)')

open(dst, "w", encoding="utf-8").write(s)
print("ok", len(s))
