#!/usr/bin/env python3
"""每 10 天的新成交也對備查建案(2026-12-30，12 個台灣板通用;要先套 patch_recent.py)。
recent.js 多一個 RECENTB.pj={p:[...],r:{編號:索引}}(mkrecent.js 用 build_pjres.js 產生)，頁面載入時併進 window.PJRES:
同縣市、同鄉鎮、同備查建案名的用原本那一個，沒有的才新增。pjres.js 沒載入時不做。
用法:python3 patch_recent_pj.py <舊 index.html> <新 index.html>"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
a = '''  (B.gp||[]).forEach(function(g){var r=ids[g[0]];if(r&&!r.xg)r.xg=g[1];});'''
if s.count(a) != 1:
    sys.exit('對不到')
if 'Q=B.pj' in s:
    sys.exit('這個檔已經套過了')
s = s.replace(a, a + '''
  try{var J=window.PJRES,Q=B.pj;if(J&&J.p&&J.r&&Q&&Q.p&&Q.r){var km={},mp=[];J.p.forEach(function(p,i){km[p[0]+"|"+p[1]+"|"+p[2]]=i;});Q.p.forEach(function(p,i){var k=p[0]+"|"+p[1]+"|"+p[2];if(km[k]==null){km[k]=J.p.length;J.p.push(p);}mp[i]=km[k];});Object.keys(Q.r).forEach(function(id){if(J.r[id]==null)J.r[id]=mp[Q.r[id]];});}}catch(e2){}''')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', dst)
