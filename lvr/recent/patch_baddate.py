#!/usr/bin/env python3
"""成交日有誤的成交預設不列入(2026-12-30，12 個台灣板通用;要先套 patch_recent.py)。
每季資料裡成交日晚於「data.js 最新一季季末」的，一定是官方登錄錯誤(例:彰投 122/03/23、屏東 120/08/21)。
標 r.bd=1:沒打關鍵字時不進任何篩選結果(摘要、趨勢、地圖、比價、明細);打關鍵字查得到，明細標紅色「日期有誤」。
門牌估價、銷控表沒有另外排除。用法:python3 patch_baddate.py <舊 index.html> <新 index.html>"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit('對不到(%d 次，應該 %d 次):%s' % (c, n, a[:70]))
    s = s.replace(a, b)
if 'bdPill' in s:
    sys.exit('這個檔已經套過了')
rep('var rDay=0;try{rDay=localStorage.getItem("lvrRDay")==="1"?1:0;}catch(e){}',
    '''var rDay=0;try{rDay=localStorage.getItem("lvrRDay")==="1"?1:0;}catch(e){}
/* 成交日有誤(2026-12-30):每季資料裡成交日晚於最新一季季末的一定是官方登錄錯誤;r.bd=1，沒打關鍵字時不列入 */
var NBD=0;(function(){try{var m=/(\\d+)年第(\\d)季$/.exec(window.BUILTIN.seasons||"");if(!m||!BASE)return;var qe=(+m[1]+1911)*10000+(+m[2])*3*100+31;BASE.forEach(function(r){if(!r._n&&r.date>qe){r.bd=1;NBD++;}});}catch(e){}})();
function bdPill(r){return r.bd?"<span class='pill cx' title='官方登錄的成交日晚於資料發布的那一季，應該是登錄錯誤。只有打關鍵字時才會列出，不列入統計'>日期有誤</span>":"";}''')
rep('    if(f.ls&&!r.ls)return false;', '    if(r.bd&&!f.kw)return false;\n    if(f.ls&&!r.ls)return false;')
rep('var marks=nwPill(r)+firstPill(r)+', 'var marks=bdPill(r)+nwPill(r)+firstPill(r)+')
rep('''"，明細標「新」)":"")''', '''"，明細標「新」)":"")+(NBD?"，另有 "+NBD+" 筆成交日有誤(晚於資料發布的那一季)預設不列入，打關鍵字查得到":"")''')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
