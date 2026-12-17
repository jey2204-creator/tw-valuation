#!/usr/bin/env python3
"""新北實價登錄行情板：從內政部抓最近 20 季開放資料（GitHub Actions 用）。

與 lvr/fetch_lvr.py（嘉義・雲林）、fetch_lvr_khh.py（高雄）、fetch_lvr_txg.py（台中）、fetch_lvr_tyn.py（桃園）、fetch_lvr_tnn.py（台南）、fetch_lvr_tpe.py（台北）分開，互不影響。新北市官方檔案代碼 F。
- 最新季別以新北成屋主檔超過 2000 行為準（最多往前找 3 季）
- 每季 4 個檔：F_lvr_land_A.csv（成屋）、F_lvr_land_B.csv（預售）與各自的土地明細 *_land.csv
- 輸出（鍵為「<季>_<檔名>」）：out/main.json（40 個）、out/land.json（40 個）、
  out/buildcase.json（f_lvr_buildcase.csv，非必要）、out/summary.json
任何主檔或土地明細抓不到就以非 0 結束。
"""
import datetime, json, os, sys, time, urllib.request

BASE = "https://plvr.land.moi.gov.tw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
FILES = ["F_lvr_land_A.csv", "F_lvr_land_B.csv", "F_lvr_land_A_land.csv", "F_lvr_land_B_land.csv"]
NSEASON = int(os.environ.get("LVR_SEASONS", "20"))


def get(path, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, r.read().decode("utf-8-sig", errors="replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    return "ERR", str(last)


def ok_csv(status, t):
    return status == 200 and (t.startswith("鄉鎮市區") or t.startswith("編號"))


# 2026-12-17 預售不再丟舊季：最近 N 季以前、PRE_FROM(110S4)以後的季別只多抓預售 B 主檔與 B 的土地明細，
# 一起放進 main.json／land.json。summary 的 main／land(／sec)仍然只算最近 N 季，多抓的記在 summary.pre。
PRE_FROM = (110, 4)
PRE_FILES = [f for f in FILES if "_lvr_land_B" in f]


def pre_list(first):
    y, q = PRE_FROM
    fy, fq = (int(x) for x in first.split("S"))
    out = []
    while (y, q) < (fy, fq):
        out.append(f"{y}S{q}")
        q += 1
        if q == 5:
            y, q = y + 1, 1
    return out


def pre_count(d, pre):
    return sum(1 for k in d if k.split("_")[0] in pre)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(out_dir, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    y, q = now.year - 1911, (now.month - 1) // 3
    if q == 0:
        y, q = y - 1, 4

    def probe(y, q):
        st, t = get(f"/DownloadSeason?season={y}S{q}&fileName=F_lvr_land_A.csv", tries=2)
        return st == 200 and t.startswith("鄉鎮市區") and len(t.split("\n")) > 2000

    tries = 0
    while not probe(y, q) and tries < 3:
        q -= 1
        if q == 0:
            y, q = y - 1, 4
        tries += 1
    seasons, yy, qq = [], y, q
    for _ in range(NSEASON):
        seasons.insert(0, f"{yy}S{qq}")
        qq -= 1
        if qq == 0:
            yy, qq = yy - 1, 4

    main_d, land_d, log, per = {}, {}, [], {}
    pre_seasons = pre_list(seasons[0])
    for s, flist in [(x, PRE_FILES) for x in pre_seasons] + [(x, FILES) for x in seasons]:
        for f in flist:
            t0 = time.time()
            st, t = get(f"/DownloadSeason?season={s}&fileName={f}")
            print(s, f, st, len(t), f"{time.time()-t0:.1f}s", flush=True)  # 新北檔案大，印進度方便看卡在哪
            if ok_csv(st, t):
                (land_d if f.endswith("_land.csv") else main_d)[f"{s}_{f}"] = t
                per[f"{s}_{f}"] = [t.count("\n"), len(t.encode("utf-8"))]
            else:
                log.append([s, f, st, t[:40]])
            time.sleep(0.2)

    bc, bc_log = {}, []
    n = "f_lvr_buildcase.csv"
    st, t = get(f"/Download?PayType=saleremark&fileName={n}")
    if st == 200 and t.startswith("鄉鎮市區"):
        bc[n] = t
    else:
        bc_log.append([n, st, t[:40]])

    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    sizes = {}
    for name, obj in {"main.json": main_d, "land.json": land_d, "buildcase.json": bc}.items():
        p = os.path.join(out_dir, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(dump(obj))
        sizes[name] = os.path.getsize(p)
    np_ = len(pre_seasons)
    pm, pl = pre_count(main_d, pre_seasons), pre_count(land_d, pre_seasons)
    summary = {"latest": f"{y}S{q}", "first": seasons[0], "seasons": len(seasons), "main": len(main_d) - pm, "land": len(land_d) - pl,
               "pre": {"from": pre_seasons[0] if pre_seasons else None, "seasons": np_, "main": pm, "land": pl},
               "buildcase": len(bc), "bytes": sizes, "log": log, "buildcaseLog": bc_log, "perFile": per,
               "fetchedAt": now.strftime("%Y-%m-%d %H:%M")}
    ok = len(main_d) - pm == NSEASON * 2 and len(land_d) - pl == NSEASON * 2 and pm == np_ and pl == np_ and not log
    summary["ok"] = ok
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "perFile"}, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
