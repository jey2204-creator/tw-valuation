#!/usr/bin/env python3
"""2026-12-04 手動季資料層 us/data/manual_q.json：SEC companyfacts 還沒有季財報（data/all/{T}.json 的 q 為空，例如剛 IPO 只有 S-1 的 ANT）時，
個股頁／主題頁／搜尋提示改用手動填的季資料；SEC 一有正式值（q 非空）就自動不用。
用法：python3 patch_manq.py → us/index_test_manq.html；python3 patch_manq.py prod → 改 us/index.html
"""
import sys
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
s=open('us/index.html',encoding='utf-8').read()
def rep(old,new):
    global s
    assert s.count(old)==1,old[:60]
    s=s.replace(old,new)
rep("async function loadAny(id){\n",
"// 手動季資料層（data/manual_q.json）：SEC 還沒有季財報（q 為空，例如剛 IPO 只有 S-1）→ 先用手動填的季資料；SEC 一有正式值就不再用\n"
"const MANQ_P=fetch('data/manual_q.json?t='+Math.floor(Date.now()/6e5)).then(r=>r.ok?r.json():null).catch(()=>null);\n"
"async function manQ(fin){if(fin&&fin.q&&!fin.q.length){const m=(await MANQ_P||{})[fin.id];if(m&&m.q&&m.q.length){fin.q=m.q;fin.eq=m.eq||fin.eq||[];fin.note=[...(m.note||[])];fin.freq='Q'}}return fin}\n"
"async function loadAny(id){\n")
rep("const [fin,px]=await Promise.all([a.json(),fmPrice(id)]);","const [fin,px]=await Promise.all([a.json().then(manQ),fmPrice(id)]);")
rep("if(r.ok)ST[id]=statOf(await r.json(),{})}catch(e){}}))}","if(r.ok)ST[id]=statOf(await manQ(await r.json()),{})}catch(e){}}))}")
rep("  ALLM=Object.fromEntries(ALL.map(s=>[s.id,s]));\n",
"  try{const m=await MANQ_P;if(m)ALL.forEach(s=>{const x=m[s.id];if(!s.n&&x&&x.q&&x.q.length){s.n=x.q.length;s.freq='Q';s.lq=x.q[x.q.length-1][0]}})}catch(e){}   // 手動季資料：補季數，搜尋提示才不會寫「抓不到營收科目」\n"
"  ALLM=Object.fromEntries(ALL.map(s=>[s.id,s]));\n")
if prod:
    open('us/index.html','w',encoding='utf-8').write(s);print('prod ok');sys.exit()
s=s.replace('<title>','<title>[測試] ',1)
open('us/index_test_manq.html','w',encoding='utf-8').write(s);print('test ok')
