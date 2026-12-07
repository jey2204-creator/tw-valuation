#!/usr/bin/env python3
"""2026-12-07 掃描頁：日韓後面加 💱 美元兌台幣、💵 美元指數置頂卡，統計列加「💱匯率」開關。
世杰 20:24 問「我想看台幣匯率跟美元匯率、建議我怎麼做」→ Claude 提 ① 兩張卡＋開關（推薦）／② 統計列一行文字／③ 只做台幣；20:25 選「照 ① 出 beta」。
  順序：🇺🇸 美股 4 張 → 🇰🇷 KOSPI → 🇯🇵 日經 → 💱 美元兌台幣 → 💵 美元指數 → 📈 加權 → 櫃買 →（📦）。
  資料＝idx.json 的 "fx"（fetch_idx.py：Yahoo TWD=X、DX-Y.NYB；日期＝UTC）；盤中＝Worker yh_twd=x、yh_dx-y.nyb（外匯週一～週五全天）。
  美元兌台幣：K 線照原本的「1 美元換幾元台幣」畫；漲跌改寫成「台幣升 0.30%／台幣貶 0.30%」，紅＝台幣升值、綠＝台幣貶值（跟台股紅漲綠跌同方向）。
  匯率點數顯示到小數 2 位（數值 < 200 時）。
用法：python3 patch_fx.py       → beta_scan_fx.html
      python3 patch_fx.py prod  → scan.html
只能對 v1207d 的 scan.html 跑一次；頁尾版本換成 v1207e。
"""
import re, sys
prod = len(sys.argv) > 1 and sys.argv[1] == 'prod'

FN = r"""
const IXFX=[],YSYM={TWD:'TWD=X',DXY:'DX-Y.NYB'},RSYM={'TWD=X':'TWD','DX-Y.NYB':'DXY'};
// 2026-12-07 e：💱 美元兌台幣、💵 美元指數（idx.json 的 fx）→ 假分片 TW／DX
function ixFx(j){const A=j&&j.fx;if(!A)return;['TWD','DXY'].forEach(c=>{const u=A[c],g=c.slice(0,2);if(!u||!u.days||!u.d||u.d.filter(Boolean).length<30)return;
  SHARD[g]={ix:1,days:u.days,d:{[c]:u.d.map(r=>r?[r[0],r[1],null,null,null,null,null,null,r[2],r[3],r[4],null]:null)}};NAME[c]=IXN[c][0];MKT[c]=IXN[c][2];IXFX.push(c);
  if(u.mk&&u.mk.m&&u.mk.d)MKS[g]={m:u.mk.m,d:{[c]:u.mk.d}}})}
function fxOpen(){const d=new Date(),u=d.getUTCDay(),m=d.getUTCHours()*60+d.getUTCMinutes();return !(u===6||(u===0&&m<22*60)||(u===5&&m>21*60+55))}   // 外匯：週日 22:00～週五 22:00 (UTC)
function ixGrp(c){return IXFX.includes(c)?'fx':IXAS.includes(c)?'as':'us'}
function ixOpenC(c){const g=ixGrp(c);return g==='fx'?fxOpen():g==='as'?asOpen():usOpen()}
const twdS=x=>x==null?'—':'台幣'+(x<=0?'升':'貶')+Math.abs(x*100).toFixed(2)+'%';
"""

edits = [
    ("N225:['日經225',3.5,'日股','日經',1]};", "N225:['日經225',3.5,'日股','日經',1],TWD:['美元兌台幣',3.4,'匯率','台幣',1],DXY:['美元指數',3.4,'匯率','美元',1]};", 1),
    ("KS11:'🇰🇷',N225:'🇯🇵'};", "KS11:'🇰🇷',N225:'🇯🇵',TWD:'💱',DXY:'💵'};" + FN, 1),
    (";ixAs(j)}", ";ixAs(j);ixFx(j)}", 1),
    ("ids.unshift(...IXUS,...IXAS,...(IXOK?['T00','O00']:[]));", "ids.unshift(...IXUS,...IXAS,...IXFX,...(IXOK?['T00','O00']:[]));", 1),
    ("(IXAS.includes(c)?asOpen():usOpen())", "ixOpenC(c)", 1),
    ("function uslCodes(){return [...(PHIDE.us?[]:IXUS),...(PHIDE.as?[]:IXAS)]}", "function uslCodes(){return [...(PHIDE.us?[]:IXUS),...(PHIDE.as?[]:IXAS),...(PHIDE.fx?[]:IXFX)]}", 1),
    ("usOpen()||asOpen()?55e3:6e5", "uslCodes().some(ixOpenC)?55e3:6e5", 1),
    ("const c=String(q&&q.c||'').replace('^','').toUpperCase();", "const c=RSYM[String(q&&q.c||'').toUpperCase()]||String(q&&q.c||'').replace('^','').toUpperCase();", 1),
    ("'yh_'+encodeURIComponent('^'+c.toLowerCase())", "'yh_'+encodeURIComponent((YSYM[c]||'^'+c).toLowerCase())", 1),
    ("if(IXAS.length)g.push(['as','🌏日韓']);", "if(IXAS.length)g.push(['as','🌏日韓']);if(IXFX.length)g.push(['fx','💱匯率']);", 1),
    ("PHIDE[IXAS.includes(r.c)?'as':'us']", "PHIDE[ixGrp(r.c)]", 1),
    ("Object.assign({us:false,as:false,tw:false}", "Object.assign({us:false,as:false,fx:false,tw:false}", 1),
    # 盤中棒的漲跌改用報價自己的昨收（Yahoo 外匯日K 偶爾少一天，例如 12/5，用日K 算會錯）
    ("r.us=IXN[c][4]||0;", "r.us=IXN[c][4]||0;if(ul&&uq.y>0&&uq.z>0)r.chg=uq.z/uq.y-1;", 1),
    # 小卡：台幣漲跌反過來講、匯率小數 2 位
    ('<span class="${cls(r.chg)}${r.stale', '<span class="${cls(r.c===\'TWD\'?-r.chg:r.chg)}${r.stale', 1),
    ("${r.stale?'昨':''}${pct(r.chg)}</span>", "${r.stale?'昨':''}${r.c==='TWD'?twdS(r.chg):pct(r.chg)}</span>", 1),
    ("fmt(r.px,r.px>=1000?0:1)", "fmt(r.px,r.px>=1000?0:r.px<200?2:1)", 1),
    # 放大卡說明
    ("):r.us&&IXAS.includes(r.c)?`",
     "):r.us&&IXFX.includes(r.c)?`<span>${IXF[r.c]} <b>${IXN[r.c][0]}</b>・${md(r.d)}・${r.c==='TWD'?'數字＝1 美元換幾元台幣；變小＝台幣升值 (常伴隨外資匯入)、變大＝台幣貶值；小卡的漲跌已改寫成「台幣升／貶」':'美元對歐元、日圓等一籃子貨幣；走強＝資金回流美國，亞股通常承壓'}・Yahoo 國際報價，跟台北外匯收盤、台銀牌價會有小差距・不列入排名與統計</span>`:r.us&&IXAS.includes(r.c)?`", 1),
    ("「置頂 🇺🇸美股 🌏日韓 📈大盤」", "「置頂 🇺🇸美股 🌏日韓 💱匯率 📈大盤」", 1),
    ("、🇰🇷 KOSPI、🇯🇵 日經</b>", "、🇰🇷 KOSPI、🇯🇵 日經、💱 美元兌台幣、💵 美元指數</b> (美元兌台幣的漲跌寫成「台幣升／貶」，紅＝台幣升值)", 1),
]

if __name__ == '__main__':
    src, dst = 'scan.html', 'scan.html' if prod else 'beta_scan_fx.html'
    s = open(src, encoding='utf-8').read()
    for old, new, n in edits:
        assert s.count(old) == n, (s.count(old), old[:80])
        s = s.replace(old, new)
    s, nv = re.subn(r'v1207d', 'v1207e', s)
    assert nv == 1, nv
    if not prod:
        s = s.replace('<title>', '<title>[beta] ', 1)
    open(dst, 'w', encoding='utf-8').write(s)
    print('ok', dst)
