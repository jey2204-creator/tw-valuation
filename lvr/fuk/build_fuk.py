#!/usr/bin/env python3
"""福岡行情板:把國交省「不動産情報ライブラリ」下載的 CSV(福岡県、Shift-JIS 或 UTF-8)轉成 data.js 與 geo.js。
用法:python3 build_fuk.py <CSV> <區界 geojson 資料夾(40131.json…)> <輸出資料夾>
只留福岡市 7 區;只留中古マンション等、宅地(土地と建物)、宅地(土地)。
data.js:window.FKD = {meta, wards, towns, stations, structs, layouts, plans, notes, q0, rec:[...]}
rec 每筆 = [類型 0公寓1透天2土地, 來源 0取引1成約, 區, 町, 車站(-1), 步行分(-1), 總價萬円, 面積㎡, 延床㎡(-1), 建築年(-1), 構造, 格局, 季序, 都市計畫, 事情, 改裝 0無資料1未改2已改]
"""
import csv, json, math, os, re, sys, unicodedata, collections

src, geodir, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(outdir, exist_ok=True)
raw = open(src, "rb").read()
try:
    text = raw.decode("utf-8")
except UnicodeDecodeError:
    text = raw.decode("cp932")
rows = list(csv.DictReader(text.splitlines()))
N = lambda s: unicodedata.normalize("NFKC", s or "").strip()

WARDS = [("40131", "東區"), ("40132", "博多區"), ("40133", "中央區"), ("40134", "南區"), ("40135", "西區"), ("40136", "城南區"), ("40137", "早良區")]
wi = {c: i for i, (c, _) in enumerate(WARDS)}
KIND = {"中古マンション等": 0, "宅地(土地と建物)": 1, "宅地(土地)": 2}
SRC = {"不動産取引価格情報": 0, "成約価格情報": 1}
Q0 = 2005 * 4 + 2  # 2005 第 3 季 = 0

class Idx:
    def __init__(s): s.l, s.m = [], {}
    def __call__(s, v):
        if v not in s.m: s.m[v] = len(s.l); s.l.append(v)
        return s.m[v]
towns, stations, structs, layouts, plans, notes = Idx(), Idx(), Idx(), Idx(), Idx(), Idx()
structs(""); layouts(""); plans(""); notes("")

def num(s):
    s = N(s).replace(",", "")
    m = re.match(r"^([\d.]+)", s)
    return float(m.group(1)) if m else None
def walk(s):
    s = N(s)
    if not s: return -1
    if s.isdigit(): return int(s)
    return {"30分~60分": 45, "1H~1H30": 75, "1H30~2H": 105, "2H~": 120}.get(s.replace("～", "~"), -1)
def year(s):
    s = N(s)
    if not s: return -1
    if "戦前" in s: return 1945
    m = re.match(r"(\d{4})", s)
    return int(m.group(1)) if m else -1
def quarter(s):
    m = re.match(r"(\d{4})年第(\d)四半期", N(s))
    return int(m.group(1)) * 4 + int(m.group(2)) - 1 - Q0

rec, skipped = [], collections.Counter()
for r in rows:
    c = r["市区町村コード"]
    if c not in wi: continue
    k = KIND.get(N(r["種類"]))
    if k is None: skipped["其他類型"] += 1; continue
    s = SRC[N(r["価格情報区分"])]
    price = num(r["取引価格(総額)"] if "取引価格(総額)" in r else r["取引価格（総額）"])
    area = num(r["面積（㎡）"])
    if not price or not area: skipped["沒價格或面積"] += 1; continue
    fl = num(r["延床面積（㎡）"])
    st = N(r["最寄駅：名称"])
    note = N(r["取引の事情等"])
    reno = {"": 0, "未改装": 1, "改装済み": 2}.get(N(r["改装"]), 0)
    rec.append([k, s, wi[c], towns(N(r["地区名"]) or "(未標示)"), stations(st) if st else -1, walk(r["最寄駅：距離（分）"]),
                round(price / 10000, 1) if price < 1e6 else int(round(price / 10000)), area, fl if fl else -1, year(r["建築年"]),
                structs(N(r["建物の構造"])), layouts(N(r["間取り"])), quarter(r["取引時期"]), plans(N(r["都市計画"])), notes(note), reno])
for x in rec:
    if x[7] == int(x[7]): x[7] = int(x[7])
    if x[8] != -1 and x[8] == int(x[8]): x[8] = int(x[8])
rec.sort(key=lambda x: (-x[12], x[2], x[3]))
qmax = max(x[12] for x in rec)
qn = lambda q: "%d Q%d" % ((q + Q0) // 4, (q + Q0) % 4 + 1)

# 每個町屬於哪一區(町名在不同區可能重複，所以町的 key 用「區|町」比較安全)
town_ward = collections.defaultdict(collections.Counter)
for x in rec: town_ward[x[3]][x[2]] += 1
dup = [towns.l[t] for t, c in town_ward.items() if len(c) > 1]

meta = {"rows": len(rec), "q0": "2005 Q3", "qmax": qmax, "qmaxName": qn(qmax), "skipped": dict(skipped), "dupTowns": dup,
        "kinds": dict(collections.Counter("公寓透天土地"[x[0] * 2:x[0] * 2 + 2] for x in rec)),
        "src": dict(collections.Counter(("取引", "成約")[x[1]] for x in rec))}
data = {"meta": meta, "wards": [n for _, n in WARDS], "towns": towns.l, "stations": stations.l, "structs": structs.l,
        "layouts": layouts.l, "plans": plans.l, "notes": notes.l, "rec": rec}
js = "window.FKD=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
open(os.path.join(outdir, "data.js"), "w", encoding="utf-8").write(js)

# ---- 區界:投影到 800 寬的畫布，簡化，去掉離本島很遠的小島(小呂島)
lat0 = 33.58
kx = math.cos(math.radians(lat0))
def proj(p): return (p[0] * kx, -p[1])
def dp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-12
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * (pts[i][0] - a[0]) - dx * (pts[i][1] - a[1])) / L
        if d > dmax: dmax, idx = d, i
    if dmax > eps: return dp(pts[:idx + 1], eps)[:-1] + dp(pts[idx:], eps)
    return [a, b]
def ring_area(p): return abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) / 2
shapes = []
for c, n in WARDS:
    g = json.load(open(os.path.join(geodir, c + ".json"), encoding="utf-8"))["features"][0]["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    rings = [[proj(p) for p in ring] for poly in polys for ring in poly]
    rings = [r for r in rings if not (min(p[1] for p in r) < -33.80)]  # 小呂島(北緯 33.87)太遠，不畫
    shapes.append(rings)
allp = [p for s in shapes for r in s for p in r]
x0, x1 = min(p[0] for p in allp), max(p[0] for p in allp)
y0, y1 = min(p[1] for p in allp), max(p[1] for p in allp)
W = 800; sc = W / (x1 - x0); H = round((y1 - y0) * sc)
geo = {"w": W, "h": H, "wards": []}
for i, rings in enumerate(shapes):
    big = max(ring_area(r) for r in rings)
    d, cx, cy, ca = [], 0, 0, 0
    for r in rings:
        a = ring_area(r)
        if a < big * 0.0004: continue  # 太小的礁岩不畫
        q = [((p[0] - x0) * sc, (p[1] - y0) * sc) for p in r]
        far = max(range(len(q)), key=lambda j: (q[j][0] - q[0][0]) ** 2 + (q[j][1] - q[0][1]) ** 2)
        q = dp(q[:far + 1], 0.6)[:-1] + dp(q[far:], 0.6)
        if len(q) < 4: continue
        d.append("M" + "L".join("%.1f,%.1f" % p for p in q) + "Z")
        if a == big:
            for p in q: cx += p[0]; cy += p[1]
            ca = len(q)
    geo["wards"].append({"name": WARDS[i][1], "d": "".join(d), "cx": round(cx / max(ca,1), 1), "cy": round(cy / max(ca,1), 1)})
open(os.path.join(outdir, "geo.js"), "w", encoding="utf-8").write("window.FKGEO=" + json.dumps(geo, ensure_ascii=False, separators=(",", ":")) + ";\n")

# ---- 檢查
chk = {"rows": len(rec), "qmax": qn(qmax), "towns": len(towns.l), "stations": len(stations.l), "geoH": H,
       "geoLen": [len(w["d"]) for w in geo["wards"]], "dupTowns": len(dup)}
ok = len(rec) > 50000 and qmax >= 80 and all(chk["geoLen"])
# 抽查:最近 4 季(成約＋取引)中古公寓 福岡市 ㎡單價中位數
last = [x[6] * 10000 / x[7] for x in rec if x[0] == 0 and x[12] > qmax - 4 and x[14] == 0]
last.sort(); chk["mansionMedianYenPerM2_last4q"] = round(last[len(last) // 2]); chk["mansionN_last4q"] = len(last)
json.dump(chk, open(os.path.join(outdir, "check.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(chk, ensure_ascii=False))
print("data.js", os.path.getsize(os.path.join(outdir, "data.js")), "geo.js", os.path.getsize(os.path.join(outdir, "geo.js")))
sys.exit(0 if ok else 1)
