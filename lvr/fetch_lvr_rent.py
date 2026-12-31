#!/usr/bin/env python3
"""全台總覽頁「租金」面板:抓 22 縣市的租賃實價登錄(*_lvr_land_C.csv)，在 GitHub Actions 裡直接彙總成小檔。

來源:每季檔(最近 LVR_SEASONS 季)＋「前期清單全部期數＋本期」的每 10 天整包(裡面也有租賃檔)。
原始檔不存，只輸出:
- out/rent_agg.json:全台、22 縣市、各鄉鎮市區 ×(一般/社宅/全部)×(套房雅房/2 房/3 房/透天)的筆數與中位數
- out/summary.json:檢查用的統計
實測紀錄:Claude 專案「claude/全台租金-第1步資料來源實測(20261231).md」。
口徑:
- 只算住宅(住宅大樓、華廈、公寓、透天厝、套房)，交易標的要含房屋;備註有親友、員工、關係人的不算。
- 月租 = 總額元;元/坪 = (總額 − 車位總額) ÷ ((建物面積 − 車位面積) × 0.3025)，車位沒拆就用總額 ÷ 建物面積。
- 社宅 = 「租賃住宅服務」欄含「社會住宅」;一般 = 其他(含一般包租代管與空白)。
- 房型:出租型態含套房、雅房(或建物型態是套房)= 套房雅房;透天厝整棟 = 透天;其餘照房數(只留 2 房、3 房)。
- 時間用租賃年月日。近 1 年 = 到「筆數 ≥ 前 12 個月中位數一半」的最後一個月為止的 12 個月。
"""
import collections, csv, datetime, io, json, os, re, statistics, sys, time, urllib.request, zipfile

csv.field_size_limit(10**9)
BASE = "https://plvr.land.moi.gov.tw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
NSEASON = int(os.environ.get("LVR_SEASONS", "13"))
ORDER = ["基隆市", "台北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣", "台中市", "南投縣", "彰化縣", "雲林縣", "嘉義市", "嘉義縣",
         "台南市", "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "台東縣", "澎湖縣", "金門縣", "連江縣"]
COUNTY = {"C": "基隆市", "A": "台北市", "F": "新北市", "H": "桃園市", "O": "新竹市", "J": "新竹縣", "K": "苗栗縣",
          "B": "台中市", "N": "彰化縣", "M": "南投縣", "P": "雲林縣", "I": "嘉義市", "Q": "嘉義縣", "D": "台南市",
          "E": "高雄市", "T": "屏東縣", "G": "宜蘭縣", "U": "花蓮縣", "V": "台東縣", "X": "澎湖縣", "W": "金門縣", "Z": "連江縣"}
CODES = [c for c in os.environ.get("LVR_CODES", "").split(",") if c] or list(COUNTY)
PING = 0.3025
SPECIAL = re.compile("親友|親屬|二親等|員工|特殊關係|關係人")
TYPES = ["suite", "r2", "r3", "house"]
CLS = ["mk", "sh", "all"]
QSTART = 202401   # 走勢從 2024 年第 1 季起
MINV = 10         # 少於這個筆數就不輸出中位數(頁面另外用 30 筆當顯示門檻)
out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(out_dir, exist_ok=True)


def get(path, tries=4, binary=False):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                b = r.read()
                return r.status, (b if binary else b.decode("utf-8-sig", errors="replace"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    return "ERR", (b"" if binary else str(last))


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
    while len(res) < n:
        res.append(f"{y}S{q}")
        q -= 1
        if q == 0:
            y, q = y - 1, 4
    return res


def ym_add(ym, d):
    y, m = divmod(ym, 100)
    k = y * 12 + (m - 1) + d
    return (k // 12) * 100 + k % 12 + 1


seen = set()
rows = []   # (縣市序, 鄉鎮, 年月, 社宅?, 房型或 None, 月租, 元/坪或 None, 坪)
src_stat = {}
bad = collections.Counter()
DIST = re.compile(r"^(?:嘉義市|新竹市)(東區|西區|北區|香山區)")


def parse(text, src, code):
    table = list(csv.reader(io.StringIO(text)))
    if len(table) < 2 or "鄉鎮市區" not in "".join(table[0]):
        return None
    head = [re.sub(r"[\s()（）]", "", h) for h in table[0]]
    ix = lambda n: head.index(n) if n in head else -1
    c = {k: ix(v) for k, v in {"town": "鄉鎮市區", "target": "交易標的", "addr": "土地位置建物門牌", "date": "租賃年月日", "type": "建物型態",
                               "area": "建物總面積平方公尺", "room": "建物現況格局-房", "total": "總額元", "pkarea": "車位面積平方公尺",
                               "pktotal": "車位總額元", "note": "備註", "id": "編號", "rtype": "出租型態", "svc": "租賃住宅服務"}.items()}
    if c["svc"] < 0 or c["rtype"] < 0:
        bad["舊格式檔(沒有租賃住宅服務欄)"] += 1
        return None
    ci = ORDER.index(COUNTY[code])
    st = src_stat.setdefault(src, {"rows": 0, "dup": 0, "res": 0})
    n = 0
    for r in table[1:]:
        g = lambda k: r[c[k]].strip() if 0 <= c[k] < len(r) else ""
        ym = roc_ym(g("date"))
        if ym is None:
            if not re.search("[A-Za-z]", g("town")):
                bad["日期無效"] += 1
            continue
        rid = g("id")
        st["rows"] += 1
        if rid:
            if rid in seen:
                st["dup"] += 1
                continue
            seen.add(rid)
        n += 1
        target, grp = g("target"), tgroup(g("type"))
        if not grp or not ("房屋" in target or "建物" in target or "房地" in target):
            continue
        if SPECIAL.search(g("note")):
            bad["親友員工等"] += 1
            continue
        total, area = num(g("total")), num(g("area"))
        if total <= 0:
            bad["月租是 0"] += 1
            continue
        pka, pkt = num(g("pkarea")), num(g("pktotal"))
        unit = None
        if area > 0:
            unit = (total - pkt) / ((area - pka) * PING) if (pkt > 0 and 0 < pka < area and pkt < total) else total / (area * PING)
            if not 100 <= unit <= 8000:
                bad["元/坪超出 100～8000"] += 1
                unit = None
        rt, room = g("rtype"), g("room")
        rooms = int(num(room)) if room != "" else -1
        if "套房" in rt or "雅房" in rt or grp == "suite":
            typ = "suite"
        elif grp == "house":
            typ = "house"
        elif rooms == 2:
            typ = "r2"
        elif rooms == 3:
            typ = "r3"
        else:
            typ = None
        town = g("town")
        if COUNTY[code] in ("嘉義市", "新竹市"):
            m = DIST.match(g("addr").replace(" ", ""))
            if m:
                town = m.group(1)
                bad["嘉義市新竹市:從門牌讀到區"] += 1
            else:
                bad["嘉義市新竹市:門牌讀不到區"] += 1
        st["res"] += 1
        rows.append((ci, town, ym, "社會住宅" in g("svc"), typ, total, unit, area * PING))
    return n


log, nofile, periods = [], [], []
S = seasons(NSEASON)
got_seasons = []
for s in S:
    k = 0
    for code in CODES:
        st, text = get(f"/DownloadSeason?season={s}&fileName={code}_lvr_land_C.csv")
        n = parse(text, s, code) if st == 200 else None
        if n is None:
            nofile.append(f"{s}_{code}")
        else:
            k += 1
        time.sleep(0.25)
    if k:
        got_seasons.append(s)
    print("season", s, "files", k, flush=True)


def take_zip(blob, src):
    try:
        zf = zipfile.ZipFile(io.BytesIO(blob))
    except Exception as e:  # noqa: BLE001
        log.append([src, "zip", str(e)[:80]])
        return "", 0
    names = {n.lower(): n for n in zf.namelist()}
    desc = ""
    if "build_time.xml" in names:
        m = re.search(r"<lvr_time>(.*?)</lvr_time>", zf.read(names["build_time.xml"]).decode("utf-8", "replace"), re.S)
        desc = m.group(1).strip() if m else ""
    k = 0
    for code in CODES:
        n = names.get(f"{code}_lvr_land_c.csv".lower())
        if not n:
            continue
        if parse(zf.read(n).decode("utf-8-sig", errors="replace"), src, code) is not None:
            k += 1
    return desc, k


st, html = get("/DownloadHistory_ajax_list")
hist = sorted(m.group(1) for m in re.finditer(r"發布日期\s*(\d{8})", html)) if st == 200 else []
if st != 200:
    log.append(["hist_list", st])
descs = set()
for pub in hist:
    st, blob = get(f"/DownloadHistory?type=history&fileName={pub}", binary=True)
    if st != 200 or blob[:2] != b"PK":
        log.append([pub, st, "不是 zip"])
        continue
    desc, k = take_zip(blob, "p" + pub)
    descs.add(desc)
    periods.append({"pub": pub, "desc": desc, "files": k})
    print("period", pub, k, flush=True)
    time.sleep(0.5)
st, blob = get("/Download?type=zip&fileName=lvr_landcsv.zip", binary=True)
if st == 200 and blob[:2] == b"PK":
    zf = zipfile.ZipFile(io.BytesIO(blob))
    nm = {n.lower(): n for n in zf.namelist()}
    m = re.search(r"<lvr_time>(.*?)</lvr_time>", zf.read(nm["build_time.xml"]).decode("utf-8", "replace"), re.S) if "build_time.xml" in nm else None
    d = m.group(1).strip() if m else ""
    if d and d in descs:
        periods.append({"pub": "cur", "desc": d, "files": 0, "skip": "已在前期清單"})
    else:
        desc, k = take_zip(blob, "pCUR")
        periods.append({"pub": "cur", "desc": desc, "files": k})
else:
    log.append(["cur", st, "本期整包抓不到"])

# ---- 彙總 ----
today_ym = datetime.date.today().year * 100 + datetime.date.today().month
byym = collections.Counter(r[2] for r in rows if r[2] <= today_ym)
months = sorted(byym)
end = months[-1] if months else today_ym
for m in reversed(months):
    prev = [byym.get(ym_add(m, -i), 0) for i in range(1, 13)]
    if byym[m] >= 0.5 * statistics.median(prev):
        end = m
        break
w1, w0 = (ym_add(end, -11), end), (ym_add(end, -23), ym_add(end, -12))
QS = []
ym = QSTART
while ym_add(ym, 2) <= end:
    QS.append(ym)
    ym = ym_add(ym, 3)
qlabel = [f"{q // 100}Q{(q % 100 + 2) // 3}" for q in QS]
qidx = {}
for i, q in enumerate(QS):
    for d in range(3):
        qidx[ym_add(q, d)] = i


def med(a, nd=0):
    if not a:
        return None
    v = statistics.median(a)
    return round(v, nd) if nd else int(round(v))


def cell(rs, full=True):
    """rs: 同一個地區、租約類別、房型的列。回傳 {w:[筆數,月租,元/坪,坪], p:[筆數,月租,元/坪], q:[[筆數,月租,元/坪]…]}"""
    def st3(x, ping=False):
        n = len(x)
        if n < MINV:
            return [n]
        o = [n, med([r[5] for r in x]), med([r[6] for r in x if r[6] is not None])]
        if ping:
            o.append(med([r[7] for r in x if r[7] > 0], 1))
        return o
    a = [r for r in rs if w1[0] <= r[2] <= w1[1]]
    b = [r for r in rs if w0[0] <= r[2] <= w0[1]]
    o = {"w": st3(a, True), "p": st3(b)}
    if full:
        qs = [[] for _ in QS]
        for r in rs:
            i = qidx.get(r[2])
            if i is not None:
                qs[i].append(r)
        o["q"] = [st3(x) for x in qs]
    return o


def cells(rs, full):
    out = {}
    for cl in CLS:
        sub = rs if cl == "all" else [r for r in rs if r[3] == (cl == "sh")]
        for t in TYPES:
            x = [r for r in sub if r[4] == t]
            c = cell(x, full)
            if c["w"][0] or c["p"][0] or full:
                out[cl + "|" + t] = c if full else c["w"] + [None] * (4 - len(c["w"])) + c["p"][:2] + [None] * (2 - len(c["p"][:2]))
    return out


def tot(rs):
    a = [r for r in rs if w1[0] <= r[2] <= w1[1]]
    return [len(a), sum(1 for r in a if r[3]), sum(1 for r in a if r[4] == "suite")]


regions = [{"name": "全台", "tot": tot(rows), "cells": cells(rows, True)}]
towns = {}
for ci, name in enumerate(ORDER):
    cr = [r for r in rows if r[0] == ci]
    regions.append({"name": name, "tot": tot(cr), "cells": cells(cr, True)})
    tm = collections.defaultdict(list)
    for r in cr:
        tm[r[1]].append(r)
    tl = []
    for t, v in tm.items():
        tt = tot(v)
        if tt[0]:
            tl.append([t, tt, cells(v, False)])
    tl.sort(key=lambda x: -x[1][0])
    if tl:
        towns[name] = tl

now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
agg = {"v": 1, "fetchedAt": now.strftime("%Y-%m-%d %H:%M"), "seasons": got_seasons, "periods": [p for p in periods if p.get("files")],
       "win": list(w1), "prev": list(w0), "q": qlabel, "order": ORDER, "cls": CLS, "types": TYPES, "minv": MINV,
       "c": regions, "t": towns}
json.dump(agg, open(os.path.join(out_dir, "rent_agg.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
summary = {"ok": bool(rows) and not log, "fetchedAt": agg["fetchedAt"], "seasons": got_seasons, "periods": periods, "win": w1, "prev": w0, "q": qlabel,
           "residential": len(rows), "inWindow": regions[0]["tot"], "src": src_stat, "bad": dict(bad), "log": log, "noFile": nofile,
           "monthly": {str(m): byym[m] for m in months if m >= 202307},
           "townCount": sum(len(v) for v in towns.values())}
json.dump(summary, open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: summary[k] for k in ("ok", "win", "residential", "inWindow", "bad", "log", "townCount")}, ensure_ascii=False))
sys.exit(0 if summary["ok"] else 1)
