#!/usr/bin/env python3
"""2026-12-05 新增產業主題：qc「⚛️ 量子電腦」7 檔，排在 ipc 工業電腦後（世杰指定：系統端後面）。
名單依據＝經濟部 2026/4/27「量子產業技術推動辦公室」點名廠商＋各家公開布局；題材追蹤主題，允許跟其他主題重複放
（鴻海／廣達／仁寶在 server、金寶在 robot、台燿在 ccl…）。千附精密、永光是新面孔（市值都過 100 億）。
美股對應 IBM、IONQ、RGTI、QBTS＋族群 ETF QTUM（etf 欄位 → 掃描頁排第一張 📦）。
用法：python3 patch_qc.py → data/themes_beta.json＋beta_qc.html＋beta_scan_qc.html（唯讀預覽）；python3 patch_qc.py prod → data/themes.json
"""
import sys,json,re
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
S=json.load(open('data/summary.json',encoding='utf-8'));cap=lambda c:S['d'][c][0]*S['sh'][c]
w=lambda t:sum(1 if ord(c)>255 else .55 for c in t)
L=[['2317','系統｜離子阱自研'],['2382','系統｜入股RGTI'],['2324','系統｜量子模擬'],['2312','系統｜入股SEEQC'],
   ['6274','材料｜經部點名'],['6829','設備｜真空低溫腔'],['1711','材料｜經部點名']]
O={'id':'qc','name':'⚛️ 量子電腦','us':['IBM','IONQ','RGTI','QBTS','QTUM'],'etf':['usQTUM'],
   'ov':[['usIBM','超導量子龍頭'],['usIONQ','離子阱・純量子'],['usRGTI','超導・廣達入股'],['usQBTS','量子退火'],['usQTUM','量子運算 ETF・族群總表']]}
raw=open('data/themes.json',encoding='utf-8').read();d=json.loads(raw);lines=raw.split('\n')
assert not any('"id": "qc"' in l for l in lines)
bad=[r for r in L if w(r[1])>8.6];assert not bad,bad
L.sort(key=lambda r:-cap(r[0]))
o=dict(O);o['stocks']=L
k=[n for n,l in enumerate(lines) if l.lstrip().startswith('{"id": "ipc"')][0]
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
rep('<span style="opacity:.5">%s</span>'%v,'<span style="opacity:.5">%s 量子電腦預覽</span>'%v)
s=s.replace('<title>','<title>[beta] ',1)
open('beta_qc.html','w',encoding='utf-8').write(s);print('ok',v)
# 掃描頁 beta：只換主題檔（手機上的主題排序設定照用，新主題沒排過會在最後；直接開 #qc）
s=open('scan.html',encoding='utf-8').read()
rep("fetch('data/themes.json?t='+Date.now()).then(r=>r.json())","fetch('data/themes_beta.json?t='+Date.now()).then(r=>r.json())")
s=s.replace('<title>','<title>[beta] ',1)
open('beta_scan_qc.html','w',encoding='utf-8').write(s);print('scan ok')
