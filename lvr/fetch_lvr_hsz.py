#!/usr/bin/env python3
"""竹竹苗(新竹市、新竹縣、苗栗縣)實價登錄行情板：從內政部抓最近 20 季開放資料(GitHub Actions 用)。由 fetch_lvr.py(嘉義・雲林)改寫，2026-12-16。
官方代碼：O 新竹市、J 新竹縣、K 苗栗縣。輸出 out/main.json(120 個主檔)、out/land.json(120 個土地明細)、out/buildcase.json、out/summary.json。
以下是原本嘉義・雲林版的說明(邏輯相同，只有縣市不同)：

邏輯與 Claude 專案「00房地產實價登錄」的 claude/工具備份/fetch-steps.md 相同（原本在使用者電腦的瀏覽器上執行）：
- 從「上一個完整季」往前找最新已發布的季別（以嘉義縣成屋主檔超過 500 行為準，最多往前找 3 季）
- 抓最近 20 季、每季 12 個檔：I／Q／P（嘉義市／嘉義縣／雲林縣）的成屋 A、預售 B 主檔，以及各自的土地明細
- 輸出（鍵為「<季>_<檔名>」，值為 CSV 原文，去掉 BOM）：
  - out/main.json：三縣市主檔，應為 120 個
  - out/land.json：嘉義市土地明細（40 個）＋嘉義縣、雲林縣土地明細（80 個），合併為 120 個
  - out/buildcase.json：預售屋建案備查主檔 i／q／p_lvr_buildcase.csv（建設公司對照用，非必要）
  - out/summary.json：季別、筆數、檔案大小、抓不到的檔案
任何主檔或土地明細抓不到就以非 0 結束，不產生不完整的資料。
"""
import datetime, json, os, sys, time, urllib.request

FULL = int(os.environ.get("LVR_FULL", "20"))  # 完整季數(只給測試用)

BASE = "https://plvr.land.moi.gov.tw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
FILES = ["O_lvr_land_A.csv", "O_lvr_land_B.csv", "J_lvr_land_A.csv", "J_lvr_land_B.csv", "K_lvr_land_A.csv", "K_lvr_land_B.csv",
         "O_lvr_land_A_land.csv", "O_lvr_land_B_land.csv", "J_lvr_land_A_land.csv", "J_lvr_land_B_land.csv",
         "K_lvr_land_A_land.csv", "K_lvr_land_B_land.csv"]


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
        st, t = get(f"/DownloadSeason?season={y}S{q}&fileName=J_lvr_land_A.csv", tries=2)
        return st == 200 and t.startswith("鄉鎮市區") and len(t.split("\n")) > 500

    tries = 0
    while not probe(y, q) and tries < 3:
        q -= 1
        if q == 0:
            y, q = y - 1, 4
        tries += 1
    seasons, yy, qq = [], y, q
    for _ in range(FULL):
        seasons.insert(0, f"{yy}S{qq}")
        qq -= 1
        if qq == 0:
            yy, qq = yy - 1, 4

    main_d, land_d, sec_d, log = {}, {}, {}, []
    pre_seasons = pre_list(seasons[0])
    for s, flist in [(x, PRE_FILES) for x in pre_seasons] + [(x, FILES) for x in seasons]:
        for f in flist:
            t0 = time.time()
            st, t = get(f"/DownloadSeason?season={s}&fileName={f}")
            print(s, f, st, len(t), f"{time.time()-t0:.1f}s", flush=True)
            if ok_csv(st, t):
                if f.startswith("O_") and f.endswith("_land.csv"):
                    land_d[f"{s}_{f}"] = t
                elif f.endswith("_land.csv"):
                    sec_d[f"{s}_{f}"] = t
                else:
                    main_d[f"{s}_{f}"] = t
            else:
                log.append([s, f, st, t[:40]])
            time.sleep(0.2)

    bc, bc_log = {}, []
    for c in "ojk":
        n = f"{c}_lvr_buildcase.csv"
        st, t = get(f"/Download?PayType=saleremark&fileName={n}")
        if st == 200 and t.startswith("鄉鎮市區"):
            bc[n] = t
        else:
            bc_log.append([n, st, t[:40]])

    land_all = dict(land_d)
    land_all.update(sec_d)
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    files = {"main.json": main_d, "land.json": land_all, "buildcase.json": bc}
    sizes = {}
    for name, obj in files.items():
        p = os.path.join(out_dir, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(dump(obj))
        sizes[name] = os.path.getsize(p)
    np_ = len(pre_seasons)
    pm, pl, ps = pre_count(main_d, pre_seasons), pre_count(land_d, pre_seasons), pre_count(sec_d, pre_seasons)
    summary = {"latest": f"{y}S{q}", "first": seasons[0], "seasons": len(seasons), "main": len(main_d) - pm, "land": len(land_d) - pl,
               "sec": len(sec_d) - ps, "pre": {"from": pre_seasons[0] if pre_seasons else None, "seasons": np_, "main": pm, "land": pl, "sec": ps}, "buildcase": len(bc), "bytes": sizes, "log": log, "buildcaseLog": bc_log,
               "fetchedAt": now.strftime("%Y-%m-%d %H:%M")}
    ok = (len(main_d) - pm == 6 * FULL and len(land_d) - pl == 2 * FULL and len(sec_d) - ps == 4 * FULL
          and pm == 3 * np_ and pl == np_ and ps == 2 * np_ and not log)
    summary["ok"] = ok
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
