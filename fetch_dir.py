"""董監持股與質押（每月）→ data/dir_s/<代號前兩碼>.json（個股頁「董監持股」卡用）

來源（全市場各 1 次請求，不耗 FinMind）：
  證交所 openapi  /opendata/t187ap11_L       上市公司董監事持股餘額明細資料
  櫃買   openapi  /mopsfin_t187ap11_O        上櫃公司董監事持股餘額明細資料
  找不到時讀兩邊的 swagger.json，用標題關鍵字「董監事持股餘額明細」找路徑。
公司每月 15 日前申報上個月的數字 → 開放資料只有最新一個月，歷史靠本站每月存一份累積。

輸出：
  data/dir/YYYYMM.json        = {代號: [董監持股股數, 設質股數, 董監人數]}（每月一份，留 KEEP 個月）
  data/dir_s/<前兩碼>.json     = {m:[YYYYMM…], d:{代號:{ym, sh(已發行股數), t:[持股, 設質, 關係人持股, 關係人設質],
                                 h:[[持股, 設質] 或 null …對應 m], r:[[職稱, 姓名, 選任時持股, 目前持股, 設質股數, 種類]…]}}}
     種類：d＝董事／監察人本人（計入合計）、i＝獨立董事（計入）、p＝法人代表人（不計入，持股算在法人董事名下）、o＝其他（經理人、大股東，不計入）
  data/dir_diag.json          = 欄位名稱、職稱分布、樣本（對不上時查這裡）
失敗時保留舊檔，不讓排程失敗。
用法：python fetch_dir.py
"""
import json, re, sys, time, datetime as dt
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data"
DIR = OUT / "dir"
SH = OUT / "dir_s"
KEEP = 40
TWSE = "https://openapi.twse.com.tw/v1"
TPEX = "https://www.tpex.org.tw/openapi/v1"
SRC = (("上市", TWSE, "/opendata/t187ap11_L", "https://openapi.twse.com.tw/v1/swagger.json"),
       ("上櫃", TPEX, "/mopsfin_t187ap11_O", "https://www.tpex.org.tw/openapi/swagger.json"))
diag, errs = {"src": {}}, []


def get(url, tries=3):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 tw-valuation", "Accept": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8-sig"))
        except Exception as e:
            if i == tries - 1:
                raise RuntimeError(f"{url}: {e}")
            time.sleep(5 * (i + 1))


def num(v):
    s = str(v if v is not None else "").replace(",", "").replace("%", "").strip()
    if s in ("", "-", "--", "N/A"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def pick(row, *names, no=()):
    for n in names:
        if n in row:
            return row[n]
    for n in names:
        for k in row:
            if n in k and not any(x in k for x in no):
                return row[k]
    return None


def ym_of(v):
    s = "".join(ch for ch in str(v or "") if ch.isdigit())
    if len(s) in (5, 7):                       # 民國 11511 / 1151215
        return f"{int(s[:3]) + 1911}{s[3:5]}"
    if len(s) in (6, 8) and int(s[:4]) > 1900:
        return s[:6]
    return None


def discover(swagger_url):
    """swagger 裡標題含「董監事持股餘額明細」的路徑"""
    try:
        sw = get(swagger_url, tries=2)
    except Exception as e:
        errs.append(f"swagger: {e}")
        return [], {}
    hit, near = [], {}
    for p, m in (sw.get("paths") or {}).items():
        g = m.get("get") or {}
        t = (g.get("summary") or "") + (g.get("description") or "")
        if "董監事持股餘額" in t:
            hit.append(p)
        if any(w in t for w in ("董監", "董事", "設質", "質權", "內部人")):
            near[p] = (g.get("summary") or "")[:60]
    return hit, near


def kind_of(title):
    t = str(title or "")
    if "代表人" in t:
        return "p"
    if "獨立董事" in t:
        return "i"
    if "董事" in t or "監察人" in t:
        return "d"
    return "o"


def fetch_market(name, base, path, swagger_url):
    rows, used = None, path
    try:
        rows = get(base + path)
    except Exception as e:
        errs.append(f"{name} {path}: {e}")
    if not isinstance(rows, list) or not rows:
        hit, near = discover(swagger_url)
        diag["src"][name + "_swagger"] = {"hit": hit, "near": near}
        for p in hit:
            if p == path:
                continue
            try:
                rows = get(base + p)
                used = p
                if isinstance(rows, list) and rows:
                    break
            except Exception as e:
                errs.append(f"{name} {p}: {e}")
    if not isinstance(rows, list) or not rows:
        diag["src"][name] = {"path": used, "rows": 0}
        return {}
    diag["src"][name] = {"path": used, "rows": len(rows), "fields": list(rows[0].keys()), "sample": rows[:2]}
    out, titles = {}, {}
    for r in rows:
        c = str(pick(r, "公司代號", "SecuritiesCompanyCode", "Code") or "").strip()
        if not (len(c) == 4 and c.isdigit() and c[0] != "0"):
            continue
        title = str(pick(r, "職稱", "Title") or "").strip()
        nm = str(pick(r, "姓名", "Name", no=("公司",)) or "").strip()
        rel = ("關係人", "配偶", "Relative")
        cur = num(pick(r, "目前持股", "CurrentShares", no=rel + ("設質", "比例")))
        elect = num(pick(r, "選任時持股", "選任時", "SharesWhenElected"))
        pl = num(pick(r, "設質股數", "PledgedShares", no=rel + ("比例", "佔", "占")))
        rcur = num(pick(r, "內部人關係人目前持股", "關係人目前持股", "配偶、未成年子女及利用他人名義持有部分目前持股"))
        rpl = num(pick(r, "內部人關係人設質股數", "關係人設質股數", no=("比例", "佔", "占")))
        ym = ym_of(pick(r, "資料年月", "年月")) or ym_of(pick(r, "出表日期", "Date"))
        titles[title] = titles.get(title, 0) + 1
        o = out.setdefault(c, {"ym": ym, "rows": []})
        if ym and (not o["ym"] or ym > o["ym"]):
            o["ym"] = ym
        o["rows"].append([title, nm, int(elect or 0), int(cur or 0), int(pl or 0), kind_of(title), int(rcur or 0), int(rpl or 0)])
    diag["src"][name]["titles"] = dict(sorted(titles.items(), key=lambda x: -x[1])[:40])
    diag["src"][name]["codes"] = len(out)
    return out


def total(rows):
    """董監本人合計；同一個人掛兩個職稱（董事長兼總經理）只算一次"""
    seen, t = set(), [0, 0, 0, 0]
    for title, nm, elect, cur, pl, k, rcur, rpl in rows:
        if k not in ("d", "i") or nm in seen:
            continue
        seen.add(nm)
        t[0] += cur; t[1] += pl; t[2] += rcur; t[3] += rpl
    return t, len(seen)


def main():
    allc = {}
    for s in SRC:
        try:
            allc.update(fetch_market(*s))
        except Exception as e:
            errs.append(f"{s[0]}: {e}")
    diag["errors"] = errs
    diag["codes"] = len(allc)
    if len(allc) < 800:                         # 抓不到或太少 → 保留舊檔
        diag["kept_old"] = True
        (OUT / "dir_diag.json").write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
        print("董監持股：資料不足，保留舊檔", errs, file=sys.stderr)
        return
    try:
        shares = json.loads((OUT / "summary.json").read_text("utf-8")).get("sh", {})
    except Exception:
        shares = {}
    yms = {}
    for c, o in allc.items():
        yms[o["ym"]] = yms.get(o["ym"], 0) + 1
    diag["ym"] = yms
    ym = max((k for k in yms if k), key=lambda k: yms[k], default=None) or dt.date.today().strftime("%Y%m")
    # 每月一份
    DIR.mkdir(parents=True, exist_ok=True)
    month = {}
    for c, o in allc.items():
        t, n = total(o["rows"])
        o["t"], o["n"] = t, n
        month[c] = [t[0], t[1], n]
    (DIR / f"{ym}.json").write_text(json.dumps(month, separators=(",", ":")), "utf-8")
    files = sorted(DIR.glob("2*.json"))
    for f in files[:-KEEP]:
        f.unlink()
    files = files[-KEEP:]
    ms = [f.stem for f in files]
    hist = [json.loads(f.read_text("utf-8")) for f in files]
    # 分片
    SH.mkdir(parents=True, exist_ok=True)
    shards = {}
    for c, o in allc.items():
        rows = sorted(o["rows"], key=lambda r: ("dipo".index(r[5]), -r[3]))
        shards.setdefault(c[:2], {})[c] = {
            "ym": o["ym"] or ym, "sh": shares.get(c), "t": o["t"], "n": o["n"],
            "h": [(h[c][:2] if c in h else None) for h in hist],
            "r": [r[:6] for r in rows]}
    for g, d in shards.items():
        (SH / f"{g}.json").write_text(json.dumps({"m": ms, "d": d}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    for c in ("2330", "2317", "2610", "5531", "3491"):
        if c in allc:
            o = allc[c]
            diag.setdefault("check", {})[c] = {"t": o["t"], "n": o["n"], "sh": shares.get(c),
                                               "pct": round(o["t"][0] / shares[c] * 100, 2) if shares.get(c) else None,
                                               "rows": o["rows"][:25]}
    pl = sorted(((o["t"][1] / o["t"][0] * 100, c) for c, o in allc.items() if o["t"][0] > 0), reverse=True)
    diag["pledge_ge50"] = sum(1 for p, c in pl if p >= 50)
    diag["pledge_top"] = [[c, round(p, 1)] for p, c in pl[:15]]
    diag["months"] = ms
    (OUT / "dir_diag.json").write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
    print(f"董監持股：{len(allc)} 檔・資料月 {ym}・累積 {len(ms)} 個月・質押比≥50% {diag['pledge_ge50']} 家")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("fetch_dir FAILED:", e, file=sys.stderr)
        try:
            diag["fatal"] = str(e)
            (OUT / "dir_diag.json").write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
        except Exception:
            pass
