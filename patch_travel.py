#!/usr/bin/env python3
"""2027-01-02 新增產業主題：travel「✈️ 旅行社」6 檔，排在 food 餐飲後、集團主題前。
起因：世杰 1/2 14:17 說「我想看旅行社」→ 14:29 選「做 ①」（新主題、6 檔全放）＋「餐飲先一起搬正式版」。
只放有股價的純旅行社（飯店、航空不放）；雄獅約 123 億，其餘 5 檔市值 <100 億，屬門檻例外（同主題對照用）。
沒放：旅天下 6961（summary.json 沒有股價）、易遊網 2717（不在 list.json）。
美股對應 BKNG、EXPE、ABNB、TCOM；日股 HIS 9603；沒有合適的純旅行社 ETF，不加 etf 欄位。
用法：python3 patch_travel.py → data/themes_beta.json＋beta_travel.html＋beta_scan_travel.html（唯讀預覽）；python3 patch_travel.py prod → data/themes.json
"""
import sys,json,re
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
S=json.load(open('data/summary.json',encoding='utf-8'));cap=lambda c:S['d'][c][0]*S['sh'][c]
w=lambda t:sum(1 if ord(c)>255 else .55 for c in t)
L=[['2731','綜合｜旅行社龍頭'],['5706','團體｜老牌旅行社'],['2745','綜合｜高雄起家'],['2743','團體｜東北亞為主'],
   ['2719','線上｜燦星旅遊網'],['2734','線上｜團體旅遊']]
O={'id':'travel','name':'✈️ 旅行社','us':['BKNG','EXPE','ABNB','TCOM'],'jp':[['9603','HIS']],
   'ov':[['usBKNG','全球線上旅遊龍頭'],['usEXPE','美國線上旅遊第二大'],['usABNB','民宿平台龍頭'],['usTCOM','攜程｜中國線上旅遊龍頭'],
         ['jp9603','日本旅行社大廠']]}
raw=open('data/themes.json',encoding='utf-8').read();d=json.loads(raw);lines=raw.split('\n')
assert not any('"id": "travel"' in l for l in lines)
bad=[r for r in L if w(r[1])>8.6];assert not bad,bad
assert all(len(x[1])<=14 for x in O['ov'])
L.sort(key=lambda r:-cap(r[0]))
o=dict(O);o['stocks']=L
k=[n for n,l in enumerate(lines) if l.lstrip().startswith('{"id": "food"')][0]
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
rep('<span style="opacity:.5">%s</span>'%v,'<span style="opacity:.5">%s 旅行社主題預覽</span>'%v)
s=s.replace('<title>','<title>[beta] ',1)
open('beta_travel.html','w',encoding='utf-8').write(s);print('ok',v)
s=open('scan.html',encoding='utf-8').read()
rep("fetch('data/themes.json?t='+Date.now()).then(r=>r.json())","fetch('data/themes_beta.json?t='+Date.now()).then(r=>r.json())")
s=s.replace('<title>','<title>[beta] ',1)
open('beta_scan_travel.html','w',encoding='utf-8').write(s);print('scan ok')
