"""列出日 K 落後的代號（空白分隔）：us/data/ohlc/*.json 最後一根早於全體最新日的檔。
FinMind 美股收盤價是陸續放出來的，排程跑的當下前段代號常還沒有 → update_us.yml 跑完用這份名單再補抓。
超過 10 天沒更新的（下市、已移出追蹤）不列，免得每天白補。"""
import json, pathlib, datetime as dt

last = {}
for f in sorted((pathlib.Path(__file__).parent / "data" / "ohlc").glob("*.json")):
    try:
        k = json.load(open(f, encoding="utf-8"))["k"]
        last[f.stem] = k[-1][0]
    except Exception:
        pass
if last:
    top = max(last.values())
    floor = (dt.date.fromisoformat(top) - dt.timedelta(days=10)).isoformat()
    print(" ".join(t for t, d in last.items() if floor <= d < top))
