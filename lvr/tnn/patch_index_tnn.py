#!/usr/bin/env python3
"""高雄板 index.html（Pages 版）→ 台南板 index.html。每個取代都檢查次數，對不上就報錯。由 patch_index_tyn.py 改寫（2026-12-15）。
用法：python3 patch_index_tnn.py <高雄 index.html> <輸出> [--parts N]（資料檔數，預設 3＝data～data3）
台南地圖的市區放大圖在右下角（中西、東、南、北、安平），所以「左上角」改成「右下角」。"""
import sys, re
src, dst = sys.argv[1], sys.argv[2]
parts = int(sys.argv[sys.argv.index('--parts') + 1]) if '--parts' in sys.argv else 3
s = open(src, encoding='utf-8').read()
# 高雄版的切換鈕可能已經有「台南」連結，先拿掉，下面再把台南設成目前這頁
s, _n = re.subn(r'<a href="https://jey2204-creator\.github\.io/lvr-board/tnn/(?:beta/)?" data-prod="[^"]*" data-beta="[^"]*" title="切換到台南行情板">台南</a>', '', s)
if _n > 1:
    sys.exit('台南連結超過一個')
def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit(f'取代次數不符（預期 {n}，實際 {c}）：{old[:80]}')
    s = s.replace(old, new)
rep('content="高雄行情"', 'content="台南行情"')
rep('<title>高雄實價登錄行情板', '<title>台南實價登錄行情板')
rep('content="高雄市實價登錄行情板。', 'content="台南市實價登錄行情板。')
rep('<h1>高雄實價登錄行情板</h1>', '<h1>台南實價登錄行情板</h1>')
rep('🧪 Beta 測試版(高雄版 Beta:', '🧪 Beta 測試版(台南版 Beta:', 1 if '<div id="betaBanner"' in s else 0)
# 切換鈕：高雄變連結；台南是目前這頁，放在桃園後面
rep('<span aria-current="page">高雄</span>',
    '<a href="https://jey2204-creator.github.io/lvr-board/khh/" data-prod="https://jey2204-creator.github.io/lvr-board/khh/" data-beta="https://jey2204-creator.github.io/lvr-board/khh/beta/" title="切換到高雄行情板">高雄</a>')
s, _n = re.subn(r'(<a href="https://jey2204-creator\.github\.io/lvr-board/tyn/(?:beta/)?" data-prod="[^"]*" data-beta="[^"]*" title="切換到桃園行情板">桃園</a>)', r'\1<span aria-current="page">台南</span>', s)
if _n != 1:
    sys.exit(f'桃園連結應該剛好一個，實際 {_n}')
rep('<option value="chiayi">只匯入高雄市</option>', '<option value="chiayi">只匯入台南市</option>')
rep('頁面已內建高雄市最近五年', '頁面已內建台南市最近五年')
rep('在高雄市的預售建案。', '在台南市的預售建案。')
rep('placeholder="例如 高雄市左營區博愛二路100號"', 'placeholder="例如 台南市中西區永華路一段288號"')
rep('id="fKw" placeholder="例如 垂楊路"', 'id="fKw" placeholder="例如 永華路"')
rep('全高雄一起看時畫國道', '全台南一起看時畫國道')
rep(':"高雄市");if(f.k)', ':"台南市");if(f.k)')
rep('登記的高雄市資料', '登記的台南市資料')
rep('.replace(/^(高雄市)+/,"")', '.replace(/^(台南市)+/,"")')
rep('.replace(/^(嘉義[市縣]|雲林縣|高雄市)+/,"")', '.replace(/^(嘉義[市縣]|雲林縣|高雄市|台中市|桃園市|台南市)+/,"")')
rep('請輸入像「高雄市左營區博愛二路100號」的門牌', '請輸入像「台南市中西區永華路一段288號」的門牌')
rep('.replace(/^高雄市/,"")', '.replace(/^台南市/,"")')
rep('在高雄市的預售備查資料裡沒有建案', '在台南市的預售備查資料裡沒有建案')
rep('目前只有在高雄有建案的上市櫃公司', '目前只有在台南有建案的上市櫃公司')
rep('或沒有在高雄推案。', '或沒有在台南推案。')
rep('"高雄市":17};', '"高雄市":17,"台中市":8,"桃園市":6,"台南市":15};')
rep('左上角是市區放大圖，點哪一邊都可以。', '右下角是市區放大圖，點哪一邊都可以。')
rep('d:"臺南市"', 'd:"台南市"')  # 匯入檔案時縣市名和 r.c 一致（台中版同樣處理 b）
rep('m&&scope==="chiayi"&&code!=="e"', 'm&&scope==="chiayi"&&code!=="d"')
if parts >= 4:
    rep('<script src="data3.js"></script>\n', '<script src="data3.js"></script>\n' + ''.join(f'<script src="data{i}.js"></script>\n' for i in range(4, parts + 1)))
elif parts == 2:
    rep('<script src="data3.js"></script>\n', '')
rep('取樣約 1.35 萬個點推算的(市中心每 150 到 200 公尺、近郊 300 公尺、其他各區 450 公尺、山區 700 到 1,500 公尺一點)',
    '取樣約 5.6 萬個點推算的(中西、東、南、北、安平、永康每 100 公尺,安南、仁德、歸仁、新市、善化、安定、新化、新營 150 公尺,佳里、麻豆等 11 區 200 公尺,沿海與山區 300 公尺,楠西、南化 500 公尺一點)')
left = [w for w in ('高雄市左營', '博愛二路', '只匯入高雄', '左上角是市區放大圖') if w in s]
if left:
    sys.exit('還有高雄字樣：' + ','.join(left))
open(dst, 'w', encoding='utf-8').write(s)
print('ok', len(s))
