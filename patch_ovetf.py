#!/usr/bin/env python3
"""2026-12-03 掃描頁：9 個產業主題的 🌏 海外龍頭各加一張美股 ETF（接續 patch_ovdram.py 的 DRAM）

用法：python3 patch_ovetf.py        → 讀 scan.html，輸出 beta_scan_ovetf.html（只在 beta 頁把 ETF 塞進主題，正式版不變）
      python3 patch_ovetf.py prod   → 改 data/themes.json（各主題的 us、ov）＋ scan.html 頁尾版號；beta 頁改轉址

起因：世杰 12/3 13:28 說其它產業主題也想看 ETF；14:21 選「照 ① 出 beta」（只做對得上的 9 個主題；半導體類的 SMH／SOXX 沒選）。
12/3 19:13 世杰問 ETF 可否放左上角；19:15 選「照 ① 出 beta」→ ETF 固定排第一張、名稱前標 📦，👑 留給真正的龍頭（v2）。
  themes.json 主題多一個 etf 欄位＝ETF 的鍵（["usDRAM"]）；掃描頁把 etf 排最前、不列入龍頭排名。記憶體的 DRAM（已在正式版）一起改。
舊排序說明（ov 裡 ETF 仍寫在最後，掃描頁不看它的位置）：主題的 ov 若沒列完所有對應股，先把沒列到的照原順序補進 ov（理由留空 → 放大卡不顯示排序那行），ETF 才會真的排最後。
資料：fetch_ovs.py 的 EXTRA 先把 9 檔抓進 data/ovs.json。
"""
import json
import sys

PROD = len(sys.argv) > 1 and sys.argv[1] == 'prod'
OLDV, VER = 'v1203b', 'v1203c'
MAP = {  # 主題 id: (ETF 代號, 理由 ≤14 字)
    'leo': ('UFO', '太空產業 ETF・族群總表'),
    'robot': ('BOTZ', '機器人 ETF・族群總表'),
    'defense': ('ITA', '美國軍工 ETF・族群總表'),
    'solar': ('TAN', '太陽能 ETF・偏地面型'),
    'power': ('GRID', '電網設備 ETF・族群總表'),
    'fhc': ('XLF', '美國金融 ETF・族群總表'),
    'bank': ('KBE', '美國銀行 ETF・族群總表'),
    'realty': ('ITB', '美國建商 ETF・族群總表'),
    'itsvc': ('IGV', '北美軟體 ETF・族群總表'),
}
HAVE = {'mem': 'DRAM'}   # 已在正式版 themes.json 的 ETF：只補 etf 欄位
D = lambda x: json.dumps(x, ensure_ascii=False)

s = open('scan.html', encoding='utf-8').read()
assert s.count(OLDV) == 1, '版號不是 %s，先確認 scan.html 有沒有被別的修改動過' % OLDV
s = s.replace(OLDV, VER)

def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:80])
    s = s.replace(old, new)


assert 'OVE=' not in s, '已套用過'
# 1) ovIds：etf 欄位的鍵排最前、不列入龍頭排名（👑 仍是第一個非 ETF）
rep("OVN={};const o=t.ov||b.ov||[];o.forEach((x,i)=>{if(!OVN[x[0]])OVN[x[0]]=[i,x[1]||'']});",
    "OVE=new Set(t.etf||b.etf||[]);OVN={};const o=t.ov||b.ov||[];let oi=0;o.forEach(x=>{if(!OVN[x[0]])OVN[x[0]]=[OVE.has(x[0])?-1:oi++,x[1]||'']});/* 2026-12-03：📦 族群 ETF 固定排第一張 */")
rep("return o.length?L.map((x,i)=>[x,i]).sort((p,q)=>((OVN[p[0][0]]||[1e3+p[1]])[0])-((OVN[q[0][0]]||[1e3+q[1]])[0])).map(p=>p[0]):L}",
    "return o.length||OVE.size?L.map((x,i)=>[x,i]).sort((p,q)=>(OVE.has(p[0][0])?-1:(OVN[p[0][0]]||[1e3+p[1]])[0])-(OVE.has(q[0][0])?-1:(OVN[q[0][0]]||[1e3+q[1]])[0])).map(p=>p[0]):L}")
rep("OVB=null,OVF='a',OVN={};", "OVB=null,OVF='a',OVN={},OVE=new Set();")
rep("return {ov:1,rk:(OVN[k]||[])[0],", "return {ov:1,etf:OVE.has(k),rk:(OVN[k]||[])[0],")
# 2) 小卡：📦
rep("""<div class="km-h"${r.nt?` title="龍頭排序第 ${r.rk+1}・${esc(r.nt)}"`:''}>${r.rk===0?'<span class="rk" title="這個主題的全球龍頭">👑</span>':''}""",
    """<div class="km-h"${r.nt?` title="${r.etf?'族群 ETF':'龍頭排序第 '+(r.rk+1)}・${esc(r.nt)}"`:''}>${r.etf?'<span class="rk" title="這個主題的族群 ETF (不是個股)">📦</span>':r.rk===0?'<span class="rk" title="這個主題的全球龍頭">👑</span>':''}""")
# 3) 放大卡
rep("""${r.ov?(r.nt?`<span>${r.rk===0?'👑 ':'🌏 '}龍頭排序第 <b>${r.rk+1}</b>・${esc(r.nt)}</span>`:''):""",
    """${r.ov?(r.etf?`<span>📦 <b>族群 ETF</b>${r.nt?'・'+esc(r.nt):''}</span>`:r.nt?`<span>${r.rk===0?'👑 ':'🌏 '}龍頭排序第 <b>${r.rk+1}</b>・${esc(r.nt)}</span>`:''):""")
# 4) 頁尾說明
rep("是主觀判斷、不是市值，點小卡放大可看每檔的理由)", "是主觀判斷、不是市值，點小卡放大可看每檔的理由；<b>📦＝族群 ETF</b>，固定排第一張、不列入排名)")

raw = open('data/themes.json', encoding='utf-8').read()
J = json.loads(raw)
lines = raw.split('\n')
NEW = {}
for tid, (etf, note) in MAP.items():
    assert len(note) <= 14, note
    t = next(x for x in J['themes'] if x['id'] == tid)
    assert etf not in (t.get('us') or []), '已套用過 ' + tid
    old_us, old_ov = D(t['us']), D(t['ov'])
    keys = ['us' + c for c in t['us']] + [m + c for m in ('jp', 'kr', 'cn') for c, _ in t.get(m) or []]
    have = {k for k, _ in t['ov']}
    assert have <= set(keys), (tid, have - set(keys))
    t['ov'] = t['ov'] + [[k, ''] for k in keys if k not in have] + [['us' + etf, note]]
    t['us'] = t['us'] + [etf]
    t['etf'] = ['us' + etf]
    NEW[tid] = {'us': t['us'], 'ov': t['ov'], 'etf': t['etf']}
    i = [n for n, l in enumerate(lines) if '"id": "%s"' % tid in l]
    assert len(i) == 1, (tid, i)
    for old, new in ((old_us, D(t['us'])), (old_ov, D(t['ov']))):
        assert lines[i[0]].count(old) == 1, (tid, old[:50])
        lines[i[0]] = lines[i[0]].replace(old, new + (', "etf": ' + D(t['etf']) if old == old_us else ''))
for tid, etf in HAVE.items():
    t = next(x for x in J['themes'] if x['id'] == tid)
    assert etf in t['us'] and 'etf' not in t, tid
    t['etf'] = ['us' + etf]
    NEW[tid] = {'etf': t['etf']}
    i = [n for n, l in enumerate(lines) if '"id": "%s"' % tid in l]
    assert len(i) == 1 and lines[i[0]].count(D(t['us'])) == 1
    lines[i[0]] = lines[i[0]].replace(D(t['us']), D(t['us']) + ', "etf": ' + D(t['etf']))
raw2 = '\n'.join(lines)
assert json.loads(raw2) == J

if PROD:
    open('data/themes.json', 'w', encoding='utf-8').write(raw2)
    open('scan.html', 'w', encoding='utf-8').write(s)
    open('beta_scan_ovetf.html', 'w', encoding='utf-8').write(
        '<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=scan.html"><script>location.replace(\'scan.html\'+location.hash)</script>\n')
else:
    old = "OVB=Object.fromEntries((T.themes||[]).map(t=>[t.id,t]));"
    assert s.count(old) == 1
    s = s.replace(old, "{const X=%s;(T.themes||[]).forEach(t=>{if(X[t.id])Object.assign(t,X[t.id])})}/* beta：9 個主題加美股 ETF */" % json.dumps(NEW, ensure_ascii=False, separators=(',', ':')) + old)
    open('beta_scan_ovetf.html', 'w', encoding='utf-8').write(s)
print('ok', 'prod' if PROD else 'beta')
for k, v in NEW.items():
    print(k, v['etf'])
