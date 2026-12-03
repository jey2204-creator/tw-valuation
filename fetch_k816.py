"""009816（凱基台灣TOP50）成份股 → data/k816.json（2026-12-04）

首頁產業主題表的自動主題「🥈 009816成份股」與掃描頁同名名單用；世杰選：照 ② 出 beta
（比照 00981A 做自動主題，但不做每日加減碼張數，改標「跟 0050 的差異」；差異由網頁拿 data/e50.json 現算，這裡不存）。
排序＝依權重由大到小。009816 是被動式（追蹤臺灣指數公司特選臺灣 TOP 50 指數），名單只有定期審核才會換。

來源：MoneyDJ 全部持股 www.moneydj.com/ETF/X/Basic/Basic0007B.xdjhtm?etfid=009816.TW
（跟 fetch_e50.py、fetch_a981.py 同一種頁面，解析直接用 fetch_a981.parse）。只有這一個來源、沒有備援。
檢查：40～60 檔、含 2330、股票權重合計 80～101%；不在 data/list.json 的代號丟掉並記在診斷（超過 3 檔就當失敗）。
不通過就不覆蓋舊檔。

輸出 data/k816.json：
  {asof:"YYYYMMDD"（持股資料日）, src, updated, n, tot（股票權重合計 %）, fut（台指期權重 %，沒有就沒這欄）,
   stocks:[[代號, 權重%, 持有股數]…]（依權重由大到小；股數抓不到就是 null）,
   chg:{d:"YYYYMMDD", in:[代號…], out:[代號…]}（最近一次名單變動＝納入／剔除；第一次出現要等下次換股）}
每次執行的診斷寫在 data/k816_diag.json。
用法：python fetch_k816.py
"""
import json, re, sys, datetime as dt
from pathlib import Path

from fetch_a981 import get, parse

OUT = Path(__file__).resolve().parent / "data"
F = OUT / "k816.json"
URL = "https://www.moneydj.com/ETF/X/Basic/Basic0007B.xdjhtm?etfid=009816.TW"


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
    if not (40 <= len(rows) <= 60):
        why = f"檔數 {len(rows)}"
    elif len(drop) > 3:
        why = f"不在 list.json：{drop[:8]}"
    elif "2330" not in {r[0] for r in rows}:
        why = "沒有 2330"
    elif not (80 <= tot <= 101):
        why = f"股票權重合計 {tot}"
    now = dt.datetime.utcnow() + dt.timedelta(hours=8)
    diag = {"at": now.strftime("%Y-%m-%d %H:%M"), "ok": not why, "why": why, "src": "moneydj", "status": st, "len": len(tx),
            "head": re.sub(r"\s+", " ", tx[:200]), "n": len(rows), "tot": tot, "fut": fut, "asof": asof, "drop": drop,
            "shares": sum(1 for r in rows if r[2])}
    if why:   # 失敗時多留一段原始碼，方便之後對格式
        k = tx.find("2330")
        diag["near2330"] = re.sub(r"\s+", " ", tx[max(0, k - 300):k + 500]) if k >= 0 else ""
    (OUT / "k816_diag.json").write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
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
    F.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"ok {len(rows)} 檔 asof={out['asof']} 股票 {tot}% 台指期 {fut} 丟掉 {drop}", out.get("chg") or "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
