#!/usr/bin/env python3
"""2026-12-02 新增產業主題：sofc「♨️ 燃料電池」3 檔（高力、康舒、宏致；Bloom Energy 供應鏈），排在 power 電力後。
三檔都已在其他主題（散熱／電源／連接器），這個主題是「重複放」的題材追蹤主題。美股對應 BE（power 已有，美股站已追蹤）。
用法：python3 patch_sofc.py → data/themes_beta.json＋beta_sofc.html（唯讀預覽，主題順序看預設）；python3 patch_sofc.py prod → data/themes.json
"""
import sys,json,re
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
S=json.load(open('data/summary.json',encoding='utf-8'));cap=lambda c:S['d'][c][0]*S['sh'][c]
w=lambda t:sum(1 if ord(c)>255 else .55 for c in t)
L=[['8996','熱箱｜熱交換器'],['6282','電源｜逆變器PCS'],['3605','連接｜高壓線束']]
O={'id':'sofc','name':'♨️ 燃料電池','us':['BE'],'ov':[['usBE','SOFC 燃料電池龍頭']]}
raw=open('data/themes.json',encoding='utf-8').read();d=json.loads(raw);lines=raw.split('\n')
assert not any('"id": "sofc"' in l for l in lines)
bad=[r for r in L if w(r[1])>8.6];assert not bad,bad
L.sort(key=lambda r:-cap(r[0]))
o=dict(O);o['stocks']=L
k=[n for n,l in enumerate(lines) if l.lstrip().startswith('{"id": "power"')][0]
lines[k+1:k+1]=['    '+json.dumps(o,ensure_ascii=False)+',']
out='\n'.join(lines);d=json.loads(out)
print([x['id'] for x in d['themes']]);print([(r[0],S['d'][r[0]][0],round(cap(r[0])/1e8)) for r in L])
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
rep('<span style="opacity:.5">%s</span>'%v,'<span style="opacity:.5">%s 燃料電池預覽</span>'%v)
s=s.replace('<title>','<title>[beta] ',1)
open('beta_sofc.html','w',encoding='utf-8').write(s);print('ok',v)
