#!/usr/bin/env python3
"""全台總覽:把內政統計查詢網的建物所有權登記(買賣、第一次登記)每月棟數轉成 trans.js。
用法:python3 lvr/tw/build_trans.py <lvr-data-trans 資料夾> <輸出 trans.js>
檢查不過會 exit 1、不寫檔。
"""
import gzip, json, os, re, sys
src, dst = sys.argv[1], sys.argv[2]
j = json.load(gzip.open(os.path.join(src, "trans_raw.json.gz")))
summ = json.load(open(os.path.join(src, "summary.json"), encoding="utf-8"))
GEO = ["基隆市", "台北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣", "台中市", "南投縣", "彰化縣", "雲林縣", "嘉義市", "嘉義縣",
       "台南市", "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "台東縣", "澎湖縣", "金門縣", "連江縣"]
ITEM = {"買賣": "buy", "所有權第一次登記": "first"}
err = []
rows = [r[0] for r in j["row"]]
mi, yi, yms = [], {}, []
for i, r in enumerate(rows):
    m = re.match(r"^(\d+)年\s*(\d+)月$", r)
    if m:
        mi.append(i); yms.append((int(m.group(1)) + 1911) * 100 + int(m.group(2)))
    else:
        m2 = re.match(r"^(\d+)年(?:\s*\(1~\d+月\))?$", r)
        if m2: yi[int(m2.group(1)) + 1911] = i
        else: err.append("看不懂的期別 " + r)
for a, b in zip(yms, yms[1:]):
    na = a + 1 if a % 100 < 12 else (a // 100 + 1) * 100 + 1
    if b != na: err.append("月份不連續 %d→%d" % (a, b))
data = {"buy": {}, "first": {}}
for ci, c in enumerate(j["col"]):
    reg, it = c[1].replace("臺", "台"), c[2]
    if it not in ITEM: continue
    reg = "全台" if reg == "區域別總計" else reg
    if reg != "全台" and reg not in GEO: continue
    vals = j["orgdata"][ci]
    ser = [int(vals[i] or 0) for i in mi]
    data[ITEM[it]][reg] = ser
    # 年合計列 = 該年各月加總(最新年是累計)
    for y, i in yi.items():
        s = sum(v for v, ym in zip(ser, yms) if ym // 100 == y)
        if int(vals[i] or 0) != s: err.append("%s %s %d 年合計 %s ≠ 各月加總 %d" % (reg, it, y, vals[i], s))
for k in data:
    miss = [g for g in ["全台"] + GEO if g not in data[k]]
    if miss: err.append("%s 缺 %s" % (k, miss)); continue
    bad = 0
    for t in range(len(yms)):
        s = sum(data[k][g][t] for g in GEO)
        if s != data[k]["全台"][t]: bad += 1
    if bad: err.append("%s 有 %d 個月 22 縣市加總 ≠ 全台" % (k, bad))
if len(yms) < 330 or yms[0] != 199901: err.append("月數 %d 起 %s" % (len(yms), yms[:1]))
if not err:
    lt = data["buy"]["全台"][-1]
    if not 8000 <= lt <= 60000: err.append("最新月全台買賣 %d 不合理" % lt)
    y = {yy: sum(v for v, ym in zip(data["buy"]["全台"], yms) if ym // 100 == yy) for yy in (2024, 2025)}
    if not (340000 <= y[2024] <= 360000 and 250000 <= y[2025] <= 275000): err.append("113、114 年買賣合計 %s 和官方公布(35.1 萬、26.1 萬)不符" % y)
if err:
    print("檢查不過:\n" + "\n".join(err[:20])); sys.exit(1)
out = {"v": 1, "src": "內政部統計處 內政統計查詢網 建物所有權登記", "first": yms[0], "latest": yms[-1], "n": len(yms),
       "fetchedAt": summ["fetched"][:10], "order": ["全台"] + GEO,
       "buy": [data["buy"][g] for g in ["全台"] + GEO], "new": [data["first"][g] for g in ["全台"] + GEO]}
open(dst, "w", encoding="utf-8").write("window.TWTRANS=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
b = data["buy"]
ysum = lambda reg, yy, m2=12: sum(v for v, ym in zip(b[reg], yms) if ym // 100 == yy and ym % 100 <= m2)
chk = {"latest": yms[-1], "n": len(yms), "全台最新月": b["全台"][-1], "全台113年": ysum("全台", 2024), "全台114年": ysum("全台", 2025),
       "全台115年1-8月": ysum("全台", 2026, 8), "全台114年1-8月": ysum("全台", 2025, 8), "全台115年1-4月": ysum("全台", 2026, 4), "新北113年": ysum("新北市", 2024),
       "嘉義市最新月": b["嘉義市"][-1], "嘉義縣115年1-8月": ysum("嘉義縣", 2026, 8), "嘉義縣114年1-8月": ysum("嘉義縣", 2025, 8), "size": os.path.getsize(dst)}
json.dump(chk, open(os.path.join(os.path.dirname(dst) or ".", "trans_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(chk, ensure_ascii=False))
