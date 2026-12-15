#!/usr/bin/env python3
"""2026-12-15 新增產業主題：food「🍲 餐飲」12 檔，排在 realty 營建/房地產後、集團主題前。
起因：世杰 12/12 問築間 7723 怎麼看 → 選「② 新增餐飲主題」（讓築間跟賺錢的同業對照）。
只放連鎖餐飲（飯店、旅行社、休閒娛樂不放）；多數市值 <100 億，屬門檻例外（同主題對照用）。
美股對應 MCD、YUM、SBUX、CMG；日股 Zensho 7550、Skylark 3197；沒有合適的純餐飲 ETF，不加 etf 欄位。
用法：python3 patch_food.py → data/themes_beta.json＋beta_food.html＋beta_scan_food.html（唯讀預覽）；python3 patch_food.py prod → data/themes.json
"""
import sys,json,re
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
S=json.load(open('data/summary.json',encoding='utf-8'));cap=lambda c:S['d'][c][0]*S['sh'][c]
w=lambda t:sum(1 if ord(c)>255 else .55 for c in t)
L=[['2727','多品牌｜餐飲龍頭'],['2753','平價｜鍋貼・加盟'],['2723','烘焙｜85度C'],['1268','高價｜漢來海港'],
   ['2729','中價｜泰式・中式'],['2752','中價｜韓式豆腐鍋'],['2755','早餐｜麥味登加盟'],['2732','茶飲｜日出茶太'],
   ['1259','速食｜摩斯漢堡'],['7757','餐酒｜精釀啤酒'],['7705','平價｜三商巧福'],['7723','鍋物｜燒肉・虧損']]
O={'id':'food','name':'🍲 餐飲','us':['MCD','YUM','SBUX','CMG'],'jp':[['7550','善商控股'],['3197','雲雀控股']],
   'ov':[['usMCD','全球速食龍頭'],['usYUM','肯德基・必勝客'],['usSBUX','全球咖啡連鎖龍頭'],['usCMG','快速休閒餐飲龍頭'],
         ['jp7550','日本最大餐飲集團'],['jp3197','日本家庭餐廳龍頭']]}
raw=open('data/themes.json',encoding='utf-8').read();d=json.loads(raw);lines=raw.split('\n')
assert not any('"id": "food"' in l for l in lines)
bad=[r for r in L if w(r[1])>8.6];assert not bad,bad
assert all(len(x[1])<=14 for x in O['ov'])
L.sort(key=lambda r:-cap(r[0]))
o=dict(O);o['stocks']=L
k=[n for n,l in enumerate(lines) if l.lstrip().startswith('{"id": "realty"')][0]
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
rep('<span style="opacity:.5">%s</span>'%v,'<span style="opacity:.5">%s 餐飲主題預覽</span>'%v)
s=s.replace('<title>','<title>[beta] ',1)
open('beta_food.html','w',encoding='utf-8').write(s);print('ok',v)
s=open('scan.html',encoding='utf-8').read()
rep("fetch('data/themes.json?t='+Date.now()).then(r=>r.json())","fetch('data/themes_beta.json?t='+Date.now()).then(r=>r.json())")
s=s.replace('<title>','<title>[beta] ',1)
open('beta_scan_food.html','w',encoding='utf-8').write(s);print('scan ok')
