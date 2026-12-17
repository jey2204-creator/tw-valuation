#!/usr/bin/env python3
"""中國城市總覽頁:組出 index.html。
用法:python3 make_index.py <lvr-board 資料夾> <輸出 index.html> [beta|prod]
樣式與切換鈕取自全台總覽頁 tw/beta/index.html;額外樣式與繪圖函式取自香港板(../hk/make_index.py、../hk/index_body.html);內容是同資料夾的 index_body.html。
prod = 拿掉 <title> 的「(Beta)」與 #betaBanner 那一行。
"""
import os, re, sys
board, outp = sys.argv[1], sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "beta"
here = os.path.dirname(os.path.abspath(__file__))
rd = lambda p: open(p, encoding="utf-8").read()
tw = rd(os.path.join(board, "tw/beta/index.html"))
hn = rd(os.path.join(board, "hanoi/beta/index.html"))
hkmk = rd(os.path.join(here, "../hk/make_index.py"))
hkbody = rd(os.path.join(here, "../hk/index_body.html"))
head = tw[:tw.index("</style>")]
head = head.replace('content="全台行情"', 'content="中國行情"')
head, n = re.subn(r"<title>.*?</title>", "<title>中國 70 城房價總覽(Beta)</title>", head); assert n == 1
head, n = re.subn(r"/\* 全台總覽頁.*?\*/", "/* 中國 70 城房價總覽:國家統計局 70 城指數＋中指百城樣本均價(沒有逐筆);配色與各縣市行情板相同。 */", head); assert n == 1
css = re.search(r'head \+= """(.*?)"""', hkmk, re.S).group(1)
head += css + "#tbl th,#tbl td{padding:6px 6px}\n#tbl td:first-child{padding-right:0;width:1%}\n.chips span.fix button{color:var(--accent);font-size:12.5px}\n"
nav = re.search(r'<nav class="cityswitch".*?</nav>', tw, re.S).group(0)
twa = re.search(r'<a [^>]*title="切換到全台[^"]*"[^>]*>全台</a>', hn); assert twa
nav, n = re.subn(r'<span aria-current="page">全台</span>', twa.group(0), nav); assert n == 1
nav = re.sub(r'<a [^>]*>中國</a>', "", nav)
nav = nav.replace("</nav>", '<span aria-current="page">中國</span></nav>')
nav = re.sub(r'href="[^"]*"( data-prod="([^"]*)" data-beta="([^"]*)")', lambda m: 'href="%s"%s' % (m.group(3) if mode != "prod" else m.group(2), m.group(1)), nav)
assert nav.count("<a ") == 15 and nav.count(">香港</a>") == 1 and nav.count(">中國</span>") == 1, nav.count("<a ")
sw = re.search(r'<script>addEventListener\("DOMContentLoaded".*?</script>', tw, re.S).group(0)
# 共用函式:mlist、fmtN～ymT、el～cut、grp
def between(s, a, b):
    i = s.index(a); j = s.index(b, i); return s[i:j]
helpers = between(hkbody, "function mlist(", "\nvar PM=") + "\n" + between(hkbody, "function fmtN(", "/* 單位換算 */") + between(hkbody, "function el(", "function flagTxt(")
grp = between(hkbody, "function grp(", "\nCLS.forEach")
body = rd(os.path.join(here, "index_body.html"))
for k, v in (("<!--NAV-->", nav + "\n    " + sw), ("/*HELPERS*/", helpers), ("/*GRP*/", grp)):
    assert body.count(k) == 1, k
    body = body.replace(k, v)
html = head + "</style>\n</head>\n" + body
if mode == "prod":
    html, n = re.subn(r"<title>(.*?)\(Beta\)</title>", r"<title>\1</title>", html); assert n == 1
    html, n = re.subn(r'<div id="betaBanner"[^\n]*\n', "", html); assert n == 1
bad = re.findall(r"[（）：／％；]", html)
assert not bad, "有全形符號:%s" % set(bad)
open(outp, "w", encoding="utf-8").write(html)
print(outp, len(html.encode()), mode)
