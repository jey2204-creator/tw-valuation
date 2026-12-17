#!/usr/bin/env python3
"""香港官方統計板:組出 index.html。
用法:python3 make_index.py <lvr-board 資料夾> <輸出 index.html> [beta|prod]
樣式(<head> 到 </style>)與切換鈕取自全台總覽頁 tw/beta/index.html，內容是同資料夾的 index_body.html。
prod = 拿掉 <title> 的「(Beta)」與 #betaBanner 那一行(和其他板的上線規則相同)。
"""
import os, re, sys
board, outp = sys.argv[1], sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "beta"
here = os.path.dirname(os.path.abspath(__file__))
tw = open(os.path.join(board, "tw/beta/index.html"), encoding="utf-8").read()
hn = open(os.path.join(board, "hanoi/beta/index.html"), encoding="utf-8").read()
head = tw[:tw.index("</style>")]
head = head.replace('content="全台行情"', 'content="香港行情"')
head, n = re.subn(r"<title>.*?</title>", "<title>香港住宅官方統計板(Beta)</title>", head); assert n == 1
head, n = re.subn(r"/\* 全台總覽頁.*?\*/", "/* 香港住宅官方統計板:差餉物業估價署、土地註冊處的官方統計(沒有逐筆);配色與各縣市行情板相同。 */", head); assert n == 1
head += """.warnbox{background:var(--warn-soft);color:var(--warn);border-color:var(--warn);font-size:13.5px}
.rate{font-size:13px;color:var(--muted);white-space:nowrap}
.rate input{font:inherit;width:5.2em;padding:3px 6px;border:1px solid var(--line);border-radius:4px;background:var(--panel);color:var(--ink);text-align:right}
h3{font-family:var(--display);font-weight:600;font-size:15px;margin:0 0 8px}
.read{font-size:12.5px;color:var(--muted);min-height:20px;margin-top:4px;display:flex;flex-wrap:wrap;gap:2px 12px}
.read b{color:var(--ink);font-weight:500}
.read i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px}
.two2{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px;align-items:start}
@media (max-width:900px){.two2{grid-template-columns:minmax(0,1fr)}}
.brow{display:grid;grid-template-columns:minmax(8.5em,auto) minmax(0,1fr) 7.2em;gap:8px;align-items:center;font-size:12.5px;margin:5px 0}
.brow .bb{background:var(--chart-soft);border-radius:3px;height:14px;overflow:hidden}
.brow .bb i{display:block;height:100%;background:var(--chart)}
.brow .bv{text-align:right;font-variant-numeric:tabular-nums}
.brow .bv small{display:block;color:var(--muted);font-size:11px}
sup.lown{margin-left:2px}
#t1 tr.sel td{font-weight:500}
svg{touch-action:pan-y}
#map2 path.ar{stroke:var(--panel);stroke-linejoin:round;cursor:pointer;vector-effect:non-scaling-stroke;stroke-width:1}
#map2 path.ar:hover{stroke:var(--accent);stroke-width:2}
#map2 path.ar.sel{stroke:var(--accent);stroke-width:2.5}
#map2 text.lb{fill:var(--ink);text-anchor:middle;pointer-events:none;paint-order:stroke;stroke:var(--panel);stroke-linejoin:round;font-weight:500}
#map2{border:1px dashed var(--accent);border-radius:4px;max-height:60vh}
"""
nav = re.search(r'<nav class="cityswitch".*?</nav>', tw, re.S).group(0)
twa = re.search(r'<a [^>]*title="切換到全台[^"]*"[^>]*>全台</a>', hn)
assert twa, "找不到全台連結"
nav, n = re.subn(r'<span aria-current="page">全台</span>', twa.group(0), nav); assert n == 1
nav = re.sub(r'<a [^>]*>香港</a>', "", nav)  # 其他板加了「香港」之後，樣板裡會有這顆連結
nav = nav.replace("</nav>", '<span aria-current="page">香港</span></nav>')
# 靜態連結:Beta 頁連各板 Beta、正式版連各板正式版(頁面載入時 Beta 也會再依 #betaBanner 改一次)
nav = re.sub(r'href="[^"]*"( data-prod="([^"]*)" data-beta="([^"]*)")', lambda m: 'href="%s"%s' % (m.group(3) if mode != "prod" else m.group(2), m.group(1)), nav)
assert nav.count("<a ") >= 14 and nav.count(">香港</span>") == 1, nav.count("<a ")
sw = re.search(r'<script>addEventListener\("DOMContentLoaded".*?</script>', tw, re.S).group(0)
body = open(os.path.join(here, "index_body.html"), encoding="utf-8").read()
assert body.count("<!--NAV-->") == 1
body = body.replace("<!--NAV-->", nav + "\n    " + sw)
html = head + "</style>\n</head>\n" + body
if mode == "prod":
    html, n = re.subn(r"<title>(.*?)\(Beta\)</title>", r"<title>\1</title>", html); assert n == 1
    html, n = re.subn(r'<div id="betaBanner"[^\n]*\n', "", html); assert n == 1
# 畫面文字不該有全形括號、冒號、斜線、百分號
bad = re.findall(r"[（）：／％；]", html)
assert not bad, "有全形符號:%s" % set(bad)
open(outp, "w", encoding="utf-8").write(html)
print(outp, len(html.encode()), mode)
