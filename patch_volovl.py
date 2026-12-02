#!/usr/bin/env python3
"""2026-12-02 掃描頁：小卡 K 線底部疊成交量柱（方案 🅰️）

用法：python3 patch_volovl.py        → 讀 scan.html，輸出 beta_scan_vol.html
      python3 patch_volovl.py prod   → 直接改 scan.html（已套用過會因 assert 中止）

起因：世杰 12/2 16:48 貼自選掃描頁截圖說「我想看成交量」；19:18 選「🅰️ 出 beta」。
做法（只改前端 drawK，小卡高度不變、投/外兩列照留）：
  - 台股小卡（日K、週K）在 K 線區最下面約 1/4 疊半透明量柱：紅＝收≥開、綠＝收<開。
  - 量 ≥ 前 5 根均量 1.5 倍的那根顏色加深（爆量）。
  - K 線價位底部多留一點空間（5% → 13%），K 棒低點盡量不壓到量柱。
  - 注意/上榜的小圓點留在原位、加一圈底色外框，壓在量柱上也看得清楚。
  - 月K、海外龍頭小卡原本就有獨立量柱，不動；放大卡不動。
"""
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
SRC = 'scan.html'
OUT = 'scan.html' if PROD else 'beta_scan_vol.html'
VER = 'v1202d'

s = open(SRC, encoding='utf-8').read()
assert 'ovlH' not in s, '已套用過'


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:90])
    s = s.replace(old, new)


# 1) 疊圖區高度
rep("const priceH=Hh-top-volH-(volH?gap:0)-(nI?(mini?2:0):(instH+gap)*2)-axisH;",
    "const priceH=Hh-top-volH-(volH?gap:0)-(nI?(mini?2:0):(instH+gap)*2)-axisH,ovlH=mini&&!nI?Math.round(priceH*0.25):0;   // 2026-12-02：小卡 K 線底部疊量柱")
# 2) 底部多留空間
rep("lo-=pad*(hasFd?(mini?3.4:2.6):1);",
    "lo-=pad*(hasFd?(mini?3.4:2.6):ovlH?2.6:1);")
# 3) 畫量柱（格線之後、K 棒之前）
rep("  // 成交量（放大卡）\n",
    "  if(ovlH){const b0=top+priceH,vmax=Math.max(1,...vis.map(x=>x.v||0));g.save();vis.forEach((x,j)=>{const v=x.v||0;if(!v)return;const i=s+j;let a=0,k=0;for(let q=Math.max(0,i-5);q<i;q++){a+=all[q].v||0;k++}const hot=k>=3&&a>0&&v>=1.5*a/k,hh=Math.max(1,v/vmax*ovlH);g.fillStyle=x.c>=x.o?up:dn;g.globalAlpha=hot?.62:.26;g.fillRect(X(j)-bw/2,b0-hh,bw,hh)});g.restore()}\n"
    "  // 成交量（放大卡）\n")
# 4) 小圓點加底色外框
rep("g.beginPath();g.arc(X(j),y0,mini?1.6:2.6,0,Math.PI*2);g.fill()})}",
    "g.beginPath();g.arc(X(j),y0,mini?1.6:2.6,0,Math.PI*2);if(ovlH){g.strokeStyle=css('--card')||'#fff';g.lineWidth=1.6;g.stroke()}g.fill()})}")
rep("g.beginPath();g.arc(X(j),y1,k===2?(mini?2.6:4):(mini?1.3:2.2),0,Math.PI*2);g.fill()})}",
    "g.beginPath();g.arc(X(j),y1,k===2?(mini?2.6:4):(mini?1.3:2.2),0,Math.PI*2);if(ovlH){g.strokeStyle=css('--card')||'#fff';g.lineWidth=1.4;g.stroke()}g.fill()})}")
# 5) 頁尾說明＋版本
rep("紅虛線＝前 20 日最高)，下面兩條＝投信/外資每日買賣超 (紅買綠賣)。",
    "紅虛線＝前 20 日最高)，K 線底部淡色柱＝<b>成交量</b> (紅＝收紅、綠＝收黑，各檔自己跟自己比、最高那根頂到約 1/4 高；顏色深＝量 ≥ 前 5 根均量的 1.5 倍；週K＝每週合計)，下面兩條＝投信/外資每日買賣超 (紅買綠賣)。")
rep('<span style="opacity:.5">v1201n</span>', f'<span style="opacity:.5">{VER}</span>')

open(OUT, 'w', encoding='utf-8').write(s)
print('wrote', OUT)
