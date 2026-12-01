"""外資買賣 ETF（2026-12-02，世杰要「觀察外資買什麼 ETF、是不是大賣 ETF 殺盤、低檔反轉大買」→ 方案 A＋B）

來源（可指定日期查歷史）：
  上市三大法人  www.twse.com.tw/rwd/zh/fund/T86?selectType=0099P（只有 ETF；抓不到再用 ALLBUT0999 過濾 00 開頭）
  上櫃三大法人  www.tpex.org.tw/www/zh-tw/insti/dailyTrade?sect=EW（過濾 00 開頭）
  收盤價、名稱  沿用 fetch_rank.py 的 data/rank/YYYYMMDD.json 的 e（ETF 日K）與 data/rank/names.json → 要在它之後執行

每個交易日一個快取檔 data/fetf/YYYYMMDD.json = {"src":["iL","iO"], "i":{代號:[外資股, 投信股, 自營股]}}
輸出 data/fetf.json：
  {asof, days:[舊→新，最多 20 天], nm:{代號:[名稱, 類別, 市場]},
   d:{代號:{"f":[外資張…], "t":[投信張…], "s":[自營張…], "p":[收盤…], "c":[漲跌%…]}}}   ← 每個陣列跟 days 對齊，缺資料為 null
類別：槓桿／反向／市值／主動／高息／主題／海外／債券／商品／其他（先看 data/etf.json 的固定名單類別，沒有再依代號尾碼＋名稱判斷）
台股正2／反1（多空儀表用）＝名稱含 台灣／臺灣／加權／台指 的 L／R。
用法：python fetch_fetf.py
"""
import json, re, time, datetime as dt
from pathlib import Path
import fetch_momentum as fm

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data"
RANK = OUT / "rank"
CACHE = OUT / "fetf"
NDAYS = 20
MAX_REQ = 80
BUDGET = 10 * 60
T0 = time.time()
ETF = re.compile(r"^00[0-9A-Z]{2,4}$")
diag, errs = {}, []

MKT_CAP = {"0050", "006208", "009816", "00922", "00692", "0051", "006204", "00850", "00921", "00923", "00905", "006203", "00912"}
OVERSEA = re.compile(r"美|NASDAQ|那斯達克|S&P|標普|費城|道瓊|日本|日經|東證|韓|中國|滬深|上証|上證|深証|中証|恒生|香港|印度|越南|歐洲|全球|世界|國際|亞|新興|FANG|德國|英國|澳洲|東協|南非|巴西|以色列|俄")
HIGH_DIV = re.compile(r"高息|高股息|股息|收益|優息|配息|填息|股利|月月")
MKT_NAME = re.compile(r"台灣50|臺灣50|TOP50|領袖50|市值|寶島|中型100|台灣卓越50")
TW_IDX = re.compile(r"台灣|臺灣|加權|台指|臺指")


def ok_etf(c):
    c = str(c).strip()
    return c if ETF.match(c) else None


def twse_inst(d):
    for sel in ("0099P", "ALLBUT0999"):
        js = fm.get(f"https://www.twse.com.tw/rwd/zh/fund/T86?date={d:%Y%m%d}&selectType={sel}&response=json", "twse")
        for fields, rows in fm.tables_of(js):
            fs = [str(f) for f in fields]
            ic = fm.col(fs, "證券代號")
            jf = fm.col(fs, "外", "買賣超", prefer="不含")
            jt = fm.col(fs, "投信", "買賣超")
            jd = next((i for i, f in enumerate(fs) if f == "自營商買賣超股數"), None)
            ja = fm.col(fs, "三大法人買賣超")
            if None in (ic, jf, jt) or (jd is None and ja is None):
                continue
            out = {}
            for r in rows:
                c = ok_etf(r[ic])
                if not c:
                    continue
                f_, t_ = fm.num(r[jf]) or 0, fm.num(r[jt]) or 0
                dl = (fm.num(r[jd]) or 0) if jd is not None else (fm.num(r[ja]) or 0) - f_ - t_
                out[c] = [f_, t_, dl]
            if out:
                diag["iL"] = {"sel": sel, "rows": len(out), "fields": fs[:20]}
                return out
        diag.setdefault("iL_miss", []).append(f"{d:%m%d} {sel} stat={str(js.get('stat', ''))[:30] if isinstance(js, dict) else ''}")
    return None


def tpex_inst(d):
    u = f"https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date={d:%Y}%2F{d:%m}%2F{d:%d}&response=json"
    js = fm.get(u, "tpex")
    rd = fm.resp_date(js)
    if rd is not None and rd != d:
        diag.setdefault("iO_miss", []).append(f"{d:%m%d}->{rd:%m%d}")
        return None
    for fields, rows in fm.tables_of(js):
        if fields and len(fields) < 24:
            continue
        out, nall = {}, 0
        for r in rows:
            if len(r) < 24:
                continue
            nall += 1
            c = ok_etf(r[0])
            if not c:
                continue
            f_, fa, t_, a = fm.num(r[4]) or 0, fm.num(r[10]) or 0, fm.num(r[13]) or 0, fm.num(r[23]) or 0
            out[c] = [f_, t_, a - fa - t_]
        diag["iO"] = {"rows": nall, "etf": len(out), "fields": [str(f) for f in fields][:24]}
        return out            # 上櫃 ETF 可能 0 檔也算有資料（當天有表）
    return None


SOURCES = {"iL": twse_inst, "iO": tpex_inst}


def days_avail():
    ds = sorted(f.stem for f in RANK.glob("2*.json"))
    return ds[-(NDAYS + 1):]                      # 多一天算第一天的漲跌%


def load(day):
    f = CACHE / f"{day}.json"
    try:
        return json.loads(f.read_text("utf-8")) if f.exists() else {}
    except Exception:
        return {}


def collect(days):
    CACHE.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.utcnow() + dt.timedelta(hours=8)
    fails = {}
    for day in reversed(days):
        d = dt.date(int(day[:4]), int(day[4:6]), int(day[6:]))
        rec = load(day)
        src = set(rec.get("src", []))
        changed = False
        for k, fn in SOURCES.items():
            if k in src or fails.get(k, 0) >= 3:
                continue
            if fm.nreq >= MAX_REQ or time.time() - T0 > BUDGET:
                break
            try:
                r = fn(d)
            except Exception as e:
                fails[k] = fails.get(k, 0) + 1
                errs.append(f"{day} {k}: {str(e)[:80]}")
                continue
            if r is None:
                if d < now.date():
                    fails[k] = fails.get(k, 0) + 1
                errs.append(f"{day} {k}: 無資料或日期不符")
                continue
            rec.setdefault("i", {}).update(r)
            src.add(k)
            rec["src"] = sorted(src)
            changed = True
        if changed:
            (CACHE / f"{day}.json").write_text(json.dumps(rec, ensure_ascii=False, separators=(",", ":")), "utf-8")
        if fm.nreq >= MAX_REQ or time.time() - T0 > BUDGET:
            errs.append(f"達到單次上限（{fm.nreq} 次請求），下次繼續回補")
            break
    for f in CACHE.glob("*.json"):
        if f.stem < days[0]:
            f.unlink()


def fixed_cats():
    try:
        return {c: s.split("｜")[0] for c, s in json.loads((OUT / "etf.json").read_text("utf-8"))["stocks"]}
    except Exception:
        return {}


def cat_of(c, name, fixed):
    tail = c[-1]
    if tail == "L":
        return "槓桿"
    if tail == "R":
        return "反向"
    if tail == "A":
        return "主動"
    if tail in "BCD":
        return "債券"
    if tail == "U":
        return "商品"
    if tail in "KT":
        return "其他"
    f = fixed.get(c)
    if f in ("市值", "高息"):
        return f
    if f in ("美國", "日本", "韓國", "中國", "全球", "跨國產業"):
        return "海外"
    if c in MKT_CAP or MKT_NAME.search(name):
        return "市值"
    if OVERSEA.search(name):
        return "海外"
    if HIGH_DIV.search(name):
        return "高息"
    return "主題"


def build(days):
    names = {}
    try:
        names = json.loads((RANK / "names.json").read_text("utf-8"))
    except Exception:
        pass
    fixed = fixed_cats()
    px = {}
    for day in days:
        try:
            px[day] = json.loads((RANK / f"{day}.json").read_text("utf-8")).get("e", {})
        except Exception:
            px[day] = {}
    recs = {day: load(day).get("i", {}) for day in days}
    show = [d for d in days[1:] if recs.get(d)] if len(days) > 1 else days
    if not show:
        return None
    codes = set()
    for d in show:
        codes.update(recs[d])
    out, nm = {}, {}
    for c in sorted(codes):
        f, t, s, p, ch = [], [], [], [], []
        for d in show:
            r = recs[d].get(c)
            f.append(round(r[0] / 1000) if r else None)
            t.append(round(r[1] / 1000) if r else None)
            s.append(round(r[2] / 1000) if r else None)
            e = px[d].get(c)
            p.append(e[0] if e else None)
            pi = days.index(d) - 1
            pe = px[days[pi]].get(c) if pi >= 0 else None
            ch.append(round((e[0] / pe[0] - 1) * 100, 2) if e and pe and e[0] and pe[0] else None)
        if not any(f) and not any(t):
            continue
        n = names.get(c, [c, ""])
        cat = cat_of(c, n[0], fixed)
        if cat in ("槓桿", "反向") and TW_IDX.search(n[0]):
            cat += "台"
        nm[c] = [n[0], cat, n[1] if len(n) > 1 else ""]
        out[c] = {"f": f, "t": t, "s": s, "p": p, "c": ch}
    return {"asof": show[-1], "days": show, "nm": nm, "d": out}


def main():
    days = days_avail()
    collect(days)
    res = build(days) or {"asof": None, "days": [], "nm": {}, "d": {}}
    res["updated"] = (dt.datetime.utcnow() + dt.timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")
    res["diag"] = {"req": fm.nreq, "secs": int(time.time() - T0), "errors": errs[:20], **diag}
    (OUT / "fetf.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"fetf.json: {len(res['d'])} 檔、{len(res['days'])} 天，請求 {fm.nreq} 次，錯誤 {len(errs)}")


if __name__ == "__main__":
    main()
