#!/usr/bin/env python3
"""掃描頁加「🏦 投信買超前50／🏧 投信賣超前50」＋首頁「🌐 外資 ETF」列改名「🌐 法人」、四顆鈕「外買 外賣 投買 投賣」（2026-12-02）
疊在 patch_frk.py（外資買賣超前50，已上正式版）之上。
用法：python3 patch_trk.py beta   → scan.html→beta_scan_trk.html、index.html→beta_trk.html
      python3 patch_trk.py prod   → 直接改 scan.html、index.html
資料：data/frk.json 的 tr／tb／tn／tbp／tnp（fetch_frk.py）。
世杰 12/2 20:00 定：預設金額、另留「股本%」切換（跟外資榜分開記：localStorage scanTrM）、要含 ETF、現有投信前20 保留不動。
"""
import sys
mode = sys.argv[1]
assert mode in ('beta', 'prod')
SCAN_DST = 'scan.html' if mode == 'prod' else 'beta_scan_trk.html'
HOME_DST = 'index.html' if mode == 'prod' else 'beta_trk.html'


def patch(src, dst, edits, post=None):
    s = open(src, encoding='utf-8').read()
    for old, new in edits:
        assert s.count(old) == 1, (src, s.count(old), old[:90])
        s = s.replace(old, new)
    if post:
        s = post(s)
    if dst.startswith('beta') and s.count('<title>') == 1 and '[beta]' not in s:
        s = s.replace('<title>', '<title>[beta] ')
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)


FS_THEME = "{id:'fstop',name:`💸 外資賣超前50 (${md(QDAYS[0])})`,stocks:rkList('fn',QDAYS[0]).map(x=>[x[0],''])})}}}"

scan = [
    ("let SDAYS=[],QDAYS=[],FRM='a';const isQ=k=>k==='fb'||k==='fn',RKEY={vtop:'v',qtop:'q',ttop:'t',srtop:'s',fbtop:'fb',fstop:'fn'},",
     "let SDAYS=[],QDAYS=[],FRM='a',TRM='a';const isQ=k=>k==='fb'||k==='fn'||k==='tb'||k==='tn',isTq=k=>k==='tb'||k==='tn',qM=k=>isTq(k)?TRM:FRM,RKEY={vtop:'v',qtop:'q',ttop:'t',srtop:'s',fbtop:'fb',fstop:'fn',tbtop:'tb',tstop:'tn'},"),
    ("try{if(localStorage.getItem('scanFrM')==='p')FRM='p'}catch(e){}", "try{if(localStorage.getItem('scanFrM')==='p')FRM='p';if(localStorage.getItem('scanTrM')==='p')TRM='p'}catch(e){}"),
    ("(window.QRX=window.QRX||{})[d+m]=r})})}}",
     "(window.QRX=window.QRX||{})[d+m]=r;{const t=q.tr||{};o.tb=(q.tb||[]).map(c=>[c,t[c][0]]);o.tn=(q.tn||[]).map(c=>[c,-t[c][0]]);o.tbp=(q.tbp||[]).map(c=>[c,t[c][2]]);o.tnp=(q.tnp||[]).map(c=>[c,-t[c][2]]);(window.TRX=window.TRX||{})[d+m]=t}})})}}"),
    (FS_THEME, FS_THEME[:-4] +
     ",{id:'tbtop',name:`🏦 投信買超前50 (${md(QDAYS[0])})`,stocks:rkList('tb',QDAYS[0]).map(x=>[x[0],''])},{id:'tstop',name:`🏧 投信賣超前50 (${md(QDAYS[0])})`,stocks:rkList('tn',QDAYS[0]).map(x=>[x[0],''])})}}}"),
    ("fb:'💵 外資買超前50',fn:'💸 外資賣超前50'}", "fb:'💵 外資買超前50',fn:'💸 外資賣超前50',tb:'🏦 投信買超前50',tn:'🏧 投信賣超前50'}"),
    ("fb:'var(--up)',fn:'var(--down)'};let TOPK", "fb:'var(--up)',fn:'var(--down)',tb:'var(--up)',tn:'var(--down)'};let TOPK"),
    ("if(isQ(k))return o[k+(FRM==='p'?'p':'')]||[];", "if(isQ(k))return o[k+(qM(k)==='p'?'p':'')]||[];"),
    ("+(isQ(k)?FRM:'')+D;", "+(isQ(k)?qM(k):'')+D;"),
    ("+(FRM==='p'?'%':'億'):k==='s'?", "+(qM(k)==='p'?'%':'億'):k==='s'?"),
    ("if(isQ(k)){const X=m=>(window.QRX||{})[D+m]||{},B=k==='fb',sg=", "if(isQ(k)){const X=m=>(window[isTq(k)?'TRX':'QRX']||{})[D+m]||{},B=k==='fb'||k==='tb',W=isTq(k)?'投信':'外資',sg="),
    ("${RMN[RKM]}外資${B?'買':'賣'}超${FRM==='p'?'佔股本':'金額'}第", "${RMN[RKM]}${W}${B?'買':'賣'}超${qM(k)==='p'?'佔股本':'金額'}第"),
    ("・外資連${cb>0?'買':'賣'} ${Math.abs(cb)} 天", "・${W}連${cb>0?'買':'賣'} ${Math.abs(cb)} 天"),
    ("${isS?'券資比':isQL?'外資':'排行'}</option>", "${isS?'券資比':isQL?(isTq(RKEY[sel.id])?'投信':'外資'):'排行'}</option>"),
    ("const a=sel.kind==='t'&&(sel.id==='isell'||sel.id==='fstop'),b=!!cur&&cur.kind==='t'&&(cur.id==='isell'||cur.id==='fstop');",
     "const a=sel.kind==='t'&&(sel.id==='isell'||sel.id==='fstop'||sel.id==='tstop'),b=!!cur&&cur.kind==='t'&&(cur.id==='isell'||cur.id==='fstop'||cur.id==='tstop');"),
    ("sum=v.reduce((a,x)=>a+(x.amt||0),0),B=TOPK==='fb';", "sum=v.reduce((a,x)=>a+(x.amt||0),0),B=TOPK==='fb'||TOPK==='tb',M=qM(TOPK);"),
    ("return `${B?'💵':'💸'} 前${v.length}", "return `${({fb:'💵',fn:'💸',tb:'🏦',tn:'🏧'})[TOPK]} 前${v.length}"),
    ("v=t?t.dataset.fm:FRM==='p'?'a':'p';if(v!==FRM){FRM=v;try{localStorage.setItem('scanFrM',FRM)}catch(x){}pick(cur)}return}}",
     "T=isTq(TOPK),v=t?t.dataset.fm:qM(TOPK)==='p'?'a':'p';if(v!==qM(TOPK)){if(T)TRM=v;else FRM=v;try{localStorage.setItem(T?'scanTrM':'scanFrM',v)}catch(x){}pick(cur)}return}}"),
    ("(isQ(nm.k)&&nm.cb?'・外資連'+", "(isQ(nm.k)&&nm.cb?'・'+(isTq(nm.k)?'投信':'外資')+'連'+"),
    ("(k==='fb'?css('--up'):k==='fn'?css('--down'):", "(k==='fb'||k==='tb'?css('--up'):k==='fn'||k==='tn'?css('--down'):"),
    ("外資買不代表續漲，要配合位階與連買天數一起看。",
     "外資買不代表續漲，要配合位階與連買天數一起看。<b>🏦 投信買超前50 / 🏧 投信賣超前50</b>＝投信當天買賣超最多的 50 檔，口徑跟外資榜相同 (預設金額、含 ETF；「股本%」≥0.5 億才入榜、不含 ETF，兩個榜的排法分開記)，進賣超名單自動切到「空」；跟 📈 投信買超前20 (佔股本%) 是兩份名單；站上統計投信買超訊號抱 10 日平均輸大盤，別當追價名單。"),
    ("v1202e", "v1202f"),
]


def rkz(s):
    # rkZ 外資／投信統計列：FRM → M（qM(TOPK)）
    i = s.index("function rkZ(){if(PMAP&&isQ(TOPK)){")
    j = s.index("  if(PMAP&&TOPK==='s'){", i)
    seg = s[i:j]
    assert seg.count("FRM==='p'") == 3, seg.count("FRM==='p'")
    return s[:i] + seg.replace("FRM==='p'", "M==='p'") + s[j:]


patch('scan.html', SCAN_DST, scan, rkz)

S = 'scan.html' if mode == 'prod' else SCAN_DST
home = [
    ('<a class="rkmain" href="fetf.html"><b>🌐 外資 ETF</b><span>ETF 排行・儀表・買賣超前50</span></a>'
     '<a class="rkbt" href="scan.html#fbtop" aria-label="外資買超前 50">買</a><a class="rkbt" href="scan.html#fstop" aria-label="外資賣超前 50">賣</a></div>',
     '<a class="rkmain" href="fetf.html"><b>🌐 法人</b><span>外資ETF</span></a>'
     f'<a class="rkbt" href="{S}#fbtop" aria-label="外資買超前 50">外買</a><a class="rkbt" href="{S}#fstop" aria-label="外資賣超前 50">外賣</a>'
     f'<a class="rkbt" href="{S}#tbtop" aria-label="投信買超前 50">投買</a><a class="rkbt" href="{S}#tstop" aria-label="投信賣超前 50">投賣</a></div>'),
    ('v1202d</span>', 'v1202e</span>'),
]
patch('index.html', HOME_DST, home)
