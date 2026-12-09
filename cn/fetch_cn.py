"""陸股估值看板：東方財富（財報＋股價）→ cn/data/{代號}.json、cn/data/index.json
用法：python cn/fetch_cn.py                 # 抓 THEMES 全部
     python cn/fetch_cn.py 601138 300308   # 指定代號
只用 Python 標準函式庫，不用金鑰。輸出格式與 kr/fetch_kr.py 相同（前端 cn/index.html 由 kr/index.html 改來）。

財報：東方財富數據中心（RPT_DMSK_FN_INCOME／BALANCE／CASHFLOW 累計值 → 拆單季；RPT_LICO_FN_CPD 的 BPS、基本 EPS）
股價：騰訊日 K（前復權），失敗依序改用 Yahoo（還原收盤）、東方財富。GitHub Actions 連東方財富行情常被擋。EPS 一律用「歸母淨利 ÷ 現行總股本」，送轉股不用另外調整，河流圖前後可比。
"""
import json, os, sys, time, datetime as dt
from pathlib import Path
import urllib.request, urllib.parse

# ---------- 追蹤清單：主題 → [(代號, 中文名, 旗標)], [(台股代號, 名稱)] ；旗標 C = 循環股（以淨值比為主） ----------
THEMES = [
    ("🖥️ 伺服器", [("601138", "工業富聯", ""), ("000977", "浪潮信息", ""), ("603019", "中科曙光", ""),
                 ("000938", "紫光股份", "")],
     [("2317", "鴻海"), ("2382", "廣達"), ("3231", "緯創"), ("6669", "緯穎"), ("2356", "英業達"), ("2345", "智邦")]),
    ("🧱 先進封裝／設備", [("600584", "長電科技", ""), ("002156", "通富微電", ""), ("002185", "華天科技", ""),
                       ("688082", "盛美上海", "")],
     [("3711", "日月光投控"), ("3131", "弘塑"), ("3583", "辛耘"), ("6187", "萬潤")]),
    ("🏭 晶圓代工", [("688981", "中芯國際", "C"), ("688347", "華虹公司", "C")],
     [("2330", "台積電"), ("2303", "聯電"), ("5347", "世界")]),
    ("❄️ 散熱／電源", [("002837", "英維克", ""), ("301018", "申菱環境", ""), ("300499", "高瀾股份", ""),
                    ("300602", "飛榮達", ""), ("002851", "麥格米特", ""), ("300870", "歐陸通", ""),
                    ("002364", "中恆電氣", "")],
     [("3017", "奇鋐"), ("3324", "雙鴻"), ("3653", "健策"), ("2308", "台達電"), ("2301", "光寶科")]),
    ("🟩 PCB／EMS", [("600183", "生益科技", ""), ("002463", "滬電股份", ""), ("300476", "勝宏科技", ""),
                    ("002916", "深南電路", ""), ("688183", "生益電子", "")],
     [("2383", "台光電"), ("6274", "台燿"), ("2368", "金像電"), ("3037", "欣興")]),
    ("💡 矽光子／CPO", [("300308", "中際旭創", ""), ("300502", "新易盛", ""), ("300394", "天孚通信", ""),
                     ("002281", "光迅科技", ""), ("603083", "劍橋科技", "")],
     [("3081", "聯亞"), ("4979", "華星光"), ("3363", "上詮"), ("3163", "波若威")]),
    ("🎯 AI 晶片／記憶體", [("688256", "寒武紀", ""), ("688041", "海光信息", ""), ("688521", "芯原股份", "")],
     [("3661", "世芯-KY"), ("3443", "創意"), ("2454", "聯發科"), ("5274", "信驊")]),
    ("🔋 電池／儲能", [("300750", "寧德時代", ""), ("002594", "比亞迪", ""), ("300014", "億緯鋰能", ""),
                    ("300274", "陽光電源", ""), ("300207", "欣旺達", ""), ("002074", "國軒高科", "")],
     [("6781", "AES-KY"), ("6121", "新普"), ("3211", "順達"), ("3323", "加百裕"), ("4931", "新盛力"),
      ("2308", "台達電"), ("1519", "華城"), ("6806", "森崴能源")]),
]
CFG = {c: dict(theme=th, zh=zh, flags=f, tw=tw) for th, items, tw in THEMES for c, zh, f in items}
STOCKS = list(CFG)

YEARS = 6
OUT = Path(__file__).resolve().parent / "data"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
CST = dt.timezone(dt.timedelta(hours=8))
TODAY = dt.datetime.now(CST).date()
DC = "https://datacenter-web.eastmoney.com/api/data/v1/get"
MD = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
FIN_COLS = ["cal", "rev", "gm", "om", "nm", "eps", "opa", "nia", "capex", "ocf", "divp", "eq", "assets", "liab", "cash"]


def http(url, tries=3, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://data.eastmoney.com/"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except Exception as e:
            if i == tries - 1:
                raise RuntimeError(f"{url.split('?')[0]}: {e}")
            time.sleep(3 * (i + 1))


def secid(code):
    return ("1." if code[0] in "69" else "0.") + code


def dc(report, code, date_col="REPORT_DATE"):
    """數據中心：某報表全部期別（新到舊）→ {季末日: 列}"""
    q = urllib.parse.urlencode(dict(reportName=report, columns="ALL", pageSize=100, pageNumber=1,
                                    sortColumns=date_col, sortTypes=-1, filter=f'(SECURITY_CODE="{code}")'))
    j = http(f"{DC}?{q}")
    rows = ((j or {}).get("result") or {}).get("data") or []
    out = {}
    for r in rows:
        d = (r.get(date_col) or "")[:10]
        if d and d not in out:   # 同一期有更正版時，取第一筆（最新公告）
            out[d] = r
    return out


def tx(code):
    return ("sh" if code[0] in "69" else "sz") + code


def http_text(url, tries=3, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://gu.qq.com/"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("gbk", "replace")
        except Exception as e:
            if i == tries - 1:
                raise RuntimeError(f"{url.split('?')[0]}: {e}")
            time.sleep(3 * (i + 1))


def quote(code):
    """即時行情 → 東方財富欄位格式 {f43 收盤, f58 名稱, f60 昨收, f84 總股本, f116 總市值, f162 PE, f167 PB}。
    GitHub Actions 連東方財富 push2 會被擋（502／斷線）→ 先用騰訊行情，失敗再試東方財富；都失敗回傳 {}"""
    try:
        t = http_text(f"https://qt.gtimg.cn/q={tx(code)}", tries=2)
        v = t.split('"')[1].split("~")
        px, mc = float(v[3]), float(v[45])
        if px > 0 and mc > 0:
            return dict(f43=px, f58=v[1], f60=float(v[4]), f84=mc * 1e8 / px, f116=mc * 1e8,
                        f162=f(v[39]), f167=f(v[46]))
    except Exception as e:
        print(f"  騰訊行情失敗：{e}")
    for host in ("push2.eastmoney.com", "push2delay.eastmoney.com"):
        try:
            j = http(f"https://{host}/api/qt/stock/get?secid={secid(code)}&fltt=2"
                     "&fields=f43,f57,f58,f60,f84,f116,f162,f167", tries=1)
            if (j or {}).get("data"):
                return j["data"]
        except Exception as e:
            print(f"  {host} 行情失敗：{e}")
    return {}


def kline(code):
    """日 K（前復權收盤）：騰訊（一次最多 640 根，分三段）→ Yahoo（adjclose）→ 東方財富。
    騰訊連續抓太快會回 501，所以每段之間稍停，失敗就換下一個來源"""
    cut = (TODAY - dt.timedelta(days=365 * YEARS + 40))
    px = {}
    try:
        st = cut
        while st <= TODAY:
            en = min(st + dt.timedelta(days=900), TODAY)
            j = http(f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tx(code)},day,{st},{en},640,qfq", tries=2)
            d = ((j or {}).get("data") or {}).get(tx(code)) or {}
            for r in d.get("qfqday") or d.get("day") or []:
                if len(r) > 2 and r[2] not in ("", None):
                    px[r[0]] = float(r[2])
            st = en + dt.timedelta(days=1)
            time.sleep(1)
    except Exception as e:
        print(f"  騰訊日 K 失敗：{e}")
        px = {}
    if not px:
        try:
            sfx = ".SS" if code[0] in "69" else ".SZ"
            j = http(f"https://query1.finance.yahoo.com/v8/finance/chart/{code}{sfx}?range={YEARS + 1}y&interval=1d", tries=2)
            r = j["chart"]["result"][0]
            adj = ((r["indicators"].get("adjclose") or [{}])[0].get("adjclose")) or r["indicators"]["quote"][0]["close"]
            for t, c in zip(r["timestamp"], adj):
                if c:
                    px[dt.datetime.fromtimestamp(t, CST).date().isoformat()] = round(c, 3)
        except Exception as e:
            print(f"  Yahoo 日 K 失敗：{e}")
            px = {}
    if not px:
        j = http(f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid(code)}&klt=101&fqt=1"
                 f"&beg={cut.strftime('%Y%m%d')}&end=20500101&fields1=f1,f2,f3&fields2=f51,f53", tries=1)
        for s in ((j or {}).get("data") or {}).get("klines") or []:
            d, c = s.split(",")[:2]
            if c not in ("", "-"):
                px[d] = float(c)
    return [dict(date=d, c=px[d]) for d in sorted(px) if d >= cut.isoformat()]


def f(x):
    return None if x in (None, "", "-") else float(x)


def quarters(code, shares):
    inc, bal, cf, cpd = (dc("RPT_DMSK_FN_INCOME", code), dc("RPT_DMSK_FN_BALANCE", code),
                         dc("RPT_DMSK_FN_CASHFLOW", code), dc("RPT_LICO_FN_CPD", code, "REPORTDATE"))
    rows = []
    for y in range(TODAY.year - YEARS, TODAY.year + 1):
        for qn in (1, 2, 3, 4):
            end = f"{y}-{MD[qn]}"
            r = inc.get(end)
            if not r:
                continue
            pe = f"{y}-{MD[qn - 1]}" if qn > 1 else None
            p = inc.get(pe) if pe else None
            if qn > 1 and not p:
                continue   # 缺前一期累計，拆不出單季

            def single(src, prev, k):
                a = f((src or {}).get(k))
                if qn == 1:
                    return a
                b = f((prev or {}).get(k))
                return None if a is None or b is None else a - b

            rev, cost = single(r, p, "TOTAL_OPERATE_INCOME"), single(r, p, "OPERATE_COST")
            op, ni = single(r, p, "OPERATE_PROFIT"), single(r, p, "PARENT_NETPROFIT")
            c, cp = cf.get(end), cf.get(pe) if pe else None
            ocf, capex = single(c, cp, "NETCASH_OPERATE"), single(c, cp, "CONSTRUCT_LONG_ASSET")
            if not rev or rev <= 0:
                continue
            b, k = bal.get(end) or {}, cpd.get(end) or {}
            bps, ceps, cni = f(k.get("BPS")), f(k.get("BASIC_EPS")), f(r.get("PARENT_NETPROFIT"))
            sh_t = cni / ceps if cni and ceps and abs(ceps) > 1e-6 else None   # 當期股本（只用來算母公司權益）
            eq = bps * sh_t if bps and sh_t and sh_t > 0 else f(b.get("TOTAL_EQUITY"))
            pct = lambda x: None if x is None else round(x / rev * 100, 1)
            gp = rev - cost if cost is not None else None
            # NOTICE_DATE 會被之後的更正／比較期公告覆蓋（例如去年 Q3 顯示今年的日期）→ 不晚於法定期限
            due = {1: f"{y}-04-30", 2: f"{y}-08-31", 3: f"{y}-10-31", 4: f"{y + 1}-04-30"}[qn]
            nd = min((r.get("NOTICE_DATE") or "")[:10] or due, due)
            rows.append(dict(cal=f"{str(y)[2:]}Q{qn}", end=end, filed=nd,
                             rev=round(rev / 1e8, 2), gm=pct(gp), om=pct(op), nm=pct(ni),
                             eps=None if ni is None else round(ni / shares, 3),
                             capex=None if capex is None else round(capex / 1e8, 2),
                             sh=round(shares / 1e6, 2), eq=None if eq is None else round(eq / 1e8, 2), ni=ni,
                             opa=None if op is None else round(op / 1e8, 2), nia=None if ni is None else round(ni / 1e8, 2),
                             ocf=None if ocf is None else round(ocf / 1e8, 2), divp=None,
                             assets=None if b.get("TOTAL_ASSETS") is None else round(f(b["TOTAL_ASSETS"]) / 1e8, 2),
                             liab=None if b.get("TOTAL_LIABILITIES") is None else round(f(b["TOTAL_LIABILITIES"]) / 1e8, 2),
                             cash=None if b.get("MONETARYFUNDS") is None else round(f(b["MONETARYFUNDS"]) / 1e8, 2)))
    return rows


def build(code):
    cfg = CFG.get(code, dict(theme="", zh="", flags="", tw=[]))
    note = []
    qt = quote(code)
    shares = f(qt.get("f84"))
    if not shares:   # 行情抓不到：用最新一期「累計歸母淨利 ÷ 累計基本 EPS」推算總股本
        cpd = dc("RPT_LICO_FN_CPD", code, "REPORTDATE")
        for d in sorted(cpd, reverse=True):
            ni, eps = f(cpd[d].get("PARENT_NETPROFIT")), f(cpd[d].get("BASIC_EPS"))
            if ni and eps and abs(eps) > 1e-6 and ni / eps > 0:
                shares = ni / eps
                break
        if not shares:
            raise RuntimeError("抓不到總股本")
        note.append("總股本以最新財報「淨利 ÷ 基本 EPS」推算（行情接口暫時抓不到）")
    Q = quarters(code, shares)
    px = kline(code)
    if not px:
        raise RuntimeError("抓不到股價")

    def ttm_at(day):
        av = [q for q in Q if q["filed"] <= day and q["eps"] is not None]
        if len(av) < 4:
            return None
        last = av[-4:]
        if (dt.date.fromisoformat(last[-1]["end"]) - dt.date.fromisoformat(last[0]["end"])).days > 300:
            return None
        return sum(q["eps"] for q in last)

    def bvps_at(day):
        av = [q for q in Q if q["filed"] <= day and q["eq"]]
        return av[-1]["eq"] * 1e8 / shares if av else None

    mon = {}
    for r in px:
        mon[r["date"][:7]] = r
    riv = []
    for k in sorted(mon):
        r = mon[k]
        c, t, b = r["c"], ttm_at(r["date"]), bvps_at(r["date"])
        riv.append([k, c, None if t is None else round(t, 3), None if b is None else round(b, 2),
                    round(c / t, 1) if t and t > 0 else None, round(c / b, 2) if b and b > 0 else None, None])
    lr, pr = px[-1], px[-2] if len(px) > 1 else px[-1]
    close = f(qt.get("f43")) or lr["c"]
    prev = f(qt.get("f60")) or pr["c"]
    t, b = ttm_at(TODAY.isoformat()), bvps_at(TODAY.isoformat())
    last = dict(date=lr["date"], close=close, prev=prev, ttm=None if t is None else round(t, 3),
                bvps=None if b is None else round(b, 2), pe=round(close / t, 1) if t and t > 0 else None,
                pb=round(close / b, 2) if b and b > 0 else None, fr=None, cns_eps=None, cns_per=None,
                nv_per=f(qt.get("f162")), nv_pbr=f(qt.get("f167")),
                mcap=round(f(qt["f116"]) / 1e8) if qt.get("f116") not in (None, "-") else round(close * shares / 1e8), dy=None)
    q = [[x["cal"], x["cal"], x["rev"], x["gm"], x["om"], x["nm"], x["eps"], x["capex"], x["sh"], x["end"], x["filed"]] for x in Q]
    fin = [[x.get(k) for k in FIN_COLS] for x in Q]
    if Q and len(Q) < 4:
        note.append(f"財報只有 {len(Q)} 季，歷史資料不足")
    note.append("EPS 以歸母淨利 ÷ 現行總股本計算（已還原送轉股），與公司公告的基本 EPS 可能略有差異")
    return dict(id=code, name=cfg["zh"] or qt.get("f58") or code, kname=qt.get("f58") or "", theme=cfg["theme"],
                cyclical="C" in cfg["flags"], tw=cfg["tw"], freq="Q", fye=f"{TODAY.year - 1}-12-31", corp=None,
                updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), last=last, q=q, riv=riv,
                fr=[], cons=[], fin=fin, earn={}, qc={}, rec=[], note=note)


def main():
    ids = sys.argv[1:] or STOCKS
    OUT.mkdir(parents=True, exist_ok=True)
    ok, bad, diag = [], [], {}
    for code in ids:
        try:
            t0 = time.time()
            d = build(code)
            (OUT / f"{code}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), "utf-8")
            L, lq = d["last"], d["q"][-1] if d["q"] else None
            ok.append(dict(id=code, name=d["name"], kname=d["kname"], theme=d["theme"], n=len(d["q"]),
                           close=L["close"], chg=round((L["close"] / L["prev"] - 1) * 100, 2) if L["prev"] else None,
                           pe=L["pe"], pb=L["pb"], fr=None, cpe=None, lq=lq[0] if lq else None,
                           cyc=d["cyclical"], tw=d["tw"], date=L["date"], pre=False, earn={}, rec=[]))
            diag[code] = dict(zh=d["name"], em=d["kname"], n=len(d["q"]), sec=round(time.time() - t0),
                              first=d["q"][0][0] if d["q"] else None, last=lq[0] if lq else None,
                              pe=L["pe"], em_pe=L["nv_per"], pb=L["pb"], em_pb=L["nv_pbr"], tail=d["q"][-2:])
            print(f"{code} ok {d['name']} close={L['close']} pe={L['pe']}(東財 {L['nv_per']}) pb={L['pb']}(東財 {L['nv_pbr']}) "
                  f"q={len(d['q'])} {time.time() - t0:.0f}s")
            for x in d["q"][-3:]:
                print("   ", x)
        except Exception as e:
            bad.append(code)
            diag[code] = dict(err=str(e)[:300])
            print(f"{code} FAILED: {e}", file=sys.stderr)
            if not ok and len(bad) >= 5:   # 前 5 檔全掛：多半是整個來源被擋，不要每檔都等重試
                print("前 5 檔都失敗，停止", file=sys.stderr)
                break
        time.sleep(3)
    idx = OUT / "index.json"
    old = json.loads(idx.read_text("utf-8")) if idx.exists() else []
    m = {s["id"]: s for s in old if s["id"] in CFG}
    m.update({s["id"]: s for s in ok if s["id"] in CFG})
    idx.write_text(json.dumps([m[c] for c in STOCKS if c in m], ensure_ascii=False), "utf-8")
    (OUT / "diag.json").write_text(json.dumps(dict(at=dt.datetime.now(CST).strftime("%F %H:%M CST"), r=diag),
                                              ensure_ascii=False, indent=1), "utf-8")
    print(f"完成 {len(ok)}／{len(ids)}，失敗：{bad}")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
