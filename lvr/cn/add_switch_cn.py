#!/usr/bin/env python3
"""其他板的切換鈕最後面(香港右邊)加「中國」。用法:python3 add_switch_cn.py <index.html>…
以該頁切換鈕裡最後一個連結當樣板(屬性寫法照抄)，只換網址、title、文字。已經有「中國」的檔案會跳過。
路徑含 beta 資料夾的檔案，靜態連結指向 hk/beta/(頁面載入時本來就會依 #betaBanner 改成 data-beta)。"""
import re, sys
P = "https://jey2204-creator.github.io/lvr-board/cn/"
for f in sys.argv[1:]:
    t = open(f, encoding="utf-8").read()
    navs = re.findall(r'<nav class="cityswitch".*?</nav>', t, re.S)
    assert len(navs) == 1, (f, len(navs))
    nav = navs[0]
    if "中國" in nav:
        print("skip", f); continue
    tpl = re.findall(r"<a [^>]*>[^<]*</a>", nav)[-1]
    a = re.sub(r'data-prod="[^"]*"', 'data-prod="%s"' % P, tpl)
    a = re.sub(r'data-beta="[^"]*"', 'data-beta="%sbeta/"' % P, a)
    beta = "beta" in f.replace("\\", "/").split("/")
    a = re.sub(r'href="[^"]*"', 'href="%s"' % (P + "beta/" if beta else P), a)
    a = re.sub(r'title="[^"]*"', 'title="切換到中國 70 城房價總覽"', a)
    a = re.sub(r">[^<]*</a>$", ">中國</a>", a)
    assert a.count("lvr-board/cn/") == 3 and "中國</a>" in a, a
    new = nav[:-len("</nav>")] + a + "</nav>"
    t2 = t.replace(nav, new); assert t2 != t and len(t2) - len(t) == len(a)
    open(f, "w", encoding="utf-8").write(t2)
    print("ok", f, "beta" if beta else "prod")
