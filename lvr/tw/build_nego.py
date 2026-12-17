#!/usr/bin/env python3
"""全台總覽:國泰房地產指數季報 → nego.js(議價率面板的資料)。
用法:python3 lvr/tw/build_nego.py <lvr-data-cathay 資料夾> <輸出 nego.js>
來源:lvr/fetch_cathay.py 抓回的季報文字(text/<季>.txt.gz)，取各地區「綜合評估」表的 指數、水準值、相較上一季、相較去年同季。
檢查不過 exit 1、不寫檔:
- 季別連續、8 個地區都有、每季 5 個項目都讀得到
- 議價率、30 天銷售率:本季水準值 − 季變動 = 上一季水準值;本季 − 年變動 = 去年同季(±0.02)。等於每個數字都被後面的季報再核對一次
- 可能成交價:本季 ÷ (1＋季漲跌) = 上一季(±0.2%)。過半地區對不上的那一季代表官方改過口徑，更早的季改用漲跌幅回推並記在 chained
- 最新一季 1 − 成交價 ÷ 開價 和議價率差不到 0.2 個百分點
輸出:window.TWNEGO={v,src,q,reg,nego,sale,deal,amt,chained,latest,fetchedAt}
"""
import gzip, json, os, re, sys
REGS = ["全國", "台北市", "新北市", "桃園市", "新竹縣市", "台中市", "台南市", "高雄市"]
NUM = r"-?[\d,]+(?:\.\d+)?"

def fail(m):
    print(json.dumps({"ok": False, "error": m}, ensure_ascii=False))
    sys.exit(1)

def parse(text):
    out = {}
    for pg in text.split("\f"):
        m = re.search(r"綜合評估\s*[－\-—–]\s*(\S+)", pg)
        if not m or "議價" not in pg or "水準值" not in pg:
            continue
        r = m.group(1).strip()
        if r not in REGS or r in out:
            continue
        d, seen = {}, False
        for ln in pg.split("\n"):
            s = ln.strip()
            key = None
            if s.startswith("可能成交價"): key = "deal"
            elif s.startswith("議價"): key = "nego"
            elif s.startswith("開價"): key = "ask"
            elif "30天銷售率" in s.replace(" ", ""): key = "sale"
            elif re.match(r"^(推案量)?\s*金額", s) and not seen: key = "amt"; seen = True
            if not key or key in d:
                continue
            body = re.sub(r"^\S*?(價格|議價率|議價空間率|開價|銷售率|金額)", "", s.replace("30天", ""))
            body = re.sub(r"\([^)]*\)", " ", body)
            v = [float(x.replace(",", "")) for x in re.findall(NUM, body)]
            if len(v) >= 4:
                d[key] = v[:4]
        out[r] = d
    return out

src, dst = sys.argv[1], sys.argv[2]
summ = json.load(open(os.path.join(src, "summary.json"), encoding="utf-8"))
R = {}
for f in sorted(os.listdir(os.path.join(src, "text"))):
    R[f.split(".")[0]] = parse(gzip.open(os.path.join(src, "text", f)).read().decode("utf-8", "replace"))
Q = sorted(R)
if len(Q) < 12: fail("季數太少 %d" % len(Q))
qi = lambda q: int(q[:4]) * 4 + int(q[5]) - 1
for a, b in zip(Q, Q[1:]):
    if qi(b) - qi(a) != 1: fail("季別不連續 %s→%s" % (a, b))
for q in Q:
    for r in REGS:
        for k in ("deal", "nego", "ask", "sale", "amt"):
            if k not in R[q].get(r, {}): fail("讀不到 %s %s %s" % (q, r, k))
        n, s = R[q][r]["nego"][1], R[q][r]["sale"][1]
        if not (0.5 <= n <= 30): fail("議價率不合理 %s %s %s" % (q, r, n))
        if not (0 <= s <= 80): fail("銷售率不合理 %s %s %s" % (q, r, s))
checked = 0
for i, q in enumerate(Q):
    for r in REGS:
        for k in ("nego", "sale"):
            c = R[q][r][k]
            for back, j in ((1, 2), (4, 3)):
                if i >= back:
                    p = R[Q[i - back]][r][k][1]
                    checked += 1
                    if abs(c[1] - c[j] - p) > 0.021:
                        fail("%s %s %s 和 %s 對不上:%s − %s ≠ %s" % (k, q, r, Q[i - back], c[1], c[j], p))
# 可能成交價:從最新一季往回，口徑斷掉的地方用漲跌幅回推
# 哪一季和前一季之間口徑斷掉:過半地區「本季 ÷ (1＋季漲跌)」和上一季季報的水準值對不上
brk = None
for i in range(len(Q) - 1, 0, -1):
    n = 0
    for r in REGS:
        c, p = R[Q[i]][r]["deal"], R[Q[i - 1]][r]["deal"][1]
        if abs(c[1] / (1 + c[2] / 100) - p) > max(0.03, p * 0.002): n += 1
    if n * 2 > len(REGS):
        brk = i; break
    if n: fail("可能成交價 %s 有 %d 個地區和上一季對不上(不到一半，可能讀錯)" % (Q[i], n))
deal = {r: [R[q][r]["deal"][1] for q in Q] for r in REGS}
chained = []
if brk is not None:
    chained = Q[:brk]
    for r in REGS:
        for i in range(brk, 0, -1):
            deal[r][i - 1] = round(deal[r][i] / (1 + R[Q[i]][r]["deal"][2] / 100), 2)
chained.sort()
if len(chained) > len(Q) // 2: fail("可能成交價回推的季太多 %s" % chained)
L = Q[-1]
for r in REGS:
    d, a, n = R[L][r]["deal"][1], R[L][r]["ask"][1], R[L][r]["nego"][1]
    if abs((1 - d / a) * 100 - n) > 0.2: fail("最新一季 %s 成交價/開價 和議價率不合 %s %s %s" % (r, d, a, n))
if not (4 <= R[L]["全國"]["nego"][1] <= 20): fail("全國議價率不合理")
o = {"v": 1, "src": "國泰房地產指數季報(國泰建設)", "q": Q, "reg": REGS,
     "nego": {r: [R[q][r]["nego"][1] for q in Q] for r in REGS},
     "sale": {r: [R[q][r]["sale"][1] for q in Q] for r in REGS},
     "deal": deal,
     "amt": {r: [R[q][r]["amt"][1] for q in Q] for r in REGS},
     "chained": chained, "latest": L, "fetchedAt": summ.get("fetched", "")}
open(dst, "w", encoding="utf-8").write("window.TWNEGO=" + json.dumps(o, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(json.dumps({"ok": True, "quarters": len(Q), "first": Q[0], "latest": L, "checked": checked, "chained": chained,
                  "nego_latest": {r: R[L][r]["nego"][1] for r in REGS}, "bytes": os.path.getsize(dst)}, ensure_ascii=False))
