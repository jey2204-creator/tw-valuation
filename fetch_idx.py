#!/usr/bin/env python3
"""2026-12-05 掃描頁左上角「加權指數／櫃買指數」小卡＋個股「強弱於大盤」標記用的指數日 K（data/idx.json）

起因：世杰 12/5 01:36 說「想看大盤指數對個股的影響、左上角放加權跟櫃買」→ 01:42 選「② 出 beta、兩個都要（當日＋區間）」。
輸出 data/idx.json：
  {"asof": "YYYYMMDD", "days": [YYYYMMDD…最近 KEEP 個交易日，舊→新],
   "d": {"T00": [[收, 成交金額(億元), 開, 高, 低] | null …對齊 days], "O00": […]},      # 跟 rank.json 的 xk 同一種列
   "s": {"T00": "ooffy…", "O00": "…"},                                              # 每一天的來源：o 官方／f FinMind／y Yahoo／- 沒有
   "mk": {"m": [YYYYMM…], "d": {"T00": [[開,高,低,收,金額(億)] | null …], "O00": […]}}}   # 月K（跟 data/mk/NN.json 同一種列）
  T00＝發行量加權股價指數（上市）、O00＝櫃買指數（上櫃）；代號跟證交所 MIS 的 tse_t00／otc_o00 一致，盤中即時那根由 Worker 提供。
來源（每個日期各欄位：官方 > FinMind > Yahoo；抓不到的沿用上一次的檔）：
  加權  證交所 rwd/zh/TAIEX/MI_5MINS_HIST（某月每日開高低收）＋ rwd/zh/afterTrading/FMTQIK（某月每日成交金額）
  櫃買  櫃買中心 www/zh-tw/afterTrading/tradingIndex（某月每日成交金額＋收盤指數）＋ 指數開高低收（網址有幾個候選，逐一試、結果寫進 diag）
  備援  FinMind TaiwanStockPrice data_id=TAIEX／TPEx（開高低收＋Trading_money）；Yahoo ^TWII／^TWOII（只有開高低收）
這個雲端開發環境連不到以上任何站，只能在 GitHub Actions 上跑；Actions 的 log 抓不下來 → 每個請求的結果寫進 data/idx_diag.json。
"""
import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
OUT, DIAGF = Path("data/idx.json"), Path("data/idx_diag.json")
KEEP = 260            # 日K 保留幾個交易日（分片是 130 日；多留一些給「區間強弱」與週K）
MKEEP = 72            # 月K 保留幾個月
BACK = 13             # 官方來源回補幾個月（要蓋住 KEEP 個交易日；FinMind 有些月份沒有成交金額）
TPE = dt.timezone(dt.timedelta(hours=8))
NOW = dt.datetime.now(TPE)
TODAY = NOW.date()
TOKEN = os.environ.get("FINMIND_TOKEN", "")
DIAG = {"at": NOW.strftime("%F %T"), "req": [], "notes": []}
LAST = {}


def http(url, gap_key=None, gap=0.0, timeout=30, headers=None):
    """回傳 (status, bytes)；gap_key 相同的請求之間至少隔 gap 秒"""
    if gap_key:
        w = LAST.get(gap_key, 0) + gap - time.time()
        if w > 0:
            time.sleep(w)
    h = {"User-Agent": UA, "Accept": "application/json,text/plain,*/*", "Accept-Language": "zh-TW,zh;q=0.9"}
    h.update(headers or {})
    st, raw = 0, b""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            st, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        st = e.code
        try:
            raw = e.read()
        except Exception:
            raw = b""
    except Exception as e:  # noqa
        st, raw = 0, f"{type(e).__name__}: {e}".encode()
    if gap_key:
        LAST[gap_key] = time.time()
    return st, raw


def jget(tag, url, **kw):
    t0 = time.time()
    st, raw = http(url, **kw)
    js = None
    try:
        js = json.loads(raw.decode("utf-8-sig"))
    except Exception:
        pass
    rec = {"tag": tag, "url": re.sub(r"^https?://", "", url)[:110], "status": st, "len": len(raw), "sec": round(time.time() - t0, 1)}
    if js is None:
        rec["head"] = raw[:120].decode("utf-8", "replace")
    DIAG["req"].append(rec)
    return js, rec


def num(v):
    if v is None:
        return None
    try:
        x = float(str(v).replace(",", "").replace("+", "").strip())
    except ValueError:
        return None
    return x if x == x else None


def pdate(s):
    """'115/12/04'、'2026/12/04'、'2026-12-04'、'20261204' → date"""
    s = str(s).strip()
    m = re.match(r"(\d{2,4})[/-](\d{1,2})[/-](\d{1,2})", s) or re.match(r"(\d{4})(\d{2})(\d{2})$", s) or re.match(r"(\d{3})(\d{2})(\d{2})$", s)
    if not m:
        return None
    y, mo, d = (int(x) for x in m.groups())
    if y < 1911:
        y += 1911
    try:
        return dt.date(y, mo, d)
    except ValueError:
        return None


def yi(v, name=""):
    """成交金額 → 億元。欄名有單位就照單位；沒有就用數量級猜（上市／上櫃一天的成交金額落在 100～30,000 億）"""
    v = num(v)
    if v is None or v <= 0:
        return None
    n = str(name)
    if "仟元" in n or "千元" in n:
        return v / 1e5
    if "百萬" in n:
        return v / 1e2
    if "億" in n:
        return v
    if "元" in n:
        return v / 1e8
    for k in (1e8, 1e5, 1e2, 1):
        if 100 <= v / k <= 30000:
            return v / k
    return None


def tables(js):
    """官方 JSON 的幾種長相 → [(fields, rows)]"""
    out = []
    if not isinstance(js, dict):
        return out
    if isinstance(js.get("tables"), list):            # 櫃買新版
        for t in js["tables"]:
            if isinstance(t, dict) and isinstance(t.get("data"), list):
                out.append(([str(x) for x in (t.get("fields") or [])], t["data"]))
    if isinstance(js.get("data"), list):              # 證交所 rwd
        out.append(([str(x) for x in (js.get("fields") or [])], js["data"]))
    if isinstance(js.get("aaData"), list):            # 櫃買舊版
        out.append(([], js["aaData"]))
    return out


def col(fields, *keys, default=None):
    for k in keys:
        for i, f in enumerate(fields):
            if k in f:
                return i
    return default


# ---------------------------------------------------------------- 資料容器：H[code][date] = {"o","h","l","c","v","s"}
RANK = {"-": 0, "y": 1, "f": 2, "o": 3}


def put(H, code, d, src, o=None, h=None, l=None, c=None, v=None):
    """價格：完整開高低收 > 只有收盤；同樣完整度時 官方 > FinMind > Yahoo。成交金額另外比來源。"""
    if not isinstance(d, dt.date) or d > TODAY or d.weekday() > 5:
        return
    r = H[code].setdefault(d, {"o": None, "h": None, "l": None, "c": None, "v": None, "s": "-", "vs": "-", "full": 0})
    if c is not None and c > 0:
        full = 1 if (o and h and l and l - 1e-6 <= min(o, c) and h + 1e-6 >= max(o, c)) else 0
        if (full, RANK[src]) >= (r["full"], RANK[r["s"]]) or r["c"] is None:
            if full:
                r.update(o=o, h=h, l=l, c=c, s=src, full=1)
            else:
                r.update(o=c, h=c, l=c, c=c, s=src, full=0)
    if v is not None and v > 0 and RANK[src] >= RANK[r["vs"]]:
        r.update(v=v, vs=src)


def months_back(n):
    y, m = TODAY.year, TODAY.month
    out = []
    for _ in range(n):
        out.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out


def need_months(H, code):
    """本月一定抓；每月前 5 天也重抓上個月；更早的只補「有收盤＋成交金額的不到 12 天」的月份"""
    out = []
    for i, (y, m) in enumerate(months_back(BACK)):
        n = sum(1 for d, r in H[code].items() if d.year == y and d.month == m and r["c"] and r["v"])
        if i == 0 or (i == 1 and TODAY.day <= 5) or n < 12:
            out.append((y, m))
    return out


# ---------------------------------------------------------------- 加權：證交所
def twse(H):
    ok = 0
    for y, m in need_months(H, "T00"):
        js, rec = jget("twse-ohlc", f"https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date={y}{m:02d}01&response=json", gap_key="twse", gap=3.5)
        n = 0
        for F, R in tables(js):
            io, ih, il, ic = col(F, "開盤", default=1), col(F, "最高", default=2), col(F, "最低", default=3), col(F, "收盤", default=4)
            for r in R:
                d = pdate(r[0]) if r else None
                if d and d.year == y and d.month == m and len(r) > max(io, ih, il, ic):
                    put(H, "T00", d, "o", num(r[io]), num(r[ih]), num(r[il]), num(r[ic]))
                    n += 1
        rec["rows"] = n
        js, rec = jget("twse-val", f"https://www.twse.com.tw/rwd/zh/afterTrading/FMTQIK?date={y}{m:02d}01&response=json", gap_key="twse", gap=3.5)
        k = 0
        for F, R in tables(js):
            iv, ic = col(F, "成交金額", default=2), col(F, "加權股價指數", "指數", default=4)
            for r in R:
                d = pdate(r[0]) if r else None
                if d and d.year == y and d.month == m and len(r) > max(iv, ic):
                    put(H, "T00", d, "o", c=num(r[ic]), v=yi(r[iv], "元"))
                    k += 1
            if R and not rec.get("sample"):
                rec["fields"], rec["sample"] = F[:8], [str(x)[:16] for x in R[-1][:8]]
        rec["rows"] = k
        ok += n + k
        if sum(1 for t in DIAG["req"][-4:] if t["tag"].startswith("twse") and t["status"] != 200) >= 4:
            DIAG["notes"].append("證交所連續失敗，本次停止")
            break
    return ok


# ---------------------------------------------------------------- 櫃買：櫃買中心（網址候選逐一試）
def tpex(H):
    ok = 0
    good = {"val": None, "ohlc": None}
    miss = {"val": 0, "ohlc": 0}
    for y, m in need_months(H, "O00"):
        roc = f"{y - 1911}/{m:02d}"
        cand = {
            "val": [("new", f"https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingIndex?date={y}%2F{m:02d}%2F01&id=&response=json"),
                    ("old", f"https://www.tpex.org.tw/web/stock/aftertrading/daily_trading_index/st41_result.php?l=zh-tw&d={urllib.parse.quote(roc)}&o=json")],
            "ohlc": [("new", f"https://www.tpex.org.tw/www/zh-tw/indexInfo/inx?date={y}%2F{m:02d}%2F01&id=&response=json"),
                     ("new2", f"https://www.tpex.org.tw/www/zh-tw/indexInfo/inxh?date={y}%2F{m:02d}%2F01&id=&response=json"),
                     ("old", f"https://www.tpex.org.tw/web/stock/iNdex_info/inxh/Inx_result.php?l=zh-tw&d={urllib.parse.quote(roc)}&o=json")],
        }
        for kind in ("val", "ohlc"):
            if miss[kind] >= 2:                                                # 連兩個月所有候選都失敗 → 這種資料本次不再試
                continue
            order = sorted(cand[kind], key=lambda x: x[0] != good[kind])       # 上個月成功的那個先試
            if good[kind]:
                order = order[:1]
            miss[kind] += 1
            for name, url in order:
                js, rec = jget(f"tpex-{kind}-{name}", url, gap_key="tpex", gap=2.0)
                n = 0
                for F, R in tables(js):
                    if kind == "val":
                        iv, ic = col(F, "金額", default=2), col(F, "櫃買指數", "指數", default=4)
                        vn = F[iv] if F and iv < len(F) else "仟元"
                        for r in R:
                            d = pdate(r[0]) if r else None
                            if d and d.year == y and d.month == m and len(r) > max(iv, ic):      # 舊版 php 會忽略日期參數 → 月份不對的不收
                                put(H, "O00", d, "o", c=num(r[ic]), v=yi(r[iv], vn))
                                n += 1
                    else:
                        io, ih, il, ic = col(F, "開市", "開盤", default=1), col(F, "最高", default=2), col(F, "最低", default=3), col(F, "收市", "收盤", default=4)
                        for r in R:
                            d = pdate(r[0]) if r else None
                            if d and d.year == y and d.month == m and len(r) > max(io, ih, il, ic):
                                o, h, l, c = num(r[io]), num(r[ih]), num(r[il]), num(r[ic])
                                if o and h and l and c and l <= min(o, c) + 1e-6 and h >= max(o, c) - 1e-6 and 20 < c < 5000:
                                    put(H, "O00", d, "o", o, h, l, c)
                                    n += 1
                    if R and not rec.get("sample"):
                        rec["fields"], rec["sample"] = F[:8], [str(x)[:16] for x in R[-1][:8]]
                rec["rows"] = n
                if n:
                    good[kind] = name
                    miss[kind] = 0
                    ok += n
                    break
        if miss["val"] >= 2 and miss["ohlc"] >= 2:
            DIAG["notes"].append("櫃買中心兩種資料都抓不到，本次停止（改用備援）")
            break
    DIAG["tpex_good"] = good
    return ok


# ---------------------------------------------------------------- 備援：FinMind、Yahoo
def finmind(H, code, data_id, start):
    q = {"dataset": "TaiwanStockPrice", "data_id": data_id, "start_date": start.isoformat()}
    js, rec = jget(f"finmind-{data_id}", "https://api.finmindtrade.com/api/v4/data?" + urllib.parse.urlencode(q), timeout=90,
                   headers={"Authorization": "Bearer " + TOKEN} if TOKEN else None)
    rows = (js or {}).get("data") or []
    n = 0
    for x in rows:
        d, c = pdate(x.get("date")), num(x.get("close"))
        if not d or not c:
            continue
        put(H, code, d, "f", num(x.get("open")), num(x.get("max")), num(x.get("min")), c, yi(x.get("Trading_money")))
        n += 1
    rec["rows"] = n
    if rows:
        rec["sample"] = {k: rows[-1].get(k) for k in ("date", "open", "max", "min", "close", "Trading_money")}
    return n


def yahoo(H, code, sym, rng="1y", itv="1d", monthly=None):
    js, rec = jget(f"yahoo-{sym}-{itv}", f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval={itv}", gap_key="yh", gap=1.5)
    r = ((js or {}).get("chart", {}).get("result") or [None])[0]
    n = 0
    if r and r.get("timestamp"):
        q = r["indicators"]["quote"][0]
        for i, ts in enumerate(r["timestamp"]):
            d = dt.datetime.fromtimestamp(ts, TPE).date()
            o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
            if None in (o, h, l, c) or c <= 0:
                continue
            if monthly is not None:
                monthly[f"{d:%Y%m}"] = [o, h, l, c, None]
            else:
                put(H, code, d, "y", o, h, l, c)
            n += 1
    rec["rows"] = n
    return n


# ---------------------------------------------------------------- 2026-12-07：美股三大指數（那斯達克、費半、道瓊）→ idx.json 的 "us"
# 世杰 12/7 17:38 選「① 釘在加權、櫃買後面」出 beta。只用 Yahoo（日K＋10 年月K）；日期＝美東交易日；量＝成交股數（億股，費半沒有量）。
# 抓不到就沿用上一次的 "us"，不影響加權／櫃買。
US = (("IXIC", "^IXIC"), ("SOX", "^SOX"), ("GSPC", "^GSPC"), ("DJI", "^DJI"))   # 2026-12-07 18:35：加 S&P500（世杰選「② 加 S&P500、保留道瓊」）


def us_chart(sym, rng, itv):
    js, rec = jget(f"yahoo-{sym}-{itv}", f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval={itv}", gap_key="yh", gap=1.5)
    r = ((js or {}).get("chart", {}).get("result") or [None])[0]
    out = []
    if not r or not r.get("timestamp"):
        rec["rows"] = 0
        return out
    off = (r.get("meta") or {}).get("gmtoffset", -18000)
    end = (((r.get("meta") or {}).get("currentTradingPeriod") or {}).get("regular") or {}).get("end") or 0
    q = r["indicators"]["quote"][0]
    now = time.time()
    for i, ts in enumerate(r["timestamp"]):
        o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
        v = (q.get("volume") or [None] * (i + 1))[i]
        d = dt.datetime.fromtimestamp(ts + off + (43200 if itv == "1mo" else 0), dt.timezone.utc).date()
        if None in (o, h, l, c) or c <= 0:
            if c and c > 0 and itv == "1d":            # 外匯常見：前一天只有收盤、開高低是空的 → 用收盤補
                o, h, l = (x if x is not None else c for x in (o, h, l))
                rec.setdefault("fill", []).append(str(d))
            else:
                rec.setdefault("skip", []).append(str(d))
                continue   # 月K 的時間戳是月初 0 點（夏令時間），加半天才不會掉到上個月
        out.append((d, o, h, l, c, v or 0))
    if itv == "1d" and out and end and now < end and out[-1][0] == dt.datetime.fromtimestamp(end + off, dt.timezone.utc).date():
        out.pop()                                   # 美股盤中（台北 22:30～05:00）那根還沒收，不存
    rec["rows"] = len(out)
    for k in ("fill", "skip"):
        if k in rec:
            rec[k] = rec[k][-8:]
    rec["last_ts"] = [str(dt.datetime.fromtimestamp(t + off, dt.timezone.utc)) for t in r["timestamp"][-3:]]
    if out:
        rec["sample"] = [str(out[-1][0])] + [rd(x) for x in out[-1][1:5]]
    return out


def us_block(old):
    D, M = {}, {}
    for code, sym in US:
        D[code] = {d: [rd(c), rd(v / 1e8, 2), rd(o), rd(h), rd(l)] for d, o, h, l, c, v in us_chart(sym, "2y", "1d")}
        M[code] = {f"{d:%Y%m}": [rd(o), rd(h), rd(l), rd(c), None] for d, o, h, l, c, v in us_chart(sym, "10y", "1mo")}
        by = {}                                     # 近 2 年的月K 用日K 合併（Yahoo 月K 的最後一根常常只有最新那天）
        for d in sorted(D[code]):
            by.setdefault(f"{d:%Y%m}", []).append(D[code][d])
        for i, (ym, rs) in enumerate(sorted(by.items())):
            if i or len(rs) >= 15:                  # 最早那個月可能只有半個月 → 留 Yahoo 的
                M[code][ym] = [rs[0][2], max(r[3] for r in rs), min(r[4] for r in rs), rs[-1][0], None]
    days = sorted(set().union(*[set(D[c]) for c in D]))[-KEEP:]
    if len(days) < 30 or sum(1 for c in D if len(D[c]) >= 30) < len(US):
        DIAG["notes"].append(f"美股指數抓不完整（{ {c: len(D[c]) for c in D} }），沿用上一次")
        return old.get("us")
    ms = sorted(set().union(*[set(M[c]) for c in M]))[-MKEEP:]
    us = {"asof": f"{days[-1]:%Y%m%d}", "days": [f"{d:%Y%m%d}" for d in days], "d": {c: [D[c].get(d) for d in days] for c in D},
          "mk": {"m": ms, "d": {c: [M[c].get(m) for m in ms] for c in M}}}
    DIAG["us"] = {c: {"day": us["asof"], "row": us["d"][c][-1], "n": len(D[c]), "months": len(M[c])} for c in D}
    return us


# 2026-12-07 20:12：日韓指數（世杰選「① 加兩張＋🌏日韓開關」，順序 KOSPI → 日經）→ idx.json 的 "as"
# 各自的交易日（假日不同），格式 {KS11:{days, d:[[收,量億股,開,高,低]], mk:{m, d}}, N225:{...}}
ASIA = (("KS11", "^KS11"), ("N225", "^N225"))
# 2026-12-07 20:25：匯率（世杰選「① 兩張卡＋💱匯率開關」）→ idx.json 的 "fx"，格式同 "as"；日期＝UTC（Yahoo 外匯 gmtoffset 0）
FX = (("TWD", "TWD=X"), ("DXY", "DX-Y.NYB"))


# 2026-12-10：KOSPI 的成交量（世杰 09:46 選「② 沒量的卡寫『指數無量』＋ KOSPI 補 Naver 量」）
# Yahoo ^KS11 的日K量幾乎都是 0（偶爾 0.01 億股的怪值）、最新一天也常晚一天 → 用 Naver 補量；Yahoo 沒有的日子（完整開高低收）也補上。
# 欄位與量的單位沒在這個雲端環境實測過（連不到 Naver）→ 第一筆原始資料、判斷出的單位都寫進 idx_diag.json 的 req／kospi_nv。
NVH = {"Referer": "https://m.stock.naver.com/", "Origin": "https://m.stock.naver.com", "Accept-Language": "ko-KR,ko;q=0.9"}
KST = dt.timezone(dt.timedelta(hours=9))


def _nv_rows(js):
    if isinstance(js, list):
        return js
    if isinstance(js, dict):
        for k in ("priceInfos", "result", "items", "data"):
            if isinstance(js.get(k), list):
                return js[k]
    return []


def _nv_pick(x, *ks):
    for k in ks:
        if x.get(k) not in (None, ""):
            return num(x[k])
    return None


def naver_kospi():
    """回傳 {date: [o, h, l, c, 原始量]}、來源字串"""
    out, src = {}, ""
    st = (TODAY - dt.timedelta(days=760)).strftime("%Y%m%d") + "0000"
    en = TODAY.strftime("%Y%m%d") + "2359"
    tries = [("naver-KOSPI-day", f"https://api.stock.naver.com/chart/domestic/index/KOSPI/day?startDateTime={st}&endDateTime={en}")]
    tries += [(f"naver-KOSPI-price-p{i}", f"https://m.stock.naver.com/api/index/KOSPI/price?pageSize=60&page={i}") for i in range(1, 6)]
    for tag, url in tries:
        if src and tag.startswith("naver-KOSPI-price"):
            break                                    # 第一個網址就拿到了，不用翻頁
        js, rec = jget(tag, url, gap_key="nv", gap=1.0, headers=NVH)
        rows = _nv_rows(js)
        if rows and isinstance(rows[0], dict):
            rec["keys"] = sorted(rows[0].keys())[:20]
            rec["first"] = {k: rows[-1].get(k) for k in list(rows[-1])[:12]}
        n = 0
        for x in rows:
            if not isinstance(x, dict):
                continue
            d = pdate(x.get("localDate") or x.get("localTradedAt") or x.get("date") or x.get("tradeDate") or "")
            c = _nv_pick(x, "closePrice", "closePriceRaw", "close")
            if not d or not c or c <= 0:
                continue
            o = _nv_pick(x, "openPrice", "openPriceRaw", "open")
            h = _nv_pick(x, "highPrice", "highPriceRaw", "high")
            l = _nv_pick(x, "lowPrice", "lowPriceRaw", "low")
            v = _nv_pick(x, "accumulatedTradingVolume", "accumulatedTradingVolumeRaw", "tradingVolume", "volume")
            out[d] = [o, h, l, c, v]
            n += 1
        rec["rows"] = n
        if n and not tag.startswith("naver-KOSPI-price"):
            src = "day"
            break
        if n:
            src = "price"
        elif tag.startswith("naver-KOSPI-price"):
            break
    return out, src


def kospi_fill(D):
    """D＝as_block 的 {date: [收, 量億股, 開, 高, 低]}；用 Naver 補量與缺的日子（原地修改）"""
    info = {"fill_v": 0, "add": 0, "diff": []}
    try:
        N, src = naver_kospi()
    except Exception as e:  # noqa
        DIAG["notes"].append(f"Naver KOSPI 失敗 {type(e).__name__}: {e}")
        return
    info["src"], info["n"] = src, len(N)
    vs = sorted(r[4] for r in N.values() if r[4] and r[4] > 0)
    k = None
    if vs:
        med = vs[len(vs) // 2]
        info["raw_med"] = med
        for kk, lab in ((1e8, "股"), (1e5, "千股")):          # 換成億股後要落在 0.5～100（KOSPI 一天約 3～15 億股）
            if 0.5 <= med / kk <= 100:
                k, info["unit"] = kk, lab
                break
        if k is None:
            DIAG["notes"].append(f"Naver KOSPI 量的單位看不出來（中位數 {med}），量不補")
    now_k = dt.datetime.now(KST)
    for d, (o, h, l, c, v) in N.items():
        vy = rd(v / k, 2) if k and v and v > 0 else 0
        if d in D:
            r = D[d]
            if r[0] and abs(c / r[0] - 1) > 0.01 and len(info["diff"]) < 5:
                info["diff"].append([str(d), r[0], c])
                continue                             # 收盤對不上（可能日期錯位）→ 這天不補
            if vy and (not r[1] or r[1] < 0.05):
                r[1] = vy
                info["fill_v"] += 1
        elif o and h and l and d <= now_k.date() and not (d == now_k.date() and now_k.hour * 60 + now_k.minute < 15 * 60 + 45):
            D[d] = [rd(c), vy, rd(o), rd(h), rd(l)]   # 韓股 15:30 收盤；當天收盤前那根還沒收，不存
            info["add"] += 1
    for d, r in D.items():                           # Yahoo 的 0.01 億股怪值 → 當沒有量
        if r[1] and r[1] < 0.05:
            r[1] = 0
    DIAG["kospi_nv"] = info


def as_block(old, key="as", pairs=ASIA):
    out = dict((old or {}).get(key) or {})
    for code, sym in pairs:
        try:
            D = {d: [rd(c), rd(v / 1e8, 2), rd(o), rd(h), rd(l)] for d, o, h, l, c, v in us_chart(sym, "2y", "1d")}
            if code == "KS11" and len(D) >= 30:
                kospi_fill(D)
            if len(D) < 30:
                DIAG["notes"].append(f"{code} 日K 只有 {len(D)} 筆，沿用上一次")
                continue
            M = {f"{d:%Y%m}": [rd(o), rd(h), rd(l), rd(c), None] for d, o, h, l, c, v in us_chart(sym, "10y", "1mo")}
            by = {}
            for d in sorted(D):
                by.setdefault(f"{d:%Y%m}", []).append(D[d])
            for i, (ym, rs) in enumerate(sorted(by.items())):
                if i or len(rs) >= 15:
                    M[ym] = [rs[0][2], max(r[3] for r in rs), min(r[4] for r in rs), rs[-1][0], rd(sum(r[1] for r in rs), 2) if all(r[1] for r in rs) else None]
            days = sorted(D)[-KEEP:]
            ms = sorted(M)[-MKEEP:]
            out[code] = {"days": [f"{d:%Y%m%d}" for d in days], "d": [D[d] for d in days], "mk": {"m": ms, "d": [M[m] for m in ms]}}
            DIAG.setdefault(key, {})[code] = {"day": out[code]["days"][-1], "row": out[code]["d"][-1], "n": len(D), "months": len(M)}
        except Exception as e:  # noqa
            DIAG["notes"].append(f"{code} 失敗 {type(e).__name__}: {e}")
    return out or None


# ---------------------------------------------------------------- 主流程
def rd(x, nd=2):
    if x is None:
        return None
    x = round(x, nd)
    return int(x) if x == int(x) else x


def main():
    old = {}
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:
        pass
    old_all = old
    H = {"T00": {}, "O00": {}}
    for code in H:                                   # 上一次的檔 → 容器（保留來源等級，備援不會蓋掉官方）
        ss = (old.get("s") or {}).get(code, "")
        for i, ds in enumerate(old.get("days") or []):
            r = ((old.get("d") or {}).get(code) or [])[i] if i < len((old.get("d") or {}).get(code) or []) else None
            d = pdate(ds)
            if r and d:
                s = ss[i] if i < len(ss) and ss[i] in RANK else "y"
                H[code][d] = {"c": r[0], "v": r[1] or None, "o": r[2], "h": r[3], "l": r[4], "s": s, "vs": "y" if r[1] else "-",
                              "full": 0 if r[2] == r[3] == r[4] == r[0] else 1}     # 成交金額的來源沒有存 → 當最低等級，官方來了會蓋掉
    MK = {c: dict(zip((old.get("mk") or {}).get("m") or [], ((old.get("mk") or {}).get("d") or {}).get(c) or [])) for c in H}
    MK = {c: {k: v for k, v in m.items() if v} for c, m in MK.items()}

    n_tw = twse(H)
    n_tp = tpex(H)
    start = TODAY - dt.timedelta(days=MKEEP * 31 + 40)
    first = {c: len(H[c]) < 200 or len(MK[c]) < 24 for c in H}
    for code, fid, ysym in (("T00", "TAIEX", "^TWII"), ("O00", "TPEx", "^TWOII")):
        recent = sorted(H[code])[-30:]
        bad = first[code] or len(recent) < 30 or any(H[code][d]["s"] != "o" or not H[code][d]["v"] for d in recent)
        nf = 0
        if bad:                                      # 官方有缺（或第一次要長歷史做月K）才問備援
            nf = finmind(H, code, fid, start if first[code] else TODAY - dt.timedelta(days=420))
        recent = sorted(H[code])[-30:]
        if len(H[code]) < 130 or any(not H[code][d]["full"] for d in recent):      # 只有收盤、沒有開高低的日子 → 用 Yahoo 補
            yahoo(H, code, ysym)
        if len(MK[code]) < 24 and nf < 400:           # 月K 長歷史：FinMind 沒拿到才用 Yahoo 月K
            ym = {}
            yahoo(H, code, ysym, rng="10y", itv="1mo", monthly=ym)
            for k, v in ym.items():
                MK[code].setdefault(k, [rd(x) for x in v])

    # 每天的漲跌幅超過 ±12% 視為壞資料（指數不可能）→ 丟掉非官方的那一筆
    for code in H:
        ds = sorted(d for d, r in H[code].items() if r["c"])
        for a, b in zip(ds, ds[1:]):
            k = H[code][b]["c"] / H[code][a]["c"]
            if not 0.88 < k < 1.12:
                DIAG["notes"].append(f"{code} {a}→{b} 跳 {k:.3f}")
                x = b if RANK[H[code][b]["s"]] <= RANK[H[code][a]["s"]] else a
                if H[code][x]["s"] != "o":
                    del H[code][x]

    # 月K：用手上的日K合併（完整月份才蓋掉舊的；本月每次重算）
    for code in H:
        by = {}
        for d in sorted(H[code]):
            r = H[code][d]
            if r["c"]:
                by.setdefault(f"{d:%Y%m}", []).append(r)
        for ym, rs in by.items():
            if len(rs) >= 15 or ym == f"{TODAY:%Y%m}" or ym not in MK[code]:
                vs = [r["v"] for r in rs if r["v"]]
                MK[code][ym] = [rd(rs[0]["o"]), rd(max(r["h"] for r in rs)), rd(min(r["l"] for r in rs)), rd(rs[-1]["c"]), rd(sum(vs), 0) if len(vs) >= len(rs) * 0.8 else None]

    days = sorted(d for d in H["T00"] if H["T00"][d]["c"])[-KEEP:]
    if len(days) < 30:                               # 加權完全抓不到：用櫃買的日期，還是不行就不寫檔
        days = sorted(d for d in H["O00"] if H["O00"][d]["c"])[-KEEP:]
    DIAG["n"] = {"twse": n_tw, "tpex": n_tp, "days": len(days), **{c: len(H[c]) for c in H}}
    if len(days) < 30:
        DIAG["notes"].append("日K 不到 30 天，不寫 idx.json")
        DIAGF.write_text(json.dumps(DIAG, ensure_ascii=False, indent=1), encoding="utf-8")
        raise SystemExit(1)
    out = {"asof": f"{days[-1]:%Y%m%d}", "builtAt": NOW.strftime("%F %T"), "days": [f"{d:%Y%m%d}" for d in days], "d": {}, "s": {}}
    for code in H:
        rows, ss = [], ""
        for d in days:
            r = H[code].get(d)
            if r and r["c"]:
                rows.append([rd(r["c"]), rd(r["v"], 1) or 0, rd(r["o"]), rd(r["h"]), rd(r["l"])])
                ss += r["s"] if r["s"] in "ofy" else "y"
            else:
                rows.append(None)
                ss += "-"
        out["d"][code], out["s"][code] = rows, ss
    ms = sorted(set(MK["T00"]) | set(MK["O00"]))[-MKEEP:]
    out["mk"] = {"m": ms, "d": {c: [MK[c].get(m) for m in ms] for c in H}}
    try:
        us = us_block(old_all)
    except Exception as e:  # noqa
        DIAG["notes"].append(f"美股指數失敗 {type(e).__name__}: {e}")
        us = old_all.get("us")
    if us:
        out["us"] = us
    asb = as_block(old_all)
    if asb:
        out["as"] = asb
    fxb = as_block(old_all, "fx", FX)
    if fxb:
        out["fx"] = fxb
    DIAG["last"] = {c: {"day": out["days"][-1], "row": out["d"][c][-1], "src": out["s"][c][-5:], "official": out["s"][c].count("o"),
                        "finmind": out["s"][c].count("f"), "yahoo": out["s"][c].count("y"), "none": out["s"][c].count("-"),
                        "v0": sum(1 for r in out["d"][c] if r and not r[1]), "months": sum(1 for x in out["mk"]["d"][c] if x)} for c in H}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    DIAGF.write_text(json.dumps(DIAG, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(DIAG["n"]), json.dumps(DIAG["last"], ensure_ascii=False))


if __name__ == "__main__":
    main()
