#!/bin/bash
# [r1080 11-26] tools/m2_stg_lyrics.sh の写し。解像度を LW/LH（既定 1920x1080）で渡せるようにしただけ。出力先が既にあれば止まる（rm -rf しない）。
#   RNG_KEEP（既定 build/lines_rngkeep_1107.json＝11-22 に「彩どり」→「彩り」と直す前の lines.json）：scenes/rest_lyrics.py の rng_keep。
#   渡さないと A2-2 の字が減ったぶん乱数がずれ、Bメロの字の置き場・ゆらぎが 11-15/16 に描いた 480 の層と変わる（空文字で渡さない）。
# usage: m2_stg_lyrics.sh [タグ]   歌詞の層（text・ghost）を 3 カットの区間だけ描く → out/work/m2s/ly<タグ>_text/, ly<タグ>_ghost/（f_%04d.png、43.82 が 0001）
#   歌詞の窓の位置（win_shift）：字を顔と手にかけないため、りりせを画面の片側へ寄せ、歌詞は反対側の上へ置く
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; TAG=$1; OUT=$ROOT/out/work/m2s; mkdir -p $OUT
B="$LM_BLENDER"
WS=${WS:-'{"B1-1":[0.58,0.25],"B2-1":[0.52,0.25],"B2-2":[0.52,0.25],"B2-3":[-0.58,0.25],"S1-1":[-0.52,0.25]}'}
RANGES=${RANGES:-'[[71.0,78.55],[89.05,105.55]]'}
for L in text ghost; do
  FR=${LM_WIN_TEMP_WSL}/lm_render/m2s_ly${TAG}_$L; rm -rf "$FR"; mkdir -p "$FR"
  CFG=$(python3 -c "
import json,sys
print(json.dumps(dict(t0=43.82,t1=129.5,w=int(sys.argv[7]),h=int(sys.argv[8]),fps=24,plan=1,layer=sys.argv[2],samples=8,frames=sys.argv[1],tools=sys.argv[3],root=sys.argv[4],win_shift=json.loads(sys.argv[5]),ranges=json.loads(sys.argv[6]),**({'rng_keep':sys.argv[9]} if sys.argv[9] else {}))))" \
    "$(wslpath -w "$FR")" $L "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" "$WS" "$RANGES" "${LW:-1920}" "${LH:-1080}" "${RNG_KEEP-build/lines_rngkeep_1107.json}")
  for i in $(seq 1 3600); do n=$(tasklist.exe 2>/dev/null | grep -ci '^blender.exe'); [ "$n" -lt 2 ] && break; sleep 2; done
  START=$(date +%s)
  (cd /mnt/c && "$B" -b --python "$(wslpath -w "$ROOT/tools/m2_stg_lyrics.py")" -- "$CFG" > "$OUT/ly${TAG}_$L.log" 2>&1)
  grep -E "Traceback|Error|File \"" "$OUT/ly${TAG}_$L.log" | head -5
  [ -e "$OUT/ly${TAG}_$L" ] && { echo "既にある $OUT/ly${TAG}_$L"; exit 1; }; mv "$FR" "$OUT/ly${TAG}_$L"; echo "$L files=$(ls $OUT/ly${TAG}_$L | wc -l) sec=$(( $(date +%s)-START ))"
done
