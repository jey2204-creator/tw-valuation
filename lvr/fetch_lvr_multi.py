#!/usr/bin/env python3
"""多縣市合一行情板(彰投、之後的屏東、基宜、花東離島…)共用：從內政部抓最近 20 季開放資料(GitHub Actions 用)。2026-12-16 由 fetch_lvr_hsz.py 改成通用版。
環境變數 LVR_CODES＝官方縣市代碼(大寫，逗號分隔，例如 N,M＝彰化縣、南投縣)。每個縣市每季 4 個檔(成屋 A、預售 B 與各自的土地明細)。
輸出 out/main.json、out/land.json、out/buildcase.json、out/summary.json(main、land 應各為 縣市數×40)。
小縣市有些季沒有預售檔(官方回一個網頁)：記在 summary 的 noPresale，不算錯；成屋檔或其土地明細抓不到就以非 0 結束。"""
import datetime, json, os, sys, time, urllib.request

BASE = "https://plvr.land.moi.gov.tw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CODES = [c.strip().upper() for c in os.environ.get("LVR_CODES", "").split(",") if c.strip()]
FILES = [f"{c}_lvr_land_{k}{x}.csv" for x in ("", "_land") for c in CODES for k in "AB"]


def get(path, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.status, r.read().decode("utf-8-sig", errors="replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    return "ERR", str(last)


def ok_csv(status, t):
    return status == 200 and (t.startswith("鄉鎮市區") or t.startswith("編號"))


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(out_dir, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    y, q = now.year - 1911, (now.month - 1) // 3
    if q == 0:
        y, q = y - 1, 4

    def probe(y, q):
        st, t = get(f"/DownloadSeason?season={y}S{q}&fileName={CODES[0]}_lvr_land_A.csv", tries=2)
        return st == 200 and t.startswith("鄉鎮市區") and len(t.split("\n")) > 500

    tries = 0
    while not probe(y, q) and tries < 3:
        q -= 1
        if q == 0:
            y, q = y - 1, 4
        tries += 1
    seasons, yy, qq = [], y, q
    for _ in range(20):
        seasons.insert(0, f"{yy}S{qq}")
        qq -= 1
        if qq == 0:
            yy, qq = yy - 1, 4

    main_d, land_d, log, nopre = {}, {}, [], []
    for s in seasons:
        for f in FILES:
            t0 = time.time()
            st, t = get(f"/DownloadSeason?season={s}&fileName={f}")
            print(s, f, st, len(t), f"{time.time()-t0:.1f}s", flush=True)
            if ok_csv(st, t):
                (land_d if f.endswith("_land.csv") else main_d)[f"{s}_{f}"] = t
            elif "_lvr_land_B" in f and st == 200 and "鄉鎮市區" not in t[:200] and "編號" not in t[:200]:
                nopre.append(f"{s}_{f}")  # 這一季沒有預售檔
            else:
                log.append([s, f, st, t[:40]])
            time.sleep(0.2)

    bc, bc_log = {}, []
    for c in "".join(CODES).lower():
        n = f"{c}_lvr_buildcase.csv"
        st, t = get(f"/Download?PayType=saleremark&fileName={n}")
        if st == 200 and t.startswith("鄉鎮市區"):
            bc[n] = t
        else:
            bc_log.append([n, st, t[:40]])

    land_all = land_d
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    files = {"main.json": main_d, "land.json": land_all, "buildcase.json": bc}
    sizes = {}
    for name, obj in files.items():
        p = os.path.join(out_dir, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(dump(obj))
        sizes[name] = os.path.getsize(p)
    summary = {"latest": f"{y}S{q}", "first": seasons[0], "seasons": len(seasons), "main": len(main_d), "land": len(land_d),
               "noPresale": nopre, "codes": CODES, "buildcase": len(bc), "bytes": sizes, "log": log, "buildcaseLog": bc_log,
               "fetchedAt": now.strftime("%Y-%m-%d %H:%M")}
    npre = len({x.replace("_land", "") for x in nopre})
    ok = bool(CODES) and len(main_d) == len(CODES) * 40 - npre and len(land_d) == len(CODES) * 40 - npre and not log and all(f"{seasons[-1]}_{c}_lvr_land_A.csv" in main_d for c in CODES)
    summary["ok"] = ok
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
