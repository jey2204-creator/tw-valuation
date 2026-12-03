#!/usr/bin/env python3
"""2026-12-03 掃描頁記憶體主題：🌏 海外龍頭加美股 ETF「DRAM」（Roundhill Memory ETF）（方案 ①）

用法：python3 patch_ovdram.py        → 讀 scan.html，輸出 beta_scan_dram.html（只在 beta 頁把 DRAM 塞進記憶體主題，正式版不變）
      python3 patch_ovdram.py prod   → 改 data/themes.json（mem 的 us、ov 各加一筆）＋ scan.html 頁尾版號；beta 頁改轉址

起因：世杰 12/3 12:41 貼記憶體掃描頁截圖說想新增 ETF；12:44 選「① 出 beta」（海外龍頭那排加 DRAM；② 加 00947、③ 獨立「相關ETF」一排 沒選）。
資料：fetch_ovs.py 的 EXTRA 先把 usDRAM 抓進 data/ovs.json（正式版 themes.json 沒列 → 不顯示）。
排序：放最後一張（跟 SK海力士／三星／MU 高度重疊，是族群總表、不是龍頭）。
"""
import json
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
VER = 'v1203b'
KEY, NOTE = 'usDRAM', '純記憶體 ETF・族群總表'
assert len(NOTE) <= 14

s = open('scan.html', encoding='utf-8').read()
assert s.count('v1203a') == 1, '版號不是 v1203a，先確認 scan.html 有沒有被別的修改動過'
s = s.replace('v1203a', VER)

if PROD:
    raw = open('data/themes.json', encoding='utf-8').read()
    j = json.loads(raw)
    m = next(t for t in j['themes'] if t['id'] == 'mem')
    assert 'DRAM' not in m['us'], '已套用過'
    old_us = json.dumps(m['us'], ensure_ascii=False)
    old_ov = json.dumps(m['ov'], ensure_ascii=False)
    m['us'].append('DRAM')
    m['ov'].append([KEY, NOTE])
    # 只換這兩段文字，其餘逐字不動
    for old, new in ((old_us, json.dumps(m['us'], ensure_ascii=False)), (old_ov, json.dumps(m['ov'], ensure_ascii=False))):
        hit = [x for x in (old, old.replace(', ', ',')) if raw.count(x) == 1]
        assert hit, old[:60]
        raw = raw.replace(hit[0], new if hit[0] == old else new.replace(', ', ','))
    assert json.loads(raw) == j
    open('data/themes.json', 'w', encoding='utf-8').write(raw)
    open('scan.html', 'w', encoding='utf-8').write(s)
    open('beta_scan_dram.html', 'w', encoding='utf-8').write(
        '<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=scan.html"><script>location.replace(\'scan.html\'+location.hash)</script>\n')
else:
    old = "OVB=Object.fromEntries((T.themes||[]).map(t=>[t.id,t]));"
    assert s.count(old) == 1
    s = s.replace(old, "{const m=(T.themes||[]).find(t=>t.id==='mem');if(m&&!(m.us||[]).includes('DRAM')){m.us=[...(m.us||[]),'DRAM'];m.ov=[...(m.ov||[]),['%s','%s']]}}/* beta：記憶體加 DRAM ETF */" % (KEY, NOTE) + old)
    open('beta_scan_dram.html', 'w', encoding='utf-8').write(s)
print('ok', 'prod' if PROD else 'beta')
