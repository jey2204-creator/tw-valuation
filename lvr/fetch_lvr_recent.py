#!/usr/bin/env python3
"""實價登錄行情板:抓內政部「每 10 天」發布的開放資料(GitHub Actions 用)。2026-12-29 新增。

內政部每月 1、11、21 日發布一期;每季檔出來之前，這些期數只在「本期下載」與「前期下載」裡。
這支腳本抓「前期清單裡全部期數＋本期」，以及比行情板 data.js 更新的每季檔(如果官方已經發布)，
讓行情板可以在每季更新之間先看到比較新的成交。實測紀錄見 Claude 專案
「claude/每10天更新-第1步本期資料實測(20261229).md」。

環境變數:
  LVR_AFTER  行情板 data.js 目前最新的季別(例:115S3)。必填。
  LVR_CODES  縣市代碼(預設 IQP＝嘉義市、嘉義縣、雲林縣)。
輸出(鍵＝「<來源>_<檔名>」，值＝CSV 原文去 BOM;來源是 p<發布日 yyyymmdd> 或季別 115S4):
  out/main.json  各期／各季的成屋 A、預售 B 主檔
  out/land.json  各期／各季的土地明細
  out/summary.json
任何一期的成屋主檔抓不到就以非 0 結束。
"""
import datetime, io, json, os, re, sys, time, urllib.request, zipfile

BASE = "https://plvr.land.moi.gov.tw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CODES = os.environ.get("LVR_CODES", "IQP").upper()
AFTER = os.environ.get("LVR_AFTER", "").strip()
NOFILE = []


def get(path, tries=4, binary=False):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
                return r.status, (b if binary else b.decode("utf-8-sig", errors="replace"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    return "ERR", (b"" if binary else str(last))


def ok_csv(t):
    return t.startswith("鄉鎮市區") or t.startswith("編號")


def next_pub(d):
    """發布日的下一期:1 → 11 → 21 → 下個月 1 日。"""
    y, m, dd = int(d[:4]), int(d[4:6]), int(d[6:])
    if dd < 11:
        return f"{y:04d}{m:02d}11"
    if dd < 21:
        return f"{y:04d}{m:02d}21"
    m += 1
    if m == 13:
        y, m = y + 1, 1
    return f"{y:04d}{m:02d}01"


def pub_from_desc(desc):
    """從「登記日期 … 至 115年12月10日」推發布日:登記迄日 10 日 → 當月 21 日;20 日 → 次月 1 日;月底 → 次月 11 日。"""
    m = re.search(r"登記日期.*?至\s*(\d+)年(\d+)月(\d+)日", desc)
    if not m:
        return None
    y, mo, d = int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3))
    if d == 10:
        return f"{y:04d}{mo:02d}21"
    mo += 1
    if mo == 13:
        y, mo = y + 1, 1
    return f"{y:04d}{mo:02d}{'01' if d == 20 else '11'}"


def take_zip(blob, src, main_d, land_d, log):
    """從整包 zip 取出指定縣市的 A、B 主檔與土地明細。回傳 (各檔資料列數, build_time 說明)。"""
    try:
        zf = zipfile.ZipFile(io.BytesIO(blob))
    except Exception as e:  # noqa: BLE001
        log.append([src, "zip", str(e)[:80]])
        return {}, ""
    names = {n.lower(): n for n in zf.namelist()}
    desc = ""
    if "build_time.xml" in names:
        m = re.search(r"<lvr_time>(.*?)</lvr_time>", zf.read(names["build_time.xml"]).decode("utf-8", "replace"), re.S)
        desc = m.group(1).strip() if m else ""
    cnt = {}
    for c in CODES:
        for t in "AB":
            for suf, dst in (("", main_d), ("_land", land_d)):
                fn = f"{c}_lvr_land_{t}{suf}.csv"
                n = names.get(fn.lower())
                if not n:
                    if t == "A" and not suf:
                        NOFILE.append([src, fn])  # 小縣市某一期可能沒有檔;交給建置時的檢查判斷
                    continue
                txt = zf.read(n).decode("utf-8-sig", errors="replace")
                if not ok_csv(txt):
                    log.append([src, fn, txt[:40]])
                    continue
                dst[f"{src}_{fn}"] = txt
                if not suf:
                    cnt[f"{c}{t}"] = max(0, len([x for x in txt.split("\n") if x.strip()]) - 2)
    return cnt, desc


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(out_dir, exist_ok=True)
    if not re.fullmatch(r"\d+S[1-4]", AFTER):
        print(json.dumps({"ok": False, "error": "LVR_AFTER 要是季別，例如 115S3;收到:" + AFTER}, ensure_ascii=False))
        sys.exit(1)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    main_d, land_d, log, periods = {}, {}, [], []

    # 1 前期清單
    st, html = get("/DownloadHistory_ajax_list")
    hist = []
    if st == 200:
        for m in re.finditer(r"發布日期\s*(\d{8})[\s\S]*?desc=\"([^\"]*)\"", html):
            hist.append((m.group(1), m.group(2).strip()))
    else:
        log.append(["hist_list", st, html[:60]])
    hist.sort()
    descs = set()
    for pub, desc in hist:
        st, blob = get(f"/DownloadHistory?type=history&fileName={pub}", binary=True)
        if st != 200 or blob[:2] != b"PK":
            log.append([pub, st, "不是 zip"])
            continue
        cnt, bt = take_zip(blob, "p" + pub, main_d, land_d, log)
        periods.append({"pub": pub, "desc": bt or desc, "cur": False, "rows": cnt})
        descs.add(bt or desc)
        time.sleep(0.5)

    # 2 本期(前期清單裡沒有的那一期)
    st, blob = get("/Download?type=zip&fileName=lvr_landcsv.zip", binary=True)
    if st == 200 and blob[:2] == b"PK":
        tmp_m, tmp_l, tmp_log = {}, {}, []
        cnt, bt = take_zip(blob, "pCUR", tmp_m, tmp_l, tmp_log)
        if bt and bt in descs:
            pass  # 本期已經在前期清單裡
        else:
            pub = pub_from_desc(bt) or (next_pub(hist[-1][0]) if hist else now.strftime("%Y%m%d"))
            if hist and pub <= hist[-1][0]:
                log.append(["cur", pub, "本期的發布日不晚於前期最後一期:" + bt[:60]])
            else:
                for k, v in tmp_m.items():
                    main_d[k.replace("pCUR", "p" + pub)] = v
                for k, v in tmp_l.items():
                    land_d[k.replace("pCUR", "p" + pub)] = v
                log.extend([[("p" + pub) if x == "pCUR" else x for x in e] for e in tmp_log])
                periods.append({"pub": pub, "desc": bt, "cur": True, "rows": cnt})
    else:
        log.append(["cur", st, "本期整包抓不到"])

    # 3 比行情板更新的每季檔(官方已發布才有)
    extra = []
    y, q = (int(x) for x in AFTER.split("S"))
    for _ in range(3):
        q += 1
        if q == 5:
            y, q = y + 1, 1
        s = f"{y}S{q}"
        st, t = get(f"/DownloadSeason?season={s}&fileName={CODES[0]}_lvr_land_A.csv", tries=2)
        if not (st == 200 and ok_csv(t) and len(t.split("\n")) > 200):
            break
        n = 0
        for c in CODES:
            for tk in "AB":
                for suf, dst in (("", main_d), ("_land", land_d)):
                    fn = f"{c}_lvr_land_{tk}{suf}.csv"
                    st2, t2 = get(f"/DownloadSeason?season={s}&fileName={fn}")
                    if st2 == 200 and ok_csv(t2):
                        dst[f"{s}_{fn}"] = t2
                        n += 1
                    elif tk == "A" and not suf:
                        NOFILE.append([s, fn])
                    time.sleep(0.2)
        extra.append({"season": s, "files": n})

    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    sizes = {}
    for name, obj in (("main.json", main_d), ("land.json", land_d)):
        p = os.path.join(out_dir, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(dump(obj))
        sizes[name] = os.path.getsize(p)
    need = all(any(f"{c}A" in p["rows"] for c in CODES) for p in periods)
    summary = {"after": AFTER, "codes": CODES, "histListed": len(hist), "periods": periods, "extraSeasons": extra,
               "main": len(main_d), "land": len(land_d), "bytes": sizes, "log": log, "noFile": NOFILE,
               "fetchedAt": now.strftime("%Y-%m-%d %H:%M")}
    summary["ok"] = bool(not log and need and len(periods) == len(hist) + (1 if any(p["cur"] for p in periods) else 0))
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if summary["ok"] else 1)


if __name__ == "__main__":
    main()
