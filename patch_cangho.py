#!/usr/bin/env python3
"""2026-12-02 ☀️ 太空太陽能加倉和 6538（太陽能網版耗材；市值約 85 億未達 100 億，世杰指定例外），排在元晶後、茂迪前。
用法：python3 patch_cangho.py → data/themes_beta.json＋beta.html（唯讀預覽）；python3 patch_cangho.py prod → data/themes.json
"""
import sys,json,re
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
p='data/themes.json';raw=open(p,encoding='utf-8').read()
old='["6443", "電池｜SpaceX實績"], '
assert raw.count(old)==1 and '"6538"' not in raw
out=raw.replace(old,old+'["6538", "耗材｜網版"], ')
d=json.loads(out);print([x for x in d['themes'] if x['id']=='solar'][0]['stocks'])
if prod:
    open(p,'w',encoding='utf-8').write(out);print('prod ok');sys.exit()
open('data/themes_beta.json','w',encoding='utf-8').write(out)
s=open('index.html',encoding='utf-8').read()
def rep(old,new):
    global s
    assert s.count(old)==1,(s.count(old),old[:60]);s=s.replace(old,new)
rep("fetch('data/themes.json?t='+Date.now());if(r.ok)BASE=","fetch('data/themes_beta.json?t='+Date.now());if(r.ok)BASE=")
rep("function cfgSave(c){store.set('themeCfg',c);applyCfg()}","function cfgSave(c){applyCfg()}   // beta 預覽：不存檔")
s=s.replace("localStorage.removeItem('themeCfg')","0").replace("store.set('themeCfg',","(()=>{})('themeCfg',")
v=re.search(r'<span style="opacity:.5">(v\d+[a-z])</span>',s).group(1)
rep('<span style="opacity:.5">%s</span>'%v,'<span style="opacity:.5">%s β倉和</span>'%v)
s=s.replace('<title>','<title>[beta] ',1)
open('beta.html','w',encoding='utf-8').write(s);print('ok')
