#!/usr/bin/env python3
"""由新北版 build_ntp.js 產生竹竹苗版 build_hsz.js(2026-12-16)。用法：python3 mk_build_hsz.py <build_ntp.js> <grid.json> <輸出 build_hsz.js>
grid.json：新竹市各地段在東區、北區、香山區的取樣點數 {地段:{東區:n,北區:n,香山區:n}}(由 mk_grid_hsz.js 從取樣結果算出)，會直接寫進 build_hsz.js。
只在要重建 build_hsz.js 時才需要跑；平常每季更新直接用 build_hsz.js。"""
import json, re, sys
s = open(sys.argv[1], encoding='utf-8').read()
grid = json.load(open(sys.argv[2], encoding='utf-8'))
def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (a[:70], c, n)
    s = s.replace(a, b)
rep(s[:s.index('"use strict";')], '''/* 竹竹苗(新竹市、新竹縣、苗栗縣)實價登錄行情板 資料建置腳本。由 mk_build_hsz.py 從新北版 build_ntp.js(2026-12-16)產生：解析規則、特殊交易關鍵字、data.js 格式都相同；
   差別：三個縣市(官方代碼 O 新竹市、J 新竹縣、K 苗栗縣)；新竹市的官方資料沒有分區，依每筆成交的土地地段判定東區、北區、香山區(做法和嘉義・雲林板的嘉義市相同，
   GRID 是國土測繪中心取樣得到的「地段 → 各區取樣點數」)，判不出來的列「未分區」；發布前檢查門檻；輸出檔數(NPART)。
   用法：node build_hsz.js <main.json> <land.json> <輸出 data.js>
   輸出固定拆成 NPART 個檔：data.js(字典＋第一段)、data2.js、data3.js…(放在同一個資料夾)。全部都要發布。 */
''')
rep('var NPART=5;', 'var NPART=3;')
rep(".replace(/[臺台]北縣/g,'新北市')", '')
rep("var C={F:'新北市'},CNAMES=['新北市']", "var C={O:'新竹市',J:'新竹縣',K:'苗栗縣'},CNAMES=['新竹市','新竹縣','苗栗縣']")
rep("_([F])_lvr_land_([AB])", "_([OJK])_lvr_land_([AB])")
rep("rows.forEach(function(r){if(!r.d)r.d='未分區';}); // 官方資料少數幾筆沒有行政區", "rows.forEach(function(r){if(!r.d)r.d='未分區';}); // 官方資料少數幾筆沒有鄉鎮市區")
# 新竹市分區：接在 idSec 建好之後
a = "rows.forEach(function(r){var a=idSec[r.id];if(!a||!a.length)return;var c={},b=null;a.forEach(function(s){c[s]=(c[s]||0)+1;if(b===null||c[s]>c[b])b=s;});r.sn=b;});\nidSec=null;"
rep(a, '''/* 新竹市分區：每筆成交的土地地段 → 東區／北區／香山區。少數票 ≥ 25% 的地段視為跨區不直接判定；對照表沒有的小段用同一大段其他小段推定；
   地段判不出來時，同一條路已判定的成交 ≥ 5 筆且九成以上同區就用路名推定；否則列「未分區」。 */
var GRID=''' + json.dumps(grid, ensure_ascii=False, separators=(',', ':')) + ''';
var CITY='新竹市',DN=['東區','北區','香山區'];
var sd={};Object.keys(GRID).forEach(function(s){var e=GRID[s],tot=0,best=null;DN.forEach(function(d){var v=e[d]||0;tot+=v;if(best===null||v>(e[best]||0))best=d;});if(!tot)return;sd[s]=(tot-(e[best]||0))/tot>=0.25?null:best;});
var parent=function(s){return s.slice(0,s.indexOf('段')+1);};
function secDist(s){s=s.replace(/臺/g,'台');if(s in sd)return sd[s];var set={};Object.keys(sd).forEach(function(x){if(parent(x)===parent(s)&&sd[x])set[sd[x]]=1;});var ks=Object.keys(set);return ks.length===1?ks[0]:undefined;}
var road=function(a){var m=/^(?:新竹市){1,2}(.+?(?:路|街|大道)(?:[一二三四五六七八九十]段)?)/.exec(a);return m?m[1]:'';};
var city=rows.filter(function(r){return r.c===CITY;}),st={sec:0,road:0,none:0},rd={};
city.forEach(function(r){var v={};(idSec[r.id]||[]).forEach(function(s){var d=secDist(s);if(d)v[d]=(v[d]||0)+1;});var e=Object.keys(v).sort(function(a,b){return v[b]-v[a];});r._d=e.length?e[0]:null;});
city.forEach(function(r){if(r._d){var k=road(r.addr);if(k){rd[k]=rd[k]||{};rd[k][r._d]=(rd[k][r._d]||0)+1;}}});
city.forEach(function(r){if(r._d){r.d=r._d;st.sec++;}else{var k=road(r.addr),e=k&&rd[k],tot=0,best=null;if(e)DN.forEach(function(d){var v=e[d]||0;tot+=v;if(best===null||v>(e[best]||0))best=d;});
  if(e&&tot>=5&&e[best]/tot>=0.9){r.d=best;st.road++;}else{r.d='未分區';st.none++;}}delete r._d;});
''' + a)
rep("var LIM={'新北市':{min:9000,lastMin:9000,med:[25,90],recentMin:18000}},TOTAL=[250000,800000];", "var LIM=__LIM__,TOTAL=__TOTAL__;")
rep("districts:Object.keys(dists).length,", "districts:Object.keys(dists).length,cityUnassignedPct:+(st.none/Math.max(1,city.length)*100).toFixed(2),cityBy:st,")
rep("var dists={};rows.forEach(function(r){dists[r.d]=(dists[r.d]||0)+1;});", "var dists={};rows.forEach(function(r){var k=r.c+r.d;dists[k]=(dists[k]||0)+1;});")
rep("if(summary.districts<29||summary.districts>30)problems.push('行政區數 '+summary.districts+' 不合理（新北市應為 29 區）');",
    "if(summary.districts<34||summary.districts>38)problems.push('鄉鎮市區數 '+summary.districts+' 不合理(新竹市 3 區＋新竹縣 13＋苗栗縣 18＝34，另有各縣市的未分區)');\nif(summary.cityUnassignedPct>5)problems.push('新竹市未分區比例 '+summary.cityUnassignedPct+'% 超過 5%');")
assert s.count('新北') == 1, [l[:120] for l in s.split('\n') if '新北' in l]
open(sys.argv[3], 'w', encoding='utf-8').write(s)
print('ok', len(s), 'grid', len(grid))
