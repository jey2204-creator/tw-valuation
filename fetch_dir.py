"""董監持股與質押（每月）→ data/dir_s/<代號前兩碼>.json（個股頁「董監持股」卡用）

來源（全市場各 1 次請求，不耗 FinMind）：
  證交所 openapi  /opendata/t187ap11_L       上市公司董監事持股餘額明細資料
  櫃買   openapi  /mopsfin_t187ap11_O        上櫃公司董監事持股餘額明細資料
  找不到時讀兩邊的 swagger.json，用標題關鍵字「董監事持股餘額明細」找路徑。
公司每月 15 日前申報上個月的數字 → 開放資料只有最新一個月，歷史靠本站每月存一份累積。

輸出：
  data/dir/YYYYMM.json        = {代號: [董監持股股數, 設質股數, 董監人數]}（每月一份，留 KEEP 個月）
  data/dir_s/<前兩碼>.json     = {m:[YYYYMM…], d:{代號:{ym, sh(已發行股數), n(董監人數),
                                 h:[[持股, 設質] 或 null …對應 m], r:[[職稱, 姓名, 選任時持股, 目前持股, 設質股數, 種類]…]}}}
     t＝[董監持股, 設質股數, 選任時持股]（同名只算一次）
     種類：d＝董事／監察人本人（計入合計）、i＝獨立董事（計入）、p＝法人代表人（不計入，持股算在法人董事名下）、b＝持股 10% 以上大股東（不計入）；經理人不放進分片
  data/dir_diag.json          = 欄位名稱、職稱分布、樣本（對不上時查這裡）
  另外每檔可能有 rel:[關係人持股, 關係人設質, 人數]（董監＋法人代表人的配偶、未成年子女、利用他人名義，夫妻互列的只算一邊，估計值）
              與 lack:[董事目前還差幾股（用本月持股重算）, 董事應持有股數, 彙總表出表日 YYYYMMDD, 監察人不足股數]
              （「持股不足法定成數彙總表」t187ap08_L／mopsfin_t187ap08_O 列名的公司，且本月持股仍不足才有）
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


def discover(swagger_url, key="董監事持股餘額", no=()):
    """swagger 裡標題含關鍵字的路徑"""
    try:
        sw = get(swagger_url, tries=2)
    except Exception as e:
        errs.append(f"swagger: {e}")
        return [], {}
    hit, near = [], {}
    for p, m in (sw.get("paths") or {}).items():
        g = m.get("get") or {}
        t = (g.get("summary") or "") + (g.get("description") or "")
        if key in t and not any(x in t for x in no):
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
    if "大股東" in t:
        return "b"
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
    seen, t = set(), [0, 0, 0]
    for title, nm, elect, cur, pl, k, rcur, rpl in rows:
        if k not in ("d", "i") or nm in seen:
            continue
        seen.add(nm)
        t[0] += cur; t[1] += pl; t[2] += elect
    return t, len(seen)


def relatives(rows):
    """董監＋法人代表人的關係人（配偶、未成年子女、利用他人名義）持股與設質，估計值，只算「董監持股以外」的部分。
    1. 關係人持股剛好等於某位董監本人的持股（法人董事就是他的他人名義）→ 已經算在董監持股裡，不算。
    2. 夫妻都在名單上會互列對方（連同共用的他人名義持股）→ 成對的各自扣掉對方已計入董監的持股，只留大的那一邊。
    回傳 [持股, 設質, 人數]"""
    P, seen, owns = [], set(), {}
    for title, nm, elect, cur, pl, k, rcur, rpl in rows:
        if k not in ("d", "i", "p") or nm in seen:
            continue
        seen.add(nm)
        cnt = k in ("d", "i")
        if cnt and cur > 0:
            owns[nm] = cur
        if rcur > 0:
            P.append([rcur, rpl, cur, pl, cnt, nm])
    P.sort(key=lambda x: -x[0])
    used, kept = set(), []
    for i, x in enumerate(P):
        if i in used:
            continue
        R, RP, own, opl, cnt, nm = x
        if any(v == R and n != nm for n, v in owns.items()):          # 規則 1
            continue
        best = (R, RP)
        for j in range(i + 1, len(P)):
            if j in used:
                continue
            R2, RP2, own2, opl2, cnt2, nm2 = P[j]
            if abs((R - own2) - (R2 - own)) <= 0.05 * max(R, R2):      # 規則 2：一對
                used.add(j)
                a = (R - (own2 if cnt2 else 0), max(0, RP - (opl2 if cnt2 else 0)))
                b = (R2 - (own if cnt else 0), max(0, RP2 - (opl if cnt else 0)))
                best = max(a, b)
                break
        if best[0] > 0:
            kept.append(best)
    return [sum(x[0] for x in kept), sum(x[1] for x in kept), len(kept)]


def fetch_lack():
    """董事、監察人持股不足法定成數彙總表 → {代號: [董事不足股數, 監察人不足股數, 董事應持有股數, 監察人應持有股數]}"""
    out = {}
    for name, base, _p, sw in SRC:
        hit, near = discover(sw, "持股不足法定成數", no=("連續",))
        diag["src"][name + "_lack"] = {"hit": hit}
        for p in hit:
            try:
                rows = get(base + p)
            except Exception as e:
                errs.append(f"{name} {p}: {e}")
                continue
            if not isinstance(rows, list) or not rows:
                diag["src"][name + "_lack"][p] = 0
                continue
            diag["src"][name + "_lack"][p] = {"rows": len(rows), "fields": list(rows[0].keys()), "sample": rows[:2]}
            for r in rows:
                q = {re.sub(r"\s+", "", k): v for k, v in r.items()}
                c = str(pick(q, "公司代號", "SecuritiesCompanyCode", "Code") or "").strip()
                if not (len(c) == 4 and c.isdigit()):
                    continue
                dk = [k for k in q if "董事" in k and "監察人" not in k.split("-")[0]]
                sk = [k for k in q if "監察人" in k.split("-")[0] and "董事" not in k.split("-")[0]]
                f = lambda ks, w: next((num(q[k]) for k in ks if w in k), None)
                dl, sl = f(dk, "不足股數") or 0, f(sk, "不足股數") or 0
                out[c] = [int(dl), int(sl), int(f(dk, "應持有") or 0), int(f(sk, "應持有") or 0), ym_of(q.get("出表日期")) and str(int(str(q["出表日期"]).strip()[:3]) + 1911) + str(q["出表日期"]).strip()[3:7]]
    diag["lack_n"] = sum(1 for v in out.values() if v[0] > 0 or v[1] > 0)
    diag["lack_all"] = len(out)
    return out


def show_rows(rows):
    """明細表：董監本人（同名只留第一列）→ 獨董 → 法人代表人 → 持股 10% 以上大股東；經理人不放"""
    seen, out = set(), []
    for r in rows:
        k = r[5]
        if k == "o":
            continue
        key = ("p" if k == "p" else "b" if k == "b" else "d", r[1])
        if key in seen or (k == "b" and (("d", r[1]) in seen or ("p", r[1]) in seen)):
            continue
        seen.add(key)
        title = r[0].replace("之法人代表人", "代表").replace("本人", "").replace("獨立董事", "獨董")
        out.append([title, r[1], r[2], r[3], r[4], k])
    return sorted(out, key=lambda r: ("dipb".index(r[5]), -r[3]))


def main():
    allc = {}
    for s in SRC:
        try:
            allc.update(fetch_market(*s))
        except Exception as e:
            errs.append(f"{s[0]}: {e}")
    lack = {}
    try:
        lack = fetch_lack()
    except Exception as e:
        errs.append(f"不足成數: {e}")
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
        shards.setdefault(c[:2], {})[c] = {
            "ym": o["ym"] or ym, "sh": shares.get(c), "t": o["t"], "n": o["n"],
            "h": [(h[c][:2] if c in h else None) for h in hist],
            "r": show_rows(o["rows"])}
        rel = relatives(o["rows"])
        if rel[0] > 0:
            shards[c[:2]][c]["rel"] = rel
        if c in lack and (lack[c][0] > 0 or lack[c][1] > 0):
            # 彙總表不常更新（2026/12 抓到的是 8/19 出表）→ 用這個月的持股重算：一般董事（不含獨董）本人持股 vs 應持有股數，已補足就不標
            seen, curd = set(), 0
            for r in o["rows"]:
                if r[5] == "d" and "監察人" not in r[0] and r[1] not in seen:
                    seen.add(r[1]); curd += r[3]
            short = lack[c][2] - curd if lack[c][0] > 0 else 0
            if short > 0 or lack[c][1] > 0:
                shards[c[:2]][c]["lack"] = [max(short, 0), lack[c][2], lack[c][4], lack[c][1]]
    for g, d in shards.items():
        (SH / f"{g}.json").write_text(json.dumps({"m": ms, "d": d}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    for c in ("2330", "2317", "2610", "5531", "3491"):
        if c in allc:
            o = allc[c]
            diag.setdefault("check", {})[c] = {"t": o["t"], "n": o["n"], "sh": shares.get(c),
                                               "pct": round(o["t"][0] / shares[c] * 100, 2) if shares.get(c) else None,
                                               "rel": relatives(o["rows"]), "lack": lack.get(c), "rows": o["rows"][:25]}
    pl = sorted(((o["t"][1] / o["t"][0] * 100, c) for c, o in allc.items() if o["t"][0] > 0), reverse=True)
    diag["pledge_ge50"] = sum(1 for p, c in pl if p >= 50)
    diag["pledge_top"] = [[c, round(p, 1)] for p, c in pl[:15]]
    diag["months"] = ms
    diag["lack_list"] = sorted(c for c, v in lack.items() if v[0] > 0 or v[1] > 0)[:80]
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
