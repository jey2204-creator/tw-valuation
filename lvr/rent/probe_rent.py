#!/usr/bin/env python3
"""全台租金 第 1 步:內政部實價登錄「租賃」檔(*_lvr_land_C.csv)實測。只做統計，不存原始檔。
用法:python lvr/rent/probe_rent.py out
輸出 out/summary.json(各種統計)、out/samples.txt(表頭與幾筆原始列)。
環境變數 LVR_SEASONS(預設 20)、LVR_CODES(逗號分隔，測試用)。
"""
import collections, csv, datetime, io, json, os, re, statistics, sys, time, urllib.request

csv.field_size_limit(10**9)
BASE = "https://plvr.land.moi.gov.tw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
NSEASON = int(os.environ.get("LVR_SEASONS", "20"))
COUNTY = {"C": "基隆市", "A": "台北市", "F": "新北市", "H": "桃園市", "O": "新竹市", "J": "新竹縣", "K": "苗栗縣",
          "B": "台中市", "N": "彰化縣", "M": "南投縣", "P": "雲林縣", "I": "嘉義市", "Q": "嘉義縣", "D": "台南市",
          "E": "高雄市", "T": "屏東縣", "G": "宜蘭縣", "U": "花蓮縣", "V": "台東縣", "X": "澎湖縣", "W": "金門縣", "Z": "連江縣"}
CODES = [c for c in os.environ.get("LVR_CODES", "").split(",") if c] or list(COUNTY)
PING = 0.3025
KW = ["管理費", "社會住宅", "包租", "代管", "親友", "員工", "水電", "家具", "傢俱", "車位", "頂樓加蓋", "增建", "含稅", "營業", "店面", "續約", "轉租"]
out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)


def get(path, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, r.read().decode("utf-8-sig", errors="replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    return "ERR", str(last)


def num(s):
    try:
        v = float(str(s or "").replace(",", ""))
        return v if v == v and abs(v) != float("inf") else 0.0
    except ValueError:
        return 0.0


def roc_ym(s):
    s = (s or "").strip()
    if not re.fullmatch(r"\d{6,7}", s):
        return None
    m, y = int(s[-4:-2]), int(s[:-4]) + 1911
    if m < 1 or m > 12 or y < 2000 or y > 2100:
        return None
    return y * 100 + m


def tgroup(t):
    if "住宅大樓" in t or "華廈" in t:
        return "apt"
    if t.startswith("公寓"):
        return "walk"
    if "透天" in t:
        return "house"
    if "套房" in t:
        return "suite"
    return None


def seasons(n):
    today = datetime.date.today()
    y, q = today.year - 1911, (today.month - 1) // 3 + 1
    res = []
    while len(res) < n + 1:
        res.append(f"{y}S{q}")
        q -= 1
        if q == 0:
            y, q = y - 1, 4
    return res


def med(a):
    return round(statistics.median(a), 1) if a else None


def ym_add(ym, d):
    y, m = divmod(ym, 100)
    k = y * 12 + (m - 1) + d
    return (k // 12) * 100 + k % 12 + 1


samples, headers = [], {}
seen = set()
rows = []  # (county, town, ym, grp, rooms, rtype, total, unit, ping, has_remark)
fileinfo = {}
cnt = collections.defaultdict(collections.Counter)
kwc = collections.Counter()
dup = 0
bad = collections.Counter()


def parse(text, tag, county):
    global dup
    table = list(csv.reader(io.StringIO(text)))
    if len(table) < 2 or "鄉鎮市區" not in "".join(table[0]):
        return None
    head = [re.sub(r"[\s()（）]", "", h) for h in table[0]]
    headers.setdefault(",".join(head), tag)
    if len(samples) < 40 and county in ("A", "Q", "I", "B") and sum(1 for s in samples if s.startswith(county + "|")) < 6:
        for r in table[1:7]:
            samples.append(county + "|" + tag + "|" + json.dumps(r, ensure_ascii=False))

    def ix(*names):
        for n in names:
            if n in head:
                return head.index(n)
        for n in names:
            for i, h in enumerate(head):
                if n in h:
                    return i
        return -1
    c = {k: ix(*v) for k, v in {
        "town": ["鄉鎮市區"], "target": ["交易標的"], "addr": ["土地位置建物門牌"], "date": ["租賃年月日"],
        "type": ["建物型態"], "use": ["主要用途"], "done": ["建築完成年月"], "area": ["建物總面積平方公尺"],
        "room": ["建物現況格局-房"], "mgmt": ["有無管理組織"], "furn": ["有無附傢俱", "有無附家具"],
        "total": ["總額元"], "unit": ["單價元平方公尺"], "pkarea": ["車位面積平方公尺"], "pktotal": ["車位總額元"],
        "note": ["備註"], "id": ["編號"], "rtype": ["出租型態"], "guard": ["有無管理員"], "period": ["租賃期間"],
        "lift": ["有無電梯"], "equip": ["附屬設備"], "svc": ["租賃住宅服務"], "comm": ["建案名稱", "社區"]}.items()}
    n = 0
    for r in table[1:]:
        def g(k):
            i = c[k]
            return r[i].strip() if 0 <= i < len(r) else ""
        ym = roc_ym(g("date"))
        if ym is None:
            if re.search("[A-Za-z]", g("town")):
                continue  # 英文表頭列
            bad["日期無效"] += 1
            continue
        rid = g("id")
        if rid:
            if rid in seen:
                dup += 1
                continue
            seen.add(rid)
        n += 1
        target, typ, use, note = g("target"), g("type"), g("use"), g("note")
        cnt["交易標的"][target] += 1
        cnt["建物型態"][typ[:12]] += 1
        grp = tgroup(typ)
        has_bld = "房屋" in target or "建物" in target or "房地" in target
        if not (grp and has_bld):
            continue
        cnt["住宅:主要用途"][use[:10]] += 1
        cnt["住宅:出租型態"][g("rtype")] += 1
        cnt["住宅:租賃住宅服務"][g("svc")] += 1
        cnt["住宅:有無附傢俱"][g("furn")] += 1
        cnt["住宅:有無管理組織"][g("mgmt")] += 1
        cnt["住宅:有無電梯"][g("lift")] += 1
        cnt["住宅:有備註"]["有" if note else "無"] += 1
        cnt["住宅:有社區名欄"]["有" if g("comm") else "無"] += 1
        cnt["住宅:門牌樣式"]["有~區間" if "~" in g("addr") or "～" in g("addr") else ("有號" if "號" in g("addr") else "其他")] += 1
        cnt["住宅:有租賃期間"]["有" if g("period") else "無"] += 1
        for k in KW:
            if k in note:
                kwc[k] += 1
        total, area = num(g("total")), num(g("area"))
        pka, pkt = num(g("pkarea")), num(g("pktotal"))
        ping = area * PING
        unit = None
        if total > 0 and area > 0:
            if pkt > 0 and 0 < pka < area and pkt < total:
                unit = (total - pkt) / ((area - pka) * PING)
            else:
                unit = total / ping
        else:
            bad["住宅:總額或面積為0"] += 1
        room = g("room")
        rooms = int(num(room)) if room != "" else -1
        rows.append((county, g("town"), ym, grp, rooms, g("rtype"), total, unit, ping, 1 if note else 0, g("svc")))
    return n


S = seasons(NSEASON)
print("seasons", S, flush=True)
for s in S:
    for code in CODES:
        st, text = get(f"/DownloadSeason?season={s}&fileName={code}_lvr_land_C.csv")
        n = parse(text, s, code) if st == 200 else None
        fileinfo[f"{s}_{code}"] = {"status": st, "bytes": len(text) if st == 200 else 0, "rows": n}
        print(s, code, st, n, flush=True)
        time.sleep(0.3)

# 本期(每 10 天)有沒有租賃檔
cur = {}
for code in ("A", "Q", "I", "B"):
    st, text = get(f"/Download?fileName={code}_lvr_land_C.csv")
    info = {"status": st, "bytes": len(text) if st == 200 else 0}
    if st == 200:
        t = list(csv.reader(io.StringIO(text)))
        info["rows"] = max(0, len(t) - 2)
        info["isCsv"] = bool(t) and "鄉鎮市區" in "".join(t[0])
        if info["isCsv"]:
            h = [re.sub(r"[\s()（）]", "", x) for x in t[0]]
            di = h.index("租賃年月日") if "租賃年月日" in h else -1
            ds = sorted(x[di] for x in t[2:] if di >= 0 and len(x) > di and x[di].isdigit())
            info["dateMin"], info["dateMax"] = (ds[0], ds[-1]) if ds else (None, None)
            info["sameHeaderAsSeason"] = ",".join(h) in headers
    cur[code] = info
    time.sleep(0.3)

# ---- 統計 ----
OKU = lambda u: u is not None and 100 <= u <= 8000  # 元/坪/月 合理範圍
today_ym = datetime.date.today().year * 100 + datetime.date.today().month
byym = collections.Counter(r[2] for r in rows if r[2] <= today_ym)
months = sorted(byym)
end = months[-1] if months else today_ym
# 最新幾個月還沒登完:找「筆數 >= 前 12 個月中位數的 50%」的最後一個月當視窗終點
if len(months) > 15:
    for m in reversed(months):
        prev = [byym.get(ym_add(m, -i), 0) for i in range(1, 13)]
        if byym[m] >= 0.5 * statistics.median(prev):
            end = m
            break
w1 = (ym_add(end, -11), end)
w0 = (ym_add(end, -23), ym_add(end, -12))
inw = lambda ym, w: w[0] <= ym <= w[1]


def rgrp(r):
    rt, grp, rooms = r[5], r[3], r[4]
    if "套房" in rt or "雅房" in rt or grp == "suite":
        return "套房雅房"
    if grp == "house":
        return "透天"
    if rooms <= 1:
        return "1房以下"
    if rooms == 2:
        return "2房"
    if rooms == 3:
        return "3房"
    return "4房以上"


CLS = ["社宅", "一般包租代管", "無"]


def cls(r):
    v = r[10]
    if "社會住宅" in v:
        return "社宅"
    return "一般包租代管" if v else "無"


def stat(rs):
    u = [r[7] for r in rs if OKU(r[7])]
    t = [r[6] for r in rs if r[6] > 0]
    return {"n": len(rs), "nUnit": len(u), "unitMed": med(u), "rentMed": med(t), "pingMed": med([r[8] for r in rs if r[8] > 0])}


county_out = {}
for code in CODES:
    cr = [r for r in rows if r[0] == code]
    a, b = [r for r in cr if inw(r[2], w1)], [r for r in cr if inw(r[2], w0)]
    o = {"name": COUNTY[code], "allYears": len(cr), "w1": stat(a), "w0": stat(b), "byType": {}, "byYear": {}}
    if o["w1"]["unitMed"] and o["w0"]["unitMed"]:
        o["yoy"] = round(o["w1"]["unitMed"] / o["w0"]["unitMed"] - 1, 4)
    for k in ["套房雅房", "1房以下", "2房", "3房", "4房以上", "透天"]:
        o["byType"][k] = stat([r for r in a if rgrp(r) == k])
    for y in sorted({r[2] // 100 for r in cr}):
        if y >= 2018:
            o["byYear"][y] = stat([r for r in cr if r[2] // 100 == y])
    o["byCls"] = {k: stat([r for r in a if cls(r) == k]) for k in CLS}
    o["byClsPrev"] = {k: stat([r for r in b if cls(r) == k]) for k in CLS}
    mk = [r for r in a if cls(r) != "社宅"]
    o["mkByType"] = {k: stat([r for r in mk if rgrp(r) == k]) for k in ["套房雅房", "1房以下", "2房", "3房", "4房以上", "透天"]}
    o["shByType"] = {k: stat([r for r in a if cls(r) == "社宅" and rgrp(r) == k]) for k in ["套房雅房", "2房", "3房"]}
    mt = collections.defaultdict(list)
    for r in mk:
        mt[r[1]].append(r)
    ms = [stat(v) for v in mt.values()]
    o["mkTownN"] = {"total": len(tl0) if False else len(ms), "ge100": sum(1 for s in ms if s["nUnit"] >= 100), "ge30": sum(1 for s in ms if s["nUnit"] >= 30), "ge10": sum(1 for s in ms if s["nUnit"] >= 10)}
    o["mkByYear"] = {y: stat([r for r in cr if r[2] // 100 == y and cls(r) != "社宅"]) for y in sorted({r[2] // 100 for r in cr}) if y >= 2022}
    o["svcShare"] = round(sum(1 for r in a if r[10] and r[10] not in ("無", "")) / len(a), 3) if a else None
    towns = collections.defaultdict(list)
    for r in a:
        towns[r[1]].append(r)
    tl = sorted(((t, stat(v)) for t, v in towns.items()), key=lambda x: -x[1]["n"])
    o["towns"] = {t: [s["n"], s["nUnit"], s["unitMed"], s["rentMed"]] for t, s in tl}
    o["townN"] = {"total": len(tl), "ge100": sum(1 for _, s in tl if s["nUnit"] >= 100), "ge30": sum(1 for _, s in tl if s["nUnit"] >= 30),
                  "ge10": sum(1 for _, s in tl if s["nUnit"] >= 10), "lt10": sum(1 for _, s in tl if s["nUnit"] < 10)}
    county_out[code] = o

allw = [r for r in rows if inw(r[2], w1)]
units = sorted(r[7] for r in allw if r[7] is not None)
q = lambda p: round(units[int(p * (len(units) - 1))], 1) if units else None
summary = {
    "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(), "seasons": S, "window": w1, "windowPrev": w0,
    "totalRows": sum(v["rows"] or 0 for v in fileinfo.values()), "dupSkipped": dup, "residentialRows": len(rows),
    "filesOk": sum(1 for v in fileinfo.values() if v["rows"] is not None), "filesNone": [k for k, v in fileinfo.items() if v["rows"] is None],
    "seasonRows": {s: sum(v["rows"] or 0 for k, v in fileinfo.items() if k.startswith(s + "_")) for s in S},
    "headers": headers, "current": cur, "bad": dict(bad),
    "monthly": {str(m): byym[m] for m in months if m >= ym_add(end, -47)},
    "oldestMonth": months[0] if months else None,
    "counters": {k: dict(v.most_common(25)) for k, v in cnt.items()}, "noteKeywords": dict(kwc.most_common()),
    "tw": {"w1": stat(allw), "w0": stat([r for r in rows if inw(r[2], w0)]),
           "byType": {k: stat([r for r in allw if rgrp(r) == k]) for k in ["套房雅房", "1房以下", "2房", "3房", "4房以上", "透天"]},
           "byCls": {k: stat([r for r in allw if cls(r) == k]) for k in CLS},
           "mkByType": {k: stat([r for r in allw if cls(r) != "社宅" and rgrp(r) == k]) for k in ["套房雅房", "1房以下", "2房", "3房", "4房以上", "透天"]},
           "clsByYear": {y: {k: sum(1 for r in rows if r[2] // 100 == y and cls(r) == k) for k in CLS} for y in range(2021, 2027)},
           "byGrp": {k: stat([r for r in allw if r[3] == k]) for k in ["apt", "walk", "house", "suite"]},
           "unitPct": {"p1": q(.01), "p5": q(.05), "p25": q(.25), "p50": q(.5), "p75": q(.75), "p95": q(.95), "p99": q(.99)},
           "unitOutOfRange": sum(1 for r in allw if r[7] is not None and not OKU(r[7])), "unitNone": sum(1 for r in allw if r[7] is None)},
    "county": county_out,
}
json.dump(summary, open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
open(os.path.join(out_dir, "samples.txt"), "w", encoding="utf-8").write("\n".join(list(headers) + samples) + "\n")
print(json.dumps({k: summary[k] for k in ("window", "totalRows", "residentialRows", "filesOk", "current")}, ensure_ascii=False))
