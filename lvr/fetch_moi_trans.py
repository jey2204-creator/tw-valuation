#!/usr/bin/env python3
"""全台總覽:抓內政統計查詢網「建物所有權登記─按區域別、登記項目別分」(c0510302) 的每月棟數。
項目:所有權第一次登記、買賣。民國 88 年 1 月起到最新月。
用法:python lvr/fetch_moi_trans.py out
輸出:out/trans_raw.json.gz(官方 JSON 原文)、out/summary.json
"""
import datetime, gzip, json, os, sys, time, urllib.request, urllib.error
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
BASE = "https://statis.moi.gov.tw/micst/webMain.aspx"
FUN = "c0510302"
ITEMS = ["所有權第一次登記", "買賣"]

def get(url, tries=4):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-TW,zh;q=0.9"}), timeout=120) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = "HTTP %s" % e.code
        except Exception as e:  # noqa: BLE001
            last = str(e)[:150]
        time.sleep(5)
    return "ERR:" + str(last), b""

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
summ = {"fetched": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "problems": []}
st, b = get(BASE + "?sys=212&x=2100&funid=" + FUN)
if st != 200:
    summ["problems"].append("def %s" % st)
    json.dump(summ, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1)
gdef = json.loads(b.decode("utf-8-sig"))
regs, its = gdef["codName0"], gdef["codName1"]
maxym = int(gdef["maxym"])
summ.update(name=gdef["funname"], maxym=maxym, regions=len(regs), items=its)
miss = [x for x in ITEMS if x not in its]
if miss or gdef["fldName"][0] != "棟數_棟":
    summ["problems"].append("欄位變了 %s %s" % (miss, gdef["fldName"]))
    json.dump(summ, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1)
codlst1 = "".join("1" if x in ITEMS else "0" for x in its)
url = (BASE + "?sys=220&funid=%s&yynm=1&cycle=41&outmode=8&outmode2=8&fldlst=1%s&codlst0=%s&codlst1=%s&compmode=0&plus=0&ymf=8801&ymt=%d&outkind=1"
       % (FUN, "0" * (len(gdef["fldName"]) - 1), "1" * len(regs), codlst1, maxym))
st, b = get(url)
summ["url"] = url
if st != 200 or len(b) < 50000:
    summ["problems"].append("data %s %d" % (st, len(b)))
else:
    j = json.loads(b.decode("utf-8-sig"))
    summ.update(size=len(b), keys=list(j.keys()), rows=len(j.get("orgdata", [])), cols=len(j["orgdata"][0]) if j.get("orgdata") else 0, gentime=j.get("gentime"))
    j.pop("outdata", None)
    with gzip.GzipFile(os.path.join(out, "trans_raw.json.gz"), "wb", mtime=0) as f:
        f.write(json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
json.dump(summ, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False)[:1500])
sys.exit(1 if summ["problems"] else 0)
