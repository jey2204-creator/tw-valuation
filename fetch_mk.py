#!/usr/bin/env python3
"""2026-12-01 掃描頁「月K」用的長期月 K（data/mk/NN.json，NN＝代號前兩碼，跟 chip_s 分片同一套）

起因：世杰 12/1 想看月線；K 線分片只有 130 日（約 7 根月K），選 🅰️「新增月K資料檔」。
來源：Yahoo v8 chart（{代號}.TW 上市／.TWO 上櫃，interval=1mo，range=5y）——已做分割調整、未做除息調整。
輸出：{"m": [YYYYMM…最近 KEEP 個月，舊→新], "d": {代號: [[開,高,低,收,量(張)] | null …對齊 m]}, "f": {代號: 抓取日}}
前端：最近 130 日內的月份改用日K自己合併（含盤中即時那根），這個檔只補更早的月份；所以每天只需要：
  - 分片裡有、這裡還沒有的代號（新上市、新上櫃、第一次跑）→ 抓 Yahoo；
  - 每月 1 號（或 FULL=1）全部重抓一次，讓分割／減資調整跟 Yahoo 同步。
抓不到的代號沿用上一次的資料。這個雲端開發環境連不到 Yahoo，只能在 GitHub Actions 上跑。
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
OUT = Path("data/mk")
KEEP = 60
TPE = dt.timezone(dt.timedelta(hours=8))
NOW = dt.datetime.now(TPE)
FULL = os.environ.get("FULL") == "1" or NOW.day == 1
MAXN = int(os.environ.get("MAXN", "4000"))


def http(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (400, 401, 403, 404):
                break
            if e.code == 429:
                time.sleep(20)
        except Exception as e:  # noqa
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 * (i + 1))
    raise RuntimeError(last)


def rd(x):
    x = round(x, 1) if x >= 100 else round(x, 2)
    return int(x) if x == int(x) else x


def months(n):
    y, m = NOW.year, NOW.month
    out = []
    for _ in range(n):
        out.append(f"{y}{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return out[::-1]


def fetch(c, mkt):
    sfx = [".TW", ".TWO"] if mkt == "上市" else [".TWO", ".TW"]
    err = None
    for s in sfx:
        try:
            j = http(f"https://query1.finance.yahoo.com/v8/finance/chart/{c}{s}?range=5y&interval=1mo")
            r = (j.get("chart", {}).get("result") or [None])[0]
            if not r or not r.get("timestamp"):
                raise RuntimeError("no data")
            q = r["indicators"]["quote"][0]
            by = {}
            for i, t in enumerate(r["timestamp"]):
                o, h, l, cl, v = (q.get(k, [None] * (i + 1))[i] for k in ("open", "high", "low", "close", "volume"))
                if None in (o, h, l, cl) or cl <= 0:
                    continue
                ym = dt.datetime.fromtimestamp(t + 8 * 3600, dt.timezone.utc).strftime("%Y%m")
                by[ym] = [rd(o), rd(h), rd(l), rd(cl), int(round((v or 0) / 1000))]
            if len(by) < 2:
                raise RuntimeError("too few")
            return by
        except Exception as e:  # noqa
            err = f"{s}: {e}"
    raise RuntimeError(err)


def main():
    mk = {r[0]: r[2] for r in json.load(open("data/list.json", encoding="utf-8")) if len(r) > 2}
    codes = set()
    for f in Path("data/chip_s").glob("*.json"):
        codes.update(json.load(open(f, encoding="utf-8")).get("d", {}).keys())
    codes = sorted(c for c in codes if c in mk and mk[c] in ("上市", "上櫃"))
    M = months(KEEP)
    OUT.mkdir(parents=True, exist_ok=True)
    old = {}
    for f in OUT.glob("*.json"):
        j = json.load(open(f, encoding="utf-8"))
        for c, rows in j.get("d", {}).items():
            old[c] = ({m: v for m, v in zip(j.get("m", []), rows) if v}, j.get("f", {}).get(c, ""))
    need = [c for c in codes if FULL or c not in old][:MAXN]
    print(f"代號 {len(codes)}，既有 {len(old)}，這次抓 {len(need)}（FULL={FULL}）", flush=True)
    got, errs, today = {}, [], NOW.strftime("%Y%m%d")
    with cf.ThreadPoolExecutor(6) as ex:
        fut = {ex.submit(fetch, c, mk[c]): c for c in need}
        for i, f in enumerate(cf.as_completed(fut)):
            c = fut[f]
            try:
                got[c] = (f.result(), today)
            except Exception as e:  # noqa
                errs.append(f"{c} {e}")
            if i % 200 == 0:
                print(i, len(got), len(errs), flush=True)
    data = {**old, **got}
    groups = {}
    for c in codes:
        if c in data:
            groups.setdefault(c[:2], []).append(c)
    n = 0
    for g, cs in groups.items():
        d = {c: [data[c][0].get(m) for m in M] for c in cs}
        d = {c: r for c, r in d.items() if any(r)}
        out = {"m": M, "d": d, "f": {c: data[c][1] for c in d}}
        p = OUT / f"{g}.json"
        s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
        if not p.exists() or p.read_text(encoding="utf-8") != s:
            p.write_text(s, encoding="utf-8")
            n += 1
    print(f"寫入 {n} 個分片；抓到 {len(got)}，失敗 {len(errs)}", flush=True)
    for e in errs[:30]:
        print("  ", e)


if __name__ == "__main__":
    main()
