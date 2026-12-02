#!/usr/bin/env python3
"""2026-12-02 新增產業主題：solar「☀️ 太空太陽能」3 檔（聯合再生、元晶、茂迪），排在 power 電力後；元晶從 leo 移過來。
茂迪市值約 71 億未達 100 億，世杰指定例外。美股對應 FSLR、ENPH（美股站會依 themes.json 自動追蹤）。
用法：python3 patch_solar.py → data/themes_beta.json＋beta.html（唯讀預覽，主題順序看預設）；python3 patch_solar.py prod → data/themes.json
"""
import sys,json,re
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
S=json.load(open('data/summary.json',encoding='utf-8'));cap=lambda c:S['d'][c][0]*S['sh'][c]
w=lambda t:sum(1 if ord(c)>255 else .55 for c in t)
L=[['3576','電池｜鈣鈦礦'],['6443','電池｜SpaceX實績'],['6244','電池｜鈣鈦礦疊層']]
O={'id':'solar','name':'☀️ 太空太陽能','us':['FSLR','ENPH'],
   'ov':[['usFSLR','美國太陽能模組龍頭'],['usENPH','微型逆變器']]}
raw=open('data/themes.json',encoding='utf-8').read();d=json.loads(raw);lines=raw.split('\n')
assert not any('"id": "solar"' in l for l in lines)
used={c for t in d['themes'] if t['id'] not in {'fpg','hh','umc','asus','wal','leo'} for c,_ in t['stocks']}
bad=[r for r in L if w(r[1])>8.6 or r[0] in used];assert not bad,bad
L.sort(key=lambda r:-cap(r[0]))
# leo 移出元晶
k=[n for n,l in enumerate(lines) if l.lstrip().startswith('{"id": "leo"')][0]
old=' ["6443", "電源｜太陽能電池"],';assert lines[k].count(old)==1;lines[k]=lines[k].replace(old,'')
o=dict(O);o['stocks']=L
k=[n for n,l in enumerate(lines) if l.lstrip().startswith('{"id": "power"')][0]
lines[k+1:k+1]=['    '+json.dumps(o,ensure_ascii=False)+',']
out='\n'.join(lines);d=json.loads(out)
print([x['id'] for x in d['themes']]);print([(r[0],round(cap(r[0])/1e8)) for r in L])
print('leo',[c for c,_ in [x for x in d['themes'] if x['id']=='leo'][0]['stocks']])
if prod:
    open('data/themes.json','w',encoding='utf-8').write(out);print('prod ok');sys.exit()
open('data/themes_beta.json','w',encoding='utf-8').write(out)
s=open('index.html',encoding='utf-8').read()
def rep(old,new):
    global s
    assert s.count(old)==1,(s.count(old),old[:60]);s=s.replace(old,new)
rep("fetch('data/themes.json?t='+Date.now());if(r.ok)BASE=","fetch('data/themes_beta.json?t='+Date.now());if(r.ok)BASE=")
rep("const cfgGet=()=>{const c=store.get('themeCfg')||{};return {order:c.order||[],hidden:c.hidden||[],themes:c.themes||{}}};",
    "const cfgGet=()=>({order:[],hidden:[],themes:{}});   // beta 預覽：只看預設")
rep("function cfgSave(c){store.set('themeCfg',c);applyCfg()}","function cfgSave(c){applyCfg()}   // beta 預覽：不存檔")
s=s.replace("localStorage.removeItem('themeCfg')","0").replace("store.set('themeCfg',","(()=>{})('themeCfg',")
v=re.search(r'<span style="opacity:.5">(v\d+[a-z])</span>',s).group(1)
rep('<span style="opacity:.5">%s</span>'%v,'<span style="opacity:.5">%s 太空太陽能預覽</span>'%v)
s=s.replace('<title>','<title>[beta] ',1)
open('beta.html','w',encoding='utf-8').write(s);print('ok')
