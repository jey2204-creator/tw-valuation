# 財報對照「驚喜率一覽」：待公布置頂（由近到遠）＋分隔列；長條圖略過待公布
# python3 patch_pendtop.py       → 產生 us/earnings_test.html
# python3 patch_pendtop.py prod  → 改正式 us/earnings.html
import sys, pathlib
P = pathlib.Path(__file__).parent
s = (P / 'earnings.html').read_text(encoding='utf-8')

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)

# 全域順序（下拉選單也用）：待公布在上、日期正序；已公布公布日倒序
rep("  // 一覽、圖、下拉同一順序：已公布者公布日倒序（最新在上），待公布者排最後、日期正序\n",
    "  // 一覽、下拉同一順序：待公布者置頂、日期正序（最快公布在上）；已公布者公布日倒序（最新在上）\n")
rep("LIST.sort((a,b)=>(a.rel.notYet-b.rel.notYet)||",
    "LIST.sort((a,b)=>(b.rel.notYet-a.rel.notYet)||")
# 市值排序只排已公布那段，待公布維持置頂
rep("const ovList=()=>OVS!=='cap'?LIST:LIST.map((c,i)=>[c,i]).sort((x,y)=>((CAP[y[0].ticker]??-1)-(CAP[x[0].ticker]??-1))||(x[1]-y[1])).map(x=>x[0]);",
    "const ovList=()=>OVS!=='cap'?LIST:LIST.map((c,i)=>[c,i]).sort((x,y)=>(y[0].rel.notYet-x[0].rel.notYet)||(x[0].rel.notYet?0:((CAP[y[0].ticker]??-1)-(CAP[x[0].ticker]??-1)))||(x[1]-y[1])).map(x=>x[0]);")
# 分隔列
rep("    const rows=ovList().map((c,i)=>`<tr>",
    "    const OL=ovList(), nP=OL.filter(c=>c.rel.notYet).length;\n"
    "    const sep=t=>`<tr class=\"sep\"><td colspan=\"4\">${t}</td></tr>`;\n"
    "    const rows=OL.map((c,i)=>(nP&&i===0?sep(`⏳ 待公布 ${nP} 檔`):'')+(nP&&i===nP?sep(`✅ 已公布・${OVS==='cap'?'市值大到小':'最新在上'}`):'')+`<tr>")
rep(".ovn{margin:0 0 8px;line-height:1.6}",
    ".ovn{margin:0 0 8px;line-height:1.6}\ntable.ov tr.sep td{text-align:left;font-size:11px;font-weight:600;color:var(--muted);padding:8px 4px 3px;border-bottom:1px solid var(--line)}"
    "table.ov tr.sep+tr td{border-top:0}")
# 長條圖略過待公布
rep("const L=ovList(), CAPX=40,", "const L=ovList().filter(c=>!c.rel.notYet), CAPX=40,")
rep("<div class=\"note\">超過 ±40% 的長條截斷顯示", "<div class=\"note\">待公布的不畫。超過 ±40% 的長條截斷顯示")

prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'
out = P / ('earnings.html' if prod else 'earnings_test.html')
out.write_text(s, encoding='utf-8')
print('wrote', out)
