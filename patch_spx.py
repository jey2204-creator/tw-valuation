#!/usr/bin/env python3
"""2026-12-01 美股站新增「🗽 標普前 100」指數主題（us/data/spx.json），跟道瓊 30 同款，排在道瓊後面
（那斯達克 100 → 費半 → 道瓊 30 → 標普前 100 → 波克夏 13F → 低軌衛星…）。權重＝占整個標普 500 的 %（手動，每季更新）。
34 檔不在任何主題的由 fetch_us.py 補進 index_x.json。index.html 與 scan.html 都改。
用法：python3 patch_spx.py → us/index_test_spx.html、us/scan_test_spx.html；python3 patch_spx.py prod → 改 us/index.html、us/scan.html
"""
import sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'


def patch(path, reps):
    s = open(path, encoding='utf-8').read()
    for old, new in reps:
        assert s.count(old) == 1, (path, s.count(old), old[:70])
        s = s.replace(old, new)
    return s


ROLE = ("'BRK-B':'控股（保險＋鐵路＋能源）',LLY:'製藥（減重藥）',XOM:'石油',MA:'支付網路',ABBV:'製藥',GE:'航太引擎',PM:'菸草（無煙）',"
        "TMO:'生技儀器',VZ:'電信',C:'銀行',ABT:'醫材／診斷',WELL:'醫療不動產 REIT',NEE:'電力（再生能源）',UNP:'鐵路',BLK:'資產管理',"
        "DE:'農機',COP:'石油',PFE:'製藥',SCHW:'券商',DHR:'生技設備',TJX:'折扣零售',T:'電信',PGR:'車險',UBER:'叫車外送',MDT:'醫材',"
        "SPGI:'信評／指數',MO:'菸草',LOW:'居家修繕零售',MCK:'藥品通路',BMY:'製藥',SYK:'醫材（骨科）',PLD:'物流倉儲 REIT',CME:'期貨交易所',PH:'工業零組件',\n  ")

idx = patch('us/index.html', [
    ("let SOX={w:{}},NDX={w:{}},DJI={w:{}},BRK={w:{}},IXC=SOX;",
     "let SOX={w:{}},NDX={w:{}},DJI={w:{}},BRK={w:{}},SPX={w:{}},IXC=SOX;"),
    ("  IXC=t.id==='ndx'?NDX:t.id==='dji'?DJI:t.id==='brk'?BRK:SOX;",
     "  IXC=t.id==='ndx'?NDX:t.id==='dji'?DJI:t.id==='brk'?BRK:t.id==='spx'?SPX:SOX;"),
    ("  g.unshift(...ixTheme(DJI,'dji','🏭 道瓊 30',{uso:true}));",
     "  g.unshift(...ixTheme(SPX,'spx','🗽 標普前 100',{uso:true}));\n  g.unshift(...ixTheme(DJI,'dji','🏭 道瓊 30',{uso:true}));"),
    ("那斯達克 100 → 費半 → 道瓊 30 → 波克夏 13F → 低軌衛星…", "那斯達克 100 → 費半 → 道瓊 30 → 標普前 100 → 波克夏 13F → 低軌衛星…"),
    ("...ixTheme(DJI,'dji','🏭 道瓊 30',{}),...brkTheme({}));", "...ixTheme(DJI,'dji','🏭 道瓊 30',{}),...ixTheme(SPX,'spx','🗽 標普前 100',{}),...brkTheme({}));"),
    ("const DEF_ORDER=['ndx','sox','dji','brk',", "const DEF_ORDER=['ndx','sox','dji','spx','brk',"),
    ("t.id==='dji'?'⚠️ 道瓊是股價加權",
     "t.id==='spx'?`⚠️ 前 100 檔占整個標普 500 約 ${fmt(SPX.tot||0,0)}%，橫跨科技、金融、醫療、能源、消費，上面的本益比／PEG 中位數只當參考；這頁看的是權重股誰在帶、上漲家數夠不夠廣，估值請回各產業主題看。`:t.id==='dji'?'⚠️ 道瓊是股價加權"),
    ("${t.idx?t.id==='brk'?",
     "${t.idx?t.id==='spx'?`權重＝占整個標普 500 的 %（${esc(SPX.lbl||'')}，手動、每季更新一次；前 100 合計約 ${fmt(SPX.tot||0,1)}%）。依權重排前 100，GOOGL／GOOG 兩種股票都算；這不是官方「S&P 100」指數（OEX）。BRK-B 的 EPS 是 A 股口徑，本益比失真。`:t.id==='brk'?"),
    ("  try{const r=await fetch('data/brk.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)BRK=j}}catch(e){}",
     "  try{const r=await fetch('data/brk.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)BRK=j}}catch(e){}\n"
     "  try{const r=await fetch('data/spx.json?t='+Date.now());if(r.ok){const j=await r.json();if(j&&j.w)SPX=j}}catch(e){}"),
    ("const ROLE={", "const ROLE={" + ROLE),
])
scan = patch('us/scan.html', [
    ("g.unshift(...ix(IX.brk,'brk','🧓 波克夏 13F'));g.unshift(...ix(IX.dji,'dji','🏭 道瓊 30'));",
     "g.unshift(...ix(IX.brk,'brk','🧓 波克夏 13F'));g.unshift(...ix(IX.spx,'spx','🗽 標普前 100'));g.unshift(...ix(IX.dji,'dji','🏭 道瓊 30'));"),
    ("const [sc,tw,sox,ndx,dji,brk,hist]=await Promise.all([J('data/scan.json'),J('../data/themes.json'),J('data/sox.json'),J('data/ndx.json'),J('data/dji.json'),J('data/brk.json'),",
     "const [sc,tw,sox,ndx,dji,brk,spx,hist]=await Promise.all([J('data/scan.json'),J('../data/themes.json'),J('data/sox.json'),J('data/ndx.json'),J('data/dji.json'),J('data/brk.json'),J('data/spx.json'),"),
    ("THEMES=themesBuild(TWT,{sox,ndx,dji,brk});", "THEMES=themesBuild(TWT,{sox,ndx,dji,brk,spx});"),
])
if prod:
    open('us/index.html', 'w', encoding='utf-8').write(idx)
    open('us/scan.html', 'w', encoding='utf-8').write(scan)
    print('prod ok'); sys.exit()
idx = idx.replace('<title>', '<title>[測試] ', 1)
scan = scan.replace('<title>', '<title>[測試] ', 1)
# 測試頁互連：主題頁「📊 K線」連到測試掃描頁、掃描頁「‹ 掃描」回測試主題頁
idx = idx.replace("scan.html#", "scan_test_spx.html#")
scan = scan.replace("const IDXP='index.html';", "const IDXP='index_test_spx.html';")
open('us/index_test_spx.html', 'w', encoding='utf-8').write(idx)
open('us/scan_test_spx.html', 'w', encoding='utf-8').write(scan)
print('test ok', idx.count('scan_test_spx.html#'), scan.count('index_test_spx.html'))
