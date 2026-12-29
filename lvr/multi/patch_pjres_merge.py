#!/usr/bin/env python3
# 成屋對備查建案:同一張建照分幾個名字備查的，併成一個並顯示「A / B」(2026-12-29)
# 用法:python3 patch_pjres_merge.py <index.html> <輸出>
# 需要頁面已套 patch_pjres.py。配合新版 build_pjres.js(PJRES.p 每筆第 7 格＝併名時的顯示名)。舊的 pjres.js 沒有第 7 格，頁面照舊。
import sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
if 'pjres.js' not in s:
    sys.exit('這個頁面還沒套 patch_pjres.py')
if 'r.pjn=' in s:
    sys.exit('已經套過 patch_pjres_merge.py')
n = [0]
def rep(a, b, cnt=1):
    global s
    c = s.count(a)
    if c != cnt:
        sys.exit('找不到預期的位置(應有 %d 處，實際 %d 處):%s' % (cnt, c, a[:70]))
    s = s.replace(a, b)
    n[0] += 1

# 1 prep:記顯示名，搜尋字串加上各個名字
rep('if(pq){r.pjr=pq[2];r.pjd=pq[1];var pb=bldFind(r.c,pq[1],pq[2]);r.s+=" "+pq[2]+',
    'if(pq){r.pjr=pq[2];r.pjd=pq[1];r.pjn=pq[6]||pq[2];var pb=bldFind(r.c,pq[1],pq[2]);r.s+=" "+pq[2]+(pq[6]?" "+pq[6]:"")+')

# 2 明細表的建案名
rep('''return "<b title='成屋成交沒有建案名，這是用基地地號對到的預售備查建案(推定)'>"+esc(r.pjr)+"</b>"''',
    '''return "<b title='成屋成交沒有建案名，這是用基地地號對到的預售備查建案(推定)"+(r.pjn!==r.pjr?";同一張建照分幾個名字申報備查，分不出這一戶是哪一個名字":"")+"'>"+esc(r.pjn||r.pjr)+"</b>"''')

# 3 明細上方的建案區塊
rep('x=g[k]={c:r.c,d:r.pjd,n:r.pjr,rows:0,', 'x=g[k]={c:r.c,d:r.pjd,n:r.pjr,sn:r.pjn||r.pjr,rows:0,')
rep('''return "<div class='pjr-i'><b>"+esc(x.n)+"</b>("+esc(x.d)+")|''',
    '''return "<div class='pjr-i'><b>"+esc(x.sn)+"</b>("+esc(x.d)+")"+(x.sn!==x.n?"<span class='spec'>(同一張建照分 "+x.sn.split(" / ").length+" 個名字申報備查，分不出每一戶是哪一個;建設公司相同)</span>":"")+"|''')

# 4 說明
rep('同一塊地分期備查、對到的戶數超過備查戶數的都不對;',
    '同一塊地分期備查(不同建照)、對到的戶數超過備查戶數的都不對;同一張建照分幾個名字申報備查的(例:C區、D區)分不出每一戶是哪一個，併成一個，建案名寫成「A / B」;')

open(out, 'w', encoding='utf-8').write(s)
print('ok，改了 %d 處' % n[0])
