#!/usr/bin/env python3
"""高雄行情板「主要道路」圖層用：向 OpenStreetMap Overpass 查高雄範圍的主要道路（資料 © OpenStreetMap 貢獻者，ODbL）。
輸出 out/roads_raw.json（Overpass 原始回應）與 out/summary.json。只在要重建道路圖層時手動執行。
"""
import json, os, sys, time, urllib.parse, urllib.request

HOSTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
         "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
Q = '[out:json][timeout:180];way["highway"~"^(motorway|trunk|primary|secondary|tertiary)$"](22.46,120.17,23.48,121.05);out tags geom;'


# 補取樣等用途可用環境變數換查詢：OVERPASS_Q（完整 Overpass QL）、OVERPASS_MIN（至少要有幾個 element 才算成功）
Q = os.environ.get("OVERPASS_Q") or Q
MIN = int(os.environ.get("OVERPASS_MIN") or 1000)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(out_dir, exist_ok=True)
    log, data, used = [], None, ""
    for h in HOSTS:
        for attempt in range(2):
            try:
                req = urllib.request.Request(h, data=urllib.parse.urlencode({"data": Q}).encode(),
                                             headers={"User-Agent": "tw-valuation-lvr-roads/1.0 (personal real-estate dashboard)"})
                with urllib.request.urlopen(req, timeout=240) as r:
                    t = r.read().decode("utf-8")
                j = json.loads(t)
                if len(j.get("elements", [])) >= MIN:
                    data, used = j, h
                    break
                log.append([h, "too few", len(j.get("elements", []))])
            except Exception as e:  # noqa: BLE001
                log.append([h, "ERR", str(e)[:120]])
            time.sleep(20)
        if data:
            break
    summary = {"ok": bool(data), "host": used, "log": log}
    if data:
        cnt = {}
        for e in data["elements"]:
            k = e.get("tags", {}).get("highway", "?")
            cnt[k] = cnt.get(k, 0) + 1
        summary.update({"elements": len(data["elements"]), "byClass": cnt, "ts": data.get("osm3s", {}).get("timestamp_osm_base", "")})
        with open(os.path.join(out_dir, "roads_raw.json"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if data else 1)


if __name__ == "__main__":
    main()
