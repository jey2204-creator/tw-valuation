#!/usr/bin/env python3
"""河內行情板 index.html 組裝（只在第一次建立或要重套嘉義/高雄板樣式時用）：
python3 make_index.py <高雄或嘉義板的 index.html(取 <style>)> <index_body.html> <輸出 index.html>
之後改功能直接改 hanoi/beta/index.html 即可。"""
import sys, re
src, body, out = sys.argv[1:4]
h = open(src, encoding="utf-8").read()
css = h[h.index("<style"):h.index("</style>")]
extra = r"""
/* ===== 河內板追加 ===== */
:root{--water:#a9cdea;--road:#c2410c}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--water:#2c4f78;--road:#ff9a4d}}
:root[data-theme="dark"]{--water:#2c4f78;--road:#ff9a4d}
.typebar{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.typebar button{padding:5px 12px;border-radius:99px;border-color:var(--line);font-size:14px;white-space:nowrap}
.typebar button[aria-pressed=true]{background:var(--ink);color:var(--panel);border-color:var(--ink)}
.typebar button[aria-pressed=true] .spec{color:inherit;opacity:.75}
#askBanner b{font-weight:700}
#mapBox path[data-d],#mapBox path[data-gw]{cursor:pointer}
#mapBox path[data-d]:hover,#mapBox path[data-gw]:hover,#mapBox path:focus-visible{stroke:var(--accent);outline:none}
#mapBox text.wl{fill:#2a5d8f;font-style:italic;stroke:var(--water)}
#mapBox .legend .osm{font-size:11px}
#mapBox .legend i{vertical-align:-1px}
.pjbar button:disabled{opacity:.45;cursor:not-allowed}
.seg button:disabled{opacity:.5;cursor:not-allowed}
.cu{display:none}
.unitrow{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:0 0 10px}
.unitrow .pjl0{font-size:13px;color:var(--muted)}
.unitrow .spec{flex:1 1 260px;min-width:0}
#baseTbl td:first-child{white-space:normal;min-width:190px}
#baseTbl .spec,#distTbl .spec{font-weight:400}
@media (max-width:640px){
  .dk{display:none}
  .cu{display:inline}
  .unitrow{margin-bottom:6px}.unitrow .seg button{min-height:34px}.unitrow .spec{flex-basis:100%}
  .typebar{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin:0 -10px 6px;padding:0 10px}
  .typebar::-webkit-scrollbar{display:none}
  .typebar button{flex:none;font-size:13px;padding:5px 10px;min-height:34px}
  .typebar button .spec{display:none}
  table.cards td:empty{display:none}
  #hrows.cards tbody tr::before{content:"";flex-basis:100%;height:0;order:2}
  #hrows.cards td:nth-child(-n+3){order:1}
  #hrows.cards td:nth-child(3){color:var(--ink)}
  #hrows.cards td:nth-child(n+4):not(.addr):not(.strong){order:6}
  #hgrp.cards td:not(.addr):not(.strong){order:6}
  #hrows.cards td.dd{display:none}
  body.u-vn table.cards td.u-m2::after{content:" 百萬/㎡";font-size:11px;font-weight:400;color:var(--muted)}
  body.u-tw table.cards td.u-m2::after{content:" 萬/坪";font-size:11px;font-weight:400;color:var(--muted)}
  body.u-vn table.cards td.u-a::after{content:" ㎡"} body.u-vn table.cards td.u-ty::after{content:" tỷ"}
  body.u-tw table.cards td.u-a::after{content:" 坪"} body.u-tw table.cards td.u-ty::after{content:" 萬台幣"}
  table.cards td.u-tp::before{content:"= "} body.u-vn table.cards td.u-tp::after{content:" 萬台幣/坪"} body.u-tw table.cards td.u-tp::after{content:" 百萬越盾/㎡"}
  table.cards td.u-bd:not(:empty)::after{content:" 房"} table.cards td.u-rp:not(:empty)::before{content:"重複 "} table.cards td.u-rp:not(:empty)::after{content:" 次"}
  table.cards td.u-rg::before{content:"範圍 "}
  #baseTbl{font-size:12px} #baseTbl td:first-child{min-width:130px}
}
"""
head = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="河內行情">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>河內開價行情板(Beta)</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@600;900&display=swap" rel="stylesheet">
"""
b = open(body, encoding="utf-8").read()
open(out, "w", encoding="utf-8").write(head + css + extra + "</style>\n</head>\n" + b)
print("ok", len(head + css + extra + b))
