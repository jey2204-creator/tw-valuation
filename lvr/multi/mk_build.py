#!/usr/bin/env python3
"""多縣市板的資料建置腳本產生器(2026-12-16)：由新北版 build_ntp.js 產生 build_<板代號>.js。
用法：python3 mk_build.py <build_ntp.js> <板代號> <輸出 build_xxx.js> [鄉鎮市區數]
縣市、代碼、檔數(parts)、發布前門檻(lim、total)讀 boards.json；lim 還沒填時先用很寬的暫時門檻(只給試跑用，輸出檔名請加 _tmp)。
適用「每個縣市的官方資料都有鄉鎮市區」的板；有不分區的市(新竹市、嘉義市)要用各自的腳本。"""
import json, os, sys
B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boards.json'), encoding='utf-8'))[sys.argv[2]]
s = open(sys.argv[1], encoding='utf-8').read()
ntown = int(sys.argv[4]) if len(sys.argv) > 4 else 0
def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (a[:70], c, n)
    s = s.replace(a, b)
cs, codes = B['counties'], B['codes']
rep(s[:s.index('"use strict";')], '/* ' + B['name'] + '(' + '、'.join(cs) + ')實價登錄行情板 資料建置腳本。由 lvr/multi/mk_build.py 從新北版 build_ntp.js(2026-12-16)產生：解析規則、特殊交易關鍵字、data.js 格式都相同；\n'
    '   差別：縣市(官方代碼 ' + '、'.join(a + ' ' + b for a, b in zip(codes, cs)) + ')、發布前檢查門檻、輸出檔數(NPART)。\n'
    '   用法：node build_' + B['dir'] + '.js <main.json> <land.json> <輸出 data.js>\n'
    '   輸出固定拆成 NPART 個檔：data.js(字典＋第一段)、data2.js…(放在同一個資料夾)。全部都要發布。 */\n')
rep('var NPART=5;', 'var NPART=%d;' % B['parts'])
rep(".replace(/[臺台]北縣/g,'新北市')", ".replace(/巿/g,'市').replace(/臺(?=[北中南東][縣市])/g,'台')")  # 2026-12-17 花東加：台東的門牌多寫「臺東縣臺東市」，統一成「台」，頁面才去得掉縣市與鄉鎮、讀得出路名  # 2026-12-16 屏東加：官方門牌常把「市」打成「巿」(屏東市約 88%)，統一成「市」才查得到
rep("var C={F:'新北市'},CNAMES=['新北市']", "var C={" + ','.join("%s:'%s'" % (a, b) for a, b in zip(codes, cs)) + "},CNAMES=[" + ','.join("'%s'" % c for c in cs) + "]")
rep("_([F])_lvr_land_([AB])", "_([" + ''.join(codes) + "])_lvr_land_([AB])")
lim = B.get('lim') or {c: {'min': 1, 'lastMin': 1, 'med': [1, 300], 'recentMin': 1} for c in cs}
tot = B.get('total') or [1, 9e9]
rep("var LIM={'新北市':{min:9000,lastMin:9000,med:[25,90],recentMin:18000}},TOTAL=[250000,800000];", "var LIM=" + json.dumps(lim, ensure_ascii=False, separators=(',', ':')) + ",TOTAL=" + json.dumps(tot) + ";")
rep("var dists={};rows.forEach(function(r){dists[r.d]=(dists[r.d]||0)+1;});", "var dists={};rows.forEach(function(r){var k=r.c+r.d;dists[k]=(dists[k]||0)+1;});")
lo, hi = (ntown - 2, ntown + len(cs)) if ntown else (1, 999)
rep("if(summary.districts<29||summary.districts>30)problems.push('行政區數 '+summary.districts+' 不合理（新北市應為 29 區）');",
    "if(summary.districts<%d||summary.districts>%d)problems.push('鄉鎮市區數 '+summary.districts+' 不合理(應該約 %d 個，另有各縣市的未分區)');" % (lo, hi, ntown))
if B.get('minCancels') is not None:  # 小縣市板的解約筆數下限(預設 20)
    rep("if(cancels.length<20)problems.push('解約紀錄只有 '+cancels.length+' 筆，少於 20", "if(cancels.length<%d)problems.push('解約紀錄只有 '+cancels.length+' 筆，少於 %d" % (B['minCancels'], B['minCancels']))
assert s.count('新北') == 1, [l[:100] for l in s.split('\n') if '新北' in l]
open(sys.argv[3], 'w', encoding='utf-8').write(s)
print('ok', len(s), 'lim', 'config' if B.get('lim') else 'TEMP')
