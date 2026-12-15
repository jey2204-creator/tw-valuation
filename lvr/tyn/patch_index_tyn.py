#!/usr/bin/env python3
"""高雄板 index.html（Pages 版）→ 桃園板 index.html。每個取代都檢查次數，對不上就報錯。由 patch_index_txg.py 改寫（2026-12-15）。
用法：python3 patch_index_tyn.py <高雄 index.html> <輸出> [--parts N]（資料檔數，預設 3＝data～data3；4 會多載入 data4.js）
桃園地圖沒有市區放大圖（各區都夠大），所以把「左上角是市區放大圖，點哪一邊都可以。」整句拿掉。"""
import sys, re
src, dst = sys.argv[1], sys.argv[2]
parts = int(sys.argv[sys.argv.index('--parts') + 1]) if '--parts' in sys.argv else 3
s = open(src, encoding='utf-8').read()
# 高雄版的切換鈕可能已經有「桃園」連結，先拿掉，下面再把桃園設成目前這頁
s, _n = re.subn(r'<a href="https://jey2204-creator\.github\.io/lvr-board/tyn/(?:beta/)?" data-prod="[^"]*" data-beta="[^"]*" title="切換到桃園行情板">桃園</a>', '', s)
if _n > 1:
    sys.exit('桃園連結超過一個')
def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit(f'取代次數不符（預期 {n}，實際 {c}）：{old[:80]}')
    s = s.replace(old, new)
rep('content="高雄行情"', 'content="桃園行情"')
rep('<title>高雄實價登錄行情板', '<title>桃園實價登錄行情板')
rep('content="高雄市實價登錄行情板。', 'content="桃園市實價登錄行情板。')
rep('<h1>高雄實價登錄行情板</h1>', '<h1>桃園實價登錄行情板</h1>')
rep('🧪 Beta 測試版(高雄版 Beta:', '🧪 Beta 測試版(桃園版 Beta:', 1 if '<div id="betaBanner"' in s else 0)
# 切換鈕：高雄變連結；桃園是目前這頁，放在台中後面
rep('<span aria-current="page">高雄</span>',
    '<a href="https://jey2204-creator.github.io/lvr-board/khh/" data-prod="https://jey2204-creator.github.io/lvr-board/khh/" data-beta="https://jey2204-creator.github.io/lvr-board/khh/beta/" title="切換到高雄行情板">高雄</a>')
s, _n = re.subn(r'(<a href="https://jey2204-creator\.github\.io/lvr-board/txg/(?:beta/)?" data-prod="[^"]*" data-beta="[^"]*" title="切換到台中行情板">台中</a>)', r'\1<span aria-current="page">桃園</span>', s)
if _n != 1:
    sys.exit(f'台中連結應該剛好一個，實際 {_n}')
rep('<option value="chiayi">只匯入高雄市</option>', '<option value="chiayi">只匯入桃園市</option>')
rep('頁面已內建高雄市最近五年', '頁面已內建桃園市最近五年')
rep('在高雄市的預售建案。', '在桃園市的預售建案。')
rep('placeholder="例如 高雄市左營區博愛二路100號"', 'placeholder="例如 桃園市中壢區高鐵站前東路一段91號"')
rep('id="fKw" placeholder="例如 垂楊路"', 'id="fKw" placeholder="例如 高鐵南路"')
rep('全高雄一起看時畫國道', '全桃園一起看時畫國道')
rep(':"高雄市");if(f.k)', ':"桃園市");if(f.k)')
rep('登記的高雄市資料', '登記的桃園市資料')
rep('.replace(/^(高雄市)+/,"")', '.replace(/^(桃園市)+/,"")')
rep('.replace(/^(嘉義[市縣]|雲林縣|高雄市)+/,"")', '.replace(/^(嘉義[市縣]|雲林縣|高雄市|台中市|桃園市)+/,"")')
rep('請輸入像「高雄市左營區博愛二路100號」的門牌', '請輸入像「桃園市中壢區高鐵站前東路一段91號」的門牌')
rep('.replace(/^高雄市/,"")', '.replace(/^桃園市/,"")')
rep('在高雄市的預售備查資料裡沒有建案', '在桃園市的預售備查資料裡沒有建案')
rep('目前只有在高雄有建案的上市櫃公司', '目前只有在桃園有建案的上市櫃公司')
rep('或沒有在高雄推案。', '或沒有在桃園推案。')
rep('"高雄市":17};', '"高雄市":17,"台中市":8,"桃園市":6};')
rep('左上角是市區放大圖，點哪一邊都可以。', '')
rep('m&&scope==="chiayi"&&code!=="e"', 'm&&scope==="chiayi"&&code!=="h"')
if parts >= 4:
    rep('<script src="data3.js"></script>\n', '<script src="data3.js"></script>\n' + ''.join(f'<script src="data{i}.js"></script>\n' for i in range(4, parts + 1)))
elif parts == 2:
    rep('<script src="data3.js"></script>\n', '')
rep('取樣約 1.35 萬個點推算的(市中心每 150 到 200 公尺、近郊 300 公尺、其他各區 450 公尺、山區 700 到 1,500 公尺一點)',
    '取樣約 4.7 萬個點推算的(桃園、中壢、八德、平鎮每 100 公尺,蘆竹、龜山、楊梅、大園、龍潭、大溪 150 公尺,觀音、新屋 200 公尺,復興區 1,000 公尺一點)')
left = [w for w in ('高雄市左營', '博愛二路', '只匯入高雄', '放大圖') if w in s]
if left:
    sys.exit('還有高雄字樣：' + ','.join(left))
open(dst, 'w', encoding='utf-8').write(s)
print('ok', len(s))
