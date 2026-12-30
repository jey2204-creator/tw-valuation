#!/usr/bin/env python3
"""成屋版銷控表:原本的社區分組畫不出來時，改用「對到同一個備查建案的成屋」當範圍(2026-12-30，12 個台灣板通用)。
來由:古坑「中興一路發」(中興一路8巷5號)6 筆成屋，官方完工年 2 筆寫 113、4 筆寫 114，被分成兩個社區，銷控表出不來。
只在原本的 xkaPick 回傳空的時候才用;畫面上的成屋要有 8 成以上對到同一個備查建案、該建案的成屋至少 3 筆、八成以上是有樓層的型態。
用法:python3 patch_xka_pj.py <舊 index.html> <新 index.html>"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit('對不到(%d 次，應該 %d 次):%s' % (c, n, a[:70]))
    s = s.replace(a, b)
if 'xkaPickPj' in s:
    sys.exit('這個檔已經套過了')
rep('function xkaPick(){var v=VIEW.filter(xkaOk);if(v.length<3)return null;',
    '''/* 2026-12-30:原本的分組畫不出來時，畫面上的成屋幾乎都對到同一個備查建案(pjres)就用那個建案當範圍(同一棟被官方登成不同完工年時也畫得出來) */
function xkaPick(){return xkaPick0()||xkaPickPj();}
function xkaPickPj(){var v=VIEW.filter(xkaOk);if(v.length<3)return null;var cc={},bk="";v.forEach(function(r){if(r.pjr){var k=r.c+"|"+r.pjd+"|"+r.pjr;cc[k]=(cc[k]||0)+1;if(!bk||cc[k]>cc[bk])bk=k;}});
  if(!bk||cc[bk]<v.length*0.8)return null;var rows=DATA.filter(function(r){return xkaOk(r)&&r.pjr&&r.c+"|"+r.pjd+"|"+r.pjr===bk;});if(rows.length<3)return null;
  var ft=rows.filter(function(r){return FTYPES[r.type];}).length;if(ft<rows.length*0.8)return null;
  return {g:"pj:"+bk+"|"+rows.length,name:rows[0].pjn||rows[0].pjr,rows:rows,zones:[],c:rows[0].c,d:rows[0].d,pj:1};}
function xkaPick0(){var v=VIEW.filter(xkaOk);if(v.length<3)return null;''')
rep('''<p class='xnote'>成屋版:這個社區沒有預售申報，改用成屋成交的門牌(號＋樓層＋之N)排成格子，''',
    '''<p class='xnote'>"+(P.pj?"範圍是用基地地號對到同一個備查建案的成屋(推定)。":"")+"成屋版:這個社區沒有預售申報，改用成屋成交的門牌(號＋樓層＋之N)排成格子，''')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
