#!/bin/bash
# [r1080 11-26 T04] 1 番サビの歌詞の層（out/work/sabi_words/fuwa2*_full-slam_shatter_x2 の作り）を解像度と rng_keep を引数にして描く。キュー（rq --slot blender）から呼ぶ。
#   元の作り：tools/sabi_words.sh（fuwa2_full・fuwa2ir。LY_FUWA=1 LY_CUSHION=1 を export、docs/rebuild_commands_v51.md §1-5）と
#   out/keep/2026-11-26_scratch_rescue/v17/keep.sh・keepA.sh（irA・irA3・irBs2・irDs2：tools/sabi_words_keep.py で keep_mats／drop_mats）。値は同じ（WS・big_words・plan・samples）。
#   違い：W・H・RNG_KEEP（scenes/rest_lyrics.py の rng_keep）を引数で渡す、出力先が既にあれば止まる（rm -rf しない。消すのは自分の一時置き場だけ）。
# usage: bash tools/r1080/s1_words_r.sh <出力 dir（新しい名前）> <W> <H> <full|keep|drop> <MATS の JSON か -> <RANGES の JSON> <rng_keep（例 build/lines_rngkeep_1107.json、無しは ->> [層 "text ghost"]
#   → <出力>/{text,ghost}/f_%04d.png（43.82 が 0001）
set -e
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; cd $ROOT
OUT=$(realpath -m $1); W=$2; H=$3; MODE=$4; MATS=$5; RANGES=$6; RK=$7; LAYERS=${8:-text ghost}
B="$LM_BLENDER"
export LY_FUWA=1 LY_CUSHION=1 WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION
SCRIPT=tools/m2_stg_lyrics.py; [ "$MODE" = full ] || SCRIPT=tools/sabi_words_keep.py
mkdir -p $OUT
TAG=s1w_$(basename $OUT)
for L in $LAYERS; do
  test ! -e $OUT/$L
  FR=${LM_WIN_TEMP_WSL}/lm_render/${TAG}_$L; rm -rf "$FR"; mkdir -p "$FR"
  CFG=$(python3 -c "
import json,sys
d=dict(t0=43.82,t1=129.5,w=int(sys.argv[5]),h=int(sys.argv[6]),fps=24,plan=1,layer=sys.argv[2],samples=8,frames=sys.argv[1],tools=sys.argv[3],root=sys.argv[4],
       win_shift={'S1-1':-0.50,'S1-2':0.50},ranges=json.loads(sys.argv[7]),big_words='slam_shatter_x2')
if sys.argv[8] != '-': d['rng_keep']=sys.argv[8]
if sys.argv[9] != 'full': d[sys.argv[9]+'_mats']=json.loads(sys.argv[10])
print(json.dumps(d))" "$(wslpath -w "$FR")" $L "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" $W $H "$RANGES" "$RK" $MODE "$MATS")
  echo "CFG $CFG" > $OUT/$L.cfg.txt
  START=$(date +%s)
  (cd /mnt/c && "$B" -b --python "$(wslpath -w "$ROOT/$SCRIPT")" -- "$CFG" > "$OUT/$L.log" 2>&1) || true
  grep -E "Traceback|Error|File \"|LOG keep|LOG drop" "$OUT/$L.log" | head -8 || true
  n=$(ls "$FR" | grep -c '^f_' || true); [ "$n" -gt 0 ] || { echo "コマなし $L"; exit 1; }
  mv "$FR" "$OUT/$L"; echo "$OUT $L files=$n sec=$(( $(date +%s)-START ))"
done
