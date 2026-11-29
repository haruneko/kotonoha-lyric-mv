#!/bin/bash
# [s3v6b 11-25] tools/sabi3_words.sh の複製：描く本体を tools/sabi3_v6b_stg.py（叩きつけの入りを小さく）に。
# 11-23 3S（最後のサビ 254.1〜283.2）の歌詞層。tools/sabi2_words.sh の 3S 版（絵コンテ tools/sabi3_board.py 用。元は変えない）。
#   1 番の行の設定のまま 3S の行（3S-1〜4）を描く。250.0 が f_0001。SW_EXTRA で slam_layout（叩きつけの置き場）・no_big（行だけ）を渡す
# （以下は 2S 版の説明）
#   1 番の行の設定のまま 2 番の行を描く（rest_lyrics の order／sub、ly_fuwa_layers.sh full2 と同じ）＋ big_words（抗え！らららら！の叩きつけ、SLAM_LAYOUT の 抗・足）
#   LY_FUWA=1 LY_CUSHION=1（止まり際の右回転なし）。141.6 が f_0001（out/work/pa_fuwa2_full2 と同じ番号）
# usage: sabi2_words.sh <案名> [w h]   → out/work/sabi_words/<案名>/{text,ghost}/f_%04d.png   案名の最後の - 以降を big_words に渡す
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; NAME=$1; W=${2:-960}; H=${3:-540}; OUT=$ROOT/out/work/sabi_words/$NAME; mkdir -p $OUT
B="$LM_BLENDER"
export LY_FUWA=1 LY_CUSHION=${LY_CUSHION-1} WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION
WS=${WS:-'{"S1-1":-0.50,"S1-2":0.50}'}
RANGES=${RANGES:-'[[254.1,283.2]]'}
LOCK=${LOCK:-$LM_TMP/bl2.lock}
for L in ${LAYERS:-text ghost}; do
  FR=${LM_WIN_TEMP_WSL}/lm_render/sw3_${NAME}_$L; rm -rf "$FR"; mkdir -p "$FR"
  CFG=$(python3 -c "
import json,sys
d=dict(t0=250.0,t1=284.0,w=int(sys.argv[7]),h=int(sys.argv[8]),fps=24,plan=1,layer=sys.argv[2],samples=8,frames=sys.argv[1],tools=sys.argv[3],root=sys.argv[4],win_shift=json.loads(sys.argv[5]),ranges=json.loads(sys.argv[6]))
d['order']=['S1-1','S1-2','S1-3','S1-4']
d['sub']={'S1-1':'3S-1','S1-2':'3S-2','S1-3':'3S-3','S1-4':'3S-4'}
m=sys.argv[9].split('-')[-1]
if m!='base': d['big_words']=m.replace('onlybig_','')
if m.startswith('onlybig_'): d['only_big']=True
import os
d.update(json.loads(os.environ.get('SW_EXTRA','{}')))
print(json.dumps(d))" \
    "$(wslpath -w "$FR")" $L "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" "$WS" "$RANGES" $W $H $NAME)
  START=$(date +%s)
  (cd /mnt/c && flock $LOCK "$B" -b --python "$(wslpath -w "$ROOT/tools/sabi3_v6b_stg.py")" -- "$CFG" > "$OUT/$L.log" 2>&1)
  grep -E "Traceback|Error|File \"" "$OUT/$L.log" | head -8
  rm -rf "$OUT/$L"; mv "$FR" "$OUT/$L"; echo "$NAME $L files=$(ls $OUT/$L | wc -l) sec=$(( $(date +%s)-START ))"
done
