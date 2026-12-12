#!/usr/bin/env python3
"""河內行情板地圖：OSM 歷史界線 2025-06-01（舊制郡、坊，osm_wards.json.gz）＋OSM（湖、河、主要道路）→ geo.js。
用法：python3 build_geo_hanoi.py <raw 資料夾> <data.js> <輸出 geo.js>
座標：x=(經度−LON0)×cos(21.03°)×K＋PAD；y=(LAT1−緯度)×K＋PAD（K 使寬度約 800）。
"""
import gzip, json, math, sys, unicodedata, re
from shapely.geometry import shape, Polygon, MultiPolygon, LineString, MultiLineString, box
from shapely.ops import unary_union, linemerge, polygonize

raw, datajs, outfn = sys.argv[1:4]
B = json.loads(open(datajs, encoding="utf-8").read()[len("window.BUILTIN="):-1])
D12 = B["dict"]["d"]; WL = B["dict"]["w"]
ns = lambda s: unicodedata.normalize("NFC", s).replace(" ", "").lower().replace("oà", "òa").replace("uỵ", "ụy").replace("uý", "úy")
ALIAS = {}

# 郡、坊界：OSM 歷史資料(2025-06-01，7 月行政區重劃前)；relation 的 outer way 組成多邊形
STRIP = lambda n: re.sub(r"^(Quận|Huyện|Thị xã|Phường|Xã|Thị trấn)\s+", "", n).replace("–", "-")
def relpoly(e):
    outer = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in e["members"] if m.get("role") != "inner" and len(m["geometry"]) >= 2]
    ps = list(polygonize(unary_union(outer))) if outer else []
    return unary_union(ps).buffer(0) if ps else None
wj0 = json.load(gzip.open(raw + "/osm_wards.json.gz", "rt", encoding="utf-8"))
dn = {ns(d[0]): i for i, d in enumerate(D12)}
dg, wraw = {}, []
for e in wj0["elements"]:
    t = e.get("tags", {}); g = relpoly(e)
    if g is None or g.is_empty:
        continue
    nm = STRIP(t.get("name", ""))
    if t.get("admin_level") == "6":
        if ns(nm) in dn:
            dg[dn[ns(nm)]] = g
    else:
        wraw.append((nm, g))
assert len(dg) == 12, sorted(dg)
city = unary_union(list(dg.values()))
minx, miny, maxx, maxy = city.bounds
COS = math.cos(math.radians(21.03)); PAD = 10
K = 800 / ((maxx - minx) * COS)
W = 800 + PAD * 2; H = round((maxy - miny) * K) + PAD * 2
px = lambda lon, lat: (round((lon - minx) * COS * K + PAD, 1), round((maxy - lat) * K + PAD, 1))


def ring(co):
    pts = [px(x, y) for x, y in co]
    o, last = [], None
    for p in pts:
        if p != last:
            o.append(p); last = p
    return o


def path(g, closed=True):
    s = []
    geoms = getattr(g, "geoms", [g])
    for q in geoms:
        if q.is_empty:
            continue
        rings = [q.exterior] + list(q.interiors) if isinstance(q, Polygon) else [q]
        for r in rings:
            pts = ring(r.coords)
            if len(pts) < (3 if closed else 2):
                continue
            s.append("M" + "L".join("%g,%g" % p for p in pts) + ("Z" if closed else ""))
    return "".join(s)


def cen(g):
    p = g.representative_point() if not g.contains(g.centroid) else g.centroid
    return px(p.x, p.y)


def bb(g):
    a = px(g.bounds[0], g.bounds[3]); b = px(g.bounds[2], g.bounds[1])
    return [a[0], a[1], b[0], b[1]]


TOL = 0.00004
towns = []
for i in range(12):
    g = dg[i].simplify(TOL, preserve_topology=True)
    c = cen(dg[i])
    towns.append({"i": i, "p": path(g), "c": c, "b": bb(dg[i]), "km2": round(dg[i].area * 111.32 * 111.32 * COS, 1)})

# 坊：資料字典的坊名 → GADM 多邊形
wkey = {}
for wi, w in enumerate(WL):
    if w:
        k = ns(w[1]); wkey[(w[0], ALIAS.get(k, k))] = wkey.get((w[0], ALIAS.get(k, k)), []) + [wi]
wards, miss, used = [], [], set()
for nm0, g0 in wraw:
    rp = g0.representative_point()
    d = next((i for i in range(12) if dg[i].contains(rp)), None)
    if d is None:
        continue
    nm = ns(nm0)
    ids = wkey.get((d, nm), [])
    used.add((d, nm))
    g = g0.simplify(0.00004, preserve_topology=True)
    wards.append({"d": d, "n": WL[ids[0]][1] if ids else nm0, "w": ids, "p": path(g), "c": cen(g0), "b": bb(g0)})
for k, ids in wkey.items():
    if k not in used:
        miss.append([D12[k[0]][0], [WL[i][1] for i in ids]])

# 水域
wj = json.load(gzip.open(raw + "/osm_water.json.gz", "rt", encoding="utf-8"))
clipbox = box(minx - 0.01, miny - 0.01, maxx + 0.01, maxy + 0.01)
polys = []
for e in wj["elements"]:
    tg = e.get("tags", {})
    try:
        if e["type"] == "way":
            co = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
            if len(co) >= 4 and co[0] == co[-1]:
                polys.append((Polygon(co).buffer(0), tg))
        else:
            outer = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in e.get("members", [])
                     if m.get("type") == "way" and m.get("role") != "inner" and m.get("geometry") and len(m["geometry"]) >= 2]
            inner = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in e.get("members", [])
                     if m.get("type") == "way" and m.get("role") == "inner" and m.get("geometry") and len(m["geometry"]) >= 2]
            ps = list(polygonize(unary_union(outer))) if outer else []
            if ps:
                g = unary_union(ps)
                hs = list(polygonize(unary_union(inner))) if inner else []
                if hs:
                    g = g.difference(unary_union(hs))
                polys.append((g.buffer(0), tg))
    except Exception as ex:  # noqa: BLE001
        print("water skip", e.get("id"), ex)
HA = 111.32 * 111.32 * COS * 100  # 度² → 公頃
big, named = [], []
for g, tg in polys:
    g = g.intersection(clipbox)
    if g.is_empty:
        continue
    ha = g.area * HA
    nm = tg.get("name", "")
    isriver = tg.get("water") in ("river", "canal") or tg.get("waterway") == "riverbank"
    if ha >= 4 or (isriver and ha >= 1) or "Hoàn Kiếm" in nm or "Gươm" in nm:
        big.append(g)
        if nm and ha >= 12 or "Hoàn Kiếm" in nm or "Gươm" in nm:
            named.append((nm, ha, g))
water = unary_union(big).simplify(0.00012, preserve_topology=True)
# 水域標籤：固定座標（經度, 緯度），只在該點確實落在水域時才標
WLAB = [[105.8525, 21.0287, "還劍湖", "Hồ Hoàn Kiếm"], [105.8190, 21.0545, "西湖", "Hồ Tây"], 
        [105.8385, 21.0460, "竹帛湖", "Hồ Trúc Bạch"], [105.8330, 20.9640, "靈潭湖", "Hồ Linh Đàm"], [105.8560, 20.9690, "安所湖", "Hồ Yên Sở"],
        [105.8440, 21.0100, "七畝湖", "Hồ Bảy Mẫu"]]
from shapely.geometry import Point
wall = unary_union(big)
wl = []
# 紅河：在緯度 21.045 的橫線上找還劍湖以東最寬的一段水面，標在中點
_seg = wall.intersection(LineString([(105.855, 21.045), (105.93, 21.045)]))
_segs = [q for q in getattr(_seg, "geoms", [_seg]) if q.geom_type == "LineString" and q.length > 0]
if _segs:
    _q = max(_segs, key=lambda q: q.length); _c = px(_q.centroid.x, _q.centroid.y); wl.append([_c[0], _c[1], "紅河", "Sông Hồng"])
for lon, lat, z, nm in WLAB:
    ok = wall.buffer(0.0006).contains(Point(lon, lat))
    print("water label", z, "in water:", ok)
    if ok:
        c = px(lon, lat); wl.append([c[0], c[1], z, nm])

# 道路
rj = json.load(gzip.open(raw + "/osm_roads.json.gz", "rt", encoding="utf-8"))
hull = city.buffer(0.004)
CL = {"motorway": 0, "trunk": 0, "primary": 1, "secondary": 2}
grp = {}
for e in rj["elements"]:
    c = CL.get(e.get("tags", {}).get("highway"))
    co = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
    if c is None or len(co) < 2:
        continue
    grp.setdefault((c, e["tags"].get("name", "")), []).append(LineString(co))
roads = [[], [], []]; rnames = {}
for (c, nm), ls in grp.items():
    m = linemerge(unary_union(ls)) if len(ls) > 1 else ls[0]
    m = m.intersection(hull)
    if m.is_empty:
        continue
    m = m.simplify(0.00012 if c < 2 else 0.00018, preserve_topology=False)
    parts = [q for q in getattr(m, "geoms", [m]) if isinstance(q, LineString) and q.length > 0.0008]
    if not parts:
        continue
    roads[c].append(path(MultiLineString(parts), closed=False))
    L = sum(q.length for q in parts)
    if nm and c < 2 and L > 0.02:
        q = max(parts, key=lambda q: q.length); p = q.interpolate(0.5, normalized=True)
        rnames[nm] = [*px(p.x, p.y), nm, c, round(L * 111, 1)]
rl = sorted(rnames.values(), key=lambda x: -x[4])[:40]

geo = {"w": W, "h": H, "proj": {"lon0": minx, "lat1": maxy, "cos": COS, "k": K, "pad": PAD},
       "towns": towns, "wards": wards, "water": path(water), "wlab": wl,
       "roads": ["".join(r) for r in roads], "rlab": [r[:4] for r in rl],
       "src": {"bound": "OSM 2025-06-01", "osm": rj.get("osm3s", {}).get("timestamp_osm_base", "")[:10]}}
txt = "window.GEO=" + json.dumps(geo, ensure_ascii=False, separators=(",", ":")) + ";"
open(outfn, "w", encoding="utf-8").write(txt)
print("geo.js", round(len(txt.encode()) / 1024), "KB  canvas", W, H, "towns", len(towns), "wards", len(wards),
      "wards with data", sum(1 for w in wards if w["w"]), "water labels", [x[2] for x in wl], "roads", [len(r) for r in roads], "rlab", len(rl))
print("data wards without polygon:", miss)
print("sizes KB: towns", sum(len(t["p"]) for t in towns) // 1024, "wards", sum(len(t["p"]) for t in wards) // 1024, "water", len(geo["water"]) // 1024, "roads", [len(r) // 1024 for r in geo["roads"]])
