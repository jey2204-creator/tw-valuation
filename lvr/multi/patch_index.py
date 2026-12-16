#!/usr/bin/env python3
"""嘉義・雲林版 index.html → 其他多縣市合一板(彰投等)。通用版，2026-12-16。
用法：python3 patch_index.py <板代號> <嘉義・雲林 index.html> <輸出>
Beta 用嘉義・雲林 Beta(beta/index.html)當來源、正式版用嘉義・雲林正式版(index.html)。板的設定讀同資料夾的 boards.json。
適用「每個縣市的官方資料都有鄉鎮市區」的板：程式裡對「嘉義市」(沒有分區的市)的特殊處理原樣保留，在這些板不會觸發。竹竹苗(有新竹市)用 lvr/hsz/patch_index_hsz.py。"""
import json, os, re, sys
bid, src, out = sys.argv[1:4]
B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boards.json'), encoding='utf-8'))[bid]
s = open(src, encoding='utf-8').read()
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
NAME, CS = B['name'], B['counties']
TXT = '、'.join(CS)                       # 彰化縣、南投縣
ALT = '|'.join(c.replace('台', '[臺台]') for c in CS)   # 彰化縣|南投縣；台東縣的門牌常寫「臺東縣」，兩種都要能去掉(2026-12-16)
assert B['addr'] and B['stock'] and B['sampleNote'], 'boards.json 的 addr、stock、sampleNote 還沒填'
# ---- 標題、說明文字 ----
rep('content="嘉雲行情"', 'content="%s"' % B['short'])
rsub(r'<title>嘉義・雲林實價登錄行情板(\(Beta\))?</title>', lambda m: '<title>' + NAME + '實價登錄行情板' + (m.group(1) or '') + '</title>')
rep('content="嘉義市、嘉義縣與雲林縣實價登錄行情板。', 'content="%s(%s)實價登錄行情板。' % (TXT, NAME))
rep('<h1>嘉義・雲林實價登錄行情板</h1>', '<h1>%s實價登錄行情板</h1>' % NAME)
if beta:
    rsub(r'(<div class="banner" id="betaBanner"[^>]*>)[^<]*(</div>)', r'\1🧪 Beta 測試版(' + NAME + r'版 Beta):新功能先在這裡試用，確認沒問題才會更新到正式版。\2')
rep('<option value="chiayi">只匯入嘉義縣市、雲林縣</option>', '<option value="chiayi">只匯入%s</option>' % TXT)
rep('code!=="i"&&code!=="q"&&code!=="p"', '&&'.join('code!=="%s"' % c.lower() for c in B['codes']))
rep('頁面已內建嘉義縣市、雲林縣最近五年(20 季)資料', '頁面已內建%s最近五年(20 季)資料' % TXT)
rep('在嘉義縣市、雲林縣的預售建案', '在%s的預售建案' % TXT)
rep('placeholder="例如 5531"', 'placeholder="例如 %s"' % B['stock'])
rep('在嘉義縣市、雲林縣的預售備查資料裡沒有建案', '在%s的預售備查資料裡沒有建案' % TXT)
rep('目前只有在雲嘉有建案的上市櫃公司(下方按鈕);其他建商多用子公司推案，或沒有在雲嘉推案。', '目前只有在%s有建案的上市櫃公司(下方按鈕);其他建商多用子公司推案，或沒有在%s推案。' % (NAME, NAME))
rep('placeholder="例如 嘉義市西區健康三路327號"', 'placeholder="例如 %s"' % B['addr'])
rep('請輸入像「嘉義市西區健康三路327號」的門牌', '請輸入像「%s」的門牌' % B['addr'])
rep('登記的嘉義縣市、雲林縣資料', '登記的%s資料' % TXT)
rep(':"三縣市")', ':"%s")' % NAME)
rsub(r'\n    <li>嘉義市的東區、西區是依每筆交易的土地地段.*?</li>', '')
rsub(r'\n    <li>經國新城\(嘉義市西區\)已內建門牌對照.*?</li>', '')
rep('開放資料沒有社區名，經國新城另標分區。', '開放資料沒有社區名。')
rep('取樣約 1.3 萬個點推算的(嘉義市每 200 公尺、一般鄉鎮 450 公尺、山區 700 到 1,500 公尺一點)', B['sampleNote'])
rep('資料少於 5 筆的區不上色;嘉義市「未分區」的成交不在圖上。', '資料少於 5 筆的區不上色。')
rep('選了鄉鎮加縣道;嘉義市加次要幹道與街名。', '選了鄉鎮市區再加縣道、次要幹道與街名。')
# ---- 道路：選了鄉鎮市區就畫到次要幹道並標街名(嘉義・雲林版只有嘉義市這樣) ----
rep('var city=sc==="嘉義市",mx=sd||city?(city?4:3):2', 'var city=!!sd,mx=city?4:2')
# ---- 範例資料(沒有內建資料時才會用到) ----
rsub(r'var places=\[\["嘉義市","東區",31\].*?\]\];', 'var places=' + json.dumps([[c, '市區', 25 + 3 * i] for i, c in enumerate(CS)], ensure_ascii=False, separators=(',', ':')) + ';')
# ---- 門牌的縣市字首 ----
rep('replace(/^(嘉義[市縣]|雲林縣)+/,"")', 'replace(/^(%s)+/,"")' % ALT)
rep('replace(/^(嘉義[市縣]|雲林縣|高雄市)+/,"")', 'replace(/^(%s)+/,"")' % ALT, 2)
rep('replace(/^(嘉義[市縣]|雲林縣)/,"")', 'replace(/^(%s)/,"")' % ALT)
# ---- 591 的縣市代碼、在售建案的縣市順序 ----
rep('var ON591={"嘉義市":12,"嘉義縣":13,"雲林縣":14,"高雄市":17};', 'var ON591=' + json.dumps(B['r591'], ensure_ascii=False, separators=(',', ':')) + ';')
rep('var o=["嘉義市","嘉義縣"];', 'var o=' + json.dumps(CS, ensure_ascii=False, separators=(',', ':')) + ';')
# ---- 資料分成 N 個檔 ----
rep('<script src="data.js"></script>', '<script src="data.js"></script>' + ''.join('\n<script src="data%d.js"></script>' % i for i in range(2, B['parts'] + 1)))
# ---- 切換鈕：嘉義・雲林變成連結，這個板放在 after 那個板的右邊、標成目前這一頁 ----
rep('<span aria-current="page">嘉義・雲林</span>', '<a href="%s" data-prod="%s" data-beta="%sbeta/" title="切換到嘉義・雲林行情板">嘉義・雲林</a>' % (P + ('beta/' if beta else ''), P, P))
rsub(r'(title="切換到%s行情板">%s</a>)(<a href="[^"]*/%s/[^>]*>%s</a>)?' % (B['after'], B['after'], B['dir'], NAME), r'\1<span aria-current="page">%s</span>' % NAME)
# ---- 放大圖(boards.json 的 inset)：選取框兩邊都畫、畫放大圖外框、地段行情圖不畫放大圖的項目 ----
INSETS = B.get('insets') or ([B['inset']] if B.get('inset') else [])
if INSETS:
    rep("if(on)top=\"<path d='\"+t.p", "if(on)top+=\"<path d='\"+t.p")
    rep('+s+top+lab+"</svg>"+lg;', '+s+top+lab+(T.deco||"")+"</svg>"+lg;')
    if any(i.get('only') for i in INSETS):
        rep('點任一區看數字並篩選。資料少於 5 筆的區不上色。', '點任一區看數字並篩選。資料少於 5 筆的區不上色。' + '、'.join(i.get('title', i['county']) for i in INSETS) + '畫在左邊的框裡。')
    else:
        rep('點任一區看數字並篩選。資料少於 5 筆的區不上色。', '點任一區看數字並篩選。資料少於 5 筆的區不上色。' + INSETS[0].get('title', INSETS[0]['county']) + '在左上角，點哪一邊都可以。')
    i = s.index('function renderSec(){'); j = s.index('\nfunction ', i + 10); body = s[i:j]
    assert body.count('T.list.forEach(') == 2
    body = body.replace('T.list.forEach(', 'TL.forEach(')
    a2 = 'var sc=$("fCounty").value,sd=$("fDist").value,b=[1e9,1e9,-1e9,-1e9],hit=0;'
    assert body.count(a2) == 1
    body = body.replace(a2, 'var TL=T.list.filter(function(t){return t.z!==1;});\n  ' + a2)  # z:1＝放大版(主圖上也有)；z:2＝只畫在放大框的離島，地段行情圖要用
    s = s[:i] + body + s[j:]
# ---- 舊資料 hist.js(2026-12-16 嘉義・雲林加，101 年起的成屋成交，只有嘉義・雲林有這個檔)：其他板關掉，不去載入不存在的檔 ----
if 'XKAH=1,' in s:
    rep('XKAH=1,', 'XKAH=0,')
left = len(re.findall('嘉義縣市|雲林縣的|雲嘉|三縣市"', s))
open(out, 'w', encoding='utf-8').write(s)
print('ok', bid, len(s), 'beta' if beta else 'prod', '該換沒換的字樣:', left, '(應為 0);程式裡保留的「嘉義市」', s.count('"嘉義市"'), '處')
