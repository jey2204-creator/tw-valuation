#!/usr/bin/env bash
# 12 個台灣板的每 10 天資料(recent.js)一次重建(2026-12-30)。
# 用法:bash lvr/recent/run_recent.sh <工作資料夾> <lvr-board 的 gh-pages clone>
# 前提:已經跑過 workflow lvr_fetch_recent.yml(codes＝全部 22 個代碼、branch＝lvr-recent-all)。
# 每個板:下載每季原始檔(lvr-data-<板>) → mkrecent.js(含檢查) → 和線上 recent.js 比 → 需要更新才複製到 <板>/beta/，
# 正式版資料夾只有在它的 index.html 已經會載入 recent.js(已上線)時才複製。不會 commit、不會 push。
# 最後印出每個板一行結果，以及 CHANGED=<有幾個檔被更新>。
set -u
W=$(mkdir -p "$1" && cd "$1" && pwd); SITE=$(cd "$2" && pwd); HERE=$(cd "$(dirname "$0")" && pwd); LVR=$(dirname "$HERE"); REPO=jey2204-creator/tw-valuation
get(){ gh api -H "Accept: application/vnd.github.raw" "repos/$REPO/contents/$1?ref=$2" > "$3"; }
mkdir -p "$W/rall" "$W/out"
for f in main.json.gz land.json.gz summary.json tag.txt; do get "$f" lvr-recent-all "$W/rall/$f" || { echo "FAIL 下載 lvr-recent-all/$f"; exit 1; }; done
gunzip -f "$W/rall/main.json.gz" "$W/rall/land.json.gz" || exit 1
echo "TAG $(cat "$W/rall/tag.txt")"
# 板|網站資料夾|縣市代碼|每季原始檔分支|build 腳本
BOARDS="cy|.|IQP|lvr-data|$HERE/build_cy.js
khh|khh|E|lvr-data-khh|$HERE/build_khh_equiv.js
tnn|tnn|D|lvr-data-tnn|$LVR/tnn/build_tnn.js
txg|txg|B|lvr-data-txg|$LVR/txg/build_txg.js
tyn|tyn|H|lvr-data-tyn|$LVR/tyn/build_tyn.js
tpe|tpe|A|lvr-data-tpe|$LVR/tpe/build_tpe.js
ntp|ntp|F|lvr-data-ntp|$LVR/ntp/build_ntp.js
hsz|hsz|OJK|lvr-data-hsz|$LVR/hsz/build_hsz.js
chw|chw|NM|lvr-data-chw|$LVR/multi/build_chw.js
klg|klg|GC|lvr-data-klg|$LVR/multi/build_klg.js
ptg|ptg|T|lvr-data-ptg|$LVR/multi/build_ptg.js
east|east|UVXWZ|lvr-data-east|$LVR/multi/build_east.js"
CHANGED=0
while IFS='|' read -r b dir codes br bs; do
  [ -n "${ONLY:-}" ] && [ "$ONLY" != "$b" ] && continue
  B="$W/b/$b"; mkdir -p "$B" "$W/out/$b"
  if [ ! -s "$B/main.json" ] || [ -z "${REUSE:-}" ]; then
    get main.json.gz "$br" "$B/main.json.gz" && get land.json.gz "$br" "$B/land.json.gz" && gunzip -f "$B/main.json.gz" "$B/land.json.gz" || { echo "$b FAIL 下載 $br"; continue; }
  fi
  # 備查建案檔(成屋對備查建案用);抓不到就不做建案對照，其他照常
  PJARG=""; if [ ! -s "$B/buildcase.json" ]; then get buildcase.json.gz "$br" "$B/buildcase.json.gz" 2>/dev/null && gunzip -f "$B/buildcase.json.gz" 2>/dev/null; fi
  [ -s "$B/buildcase.json" ] && PJARG="--pjres=$LVR/multi/build_pjres.js --buildcase=$B/buildcase.json"
  if [ ! -f "$SITE/$dir/data.js" ]; then echo "$b FAIL 找不到 $dir/data.js"; continue; fi
  rm -f "$W/out/$b/recent.js"
  node --max-old-space-size=5000 "$HERE/mkrecent.js" "$bs" "$B/main.json" "$B/land.json" "$W/rall/main.json" "$W/rall/land.json" "$W/rall/summary.json" "$SITE/$dir/data.js" "$W/out/$b/recent.js" --codes="$codes" $PJARG > "$W/out/$b/summary.json"; rc=$?
  [ -z "${REUSE:-}" ] && rm -f "$B/main.json" "$B/land.json" "$B/buildcase.json"
  if [ $rc -ne 0 ] || [ ! -s "$W/out/$b/recent.js" ]; then echo "$b FAIL 檢查沒過:$(head -c 600 "$W/out/$b/summary.json")"; continue; fi
  grep -q 'RECENTB' "$W/out/$b/recent.js" || { echo "$b FAIL 輸出不對"; continue; }
  res=""
  for dest in "$dir/beta" "$dir"; do
    [ -f "$SITE/$dest/index.html" ] || continue
    grep -q 'src="recent.js"' "$SITE/$dest/index.html" || { res="$res [$dest:頁面還沒上線這個功能，不放]"; continue; }
    c=$(node "$HERE/cmp_recent.js" "$SITE/$dest/recent.js" "$W/out/$b/recent.js")
    case "$c" in
      *'"act":"publish"'*) cp "$W/out/$b/recent.js" "$SITE/$dest/recent.js"; CHANGED=$((CHANGED+1)); res="$res [$dest:更新]";;
      *'"act":"same"'*) res="$res [$dest:沒有變]";;
      *) res="$res [$dest:比線上舊，不更新 $c]";;
    esac
  done
  echo "$b OK $(node -e "const s=JSON.parse(require('fs').readFileSync('$W/out/$b/summary.json','utf8'));console.log('新成交 '+s.rows+' 筆、'+s.periods.length+' 期(最後一期 '+(s.periods[s.periods.length-1]||'無')+')、最新成交日 '+s.maxDate+(s.extraSeasons.length?'、含新的每季檔 '+s.extraSeasons.join(','):'')+(s.futureDropped?'、丟掉日期不合理 '+s.futureDropped+' 筆':'')+(s.pj?'、對到建案 '+s.pj.matched+' 筆('+s.pj.projects+' 個建案;屋齡 5 年內成屋 '+s.pj.young5+' 筆中對到 '+s.pj.young5Matched+')':'')+(s.pjError?'、建案對照沒做:'+s.pjError:''))")$res"
done <<< "$BOARDS"
echo "CHANGED=$CHANGED"
