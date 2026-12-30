#!/usr/bin/env python3
"""全台總覽:彙總 12 個台灣行情板的「在售建案」→ onsale.js。
用法:python3 lvr/tw/build_onsale.py <lvr-board gh-pages clone> <輸出 onsale.js>
做法:用無頭瀏覽器(playwright＋chromium)開各板**正式版**的本機 index.html，呼叫頁面自己的 onIndex()，
所以數字和各板「在售建案」面板是同一套算法(含每 10 天新成交 recent.js、成屋對備查 pjres.js)。
不連網路(http 的請求全部擋掉)。檢查不過會 exit 1、不寫檔。
"""
import datetime, json, os, sys
from playwright.sync_api import sync_playwright
root, dst = os.path.abspath(sys.argv[1]), sys.argv[2]
BOARDS = [("", "嘉義・雲林"), ("khh/", "高雄"), ("tnn/", "台南"), ("txg/", "台中"), ("tyn/", "桃園"), ("tpe/", "台北"), ("ntp/", "新北"),
          ("hsz/", "竹竹苗"), ("chw/", "彰投"), ("klg/", "基宜"), ("ptg/", "屏東"), ("east/", "花東離島")]
GEO = ["基隆市", "台北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣", "台中市", "南投縣", "彰化縣", "雲林縣", "嘉義市", "嘉義縣",
       "台南市", "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "台東縣", "澎湖縣", "金門縣", "連江縣"]
JS = """()=>{var I=onIndex();return {lt:I.lt,n:DATA.length,rct:(typeof RCT!=='undefined'&&RCT)?RCT.n:0,
  rows:I.rows.map(function(x){return {c:x.c,d:x.d||'',name:x.name,sh:x.sh||'',st:x.st,hh:x.hh||0,rem:x.rem,n:x.n||0,med:x.med||0,m6:x.m6||0,n6:x.n6||0,last:x.last||0,decl:x.decl||'',ty:x.ty||''};})};}"""
err, rows, info, lts, cb = [], [], [], [], {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for d, nm in BOARDS:
        f = os.path.join(root, d, "index.html")
        if not os.path.exists(f): err.append("%s 沒有 index.html" % nm); continue
        pg = b.new_page(viewport={"width": 1280, "height": 900}); pe = []
        pg.on("pageerror", lambda e, pe=pe: pe.append(str(e)[:160]))
        pg.route("**/*", lambda r: r.abort() if r.request.url.startswith("http") else r.continue_())
        try:
            pg.goto("file://" + f, wait_until="load", timeout=240000)
            pg.wait_for_function("typeof onIndex==='function' && typeof DATA!=='undefined' && DATA.length>0", timeout=240000)
            r = pg.evaluate(JS)
        except Exception as e:  # noqa: BLE001
            err.append("%s 讀不到:%s" % (nm, str(e)[:160])); pg.close(); continue
        pg.close()
        if pe: err.append("%s 頁面有程式錯誤:%s" % (nm, pe[0]))
        if len(r["rows"]) < 20: err.append("%s 在售建案只有 %d 列" % (nm, len(r["rows"])))
        lts.append(r["lt"]); info.append([nm, d, len(r["rows"]), r["lt"], r["rct"]])
        for x in r["rows"]:
            c = x["c"].replace("臺", "台")
            if c not in GEO: err.append("%s 有不認得的縣市 %s" % (nm, c)); continue
            cb[c] = d
            pr = x["m6"] if x["n6"] >= 3 and x["m6"] else x["med"]
            dc = x["decl"]; dc = (int(dc[:-4]) + 1911) * 100 + int(dc[-4:-2]) if dc.isdigit() and len(dc) >= 6 else 0
            rows.append([GEO.index(c), x["d"], x["name"], x["sh"], x["st"], int(x["hh"]), int(x["rem"]), int(x["n"]), round(pr / 1e4, 1) if pr else 0, x["last"] // 100, dc, x["ty"]])
    b.close()
if len(info) != len(BOARDS): err.append("只讀到 %d 個板" % len(info))
if lts and (max(lts) // 100 - min(lts) // 100) > 1: err.append("各板最新成交月份差太多 %s" % sorted(set(l // 100 for l in lts)))
ok = [r for r in rows if r[6] >= 0]
tot, rem = sum(r[5] for r in ok), sum(r[6] for r in ok)
if not 1500 <= len(rows) <= 6000: err.append("建案數 %d 不合理" % len(rows))
if not (100000 <= tot <= 600000 and 0.3 <= rem / max(tot, 1) <= 0.9): err.append("總戶數 %d、剩餘 %d 不合理" % (tot, rem))
if any(r[6] > r[5] for r in ok): err.append("有建案剩餘大於總戶數")
if err:
    print("檢查不過:\n" + "\n".join(err[:20])); sys.exit(1)
rows.sort(key=lambda r: (r[0], -r[6], r[2]))
src = {}
for (nm, d, n, lt, rct) in info: src[nm] = [d, n, lt // 100, rct]
out = {"v": 1, "asof": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d"), "lt": max(lts) // 100, "order": GEO, "boards": src, "cb": cb,
       "cols": ["縣市序", "鄉鎮市區", "建案", "建設公司", "狀態", "備查戶數", "推估剩餘(-1=算不出)", "預售成交筆數", "單價萬/坪", "最近成交年月", "備查年月", "型態"], "rows": rows}
open(dst, "w", encoding="utf-8").write("window.TWONSALE=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ";\n")
st = {k: sum(1 for r in rows if r[4] == k) for k in "gyn"}
print(json.dumps({"projects": len(rows), "g": st["g"], "y": st["y"], "n": st["n"], "hh": tot, "rem": rem, "nohh": len(rows) - len(ok), "lt": out["lt"], "boards": src, "size": os.path.getsize(dst)}, ensure_ascii=False))
