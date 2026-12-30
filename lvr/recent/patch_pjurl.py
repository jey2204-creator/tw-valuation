#!/usr/bin/env python3
"""行情板:網址帶建案名就直接跳到那個建案的銷控表(12 個台灣板通用)。
用法:python3 lvr/recent/patch_pjurl.py <index.html>
網址 <行情板>/?pj=<建案名> → 頁面載入後等於在成交明細點那個建案名(pjGo)。要先套過 patch_pjgo.py。
已經套過就不動(看「PJURL」)。
"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "PJURL" in s:
    print("已經套過，不動"); sys.exit(0)
if "function pjGo(" not in s:
    print("要先套 patch_pjgo.py"); sys.exit(1)
OLD = 'if(typeof document!=="undefined")init();\n'
NEW = OLD + '''/* PJURL(2026-12-31):網址帶 ?pj=<建案名> 時，載入後直接跳到那個建案的銷控表(全台總覽的在售建案表會這樣連過來) */
(function(){try{if(typeof location==="undefined"||!location.search||typeof URLSearchParams==="undefined")return;
  var n=(new URLSearchParams(location.search).get("pj")||"").replace(/\\s+/g," ").trim();if(!n||n.length>60||typeof pjGo!=="function")return;
  setTimeout(function(){try{pjGo(n);}catch(e){}},60);}catch(e){}})();
'''
if s.count(OLD) != 1:
    print("找不到插入點"); sys.exit(1)
open(p, "w", encoding="utf-8").write(s.replace(OLD, NEW))
print("ok")
