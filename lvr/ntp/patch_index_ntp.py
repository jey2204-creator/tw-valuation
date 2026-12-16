#!/usr/bin/env python3
"""高雄板 index.html（Pages 版）→ 新北板 index.html。每個取代都檢查次數，對不上就報錯。由 patch_index_tpe.py 改寫（2026-12-16）。
用法：python3 patch_index_ntp.py <高雄 index.html> <輸出> [--parts N]（資料檔數，預設見 PARTS）
新北地圖右下角是核心市區放大圖（板橋、三重、中和、永和、新莊、蘆洲），「左上角」改「右下角」。
切換鈕：新北放在台北右邊（河內前面）。高雄版若已有新北連結，先拿掉再把新北設成目前頁。"""
import sys, re
PARTS = 5
EX_ADDR = '新北市EX_ADDR_PLACEHOLDER'
src, dst = sys.argv[1], sys.argv[2]
parts = int(sys.argv[sys.argv.index('--parts') + 1]) if '--parts' in sys.argv else PARTS
s = open(src, encoding='utf-8').read()
s, _n = re.subn(r'<a href="https://jey2204-creator\.github\.io/lvr-board/ntp/(?:beta/)?" data-prod="[^"]*" data-beta="[^"]*" title="切換到新北行情板">新北</a>', '', s)
if _n > 1:
    sys.exit('新北連結超過一個')
def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit(f'取代次數不符(預期 {n}，實際 {c}):{old[:80]}')
    s = s.replace(old, new)
rep('content="高雄行情"', 'content="新北行情"')
rep('<title>高雄實價登錄行情板', '<title>新北實價登錄行情板')
rep('content="高雄市實價登錄行情板。', 'content="新北市實價登錄行情板。')
rep('<h1>高雄實價登錄行情板</h1>', '<h1>新北實價登錄行情板</h1>')
rep('🧪 Beta 測試版(高雄版 Beta:', '🧪 Beta 測試版(新北版 Beta:', 1 if '<div id="betaBanner"' in s else 0)
rep('<span aria-current="page">高雄</span>',
    '<a href="https://jey2204-creator.github.io/lvr-board/khh/" data-prod="https://jey2204-creator.github.io/lvr-board/khh/" data-beta="https://jey2204-creator.github.io/lvr-board/khh/beta/" title="切換到高雄行情板">高雄</a>')
s, _n = re.subn(r'(title="切換到台北行情板">台北</a>)', r'\1<span aria-current="page">新北</span>', s)
if _n != 1:
    sys.exit(f'台北連結應該剛好一個，實際 {_n}')
rep('<option value="chiayi">只匯入高雄市</option>', '<option value="chiayi">只匯入新北市</option>')
rep('頁面已內建高雄市最近五年', '頁面已內建新北市最近五年')
rep('在高雄市的預售建案。', '在新北市的預售建案。')
rep('placeholder="例如 高雄市左營區博愛二路100號"', 'placeholder="例如 ' + EX_ADDR + '"')
rep('id="fKw" placeholder="例如 垂楊路"', 'id="fKw" placeholder="例如 文化路"')
rep('全高雄一起看時畫國道', '全新北一起看時畫國道')
rep(':"高雄市");if(f.k)', ':"新北市");if(f.k)')
rep('登記的高雄市資料', '登記的新北市資料')
rep('.replace(/^(高雄市)+/,"")', '.replace(/^(新北市)+/,"")')
rep('.replace(/^(嘉義[市縣]|雲林縣|高雄市)+/,"")', '.replace(/^(嘉義[市縣]|雲林縣|高雄市|台中市|桃園市|台南市|台北市|新北市)+/,"")')
rep('請輸入像「高雄市左營區博愛二路100號」的門牌', '請輸入像「' + EX_ADDR + '」的門牌')
rep('.replace(/^高雄市/,"")', '.replace(/^新北市/,"")')
rep('在高雄市的預售備查資料裡沒有建案', '在新北市的預售備查資料裡沒有建案')
rep('目前只有在高雄有建案的上市櫃公司', '目前只有在新北有建案的上市櫃公司')
rep('或沒有在高雄推案。', '或沒有在新北推案。')
rep('"高雄市":17};', '"高雄市":17,"台中市":8,"桃園市":6,"台南市":15,"台北市":1,"新北市":3};')
rep('左上角是市區放大圖', '右下角是市區放大圖')
rep('m&&scope==="chiayi"&&code!=="e"', 'm&&scope==="chiayi"&&code!=="f"')
if parts >= 4:
    rep('<script src="data3.js"></script>\n', '<script src="data3.js"></script>\n' + ''.join(f'<script src="data{i}.js"></script>\n' for i in range(4, parts + 1)))
rep('取樣約 1.35 萬個點推算的(市中心每 150 到 200 公尺、近郊 300 公尺、其他各區 450 公尺、山區 700 到 1,500 公尺一點)',
    '取樣約 4.3 萬個點推算的(板橋、三重、中和、永和、新莊、蘆洲每 100 公尺，土城、樹林、汐止、林口等 150 公尺，新店、淡水、三峽、八里 200 公尺，山區與海岸 300 公尺，烏來 1,000 公尺一點)')
left = [w for w in ('高雄市左營', '博愛二路', '只匯入高雄', 'PLACEHOLDER') if w in s]
if left:
    sys.exit('還有高雄字樣:' + ','.join(left))
open(dst, 'w', encoding='utf-8').write(s)
print('ok', len(s))
