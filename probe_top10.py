"""探測：年報前十大股東相互間關係彙總表 doc.twse.com.tw/server-java/t144sb10（一次性，用完刪）"""
import json, urllib.request, time
from pathlib import Path
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
out = {}
def get(q):
    url = "https://doc.twse.com.tw/server-java/t144sb10?colorchg=1&step=1&" + q
    t = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://mopsov.twse.com.tw/mops/web/t144sb10_w"})
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read(); hd = dict(r.headers)
        txt = None
        for enc in ("utf-8", "big5", "cp950"):
            try:
                txt = raw.decode(enc); break
            except Exception:
                pass
        if txt is None:
            txt = raw.decode("big5", "replace"); enc = "big5?"
        return {"sec": round(time.time() - t, 1), "bytes": len(raw), "enc": enc, "ct": hd.get("Content-Type"), "head": txt[:6000], "rows": txt.count("<tr"), "tail": txt[-800:]}
    except Exception as e:
        return {"err": str(e), "sec": round(time.time() - t, 1)}
for name, q in (("3532_115", "TYPEK=sii&year=115&co_id1=3532&co_id2=3532"), ("3532_114", "TYPEK=sii&year=114&co_id1=3532&co_id2=3532"),
                ("range_115", "TYPEK=sii&year=115&co_id1=3530&co_id2=3560"), ("all_115", "TYPEK=sii&year=115&co_id1=&co_id2="),
                ("otc_115", "TYPEK=otc&year=115&co_id1=5530&co_id2=5540")):
    out[name] = get(q); time.sleep(3)
    if name == "all_115": out[name]["head"] = out[name].get("head", "")[:1500]
Path("data/top10_probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print({k: {x: v.get(x) for x in ("sec", "bytes", "rows", "err")} for k, v in out.items()})
