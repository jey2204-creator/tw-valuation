#!/usr/bin/env python3
"""全台總覽:抓內政部不動產資訊平台「待售新成屋」統計(縣市＋鄉鎮市區，每季)。
來源:https://pip.moi.gov.tw/Publicize/Info/E1040 的查詢表單(POST 回 CSV)。
  現行方法 F01=DataGroup4, F02=<季，如 114Q4>, F03=<縣市代碼>          (109Q1 起)
  原方法   F01=DataGroup2, F02=<年 3 碼>, F03=<季 1～4>, F04=<縣市代碼>  (99Q2～109Q4)
用法:python lvr/fetch_moi_surplus.py out
輸出:out/surplus_raw.json.gz、out/summary.json
"""
import datetime, gzip, http.cookiejar, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
URL = "https://pip.moi.gov.tw/Publicize/Info/E1040"
OLD_FROM, OLD_TO = 99, 109

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
summ = {"fetched": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "problems": []}
def done(code):
    json.dump(summ, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False)[:2000])
    sys.exit(code)

op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
H = {"User-Agent": UA, "Accept-Language": "zh-TW,zh;q=0.9"}
def page():
    last = None
    for _ in range(4):
        try:
            with op.open(urllib.request.Request(URL, headers=H), timeout=90) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = str(e)[:200]
            time.sleep(6)
    summ["problems"].append("page " + str(last))
    done(1)
html = page()
m = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html)
if not m:
    m = re.search(r'value="([^"]+)"[^>]*name="__RequestVerificationToken"', html)
if not m:
    summ["problems"].append("找不到 token")
    summ["debug"] = {"len": len(html), "head": re.sub(r"\s+", " ", html)[:600], "has": "RequestVerificationToken" in html}
    done(1)
TOK = m.group(1)
def sel(sid):
    s = re.search(r'<select[^>]*id="%s"[^>]*>(.*?)</select>' % sid, html, re.S)
    return re.findall(r'<option[^>]*value="([^"]*)"[^>]*>\s*([^<]*?)\s*</option>', s.group(1)) if s else []
quarters = sorted(v for v, _ in sel("q6_ddate_sel") if re.fullmatch(r"\d{3}Q[1-4]", v))
cities = [(v, t) for v, t in sel("q6_city_sel") if v]
if len(quarters) < 20 or len(cities) != 23:
    summ["problems"].append("選單變了 季%d 縣市%d" % (len(quarters), len(cities)))
    done(1)
summ.update(quarters=[quarters[0], quarters[-1], len(quarters)], cities=len(cities))

def post(form):
    body = urllib.parse.urlencode({"F01": "", "F02": "", "F03": "", "F04": "", "F05": "", "F06": "", **form, "__RequestVerificationToken": TOK}).encode()
    last = None
    for i in range(4):
        try:
            rq = urllib.request.Request(URL, data=body, headers={**H, "Content-Type": "application/x-www-form-urlencoded", "Referer": URL, "Origin": "https://pip.moi.gov.tw"})
            with op.open(rq, timeout=90) as r:
                ct = r.headers.get("Content-Type", "")
                b = r.read()
                if "csv" in ct:
                    return b.decode("utf-8-sig", "replace")
                last = "非 CSV %s %d" % (ct, len(b))
        except Exception as e:  # noqa: BLE001
            last = str(e)[:150]
        time.sleep(3 + 3 * i)
    return "ERR:" + str(last)

jobs = [("new", q, c, {"F01": "DataGroup4", "F02": q, "F03": c}) for q in quarters for c, _ in cities]
for y in range(OLD_FROM, OLD_TO + 1):
    for k in range(1, 5):
        for c, _ in cities:
            jobs.append(("old", "%dQ%d" % (y, k), c, {"F01": "DataGroup2", "F02": "%03d" % y, "F03": str(k), "F04": c}))
res = {"new": {}, "old": {}}
err = []
def run(j):
    return j, post(j[3])
with ThreadPoolExecutor(4) as ex:
    for j, t in ex.map(run, jobs):
        if t.startswith("ERR:"):
            err.append("%s %s %s %s" % (j[0], j[1], j[2], t[:80]))
        else:
            res[j[0]].setdefault(j[1], {})[j[2]] = t
summ.update(requests=len(jobs), errors=len(err), new=len(res["new"]), old=len(res["old"]))
if err:
    summ["problems"].append("失敗 %d:%s" % (len(err), err[:5]))
res["cities"] = cities
with gzip.GzipFile(os.path.join(out, "surplus_raw.json.gz"), "wb", mtime=0) as f:
    f.write(json.dumps(res, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
done(1 if summ["problems"] else 0)
