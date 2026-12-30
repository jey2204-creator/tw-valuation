#!/usr/bin/env python3
"""全台總覽「在售建案(預售)」面板:建案名變成連結，另開分頁到該縣市行情板並直接跳到銷控表(?pj=建案名)。
用法:python3 lvr/tw/patch_onsale_link.py <tw/beta/index.html 或 tw/index.html>
要先套 patch_onsale_panel.py;各行情板要先套 lvr/recent/patch_pjurl.py。已經套過就不動(看「osLink」)。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "osLink" in s:
    print("已經套過，不動"); sys.exit(0)
def rep(s, old, new, name):
    if s.count(old) != 1:
        print("找不到插入點:" + name); sys.exit(1)
    return s.replace(old, new)
s = rep(s, "#osMore{margin", "#osPj td.w a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}\n#osPj td.w a:hover{color:var(--accent);text-decoration-color:var(--accent)}\n#osMore{margin", "css")
s = rep(s, 'var regName=function(){return st.reg<0?"全台":GEO[st.reg];};',
        'var regName=function(){return st.reg<0?"全台":GEO[st.reg];};\n'
        '/* osLink:有預售成交的建案連到該縣市行情板的銷控表(行情板的 PJURL);還沒成交的不連 */\n'
        'var osLink=function(r){var bd=O.cb?O.cb[GEO[r[0]]]:null;if(bd==null||r[4]==="n")return esc(r[2]);\n'
        '  return "<a href=\'https://jey2204-creator.github.io/lvr-board/"+bd+(isBeta?"beta/":"")+"?pj="+encodeURIComponent(r[2])+"\' target=\'_blank\' rel=\'noopener\' title=\'另開分頁:到行情板看這個建案的銷控表與成交明細\'>"+esc(r[2])+"</a>";};', "fn")
s = rep(s, """"</td><td class='w'>"+esc(r[2])+(res?""", """"</td><td class='w'>"+osLink(r)+(res?""", "cell")
s = rep(s, "要看某個建案的成交與銷控表，到該縣市的行情板打建案名。", "點建案名會另開分頁，到該縣市行情板看那個建案的銷控表與成交明細(🆕 還沒有成交，不能點)。", "note")
open(p, "w", encoding="utf-8").write(s)
print("ok")
