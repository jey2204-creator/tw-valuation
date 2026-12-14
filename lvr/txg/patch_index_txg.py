#!/usr/bin/env python3
"""高雄板 index.html（Pages 版）→ 台中板 index.html。每個取代都檢查次數，對不上就報錯。
用法：python3 patch_index_txg.py <高雄 index.html> <輸出> [--beta]
2026-12-14：多載入 data4.js；第 2 階段起保留 secs／roads／builders／pjland 的 script。"""
import sys
src, dst = sys.argv[1], sys.argv[2]
beta = '--beta' in sys.argv
s = open(src, encoding='utf-8').read()
import re
# 高雄版的切換鈕已經有「台中」連結（2026-12-14 起），先拿掉，下面再把台中設成目前這頁
s, _n = re.subn(r'<a href="https://jey2204-creator\.github\.io/lvr-board/txg/(?:beta/)?" data-prod="[^"]*" data-beta="[^"]*" title="切換到台中行情板">台中</a>', '', s)
if _n > 1:
    sys.exit('台中連結超過一個')
def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit(f'取代次數不符（預期 {n}，實際 {c}）：{old[:80]}')
    s = s.replace(old, new)
rep('content="高雄行情"', 'content="台中行情"')
rep('<title>高雄實價登錄行情板', '<title>台中實價登錄行情板')
rep('content="高雄市實價登錄行情板。', 'content="台中市實價登錄行情板。')
rep('<h1>高雄實價登錄行情板</h1>', '<h1>台中實價登錄行情板</h1>')
rep('🧪 Beta 測試版(高雄版 Beta:', '🧪 Beta 測試版(台中版 Beta:', 1 if '<div id="betaBanner"' in s else 0)
# 切換鈕：高雄變連結，台中是目前這頁
rep('<span aria-current="page">高雄</span>',
    '<a href="https://jey2204-creator.github.io/lvr-board/khh/" data-prod="https://jey2204-creator.github.io/lvr-board/khh/" data-beta="https://jey2204-creator.github.io/lvr-board/khh/beta/" title="切換到高雄行情板">高雄</a><span aria-current="page">台中</span>')
rep('<option value="chiayi">只匯入高雄市</option>', '<option value="chiayi">只匯入台中市</option>')
rep('頁面已內建高雄市最近五年', '頁面已內建台中市最近五年')
rep('在高雄市的預售建案。', '在台中市的預售建案。')
rep('placeholder="例如 高雄市左營區博愛二路100號"', 'placeholder="例如 台中市西屯區青海南街199號"')
rep('全高雄一起看時畫國道', '全台中一起看時畫國道')
rep('b:"臺中市"', 'b:"台中市"')
rep(':"高雄市");if(f.k)', ':"台中市");if(f.k)')
rep('登記的高雄市資料', '登記的台中市資料')
rep('.replace(/^(高雄市)+/,"")', '.replace(/^(台中市)+/,"")')
rep('.replace(/^(嘉義[市縣]|雲林縣|高雄市)+/,"")', '.replace(/^(嘉義[市縣]|雲林縣|高雄市|台中市)+/,"")')
rep('請輸入像「高雄市左營區博愛二路100號」的門牌', '請輸入像「台中市西屯區青海南街199號」的門牌')
rep('.replace(/^高雄市/,"")', '.replace(/^台中市/,"")')
rep('在高雄市的預售備查資料裡沒有建案', '在台中市的預售備查資料裡沒有建案')
rep('目前只有在高雄有建案的上市櫃公司', '目前只有在台中有建案的上市櫃公司')
rep('或沒有在高雄推案。', '或沒有在台中推案。')
rep('"高雄市":17};', '"高雄市":17,"台中市":8};')
rep('左上角是市區放大圖', '右下角是市區放大圖')
rep('m&&scope==="chiayi"&&code!=="e"', 'm&&scope==="chiayi"&&code!=="b"')
rep('<script src="data3.js"></script>\n', '<script src="data3.js"></script>\n<script src="data4.js"></script>\n')
# 第 2 階段（2026-12-14）：secs／roads／builders／pjland 都有了，script 保留。
rep('取樣約 1.35 萬個點推算的(市中心每 150 到 200 公尺、近郊 300 公尺、其他各區 450 公尺、山區 700 到 1,500 公尺一點)',
    '取樣約 5 萬個點推算的(市區每 100 公尺、近郊 150 到 200 公尺、山城 300 公尺、和平區 1,500 公尺一點)')
left = [w for w in ('高雄市左營', '博愛二路', '只匯入高雄') if w in s]
if left:
    sys.exit('還有高雄字樣：' + ','.join(left))
open(dst, 'w', encoding='utf-8').write(s)
print('ok', len(s))
