#!/usr/bin/env python3
"""香港官方統計板:抓差餉物業估價署、土地註冊處、民政事務總署的開放資料(都在 DATA.GOV.HK 上)。
用法:python lvr/fetch_hk.py out
輸出:out/rvd.json.gz(各 CSV 原文)、out/lr.json.gz(土地註冊處每月 JSON，2021-01 起)、out/district.json.gz(18 區界線)、out/summary.json
"""
import datetime, gzip, json, os, sys, time, urllib.request, urllib.error
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
RVD = "https://www.rvd.gov.hk/datagovhk/"
RVD_FILES = ["1.1M.csv", "1.2M.csv", "1.3M.csv", "1.4M.csv", "1.5M.csv", "7.3.csv",
             "Private_Domestic-Completions.csv", "Private_Domestic-Stock.csv", "Private_Domestic-Vacancy.csv", "Private_Domestic-Take-up.csv",
             "Private_Dom_Stock_by_District_Chi.csv", "Dom_Forecast_Completions_by_Class_and_District_Chi.csv",
             "Dom_Stock_Completions_and_Vacancy_by_District_Chi.csv", "Dom_Completions_and_Forecast_Completions_by_District_Chi.csv"]
LR = "https://www.landreg.gov.hk/datagovhk/%s_data.json"
HAD = "https://www.had.gov.hk/psi/hong-kong-administrative-boundaries/hksar_18_district_boundary.json"

def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, b""
            last = "HTTP %s" % e.code
        except Exception as e:  # noqa: BLE001
            last = str(e)[:150]
        time.sleep(3)
    return "ERR:" + str(last), b""

def gz(path, obj):
    with gzip.GzipFile(path, "wb", mtime=0) as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
summ = {"fetched": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "rvd": {}, "lr": {}, "problems": []}
rvd = {}
for f in RVD_FILES:
    st, b = get(RVD + f)
    if st == 200 and len(b) > 200:
        rvd[f] = b.decode("utf-8-sig", "replace")
        summ["rvd"][f] = len(b)
    else:
        summ["problems"].append("rvd %s %s" % (f, st))
    time.sleep(0.3)
gz(os.path.join(out, "rvd.json.gz"), rvd)

lr = {}
today = datetime.date.today()
y, m = 2021, 1
miss = []
while (y, m) <= (today.year, today.month):
    k = "%04d%02d" % (y, m)
    st, b = get(LR % k)
    if st == 200 and len(b) > 100:
        try:
            lr[k] = json.loads(b.decode("utf-8-sig", "replace"))
        except Exception as e:  # noqa: BLE001
            summ["problems"].append("lr %s json %s" % (k, str(e)[:80]))
    else:
        miss.append([k, st])
    m += 1
    if m > 12:
        y, m = y + 1, 1
    time.sleep(0.2)
gz(os.path.join(out, "lr.json.gz"), lr)
ks = sorted(lr)
summ["lr"] = {"n": len(ks), "first": ks[0] if ks else None, "last": ks[-1] if ks else None, "miss": miss}
# 只允許最後 3 個月還沒公布
for k, st in miss:
    if ks and k < ks[-1]:
        summ["problems"].append("lr %s %s" % (k, st))
if len(miss) > 3:
    summ["problems"].append("lr missing %d" % len(miss))

st, b = get(HAD)
if st == 200 and len(b) > 100000:
    gz(os.path.join(out, "district.json.gz"), json.loads(b.decode("utf-8-sig")))
    summ["district"] = len(b)
else:
    summ["problems"].append("district %s" % st)
summ["ok"] = not summ["problems"]
json.dump(summ, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False))
sys.exit(0 if summ["ok"] else 1)
