#!/usr/bin/env python3
"""嘉義・雲林行情板的舊資料(成屋銷控表用):抓指定季別範圍的成屋主檔與土地明細(GitHub Actions 用)。
用法:python lvr/fetch_lvr_hist.py out 101S1 110S3
輸出 out/main.json(I/Q/P_lvr_land_A.csv)、out/land.json(I/Q/P_lvr_land_A_land.csv)、out/summary.json。
抓不到的檔案記在 log，不中斷(舊季別可能有缺檔)。"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from fetch_lvr import get, ok_csv  # noqa: E402

FILES = ["I_lvr_land_A.csv", "Q_lvr_land_A.csv", "P_lvr_land_A.csv",
         "I_lvr_land_A_land.csv", "Q_lvr_land_A_land.csv", "P_lvr_land_A_land.csv"]


def seasons(a, b):
    y, q = map(int, a.split("S"))
    y2, q2 = map(int, b.split("S"))
    out = []
    while (y, q) <= (y2, q2):
        out.append(f"{y}S{q}")
        q += 1
        if q == 5:
            y, q = y + 1, 1
    return out


def main():
    global FILES
    out_dir, a, b = sys.argv[1], sys.argv[2], sys.argv[3]
    if len(sys.argv) > 4 and sys.argv[4] == "B":  # 2026-12-17:檢查舊的預售檔用(第 4 個參數 B)
        FILES = [f.replace("_A", "_B") for f in FILES]
    os.makedirs(out_dir, exist_ok=True)
    main_d, land_d, log, rows = {}, {}, [], {}
    for s in seasons(a, b):
        for f in FILES:
            st, t = get(f"/DownloadSeason?season={s}&fileName={f}")
            if ok_csv(st, t):
                (land_d if f.endswith("_land.csv") else main_d)[f"{s}_{f}"] = t
                rows[f"{s}_{f}"] = len(t.split("\n"))
            else:
                log.append([s, f, st, t[:60]])
            time.sleep(0.2)
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    for name, obj in (("main.json", main_d), ("land.json", land_d)):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
            fh.write(dump(obj))
    summary = {"from": a, "to": b, "main": len(main_d), "land": len(land_d), "log": log, "rows": rows}
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, ensure_ascii=False))
    sys.exit(0 if main_d else 1)


if __name__ == "__main__":
    main()
