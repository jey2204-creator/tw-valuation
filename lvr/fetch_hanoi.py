#!/usr/bin/env python3
"""河內行情板用（個人看盤，非商業）：
1. Hugging Face 開放資料集 tinixai/vietnam-real-estates（CC BY-NC 4.0，刊登開價，不是成交價）→ 只留河內。
2. GADM 4.1 越南行政區界（舊制：郡／坊）→ 只留河內。
3. OpenStreetMap Overpass：河內市區的湖、河與主要道路（ODbL）。
三部分各自獨立，任一失敗不影響其他；結果寫到 out/，summary.json 記錄每部分狀態。只在要重建時手動執行。
"""
import csv, gzip, io, json, os, sys, time, traceback, urllib.parse, urllib.request, zipfile

UA = {"User-Agent": "tw-valuation-hanoi-board/1.0 (personal real-estate dashboard)"}
DS = "tinixai/vietnam-real-estates"
KEEP = ["name", "property_type_name", "province_name", "district_name", "ward_name", "street_name", "project_name",
        "price", "area", "floor_count", "frontage_width", "house_depth", "road_width", "bedroom_count",
        "bathroom_count", "house_direction", "published_at"]


def get(url, timeout=300, data=None):
    req = urllib.request.Request(url, data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def part_listings(out):
    import pyarrow.parquet as pq
    import pyarrow.compute as pc
    files = json.loads(get(f"https://huggingface.co/api/datasets/{DS}/parquet/default/train"))
    info = {"files": len(files)}
    try:
        meta = json.loads(get(f"https://huggingface.co/api/datasets/{DS}"))
        info["lastModified"] = meta.get("lastModified")
        info["license"] = (meta.get("cardData") or {}).get("license")
        info["sha"] = meta.get("sha")
    except Exception as e:  # noqa: BLE001
        info["metaErr"] = str(e)[:120]
    prov, total, kept = {}, 0, 0
    ptype, dist, month = {}, {}, {}
    sample = []
    fh = gzip.open(os.path.join(out, "hanoi.csv.gz"), "wt", encoding="utf-8", newline="", compresslevel=9)
    w = csv.writer(fh)
    cols = None
    for i, u in enumerate(files):
        tmp = os.path.join(out, "_p.parquet")
        for attempt in range(4):
            try:
                urllib.request.urlretrieve(u, tmp)
                break
            except Exception:  # noqa: BLE001
                if attempt == 3:
                    raise
                time.sleep(15)
        pf = pq.ParquetFile(tmp)
        names = pf.schema_arrow.names
        if cols is None:
            cols = [c for c in KEEP if c in names]
            info["schema"] = {n: str(pf.schema_arrow.field(n).type) for n in names}
            w.writerow(cols)
        for b in pf.iter_batches(batch_size=50000):
            total += b.num_rows
            pv = b.column(names.index("province_name"))
            for k, v in zip(*[x.to_pylist() for x in pc.value_counts(pv).flatten()]):
                prov[k] = prov.get(k, 0) + v
            t = b.filter(pc.equal(pv, "Hà Nội"))
            if not t.num_rows:
                continue
            d = t.to_pydict()
            if len(sample) < 150:
                for j in range(min(t.num_rows, 3)):
                    sample.append({n: d[n][j] for n in names})
            for j in range(t.num_rows):
                row = []
                for c in cols:
                    v = d[c][j]
                    if v is None:
                        v = ""
                    elif c == "name":
                        v = str(v).replace("\n", " ").replace("\r", " ")[:90]
                    elif isinstance(v, float):
                        v = ("%.4f" % v).rstrip("0").rstrip(".")
                    row.append(v)
                w.writerow(row)
                kept += 1
                k = d["property_type_name"][j]
                ptype[k] = ptype.get(k, 0) + 1
                k = d["district_name"][j]
                dist[k] = dist.get(k, 0) + 1
                k = str(d["published_at"][j] or "")[:7]
                month[k] = month.get(k, 0) + 1
        os.remove(tmp)
        print("parquet", i + 1, "/", len(files), "total", total, "hanoi", kept, flush=True)
    fh.close()
    with open(os.path.join(out, "sample.json"), "w", encoding="utf-8") as f:
        json.dump(sample, f, ensure_ascii=False, indent=0, default=str)
    info.update({"rows": total, "hanoi": kept, "byProvinceTop": dict(sorted(prov.items(), key=lambda x: -x[1])[:8]),
                 "byType": ptype, "byDistrict": dict(sorted(dist.items(), key=lambda x: -x[1])),
                 "byMonth": dict(sorted(month.items()))})
    if kept < 20000:
        raise RuntimeError("too few hanoi rows: %d %s" % (kept, json.dumps(info, ensure_ascii=False)[:800]))
    return info


def part_gadm(out):
    info = {}
    for lv in (2, 3):
        z = zipfile.ZipFile(io.BytesIO(get(f"https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_VNM_{lv}.json.zip", 600)))
        j = json.loads(z.read(z.namelist()[0]).decode("utf-8"))
        fs = [f for f in j["features"] if "N" in f["properties"].get("NAME_1", "") and f["properties"]["NAME_1"].replace(" ", "") in ("HàNội", "HaNoi", "HàNộI")]
        if not fs:
            info["names1_l%d" % lv] = sorted({f["properties"].get("NAME_1", "") for f in j["features"]})
            raise RuntimeError("no hanoi in gadm level %d" % lv)
        j["features"] = fs
        with gzip.open(os.path.join(out, "hanoi_l%d.json.gz" % lv), "wt", encoding="utf-8", compresslevel=9) as f:
            json.dump(j, f, ensure_ascii=False, separators=(",", ":"))
        info["l%d" % lv] = len(fs)
        info["l%d_props" % lv] = fs[0]["properties"]
    return info


OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
BBOX = "20.90,105.68,21.16,105.98"
QS = {
    "roads": '[out:json][timeout:180];way["highway"~"^(motorway|trunk|primary|secondary)$"](%s);out tags geom;' % BBOX,
    "water": '[out:json][timeout:180];(way["natural"="water"](%s);relation["natural"="water"](%s);way["waterway"="riverbank"](%s);relation["waterway"="riverbank"](%s););out geom;' % (BBOX, BBOX, BBOX, BBOX),  # relation 要 out geom 才有成員座標
}
QMIN = {"roads": 300, "water": 50}


def part_osm(out):
    info = {}
    for key, q in QS.items():
        data, log = None, []
        for h in OVERPASS:
            for attempt in range(2):
                try:
                    j = json.loads(get(h, 240, urllib.parse.urlencode({"data": q}).encode()).decode("utf-8"))
                    if len(j.get("elements", [])) >= QMIN[key]:
                        data = j
                        break
                    log.append([h, "too few", len(j.get("elements", []))])
                except Exception as e:  # noqa: BLE001
                    log.append([h, "ERR", str(e)[:100]])
                time.sleep(20)
            if data:
                break
        info[key] = {"ok": bool(data), "n": len(data["elements"]) if data else 0, "log": log,
                     "ts": (data or {}).get("osm3s", {}).get("timestamp_osm_base", "")}
        if data:
            with gzip.open(os.path.join(out, "osm_%s.json.gz" % key), "wt", encoding="utf-8", compresslevel=9) as f:
                json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    return info


def part_wards(out):
    """舊制郡(admin_level 6)與坊(8)的界線：用 Overpass 歷史查詢取 2025-06-01(7 月行政區重劃前、1 月併坊後)的 OSM。"""
    q = '[out:json][timeout:600][date:"%s"];(relation["boundary"="administrative"]["admin_level"~"^(6|8)$"](%s););out geom;' % (
        os.environ.get("WARD_DATE") or "2025-06-01T00:00:00Z", BBOX)
    log = []
    for h in OVERPASS:
        for attempt in range(2):
            try:
                j = json.loads(get(h, 900, urllib.parse.urlencode({"data": q}).encode()).decode("utf-8"))
                n = len(j.get("elements", []))
                if n >= 100:
                    for e in j["elements"]:
                        e["members"] = [m for m in e.get("members", []) if m.get("type") == "way" and m.get("geometry")]
                    with gzip.open(os.path.join(out, "osm_wards.json.gz"), "wt", encoding="utf-8", compresslevel=9) as f:
                        json.dump(j, f, ensure_ascii=False, separators=(",", ":"))
                    lv = {}
                    for e in j["elements"]:
                        k = e.get("tags", {}).get("admin_level"); lv[k] = lv.get(k, 0) + 1
                    return {"n": n, "byLevel": lv, "host": h, "log": log, "ts": j.get("osm3s", {}).get("timestamp_osm_base", "")}
                log.append([h, "too few", n])
            except Exception as e:  # noqa: BLE001
                log.append([h, "ERR", str(e)[:150]])
            time.sleep(30)
    raise RuntimeError("wards failed: " + json.dumps(log)[:1200])


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    only = [x for x in (os.environ.get("PARTS") or "listings,gadm,osm").split(",") if x]
    os.makedirs(out, exist_ok=True)
    summary = {}
    for name, fn in (("listings", part_listings), ("gadm", part_gadm), ("osm", part_osm), ("wards", part_wards)):
        if name not in only:
            continue
        try:
            summary[name] = {"ok": True, **fn(out)}
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            summary[name] = {"ok": False, "err": str(e)[:1500]}
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(summary, ensure_ascii=False, default=str)[:6000])
    sys.exit(0 if any(v.get("ok") for v in summary.values()) else 1)


if __name__ == "__main__":
    main()
