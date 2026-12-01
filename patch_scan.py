"""batch25 美股 K 線掃描：主題頁加「📊 K線」入口
python3 patch_scan.py        → 產生測試頁 us/index_test_scan.html（入口連 us/scan_test.html）
python3 patch_scan.py prod   → 改正式 us/index.html（入口連 us/scan.html），並把 us/scan_test.html 搬成 us/scan.html
"""
import sys
from pathlib import Path

R = Path(__file__).resolve().parent / "us"
prod = len(sys.argv) > 1 and sys.argv[1] == "prod"
src = (R / "index.html").read_text("utf-8")
page = "scan.html" if prod else "scan_test.html"


def rep(s, a, b):
    assert s.count(a) == 1, a[:80]
    return s.replace(a, b)


s = src
s = rep(s, '<a class="sp" id="tEdit" href="#edit">✏️ 編輯這個主題</a>',
        f'<a class="sp" id="tScan" href="{page}" title="這個主題的成份股 K 線小卡一次看">📊 K線</a><a class="sp" id="tEdit" href="#edit">✏️ 編輯這個主題</a>')
s = rep(s, "#themePage .top .sp{font-size:13px}", "#themePage .top .sp{font-size:13px}#tScan+#tEdit{margin-left:0}")
s = rep(s, "$('tEdit').href='#edit/'+tid;", f"$('tEdit').href='#edit/'+tid;$('tScan').href='{page}#'+encodeURIComponent(tid);")
if prod:
    t = (R / "scan_test.html").read_text("utf-8")
    (R / "scan.html").write_text(t, "utf-8")
    (R / "scan_test.html").unlink()
    (R / "index.html").write_text(s, "utf-8")
    print("prod：us/index.html 加入口、us/scan.html 上線、刪 us/scan_test.html")
else:
    (R / "index_test_scan.html").write_text(s, "utf-8")
    print("test：us/index_test_scan.html")
