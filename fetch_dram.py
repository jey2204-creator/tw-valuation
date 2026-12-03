"""美股 ETF「DRAM」（Roundhill Memory ETF）成份股 → data/dram.json（2026-12-04）

首頁產業主題表的自動主題「💾 DRAM成份股」與掃描頁同名名單用；世杰 12/4 06:19 選「③ 出 beta」
（自動主題＋swap 併回實質權重＋持股變化標記）。

DRAM 的持股有三種東西混在一起，這支程式把它們併成「一家公司一列」：
  ① 現股（三星、SK海力士、Sandisk…；含三星特別股 005935、SK海力士美國 ADR「SKHY」）
  ② total return swap（美光、三星、SK海力士、長鑫科技 CXMT 的曝險大多放在這裡；swap 的「股數」跟現股同單位）
  ③ 國庫券、現金、外幣（不算成份股，合計放在 cash）
實質權重＝現股＋swap。大多數看盤網站的「前十大」沒有併，所以美光看起來很小。

來源（依序試，第一個通過檢查的就用）：
  A. Roundhill 官網的每日持股 CSV（網址從官網頁面裡找；找不到就試 CANDS）
  B. stockanalysis.com/etf/dram/holdings/（前 25 筆，含股數；DRAM 目前 26 筆，漏掉的是 0% 的外幣）
檢查：8～40 家、含三星／SK海力士／美光、實質權重合計 70～135%。不通過就不覆蓋舊檔。

輸出 data/dram.json：
  {asof:"YYYYMMDD", src, updated, n, tot（實質權重合計 %）, cash（國庫券＋現金 %）,
   stocks:[[鍵, 實質權重%, 現股%, swap%, 部位變化%|null]…]（依實質權重由大到小）,
   nm:{鍵:[代號, 顯示名]}, prev:"YYYYMMDD"（比較基準日；沒有前一天就沒這欄）, nw:[新進鍵…], out:[出清鍵…],
   all:整體部位變化 %（≈ 申購／買回造成的；有 prev 才有）}
  鍵：台股＝4 碼代號（"2408"）；海外＝市場＋代號（"usMU"、"kr005930"、"jp285A"、"cn688825"），跟 data/ovs.json 同一套。
部位變化 %＝今天的等值股數 ÷ 前一個持股日的等值股數 − 1（等值股數＝現股＋swap 股數；特別股、ADR 用今天的每股權重換算成普通股）。
歷史股數存在 data/dram_hist.json（留 40 個持股日）。每次執行的診斷寫在 data/dram_diag.json。
用法：python fetch_dram.py
"""
import csv, io, json, re, sys, time, datetime as dt, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data"
F, FH, FD = OUT / "dram.json", OUT / "dram_hist.json", OUT / "dram_diag.json"
PAGE = "https://www.roundhillinvestments.com/etf/dram/"
# 12/4 實測：官網「Download CSV」的網址是 JS 動態填的，頁面原始碼裡沒有；照 app.js 裡 …RU_DailyNAV.csv 的命名猜的持股檔網址
#   （…RU_Holdings.csv、…RU_Holdings_DRAM.csv）都回首頁 HTML。所以來源 A 先關掉（OFFICIAL=False），實際用 B；之後找到網址填進 CANDS 再打開。
OFFICIAL = False
CANDS = []
SA = "https://stockanalysis.com/etf/dram/holdings/"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,text/csv,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.9"}

# swap 的名稱 → 鍵（swap 沒有代號，只能看名稱）
SWAP = [("MICRON", "usMU"), ("SAMSUNG", "kr005930"), ("HYNIX", "kr000660"), ("CXMT", "cn688825"), ("CHANGXIN", "cn688825"),
        ("KIOXIA", "jp285A"), ("SANDISK", "usSNDK"), ("SEAGATE", "usSTX"), ("WESTERN DIGITAL", "usWDC"),
        ("NANYA", "2408"), ("WINBOND", "2344"), ("GIGADEVICE", "cn603986")]
# swap 有時名稱只剩識別碼（12/4 實測有一筆「595112103 SWP」）→ 用 CUSIP／SEDOL 開頭認
SWAPID = {"595112103": "usMU", "6771720": "kr005930", "6450267": "kr000660", "BTMTQT8": "cn688825"}
# 不同代號、同一家公司：特別股、ADR → 併到普通股的鍵（股數單位不同，換算見 main）
ALIAS = {"kr005935": "kr005930", "usSKHY": "kr000660"}
# 顯示名（日／韓／陸股小卡用中文名；美股小卡本來就顯示代號，這裡給放大卡與首頁清單用）
NAME = {"kr005930": "三星電子", "kr000660": "SK海力士", "jp285A": "鎧俠", "cn688825": "長鑫科技", "cn603986": "兆易創新",
        "usMU": "美光", "usSNDK": "Sandisk", "usSTX": "希捷", "usWDC": "威騰電子", "usP": "Pure Storage", "usSIMO": "慧榮",
        "2408": "南亞科", "2344": "華邦電", "2337": "旺宏", "8299": "群聯", "jp6525": "Kokusai", "cn688008": "瀾起科技", "cn603501": "豪威集團"}
CASH = re.compile(r"TREASURY|T-?BILL|\bCASH\b|MONEY MARKET|DOLLAR|\bYUAN\b|\bWON\b|\bYEN\b|GOVERNMENT OBLIG|FIRST AMERICAN|^USD$|^TWD$|^CNY$|^KRW$|^JPY$|^HKD$", re.I)


def get(url, tries=2):
    last = ""
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (401, 403, 404):
                break
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"
        time.sleep(3 * (i + 1))
    return 0, last


def num(x):
    try:
        return float(str(x).replace(",", "").replace("%", "").replace("$", "").strip())
    except Exception:
        return None


def key_of(sym, name):
    """一筆持股 → (鍵 或 None, 種類：'s' 現股／'w' swap／'c' 現金類／'?' 認不得)"""
    s, n = (sym or "").strip().upper(), (name or "").strip().upper()
    if "SWAP" in n or ".TRS" in s or " TRS" in s or ".SWP" in s or n.endswith(" SWP"):
        for kw, k in SWAP:
            if kw in n:
                return k, "w"
        for pid, k in SWAPID.items():
            if s.startswith(pid) or n.startswith(pid):
                return k, "w"
        return None, "?"
    if CASH.search(n) or CASH.search(s) or re.match(r"^(WI)?B\.?\s?0", s) or not s or s in ("-", "N/A"):
        return None, "c"
    m = re.match(r"^(?:KRX:|KOSDAQ:)\s*(\d{6})$", s) or re.match(r"^(\d{6})[\s.](?:KS|KQ|KP)$", s)
    if m:
        return "kr" + m.group(1), "s"
    m = re.match(r"^(?:TYO:|TSE:)\s*(\w{4})$", s) or re.match(r"^(\w{4})[\s.](?:JP|JT|T)$", s)
    if m:
        return "jp" + m.group(1), "s"
    m = re.match(r"^(?:TPE:|TWSE:|TPEX:)\s*(\d{4})$", s) or re.match(r"^(\d{4})[\s.](?:TT|TW|TWO)$", s)
    if m:
        return m.group(1), "s"
    m = re.match(r"^(?:SHA:|SHE:|SSE:|SZSE:)\s*(\d{6})$", s) or re.match(r"^(\d{6})[\s.](?:C1|C2|CH|CG|CS|SS|SZ)$", s)
    if m:
        return "cn" + m.group(1), "s"
    m = re.match(r"^(?:NASDAQ:|NYSE:|BATS:)?\s*([A-Z]{1,5})(?:[\s.](?:US|UW|UN|UQ))?$", s)
    if m:
        return "us" + m.group(1), "s"
    return None, "?"


def parse_csv(tx):
    """Roundhill（U.S. Bank 格式）CSV → (lines=[(sym, name, weight%, shares)], asof)"""
    rd = list(csv.reader(io.StringIO(tx.lstrip("﻿"))))
    hi = next((i for i, r in enumerate(rd[:10]) if any(re.search(r"weight", c, re.I) for c in r)), None)
    if hi is None:
        return [], None
    H = [c.strip().lower() for c in rd[hi]]
    col = lambda *pats: next((i for i, c in enumerate(H) if any(re.search(p, c) for p in pats)), None)
    ca = col(r"^account", r"^fund")
    if ca is not None:   # 多檔 ETF 合在一個檔：只留 DRAM
        rd = rd[:hi + 1] + [r for r in rd[hi + 1:] if len(r) > ca and r[ca].strip().upper() == "DRAM"]
    ci = {"sym": col(r"ticker", r"symbol"), "name": col(r"name", r"description"), "w": col(r"weight"), "sh": col(r"^shares$", r"shares|quantity"), "d": col(r"date")}
    if ci["w"] is None or ci["name"] is None:
        return [], None
    rows = [r for r in rd[hi + 1:] if len(r) > max(v for v in ci.values() if v is not None) and num(r[ci["w"]]) is not None]
    # 權重欄可能是百分比（18.02%）或小數（0.1802）→ 整欄一起判斷
    frac = bool(rows) and not any("%" in r[ci["w"]] for r in rows) and max(abs(num(r[ci["w"]])) for r in rows) <= 1.5
    lines, asof = [], None
    for r in rows:
        if ci["d"] is not None and not asof:
            m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", r[ci["d"]])
            m2 = re.search(r"(\d{4})-(\d\d)-(\d\d)", r[ci["d"]])
            asof = (m.group(3) + m.group(1).zfill(2) + m.group(2).zfill(2)) if m else "".join(m2.groups()) if m2 else None
        lines.append((r[ci["sym"]].strip() if ci["sym"] is not None else "", r[ci["name"]].strip(), num(r[ci["w"]]) * (100 if frac else 1),
                      num(r[ci["sh"]]) if ci["sh"] is not None else None))
    return lines, asof


MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def parse_sa(tx):
    """stockanalysis 持股表 → (lines, asof)"""
    lines = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", tx, re.S):
        td = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).replace("&amp;", "&").strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(td) >= 4 and re.fullmatch(r"\d{1,3}", td[0]) and "%" in td[3]:
            lines.append((td[1], td[2], num(td[3]) or 0, num(td[4]) if len(td) > 4 else None))
    m = re.search(r"Updated\s+([A-Z][a-z]{2})\s+(\d{1,2}),\s+(20\d\d)", re.sub(r"<[^>]+>", " ", tx))
    asof = f"{m.group(3)}{MON[m.group(1)]:02d}{int(m.group(2)):02d}" if m and m.group(1) in MON else None
    return lines, asof


def build(lines):
    """lines → (K={鍵:{w,ws,ww,eq,oth:{鍵:[股數,每股權重]},ps}}, cash%, 認不得的)"""
    K, cash, unk = {}, 0.0, []
    for sym, name, w, sh in lines:
        k, kind = key_of(sym, name)
        if kind == "c":
            cash += w or 0
            continue
        if kind == "?" or not k:
            unk.append([sym, name, w])
            continue
        base = ALIAS.get(k, k)
        o = K.setdefault(base, {"w": 0.0, "ws": 0.0, "ww": 0.0, "eq": 0.0, "oth": {}, "ps": None, "en": name})
        o["w"] += w or 0
        o["ws" if kind == "s" else "ww"] += w or 0
        if base != k:                      # 特別股／ADR：先記股數與每股權重，等普通股的每股權重出來再換算
            if sh:
                o["oth"][k] = [sh, (w or 0) / sh]
        elif sh:
            o["eq"] += sh
            if kind == "s" or o["ps"] is None:
                o["ps"] = (w or 0) / sh    # 普通股（或 swap）每股權重
            if kind == "s":
                o["en"] = name
    return K, cash, unk


def check(K, tot):
    if not (8 <= len(K) <= 40):
        return f"家數 {len(K)}"
    miss = [k for k in ("kr005930", "kr000660", "usMU") if k not in K]
    if miss:
        return f"缺 {miss}"
    if not (70 <= tot <= 135):
        return f"實質權重合計 {tot}"
    return ""


def main():
    now = dt.datetime.utcnow() + dt.timedelta(hours=8)
    diag = {"at": now.strftime("%Y-%m-%d %H:%M"), "ok": False, "try": []}
    got = None
    if OFFICIAL:
        # A. Roundhill 官網 CSV：網址從頁面裡找
        st, tx = get(PAGE)
        found = []
        if st == 200:
            found = sorted(set(re.findall(r"""["'(]([^"'()\s]+\.csv[^"'()\s]*)""", tx)))
            diag["page"] = {"len": len(tx), "csv": found[:20], "js": sorted(set(re.findall(r"""src=["']([^"']+\.js[^"']*)""", tx)))[:25],
                            "near": [re.sub(r"\s+", " ", tx[max(0, m.start() - 200):m.start() + 300]) for m in list(re.finditer(r"Download CSV", tx))[:2]]}
        else:
            diag["page"] = {"status": st, "err": tx[:200]}
        if st == 200 and not found:   # 找不到 CSV 連結時，順便看官網的 app.js 裡有沒有（診斷用，之後可據此補上來源 A）
            js = next((u for u in diag["page"]["js"] if u.endswith("assets/js/app.js")), None)
            if js:
                s2, t2 = get("https://www.roundhillinvestments.com/assets/js/app.js", tries=1)
                diag["appjs"] = {"status": s2, "len": len(t2), "csv": [re.sub(r"\s+", " ", t2[max(0, m.start() - 260):m.start() + 160]) for m in list(re.finditer(r"csvlink|\.csv", t2))[:6]]} if s2 == 200 else {"status": s2}
        urls = []
        for u in found:
            if re.search(r"dram|holding", u, re.I):
                u = u if u.startswith("http") else "https://www.roundhillinvestments.com" + ("" if u.startswith("/") else "/") + u
                urls.append(u)
        for u in urls + [c for c in CANDS if c not in urls]:
            st, tx = get(u, tries=1)
            lines, asof = parse_csv(tx) if st == 200 else ([], None)
            K, cash, unk = build(lines)
            tot = round(sum(o["w"] for o in K.values()), 2)
            why = check(K, tot) if lines else (f"status {st}" if st != 200 else "解析不到")
            diag["try"].append({"src": "roundhill", "url": u, "status": st, "len": len(tx), "lines": len(lines), "n": len(K), "tot": tot, "asof": asof, "why": why,
                                "head": re.sub(r"\s+", " ", tx[:400]) if why else ""})
            if not why:
                got = ("roundhill", lines, asof, K, cash, unk)
                break
    # B. stockanalysis
    if not got:
        st, tx = get(SA)
        lines, asof = parse_sa(tx) if st == 200 else ([], None)
        K, cash, unk = build(lines)
        tot = round(sum(o["w"] for o in K.values()), 2)
        why = check(K, tot) if lines else (f"status {st}" if st != 200 else "解析不到")
        diag["try"].append({"src": "stockanalysis", "url": SA, "status": st, "len": len(tx), "lines": len(lines), "n": len(K), "tot": tot, "asof": asof, "why": why,
                            "head": re.sub(r"\s+", " ", tx[:300]) if why else ""})
        if not why:
            got = ("stockanalysis", lines, asof, K, cash, unk)
    if not got:
        FD.write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
        print("失敗，保留舊檔：", json.dumps(diag, ensure_ascii=False)[:3000])
        return 0
    src, lines, asof, K, cash, unk = got
    asof = asof or now.strftime("%Y%m%d")
    # 等值股數：特別股／ADR 用今天的每股權重換算成普通股股數
    cur = {}
    for k, o in K.items():
        eq = o["eq"]
        for _, (sh, ps) in o["oth"].items():
            eq += sh * (ps / o["ps"]) if o["ps"] else sh
        if eq > 0:
            cur[k] = round(eq)
    order = sorted(K, key=lambda k: -K[k]["w"])
    out = {"asof": asof, "src": src, "updated": now.strftime("%Y-%m-%d %H:%M"), "n": len(K), "tot": round(sum(o["w"] for o in K.values()), 2), "cash": round(cash, 2)}
    out["stocks"] = [[k, round(K[k]["w"], 2), round(K[k]["ws"], 2), round(K[k]["ww"], 2), None] for k in order]
    out["nm"] = {k: [re.sub(r"^(us|kr|jp|cn)", "", k), NAME.get(k) or re.sub(r"\s+(CORP(ORATION)?|INC|CO|LTD|PLC|HOLDINGS?|TECHNOLOGY|ELECTRONICS)\b\.?,?", "", K[k]["en"], flags=re.I).strip(" ,.")[:14]] for k in order}
    H = {}
    try:
        H = json.loads(FH.read_text("utf-8")).get("d") or {}
    except Exception:
        pass
    if len(cur) >= len(K) * 0.9:      # 股數幾乎都有才存、才比
        H[asof] = cur
        pd = max((d for d in H if d < asof), default=None)
        if pd:
            P = H[pd]
            out["prev"] = pd
            for r in out["stocks"]:
                k = r[0]
                if k in cur and P.get(k):
                    r[4] = round((cur[k] / P[k] - 1) * 100, 2)
            out["nw"] = [k for k in order if k in cur and k not in P]
            out["out"] = [k for k in P if k not in cur]
            both = [r for r in out["stocks"] if r[4] is not None and r[1] > 0]
            if both:   # 整體部位變化：用「昨天的價值」加權（今天權重 ÷ (1+變化)）
                pv = [(r[1] / (1 + r[4] / 100), r[1]) for r in both if r[4] > -99]
                if pv and sum(p for p, _ in pv) > 0:
                    out["all"] = round((sum(c for _, c in pv) / sum(p for p, _ in pv) - 1) * 100, 2)
        H = {d: H[d] for d in sorted(H)[-40:]}
        FH.write_text(json.dumps({"d": H}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    diag.update({"ok": True, "src": src, "asof": asof, "n": len(K), "tot": out["tot"], "cash": out["cash"], "unk": unk, "shares": len(cur),
                 "lines": [[s, n, w, sh, list(key_of(s, n))] for s, n, w, sh in lines]})
    FD.write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
    F.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"ok {src} {len(K)} 家 asof={asof} 實質合計 {out['tot']}% 現金類 {out['cash']}% 認不得 {unk}", out.get("prev"), out.get("all"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
