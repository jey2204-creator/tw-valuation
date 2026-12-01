# 2026-12-01：首頁產業主題加自動主題「🔥 主力訊號」，排在 ⭐ 自選股後面；0 檔照樣顯示「今天沒有命中」
# 用法：python3 patch_firet.py → beta_fire.html；python3 patch_firet.py prod → 蓋 index.html
import sys,re
src='index.html';s=open(src,encoding='utf-8').read()
def R(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]);s=s.replace(a,b)
assert 'fireTheme' not in s
# 1. isAuto／lowT 加 fire
R("const lowT=id=>id===FAVT||","const lowT=id=>id===FAVT||id==='fire'||")
R("const isAuto=id=>AUTO_IDS.includes(id)||id===FAVT;","const isAuto=id=>AUTO_IDS.includes(id)||id===FAVT||id==='fire';")
# 2. fireTheme()
R("function autoThemes(){","""// ---- 🔥 主力訊號自動主題（2026-12-01）：跟首頁「🔥 主力訊號」列同一份（範圍＝產業主題＋自選、momentum.json 最新一天）；依月漲幅排序，備註＝所屬主題
function fireTheme(){if(!MO||!MO.d)return [];const a=MO.asof||'',md=a?`${+a.slice(4,6)}/${+a.slice(6)}`:'';
  const src=THEMES.filter(t=>t.id!=='fire'),pool=[...new Set([...src.flatMap(t=>t.stocks.map(x=>x[0])),...(store.get('fav')||[])])];
  const hit=pool.filter(id=>MO.d[id]&&MO.d[id][MF.fire]).sort((x,y)=>{const p=MO.d[x][MF.m],q=MO.d[y][MF.m];return p==null?1:q==null?-1:q-p});
  const own=id=>((src.find(t=>!lowT(t.id)&&t.stocks.some(x=>x[0]===id))||src.find(t=>t.id!==FAVT&&t.stocks.some(x=>x[0]===id))||{name:'⭐ 自選'}).name).replace(/\\s*[（(][^）)]*[）)]$/,'');
  FIREPOOL=pool.length;
  return [{id:'fire',name:`🔥 主力訊號${md?` (${md})`:''}`,auto:true,fire:true,desc:'月漲幅 &gt; 0、量比 (5 日均量 ÷ 20 日均量) ≥ 1.5、且投信或外資 5 日買超 ≥ 5 日成交量的 1%',stocks:hit.map(id=>[id,own(id)])}]}
let FIREPOOL=0;
function autoThemes(){""")
# 3. 動能資料讀到後插進 BASE
R("  try{const r=await fetch('data/momentum.json?t='+Date.now());if(r.ok)MO=await r.json()}catch(e){}\n",
  "  try{const r=await fetch('data/momentum.json?t='+Date.now());if(r.ok)MO=await r.json()}catch(e){}\n  try{const f=fireTheme();if(f.length){BASE=[...f,...BASE.filter(t=>t.id!=='fire')];applyCfg()}}catch(e){}   // 2026-12-01：🔥 主力訊號主題\n")
# 4. 位置：沒手動排過時接在 ⭐ 自選股後面
R("   // ⭐ 自選股：2026-12-01 改成預設在 📦 ETF 前面（原本在低軌衛星上方）",
  "   // ⭐ 自選股：2026-12-01 改成預設在 📦 ETF 前面（原本在低軌衛星上方）\n  if(ids.includes('fire')&&!c.order.includes('fire')){ids.splice(ids.indexOf('fire'),1);ids.splice(ids.indexOf(FAVT)+1,0,'fire')}   // 2026-12-01：🔥 主力訊號接在 ⭐ 自選股後面")
# 5. 主題頁說明
R("  else if(t.auto)$('tSum').innerHTML=`<span class=\"asof\">🔄 名單日",
  "  else if(t.fire)$('tSum').innerHTML=`<span class=\"asof\">🔥 訊號日 ${MO.asof.slice(4,6)}/${MO.asof.slice(6)}・範圍 主題＋自選 ${FIREPOOL} 檔・盤後更新</span><br>${ids.length?'':'<b style=\"font-size:15px\">今天沒有命中</b><br>'}🔥＝${t.desc}。是「有資金在推」的訊號，不是買進訊號，要搭配估值位階看。股名下方＝所屬主題。連續天數、掉出名單、過去統計：首頁「🔥 主力訊號」列展開。<br>`+(ids.length?$('tSum').innerHTML:'')\n  else if(t.auto)$('tSum').innerHTML=`<span class=\"asof\">🔄 名單日")
R("    const meta=`<span class=\"dtip\"","    const meta=t.fire&&!n?'<span style=\"color:var(--muted)\">今天沒有命中</span>':`<span class=\"dtip\"")
s=re.sub(r'v1201[a-z]</span>','v1201f</span>',s)
out='index.html' if sys.argv[1:]==['prod'] else 'beta_fire.html'
open(out,'w',encoding='utf-8').write(s);print('→',out)
