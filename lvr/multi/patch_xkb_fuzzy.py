#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""銷控表:預售和成屋對不起來時，改用「同樓層、坪數與總價相近」推定門牌，並把對不到預售戶別的門牌直接補成欄位。
用法: python3 patch_xkb_fuzzy.py <舊 index.html> <新 index.html>
2026-12-29。只改 index.html；要先有 patch_xkb 系列(含早期預售 XEP)。重複套會報「已經套過」。

原本的做法:預售申報和成屋登錄「同一天、同總價、同樓層」才算同一戶，用這些配對推定門牌(之N)對應哪個戶別。
橋頭之星(麥寮)這類建案:成屋是交屋當天集中過戶，日期和總價都和預售申報不同 → 一對都配不到 → 成屋完全沒併進來。
這次加的備援(只有原本配對不到 2 對時才啟用，原本配得到的建案完全不變):
 1. 成屋樓層:登記寫「見其他登記事項」時，改從門牌的「N樓」取。
 2. 模糊配對:同樓層、坪數差 6% 內、總價差 6% 內、有沒有車位相同、成屋日期不早於預售；最接近的要比第二接近的好 1.5 個百分點以上才算。
 2b. 同一個預售戶在兩個以上的門牌號都配得到時不算(兩棟格局一樣，分不出來)。
 3. 棟的認定:配對數最多的門牌號，至少 3 對而且至少是預售戶數的三成；其他門牌號要有最多那個的一半以上才一起收。
 4. 對不到預售戶別的門牌:用「門牌之N」當欄位補進表裡(分棟按鈕多一個「門牌」)。
 5. 交屋過戶那一筆(和預售總價差 6% 內的第一筆成屋)視為同一次買賣，不算轉手、不重複顯示。
"""
import sys

def rep(s, a, b, n=1):
    c = s.count(a)
    if c != n:
        sys.exit("找不到或數量不符(%d≠%d): %s" % (c, n, a[:70]))
    return s.replace(a, b)

def main():
    src, dst = sys.argv[1], sys.argv[2]
    s = open(src, encoding="utf-8").read()
    if "XHO" in s:
        sys.exit("已經套過")

    # 1. 全域:交屋過戶註記
    s = rep(s, 'XEP={},XKBCSV=null;', 'XEP={},XHO={},XKBCSV=null;')
    # 2. 分棟:門牌欄自成一組
    s = rep(s, 'function xkbBldg(k){var m=/^(.*?棟)/.exec(k);return m?m[1]:"";}',
            'function xkbBldg(k){var m=/^(.*?棟)/.exec(k)||/^(門牌)/.exec(k);return m?m[1]:"";}')
    # 3. 每次重畫時清掉
    s = rep(s, 'var XM="",XMn=0;XEP={};(function(){', 'var XM="",XMn=0;XEP={};XHO={};(function(){var FZ=0,FZn=0,FZd=0;')
    # 4. 配對不到時的備援
    old = ('if(pairs<2)return;var map={},used={},top=function(v){var t=0,b=null;Object.keys(v).forEach(function(c){t+=v[c];if(b==null||v[c]>v[b])b=c;});return v[b]>=t*0.8?b:null;};\n'
           '    Object.keys(votes).forEach(function(k){var b=top(votes[k]),bb=k.split("|")[0];if(b==null||used[bb+"|"+b])return;used[bb+"|"+b]=1;map[k]=b;});\n'
           '    if(Object.keys(map).length<2)return;')
    new = ('var map={},used={},top=function(v){var t=0,b=null;Object.keys(v).forEach(function(c){t+=v[c];if(b==null||v[c]>v[b])b=c;});return v[b]>=t*0.8?b:null;};\n'
           '    var mk=function(){map={};used={};Object.keys(votes).sort(function(x,y){var s=function(k){var v=votes[k],m=0;Object.keys(v).forEach(function(c){if(v[c]>m)m=v[c];});return m;};return FZ?s(y)-s(x):0;}).forEach(function(k){var b=top(votes[k]),bb=k.split("|")[0];if(b==null||used[bb+"|"+b])return;used[bb+"|"+b]=1;map[k]=b;});};\n'
           '    if(pairs>=2)mk();\n'
           '    /* 2026-12-29 備援:同日同總價配不到(成屋是交屋當天集中過戶、總價也不同)時，改用同樓層、坪數與總價相近推定 */\n'
           '    var FL=function(r){var f=floorOf(r);if(f!=null)return f;var m=/號(?:地下)?([0-9一二三四五六七八九十]+)樓/.exec(hw(r.addr).replace(/\\s+/g,""));if(!m||/號地下/.test(hw(r.addr)))return null;f=cnNum(m[1]);return f&&f>=1&&f<=60?f:null;};\n'
           '    if(pairs<2||Object.keys(map).length<2){(function(){var dmin=Math.min.apply(null,all.map(function(r){return r.date;}));\n'
           '      var P=[];Object.keys(cells).forEach(function(ck){var L=cells[ck].filter(function(r){return r.k==="b"&&!r.cd&&r.area>0&&r.total>0;});if(!L.length)return;L.sort(function(a,b){return a.date-b.date;});var r=L[L.length-1],i=ck.indexOf("|");P.push({f:+ck.slice(0,i),k:ck.slice(i+1),r:r});});\n'
           '      if(P.length<5)return;var cnP=Object.keys(cols),sgP=cnP.filter(function(k){return Object.keys(cols[k]).length===1;}).length;if(Object.keys(flo).length>3&&sgP>cnP.length*0.6||coll>Object.keys(cells).length*0.1)return;\n'
           '      var U={};A.forEach(function(r){if(r.date<dmin||!(r.area>0)||!(r.total>0)||!FTYPES[r.type])return;var f=FL(r);if(f==null)return;var a=ak(r);if(!a)return;var k=a.b+"|"+f+"|"+a.n,o=U[k];if(!o||r.date<o.r.date)U[k]={b:a.b,f:f,n:a.n,r:r};});\n'
           '      var byBF={};Object.keys(U).forEach(function(k){var u=U[k];(byBF[u.b+"|"+u.f]=byBF[u.b+"|"+u.f]||[]).push(u);});\n'
           '      var bs={};Object.keys(U).forEach(function(k){bs[U[k].b]=1;});var prs=[],cnt={};\n'
           '      Object.keys(bs).forEach(function(b){P.forEach(function(p){var L=byBF[b+"|"+p.f];if(!L)return;var best=null,sec=null;\n'
           '        L.forEach(function(u){if(u.r.date<p.r.date)return;if(xkbPk(u.r)!==xkbPk(p.r))return;var da=Math.abs(u.r.area/p.r.area-1),dt=Math.abs(u.r.total/p.r.total-1);if(da>0.06||dt>0.06)return;var sc=da+dt;if(!best||sc<best.sc){sec=best;best={u:u,sc:sc};}else if(!sec||sc<sec.sc)sec={u:u,sc:sc};});\n'
           '        if(!best||(sec&&sec.sc-best.sc<0.015))return;prs.push({b:b,n:best.u.n,k:p.k,p:p});});});\n'
           '      /* 同一個預售戶在兩個以上的門牌號都配得到(兩棟格局一樣)時分不出來，不算 */\n'
           '      prs.forEach(function(q){q.p.nb=(q.p.nb||0)+1;});prs=prs.filter(function(q){return q.p.nb===1;});prs.forEach(function(q){cnt[q.b]=(cnt[q.b]||0)+1;});\n'
           '      var bb=null;Object.keys(cnt).forEach(function(b){if(!bb||cnt[b]>cnt[bb])bb=b;});\n'
           '      if(!bb||cnt[bb]<3)return;\n'
           '      var v0=votes,f0=vf,p0=pairs,m0=map,bad=function(){votes=v0;vf=f0;pairs=p0;map=m0;FZ=0;FZn=0;};\n'
           '      votes={};vf={};pairs=0;FZ=1;prs.forEach(function(q){if(cnt[q.b]<Math.max(3,cnt[bb]*0.5))return;var key=q.b+"|"+q.n;(votes[key]=votes[key]||{})[q.k]=(votes[key][q.k]||0)+1;pairs++;});\n'
           '      if(pairs<P.length*0.5)return bad();mk();\n'
           '      /* 門檻:採用的票數要占七成以上；每個門牌號要有四成以上的門牌對得到預售戶別，不然多半是別的社區 */\n'
           '      var kept=0;Object.keys(map).forEach(function(k){kept+=votes[k][map[k]]||0;});if(kept<pairs*0.7)return bad();\n'
           '      var dAll={},dMap={};Object.keys(U).forEach(function(k){var u=U[k];(dAll[u.b]=dAll[u.b]||{})[u.n]=1;});Object.keys(map).forEach(function(k){var q=k.split("|");(dMap[q[0]]=dMap[q[0]]||{})[q[1]]=1;});\n'
           '      Object.keys(dMap).forEach(function(b){if(Object.keys(dMap[b]).length<Object.keys(dAll[b]||{}).length*0.4){Object.keys(map).forEach(function(k){if(k.split("|")[0]===b){pairs-=votes[k][map[k]]||0;delete map[k];}});}});\n'
           '      if(pairs<2||Object.keys(map).length<2)return bad();FZn=pairs;})();}\n'
           '    if(pairs<2||Object.keys(map).length<2)return;')
    s = rep(s, old, new)
    # 5. 對不到預售戶別的門牌 → 補成欄位(只在備援時)
    old = '    // 同門牌但不是這棟(較舊的大樓共用門牌號):成交日早於本案第一筆預售、或屋齡比本案還老的不放\n'
    new = ('    if(FZ){var nb=Object.keys(blds).length,hhF=xkbHH(PC,PD,PN),nwU={},d00=Math.min.apply(null,all.map(function(r){return r.date;}));A.forEach(function(r){var a=ak(r);if(!a||!blds[a.b]||map[a.b+"|"+a.n]||!FTYPES[r.type]||r.date<d00)return;var f=FL(r);if(f!=null)nwU[a.b+"|"+f+"|"+a.n]=1;});\n'
           '      /* 有備查戶數時:預售已申報戶數＋補進來的門牌戶數不能超過備查戶數＋容許值，超過就不補(多半是預售戶重複或別棟) */\n'
           '      var nP=Object.keys(cells).length,okD=!hhF||nP+Object.keys(nwU).length<=hhF+Math.max(3,hhF*0.2);\n'
           '      if(okD)A.forEach(function(r){var a=ak(r);if(!a||!blds[a.b]||map[a.b+"|"+a.n]||!FTYPES[r.type]||FL(r)==null)return;var c="門牌"+(nb>1?a.b.replace(/^.*?([^路街段巷弄]*號)$/,"$1"):"")+(a.n==="0"?(nb>1?"":"(沒有之)"):"之"+a.n);map[a.b+"|"+a.n]=c;cols[c]=cols[c]||{};FZd++;});}\n'
           + old)
    s = rep(s, old, new)
    # 6. 放進格子時的樓層:備援時用門牌的樓
    old = ('      var f=floorOf(r);if(f==null)return;var c0=fmap[a.b+"|"+f+"|"+a.n]||(fbad[a.b+"|"+f]?null:map[a.b+"|"+a.n]);')
    new = ('      if(FZ&&(!FTYPES[r.type]||r.date<d0))return;var f=FZ?FL(r):floorOf(r);if(f==null)return;var c0=fmap[a.b+"|"+f+"|"+a.n]||(fbad[a.b+"|"+f]?null:map[a.b+"|"+a.n]);')
    s = rep(s, old, new)
    # 7. 交屋過戶註記＋說明文字
    old = ('    var bl=Object.keys(blds),ex=Object.keys(map).sort(function(x,y){return xkbNat(x,y);}).slice(0,5).map(')
    new = ('    if(FZ)Object.keys(cells).forEach(function(ck){var L=cells[ck],pb=L.filter(function(r){return r.k==="b"&&!r.cd;}),pa=L.filter(function(r){return r.k==="a";});if(!pb.length||!pa.length)return;pb.sort(function(x,y){return x.date-y.date;});pa.sort(function(x,y){return x.date-y.date;});var p=pb[pb.length-1],a1=pa[0];if(a1.date>=p.date&&p.total>0&&Math.abs(a1.total/p.total-1)<=0.06)XHO[a1.id]=1;});\n'
           + old)
    s = rep(s, old, new)
    old = ('"依 "+pairs+" 對同日同總價的預售／成屋配對推定門牌("+ex.join("、")+(Object.keys(map).length>5?"…":"")+")，併入同棟成屋成交 "+XMn+" 筆";})();')
    new = ('(FZ?"預售申報和成屋登錄的日期、總價都不同(成屋是交屋時集中過戶)，改用同樓層、坪數與總價相近(各 6% 內)的 "+FZn+" 對推定門牌(":"依 "+pairs+" 對同日同總價的預售／成屋配對推定門牌(")+ex.filter(function(t){return !/＝門牌/.test(t);}).join("、")+(Object.keys(map).length>5?"…":"")+")，併入同棟成屋成交 "+XMn+" 筆"+(FZ&&FZd?"；其中對不到預售戶別的門牌直接用「門牌之N」當欄位，這些多半是 110/7 前簽約、交屋才登錄的戶，登錄日是交屋日、不是簽約日":"");})();')
    s = rep(s, old, new)
    # 8. 交屋過戶那一筆不重複顯示
    old = ('if(r.k==="a"&&L.some(function(q){return q.k==="b"&&q.total===r.total;}))return;if(!seen[kk]){seen[kk]=1;u.push(r);}});\n'
           '    var lt=u[u.length-1],fi=xkbFI(u),fe=u[fi],last=XKB.fh?fe:lt,cx=!!last.cd,tr=u.some(function(r){return r.xf||r.xs||r.xr;}),v=cx?0:xkbV(last);st[ck]={L:u,last:last,lt:lt,fe:fe,fi:fi,cx:cx,tr:tr,v:v,nh:u[0].k==="a"&&!XEP[u[0].id],ep:u[0].k==="a"&&!!XEP[u[0].id],rs:u.slice(fi+1).some(function(r){return r.k==="a";})};\n'
           '    if(cx)nCx++;else{nSold++;if(v>0)us.push(v);}if(tr)nX++;if(u.length>1)nM++;});\n'
           '  us.sort(function(a,b){return a-b;});var qt=[0.2,0.4,0.6,0.8].map(function(p){return us.length?us[Math.min(us.length-1,Math.floor(us.length*p))]:0;});\n'
           '  var qOf=')
    if s.count(old) != 1:
        sys.exit("找不到第 8 處")
    s = s.replace(old, old.replace('if(r.k==="a"&&L.some(function(q){return q.k==="b"&&q.total===r.total;}))return;',
                                   'if(r.k==="a"&&(XHO[r.id]||L.some(function(q){return q.k==="b"&&q.total===r.total;})))return;'))
    open(dst, "w", encoding="utf-8").write(s)
    print("ok", len(s))

if __name__ == "__main__":
    main()
