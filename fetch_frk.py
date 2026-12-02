"""外資／投信買賣超前 50（個股＋ETF）→ data/frk.json（2026-12-02，世杰：「想看外資買賣超前50名」→ 掃描頁「💵 外資買超前50／💸 外資賣超前50」）

不另外抓資料，全部用本站已有的檔案算（所以排在 fetch_fetf.py 後面跑，見 .github/workflows/fetf.yml）：
  個股外資買賣超股數  data/hist/日期.json 的 i[代號][0]（fetch_momentum：證交所 T86／櫃買三大法人，外陸資不含外資自營商）
  個股收盤            data/hist/日期.json 的 p[代號][0]
  ETF 外資買賣超股數  data/fetf/日期.json 的 i[代號][0]（fetch_fetf）
  ETF 收盤、名稱      data/rank/日期.json 的 e、data/rank/names.json（fetch_rank）
  已發行股數          data/summary.json 的 sh（目前值；ETF 沒有 → 股本% 榜不含 ETF）
範圍＝data/list.json 的上市櫃普通股＋ETF（代號 00 開頭）。

口徑（世杰 12/2 19:34 定）：
  預設依「金額」排（買賣超股數 × 當日收盤，估算，億元）、含 ETF、不設門檻；
  另一種排法「股本%」＝買賣超股數 ÷ 已發行股數，金額 ≥ 0.5 億才入榜（跟 🌐 外資買超前20 同門檻）、不含 ETF。
  上市、上櫃各取前 50；「合併」由網頁把兩邊合起來重排取前 50。

輸出 data/frk.json：
  {asof, updated, top, minAmt, days:[新→舊，最多 20 天],
   d:{日期:{L|O:{r:{代號:[金額億(±), 張(±), 股本%(±) 或 null, 連續同向天數(＋連買／−連賣)]},
               b:[金額買超前50代號], n:[金額賣超前50], bp:[股本%買超前50], np:[股本%賣超前50]}}},
   nm:{ETF代號:[名稱,市場]},
   xk:{days:[舊→新], d:{ETF代號:[[收,張,開,高,低] 或 0,…]}}}   ← 只放 rank.json 的 xk 沒有的 ETF（掃描頁畫 K 線用）
2026-12-02 20:00 世杰：「想看投信買賣超前50名」→ 同一份檔多放投信（掃描頁「🏦 投信買超前50／🏧 投信賣超前50」）：
  股數取 data/hist 的 i[代號][1]、data/fetf 的 i[代號][1]；口徑跟外資完全相同（預設金額、含 ETF；股本% 榜 ≥0.5 億、不含 ETF）。
  d[日期][L|O] 多 tr（＝投信版的 r）、tb／tn／tbp／tnp（＝投信版的 b／n／bp／np）。
用法：python fetch_frk.py
"""
import json, re, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data"
TOP, SHOW_DAYS, CONS_DAYS, KEEP = 50, 20, 60, 130
MIN_AMT = 0.5                                   # 億；股本% 榜的金額門檻
ETF = re.compile(r"^00[0-9A-Z]{2,4}$")
MK = {"上市": "L", "上櫃": "O"}


def load(f, default):
    try:
        return json.loads(Path(f).read_text("utf-8"))
    except Exception:
        return default


def split_adj(seq):
    try:
        from fetch_rank import split_adj as f
        return f(seq)
    except Exception:
        return seq


def main():
    mkt = {r[0]: MK.get(r[2]) for r in load(OUT / "list.json", [])}
    names = load(OUT / "rank" / "names.json", {})
    sh = load(OUT / "summary.json", {}).get("sh") or {}
    # 有三大法人資料的交易日（新→舊）
    days = []
    for f in sorted((OUT / "hist").glob("2*.json"), reverse=True):
        if f.stat().st_size < 200:
            continue
        rec = load(f, {})
        if rec.get("i") and {"iL", "iO"} <= set(rec.get("src", [])):
            days.append((f.stem, rec))
        if len(days) >= CONS_DAYS:
            break
    if not days:
        print("frk.json: data/hist 還沒有三大法人資料")
        return
    # 每天：{代號:(外資股數, 收盤, 市場)}
    per = {}
    for d, rec in days:
        m = {}
        p = rec.get("p") or {}
        for c, v in rec["i"].items():
            if mkt.get(c) and v and (v[0] or v[1]) and p.get(c) and p[c][0]:
                m[c] = (v[0] or 0, p[c][0], mkt[c], v[1] or 0)
        e = load(OUT / "fetf" / f"{d}.json", {}).get("i") or {}
        px = load(OUT / "rank" / f"{d}.json", {}).get("e") or {}
        for c, v in e.items():
            mk = MK.get((names.get(c) or ["", ""])[1])
            if ETF.match(c) and mk and v and (v[0] or v[1]) and px.get(c) and px[c][0]:
                m[c] = (v[0] or 0, px[c][0], mk, v[1] or 0)
        per[d] = m
    order = [d for d, _ in days]

    def cons(c, i, w):
        s = 1 if per[order[i]][c][w] > 0 else -1
        n = 0
        for k in range(i, len(order)):
            v = per[order[k]].get(c)
            if not v or not v[w] or (v[w] > 0) != (s > 0):
                break
            n += 1
        return s * n

    out, etfs = {}, set()
    for i, d in enumerate(order[:SHOW_DAYS]):
        day = {}
        for mk in ("L", "O"):
            sec = {}
            for w, pre, rk in ((0, "", "r"), (3, "t", "tr")):          # 0＝外資、3＝投信
                rows = []
                for c, v4 in per[d].items():
                    v, px, m = v4[w], v4[1], v4[2]
                    if m != mk or not v:
                        continue
                    amt = v * px / 1e8
                    pct = None if ETF.match(c) or not sh.get(c) else v / sh[c] * 100
                    rows.append((c, amt, v, pct))
                if not rows:
                    continue
                b = [r[0] for r in sorted((r for r in rows if r[1] > 0), key=lambda r: -r[1])[:TOP]]
                n = [r[0] for r in sorted((r for r in rows if r[1] < 0), key=lambda r: r[1])[:TOP]]
                ok = [r for r in rows if r[3] is not None and abs(r[1]) >= MIN_AMT]
                bp = [r[0] for r in sorted((r for r in ok if r[3] > 0), key=lambda r: -r[3])[:TOP]]
                np_ = [r[0] for r in sorted((r for r in ok if r[3] < 0), key=lambda r: r[3])[:TOP]]
                used = set(b) | set(n) | set(bp) | set(np_)
                etfs |= {c for c in used if ETF.match(c)}
                sec[rk] = {c: [round(amt, 2), int(round(v / 1000)), None if pct is None else round(pct, 3), cons(c, i, w)]
                           for c, amt, v, pct in rows if c in used}
                sec.update({pre + "b": b, pre + "n": n, pre + "bp": bp, pre + "np": np_})
            if sec.get("r"):
                day[mk] = sec
        if day:
            out[d] = day
    show = [d for d in order[:SHOW_DAYS] if d in out]
    # ETF 的 K 線：rank.json 的 xk 只放上過成交值／量榜的 ETF，其餘的這裡補
    have = set((load(OUT / "rank.json", {}).get("xk") or {}).get("d") or {})
    need = sorted(etfs - have)
    xk = {"days": [], "d": {}}
    if need:
        files = sorted((OUT / "rank").glob("2*.json"))[-KEEP:]
        recs = {f.stem: load(f, {}).get("e") or {} for f in files}
        kd = sorted(recs)
        xk = {"days": kd, "d": {c: [r or 0 for r in split_adj([recs[x].get(c) for x in kd])] for c in need}}
    now = dt.datetime.utcnow() + dt.timedelta(hours=8)
    res = {"asof": show[0] if show else None, "updated": f"{now:%Y-%m-%d %H:%M}", "top": TOP, "minAmt": MIN_AMT,
           "days": show, "d": out, "nm": {c: names.get(c, [c, ""]) for c in sorted(etfs)}, "xk": xk}
    (OUT / "frk.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"frk.json: {len(show)} 天（最新 {res['asof']}）、ETF {len(etfs)} 檔（補 K 線 {len(need)} 檔）、{(OUT / 'frk.json').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
