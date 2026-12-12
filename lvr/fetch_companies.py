#!/usr/bin/env python3
"""實價登錄行情板「建設公司／上市櫃」對照用：查公開資料，輸出 out/buildcase.json 與 out/companies.json。
用法：python lvr/fetch_companies.py out <縣市代碼，例如 e（高雄）或 iqp（嘉義市、嘉義縣、雲林縣）>
0. 內政部預售屋建案備查資料 <代碼>_lvr_buildcase.csv → out/buildcase.json，並從「起造人」欄拆出公司名
   （company()、parts() 必須和 Claude 專案文件 claude/工具備份/build_builders_v2.js 的同名函式結果相同）
1. 經濟部商工行政資料開放平臺「公司登記關鍵字查詢」：每個公司名 → 統編、資本額、代表人、設立日、地址、現況
2. 同平臺「公司董監事」：每家公司的法人董事（只留有「所代表法人」的），再往上一層查這些法人的統編與法人董事
3. 證交所、櫃買中心的上市、上櫃公司基本資料（統編、產業別），不含興櫃
4. 市值（2026-12-12 加）：公司基本資料的已發行普通股數 × 收盤價（上市 STOCK_DAY_ALL、上櫃 tpex_mainboard_daily_close_quotes）。
   listed 每筆第 6、7 格＝股數、收盤；listed["pxDate"]＝收盤資料日（西元 yyyymmdd）。抓不到只會讓市值空白，不影響 ok。
   股數算法與 repo 根目錄 fetch_summary.py 的 shares_of 相同。
"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
G = "https://data.gcis.nat.gov.tw/od/data/api/"
KW, DIR = "6BBA2268-1367-4B42-9CCA-BC17499EBE8C", "4E5F7653-1B91-4DDC-99D5-468530FAE396"
stat = {"calls": 0, "err": 0}


def get(url, tries=3):
    last = ""
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=40) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            last = str(e)
            time.sleep(2 * (i + 1))
    stat["err"] += 1
    return "ERR " + last


def gcis(api, flt, top=20):
    stat["calls"] += 1
    t = get(G + api + "?$format=json&$filter=" + urllib.parse.quote(flt) + "&$skip=0&$top=%d" % top)
    time.sleep(0.35)
    if t.startswith("ERR"):
        return None
    t = t.strip()
    if not t:
        return []
    try:
        j = json.loads(t)
        return j if isinstance(j, list) else []
    except Exception:  # noqa: BLE001
        return []


def row(c, approx):
    return [c.get("Business_Accounting_NO", ""), c.get("Company_Name", ""), c.get("Capital_Stock_Amount", 0), c.get("Paid_In_Capital_Amount", 0),
            c.get("Responsible_Name", ""), c.get("Company_Setup_Date", ""), c.get("Company_Location", ""), c.get("Company_Status_Desc", ""), approx]


def lookup(name):
    q = re.sub(r"^(起造人)?[\s,，:：.、]+", "", name).strip()
    if len(q) < 4 or not re.search(r"公司|企業|建設|開發|營造|實業|法人|協會|銀行", q):
        return None, "skip"
    if "?" in q:
        key = max(q.split("?"), key=len)
        if len(key) < 2:
            return None, "skip"
        rs = gcis(KW, "Company_Name like %s and Company_Status eq 01" % key)
        if rs is None:
            return None, "err"
        pat = re.compile("^" + ".".join(re.escape(x) for x in q.split("?")) + "$")
        hit = [c for c in rs if pat.match(c.get("Company_Name", ""))]
        return (row(hit[0], 1), "approx") if len(hit) == 1 else (None, "none")
    rs = gcis(KW, "Company_Name like %s and Company_Status eq 01" % q)
    if rs is None:
        return None, "err"
    for c in rs:
        if c.get("Company_Name") == q:
            return row(c, 0), "exact"
    if not q.endswith("公司") and len(rs) == 1:
        return row(rs[0], 1), "approx"
    rs = gcis(KW, "Company_Name like %s" % q)
    for c in rs or []:
        if c.get("Company_Name") == q:
            return row(c, 0), "exact-anystatus"
    return None, "none"


def juristic(uid):
    rs = gcis(DIR, "Business_Accounting_NO eq %s" % uid, 100)
    if rs is None:
        return None
    return [[d.get("Person_Position_Name", ""), d.get("Person_Name", ""), d.get("Juristic_Person_Name", ""), d.get("Person_Shareholding", "")]
            for d in rs if (d.get("Juristic_Person_Name") or "").strip()]


def fw2hw(x):
    return re.sub("[\uFF01-\uFF5E]", lambda m: chr(ord(m.group(0)) - 0xFEE0), x)


def company(raw):
    s = re.sub(r"\s+", " ", fw2hw(raw or "")).strip()
    t = re.sub(r"[\s(（:：,，、]*(法定代表人|代表人|負責人).*$", "", s).strip()
    j = t.rfind("公司")
    if j >= 0:
        tail = t[j + 2:]
        if not re.search("公司|企業|建設|開發", tail):
            t = t[:j + 2] + ("等" if "等" in tail else "")
    return re.sub(r"[\s(（]+$", "", t) or s


def parts(x):
    x = re.sub("等$", "", x or "").replace("有份公司", "有限公司")
    return re.findall(r"[^./、]+?公司", x) or [x]


def names_from(texts):
    out = set()
    for t in texts.values():
        rows = list(csv.reader(io.StringIO(t.lstrip("\ufeff"))))
        h = rows[0]
        ci = {k: h.index(k) for k in ("鄉鎮市區", "建案名稱", "起造人")}
        for r in rows[1:]:
            if len(r) < len(h) - 2:
                continue
            name, town = r[ci["建案名稱"]].strip(), r[ci["鄉鎮市區"]].strip()
            if not name or town == "TOWN":
                continue
            b = re.sub(r"\s+", " ", r[ci["起造人"]]).strip()
            if b:
                out.update(parts(company(b)))
    return sorted(out)


def _num(v):
    if v is None:
        return None
    t = str(v).replace(",", "").replace("+", "").strip()
    try:
        return float(t) if t not in ("", "-", "--", "---", "N/A") else None
    except ValueError:
        return None


def _pick(row, *names):
    for n in names:
        if n in row:
            return row[n]
    for n in names:
        for k in row:
            if n in k:
                return row[k]
    return None


def shares_of(r):
    """已發行普通股數；找不到就用 實收資本額 ÷ 每股面額 − 特別股（同 fetch_summary.py）"""
    v = _num(_pick(r, "已發行普通股數或TDR原股發行股數", "已發行普通股數", "IssueShares", "NumberOfSharesIssued"))
    if v is None:
        for k in r:
            if ("股數" in k or "shares" in k.lower()) and not any(w in k for w in ("私募", "特別", "Private", "Preferred")):
                v = _num(r[k])
                if v:
                    break
    if v:
        return int(v)
    cap = _num(_pick(r, "實收資本額", "Paidin.Capital.NTDollars", "PaidInCapital"))
    par = _pick(r, "普通股每股面額", "ParValueOfCommonStock", "ParValue")
    pv = _num("".join(ch for ch in str(par or "") if ch.isdigit() or ch == ".")) or 10
    pref = _num(_pick(r, "特別股", "PreferredStock.shares")) or 0
    if not cap:
        return None
    return int(cap / pv - pref) if pref < cap / pv else int(cap / pv)


def closes():
    """{代號: 收盤}、收盤資料日（西元 yyyymmdd，取最多的那天）、錯誤"""
    px, days, err = {}, {}, []
    for mk, url, ks in [("L", "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL", ("ClosingPrice", "收盤價")),
                        ("O", "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes", ("Close", "收盤"))]:
        t = get(url)
        try:
            for r in json.loads(t.lstrip("\ufeff")):
                c = str(_pick(r, "Code", "SecuritiesCompanyCode", "公司代號") or "").strip()
                v = _num(_pick(r, *ks))
                if c and v:
                    px[c] = v
                    d = "".join(ch for ch in str(_pick(r, "Date", "日期", "資料日期") or "") if ch.isdigit())
                    if len(d) == 7:
                        d = str(int(d[:3]) + 1911) + d[3:]
                    if len(d) == 8:
                        days[d] = days.get(d, 0) + 1
        except Exception as e:  # noqa: BLE001
            err.append([mk, str(e)[:100], t[:120]])
    return px, (max(days, key=days.get) if days else ""), err


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(out_dir, exist_ok=True)
    codes = (sys.argv[2] if len(sys.argv) > 2 else "e").lower()
    bc, bc_err = {}, []
    for c in codes:
        n = "%s_lvr_buildcase.csv" % c
        t = get("https://plvr.land.moi.gov.tw/Download?PayType=saleremark&fileName=" + n, 4)
        t = t.lstrip("\ufeff")
        if t.startswith("鄉鎮市區"):
            bc[n] = t
        else:
            bc_err.append([n, t[:80]])
    if bc_err:
        print(json.dumps({"ok": False, "buildcaseErr": bc_err}, ensure_ascii=False))
        sys.exit(1)
    json.dump(bc, open(os.path.join(out_dir, "buildcase.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if len(sys.argv) > 3 and sys.argv[3] == "--names-only":
        json.dump(names_from(bc), open(os.path.join(out_dir, "names.json"), "w", encoding="utf-8"), ensure_ascii=False)
        return
    names = names_from(bc)
    res, how = {}, {}
    for n in names:
        r, h = lookup(n)
        how[h] = how.get(h, 0) + 1
        if r:
            res[n] = r
    ids = sorted({r[0] for r in res.values() if re.fullmatch(r"\d{8}", str(r[0]))})
    dirs, dir_err = {}, 0
    for u in ids:
        j = juristic(u)
        if j is None:
            dir_err += 1
        elif j:
            dirs[u] = j
    # 第二層：法人董事 → 統編 → 它們的法人董事
    jnames = sorted({d[2].strip() for v in dirs.values() for d in v})
    hop = {}
    for jn in jnames:
        rs = gcis(KW, "Company_Name like %s and Company_Status eq 01" % jn)
        c = next((c for c in (rs or []) if c.get("Company_Name") == jn), None)
        if not c:
            hop[jn] = None
            continue
        u = c.get("Business_Accounting_NO", "")
        hop[jn] = {"id": u, "dirs": juristic(u) or []}
    # 第三步：第二層法人董事的統編（只查名稱，用來比對上市櫃）
    j2 = sorted({d[2].strip() for h in hop.values() if h for d in h["dirs"]} - set(jnames))
    hop2 = {}
    for jn in j2:
        rs = gcis(KW, "Company_Name like %s and Company_Status eq 01" % jn)
        c = next((c for c in (rs or []) if c.get("Company_Name") == jn), None)
        hop2[jn] = c.get("Business_Accounting_NO", "") if c else None
    # 上市、上櫃名單
    listed, lerr = {"L": [], "O": [], "asof": ""}, []
    for mk, url in [("L", "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"), ("O", "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O")]:
        t = get(url)
        try:
            for c in json.loads(t):
                pick = lambda *ks: next((str(c[k]).strip() for k in ks if k in c and c[k] is not None), "")
                listed[mk].append([pick("公司代號", "SecuritiesCompanyCode"), pick("公司簡稱", "CompanyAbbreviation"), pick("營利事業統一編號", "UnifiedBusinessNo."),
                                   pick("產業別", "SecuritiesIndustryCode"), pick("公司名稱", "CompanyName"), shares_of(c)])
                if mk == "L" and not listed["asof"]:
                    listed["asof"] = pick("出表日期", "Date")
        except Exception as e:  # noqa: BLE001
            lerr.append([mk, str(e)[:100], t[:120]])
    px, pxdate, pxerr = closes()
    nmc = 0
    for mk in ("L", "O"):
        for r in listed[mk]:
            r.append(px.get(r[0]))
            nmc += 1 if (r[5] and r[6]) else 0
    listed["pxDate"] = pxdate
    summary = {"codes": codes, "mcap": {"withMcap": nmc, "closes": len(px), "pxDate": pxdate, "err": pxerr}, "buildcase": {k: v.count("\n") for k, v in bc.items()}, "names": len(names), "found": len(res), "how": how, "ids": len(ids), "withJuristic": len(dirs), "dirErr": dir_err, "juristicNames": len(jnames),
               "hopFound": sum(1 for v in hop.values() if v), "hop2": len(hop2), "listedL": len(listed["L"]), "listedO": len(listed["O"]), "asof": listed["asof"],
               "listedErr": lerr, "gcis": stat}
    summary["ok"] = len(res) >= len(names) * 0.7 and len(listed["L"]) >= 800 and len(listed["O"]) >= 600 and how.get("err", 0) == 0
    json.dump({"res": res, "dirs": dirs, "hop": hop, "hop2": hop2, "listed": listed, "summary": summary},
              open(os.path.join(out_dir, "companies.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(summary, open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
