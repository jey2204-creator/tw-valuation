#!/usr/bin/env python3
"""福岡行情板:組出 index.html。
用法:python3 make_index.py <lvr-board 資料夾> <輸出 index.html> [beta|prod]
樣式取自中國總覽頁 cn/beta/index.html(它已含全台頁與香港板的樣式);切換鈕也取自那裡，在「中國」右邊加「福岡」;內容是同資料夾的 index_body.html。
prod = 拿掉 <title> 的「(Beta)」與 #betaBanner 那一行。
"""
import os, re, sys
board, outp = sys.argv[1], sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "beta"
here = os.path.dirname(os.path.abspath(__file__))
rd = lambda p: open(p, encoding="utf-8").read()
cn = rd(os.path.join(board, "cn/beta/index.html"))
head = cn[:cn.index("</style>")]
head = head.replace('content="中國行情"', 'content="福岡行情"')
head, n = re.subn(r"<title>.*?</title>", "<title>福岡市行情板(Beta)</title>", head); assert n == 1
head, n = re.subn(r"/\* 中國 70 城房價總覽.*?\*/", "/* 福岡市行情板:日本國土交通省不動產價格逐筆資料(到町);配色與各縣市行情板相同。 */", head); assert n == 1
head += ".tile .v .up,.tile .v .down,.tile .v .flat{font-size:inherit}\n#listTbl td{white-space:nowrap}\n#townTbl td:nth-child(3){white-space:normal;min-width:5em}\n"
nav = re.search(r'<nav class="cityswitch".*?</nav>', cn, re.S).group(0)
P = "https://jey2204-creator.github.io/lvr-board/"
cna = '<a href="%scn/beta/" data-prod="%scn/" data-beta="%scn/beta/" title="切換到中國 70 城房價總覽">中國</a>' % (P, P, P)
nav, n = re.subn(r'<span aria-current="page">中國</span>', cna, nav); assert n == 1
nav = re.sub(r'<a [^>]*>福岡</a>', "", nav)
nav = nav.replace("</nav>", '<span aria-current="page">福岡</span></nav>')
nav = re.sub(r'href="[^"]*"( data-prod="([^"]*)" data-beta="([^"]*)")', lambda m: 'href="%s"%s' % (m.group(3) if mode != "prod" else m.group(2), m.group(1)), nav)
assert nav.count("<a ") == 16 and nav.count(">中國</a>") == 1 and nav.count(">福岡</span>") == 1, nav.count("<a ")
sw = re.search(r'<script>addEventListener\("DOMContentLoaded".*?</script>', cn, re.S).group(0)
body = rd(os.path.join(here, "index_body.html"))
assert body.count("<!--NAV-->") == 1
body = body.replace("<!--NAV-->", nav + "\n    " + sw)
html = head + "</style>\n</head>\n" + body
if mode == "prod":
    html, n = re.subn(r"<title>(.*?)\(Beta\)</title>", r"<title>\1</title>", html); assert n == 1
    html, n = re.subn(r'<div id="betaBanner"[^\n]*\n', "", html); assert n == 1
bad = re.findall(r"[（）：／％；]", html)
assert not bad, "有全形符號:%s" % set(bad)
open(outp, "w", encoding="utf-8").write(html)
print(outp, len(html.encode()), mode)
