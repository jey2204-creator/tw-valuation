"""年報前十大股東（每年一次）→ data/top10/<代號前兩碼>.json（個股頁「董監持股」卡的「前十大股東」用）

來源：公開資訊觀測站「年報前十大股東相互間關係彙總表」
  清單  https://doc.twse.com.tw/server-java/t144sb10?colorchg=1&step=1&TYPEK=sii|otc&year=民國年&co_id1=&co_id2=   （全市場 1 次，Big5）
  檔案  POST 同一網址 step=9&filename=2026_3532_20260611F17.pdf → 回一頁 HTML，裡面有 /pdf/….pdf 的暫時連結 → 再抓 PDF
  PDF 是各公司年報裡「持股比例占前十名之股東」那一頁，格式每家不同 → 用 pdfplumber 抽表格，抓「姓名、股數、持股比率」三欄。
  掃描檔（沒有文字層）或表格抽不出姓名的就標 ok:0，網頁不顯示。

一檔 2 次請求＋解析，全市場約 2,000 檔 → 每次跑到 BUDGET 秒為止，主題成份股優先，分幾天補完；檔名（股東會日期）沒變就不重抓。
輸出：
  data/top10/<前兩碼>.json = {代號: {fn, asof:"YYYY-MM-DD"(表上的基準日，抓不到就 null), mt:"YYYYMMDD"(股東會日), r:[[股東, 股數, 持股%]…]}}
  data/top10_state.json     = {代號: {fn, ok(筆數；0＝解析失敗), why}}
  data/top10_diag.json
用法：python fetch_top10.py [代號…]（指定代號時強制重抓）
"""
import io, json, os, re, sys, time, datetime as dt
from pathlib import Path
import urllib.request, urllib.parse

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data"
DIR = OUT / "top10"
U = "https://doc.twse.com.tw/server-java/t144sb10"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
BUDGET = int(os.environ.get("TOP10_BUDGET") or 20 * 60)
GAP = 1.5
T0 = time.time()
diag = {"errors": []}


def http(url, data=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Referer": U})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(4 * (i + 1))


def index(year):
    """{代號: 檔名}（上市＋上櫃）"""
    out = {}
    for typek in ("sii", "otc"):
        try:
            t = http(f"{U}?colorchg=1&step=1&TYPEK={typek}&year={year}&co_id1=&co_id2=").decode("big5", "replace")
        except Exception as e:
            diag["errors"].append(f"index {typek} {year}: {e}")
            continue
        for c, fn in re.findall(r"<td align='center'>(\d{4})</td>.*?getFile\(\"([^\"]+\.pdf)\"\)", t, flags=re.S):
            out[c] = fn
    return out


def get_pdf(fn):
    h = http(U, urllib.parse.urlencode({"step": "9", "filename": fn}).encode()).decode("big5", "replace")
    m = re.search(r"href='(/pdf/[^']+\.pdf)'", h)
    if not m:
        raise RuntimeError("檔案不存在" if "不存在" in h else "沒有連結")
    time.sleep(0.5)
    raw = http("https://doc.twse.com.tw" + m.group(1))
    if raw[:4] != b"%PDF":
        raise RuntimeError("不是 PDF")
    return raw


NUM = re.compile(r"^\d{1,3}(,\d{3})+$|^\d{4,}$")
PCT = re.compile(r"^(\d{1,2}(\.\d+)?)\s*[%％]?$")


def cell(v):
    return re.sub(r"\s+", "", str(v or ""))


def clean_name(s):
    s = re.sub(r"[\(（]?註\s*\d+[\)）]?", "", s)
    s = re.split(r"代表人[:：]|負責人[:：]", s)[0]
    return s.strip("：:、，,.-－ ")[:60]


def parse(raw):
    """→ (rows [[股東, 股數, 持股%]…], 基準日, 原因)"""
    import pdfplumber
    rows, asof, text = [], None, ""
    with pdfplumber.open(io.BytesIO(raw)) as p:
        for pg in p.pages[:4]:
            tx = pg.extract_text() or ""
            text += tx
            for tb in pg.extract_tables():
                for r in tb:
                    cs = [cell(x) for x in r]
                    # 找「股數」＋後面第一個像比率的格子
                    si = next((i for i, x in enumerate(cs) if i > 0 and NUM.match(x)), None)
                    if si is None:
                        continue
                    pm = next((PCT.match(x) for x in cs[si + 1:si + 4] if x and PCT.match(x)), None)
                    if not pm:
                        continue
                    nm = clean_name(cs[0])
                    rep = "代表人" in cs[0] and not nm
                    rows.append([nm, int(cs[si].replace(",", "")), float(pm.group(1)), rep])
    if not text.strip():
        return [], None, "掃描檔 (沒有文字)"
    m = re.search(r"(\d{2,3})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", text)
    if m:
        asof = f"{int(m.group(1)) + 1911}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    if not rows:
        return [], asof, "抽不到表格"
    named = [r[:3] for r in rows if r[0]]
    if len(named) < max(3, len(rows) * 0.6):          # 姓名欄大多抽不到（合併儲存格）
        return [], asof, "姓名欄抽不到"
    # 同名（法人＋代表人各一列）留持股大的；依持股排序；最多 12 筆
    best = {}
    for nm, sh, pc in named:
        if nm not in best or sh > best[nm][1]:
            best[nm] = [nm, sh, pc]
    out = sorted(best.values(), key=lambda r: -r[1])[:12]
    if sum(r[2] for r in out) > 101 or len(out) < 3:
        return [], asof, "數字不合理"
    return out, asof, ""


def main():
    force = [a for a in sys.argv[1:] if a.isdigit()]
    DIR.mkdir(parents=True, exist_ok=True)
    try:
        state = json.loads((OUT / "top10_state.json").read_text("utf-8"))
    except Exception:
        state = {}
    yr = dt.date.today().year - 1911
    idx = index(yr)
    if len(idx) < 500:                                 # 年初新年度還沒幾家 → 補上一年度
        old = index(yr - 1)
        old.update(idx)
        idx = old
    diag["index"] = len(idx)
    if not idx:
        (OUT / "top10_diag.json").write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
        print("top10: 清單抓不到", diag["errors"], file=sys.stderr)
        return
    # 順序：指定 → 主題成份股 → 其他；已抓過同一檔名的跳過
    pri = []
    try:
        for t in json.loads((OUT / "themes.json").read_text("utf-8"))["themes"]:
            pri += [s[0] for s in t.get("stocks", [])]
    except Exception:
        pass
    pri += [f.stem for f in OUT.glob("[0-9][0-9][0-9][0-9].json")]
    order, seen = [], set()
    for c in force + pri + sorted(idx):
        if c in idx and c not in seen:
            seen.add(c)
            if c in force or (state.get(c) or {}).get("fn") != idx[c]:
                order.append(c)
    diag["todo"] = len(order)
    shards, done, bad = {}, 0, {}
    def shard(g):
        if g not in shards:
            try:
                shards[g] = json.loads((DIR / f"{g}.json").read_text("utf-8"))
            except Exception:
                shards[g] = {}
        return shards[g]
    for c in order:
        if time.time() - T0 > BUDGET:
            break
        fn, why, rows, asof = idx[c], "", [], None
        try:
            rows, asof, why = parse(get_pdf(fn))
        except Exception as e:
            why = f"下載失敗: {e}"[:80]
            if "不存在" not in why:                    # 網路問題 → 下次再試
                diag["errors"].append(f"{c}: {why}")
                time.sleep(GAP)
                continue
        state[c] = {"fn": fn, "ok": len(rows)}
        if why:
            state[c]["why"] = why
            bad[why] = bad.get(why, 0) + 1
        s = shard(c[:2])
        if rows:
            s[c] = {"fn": fn, "asof": asof, "mt": (re.search(r"_(\d{8})F", fn) or [None, None])[1], "r": rows}
        else:
            s.pop(c, None)
        done += 1
        time.sleep(GAP)
    for g, s in shards.items():
        (DIR / f"{g}.json").write_text(json.dumps(s, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (OUT / "top10_state.json").write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")), "utf-8")
    ok = sum(1 for v in state.values() if v.get("ok"))
    diag.update({"done_this_run": done, "bad_this_run": bad, "total_ok": ok, "total_fail": len(state) - ok,
                 "left": sum(1 for c in idx if (state.get(c) or {}).get("fn") != idx[c]), "errors": diag["errors"][:20]})
    (OUT / "top10_diag.json").write_text(json.dumps(diag, ensure_ascii=False, indent=1), "utf-8")
    print(f"top10: 這次 {done} 檔・累計成功 {ok}／失敗 {len(state) - ok}・還剩 {diag['left']}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("fetch_top10 FAILED:", repr(e), file=sys.stderr)
