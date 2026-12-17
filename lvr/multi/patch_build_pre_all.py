#!/usr/bin/env python3
# 其他板的 build_<板>.js:預售保留比最近 20 季更早的季(2026-12-17)。用法: python3 patch_build_pre_all.py <舊> <新>
# 輸入只有最近 20 季時，輸出的資料檔和改之前逐位元組相同。
import sys
s = open(sys.argv[1], encoding="utf-8").read()
if "seasonsA" in s:
    sys.exit("已經套用過")
def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit("找不到或次數不對(%d): %s" % (c, a[:60]))
    s = s.replace(a, b)
rep('"use strict";', '/* 2026-12-17 預售保留舊季：main.json 裡比最近 20 季更早的季別只有預售 B 檔(抓檔腳本從 110S4 起多抓)，這些「只有預售的季」不做每季筆數檢查，也不算進 seasons 標示(標示＝成屋有檔的第一季)，另外記在 BUILTIN.pre。 */\n"use strict";')
rep("perSeason={},perCS={},seasons={};", "perSeason={},perCS={},seasons={},seasonsA={};")
rep("var s=m[1]+'S'+m[2];seasons[s]=1;", "var s=m[1]+'S'+m[2];seasons[s]=1;if(m[4]==='A')seasonsA[s]=1;")
rep("if(!sList.length)fail('輸入檔裡沒有任何季別資料');",
    "if(!sList.length)fail('輸入檔裡沒有任何季別資料');\n"
    "/* sFull＝成屋 A 檔也有的季(完整季)；更早、只有預售的季是 sPre */\n"
    "var sFull=sList.filter(function(s){return seasonsA[s];}),sPre=sList.filter(function(s){return !seasonsA[s];});\n"
    "if(!sFull.length)fail('輸入檔裡沒有任何成屋季別');")
rep("var minS=null,minN=Infinity;sList.forEach(", "var minS=null,minN=Infinity;sFull.forEach(")
rep("  sList.forEach(function(s){if((perCS[c+s]||0)<L.min)", "  sFull.forEach(function(s){if((perCS[c+s]||0)<L.min)")
rep("var summary={ok:true,seasons:sList.length,first:sList[0],last:last,", "var summary={ok:true,seasons:sFull.length,first:sFull[0],last:last,")
rep("if(sList.length<16)problems.push('季數只有 '+sList.length+'，少於 16');",
    "if(sFull.length<16)problems.push('季數只有 '+sFull.length+'，少於 16');\n"
    "/* 只有預售的季：要排在所有完整季之前、季別連續、每季至少要有預售成交 */\n"
    "if(sPre.length){summary.presaleFirst=sPre[0];summary.presaleOnlySeasons=sPre.length;summary.presaleOnlyRows=sPre.reduce(function(n,s){return n+(perSeason[s]||0);},0);\n"
    "  if(sList.indexOf(sFull[0])!==sPre.length)problems.push('只有預售的季('+sPre.join('、')+')沒有全部排在完整季之前，可能有成屋檔沒抓到');\n"
    "  sPre.forEach(function(s){if(!(perSeason[s]>0))problems.push('只有預售的季 '+s+' 沒有任何預售成交');});}\n"
    "for(var gi=1;gi<sList.length;gi++){var ga=sList[gi-1].split('S'),gb=sList[gi].split('S');if((+gb[0])*4+(+gb[1])-((+ga[0])*4+(+ga[1]))!==1)problems.push('季別不連續：'+sList[gi-1]+' 之後是 '+sList[gi]);}")
rep("var body={seasons:label(sList[0])+'至'+label(last),dict:dict,rows:[]}",
    "var body=sPre.length?{seasons:label(sFull[0])+'至'+label(last),pre:label(sPre[0]),dict:dict,rows:[]}:{seasons:label(sFull[0])+'至'+label(last),dict:dict,rows:[]}")
open(sys.argv[2], "w", encoding="utf-8").write(s)
print("ok", sys.argv[2])
