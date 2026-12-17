#!/usr/bin/env python3
"""香港官方統計板:把 fetch_hk.py 的結果做成 data.js(window.HKD)與 geo.js(window.HKGEO)。
用法:python3 build_hk.py <資料夾(rvd.json.gz、lr.json.gz、district.json.gz、summary.json、tag.txt)> <輸出資料夾>
內建檢查，不過會印 problems 並以 1 結束(此時不可發布)。
"""
import csv, gzip, io, json, math, os, re, sys
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
rvd = json.load(gzip.open(os.path.join(src, "rvd.json.gz")))
lr = json.load(gzip.open(os.path.join(src, "lr.json.gz")))
gj = json.load(gzip.open(os.path.join(src, "district.json.gz")))
summ = json.load(open(os.path.join(src, "summary.json"), encoding="utf-8"))
tag = open(os.path.join(src, "tag.txt")).read().strip() if os.path.exists(os.path.join(src, "tag.txt")) else ""
problems = []

def rows(name):
    r = list(csv.reader(io.StringIO(rvd[name])))
    return [c.strip() for c in r[1]], [[c.strip() for c in x] for x in r[2:] if x and x[0].strip()]

def num(s):
    s = (s or "").replace(",", "").strip()
    if s in ("", "-", "NA", "n/a", "N/A", "n.a."):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return int(v) if v == int(v) else v

def ym(s):  # "01-1999" -> "1999-01"
    m, y = s.split("-")
    return "%s-%s" % (y, m)

def monthly(name):
    h, r = rows(name)
    months = [ym(x[0]) for x in r]
    # 月份必須連續
    for a, b in zip(months, months[1:]):
        ya, ma = map(int, a.split("-")); yb, mb = map(int, b.split("-"))
        if (yb * 12 + mb) - (ya * 12 + ma) != 1:
            problems.append("%s 月份不連續 %s→%s" % (name, a, b))
    cols = {}
    for i, c in enumerate(h):
        if i == 0 or c.endswith("- Remarks"):
            continue
        vals = [num(x[i]) if i < len(x) else None for x in r]
        fl = {}
        if i + 1 < len(h) and h[i + 1].endswith("- Remarks"):
            for j, x in enumerate(r):
                f = x[i + 1] if i + 1 < len(x) else ""
                if f:
                    fl[j] = f
        cols[c] = (vals, fl)
    return months, cols

REG = {"Hong Kong": "H", "Kowloon": "K", "New Territories": "N"}
def by_class_region(name):
    months, cols = monthly(name)
    d, fl = {}, {}
    for c in "ABCDE":
        d[c] = {}
        for rn, rk in REG.items():
            v, f = cols["Class %s %s" % (c, rn)]
            d[c][rk] = v
            if f:
                fl[c + rk] = f
    return months, d, fl

pm, price, pfl = by_class_region("1.2M.csv")
rm, rent, rfl = by_class_region("1.1M.csv")
if pm != rm:
    problems.append("售價與租金月份不一致")

IDXK = {"Class A": "A", "Class B": "B", "Class C": "C", "Class D": "D", "Class E": "E", "Classes A, B & C": "ABC", "Classes D & E": "DE", "All Classes": "All"}
def idx(name):
    months, cols = monthly(name)
    return months, {IDXK[k]: v[0] for k, v in cols.items() if k in IDXK}, {IDXK[k]: v[1] for k, v in cols.items() if k in IDXK and v[1]}
im, pidx, pidxf = idx("1.4M.csv")
im2, ridx, ridxf = idx("1.3M.csv")
if im != im2:
    problems.append("售價指數與租金指數月份不一致")
popm, popc = monthly("1.5M.csv")
pop = {"U": popc["Overall Urban"][0], "N": popc["Overall New Territories"][0], "All": popc["Overall All"][0]}
sm, sc = monthly("7.3.csv")
sales = {"pn": sc["Primary Sales Number"][0], "pv": sc["Primary Sales Consideration"][0], "sn": sc["Secondary Sales Number"][0], "sv": sc["Secondary Sales Consideration"][0]}

# ---- 土地註冊處
LRD = [("Hong Kong", "港島"), ("Kowloon", "九龍"), ("Tsuen Wan", "荃灣"), ("Tuen Mun", "屯門"), ("Yuen Long", "元朗"), ("North", "北區"), ("Tai Po", "大埔"), ("Shatin", "沙田"), ("Sai Kung", "西貢"), ("Island", "離島")]
lk = sorted(lr)
for a, b in zip(lk, lk[1:]):
    if (int(b[:4]) * 12 + int(b[4:])) - (int(a[:4]) * 12 + int(a[4:])) != 1:
        problems.append("土地註冊處月份不連續 %s→%s" % (a, b))
def band(desc):
    d = desc.lower()
    m = re.search(r"from ([\d.]+) million to less than ([\d.]+) million", d)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.search(r"less than ([\d.]+) million", d)
    if m:
        return 0.0, float(m.group(1))
    m = re.search(r"([\d.]+) million or (over|above)", d)
    if m:
        return float(m.group(1)), 1e9
    return None
BANDS = [(0, 2), (2, 3), (3, 5), (5, 10), (10, 1e9)]
L = {"dn": {n: [] for _, n in LRD}, "dv": {n: [] for _, n in LRD}, "res": [], "resv": [], "non": [], "nonv": [], "pn": [], "pv": [], "sn": [], "sv": [], "bands": [[] for _ in BANDS], "b20": []}
for k in lk:
    recs = lr[k]
    def find(pat):
        for r in recs:
            if re.search(pat, r["Description"].replace("forASP", "for ASP"), re.I):
                return num(str(r.get("Units"))), num(str(r.get("Consideration (nearest $ million)")))
        return None, None
    for en, zh in LRD:
        n, v = find(r"^Number of %s transactions for ASP building units" % en)
        if n is None:
            problems.append("土地註冊處 %s 缺 %s" % (k, zh))
        L["dn"][zh].append(n); L["dv"][zh].append(v)
    for key, pat in (("res", r"^Number of ASP for Residential"), ("non", r"^Number of ASP for Non-Residential"), ("p", r"^Number of Primary Sales"), ("s", r"^Number of Secondary Sales")):
        n, v = find(pat)
        if key in ("p", "s"):
            L[key + "n"].append(n); L[key + "v"].append(v)
        else:
            L[key].append(n); L[key + "v"].append(v)
    bs = [0] * len(BANDS); b20 = None; seen = False
    for r in recs:
        if "Range of Consideration" not in r["Description"]:
            continue
        b = band(r["Description"]); n = num(str(r.get("Units")))
        if b is None or n is None:
            continue
        seen = True
        for i, (lo, hi) in enumerate(BANDS):
            if b[0] >= lo and b[1] <= hi:
                bs[i] += n
                break
        else:
            problems.append("土地註冊處 %s 級距對不上 %s" % (k, r["Description"]))
        if b[0] >= 20:
            b20 = (b20 or 0) + n
    if seen and L["res"][-1] is not None and sum(bs) != L["res"][-1]:
        problems.append("土地註冊處 %s 級距合計 %d ≠ 住宅 %s" % (k, sum(bs), L["res"][-1]))
    for i in range(len(BANDS)):
        L["bands"][i].append(bs[i] if seen else None)
    L["b20"].append(b20)

# ---- 18 區
def norm(n):
    n = n.strip()
    return n if n in ("中西區", "東區", "南區", "北區") else re.sub("區$", "", n)
REGION = {"中西區": "H", "灣仔": "H", "東區": "H", "南區": "H", "油尖旺": "K", "深水埗": "K", "九龍城": "K", "黃大仙": "K", "觀塘": "K",
          "葵青": "N", "荃灣": "N", "屯門": "N", "元朗": "N", "北區": "N", "大埔": "N", "沙田": "N", "西貢": "N", "離島": "N"}
AGG = {"港島": "H", "九龍": "K", "新界": "N", "全港": "T"}
def yr(h):
    m = re.search(r"(\d{4})年", h)
    return int(m.group(1)) if m else None
D = {}
def put(name, key, val):
    D.setdefault(name, {})[key] = val
h, r = rows("Private_Dom_Stock_by_District_Chi.csv"); stockY = yr(h[1])
for x in r:
    put(norm(x[0]), "stock", [num(v) or 0 for v in x[1:7]])
h, r = rows("Dom_Stock_Completions_and_Vacancy_by_District_Chi.csv")
for x in r:
    put(norm(x[0]), "prev", num(x[1])); put(norm(x[0]), "vac", num(x[6])); put(norm(x[0]), "vacPct", num(x[7]))
h, r = rows("Dom_Completions_and_Forecast_Completions_by_District_Chi.csv"); compY = yr(h[1])
for x in r:
    put(norm(x[0]), "comp", [num(v) or 0 for v in x[1:7]])
h, r = rows("Dom_Forecast_Completions_by_Class_and_District_Chi.csv"); fcY = [yr(h[1]), yr(h[7])]
for x in r:
    put(norm(x[0]), "fc1", [num(v) or 0 for v in x[1:7]]); put(norm(x[0]), "fc2", [num(v) or 0 for v in x[7:13]])
dist = []
for n, reg in REGION.items():
    if n not in D or any(k not in D[n] for k in ("stock", "vac", "comp", "fc1", "fc2")):
        problems.append("18 區資料缺 %s" % n); continue
    dist.append(dict(D[n], name=n, region=reg))
aggs = {AGG[n]: D[n] for n in AGG if n in D}
if len(dist) == 18 and "T" in aggs:
    for key in ("stock", "comp", "fc1", "fc2"):
        s = sum(d[key][5] for d in dist)
        if abs(s - aggs["T"][key][5]) > 3:
            problems.append("18 區 %s 合計 %d ≠ 全港 %d" % (key, s, aggs["T"][key][5]))

# ---- 年度
def annual(name):
    h, r = rows(name)
    return h, r
h, r = annual("Private_Domestic-Completions.csv")
ann = {"years": [int(x[0]) for x in r], "comp": [num(x[11]) for x in r], "compNote": (r[-1][12] if len(r[-1]) > 12 else "")}
def col_by_year(name, ci):
    h, r = annual(name); d = {int(x[0]): num(x[ci]) for x in r}
    return [d.get(y) for y in ann["years"]]
ann["stock"] = col_by_year("Private_Domestic-Stock.csv", 6)
ann["vac"] = col_by_year("Private_Domestic-Vacancy.csv", 11)
ann["vacPct"] = [None if v is None else round(v * 100, 1) for v in col_by_year("Private_Domestic-Vacancy.csv", 12)]
ann["take"] = col_by_year("Private_Domestic-Take-up.csv", 3)

# ---- 檢查
def last(a):
    return next(v for v in reversed(a) if v is not None)
if len(pm) < 320 or pm[0] != "1999-01": problems.append("售價月數 %d" % len(pm))
if len(im) < 400: problems.append("指數月數 %d" % len(im))
if len(sm) < 290: problems.append("成交月數 %d" % len(sm))
if len(lk) < 70: problems.append("土地註冊處月數 %d" % len(lk))
for c in "ABC":
    for rk in "HKN":
        v = last(price[c][rk])
        if not 60000 <= v <= 400000: problems.append("售價 %s%s 最新值 %s 不合理" % (c, rk, v))
        v = last(rent[c][rk])
        if not 150 <= v <= 900: problems.append("租金 %s%s 最新值 %s 不合理" % (c, rk, v))
if not 150 <= last(pidx["All"]) <= 600: problems.append("售價指數最新值不合理")
if not 1500 <= (sales["pn"][-1] or 0) + (sales["sn"][-1] or 0) <= 30000: problems.append("最新月成交宗數不合理")
if not 1.0e6 <= aggs.get("T", {}).get("stock", [0] * 6)[5] <= 2.0e6: problems.append("全港存量不合理")

HKD = {
    "fetched": summ.get("fetched"), "tag": tag,
    "pm0": pm[0], "pn": len(pm), "price": price, "rent": rent, "pfl": pfl, "rfl": rfl,
    "im0": im[0], "in": len(im), "pidx": pidx, "ridx": ridx, "pidxf": pidxf.get("All", {}),
    "popm0": popm[0], "pop": pop,
    "sm0": sm[0], "sales": sales,
    "lm0": "%s-%s" % (lk[0][:4], lk[0][4:]), "ln": len(lk), "lr": L, "lrd": [n for _, n in LRD],
    "dist": dist, "agg": aggs, "stockY": stockY, "compY": compY, "fcY": fcY, "ann": ann,
}
js = "window.HKD=" + json.dumps(HKD, ensure_ascii=False, separators=(",", ":")) + ";\n"
open(os.path.join(out, "data.js"), "w", encoding="utf-8").write(js)

# ---- 地圖:18 區輪廓(等距圓柱投影，依緯度修正)，Douglas-Peucker 簡化，去掉很小的島
feats = gj["features"]
def rings(g):
    if g["type"] == "Polygon":
        return [g["coordinates"][0]]
    return [p[0] for p in g["coordinates"]]
allpt = [pt for f in feats for rg in rings(f["geometry"]) for pt in rg]
x0 = min(p[0] for p in allpt); x1 = max(p[0] for p in allpt); y0 = min(p[1] for p in allpt); y1 = max(p[1] for p in allpt)
kx = math.cos(math.radians((y0 + y1) / 2)); W = 800.0; sc = (W - 20) / ((x1 - x0) * kx); H = (y1 - y0) * sc + 20
def proj(p):
    return ((p[0] - x0) * kx * sc + 10, (y1 - p[1]) * sc + 10)
def dp(pts, eps):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts) - 1)]
    while st:
        a, b = st.pop(); ax, ay = pts[a]; bx, by = pts[b]; dx, dy = bx - ax, by - ay; n2 = dx * dx + dy * dy; md, mi = 0, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            if n2 == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / n2)); d = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if d > md:
                md, mi = d, i
        if md > eps:
            keep[mi] = True; st.append((a, mi)); st.append((mi, b))
    return [p for p, k in zip(pts, keep) if k]
def area(pts):
    return abs(sum(pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1] for i in range(len(pts) - 1))) / 2
G = []
for f in feats:
    name = norm(f["properties"]["地區"]); parts = []
    for rg in rings(f["geometry"]):
        pts = [proj(p) for p in rg]
        if area(pts) < 6:
            continue
        s = dp(pts, 0.35)
        if len(s) >= 4:
            parts.append(s)
    parts.sort(key=area, reverse=True)
    big = parts[0]; A = area(big)
    cx = sum((big[i][0] + big[i + 1][0]) * (big[i][0] * big[i + 1][1] - big[i + 1][0] * big[i][1]) for i in range(len(big) - 1)) / (6 * A)
    cy = sum((big[i][1] + big[i + 1][1]) * (big[i][0] * big[i + 1][1] - big[i + 1][0] * big[i][1]) for i in range(len(big) - 1)) / (6 * A)
    # 多邊形方向可能使有號面積為負
    sa = sum(big[i][0] * big[i + 1][1] - big[i + 1][0] * big[i][1] for i in range(len(big) - 1)) / 2
    if sa < 0:
        cx, cy = -cx, -cy
    d = "".join("M" + "L".join("%.1f,%.1f" % p for p in s[:-1]) + "Z" for s in parts)
    G.append({"name": name, "en": f["properties"]["District"].replace(" District", ""), "region": REGION.get(name), "d": d, "c": [round(cx, 1), round(cy, 1)], "a": round(A)})
    if name not in REGION:
        problems.append("界線檔有不認得的區 %s" % name)
if len(G) != 18:
    problems.append("界線檔 %d 區" % len(G))
open(os.path.join(out, "geo.js"), "w", encoding="utf-8").write("window.HKGEO=" + json.dumps({"w": int(W), "h": round(H), "areas": G}, ensure_ascii=False, separators=(",", ":")) + ";\n")

chk = {"ok": not problems, "problems": problems, "tag": tag, "fetched": summ.get("fetched"),
       "price": [pm[0], pm[-1], len(pm)], "index": [im[0], im[-1], len(im)], "sales": [sm[0], sm[-1], len(sm)], "lr": [lk[0], lk[-1], len(lk)],
       "pidxAllLast": last(pidx["All"]), "priceA_last_final": None, "stockTotal": aggs.get("T", {}).get("stock", [None] * 6)[5],
       "fc": [fcY, aggs.get("T", {}).get("fc1", [None] * 6)[5], aggs.get("T", {}).get("fc2", [None] * 6)[5]],
       "sizes": {"data.js": len(js.encode()), "geo.js": os.path.getsize(os.path.join(out, "geo.js"))}}
json.dump(chk, open(os.path.join(out, "check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(chk, ensure_ascii=False))
sys.exit(0 if chk["ok"] else 1)
