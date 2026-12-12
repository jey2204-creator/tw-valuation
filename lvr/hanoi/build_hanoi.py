#!/usr/bin/env python3
"""河內行情板資料建置：hanoi.csv.gz（刊登開價）→ data.js、data2.js（舊 12 郡、去重）。
用法：python3 build_hanoi.py <hanoi.csv.gz> <輸出資料夾>
列格式：[day, d, w, s, p, t, price, area10, fl, fr10, bed, rep]
  day＝首次刊登日距 2025-06-01 的天數；d/w/s/p＝郡/坊/街道/建案在字典的位置（w、s、p 為 0 表示沒有）；
  t＝0 公寓 1 巷內透天 2 臨街透天 3 別墅連棟 4 Shophouse 5 土地；price＝百萬越盾；area10＝㎡×10；
  fl＝樓層數；fr10＝面寬公尺×10；bed＝臥室數；rep＝同一筆重複刊登次數。
"""
import csv, gzip, json, re, sys, collections, datetime, hashlib, os, unicodedata

D12 = [["Hoàn Kiếm", "還劍"], ["Ba Đình", "巴亭"], ["Đống Đa", "棟多"], ["Hai Bà Trưng", "二徵夫人"], ["Tây Hồ", "西湖"],
       ["Cầu Giấy", "紙橋"], ["Thanh Xuân", "青春"], ["Hoàng Mai", "黃梅"], ["Long Biên", "龍編"],
       ["Nam Từ Liêm", "南慈廉"], ["Bắc Từ Liêm", "北慈廉"], ["Hà Đông", "河東"]]
TYPES = ["公寓", "巷內透天", "臨街透天", "別墅/連棟", "Shophouse", "土地"]
TVI = ["Chung cư", "Nhà trong ngõ", "Nhà mặt phố", "Biệt thự/Liền kề", "Shophouse", "Đất"]
TMAP = {"Căn hộ chung cư": 0, "Nhà": 1, "Biệt thự/Nhà liền kề": 3, "Shophouse": 4, "Đất": 5}
# 單價合理範圍（百萬越盾/㎡）與面積範圍（㎡）；範圍外視為填錯或非出售刊登，不收
URANGE = {0: (15, 700), 1: (30, 3000), 2: (30, 3000), 3: (30, 2000), 4: (20, 2000), 5: (10, 3000)}
ARANGE = {0: (15, 600), 1: (8, 3000), 2: (8, 3000), 3: (20, 3000), 4: (15, 3000), 5: (8, 5000)}
POS = re.compile(r"mặt (phố|đường)|\bmp\b|mặt tiền (phố|đường)|mat pho")
NEAR = re.compile(r"(gần|cách|sát|ra|cạnh|sau|tới|đến|lên|bước|phút)( ra| tới| đến)? mặt (phố|đường)")
ALLEY = re.compile(r"ngõ|ngách|hẻm")
EPOCH = datetime.date(2025, 6, 1)
NPART = 2


def nfc(s):
    return unicodedata.normalize("NFC", s or "").strip()


def main():
    src, out = sys.argv[1], sys.argv[2]
    didx = {d[0]: i for i, d in enumerate(D12)}
    wd, sd, pd = {}, {}, {}
    wl, sl, pl = [None], [None], [None]
    rows = {}
    drop = collections.Counter()
    total = 0
    pcase = {}
    for r in csv.DictReader(gzip.open(src, "rt", encoding="utf-8")):
        d = didx.get(nfc(r["district_name"]))
        if d is None:
            continue
        total += 1
        t = TMAP.get(r["property_type_name"])
        if t is None:
            drop["type"] += 1
            continue
        try:
            price = float(r["price"]); area = float(r["area"])
        except ValueError:
            drop["noprice"] += 1
            continue
        if price < 3e8 or area <= 0:
            drop["price<300M"] += 1
            continue
        if not (ARANGE[t][0] <= area <= ARANGE[t][1]):
            drop["area"] += 1
            continue
        u = price / area / 1e6
        if not (URANGE[t][0] <= u <= URANGE[t][1]):
            drop["unit"] += 1
            continue
        if t == 1:
            nm = r["name"].lower()
            if POS.search(nm) and not NEAR.search(nm) and not ALLEY.search(nm):
                t = 2
        w = nfc(r["ward_name"]); s = nfc(r["street_name"]); p = re.sub(r"\s+", " ", nfc(r["project_name"]))
        if p:
            p = pcase.setdefault(p.lower(), p)
        key = (t, d, w, s, p, r["price"], r["area"])
        try:
            dt = datetime.date.fromisoformat(r["published_at"][:10])
        except ValueError:
            drop["date"] += 1
            continue
        day = (dt - EPOCH).days
        if day < 0:
            drop["date"] += 1
            continue
        if key in rows:
            x = rows[key]
            x[11] += 1
            if day < x[0]:
                x[0] = day
            continue

        def num(v, mul=1, cap=999):
            try:
                f = float(v)
            except ValueError:
                return 0
            f = round(f * mul)
            return f if 0 < f <= cap else 0
        wi = 0
        if w:
            k = (d, w)
            if k not in wd:
                wd[k] = len(wl); wl.append([d, w])
            wi = wd[k]
        si = 0
        if s:
            if s not in sd:
                sd[s] = len(sl); sl.append(s)
            si = sd[s]
        pi = 0
        if p:
            if p not in pd:
                pd[p] = len(pl); pl.append(p)
            pi = pd[p]
        rows[key] = [day, d, wi, si, pi, t, round(price / 1e6), round(area * 10), num(r["floor_count"], 1, 99),
                     num(r["frontage_width"], 10, 2000), num(r["bedroom_count"], 1, 60), 1]
    R = sorted(rows.values(), key=lambda x: (x[0], x[1], x[5], x[6]))
    maxday = max(x[0] for x in R)
    d0 = EPOCH.isoformat(); d1 = (EPOCH + datetime.timedelta(days=maxday)).isoformat()
    meta = {"epoch": d0, "from": d0, "to": d1, "seasons": "2025-06 至 " + d1[:7],
            "dict": {"d": D12, "w": wl, "s": sl, "p": pl, "t": TYPES, "tv": TVI}}
    per = (len(R) + NPART - 1) // NPART
    os.makedirs(out, exist_ok=True)
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    for i in range(NPART):
        part = R[i * per:(i + 1) * per]
        if i == 0:
            meta["rows"] = part
            txt = "window.BUILTIN=" + js(meta) + ";"
        else:
            txt = "window.BUILTIN.rows=window.BUILTIN.rows.concat(" + js(part) + ");"
        fn = os.path.join(out, "data.js" if i == 0 else "data%d.js" % (i + 1))
        open(fn, "w", encoding="utf-8").write(txt)
        print(fn, round(len(txt.encode()) / 1e6, 2), "MB", hashlib.sha256(txt.encode()).hexdigest()[:8])
    # 檢查用數字
    import statistics
    byT = collections.Counter(x[5] for x in R); byD = collections.Counter(x[1] for x in R)
    byM = collections.Counter((EPOCH + datetime.timedelta(days=x[0])).isoformat()[:7] for x in R)
    med = {TYPES[t]: round(statistics.median(x[6] / (x[7] / 10) for x in R if x[5] == t), 1) for t in range(6)}
    chk = {"source_rows_12": total, "kept": len(R), "drop": dict(drop), "byType": {TYPES[k]: v for k, v in sorted(byT.items())},
           "byDistrict": {D12[k][1]: v for k, v in byD.most_common()}, "byMonth": dict(sorted(byM.items())),
           "medianUnit": med, "wards": len(wl) - 1, "streets": len(sl) - 1, "projects": len(pl) - 1, "range": [d0, d1]}
    json.dump(chk, open(os.path.join(out, "check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(chk, ensure_ascii=False, indent=1))
    ok = (300000 <= len(R) <= 700000 and len(byD) == 12 and min(byM.values()) >= 10000
          and 60 <= med["公寓"] <= 110 and 180 <= med["巷內透天"] <= 320 and med["臨街透天"] > med["巷內透天"])
    print("CHECK", "OK" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
