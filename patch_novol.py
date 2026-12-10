#!/usr/bin/env python3
"""2026-12-10 掃描頁：沒有成交量的置頂卡（費半、匯率；Naver 沒補到時的 KOSPI）在量的位置寫「指數無量」，KOSPI 改用 Naver 的量。
世杰 09:44 貼掃描頁截圖問「費半、韓股沒有成交量，正常嗎？建議怎麼做」→ Claude 說明 Yahoo 本來就不給這兩個指數的量，
提 ① 維持現狀／② 寫「指數無量」（推薦）／③ 用別的來源補量；09:46 選「② ＋ KOSPI 補 Naver 量，先出 beta」。
  資料：fetch_idx.py 的 kospi_fill()（Naver 日K 補 KOSPI 的量與 Yahoo 缺的日子；日韓月K 也帶量）→ idx.json 的 as.KS11。
  頁面：
    - 置頂卡整段 K 線（不算盤中那根）都沒有量 → r.nov＝'指數無量'（匯率卡＝'匯率無量'）
      小卡第二行「量—」改「無量」；小卡 K 線左下角（量柱的位置）寫「指數無量」；放大卡量區標題改「指數無量」、右邊不寫刻度；
      放大卡資訊列「量 指數無量 (資料來源沒有提供，不是漏抓)」。
    - KOSPI 盤中那根：Worker 的 Yahoo 報價沒有可靠的量 → 不用（顯示「量—」，收盤後排程跑完才有今天的量）。
用法：python3 patch_novol.py       → beta_scan_nv.html
      python3 patch_novol.py prod  → scan.html
只能對 v1207f 的 scan.html 跑一次；頁尾版本換成 v1210a。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'

edits = [
    # build()：KOSPI 盤中那根不用 Yahoo 的量；整段沒有量 → r.nov
    ("r.vol=null;r.amt=IXN[c][4]", "if(c==='KS11'&&L.live)L.v=0;r.vol=null;r.amt=IXN[c][4]", 1),
    ("r.vr=av&&L.v?L.v/av:null;",
     "r.nov=r.us&&!B.some(x=>x.v>0&&!x.live)?(IXFX.includes(c)?'匯率無量':'指數無量'):'';if(r.nov)L.v=0;r.vr=av&&L.v?L.v/av:null;", 1),
    # 小卡第二行
    ("${r.us?'量'+(r.vr==null?'—':r.vr.toFixed(1)+'×'):VQP",
     "${r.us?(r.nov?'無量':'量'+(r.vr==null?'—':r.vr.toFixed(1)+'×')):VQP", 1),
    # K 線：小卡量柱位置、放大卡量區
    ("function drawK(cv,r,NN,opt){", "function drawK(cv,r,NN,opt){const NOV=r.nov||'';", 1),
    ("g.fillRect(X(j)-bw/2,b0-hh,bw,hh)});g.restore()}",
     "g.fillRect(X(j)-bw/2,b0-hh,bw,hh)});g.restore()}\n"
     "  if(mini&&NOV){g.save();g.font='9px '+css('--f-body');const tw=g.measureText(NOV).width;g.fillStyle=css('--card')||'#fff';g.globalAlpha=.85;g.fillRect(1,top+priceH-12,tw+6,11);g.globalAlpha=1;g.fillStyle=mu;g.textAlign='left';g.textBaseline='bottom';g.fillText(NOV,4,top+priceH-1.5);g.restore()}   // 2026-12-10：沒有量的指數",
     1),
    ("g.fillText(ov?'量(股)':'量(張)',padL+2,yCur+gap);", "g.fillText(NOV||(ov?'量(股)':'量(張)'),padL+2,yCur+gap);", 1),
    ("g.fillText(ov?ovVol(vmax):r.mk&&vmax>=1e4?shNum(vmax):fmt(vmax),W-padR+4,yCur+gap+6)",
     "g.fillText(NOV?'':ov?ovVol(vmax):r.mk&&vmax>=1e4?shNum(vmax):fmt(vmax),W-padR+4,yCur+gap+6)", 1),
    # 放大卡資訊列
    ("r.ix&&!last.v?'—'",
     "r.ix&&!last.v?(r.nov?r.nov+'</b><small style=\"color:var(--muted)\"> (資料來源沒有提供，不是漏抓)</small><b>':'—')", 1),
]

if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_nv.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1207f', 'v1210a', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
