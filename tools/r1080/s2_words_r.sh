#!/bin/bash
# [r1080 11-26 T09] 2 番サビの歌詞の層（out/work/sabi_words/<名前>/{text,ghost}）を解像度を替えて描く。キュー（rq --slot blender）から呼ぶ。
#   元の作り：tools/sabi2_words.sh（m2_stg_lyrics.py）／sabi2_lyr7_words.sh（sabi2_lyr7_stg.py）／sabi2_aragae_words.sh（sabi2_aragae_stg.py）。cfg の作り方は 3 本とも同じ（この写しも同じ）。
#   違い：W・H・描く Python・WS・RANGES・SW_EXTRA を引数で渡す、flock しない（キューが枠を持つ）、出力が既にあれば止まる（rm -rf しない）。LY_FUWA=1 LY_CUSHION=1。
#   今の 2S の層（cfg は docs の記録とエージェントの記録から。tools/r1080/s2_words_list.sh に並べた）。
# usage: bash tools/r1080/s2_words_r.sh <出力の置き場（その下に <名前>/<層>）> <W> <H> <m2_stg_lyrics|sabi2_lyr7_stg|sabi2_aragae_stg> <名前> '<WS>' '<RANGES>' '<SW_EXTRA>' "<層 text ghost>"
set -e
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; cd $ROOT
BASE=$(realpath -m $1); W=$2; H=$3; PY=$4; NAME=$5; WS=$6; RANGES=$7; SWX=$8; LAYERS=${9:-text ghost}
OUT=$BASE/$NAME; mkdir -p $OUT
B="$LM_BLENDER"
export LY_FUWA=1 LY_CUSHION=1 WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION
for L in $LAYERS; do
  test ! -e $OUT/$L
  FR=${LM_WIN_TEMP_WSL}/lm_render/s2w_$(basename $BASE)_${NAME}_$L; rm -rf "$FR"; mkdir -p "$FR"
  CFG=$(SW_EXTRA="$SWX" python3 -c "
import json,sys,os
d=dict(t0=141.6,t1=227.7,w=int(sys.argv[7]),h=int(sys.argv[8]),fps=24,plan=1,layer=sys.argv[2],samples=8,frames=sys.argv[1],tools=sys.argv[3],root=sys.argv[4],win_shift=json.loads(sys.argv[5]),ranges=json.loads(sys.argv[6]))
d['order']=['A2-1','A2-2','A2-3','A2-4','B1-1','B1-2','B2-1','B2-2','B2-3','S1-1','S1-2','S1-3','S1-4']
d['sub']={'A2-1':'2A-1','A2-2':'2A-2','A2-3':'2A-3','A2-4':'2A-4','B1-1':'2B1-1','B1-2':'2B1-2','B2-1':'2B2-1','B2-2':'2B2-2','B2-3':'2B2-3','S1-1':'2S-1','S1-2':'2S-2','S1-3':'2S-3','S1-4':'2S-4'}
m=sys.argv[9].split('-')[-1]
if m!='base': d['big_words']=m.replace('onlybig_','')
if m.startswith('onlybig_'): d['only_big']=True
d.update(json.loads(os.environ.get('SW_EXTRA') or '{}'))
print(json.dumps(d))" \
    "$(wslpath -w "$FR")" $L "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" "$WS" "$RANGES" $W $H $NAME)
  echo "CFG $CFG" > $OUT/$L.cfg.txt
  START=$(date +%s)
  (cd /mnt/c && "$B" -b --python "$(wslpath -w "$ROOT/tools/$PY.py")" -- "$CFG" > "$OUT/$L.log" 2>&1) || true
  grep -E "Traceback|Error|File \"" "$OUT/$L.log" | head -8 || true
  n=$(ls "$FR" | grep -c '^f_' || true); [ "$n" -gt 0 ] || { echo "コマなし $L"; exit 1; }
  mv "$FR" "$OUT/$L"; echo "$NAME $L files=$n sec=$(( $(date +%s)-START ))"
done
