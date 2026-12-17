#!/usr/bin/env python3
"""全台總覽:抓國泰房地產指數季報(國泰建設官網公開的 PDF)，轉成文字。
用法:python lvr/fetch_cathay.py out [季數=20]
輸出:out/text/<西元年>Q<季>.txt.gz(pdftotext -layout 的全文)、out/summary.json
清單來源:https://www.cathay-red.com.tw/tw/About/House(第 1、2 頁)。PDF 路徑不規則，一律從清單頁取。不存 PDF 本身。
"""
import datetime, gzip, json, os, re, subprocess, sys, time, urllib.request, urllib.error, urllib.parse
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
HOST = "https://www.cathay-red.com.tw"
LIST = [HOST + "/tw/About/House", HOST + "/tw/About/House?page=2"]

def get(url, tries=4):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-TW,zh;q=0.9"}), timeout=180) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = "HTTP %s" % e.code
        except Exception as e:  # noqa: BLE001
            last = str(e)[:150]
        time.sleep(6)
    return "ERR:" + str(last), b""

out = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].strip() else 20
os.makedirs(os.path.join(out, "text"), exist_ok=True)
summ = {"fetched": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "problems": [], "list": {}, "files": {}}
found = {}
for u in LIST:
    st, b = get(u)
    summ["list"][u] = [st, len(b)]
    if st != 200:
        summ["problems"].append("list %s %s" % (u, st))
        continue
    h = b.decode("utf-8", "replace")
    for m in re.finditer(r'href="([^"]*?(\d{3})report_Q([1-4])\.pdf)"', h, re.I):
        q = "%dQ%s" % (int(m.group(2)) + 1911, m.group(3))
        found.setdefault(q, urllib.parse.urljoin(HOST, m.group(1)))
qs = sorted(found)[-N:]
summ["found"] = len(found)
summ["latest"] = qs[-1] if qs else None
if len(found) < 40:
    summ["problems"].append("清單只有 %d 份" % len(found))
for q in qs:
    url = found[q]
    st, b = get(url)
    rec = {"url": url, "status": st, "pdf": len(b)}
    if st == 200 and b[:4] == b"%PDF":
        p = os.path.join(out, "tmp.pdf")
        open(p, "wb").write(b)
        r = subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True)
        t = r.stdout
        rec.update(text=len(t), pages=t.count(b"\f"), rc=r.returncode, hit=t.decode("utf-8", "replace").count("綜合評估"))
        if r.returncode == 0 and len(t) > 20000:
            with gzip.GzipFile(os.path.join(out, "text", q + ".txt.gz"), "wb", mtime=0) as f:
                f.write(t)
        else:
            summ["problems"].append("%s 文字太少 %d" % (q, len(t)))
        os.remove(p)
    else:
        summ["problems"].append("%s %s" % (q, st))
    summ["files"][q] = rec
    time.sleep(2)
json.dump(summ, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False)[:3000])
sys.exit(1 if summ["problems"] else 0)
