# 2026-12-01：🔥 主力訊號主題頁加日期選單（9/16 起 fire_hist 的交易日）＋股名下方 🆕新進／連N天、舊日期「至今±%」、數字最新/當日
# 用法：python3 patch_firedate.py → beta_fired.html；python3 patch_firedate.py prod → 蓋 index.html
import sys,re
s=open('index.html',encoding='utf-8').read()
def R(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]);s=s.replace(a,b)
assert 'FDAY' not in s
# 1. fireTheme(day)
i=s.index('function fireTheme(){');j=s.index('let FIREPOOL=0;')
s=s[:i]+r"""function fireTheme(day){if(!MO||!MO.d)return [];const last=MO.asof||'';day=day||last;const md=day?`${+day.slice(4,6)}/${+day.slice(6)}`:'';
  const src=THEMES.filter(t=>t.id!=='fire'),pool=[...new Set([...src.flatMap(t=>t.stocks.map(x=>x[0])),...(store.get('fav')||[])])];
  const hasH=!!(FH&&FH.days&&FH.days.length),days=[...new Set([...(hasH?FH.days:[]),last].filter(Boolean))].sort(),di=days.indexOf(day);
  const has=(d,id)=>d===last?!!(MO.d[id]&&MO.d[id][MF.fire]):!!(FH&&FH.d[d]&&FH.d[d][id]);
  const mOf=id=>day===last?(MO.d[id]||[])[MF.m]:((FH&&FH.d[day]||{})[id]||[])[1];
  const hit=pool.filter(id=>has(day,id)).sort((x,y)=>{const p=mOf(x),q=mOf(y);return p==null?1:q==null?-1:q-p});
  const own=id=>((src.find(t=>!lowT(t.id)&&t.stocks.some(x=>x[0]===id))||src.find(t=>t.id!==FAVT&&t.stocks.some(x=>x[0]===id))||{name:'⭐ 自選'}).name).replace(/\s*[（(][^）)]*[）)]$/,'');
  const stk=id=>{if(!hasH||di<1)return '';let n=1,k=di-1;while(k>=0&&has(days[k],id)){n++;k--}return n===1?'<span style="color:var(--accent);font-weight:700">🆕新進</span>・':`<span style="color:var(--warm);font-weight:700">連${n}天${k<0?'+':''}</span>・`};
  const aft=id=>{if(day===last||!FH)return '';const r=(FH.d[day]||{})[id],c0=r&&r[6],c1=sv(id,'close');if(!c0||!c1)return '';const v=(c1/(c0*adjF(id,day,last))-1)*100;return `・<span class="${sign(v)}" style="font-weight:700">至今${pct(v)}</span>`};
  FIREPOOL=pool.length;
  return [{id:'fire',name:`🔥 主力訊號${md?` (${md})`:''}`,auto:true,fire:true,fday:day,desc:'月漲幅 &gt; 0、量比 (5 日均量 ÷ 20 日均量) ≥ 1.5、且投信或外資 5 日買超 ≥ 5 日成交量的 1%',stocks:hit.map(id=>[id,day===last?stk(id)+own(id):(stk(id)+aft(id).replace(/^・/,'')).replace(/・$/,'')+`<br><span style="color:var(--muted)">${own(id)}</span>`])}]}
// 主題頁日期切換：FDAY=''＝最新；FCUR＝畫面上的訊號日；FTMODE＝數字 now｜day；離開主題頁就回到最新
let FDAY='',FCUR='',FTMODE='now',FLOAD=null;
function fireLoad(){return FLOAD||(FLOAD=Promise.all([fhLoad(),fetch('data/adj.json?t='+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():null).catch(()=>null).then(j=>{if(j&&j.ev&&!Object.keys(ADJX).length)ADJX=j.ev})]))}
function fireDays(){const last=MO&&MO.asof||'';return [...new Set([...(FH&&FH.days||[]),last].filter(Boolean))].sort().reverse()}
document.addEventListener('change',e=>{if(e.target&&e.target.id==='fhTDay'){FDAY=e.target.value===(MO&&MO.asof)?'':e.target.value;FTMODE='now';showTheme('fire')}});
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('#fTMode');if(!b)return;e.preventDefault();const t=e.target.closest('i[data-p]');FTMODE=t?t.dataset.p:FTMODE==='day'?'now':'day';showTheme('fire')});
"""+s[j:]
# 2. showTheme：fire 主題換成選定日期的名單＋標題日期選單
R("  if(NCUR)$('tName').innerHTML=",
  "  FCUR='';if(tid!=='fire'){FDAY='';FTMODE='now'}else if(t.fire&&MO){if(!FH)fireLoad().then(()=>{if(decodeURIComponent(location.hash.slice(1))==='t/fire')showTheme('fire')});const a=fireTheme(FDAY)[0];if(a)t=a;FCUR=t.fday}\n  if(FCUR&&FH)$('tName').innerHTML=`🔥 主力訊號 <select id=\"fhTDay\" class=\"ntday${FCUR===MO.asof?'':' old'}\" aria-label=\"訊號日期\">${fireDays().map(d=>`<option value=\"${d}\"${d===FCUR?' selected':''}>${ntMd(d)} (${ntWk(d)})</option>`).join('')}</select>`;else if(NCUR)$('tName').innerHTML=")
R("$('tScan').href='scan.html#'+encodeURIComponent(t.id);",
  "$('tScan').href=t.fire&&FCUR&&MO&&FCUR!==MO.asof?'scan.html?d='+FCUR+'#fire':'scan.html#'+encodeURIComponent(t.id);")
# 3. 主題頁表格：舊日期時用主力訊號歷史（上榜後漲跌、數字當日）
R("function table(el,items,sortKey,mode){const _h=HX;HX=el&&el.id==='hotTbl'?HOTC:null;",
  "function table(el,items,sortKey,mode){const _h=HX;HX=el&&el.id==='hotTbl'?HOTC:el&&el.id==='tTbl'&&FCUR&&MO&&FCUR!==MO.asof&&FH&&MODE==='m'?{day:FCUR,mode:FTMODE}:null;")
# 4. 說明列
old=re.search(r"  else if\(t\.fire\)\$\('tSum'\)\.innerHTML=`<span class=\"asof\">🔥 訊號日 \$\{MO\.asof\.slice\(4,6\)\}/\$\{MO\.asof\.slice\(6\)\}・",s).group(0)
R(old,"  else if(t.fire)$('tSum').innerHTML=`<span class=\"asof\">🔥 ${FCUR===MO.asof?'訊號日':'歷史'} ${ntMd(FCUR)} (${ntWk(FCUR)})・</span>${FCUR!==MO.asof&&FH&&MODE==='m'?` <button type=\"button\" id=\"fTMode\" class=\"ntm\">數字 <i data-p=\"now\" class=\"${FTMODE==='now'?'on':''}\">最新</i><i data-p=\"day\" class=\"${FTMODE==='day'?'on':''}\">${ntMd(FCUR)}當日</i></button>`:''}<span class=\"asof\">")
R("${ids.length?'':'<b style=\"font-size:15px\">今天沒有命中</b><br>'}","${ids.length?'':`<b style=\"font-size:15px\">${FCUR===MO.asof?'今天':'這天'}沒有命中</b><br>`}${FH?'':'⏳ 讀取歷史中…<br>'}")
R("股名下方＝所屬主題。連續天數、掉出名單、過去統計：首頁「🔥 主力訊號」列展開。","<b>🆕新進</b>＝前一交易日沒有；<b>連N天</b>＝連續符合天數；<b>至今</b>＝那天收盤 → 最新收盤 (已還原除權息)。標題旁切換日期，離開這頁回到最新。掉出名單、過去統計：首頁「🔥 主力訊號」列。")
s=re.sub(r'v1201[a-z]</span>','v1201j</span>',s)
out='index.html' if sys.argv[1:]==['prod'] else 'beta_fired.html'
open(out,'w',encoding='utf-8').write(s);print('→',out)
