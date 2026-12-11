#!/usr/bin/env python3
"""高雄行情板地段補取樣用：查國土測繪中心開放 API（只允許 api.nlsc.gov.tw 的路徑），把回應存到 out/probe.json。
用法：python lvr/nlsc_probe.py out <路徑清單檔，一行一個，以 / 開頭>
"""
import json, os, sys, time, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
out_dir, lst = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
res = {}
for p in [x.strip() for x in open(lst, encoding="utf-8") if x.strip().startswith("/")]:
    url = "https://api.nlsc.gov.tw" + urllib.parse.quote(p, safe="/?=&%")
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                res[p] = [r.status, r.read().decode("utf-8", errors="replace")]
            break
        except urllib.error.HTTPError as e:
            res[p] = [e.code, e.read().decode("utf-8", errors="replace")[:300]]
            break
        except Exception as e:  # noqa: BLE001
            res[p] = ["ERR", str(e)[:200]]
            time.sleep(2)
    time.sleep(0.15)
json.dump(res, open(os.path.join(out_dir, "probe.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(len(res), sum(1 for v in res.values() if v[0] == 200))
