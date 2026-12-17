#!/usr/bin/env python3
"""中國城市總覽頁:把 fetch_cn.py 的結果做成 data.js(window.CND)。
用法:python3 build_cn.py <資料夾(cn_raw.json.gz、summary.json、tag.txt)> <輸出資料夾> [線上的舊 data.js]
- 國家統計局 70 城:每月環比(上月=100)、同比(上年同月=100)。指數用環比連乘;最早 12 個月再用同比往前推 12 個月。
- 中指百城:首頁的新建、二手樣本均價與租金(民間資料)。這次抓不到就沿用舊 data.js 的;每月的城市均價會累積在 cihHist。
內建檢查，不過會印 problems 並以 1 結束(此時不可發布)。只用標準函式庫;城市繁體名在 cn_names.json。
"""
import gzip, json, os, re, statistics, sys
src, out = sys.argv[1], sys.argv[2]
prevp = sys.argv[3] if len(sys.argv) > 3 else None
here = os.path.dirname(os.path.abspath(__file__))
os.makedirs(out, exist_ok=True)
raw = json.load(gzip.open(os.path.join(src, "cn_raw.json.gz")))
summ = json.load(open(os.path.join(src, "summary.json"), encoding="utf-8"))
tag = open(os.path.join(src, "tag.txt")).read().strip() if os.path.exists(os.path.join(src, "tag.txt")) else ""
NAMES = json.load(open(os.path.join(here, "cn_names.json"), encoding="utf-8"))
problems, warns = [], []

T1 = "北京 上海 广州 深圳".split()
T2 = "天津 石家庄 太原 呼和浩特 沈阳 大连 长春 哈尔滨 南京 杭州 宁波 合肥 福州 厦门 南昌 济南 青岛 郑州 武汉 长沙 南宁 海口 重庆 成都 贵阳 昆明 西安 兰州 西宁 银川 乌鲁木齐".split()
T3 = "唐山 秦皇岛 包头 丹东 锦州 吉林 牡丹江 无锡 徐州 扬州 温州 金华 蚌埠 安庆 泉州 九江 赣州 烟台 济宁 洛阳 平顶山 宜昌 襄阳 岳阳 常德 韶关 湛江 惠州 桂林 北海 三亚 泸州 南充 遵义 大理".split()
CITIES = T1 + T2 + T3
assert len(CITIES) == 70 and len(set(CITIES)) == 70
TIER = {c: 1 for c in T1}; TIER.update({c: 2 for c in T2}); TIER.update({c: 3 for c in T3})
CSET = set(CITIES)
def tw(n):
    if n not in NAMES:
        warns.append("沒有繁體名 %s" % n)
    return NAMES.get(n, n)

def parse_table(text, kind):
    """kind: 'new' 新建商品住宅销售价格指数、'sec' 二手住宅销售价格指数(不含分类指数)。回傳 {城市: (環比, 同比)}"""
    flat = text.replace("|", "")
    key = "个大中城市新建商品住宅销售价格指数" if kind == "new" else "个大中城市二手住宅销售价格指数"
    # 在原文裡找:標題可能被 | 切開，所以用去掉 | 的位置對回去
    pos = []; k = 0
    for i, ch in enumerate(text):
        if ch != "|":
            pos.append(i)
    j = flat.find(key)
    if j < 0:
        return {}
    a = pos[j + len(key) - 1] + 1
    nxt = re.search(r"表\|?\d+\|?[:：]", text[a:])
    seg = text[a:a + nxt.start()] if nxt else text[a:]
    toks = [x.strip() for x in seg.split("|")]
    res = {}; i = 0
    while i < len(toks):
        name = toks[i].replace(" ", "")
        for extra in (1, 2, 3):  # 城市名可能被切成 2～4 段(例:哈|尔|滨)
            if name in CSET or i + extra >= len(toks):
                break
            j = "".join(x.replace(" ", "") for x in toks[i:i + extra + 1])
            if j in CSET:
                name = j; i += extra
        if name in CSET:
            nums = []; k = i + 1
            while k < len(toks) and len(nums) < 3 and re.fullmatch(r"-?\d+(\.\d+)?|--|—|-", toks[k] or "x"):
                nums.append(toks[k]); k += 1
            if len(nums) >= 2 and name not in res:
                f = lambda s: float(s) if re.fullmatch(r"-?\d+(\.\d+)?", s) else None
                res[name] = (f(nums[0]), f(nums[1]))
            i = k; continue
        i += 1
    return res

prev = None
if prevp and os.path.exists(prevp):
    try:
        _s = open(prevp, encoding="utf-8").read().strip()
        prev = json.loads(_s[_s.index("=") + 1:].rstrip(";"))
    except Exception as e:  # noqa: BLE001
        warns.append("舊 data.js 讀不到:%s" % str(e)[:60])
fetched_ks = sorted(raw["nbs"])
parsed = {}
for k in fetched_ks:
    parsed[k] = {}
    for kind in ("new", "sec"):
        t = parse_table(raw["nbs"][k]["text"], kind)
        if len(t) != 70:
            problems.append("%s %s 只解析到 %d 城" % (k, kind, len(t)))
        parsed[k][kind] = t
# 統計局的清單只留最近約 60 個月，更早的月份從舊 data.js 併回來(舊檔的環比、同比原樣保留)
kept = 0
if prev and prev.get("cities") and prev.get("m0"):
    py, pm = int(prev["m0"][:4]), int(prev["m0"][5:])
    for i in range(prev.get("rel0", 12), prev["n"]):
        t = py * 12 + pm - 1 + i
        k = "%04d%02d" % (t // 12, t % 12 + 1)
        if k in parsed:
            continue
        parsed[k] = {"new": {}, "sec": {}}; kept += 1
        for c in prev["cities"]:
            for kind in ("new", "sec"):
                mo, yo = c[kind]["mom"][i], c[kind]["yoy"][i]
                if mo is not None and yo is not None:
                    parsed[k][kind][c["s"]] = (mo, yo)
        for kind in ("new", "sec"):
            if len(parsed[k][kind]) != 70:
                problems.append("舊資料 %s %s 只有 %d 城" % (k, kind, len(parsed[k][kind])))
ks = sorted(parsed)
for a, b in zip(ks, ks[1:]):
    if (int(b[:4]) * 12 + int(b[4:])) - (int(a[:4]) * 12 + int(a[4:])) != 1:
        problems.append("月份不連續 %s→%s" % (a, b))
R = len(ks)
tabs = {"new": [parsed[k]["new"] for k in ks], "sec": [parsed[k]["sec"] for k in ks]}
def ym(k, add=0):
    t = int(k[:4]) * 12 + int(k[4:]) - 1 + add
    return "%04d-%02d" % (t // 12, t % 12 + 1)
N = R + 12
m0 = ym(ks[0], -12)
cities = []; diffs = []
for c in CITIES:
    row = {"s": c, "n": tw(c), "t": TIER[c]}
    for kind in ("new", "sec"):
        mom = [None] * 12 + [tabs[kind][i].get(c, (None, None))[0] for i in range(R)]
        yoy = [None] * 12 + [tabs[kind][i].get(c, (None, None))[1] for i in range(R)]
        idx = [None] * N
        idx[12] = 100.0
        for i in range(13, N):
            idx[i] = idx[i - 1] * mom[i] / 100 if (idx[i - 1] is not None and mom[i] is not None) else None
        for i in range(12, 24):  # 用同比往前推 12 個月
            if idx[i] is not None and yoy[i]:
                idx[i - 12] = idx[i] / yoy[i] * 100
        for i in range(24, N):  # 連乘 12 個月 和 官方同比 比對
            if idx[i] is not None and idx[i - 12] is not None and yoy[i] is not None:
                diffs.append(abs(idx[i] / idx[i - 12] * 100 - yoy[i]))
        b = idx[0]
        if b:
            idx = [None if v is None else round(v / b * 100, 2) for v in idx]
        if any(v is None for v in idx):
            problems.append("%s %s 指數有缺" % (c, kind))
        row[kind] = {"idx": idx, "mom": mom, "yoy": yoy}
    cities.append(row)
if diffs:
    md, mx = statistics.median(diffs), max(diffs)
    if md > 0.35 or mx > 2.5:
        problems.append("連乘和官方同比差太多:中位數 %.2f、最大 %.2f" % (md, mx))
else:
    md = mx = None
for kind in ("new", "sec"):
    lm = [c[kind]["mom"][-1] for c in cities]; ly = [c[kind]["yoy"][-1] for c in cities]
    if any(v is None or not 94 <= v <= 106 for v in lm): problems.append("%s 最新環比不合理" % kind)
    if any(v is None or not 75 <= v <= 130 for v in ly): problems.append("%s 最新同比不合理" % kind)
if R < 24: problems.append("只有 %d 個月" % R)

# ---- 中指百城
cih = None
txt = (raw.get("cih") or {}).get("text") or ""
def cih_parse(t):
    i = t.find("百城价格指数|新建住宅")
    if i < 0:
        return None
    t = t[i:]
    res = {}
    for key, name in (("new", "新建住宅"), ("sec", "二手住宅"), ("rent", "租赁住宅")):
        m = re.search(re.escape(name) + r"\|\(元/㎡[^|]*\)\|平均(?:价格|租金)\((\d{4})年(\d{1,2})月\)\|(\d+(?:\.\d+)?)\|环比\|(-?\d+(?:\.\d+)?)%\|同比\|(-?\d+(?:\.\d+)?)%\|城市\|环比涨跌\|样本平均价格\|", t)
        if not m:
            return None
        body = t[m.end():]
        stop = re.search(r"\|[^|]*\|\(元/㎡[^|]*\)\|平均", body)
        body = "|" + (body[:stop.start()] if stop else body) + "|"
        rows = re.findall(r"\|([\u4e00-\u9fa5]{2,6})\|(-?\d+(?:\.\d+)?)\|(\d+(?:\.\d+)?)(?=\|)", body)
        res[key] = {"month": "%s-%02d" % (m.group(1), int(m.group(2))), "avg": float(m.group(3)), "mom": float(m.group(4)), "yoy": float(m.group(5)), "rows": {r[0]: (float(r[1]), float(r[2])) for r in rows}}
    return res
cp = cih_parse(txt) if txt else None
if cp and len(cp["new"]["rows"]) >= 90 and len(cp["sec"]["rows"]) >= 90 and 5000 <= cp["new"]["avg"] <= 40000 and 4000 <= cp["sec"]["avg"] <= 40000:
    names = sorted(set(cp["new"]["rows"]) | set(cp["sec"]["rows"]) | set(cp["rent"]["rows"]))
    cih = {"month": cp["new"]["month"], "new": [cp["new"]["avg"], cp["new"]["mom"], cp["new"]["yoy"]], "sec": [cp["sec"]["avg"], cp["sec"]["mom"], cp["sec"]["yoy"]],
           "rent": [cp["rent"]["avg"], cp["rent"]["mom"], cp["rent"]["yoy"]], "rentMonth": cp["rent"]["month"],
           "c": [{"s": n, "n": tw(n), "in70": n in CSET, "np": cp["new"]["rows"].get(n, (None, None))[1], "nm": cp["new"]["rows"].get(n, (None, None))[0],
                  "sp": cp["sec"]["rows"].get(n, (None, None))[1], "sm": cp["sec"]["rows"].get(n, (None, None))[0],
                  "r": cp["rent"]["rows"].get(n, (None, None))[1]} for n in names]}
    if cp["sec"]["month"] != cp["new"]["month"]:
        warns.append("中指新建與二手月份不同")
else:
    warns.append("中指這次沒抓到或格式變了" + ("，沿用舊資料" if prev and prev.get("cih") else ""))
    cih = prev.get("cih") if prev else None
hist = dict((prev or {}).get("cihHist") or {})
if cih:
    hist[cih["month"]] = {"new": cih["new"][0], "sec": cih["sec"][0], "c": {x["s"]: [x["np"], x["sp"]] for x in cih["c"]}}

CND = {"fetched": summ.get("fetched"), "tag": tag, "m0": m0, "n": N, "rel0": 12, "last": ym(ks[-1]), "cities": cities, "cih": cih, "cihHist": hist,
       "src": raw["nbs"][fetched_ks[-1]]["url"] if fetched_ks else None}
js = "window.CND=" + json.dumps(CND, ensure_ascii=False, separators=(",", ":")) + ";\n"
open(os.path.join(out, "data.js"), "w", encoding="utf-8").write(js)
def avg(a): return round(sum(a) / len(a), 2)
chk = {"ok": not problems, "problems": problems, "warns": sorted(set(warns)), "tag": tag, "months": [m0, ym(ks[-1]), N], "releases": R, "fetchedMonths": len(fetched_ks), "keptFromPrev": kept,
       "chainVsYoY": {"median": None if md is None else round(md, 3), "max": None if mx is None else round(mx, 2), "n": len(diffs)},
       "newYoYavg": avg([c["new"]["yoy"][-1] for c in cities]), "secYoYavg": avg([c["sec"]["yoy"][-1] for c in cities]),
       "newUp": sum(1 for c in cities if c["new"]["mom"][-1] > 100), "secUp": sum(1 for c in cities if c["sec"]["mom"][-1] > 100),
       "cih": None if not cih else {"month": cih["month"], "new": cih["new"], "sec": cih["sec"], "cities": len(cih["c"]), "in70": sum(1 for x in cih["c"] if x["in70"])},
       "size": len(js.encode())}
json.dump(chk, open(os.path.join(out, "check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(chk, ensure_ascii=False))
sys.exit(0 if chk["ok"] else 1)
