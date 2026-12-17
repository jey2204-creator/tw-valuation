#!/usr/bin/env python3
"""中國城市總覽頁:抓國家統計局每月「70 個大中城市商品住宅銷售價格變動情況」新聞稿(公開網頁)，以及中指研究院首頁的百城價格指數表。
用法:python lvr/fetch_cn.py out [起始年月，預設 201801]
輸出:out/cn_raw.json.gz({"nbs":{YYYYMM:{url,title,date,text}},"cih":{text}})、out/summary.json
網頁轉成以 | 分隔的純文字再存，解析在 build_cn.py 做。每個請求間隔 0.4 秒。
"""
import datetime, gzip, html, json, os, re, sys, time, urllib.request, urllib.error
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
LIST = "https://www.stats.gov.cn/sj/zxfb/"
CIH = "https://www.cih-index.com/"
out = sys.argv[1]
start = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else "201801"
os.makedirs(out, exist_ok=True)

def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}), timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, b""
            last = "HTTP %s" % e.code
        except Exception as e:  # noqa: BLE001
            last = str(e)[:150]
        time.sleep(4)
    return "ERR:" + str(last), b""

def to_text(b):
    t = b.decode("utf-8", "replace")
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", t, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "|", t)).replace("\u3000", " ").replace("\xa0", " ")
    return re.sub(r"\s*\|[\s|]*", "|", t)

summ = {"fetched": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "start": start, "problems": [], "listPages": 0}
found = {}
page = 0
while page < 120:
    url = LIST + ("index.html" if page == 0 else "index_%d.html" % page)
    st, b = get(url)
    if st != 200:
        if st != 404:
            summ["problems"].append("list %d %s" % (page, st))
        break
    summ["listPages"] += 1
    t = b.decode("utf-8", "replace")
    dates = []
    for m in re.finditer(r'href="(\./(\d{6})/t(\d{8})_\d+\.html)"[^>]*title=[\'"]([^\'"]*)[\'"]', t):
        dates.append(m.group(3))
        mm = re.search(r"(\d{4})年(\d{1,2})月份?70个大中城市", m.group(4))
        if mm:
            ym = "%s%02d" % (mm.group(1), int(mm.group(2)))
            found.setdefault(ym, {"url": LIST + m.group(1)[2:], "title": m.group(4), "date": m.group(3)})
    page += 1
    # 清單由新到舊;整頁都比起始年月早就停
    if dates and max(dates)[:6] < start:
        break
    time.sleep(0.4)
nbs = {}
for ym in sorted(found):
    if ym < start:
        continue
    st, b = get(found[ym]["url"])
    if st == 200 and len(b) > 20000:
        nbs[ym] = dict(found[ym], text=to_text(b))
    else:
        summ["problems"].append("release %s %s" % (ym, st))
    time.sleep(0.4)
ks = sorted(nbs)
summ["nbs"] = {"n": len(ks), "first": ks[0] if ks else None, "last": ks[-1] if ks else None}
# 月份要連續
miss = []
if ks:
    y, m = int(ks[0][:4]), int(ks[0][4:])
    while "%04d%02d" % (y, m) <= ks[-1]:
        if "%04d%02d" % (y, m) not in nbs:
            miss.append("%04d%02d" % (y, m))
        m += 1
        if m > 12:
            y, m = y + 1, 1
summ["nbs"]["miss"] = miss
if len(ks) < 24:
    summ["problems"].append("nbs 只有 %d 個月" % len(ks))
st, b = get(CIH)
cih = {}
if st == 200 and len(b) > 100000:
    cih = {"text": to_text(b)}
    summ["cih"] = len(cih["text"])
else:
    summ["cihProblem"] = str(st)  # 中指抓不到不算失敗(民間來源)，build 會沿用舊值
with gzip.GzipFile(os.path.join(out, "cn_raw.json.gz"), "wb", mtime=0) as f:
    f.write(json.dumps({"nbs": nbs, "cih": cih}, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
summ["ok"] = not summ["problems"]
json.dump(summ, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False))
sys.exit(0 if summ["ok"] else 1)
