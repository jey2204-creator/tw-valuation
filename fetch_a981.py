"""00981A（主動統一台股增長）成份股 → data/a981.json（2026-12-04）

首頁產業主題表的自動主題「🎯 00981A成份股」與掃描頁同名名單用；世杰選：照 ① 比照 0050 做自動主題。
主動式 ETF 每天都可能換股，所以每個交易日抓（跟在「更新股票資料」後面＋早上 08:30 再補一次）。排序＝依權重由大到小
（0050 是依市值；主動式 ETF 依權重才看得出經理人押哪幾檔）。

來源：MoneyDJ 全部持股 www.moneydj.com/ETF/X/Basic/Basic0007B.xdjhtm?etfid=00981A.TW（跟 fetch_e50.py 同一種頁面）。
檢查：20～90 檔、含 2330、股票權重合計 50～101%；不在 data/list.json 的代號丟掉並記在診斷（超過 3 檔就當失敗）。
不通過就不覆蓋舊檔。

輸出 data/a981.json：
  {asof:"YYYYMMDD"（持股資料日）, src, updated, n, tot（股票權重合計 %）, fut（台指期權重 %，沒有就沒這欄）,
   stocks:[[代號, 權重%, 持有股數]…]（依權重由大到小；股數抓不到就是 null）,
   chg:{d:"YYYYMMDD", in:[代號…], out:[代號…]}（最近一次名單變動＝新進／出清；沒變動過就沒有）}
2026-12-04 加每日持股變化（方案 ②）：每次把 {代號:股數} 存進 data/a981_hist.json（留 40 個持股日），跟「前一個持股日」比：
   prev:"YYYYMMDD"（比較基準日；沒有前一天就沒這欄）、stocks 每列多第 4 格＝股數增減（新進的是 null）、
   nw:[新進代號…]、out:[[出清代號, 前一天股數]…]
每次執行的診斷寫在 data/a981_diag.json。
用法：python fetch_a981.py
"""
import json, re, sys, time, datetime as dt, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data"
F = OUT / "a981.json"
FH = OUT / "a981_hist.json"
URL = "https://www.moneydj.com/ETF/X/Basic/Basic0007B.xdjhtm?etfid=00981A.TW"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "text/html, */*", "Accept-Language": "zh-TW,zh;q=0.9", "Referer": "https://www.moneydj.com/"}


def get(url):
    last = ""
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"
            time.sleep(3 * (i + 1))
    return 0, last


def num(x):
    try:
        return float(str(x).replace(",", "").replace("%", "").strip())
    except Exception:
        return None


TD = r"\s*</a>\s*</td>\s*<td[^>]*>\s*([\d.,]+)\s*</td>"


def parse(tx):
    """回傳 (rows=[[代號, 權重, 股數或 None]], 台指期權重或 None, 資料日 YYYYMMDD 或 None)"""
    rows, seen = [], set()
    # 先試「權重＋股數」兩欄；抓到的檔數比只抓權重少就退回只抓權重
    a = re.findall(r"\((\d{4})\.TWO?\)" + TD + r"\s*<td[^>]*>\s*([\d.,]+)\s*</td>", tx)
    b = re.findall(r"\((\d{4})\.TWO?\)" + TD, tx)
    src = [(c, w, s) for c, w, s in a] if a and len(a) >= len(b) else [(c, w, None) for c, w in b]
    for c, w, s in src:
        if c not in seen and num(w) is not None:
            seen.add(c)
            sh = num(s) if s is not None else None
            rows.append([c, num(w), int(sh) if sh else None])
    fut = sum(num(w) or 0 for w in re.findall(r"\(FI\w+\.TF\)" + TD, tx)) or None
    m = re.search(r"資料日期[^0-9]{0,20}(20\d\d)[/-](\d\d)[/-](\d\d)", tx)
    return rows, fut, "".join(m.groups()) if m else None


def main():
    common = {r[0] for r in json.loads((OUT / "list.json").read_text("utf-8")) if re.fullmatch(r"[1-9]\d{3}", str(r[0]))}
    old = {}
    try:
        old = json.loads(F.read_text("utf-8"))
    except Exception:
        pass
    st, tx = get(URL)
    rows, fut, asof = parse(tx) if st == 200 else ([], None, None)
    drop = [r[0] for r in rows if r[0] not in common]
    rows = [r for r in rows if r[0] in common]
    tot = round(sum(r[1] or 0 for r in rows), 2)
    why = ""
    if not (20 <= len(rows) <= 90):
        why = f"檔數 {len(rows)}"
    elif len(drop) > 3:
        why = f"不在 list.json：{drop[:8]}"
    elif "2330" not in {r[0] for r in rows}:
        why = "沒有 2330"
    elif not (50 <= tot <= 101):
        why = f"股票權重合計 {tot}"
    now = dt.datetime.utcnow() + dt.timedelta(hours=8)
    diag = {"at": now.strftime("%Y-%m-%d %H:%M"), "ok": not why, "why": why, "src": "moneydj", "status": st, "len": len(tx),
            "head": re.sub(r"\s+", " ", tx[:200]), "n": len(rows), "tot": tot, "fut": fut, "asof": asof, "drop": drop,
            "shares": sum(1 for r in rows if r[2])}
    if why:   # 失敗時多留一段原始碼，方便之後對格式
        k = tx.find("2330")
        diag["near2330"] = re.sub(r"\s+", " ", tx[max(0, k - 300):k + 500]) if k >= 0 else ""
    (OUT / "a981_diag.json").write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
    if why:
        print("失敗，保留舊檔：", why, json.dumps(diag, ensure_ascii=False)[:1500])
        return 0
    rows.sort(key=lambda r: -(r[1] or 0))
    out = {"asof": asof or now.strftime("%Y%m%d"), "src": "moneydj", "updated": now.strftime("%Y-%m-%d %H:%M"), "n": len(rows), "tot": tot}
    if fut:
        out["fut"] = round(fut, 2)
    out["stocks"] = [[c, round(w, 2), s] for c, w, s in rows]
    o_ids, n_ids = [r[0] for r in old.get("stocks") or []], [r[0] for r in rows]
    if o_ids and set(o_ids) != set(n_ids):
        out["chg"] = {"d": out["asof"], "in": [c for c in n_ids if c not in o_ids], "out": [c for c in o_ids if c not in n_ids]}
    elif old.get("chg"):
        out["chg"] = old["chg"]
    # 每日持股變化：跟前一個持股日的股數比（同一個持股日重跑不會跟自己比）
    H = {}
    try:
        H = json.loads(FH.read_text("utf-8")).get("d") or {}
    except Exception:
        pass
    cur = {c: s for c, _, s in rows if s}
    if len(cur) >= len(rows) * 0.9:   # 股數幾乎都抓得到才算（抓不到股數的那天不存、也不比）
        H[out["asof"]] = cur
        pd = max((d for d in H if d < out["asof"]), default=None)
        if pd:
            P = H[pd]
            out["prev"] = pd
            out["stocks"] = [[c, w, s, (s - P[c]) if (s and c in P) else None] for c, w, s in out["stocks"]]
            out["nw"] = [c for c, _, s in rows if s and c not in P]
            out["out"] = [[c, P[c]] for c in P if c not in cur]
        H = {d: H[d] for d in sorted(H)[-40:]}
        FH.write_text(json.dumps({"d": H}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    F.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"ok {len(rows)} 檔 asof={out['asof']} 股票 {tot}% 台指期 {fut} 丟掉 {drop}", out.get("chg") or "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
