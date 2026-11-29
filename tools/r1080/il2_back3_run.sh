#!/bin/bash
# [r1080 11-26] 間奏2 の見上げるりりせの後ろ頭（tools/il2.sh back3 と同じ）を tools/r1080/il2_back3_r.py で描く。キュー（blender）から。rm -rf しない（出力が既にあれば止まる）。
# usage: bash tools/r1080/il2_back3_run.sh <出力 dir（新しい）> '<EXTRA JSON（w・h・overscan など）>'
: "${LM_ROOT:?source lm_env.sh first}"
set -e; ROOT="$LM_ROOT"; cd $ROOT
DST=$1; EX=$2; test ! -e $DST
T=$(basename $DST); WT=${LM_WIN_TEMP_WSL}/lm_il2/r1080_$T; B="$LM_BLENDER"
rm -rf "$WT"; mkdir -p "$WT" out/work/il2/logs
CFG=$(python3 -c "import json,sys;d={'mode':'anim'};d.update(json.loads(sys.argv[3] or '{}'));d['tools']=sys.argv[1];d['out']=sys.argv[2];print(json.dumps(d))" "$(wslpath -w $ROOT/tools)" "$(wslpath -w $WT)" "$EX")
(cd /mnt/c && "$B" -b --python "$(wslpath -w $ROOT/tools/r1080/il2_back3_r.py)" -- "$CFG" > $ROOT/out/work/il2/logs/r1080_$T.log 2>&1) || true
grep -E "^LOG|Traceback|Error" $ROOT/out/work/il2/logs/r1080_$T.log | head -20
n=$(ls "$WT" | grep -c '^f_' || true); echo "frames $n"; [ "$n" -ge 364 ]
mkdir -p $(dirname $DST); cp -r "$WT" $DST && rm -rf "$WT"
