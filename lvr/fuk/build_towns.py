#!/usr/bin/env python3
"""福岡行情板:e-Stat 2020 小地域界線(丁目)→ 合併成「町」→ towns.js(window.FKTOWN)。
用法:python3 build_towns.py <e-Stat shp 資料夾(底下 estat_401xx/*.shp)> <data.js> <輸出資料夾>
- 町名正規化:NFKC、去掉「大字」與「X丁目」、ヶ→ケ、檜→桧、中洲→中州(成交資料與界線寫法不同)。
- 去掉水面(HCODE 8154)與小呂島;投影成 1000 寬的畫布;每個町合併後簡化。
- 輸出每個町:w 區、n 名稱、t 對到的 FKD.towns 索引、d 路徑、c 中心點;另有 7 區外框 wd。
"""
import glob, json, math, os, re, sys, unicodedata, collections
import shapefile
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

shpdir, datajs, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
WI = {"131": 0, "132": 1, "133": 2, "134": 3, "135": 4, "136": 5, "137": 6}
def key(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"^大字", "", s)
    s = re.sub(r"[一二三四五六七八九十]+丁目$", "", s)
    return s.replace("ヶ", "ケ").replace("檜", "桧").replace("中洲", "中州")

D = json.loads(open(datajs, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
cnt = collections.Counter((x[2], x[3]) for x in D["rec"])

geo = collections.defaultdict(list); disp = {}
lat0 = 33.58; kx = math.cos(math.radians(lat0))
for f in sorted(glob.glob(os.path.join(shpdir, "*", "*.shp"))):
    r = shapefile.Reader(f, encoding="cp932")
    for sr in r.iterShapeRecords():
        rec = sr.record
        if rec["HCODE"] == 8154: continue
        g = shape(sr.shape.__geo_interface__)
        if g.is_empty or g.centroid.y > 33.80: continue  # 小呂島
        g = affinity.scale(g, xfact=kx, yfact=-1, origin=(0, 0))
        k = (WI[rec["CITY"]], key(rec["S_NAME"]))
        geo[k].append(g.buffer(0))
        nm = unicodedata.normalize("NFKC", rec["S_NAME"] or "")
        disp.setdefault(k, re.sub(r"^大字", "", re.sub(r"[一二三四五六七八九十]+丁目$", "", nm)))

towns = {k: unary_union(v) for k, v in geo.items() if k[1]}
allg = unary_union(list(towns.values()))
x0, y0, x1, y1 = allg.bounds
W = 1000; sc = W / (x1 - x0); H = round((y1 - y0) * sc)
def tr(g): return affinity.scale(affinity.translate(g, -x0, -y0), xfact=sc, yfact=sc, origin=(0, 0))
def path(g, tol):
    g = tr(g).simplify(tol, preserve_topology=True)
    polys = [g] if isinstance(g, Polygon) else [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]
    out = []
    for p in polys:
        if p.area < 4: continue
        for ring in [p.exterior] + list(p.interiors):
            cs = list(ring.coords)[:-1]
            if len(cs) < 3: continue
            out.append("M" + "L".join("%.1f,%.1f" % c for c in cs) + "Z")
    return "".join(out)

# FKD 町 → 界線 key
tk = {}
for (w, t), n in cnt.items():
    tk[(w, t)] = (w, key(D["towns"][t]))
match = collections.defaultdict(list)
for (w, t), k in tk.items():
    if k in towns: match[k].append(t)

out = []
for k, g in sorted(towns.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    d = path(g, 0.7)
    if not d: continue
    c = tr(g).representative_point()
    out.append({"w": k[0], "n": disp[k], "t": sorted(match.get(k, [])), "d": d, "c": [round(c.x, 1), round(c.y, 1)], "s": round(math.sqrt(tr(g).area), 1)})
wd = []
for w in range(7):
    gw = unary_union([g for k, g in towns.items() if k[0] == w])
    b = tr(gw).bounds
    wd.append({"d": path(gw, 1.2), "b": [round(v, 1) for v in b]})

hit = sum(n for (w, t), n in cnt.items() if tk[(w, t)] in towns); tot = sum(cnt.values())
miss = sorted(((n, D["wards"][w] + " " + D["towns"][t]) for (w, t), n in cnt.items() if tk[(w, t)] not in towns), reverse=True)
res = {"w": W, "h": H, "towns": out, "wards": wd}
js = "window.FKTOWN=" + json.dumps(res, ensure_ascii=False, separators=(",", ":")) + ";\n"
os.makedirs(outdir, exist_ok=True)
open(os.path.join(outdir, "towns.js"), "w", encoding="utf-8").write(js)
chk = {"townsDrawn": len(out), "withTrades": sum(1 for o in out if o["t"]), "matchPct": round(hit / tot * 100, 2), "unmatched": miss, "H": H, "bytes": len(js.encode())}
print(json.dumps(chk, ensure_ascii=False))
json.dump(chk, open(os.path.join(outdir, "check_towns.json"), "w"), ensure_ascii=False, indent=1)
sys.exit(0 if hit / tot > 0.98 else 1)
