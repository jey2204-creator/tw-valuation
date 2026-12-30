#!/usr/bin/env python3
"""行情板:網址帶建案名就直接跳到那個建案的銷控表(12 個台灣板通用)。
用法:python3 lvr/recent/patch_pjurl.py <index.html>
網址 <行情板>/?pj=<建案名> → 頁面載入後等於在成交明細點那個建案名(pjGo)。要先套過 patch_pjgo.py。
已經套過就不動(看「PJURL2」);只套過第一版(有 PJURL、沒有 PJURL2)的會補上捲動修正。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
V1 = "  setTimeout(function(){try{pjGo(n);}catch(e){}},60);}catch(e){}})();\n"
if "PJURL2" in s:
    print("已經套過，不動"); sys.exit(0)
if "function pjGo(" not in s:
    print("要先套 patch_pjgo.py"); sys.exit(1)
OLD = 'if(typeof document!=="undefined")init();\n'
NEW = OLD + '''/* PJURL(2026-12-31):網址帶 ?pj=<建案名> 時，載入後直接跳到那個建案的銷控表(全台總覽的在售建案表會這樣連過來) */
(function(){try{if(typeof location==="undefined"||!location.search||typeof URLSearchParams==="undefined")return;
  var n=(new URLSearchParams(location.search).get("pj")||"").replace(/\\s+/g," ").trim();if(!n||n.length>60||typeof pjGo!=="function")return;
  var used=false,mark=function(){used=true;};["wheel","touchstart","keydown","mousedown"].forEach(function(t){addEventListener(t,mark,{passive:true,once:true});});
  /* PJURL2:平滑捲動在背景分頁或較慢的裝置上可能沒捲到，補兩次直接捲(使用者已經自己操作就不捲) */
  var fix=function(){try{if(used)return;var x=document.getElementById("xkb");if(!x||x.hidden)return;var t=x.getBoundingClientRect().top;if(t<-8||t>120)window.scrollTo(0,Math.max(0,window.pageYOffset+t-64));}catch(e){}};
  setTimeout(function(){try{pjGo(n);}catch(e){}setTimeout(fix,900);setTimeout(fix,2600);},60);}catch(e){}})();
'''
V2 = NEW[NEW.index("  var used=false"):]
if "PJURL" in s:
    if s.count(V1) != 1:
        print("找不到第一版的插入點"); sys.exit(1)
    open(p, "w", encoding="utf-8").write(s.replace(V1, V2)); print("ok(補上捲動修正)"); sys.exit(0)
if s.count(OLD) != 1:
    print("找不到插入點"); sys.exit(1)
open(p, "w", encoding="utf-8").write(s.replace(OLD, NEW))
print("ok")
