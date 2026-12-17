#!/usr/bin/env python3
# 其他 11 個台灣板的抓檔腳本:預售保留 110S4 起的舊季(2026-12-17)。在 tw-valuation 根目錄執行。
import re, sys
HELP = '''# 2026-12-17 預售不再丟舊季：最近 N 季以前、PRE_FROM(110S4)以後的季別只多抓預售 B 主檔與 B 的土地明細，
# 一起放進 main.json／land.json。summary 的 main／land(／sec)仍然只算最近 N 季，多抓的記在 summary.pre。
PRE_FROM = (110, 4)
PRE_FILES = [f for f in FILES if "_lvr_land_B" in f]


def pre_list(first):
    y, q = PRE_FROM
    fy, fq = (int(x) for x in first.split("S"))
    out = []
    while (y, q) < (fy, fq):
        out.append(f"{y}S{q}")
        q += 1
        if q == 5:
            y, q = y + 1, 1
    return out


def pre_count(d, pre):
    return sum(1 for k in d if k.split("_")[0] in pre)


def main():
'''
def patch(path, kind):
    s = open(path, encoding="utf-8").read()
    if "PRE_FROM" in s:
        print("skip", path); return
    def rep(a, b):
        nonlocal s
        assert s.count(a) == 1, (path, s.count(a), a[:60])
        s = s.replace(a, b)
    rep("def main():\n", HELP)
    rep("    for s in seasons:\n        for f in FILES:\n",
        "    pre_seasons = pre_list(seasons[0])\n    for s, flist in [(x, PRE_FILES) for x in pre_seasons] + [(x, FILES) for x in seasons]:\n        for f in flist:\n")
    if kind == "single":
        rep('    summary = {"latest"', '    np_ = len(pre_seasons)\n    pm, pl = pre_count(main_d, pre_seasons), pre_count(land_d, pre_seasons)\n    summary = {"latest"')
        rep('"main": len(main_d), "land": len(land_d),', '"main": len(main_d) - pm, "land": len(land_d) - pl,\n               "pre": {"from": pre_seasons[0] if pre_seasons else None, "seasons": np_, "main": pm, "land": pl},')
        rep("ok = len(main_d) == NSEASON * 2 and len(land_d) == NSEASON * 2 and not log",
            "ok = len(main_d) - pm == NSEASON * 2 and len(land_d) - pl == NSEASON * 2 and pm == np_ and pl == np_ and not log")
    elif kind == "hsz":
        rep("import datetime, json, os, sys, time, urllib.request\n", 'import datetime, json, os, sys, time, urllib.request\n\nFULL = int(os.environ.get("LVR_FULL", "20"))  # 完整季數(只給測試用)\n')
        rep("    for _ in range(20):", "    for _ in range(FULL):")
        rep('    summary = {"latest"', '    np_ = len(pre_seasons)\n    pm, pl, ps = pre_count(main_d, pre_seasons), pre_count(land_d, pre_seasons), pre_count(sec_d, pre_seasons)\n    summary = {"latest"')
        rep('"main": len(main_d), "land": len(land_d),\n               "sec": len(sec_d),', '"main": len(main_d) - pm, "land": len(land_d) - pl,\n               "sec": len(sec_d) - ps, "pre": {"from": pre_seasons[0] if pre_seasons else None, "seasons": np_, "main": pm, "land": pl, "sec": ps},')
        rep("ok = len(main_d) == 120 and len(land_d) == 40 and len(sec_d) == 80 and not log",
            "ok = (len(main_d) - pm == 6 * FULL and len(land_d) - pl == 2 * FULL and len(sec_d) - ps == 4 * FULL\n          and pm == 3 * np_ and pl == np_ and ps == 2 * np_ and not log)")
    elif kind == "multi":
        rep("import datetime, json, os, sys, time, urllib.request\n", 'import datetime, json, os, sys, time, urllib.request\n\nFULL = int(os.environ.get("LVR_FULL", "20"))  # 完整季數(只給測試用)\n')
        rep("    for _ in range(20):", "    for _ in range(FULL):")
        rep('    summary = {"latest"', '    np_ = len(pre_seasons)\n    pm, pl = pre_count(main_d, pre_seasons), pre_count(land_d, pre_seasons)\n    summary = {"latest"')
        rep('"main": len(main_d), "land": len(land_d),', '"main": len(main_d) - pm, "land": len(land_d) - pl,\n               "pre": {"from": pre_seasons[0] if pre_seasons else None, "seasons": np_, "main": pm, "land": pl},')
        rep('''    npre = len({x.replace("_land", "") for x in nopre})
    ok = bool(CODES) and len(main_d) == len(CODES) * 40 - npre and len(land_d) == len(CODES) * 40 - npre and not log and''',
            '''    npre_p = len({x.replace("_land", "") for x in nopre if x.split("_")[0] in pre_seasons})  # 只有預售的季裡沒有預售檔的
    npre = len({x.replace("_land", "") for x in nopre}) - npre_p
    ok = bool(CODES) and len(main_d) - pm == len(CODES) * 2 * FULL - npre and len(land_d) - pl == len(CODES) * 2 * FULL - npre and pm == len(CODES) * np_ - npre_p and pl == pm and not log and''')
    open(path, "w", encoding="utf-8").write(s)
    compile(s, path, "exec")
    print("ok", path)

for b in "khh tnn txg tyn tpe ntp".split():
    patch(f"lvr/fetch_lvr_{b}.py", "single")
patch("lvr/fetch_lvr_hsz.py", "hsz")
patch("lvr/fetch_lvr_multi.py", "multi")

# workflow:加 branch／full 輸入(預設值和以前一樣)
for b in "khh tnn txg tyn tpe ntp hsz".split():
    p = f".github/workflows/lvr_fetch_{b}.yml"; s = open(p, encoding="utf-8").read()
    if "inputs.branch" in s: continue
    env = "LVR_FULL" if b == "hsz" else "LVR_SEASONS"
    def rep(a, bb):
        global s
        assert s.count(a) == 1, (p, s.count(a), a[:50]); s = s.replace(a, bb)
    rep('        default: "manual"\npermissions:', '        default: "manual"\n      branch:\n        description: "結果要放的分支(測試時改掉)"\n        required: false\n        default: "lvr-data-%s"\n      full:\n        description: "完整季數(預設 20，只給測試用)"\n        required: false\n        default: "20"\npermissions:' % b)
    rep("        run: python lvr/fetch_lvr_%s.py out\n" % b, "        env:\n          %s: ${{ inputs.full || '20' }}\n        run: python lvr/fetch_lvr_%s.py out\n" % (env, b))
    rep("git init -q -b lvr-data-%s" % b, "BR=\"${{ inputs.branch || 'lvr-data-%s' }}\"\n          git init -q -b \"$BR\"" % b)
    rep("lvr-data-%s:lvr-data-%s" % (b, b), '"$BR:$BR"')
    open(p, "w", encoding="utf-8").write(s); print("ok", p)
p = ".github/workflows/lvr_fetch_multi.yml"; s = open(p, encoding="utf-8").read()
if "inputs.full" not in s:
    a = '        required: true\npermissions:'; assert s.count(a) == 1
    s = s.replace(a, '        required: true\n      full:\n        description: "完整季數(預設 20，只給測試用)"\n        required: false\n        default: "20"\npermissions:')
    a = "          LVR_CODES: ${{ inputs.codes }}\n"; assert s.count(a) == 1
    s = s.replace(a, a + "          LVR_FULL: ${{ inputs.full || '20' }}\n")
    open(p, "w", encoding="utf-8").write(s); print("ok", p)
