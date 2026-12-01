"""美股 K 線掃描小檔：us/data/ohlc/*.json（每日追蹤＋指數成份補檔）→ us/data/scan.json

掃描頁（us/scan.html）一次讀這一個檔就能畫整面小卡，不用一張卡一個日 K 檔。
每檔只留最近 N 根 K（開高低收量），另外先算好 20／50／200 日均線（要更早的歷史才算得出來）、
52 週高低、財報首日標記（earnings_auto.json 的 hist：公布日＋盤前／盤後 → 第一個反應交易日）。

格式：
  {asof, n, cols, s: {代號: {n 短名, k [[月日 MMDD, o, h, l, c, 量(千股)]...],
                             m [[ma20...],[ma50...],[ma200...]]（跟 k 對齊，算不出來＝null）,
                             h52, l52, e [[k 的索引, 季別, EPS 驚喜%|null, 首日%|null]...]}}}
只用標準函式庫；接在 update_us（06:30）與 update_us_earnings（06:40）之後跑。
"""
import datetime as dt
import glob
import json
import os
import re
from pathlib import Path

D = Path(__file__).resolve().parent / "data"
N = 63   # 3 個月（掃描頁 1月／2月／3月＝21／42／63 根）


def load(p, dflt=None):
    try:
        return json.loads(Path(p).read_text("utf-8"))
    except Exception:
        return dflt


def short_names():
    """短名：short_name.json（手動）→ index.json／index_x.json 的 cn 取中文那段 → 代號"""
    sn = {k: v for k, v in (load(D / "short_name.json", {}) or {}).items() if not k.startswith("_")}
    cn = {}
    for f in ("index.json", "index_x.json"):
        for r in load(D / f, []) or []:
            if r.get("cn"):
                cn[r["id"]] = r["cn"]
    out = {}
    for t, c in cn.items():
        # 「太空探索 SpaceX」→「太空探索」；整串英文（如「Visa」）就照原樣
        m = re.match(r"^([^A-Za-z]+?)\s+[A-Za-z]", c)
        out[t] = (m.group(1) if m else c).strip()
    out.update(sn)
    return out


def ma(cl, w, i):
    if i - w + 1 < 0:
        return None
    s = cl[i - w + 1:i + 1]
    return sum(s) / w


def rd(x):
    """均線只拿來畫線與算距離：留 4 位有效數字就夠"""
    if x is None:
        return None
    return round(x) if x >= 1000 else round(x, 1) if x >= 100 else round(x, 2) if x >= 10 else round(x, 3)


def marks(dates, hist):
    """財報首日：盤前（bmo）＝公布當天；盤後／不明＝公布日之後第一個交易日"""
    out = []
    if not hist:
        return out
    for h in hist:
        try:
            fq, est, act, sp, d, hr, rx = h[:7]
        except ValueError:
            continue
        if not d or d < dates[0] or d > dates[-1]:
            continue
        if hr == "bmo":
            i = next((k for k, x in enumerate(dates) if x >= d), -1)
        else:
            i = next((k for k, x in enumerate(dates) if x > d), -1)
        if i < 0:
            continue
        out.append([i, fq, None if sp is None else round(sp, 1), None if rx is None else round(rx, 1)])
    return out


def main():
    names = short_names()
    auto = (load(D / "earnings_auto.json", {}) or {}).get("q", {})
    raw = {}
    for f in sorted(glob.glob(str(D / "ohlc" / "*.json"))):
        j = load(f)
        if not j or not j.get("k"):
            continue
        k = [r for r in j["k"] if r and r[4]]
        if len(k) >= 2:
            raw[j.get("id") or Path(f).stem] = k
    # 共用日期軸：所有檔最近 N 根日期的聯集（多數檔交易日相同，每檔只記起點索引 d0，不用每根都寫日期）
    cal = sorted({r[0] for k in raw.values() for r in k[-N:]})[-N - 10:]
    ci = {d: i for i, d in enumerate(cal)}
    S = {}
    for tk, k in raw.items():
        cl = [r[4] for r in k]
        n = len(k)
        st = max(0, n - N)
        rows = k[st:]
        dates = [r[0] for r in rows]
        # 只留落在日期軸裡、且連續的那一段（中間缺日就從缺口後開始）
        while dates and (dates[0] not in ci or any(ci.get(dates[i + 1]) != ci.get(dates[i]) + 1 for i in range(len(dates) - 1))):
            dates, rows, st = dates[1:], rows[1:], st + 1
        if len(rows) < 2:
            continue
        mm = [[rd(ma(cl, w, st + i)) for i in range(len(rows))] for w in (20, 50, 200)]
        y = k[-250:]
        A = auto.get(tk) or {}
        S[tk] = dict(
            n=names.get(tk, tk), d0=ci[dates[0]],
            k=[r[1:5] for r in rows],
            v=[None if r[5] is None else round(r[5] / 1000) for r in rows[-21:]],
            m=mm,
            h52=max(r[2] for r in y), l52=min(r[3] for r in y),
            e=marks(dates, A.get("hist")),
        )
    base = min((v["d0"] for v in S.values()), default=0)   # 日期軸前面沒人用到的日子剪掉
    cal = cal[base:]
    for v in S.values():
        v["d0"] -= base
    out = dict(asof=cal[-1] if cal else "", n=N, upd=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
               cal=cal, cols="k＝[開,高,低,收]（第 i 根的日期＝cal[d0+i]）；v＝最後 21 根量（千股）；m＝[MA20,MA50,MA200]；e＝[k 索引,季別,EPS 驚喜%,首日%]",
               s=S)
    (D / "scan.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"scan.json：{len(S)} 檔，最新 {out['asof']}，{os.path.getsize(D / 'scan.json') / 1024:.0f} KB")


if __name__ == "__main__":
    main()
