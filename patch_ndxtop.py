#!/usr/bin/env python3
"""2026-11-30 那斯達克 100、費半移到內建主題最前面（那斯達克 100 → 費半 → 低軌衛星）；自訂主題照舊排最上，雲端資本支出照舊在最後。
用法：python3 patch_ndxtop.py → us/index_test_ndx.html（us/index_test.html 留給待驗收的 DELL）；python3 patch_ndxtop.py prod → 改 us/index.html
"""
import sys
prod=len(sys.argv)>1 and sys.argv[1]=='prod'
s=open('us/index.html',encoding='utf-8').read()
old="  g.push(...ixTheme(NDX,'ndx','📈 那斯達克 100',{uso:true}));\n"
assert s.count(old)==1
s=s.replace(old,"")
sox="  const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.push({id:'sox',name:'🏛️ 費城半導體',stocks:sw.map(u=>[u,ROLE[u]||'']),tw:[],dem:false,idx:true,uso:true});\n"
assert s.count(sox)==1
s=s.replace(sox,"")
old2="  // 每檔的「本籍」主題＝第一個有它的產業主題"
assert s.count(old2)==1
s=s.replace(old2,"  { const sw=Object.keys(SOX.w).sort((a,b)=>SOX.w[b]-SOX.w[a]);if(sw.length)g.unshift({id:'sox',name:'🏛️ 費城半導體',stocks:sw.map(u=>[u,ROLE[u]||'']),tw:[],dem:false,idx:true,uso:true}); }\n"
  "  g.unshift(...ixTheme(NDX,'ndx','📈 那斯達克 100',{uso:true}));   // 指數主題排在台股同步主題最前面：那斯達克 100 → 費半 → 低軌衛星…\n"+old2)
if prod:
    open('us/index.html','w',encoding='utf-8').write(s);print('prod ok');sys.exit()
s=s.replace('<title>','<title>[測試] ',1)
open('us/index_test_ndx.html','w',encoding='utf-8').write(s);print('test ok')
