#!/usr/bin/env python3
"""多縣市合一行情板(彰投等)「地段行情圖」用(由 sample_secs_hsz.py 改成通用版，2026-12-16)：對取樣點檔 的每個點查國土測繪中心 TownVillagePointQuery，
記下該點的縣市、行政區、地段名。輸出 out/secs_raw.json([[經度,緯度,縣市,鄉鎮市區,地段],...]，只留指定的縣市)與 out/summary.json。
用法：python lvr/sample_secs_multi.py out <最多幾點，0＝全部> <取樣點檔名(lvr/ 底下)> <縣市，逗號分隔，例如 彰化縣,南投縣>
"""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
URL = "https://api.nlsc.gov.tw/other/TownVillagePointQuery/%s/%s/4326"
KEEP = set()
TAG = re.compile(r"<(\w+)>([^<]*)</\1>")


def query(p):
    last = ""
    for i in range(4):
        try:
            req = urllib.request.Request(URL % (p[0], p[1]), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                t = r.read().decode("utf-8", errors="replace")
            return p, dict(TAG.findall(t)), t
        except Exception as e:  # noqa: BLE001
            last = str(e)
            time.sleep(1.5 * (i + 1))
    return p, None, last


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    os.makedirs(out_dir, exist_ok=True)
    grid = sys.argv[3]
    global KEEP
    KEEP = set(sys.argv[4].replace("臺", "台").split(","))
    pts = json.load(open(os.path.join(os.path.dirname(__file__), grid)))
    if limit:
        step = max(1, len(pts) // limit)
        pts = pts[::step][:limit]
    t0 = time.time()
    rows, fail, other, nosec, samples = [], [], 0, 0, []
    with ThreadPoolExecutor(max_workers=10) as ex:
        for n, (p, d, raw) in enumerate(ex.map(query, pts)):
            if len(samples) < 3:
                samples.append(raw[:600])
            if d is None:
                fail.append([p[0], p[1], raw[:80]])
                continue
            cty = d.get("ctyName", "").replace("臺", "台")
            if cty not in KEEP:
                other += 1
                continue
            sec = d.get("sectName", "").strip()
            if not sec:
                nosec += 1
                continue
            rows.append([p[0], p[1], cty, d.get("townName", "").strip(), sec])
            if n % 1000 == 0:
                print(n, len(rows), round(time.time() - t0), flush=True)
    with open(os.path.join(out_dir, "secs_raw.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    secs = {(r[2], r[3], r[4]) for r in rows}
    summary = {"points": len(pts), "rows": len(rows), "sections": len(secs), "otherCounty": other, "noSection": nosec,
               "failed": len(fail), "failSample": fail[:5], "samples": samples, "seconds": round(time.time() - t0)}
    summary["ok"] = len(fail) <= len(pts) * 0.01 and len(rows) >= len(pts) * 0.5
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if ok_or_probe(summary, limit) else 1)


def ok_or_probe(summary, limit):
    return True if limit else summary["ok"]


if __name__ == "__main__":
    main()
