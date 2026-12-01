"""batch27 美股主題頁「📈 估值｜🚀 動能」切換（方案 A：只用現成價量資料，不動資料層）
資料：us/data/scan.json（63 根日 K、21 根量、MA20/50/200、52 週高低、財報首日）＋ us/data/index_px.json（S&P 500／那斯達克 100／費半）
python3 patch_mom.py        → 產生測試頁 us/index_test_mom.html
python3 patch_mom.py prod   → 改正式 us/index.html
"""
import sys
from pathlib import Path

R = Path(__file__).resolve().parent / "us"
prod = len(sys.argv) > 1 and sys.argv[1] == "prod"
s = (R / "index.html").read_text("utf-8")


def rep(s, a, b):
    assert s.count(a) == 1, a[:80]
    return s.replace(a, b)


CSS = r"""
/* batch27 動能模式 */
.useg{display:inline-flex;flex:none;border:1px solid var(--line);border-radius:999px;overflow:hidden;margin-left:8px;background:var(--card)}
.useg button{font:inherit;font-size:12px;font-weight:700;border:0;background:transparent;color:var(--muted);padding:3px 8px;cursor:pointer;white-space:nowrap}
.useg button[aria-pressed="true"]{background:var(--accent);color:#fff}
#tEdit .t{display:none}#themePage .top #tEdit{margin-left:8px}
.lst.mo th:nth-child(n+2):nth-child(-n+4),.lst.mo td:nth-child(n+2):nth-child(-n+4){padding-inline:2px;text-align:right}
.lst.mo td:nth-child(n+2):nth-child(-n+4){font-size:12.5px;font-family:var(--f-num);letter-spacing:-.2px;font-weight:600}
.lst.mo td.vr{text-align:right;font-family:var(--f-num);white-space:nowrap}.lst.mo th:last-child{text-align:right}
.lst.mo td.vr>b{font-size:14px;font-weight:600}.lst.mo td.vr .sub{font-size:11px;line-height:1.45}.lst.mo td.vr .sub i{font-style:normal;color:var(--muted);font-family:var(--f-body);font-size:10.5px;margin-right:2px}
.lst.mo .flag{display:inline-block;font-family:var(--f-body);font-size:10.5px;font-weight:600;border:1px solid currentColor;border-radius:5px;padding:0 4px;margin:2px 0 0 3px;line-height:1.4}
.lst.mo .pe{display:block;font-size:10.5px;color:var(--muted);font-family:var(--f-num);white-space:normal;line-height:1.3}.lst.mo td.sk{max-width:92px}.lst.mo .pe.hi{color:var(--warm);font-weight:600}
.lst.mo tr.nok td{color:var(--muted)}
.mobench{font-size:12px;color:var(--muted)}
"""
i = s.index("</style>")
s = s[:i] + CSS + s[i:]

s = rep(s, '<a href="#">← 全部主題</a><button type="button" class="dns" id="tDense"></button>',
        '<a href="#">← 全部主題</a><span class="useg" id="tSeg"></span><button type="button" class="dns" id="tDense"></button>')
s = rep(s, '<a class="sp" id="tEdit" href="#edit">✏️ 編輯這個主題</a>',
        '<a class="sp" id="tEdit" href="#edit" title="編輯這個主題">✏️<span class="t"> 編輯這個主題</span></a>')

JS = r"""
// ---------- batch27 主題頁動能模式（📈 估值｜🚀 動能，記在這台 localStorage usMode）----------
// 資料只用現成的：data/scan.json（每日追蹤＋指數成份補檔的近 63 根日 K、21 根量、MA20/50/200、52 週高低、財報首日）、data/index_px.json（大盤）
let MODE=(()=>{try{return localStorage.getItem('usMode')==='m'?'m':'v'}catch(e){return 'v'}})(),SC=null,SCREQ=null,IXP=null,IXREQ=null,MOC={},MTS=(()=>{try{return localStorage.getItem('usMoSort')||''}catch(e){return ''}})();
const loadSC=()=>SCREQ||(SCREQ=fetch('data/scan.json?v='+dv()).then(r=>r.ok?r.json():null).catch(()=>null).then(j=>{SC=j;MOC={};return j}));
const loadIXP=()=>IXREQ||(IXREQ=fetch('data/index_px.json?v='+dv()).then(r=>r.ok?r.json():null).catch(()=>null).then(j=>{IXP=j&&j.s||null;return IXP}));
function segPaint(){$('tSeg').innerHTML=`<button type="button" data-m="v" aria-pressed="${MODE==='v'}">📈 估值</button><button type="button" data-m="m" aria-pressed="${MODE==='m'}">🚀 動能</button>`;$('themePage').classList.toggle('mo',MODE==='m')}
$('tSeg').addEventListener('click',e=>{const b=e.target.closest('button[data-m]');if(!b||b.dataset.m===MODE)return;MODE=b.dataset.m;try{localStorage.setItem('usMode',MODE)}catch(e){}segPaint();if(CUR_T)themeRender(CUR_T)});
// 指數在某日（含）以前最後一筆收盤
function ixAt(code,d){const a=IXP&&IXP[code];if(!a)return null;let lo=0,hi=a.length-1,r=null;while(lo<=hi){const m=(lo+hi)>>1;if(a[m][0]<=d){r=a[m][1];lo=m+1}else hi=m-1}return r}
const ixRet=(code,d0,d1)=>{const a=ixAt(code,d0),b=ixAt(code,d1);return a&&b?(b/a-1)*100:null};
// 單檔動能：週／月／季＝收盤對比 5／21／61 個交易日前（scan.json 只有 63 根）
function moOf(id){if(id in MOC)return MOC[id];const x=SC&&SC.s&&SC.s[id];if(!x||!x.k||x.k.length<6)return MOC[id]=null;
  const k=x.k,n=k.length,c=i=>k[i]&&k[i][3],last=c(n-1),dt=i=>SC.cal[x.d0+i],r=j=>n-1-j>=0&&c(n-1-j)>0?(last/c(n-1-j)-1)*100:null;
  const v=x.v||[],avg=a=>a.length?a.reduce((p,q)=>p+q,0)/a.length:null,v5=avg(v.slice(-5)),v20=avg(v.slice(-20));
  const M50=(x.m||[])[1]||[],M200=(x.m||[])[2]||[],o={w:r(5),m:r(21),q:r(61),vr:v5&&v20?v5/v20:null,date:dt(n-1),close:last};   // m＝[MA20 序列, MA50 序列, MA200 序列]
  const a50=M50[M50.length-1],a200=M200[M200.length-1];o.d50=a50>0?(last/a50-1)*100:null;o.d200=a200>0?(last/a200-1)*100:null;
  o.h52=x.h52>0?(last/x.h52-1)*100:null;
  if(o.m!=null&&n>21){const sp=ixRet('SPX',dt(n-22),o.date);if(sp!=null){o.spm=sp;o.rel=o.m-sp}}
  const L=Math.min(M50.length,M200.length),f50=M50.slice(-L),f200=M200.slice(-L);
  for(let i=Math.max(1,L-20);i<L;i++){const p5=f50[i-1],p2=f200[i-1],c5=f50[i],c2=f200[i];if(!(p5>0&&p2>0&&c5>0&&c2>0))continue;   // 近 20 日 50 日線穿越 200 日線
    if(p5<=p2&&c5>c2)o.gx='金叉';else if(p5>=p2&&c5<c2)o.gx='死叉'}
  const E=(x.e||[]).filter(e=>e[0]>=n-21&&e[3]!=null).pop();if(E)o.er={q:E[1],s:E[2],r:E[3],d:dt(E[0])};
  return MOC[id]=o}
// 估值位階：本益比（循環股用淨值比）在自己近 6 年月資料的分位，追高時對照用
function pepOf(id){const o=ST[id];return o&&o.pep!=null?o:null}
{const _so=statOf;statOf=function(d,s){const o=_so(d,s),R=(d.riv||[]).filter(x=>x),cy=!!(s.cyc||d.cyclical),j=cy?5:4,cur=cy?(s.pb||(d.last||{}).pb):(s.pe||(d.last||{}).pe);
  const h=R.map(x=>x[j]).filter(v=>v>0);if(cur>0&&h.length>=24){o.pep=Math.round(h.filter(v=>v<=cur).length/h.length*100);o.pepk=cy?'PB':'PE';o.pev=cur}return o}}
const MOSORT={w:id=>(moOf(id)||{}).w,m:id=>(moOf(id)||{}).m,q:id=>(moOf(id)||{}).q,vr:id=>(moOf(id)||{}).vr,rel:id=>(moOf(id)||{}).rel,d50:id=>(moOf(id)||{}).d50,h52:id=>(moOf(id)||{}).h52,er:id=>((moOf(id)||{}).er||{}).r,wt:id=>soxW(id)};
const MOVR=['vr:-1','rel:-1','d50:-1','h52:-1','er:-1',''],MOVRL={vr:'量比',rel:'比大盤',d50:'離50日',h52:'離52高',er:'財報首日'};
const hot=(mo,p)=>mo&&mo.h52!=null&&mo.h52>-5&&p&&p.pep>=80;   // 離 52 週高 5% 內＋估值在自己歷史 8 成以上
function moTable(t){const el=$('tList'),[k,dir]=MTS.split(':');el.classList.add('mo');el.classList.remove('ix');let rows=t.stocks.slice();
  if(k&&MOSORT[k]){const f=MOSORT[k];rows.sort((a,b)=>{const x=f(a[0]),y=f(b[0]);if(x==null)return 1;if(y==null)return -1;return (x-y)*(+dir||-1)})}
  const top=SC?SC.cal[SC.cal.length-1]:'',th=(key,lb)=>{const on=!!key&&(key==='vr'?k in MOVRL:k===key);return `<th data-k="${key}" class="${on?'on':''}">${key==='vr'&&on?MOVRL[k]:lb}${on?(+dir>0?' ▲':' ▼'):''}</th>`};
  const pc=v=>v==null?'—':`<span class="${sgc(v)}">${pct(v,1)}</span>`,pp=v=>v==null?'—':`<span class="${sgc(v)}">${v>0?'+':''}${fmt(v,1)}</span>`;
  el.innerHTML=`<thead><tr>${th(t.idx?'wt':'','股票')}${th('w','週')}${th('m','月')}${th('q','季')}${th('vr','量比')}</tr></thead><tbody>`+rows.map(([id,note])=>{
    const s=stockOf(id),mo=moOf(id),p=pepOf(id),ob=t.obs&&t.obs.has(id);
    const nm=`<span class="nmw"><span class="nm">${id}</span><span class="cd" title="${esc(s.name||'')}">${esc(shortOf(s))}</span></span>`+
      (ob?'<span class="cap">➕觀察</span>':t.idx&&soxW(id)!=null?`<span class="cap">權重 ${fmt(soxW(id),2)}%</span>`:'')+
      (p?`<span class="pe${p.pep>=80?' hi':''}" title="${p.pepk==='PB'?'淨值比':'本益比'}在自己近 6 年月資料的分位：80% 以上＝比過去 8 成時間都貴">${p.pepk} ${fmt(p.pev,p.pev>=100?0:1)} <span style="white-space:nowrap">位階 ${p.pep}%</span></span>`:'')+
      (!DENSE&&note?`<div class="role">${esc(note)}</div>`:'');
    if(!mo)return `<tr data-id="${id}" class="nok"><td class="sk">${nm}</td><td colspan="4" style="text-align:right;font-size:11.5px">${SC?(tracked(id)?'無日K':'<span class="pill o">全市場</span> 無日K'):'…'}</td></tr>`;
    const old=top&&mo.date<top,tags=[mo.gx?`<span class="flag ${mo.gx==='金叉'?'vu':'vd'}" title="近 20 個交易日 50 日線${mo.gx==='金叉'?'由下往上':'由上往下'}穿過 200 日線">${mo.gx}</span>`:'',
      mo.h52!=null&&mo.h52>-1?'<span class="flag vu" title="收盤在 52 週最高價 1% 以內">新高</span>':'',hot(mo,p)?'<span class="flag" style="color:var(--warm)" title="離 52 週高 5% 內，而且估值在自己歷史 8 成以上：追高要想清楚">高檔貴</span>':'',
      old?`<span class="flag" style="color:var(--muted)" title="這檔資料停在 ${mo.date}，比其他檔早一天">前</span>`:''].join('');
    const p0=v=>v==null?'—':`<span class="${sgc(v)}">${pct(v,0)}</span>`,vr=`<b class="${mo.vr>=1.5?'vu':''}">${mo.vr==null?'—':fmt(mo.vr,2)}</b>`,
      le=mo.er?`<span class="sub"><i>財報${+mo.er.d.slice(5,7)}/${+mo.er.d.slice(8)}</i><span class="${sgc(mo.er.r)}">${mo.er.r>0?'▲':'▼'}${fmt(Math.abs(mo.er.r),1)}%</span></span>`:'';
    const right=`${vr}<span class="sub"><i>50日</i>${p0(mo.d50)}</span><span class="sub"><i>200日</i>${p0(mo.d200)}</span><span class="sub"><i>離52高</i>${p0(mo.h52)}</span><span class="sub"><i>比大盤</i>${pp(mo.rel)}</span>${le}${tags?`<span class="sub">${tags}</span>`:''}`;
    return `<tr data-id="${id}"><td class="sk">${nm}</td><td>${pc(mo.w)}</td><td>${pc(mo.m)}</td><td>${pc(mo.q)}</td><td class="vr">${right}</td></tr>`}).join('')+'</tbody>';
  el.onclick=e=>{const h=e.target.closest('th[data-k]');if(h){const nk=h.dataset.k,cur=MTS.split(':');
      if(!nk)MTS='';else if(nk==='vr'){const i=MOVR.indexOf(MTS);MTS=MOVR[i<0?0:(i+1)%MOVR.length]}else MTS=cur[0]===nk?(cur[1]==='-1'?nk+':1':''):nk+':-1';
      try{localStorage.setItem('usMoSort',MTS)}catch(e){}moTable(t);return}
    const r=e.target.closest('tr[data-id]');if(r)location.hash=r.dataset.id}}
{const _tt=tTable;tTable=function(t){if(MODE==='m'){if(!SC||!IXP)Promise.all([loadSC(),loadIXP()]).then(()=>{if(!$('themePage').hidden&&CUR_T===t.id&&MODE==='m')themeRender(t.id)});return moTable(t)}$('tList').classList.remove('mo');return _tt(t)}}
{const _tr=themeRender;themeRender=function(tid){_tr(tid);segPaint();if(MODE!=='m')return;const t=THEMES.find(x=>x.id===tid);if(!t)return;
  const ids=t.stocks.filter(notObs(t)).map(x=>x[0]),M=ids.map(moOf).filter(Boolean),N=M.length,md=f=>median(M.map(f)),mw=md(o=>o.w),mm=md(o=>o.m),mq=md(o=>o.q),vr=md(o=>o.vr),h=md(o=>o.h52);
  const a50=M.filter(o=>o.d50>0).length,a200=M.filter(o=>o.d200>0).length,nh=ids.filter(i=>hot(moOf(i),pepOf(i))).length;
  const b=(v,f)=>v==null?'—':`<b class="${sgc(v)}">${f(v)}</b>`,br=(n,N)=>`<b class="${n*2>N?'vu':n*2<N?'vd':''}">${n}</b>／${N}`;
  const last=SC?SC.cal[SC.cal.length-1]:null,d0=SC&&SC.cal.length>21?SC.cal[SC.cal.length-22]:null;
  const bench=last&&d0&&IXP?[['SPX','S&P 500'],['NDX','那斯達克 100'],['SOX','費半']].map(([c,l])=>{const v=ixRet(c,d0,last);return v==null?'':`${l} ${b(v,x=>pct(x,1))}`}).filter(Boolean).join('・'):'';
  const sp=last&&d0?ixRet('SPX',d0,last):null;
  $('tSum').innerHTML=!SC?'動能資料載入中…':N?`${ids.length} 檔${ids.length>1?'中位數':''}：週 ${b(mw,x=>pct(x,1))}・月 ${b(mm,x=>pct(x,1))}・季 ${b(mq,x=>pct(x,1))}・量比 <b class="${vr>=1.5?'vu':''}">${fmt(vr,2)}</b>`+
    `<br>站上 50 日線 ${br(a50,N)}・站上 200 日線 ${br(a200,N)}・離 52 週高 ${b(h,x=>pct(x,1))}${N<ids.length?`・<span style="color:var(--warm)">${ids.length-N} 檔無日K</span>`:''}`+
    (bench?`<br><span class="mobench">同期大盤（近一月）${bench}</span>${mm!=null&&sp!=null?`・主題比 S&P ${b(mm-sp,x=>(x>0?'+':'')+fmt(x,1)+' 點')}`:''}`:'')+
    (nh?`<br><span style="color:var(--warm)">⚠️ ${nh} 檔「高檔貴」：離 52 週高 5% 內、估值也在自己歷史 8 成以上，追高前先切回 📈 估值 看一眼</span>`:'')+
    (last?`<br><span class="mobench">日 K 到 ${+last.slice(5,7)}/${+last.slice(8)}（美東收盤）</span>`:''):'這個主題的股票都沒有每日日 K（全市場股票只有每週財報）';
  $('tFoot').innerHTML=`週／月／季＝最新收盤對比 5／21／61 個交易日前（未還原股利，跨除息日會略低）。量比＝5 日均量 ÷ 20 日均量，≥1.5 標紅＝放量。50日／200日＝收盤離 50／200 日均線多少（正＝站上；美國法人看 50／200 日線，不看台股的月季年線）。離52高＝收盤對比 52 週最高價。比大盤＝近一月漲跌 − 同期 S&P 500 漲跌（百分點），正＝跑贏大盤。財報＝近一個月內公布財報的首日漲跌（▲▼）。<br>`+
    `標籤：<span class="flag vu" style="display:inline-block;border:1px solid;border-radius:5px;padding:0 4px;font-size:10.5px">金叉</span>／<span class="flag vd" style="display:inline-block;border:1px solid;border-radius:5px;padding:0 4px;font-size:10.5px">死叉</span>＝近 20 個交易日 50 日線穿過 200 日線；新高＝收盤在 52 週高 1% 以內；<span style="color:var(--warm)">高檔貴</span>＝離 52 週高 5% 內，而且股票欄的「位階」（本益比在自己近 6 年月資料的分位，循環股用淨值比）≥80%；前＝資料比其他檔晚一天。<br>`+
    `美股沒有台股那種每日法人買賣超與集保大戶資料，所以這裡只看價量；動能只說明漲得多不多、有沒有人追，不說明貴不貴，也不是買進訊號。點欄位標題排序，「量比」連點：量比 → 比大盤 → 離50日 → 離52高 → 財報首日。`+
    (t.stocks.some(([i])=>!tracked(i))?'<br>全市場股票（不在每日追蹤）沒有日 K，列「無日K」；要看動能得加進每日追蹤。':'')}}
segPaint();
"""
s = rep(s, "// ---------- 主題頁「台股這邊」", JS + "// ---------- 主題頁「台股這邊」")

if prod:
    (R / "index.html").write_text(s, "utf-8")
    print("prod：us/index.html")
else:
    (R / "index_test_mom.html").write_text(s, "utf-8")
    print("test：us/index_test_mom.html")
