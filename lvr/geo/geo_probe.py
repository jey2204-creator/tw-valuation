#!/usr/bin/env python3
"""門牌定位測試(成屋銷控表分區位置圖用):對國土測繪中心 TextQueryMap 與 OSM Nominatim 查門牌，回應原樣存到 out/geo.json。
用法:python lvr/geo/geo_probe.py out <清單檔，一行一個門牌>"""
import json, os, sys, time, urllib.parse, urllib.request
UA = "lvr-board-geocode-test/1.0 (github.com/jey2204-creator)"
out_dir, lst = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
res = {}
def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
            return [r.status, r.read().decode("utf-8", errors="replace")[:4000]]
    except urllib.error.HTTPError as e:
        return [e.code, e.read().decode("utf-8", errors="replace")[:500]]
    except Exception as e:  # noqa: BLE001
        return ["ERR", str(e)[:200]]
for a in [x.strip() for x in open(lst, encoding="utf-8") if x.strip()]:
    q = urllib.parse.quote(a)
    res[a] = {"nlsc": get("https://api.nlsc.gov.tw/idc/TextQueryMap/" + q),
              "osm": get("https://nominatim.openstreetmap.org/search?format=json&limit=3&countrycodes=tw&q=" + q)}
    time.sleep(1.2)
json.dump(res, open(os.path.join(out_dir, "geo.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(len(res))
