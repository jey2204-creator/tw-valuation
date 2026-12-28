"""探測 2：下載年報前十大股東 PDF 並抽文字（一次性，用完刪）"""
import json, urllib.request, urllib.parse, time, io, re
from pathlib import Path
import pdfplumber
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
U = "https://doc.twse.com.tw/server-java/t144sb10"
out = {}
def idx(typek, c):
    req = urllib.request.Request(f"{U}?colorchg=1&step=1&TYPEK={typek}&year=115&co_id1={c}&co_id2={c}", headers={"User-Agent": UA})
    t = urllib.request.urlopen(req, timeout=60).read().decode("big5", "replace")
    m = re.search(r'getFile\("([^"]+)"\)', t)
    return m.group(1) if m else None
def pdf(fn):
    req = urllib.request.Request(U, data=urllib.parse.urlencode({"step": "9", "filename": fn}).encode(), headers={"User-Agent": UA, "Referer": U})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read(); ct = r.headers.get("Content-Type")
    return raw, ct
for typek, c in (("sii", "3532"), ("sii", "2330"), ("sii", "2610"), ("sii", "2344"), ("otc", "5531"), ("otc", "3491"), ("otc", "6488"), ("sii", "1301")):
    o = {}
    try:
        fn = idx(typek, c); o["fn"] = fn
        raw, ct = pdf(fn); o["bytes"] = len(raw); o["ct"] = ct; o["magic"] = raw[:8].decode("latin1")
        if raw[:4] != b"%PDF":                       # 可能回一頁 HTML 再轉址
            o["html"] = raw[:1500].decode("big5", "replace")
            m = re.search(r"href='([^']+\.pdf)'|href=\"([^\"]+\.pdf)\"", o["html"])
            if m:
                u2 = urllib.parse.urljoin("https://doc.twse.com.tw/", m.group(1) or m.group(2)); o["u2"] = u2
                raw = urllib.request.urlopen(urllib.request.Request(u2, headers={"User-Agent": UA, "Referer": U}), timeout=120).read()
                o["bytes2"] = len(raw); o["magic2"] = raw[:8].decode("latin1")
        if raw[:4] == b"%PDF":
            with pdfplumber.open(io.BytesIO(raw)) as p:
                o["pages"] = len(p.pages)
                o["text"] = [(pg.extract_text() or "")[:2500] for pg in p.pages[:3]]
                o["tables"] = [pg.extract_tables()[:2] for pg in p.pages[:2]]
    except Exception as e:
        o["err"] = repr(e)
    out[c] = o; time.sleep(4)
Path("data/top10_probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print({k: {x: v.get(x) for x in ("fn", "bytes", "magic", "pages", "err")} for k, v in out.items()})
