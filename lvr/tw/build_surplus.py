#!/usr/bin/env python3
"""全台總覽:把內政部不動產資訊平台的「待售新成屋」查詢結果轉成 surplus.js。
用法:python3 lvr/tw/build_surplus.py <moi_surplus_*.json 或 surplus_raw.json.gz> <輸出 surplus.js>
原始檔由 lvr/tw/surplus_fetch_browser.js 在瀏覽器裡抓(官方網站拒絕 GitHub Actions 的連線)。
現行方法(109Q1 起)接在原方法(99Q2～108Q4)後面;109 年兩種方法都有，只用來核對差距。
檢查不過會 exit 1、不寫檔。
"""
import gzip, json, os, re, sys
src, dst = sys.argv[1], sys.argv[2]
raw = json.load(gzip.open(src, "rt", encoding="utf-8") if src.endswith(".gz") else open(src, encoding="utf-8"))
GEO = ["基隆市", "台北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣", "台中市", "南投縣", "彰化縣", "雲林縣", "嘉義市", "嘉義縣",
       "台南市", "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "台東縣", "澎湖縣", "金門縣", "連江縣"]
MERGE = {("彰化縣", "員林鎮"): "員林市"}  # 改制前的舊名併到新名
err, mism, derived = [], [], {}
qkey = lambda s: tuple(int(x) for x in s.split("Q"))  # 民國年, 季
def rows(t):
    out = []
    for l in t.strip().split("\n")[1:]:
        a = [x.strip().strip('"') for x in l.split(",")]
        out.append(a)
    return out
def num(x):
    return int(x) if re.fullmatch(r"\d+", x or "") else None
def load(kind):
    """回傳 {季: {"c": {縣市: 宅數}, "t": {縣市: {鄉鎮: 宅數}}}}，整季沒有數字的不收"""
    res = {}
    for q, m in raw[kind].items():
        nat = {a[0].replace("臺", "台"): num(a[1] if len(a) > 1 else "") for a in rows(m.get("10000", ""))}
        if not nat or all(v is None for v in nat.values()):
            continue
        c, t = {}, {}
        for code, txt in m.items():
            if code == "10000": continue
            for a in rows(txt):
                if len(a) < 3: err.append("%s %s 欄位不足 %s" % (kind, q, a)); continue
                cn, tn, v = a[0].replace("臺", "台"), a[1], num(a[2])
                if tn == "全區":
                    c[cn] = v
                else:
                    tn = MERGE.get((cn, tn), tn)
                    d = t.setdefault(cn, {})
                    if v is not None or tn not in d:
                        d[tn] = (d.get(tn) or 0) + v if v is not None else d.get(tn)
        for g in GEO:
            if c.get(g) is None: err.append("%s %s 缺 %s" % (kind, q, g)); continue
            if nat.get(g) != c[g]: err.append("%s %s %s 縣市表 %s ≠ 全區 %s" % (kind, q, g, nat.get(g), c[g]))
            tv = t.get(g, {})
            if tv:
                s = sum(v or 0 for v in tv.values())
                if s != c[g]: mism.append((kind, q, g, s, c[g]))
        tot = nat.get("全國")
        if tot != sum(c.get(g) or 0 for g in GEO): err.append("%s %s 22 縣市加總 ≠ 全國 %s" % (kind, q, tot))
        c["全台"] = tot
        res[q] = {"c": c, "t": t}
    return res
new, old = load("new"), load("old")
nq, oq = sorted(new, key=qkey), sorted(old, key=qkey)
# 官方某幾季漏掉一個鄉鎮(例:原方法 99Q2～106Q4 的苗栗縣沒有頭份)。只缺一個而且差額是正的，就用「全區 − 其他鄉鎮」補上並記下來。
if nq:
    for kind, q, g, s, tot in mism:
        tv = (new if kind == "new" else old)[q]["t"][g]
        miss = [n for n in new[nq[-1]]["t"].get(g, {}) if tv.get(n) is None]
        if len(miss) > 1:  # 其他季都是 0 的鄉鎮當成 0，剩下一個才補
            mx = {n: max([(d[x]["t"].get(g, {}).get(n) or 0) for d in (new, old) for x in d] or [0]) for n in miss}
            zero = [n for n in miss if mx[n] == 0]
            if len(miss) - len(zero) == 1:
                for n in zero: tv[n] = 0
                miss = [n for n in miss if mx[n] > 0]
        if len(miss) == 1 and tot > s:
            tv[miss[0]] = tot - s
            derived.setdefault(g + miss[0], []).append(q)
        else:
            err.append("%s %s %s 鄉鎮加總 %d ≠ 全區 %d(缺 %s)" % (kind, q, g, s, tot, miss))
def contig(qs, name):
    for a, b in zip(qs, qs[1:]):
        y, k = qkey(a); n = (y, k + 1) if k < 4 else (y + 1, 1)
        if qkey(b) != n: err.append("%s 季別不連續 %s→%s" % (name, a, b))
contig(nq, "現行方法"); contig(oq, "原方法")
if len(nq) < 24 or nq[0] != "109Q1": err.append("現行方法季數 %d 起 %s" % (len(nq), nq[:1]))
if len(oq) < 39 or qkey(oq[0]) > (99, 2): err.append("原方法季數 %d 起 %s" % (len(oq), oq[:1]))
if err:
    print("檢查不過:\n" + "\n".join(err[:20])); sys.exit(1)
oq_use = [q for q in oq if qkey(q) < qkey(nq[0])]
contig(oq_use + nq, "接合")
qs = oq_use + nq
# 兩種方法重疊的季:全國差距
ov = [(q, old[q]["c"]["全台"], new[q]["c"]["全台"]) for q in oq if q in new]
ovd = [abs(a / b - 1) * 100 for _, a, b in ov]
if not ov or max(ovd) > 3: err.append("兩種方法重疊季的全國差距 %s" % ov)
get = lambda q: (new if q in new else old)[q]
C = [[get(q)["c"][g] for q in qs] for g in ["全台"] + GEO]
T = {}
for g in GEO:
    names = list(new[nq[-1]]["t"].get(g, {}).keys())  # 用最新一季的官方順序
    extra = sorted({n for q in qs for n in get(q)["t"].get(g, {})} - set(names))
    if extra: err.append("%s 最新一季沒有的鄉鎮 %s" % (g, extra))
    T[g] = [[n, [get(q)["t"].get(g, {}).get(n) for q in qs]] for n in names]
lt = C[0][-1]
if not 50000 <= lt <= 250000: err.append("最新一季全國 %s 不合理" % lt)
nt = sum(len(v) for v in T.values())
if not 350 <= nt <= 375: err.append("鄉鎮數 %d" % nt)
if any(v is None for row in C for v in row): err.append("縣市有空值")
if err:
    print("檢查不過:\n" + "\n".join(err[:20])); sys.exit(1)
y0, k0 = qkey(qs[0]); y1, k1 = qkey(qs[-1])
out = {"v": 1, "src": "內政部不動產資訊平台 待售新成屋統計", "first": [y0 + 1911, k0], "latest": [y1 + 1911, k1], "n": len(qs),
       "split": len(oq_use), "ovl": [[q, a, b] for q, a, b in ov], "fetchedAt": raw["fetched"][:10], "order": ["全台"] + GEO, "c": C, "t": T,
       "derived": {k: [v[0], v[-1]] for k, v in ((k, sorted(v, key=qkey)) for k, v in derived.items())}}
open(dst, "w", encoding="utf-8").write("window.TWSURP=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
ix = lambda g: (["全台"] + GEO).index(g)
chk = {"first": qs[0], "latest": qs[-1], "n": len(qs), "split": len(oq_use), "towns": nt, "全台最新": lt, "全台首季": C[0][0],
       "補算": out["derived"], "重疊季全國差距%": [round(x, 2) for x in ovd], "嘉義市最新": C[ix("嘉義市")][-1], "嘉義縣最新": C[ix("嘉義縣")][-1], "雲林縣最新": C[ix("雲林縣")][-1],
       "桃園龜山最新": dict((n, v[-1]) for n, v in T["桃園市"])["龜山區"], "size": os.path.getsize(dst)}
print(json.dumps(chk, ensure_ascii=False))
