#!/usr/bin/env python3
"""全台總覽頁「租金」面板:把 lvr-data-rent 分支的 rent_agg.json(.gz) 檢查後轉成 rent.js。
用法:python3 lvr/tw/build_rent.py <rent_agg.json 或 .gz> <輸出 rent.js> [線上的舊 rent.js]
檢查不過 exit 1、不寫檔。給了舊檔時:內容相同(不看 fetchedAt)就 exit 3、不寫檔;近 1 年筆數比舊檔少 30% 以上視為異常 exit 1。
"""
import gzip, json, sys

src, dst = sys.argv[1], sys.argv[2]
old = sys.argv[3] if len(sys.argv) > 3 else None
a = json.load(gzip.open(src, "rt", encoding="utf-8") if src.endswith(".gz") else open(src, encoding="utf-8"))
err = []
def chk(cond, msg):
    if not cond:
        err.append(msg)

def load_js(p):
    t = open(p, encoding="utf-8").read()
    return json.loads(t[t.index("=") + 1:].rstrip().rstrip(";"))

C, T = a["c"], a["t"]
chk(a.get("v") == 1, "版本不是 1")
chk(len(C) == 23 and C[0]["name"] == "全台", "地區數不是 23")
w0, w1 = a["win"]
chk((w1 // 100 * 12 + w1 % 100) - (w0 // 100 * 12 + w0 % 100) == 11, "近 1 年不是 12 個月")
fy, fm = int(a["fetchedAt"][:4]), int(a["fetchedAt"][5:7])
lag = (fy * 12 + fm) - (w1 // 100 * 12 + w1 % 100)
chk(0 <= lag <= 7, f"近 1 年的終點離抓檔日 {lag} 個月")
tot = C[0]["tot"]
chk(100000 <= tot[0] <= 500000, f"全台近 1 年住宅租約 {tot[0]} 筆，不在 10～50 萬")
chk(sum(c["tot"][0] for c in C[1:]) == tot[0], "22 縣市筆數加總 ≠ 全台")
chk(sum(1 for c in C[1:] if c["tot"][0] > 0) >= 19, "有資料的縣市不到 19 個")
chk(0.3 <= tot[1] / max(1, tot[0]) <= 0.8, "社宅占比不在 3～8 成")
chk(len(a["q"]) >= 8, "季數不到 8")
for c in C[1:]:
    tl = T.get(c["name"], [])
    chk(sum(t[1][0] for t in tl) == c["tot"][0], c["name"] + " 鄉鎮筆數加總 ≠ 縣市")
    for k, v in c["cells"].items():
        chk(len(v["q"]) == len(a["q"]), c["name"] + k + " 季數不對")
m3, s3 = C[0]["cells"]["mk|r3"]["w"], C[0]["cells"]["sh|r3"]["w"]
chk(len(m3) == 4 and 15000 <= m3[1] <= 45000, f"全台一般 3 房月租 {m3[1:2]} 不在 1.5～4.5 萬")
chk(len(s3) == 4 and s3[1] < m3[1], "全台社宅 3 房月租沒有比一般低")
for k in ("mk|suite", "mk|r2", "mk|r3", "mk|house", "sh|suite", "sh|r3"):
    w = C[0]["cells"][k]["w"]
    chk(w[0] >= 3000 and len(w) == 4 and 3000 <= w[1] <= 60000 and 200 <= w[2] <= 3000, f"全台 {k} 數字異常 {w}")
nt = sum(len(v) for v in T.values())
chk(200 <= nt <= 372, f"鄉鎮數 {nt}")
if old and not err:
    try:
        o = load_js(old)
        strip = lambda d: {k: v for k, v in d.items() if k != "fetchedAt"}
        if strip(o) == strip(a):
            print("和線上相同，不寫檔"); sys.exit(3)
        chk(tot[0] >= 0.7 * o["c"][0]["tot"][0], f"近 1 年筆數 {tot[0]} 比線上 {o['c'][0]['tot'][0]} 少 30% 以上")
        chk(w1 >= o["win"][1], "近 1 年的終點比線上舊")
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        err.append("舊檔讀不到:" + str(e)[:80])
if err:
    print("檢查不過:\n- " + "\n- ".join(err)); sys.exit(1)
open(dst, "w", encoding="utf-8").write("window.TWRENT=" + json.dumps(a, ensure_ascii=False, separators=(",", ":")) + ";\n")
import os
print("ok", os.path.getsize(dst), "bytes;近 1 年", a["win"], "住宅", tot[0], "筆，社宅", round(tot[1] / tot[0] * 100), "%;鄉鎮", nt, ";全台一般 3 房", m3[1], "社宅 3 房", s3[1])
