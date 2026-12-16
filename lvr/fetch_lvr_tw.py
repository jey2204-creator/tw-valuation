#!/usr/bin/env python3
"""全台實價登錄總覽頁：抓 22 縣市最近 20 季的成屋(A)、預售(B)主檔，直接在 GitHub Actions 裡彙總成小檔。

和各縣市行情板的抓檔腳本分開，互不影響。原始檔很大(全台約 1GB)，不存下來，只輸出彙總：
- out/agg.json：每個縣市、每個鄉鎮市區 × 6 種分類的成交筆數與單價中位數
- out/summary.json：檢查結果
單價口徑和行情板 build_*.js 的 toRows 相同(含車位口徑對齊內政部)；排除土地、車位、特殊交易、全部解約的預售。
時間用交易日(不是申報季別)。任何主檔抓不到就以非 0 結束。
"""
import csv, datetime, io, json, os, re, statistics, sys, time, urllib.request

csv.field_size_limit(10**9)
BASE = "https://plvr.land.moi.gov.tw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
NSEASON = int(os.environ.get("LVR_SEASONS", "20"))
CODES = os.environ.get("LVR_CODES", "").split(",") if os.environ.get("LVR_CODES") else None
COUNTY = {"C": "基隆市", "A": "台北市", "F": "新北市", "H": "桃園市", "O": "新竹市", "J": "新竹縣", "K": "苗栗縣",
          "B": "台中市", "N": "彰化縣", "M": "南投縣", "P": "雲林縣", "I": "嘉義市", "Q": "嘉義縣", "D": "台南市",
          "E": "高雄市", "T": "屏東縣", "G": "宜蘭縣", "U": "花蓮縣", "V": "台東縣", "X": "澎湖縣", "W": "金門縣", "Z": "連江縣"}
PING = 0.3025
SPECIAL = re.compile("親友|親屬|二親等|員工|共有人|特殊關係|關係人|急買|急賣|瑕疵|凶宅|債務|債權|毛胚|協議價購|畸零地|地上權|政府機關|公共設施保留地|塔位|國防部|官兵|零星餘屋|眷改")
CANCEL = re.compile(r"(\d{6,7})\s*(全部|部分)?解約")
BIG = set("ABDEFH")  # 六都一定要有預售檔
SEGS = ["all", "a", "b", "apt", "walk", "house"]  # 全部住宅、成屋、預售、成屋大樓華廈、成屋公寓、成屋透天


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
    if m < 1 or m > 12:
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
    return None  # 店面、辦公、廠辦、工廠、倉庫、農舍、其他：不算住宅


def parse(text, kind, county, seen, rows, st):
    table = list(csv.reader(io.StringIO(text)))
    if len(table) < 2:
        return 0
    head = [re.sub(r"[\s()（）]", "", h) for h in table[0]]

    def ix(*names):
        for n in names:
            if n in head:
                return head.index(n)
        return -1

    c = dict(dist=ix("鄉鎮市區"), tgt=ix("交易標的"), addr=ix("土地位置建物門牌", "土地區段位置建物區段門牌"), date=ix("交易年月日"),
             type=ix("建物型態"), area=ix("建物移轉總面積平方公尺"), price=ix("總價元"), unit=ix("單價元平方公尺"),
             pkType=ix("車位類別"), pkArea=ix("車位移轉總面積平方公尺"), pkPrice=ix("車位總價元"), note=ix("備註"), id=ix("編號"), can=ix("解約情形"))
    if c["dist"] < 0 or c["price"] < 0 or c["date"] < 0:
        return 0
    n = 0
    for r in table[1:]:
        if len(r) < len(head) - 2:
            continue
        g = lambda k: r[c[k]].strip() if c[k] >= 0 and c[k] < len(r) else ""  # noqa: E731
        ym = roc_ym(g("date"))
        if not ym:
            continue
        total = num(g("price"))
        if total <= 0:
            continue
        rid = g("id") or (county + g("addr") + g("date") + str(total))
        if rid in seen:
            continue
        seen.add(rid)
        n += 1
        st["raw"] += 1
        tgt = g("tgt")
        if tgt in ("土地", "車位"):
            continue
        area, pkA, pkP, pkT = num(g("area")), num(g("pkArea")), num(g("pkPrice")), g("pkType")
        unit = 0.0
        if pkT or pkA > 0 or pkP > 0:
            if pkP > 0 and pkA > 0 and area - pkA > 0:
                unit = (total - pkP) / ((area - pkA) * PING)
            elif pkP > 0 and not pkA > 0 and area > 0:
                unit = total / (area * PING)
            else:
                unit = num(g("unit")) / PING
        else:
            unit = num(g("unit")) / PING
        if not unit and area > 0:
            unit = total / (area * PING)
        if not unit > 0:
            continue
        if SPECIAL.search(g("note")):
            st["special"] += 1
            continue
        tg = tgroup(g("type").split("(")[0].split("（")[0])
        if not tg:
            continue
        if kind == "b":
            m = CANCEL.search(g("can"))
            if m and m.group(2) != "部分":
                st["cancel"] += 1
                continue
        d = g("dist") or "未分區"
        if county == "嘉義市":
            d = "嘉義市"  # 官方資料的嘉義市沒有分區(行情板另外用地段判定)，總覽只看全市
        rows.append((county, d.replace("臺", "台"), kind, tg, ym, unit / 1e4, total / 1e4))
    return n


def med(a):
    return round(statistics.median(a), 2) if a else 0


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(out_dir, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    y, q = now.year - 1911, (now.month - 1) // 3
    if q == 0:
        y, q = y - 1, 4

    def probe(y, q):
        st, t = get(f"/DownloadSeason?season={y}S{q}&fileName=F_lvr_land_A.csv", tries=2)
        return st == 200 and t.startswith("鄉鎮市區") and len(t.split("\n")) > 2000

    tries = 0
    while not probe(y, q) and tries < 3:
        q -= 1
        if q == 0:
            y, q = y - 1, 4
        tries += 1
    seasons, yy, qq = [], y, q
    for _ in range(NSEASON):
        seasons.insert(0, f"{yy}S{qq}")
        qq -= 1
        if qq == 0:
            yy, qq = yy - 1, 4

    codes = CODES or list(COUNTY)
    rows, log, files, per_county, nopre = [], [], 0, {}, []
    st = {"raw": 0, "special": 0, "cancel": 0}
    for code in codes:
        county, seen, t0, n0, raw0 = COUNTY[code], set(), time.time(), len(rows), st["raw"]
        for s in seasons:
            for kind in ("A", "B"):
                f = f"{code}_lvr_land_{kind}.csv"
                stt, t = get(f"/DownloadSeason?season={s}&fileName={f}")
                if stt == 200 and (t.startswith("鄉鎮市區") or t.startswith("編號")):
                    parse(t, kind.lower(), county, seen, rows, st)
                    files += 1
                elif kind == "B" and stt == 200 and code not in BIG and not t.strip()[:1].isdigit() and "鄉鎮市區" not in t[:200]:
                    nopre.append(f"{s}_{code}")  # 小縣市有些季沒有預售檔(官方回一個網頁)，不算錯
                else:
                    log.append([s, f, stt, t[:40]])
                time.sleep(0.15)
        per_county[county] = {"raw": st["raw"] - raw0, "used": len(rows) - n0}
        print(code, county, per_county[county], f"{time.time()-t0:.0f}s", flush=True)

    # 最新交易月份：筆數達到最多那個月 5% 的最後一個月(和行情板相同)
    cnt = {}
    for r in rows:
        cnt[r[4]] = cnt.get(r[4], 0) + 1
    mx = max(cnt.values()) if cnt else 0
    latest = max([m for m, v in cnt.items() if v >= mx * 0.05] or [0])
    mi = lambda ym: (ym // 100) * 12 + ym % 100  # noqa: E731
    L = mi(latest)
    # 季(交易日)：從最新一季往前 21 季
    lq = (latest // 100) * 4 + (latest % 100 - 1) // 3
    NQ = 21
    qlabel = [f"{(lq - i) // 4}Q{(lq - i) % 4 + 1}" for i in range(NQ - 1, -1, -1)]

    cells = {}  # (county, dist, seg) -> {"w":[5 個 12 月視窗的單價], "t":[近 12 月總價], "q":[21 季的單價]}

    def cell(k):
        v = cells.get(k)
        if v is None:
            v = cells[k] = {"w": [[] for _ in range(5)], "t": [[] for _ in range(5)], "q": [[] for _ in range(NQ)]}
        return v

    for county, d, kind, tg, ym, unit, total in rows:
        back = L - mi(ym)
        if back < 0:
            continue
        w = back // 12
        qi = NQ - 1 - (lq - ((ym // 100) * 4 + (ym % 100 - 1) // 3))
        segs = ["all", kind]
        if kind == "a" and tg in ("apt", "walk", "house"):
            segs.append(tg)
        for cc, dist in ((county, ""), (county, d), ("全台", "")):
            for sg in segs:
                v = cell((cc, dist, sg))
                if w < 5:
                    v["w"][w].append(unit)
                    v["t"][w].append(total)
                if 0 <= qi < NQ:
                    v["q"][qi].append(unit)

    areas = {}
    for (county, dist, sg), v in cells.items():
        a = areas.setdefault((county, dist), {})
        a[sg] = [[len(x) for x in v["w"]], [med(x) for x in v["w"]], [round(statistics.median(x)) if x else 0 for x in v["t"]],
                 [len(x) for x in v["q"]], [med(x) for x in v["q"]]]
    order = {c: i + 1 for i, c in enumerate(COUNTY.values())}
    order["全台"] = 0
    alist = [{"c": c, "d": d, "s": s} for (c, d), s in sorted(areas.items(), key=lambda kv: (order[kv[0][0]], kv[0][1] != "", -(kv[1].get("all", [[0]])[0][0])))]
    agg = {"v": 2, "first": seasons[0], "last": seasons[-1], "latest": latest, "q": qlabel, "segs": SEGS, "rows": len(rows),
           "fetchedAt": now.strftime("%Y-%m-%d %H:%M"), "areas": alist}
    with open(os.path.join(out_dir, "agg.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(agg, ensure_ascii=False, separators=(",", ":")))

    problems = []
    want = len(codes) * NSEASON * 2 - len(nopre)
    if files != want:
        problems.append(f"抓到 {files} 個檔，應為 {want}")
    if log:
        problems.append(f"{len(log)} 個檔沒抓到")
    for c in [COUNTY[k] for k in codes]:
        if per_county.get(c, {}).get("used", 0) < (5 if c == "連江縣" else 300 if c in ("金門縣", "澎湖縣") else 3000):
            problems.append(f"{c} 有效成交只有 {per_county.get(c, {}).get('used', 0)} 筆")
    if not CODES and not (1000000 <= len(rows) <= 4000000):
        problems.append(f"有效成交 {len(rows)} 筆不在 100 萬～400 萬的合理範圍")
    summary = {"ok": not problems, "problems": problems, "latest": latest, "first": seasons[0], "last": seasons[-1], "files": files, "want": want,
               "raw": st["raw"], "used": len(rows), "special": st["special"], "cancel": st["cancel"], "areas": len(alist),
               "bytes": os.path.getsize(os.path.join(out_dir, "agg.json")), "noPresale": nopre, "perCounty": per_county, "log": log[:50], "fetchedAt": agg["fetchedAt"]}
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "perCounty"}, ensure_ascii=False))
    sys.exit(0 if summary["ok"] else 1)


if __name__ == "__main__":
    main()
