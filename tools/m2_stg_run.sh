#!/bin/bash
# usage: m2_stg_run.sh <name> <seq> <見せ始め秒> <見せ終わり秒> ['<json extra>']   scenes/m2_stg.py を 480x270・24fps で描く
#   extra に "stills":[秒…] があれば静止画だけ → out/work/m2s/st_<name>/s_<コマ番号>.png
#   なければ連番 → out/work/m2s/fr_<name>/f_%04d.png（見せ始めのコマから。番号は Blender のフレーム＝PRE+1 から）
#   ログ out/work/m2s/<name>.log。物理のため PRE コマ前（既定 144＝6 秒）から進める（描くのは見せ始めから）。Blender が 2 本走っていたら待つ
#   env SCENE で描くシーンを替えられる（既定 scenes/m2_stg.py。11-11 第 1 版の再現は PRE=72 SCENE=scenes/m2_stg_v1.py。出力の置き場は <name> で決まる＝fr_<name>）
case "$1" in touch|nod|clasp) echo "fr_$1 は作者 OK の連番。別名で描いて"; exit 1;; esac
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; NAME=$1; SEQ=$2; TA=$3; TB=$4; EXTRA=${5:-'{}'}
B="$LM_BLENDER"
OUT=$ROOT/out/work/m2s; mkdir -p $OUT
FR=${LM_WIN_TEMP_WSL}/lm_render/m2s_$NAME; rm -rf "$FR"; mkdir -p "$FR"
CFG=$(python3 -c "
import json,sys
pre=int(sys.argv[8]); g0=round(float(sys.argv[4])*24)-pre; g1=round(float(sys.argv[5])*24)
d=dict(seq=sys.argv[3],pre=pre,t0=g0/24,t1=g1/24,w=480,h=270,fps=24,frames=sys.argv[1],tools=sys.argv[6],root=sys.argv[7]); d.update(json.loads(sys.argv[2])); print(json.dumps(d))" \
  "$(wslpath -w "$FR")" "$EXTRA" "$SEQ" "$TA" "$TB" "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" "${PRE:-144}")
for i in $(seq 1 3600); do n=$(tasklist.exe 2>/dev/null | grep -ci '^blender.exe'); [ "$n" -lt 2 ] && break; sleep 2; done
START=$(date +%s)
(cd /mnt/c && "$B" -b --python "$(wslpath -w "$ROOT/${SCENE:-scenes/m2_stg.py}")" -- "$CFG" > "$OUT/$NAME.log" 2>&1); RC=$?
grep -E "^LOG|Traceback|Error|File \"" "$OUT/$NAME.log" | head -${NLOG:-40}
if echo "$EXTRA" | grep -q '"stills"'; then D=$OUT/st_$NAME; else D=$OUT/fr_$NAME; fi
rm -rf "$D"; mv "$FR" "$D"
echo "rc=$RC files=$(ls "$D" | wc -l) sec=$(( $(date +%s)-START )) dir=$D"
