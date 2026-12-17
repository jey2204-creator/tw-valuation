#!/usr/bin/env python3
"""香港行情板 第 1 步:資料來源實測。依清單逐一 GET，把回應存到 out/，摘要存 summary.json。
用法:python lvr/hk/probe.py out lvr/hk/probe_list.txt
清單格式:每行「存檔名<TAB>網址」，# 開頭略過。可在網址後再加 <TAB>POST:<json> 送 JSON。
"""
import json, os, sys, time, urllib.request, urllib.error
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CAP = 40 * 1024 * 1024
out_dir, lst = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
summary = {}
for line in open(lst, encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip() or line.startswith("#"):
        continue
    parts = line.split("\t")
    name, url = parts[0].strip(), parts[1].strip()
    data, hdr = None, {"User-Agent": UA, "Accept": "*/*", "Accept-Language": "zh-HK,zh;q=0.9,en;q=0.8"}
    for extra in parts[2:]:
        if extra.startswith("POST:"):
            data = extra[5:].encode("utf-8"); hdr["Content-Type"] = "application/json"
        elif extra.startswith("H:"):
            k, v = extra[2:].split("=", 1); hdr[k] = v
    info = {"url": url}
    for i in range(2):
        t0 = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr), timeout=60) as r:
                body = r.read(CAP)
                info.update(status=r.status, ctype=r.headers.get("Content-Type"), size=len(body), final=r.geturl(), sec=round(time.time() - t0, 1))
                open(os.path.join(out_dir, name), "wb").write(body)
            break
        except urllib.error.HTTPError as e:
            b = e.read(2000)
            info.update(status=e.code, ctype=e.headers.get("Content-Type"), size=len(b), head=b[:300].decode("utf-8", "replace"))
            break
        except Exception as e:  # noqa: BLE001
            info.update(status="ERR", err=str(e)[:200]); time.sleep(3)
    summary[name] = info
    print(name, info.get("status"), info.get("size"), flush=True)
    time.sleep(0.5)
json.dump(summary, open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
