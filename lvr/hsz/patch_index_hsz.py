#!/usr/bin/env python3
"""嘉義・雲林版 index.html → 竹竹苗版(新竹市、新竹縣、苗栗縣)。2026-12-16。
用法：python3 patch_index_hsz.py <嘉義・雲林 index.html> <輸出> [--parts N]
Beta 用嘉義・雲林 Beta(beta/index.html)當來源、正式版用嘉義・雲林正式版(index.html)。之後嘉義・雲林板有新功能，重跑一次就帶過來。
新竹市和嘉義市一樣官方資料沒有分區(東區、北區、香山區由 build_hsz.js 依地段判定)，所以程式裡「嘉義市」的特殊處理整組換成「新竹市」；
只有經國新城(嘉義市的社區門牌對照)保留原樣、在這個板不會觸發。"""
import re, sys
args = sys.argv[1:]
parts = 3
if '--parts' in args:
    i = args.index('--parts'); parts = int(args[i + 1]); del args[i:i + 2]
s = open(args[0], encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (a[:60], c, n)
    s = s.replace(a, b)
def rsub(pat, b, n=1):
    global s
    s, c = re.subn(pat, b, s, flags=re.S)
    assert c == n, (pat[:60], c, n)
beta = '<div class="banner" id="betaBanner"' in s
P = 'https://jey2204-creator.github.io/lvr-board/'
STOCK = '4907'      # 股號範例(有在竹竹苗推案的上市櫃公司)
ADDR = '新竹市東區關新路29號'  # 門牌範例
# ---- 經國新城(嘉義市專屬)：先藏起來，最後原樣放回，這個板不會觸發 ----
KEEP = ['r.k==="a"&&r.c==="嘉義市"&&r.type==="住宅大樓"', 'zone=(E.place.c==="嘉義市"&&A.num!=null']
for i, k in enumerate(KEEP):
    rep(k, k.replace('嘉義市', '\x00JG%d\x00' % i))
rep('i:"嘉義市",j:"新竹縣"', 'i:"\x00CI\x00",j:"新竹縣"')   # 匯入用的全台縣市代碼表
rep('p:"雲林縣",q:"嘉義縣"', 'p:"\x00YL\x00",q:"\x00CC\x00"')
# ---- 標題、說明文字 ----
rep('content="嘉雲行情"', 'content="竹竹苗行情"')
rsub(r'<title>嘉義・雲林實價登錄行情板(\(Beta\))?</title>', lambda m: '<title>竹竹苗實價登錄行情板' + (m.group(1) or '') + '</title>')
rep('content="嘉義市、嘉義縣與雲林縣實價登錄行情板。', 'content="新竹市、新竹縣與苗栗縣(竹竹苗)實價登錄行情板。')
rep('<h1>嘉義・雲林實價登錄行情板</h1>', '<h1>竹竹苗實價登錄行情板</h1>')
if beta:
    rsub(r'(<div class="banner" id="betaBanner"[^>]*>)[^<]*(</div>)', r'\1🧪 Beta 測試版(竹竹苗版 Beta):新功能先在這裡試用，確認沒問題才會更新到正式版。\2')
rep('<option value="chiayi">只匯入嘉義縣市、雲林縣</option>', '<option value="chiayi">只匯入新竹縣市、苗栗縣</option>')
rep('code!=="i"&&code!=="q"&&code!=="p"', 'code!=="o"&&code!=="j"&&code!=="k"')
rep('頁面已內建嘉義縣市、雲林縣最近五年(20 季)資料', '頁面已內建新竹縣市、苗栗縣最近五年(20 季)資料')
rep('在嘉義縣市、雲林縣的預售建案', '在新竹縣市、苗栗縣的預售建案')
rep('placeholder="例如 5531"', 'placeholder="例如 %s"' % STOCK)
rep('在嘉義縣市、雲林縣的預售備查資料裡沒有建案', '在新竹縣市、苗栗縣的預售備查資料裡沒有建案')
rep('目前只有在雲嘉有建案的上市櫃公司(下方按鈕);其他建商多用子公司推案，或沒有在雲嘉推案。', '目前只有在竹竹苗有建案的上市櫃公司(下方按鈕);其他建商多用子公司推案，或沒有在竹竹苗推案。')
rep('placeholder="例如 嘉義市西區健康三路327號"', 'placeholder="例如 %s"' % ADDR)
rep('請輸入像「嘉義市西區健康三路327號」的門牌', '請輸入像「%s」的門牌' % ADDR)
rep('登記的嘉義縣市、雲林縣資料', '登記的新竹縣市、苗栗縣資料')
rep('嘉義市的東區、西區是依每筆交易的土地地段，對照國土測繪中心的行政區界判定;少數位在兩區交界地段的案件列為「未分區」。',
    '新竹市的東區、北區、香山區是依每筆交易的土地地段，對照國土測繪中心的行政區界判定(官方資料沒有分區);少數位在交界地段的案件列為「未分區」。')
rsub(r'\n    <li>經國新城\(嘉義市西區\)已內建門牌對照.*?</li>', '')
rep('開放資料沒有社區名，經國新城另標分區。', '開放資料沒有社區名。')
rep('取樣約 1.3 萬個點推算的(嘉義市每 200 公尺、一般鄉鎮 450 公尺、山區 700 到 1,500 公尺一點)',
    '取樣約 2.5 萬個點推算的(新竹市與竹北每 150 公尺、主要市鎮 200 到 300 公尺、一般鄉鎮 450 公尺、山區 700 到 1,500 公尺一點)')
rep('資料少於 5 筆的區不上色;嘉義市「未分區」的成交不在圖上。', '資料少於 5 筆的區不上色;新竹市「未分區」的成交不在圖上。')
rep('不用同區(嘉義市只分東西區，太粗)', '不用同區(市區的分區太粗)')
rep('選了鄉鎮加縣道;嘉義市加次要幹道與街名。', '選了鄉鎮加縣道;新竹市加次要幹道與街名。')
# ---- 範例資料(沒有內建資料時才會用到) ----
rsub(r'var places=\[\["嘉義市","東區",31\].*?\]\];', 'var places=[["新竹市","東區",48],["新竹市","北區",38],["新竹縣","竹北市",52],["新竹縣","竹東鎮",30],["新竹縣","湖口鄉",28],["苗栗縣","頭份市",27],["苗栗縣","竹南鎮",28]];')
# ---- 門牌、行政區的字首 ----
rep('replace(/^(嘉義[市縣]|雲林縣)+/,"")', 'replace(/^(新竹[市縣]|苗栗縣)+/,"")')
rep('replace(/^(嘉義[市縣]|雲林縣|高雄市)+/,"")', 'replace(/^(新竹[市縣]|苗栗縣)+/,"")', 2)
rep('replace(/^(嘉義[市縣]|雲林縣)/,"")', 'replace(/^(新竹[市縣]|苗栗縣)/,"")')
rep('replace(/^(東區|西區)/,"")', 'replace(/^(東區|北區|香山區)/,"")', 2)
# ---- 591 的縣市代碼、在售建案的縣市順序 ----
rep('var ON591={"嘉義市":12,"嘉義縣":13,"雲林縣":14,"高雄市":17};', 'var ON591={"新竹市":4,"新竹縣":5,"苗栗縣":7};')
rep('var o=["嘉義市","嘉義縣"];', 'var o=["新竹市","新竹縣"];')
# ---- 其餘程式裡的「嘉義市」(沒有分區的市)一律換成新竹市 ----
n = s.count('"嘉義市"')
s = s.replace('"嘉義市"', '"新竹市"')
# ---- 資料分成 N 個檔 ----
rep('<script src="data.js"></script>', '<script src="data.js"></script>' + ''.join('\n<script src="data%d.js"></script>' % i for i in range(2, parts + 1)))
# ---- 切換鈕：嘉義・雲林變成連結，竹竹苗放在新北右邊、標成目前這一頁 ----
rep('<span aria-current="page">嘉義・雲林</span>', '<a href="%s" data-prod="%s" data-beta="%sbeta/" title="切換到嘉義・雲林行情板">嘉義・雲林</a>' % (P + ('beta/' if beta else ''), P, P))
rsub(r'(title="切換到新北行情板">新北</a>)(<a href="[^"]*hsz/[^>]*>竹竹苗</a>)?', r'\1<span aria-current="page">竹竹苗</span>')
# ---- 放回保留的字 ----
for i, k in enumerate(KEEP):
    s = s.replace('\x00JG%d\x00' % i, '嘉義市')
s = s.replace('\x00CI\x00', '嘉義市').replace('\x00YL\x00', '雲林縣').replace('\x00CC\x00', '嘉義縣')
assert '\x00' not in s
left = [(m.start(), s[max(0, m.start() - 30):m.end() + 30].replace('\n', ' ')) for m in re.finditer('嘉義|雲林|雲嘉', s)]
open(args[1], 'w', encoding='utf-8').write(s)
print('ok', len(s), 'beta' if beta else 'prod', '「嘉義市」換了', n, '處;剩下的嘉義/雲林:', len(left))
for p, t in left:
    print('  ', p, t)
