#!/bin/bash
# [r1080 11-26] A1・題字（0〜43.82）の Blender の層を 1920x1080 で描く。今の通し（v60 の a1seg_v60b：tools/v60_rebuild.sh a1 → tools/a1v4_scoop_v39.sh）と同じ引数で、解像度だけ替える（元は 640x360）。
#   c：A1 の世界 scenes/a1v3_c.py {"frags":"same"} 0〜30.2（記録 11-16 00:04Z、out/tests/_v32_c_v8.mp4＝A1C）→ out/work/r1080/a1/c（f_0001＝0.0）
#   title：題字 scenes/a1v3_title3.py（記録 11-22 09:40Z、out/tests/_v32_title_sub22_fall4.mp4＝TITLE）30.1〜43.82 → out/work/r1080/a1/title（f_0001＝30.1）
#   sc：すくう手 scenes/scoop.py（記録 11-08 10:42Z、out/keep/2026-11-08/sc_c2＝SC）0〜17.32、透明 → out/work/r1080/a1/sc
#   lyr：歌詞 scenes/a1v3_lyrics.py 0〜31.0、LY_FUWA=1 LY_CUSHION=1（記録 11-15 08:55Z、out/work/a1_lyr_fw）→ out/work/r1080/a1/lyr_fw
#   render_clip.sh は KEEP_DIR を rm -rf するので、ここで既にあれば止める。
#   Blender は 1 本ずつ。bl1／bl2（ほかのエージェントと共用）の空いている方を取る（両方は持たない）。
# usage: bash tools/r1080/a1_blender.sh c|title|sc|lyr …
: "${LM_ROOT:?source lm_env.sh first}"
set -u; cd "$LM_ROOT"
SP="$LM_TMP"
D=out/work/r1080/a1; LOGT=$D/times.txt; mkdir -p $D
export LY_FUWA=1 LY_CUSHION=1 WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION
pick() { while :; do for L in bl1 bl2; do exec 9>$SP/$L.lock; flock -n 9 && return; exec 9>&-; done; sleep 20; done; }   # L に取った lock の名前
ST=$(python3 -c "
import json; E8=60/102*3/6; t='彩りは澄み刹那を寿ぐ'; print(json.dumps([[c, round(32.36+i*E8,3)] for i,c in enumerate(t)], ensure_ascii=False))")
for K in "$@"; do
  t=$(date +%s)
  case $K in
    c)     O=$D/c; S=scenes/a1v3_c.py; T0=0; T1=30.2; EX='{"frags":"same"}' ;;
    title) O=$D/title; S=scenes/a1v3_title3.py; T0=30.1; T1=43.82
           EX="{\"title_center\":true,\"title_dz\":-0.15,\"frags\":true,\"subtitle\":\"彩りは澄み刹那を寿ぐ\",\"sub_size\":0.40,\"sub_steps\":$ST,\"title_fall\":{\"t0\":30.85,\"dt\":0.25,\"fall\":1.6,\"sub_dt\":0,\"sub_h\":0.45,\"sub_fall\":1.2}}" ;;
    sc)    O=$D/sc; S=scenes/scoop.py; T0=0; T1=17.32; EX='{"samples":8,"transparent":true,"n_petal":0,"phys":true,"alive":0.35,"wind":250,"shift_x":0.0,"rb_damp":{"リボン":[0.6,0.7]}}' ;;
    lyr)   O=$D/lyr_fw; S=scenes/a1v3_lyrics.py; T0=0; T1=31.0; EX='{}' ;;
    *) echo "知らない $K"; exit 1 ;;
  esac
  [ -e $O ] && { echo "既にある $O（飛ばす）"; continue; }
  mkdir $O.claim 2>/dev/null || { echo "ほかの実行が描いている $O（飛ばす）"; continue; }   # 2 本を並べて同じ層を描かない
  pick      # fd 9 に lock を持ったまま描く（サブシェルにしない）
  echo "$(date '+%F %T') $K start lock=$L" >> $LOGT
  KEEP_DIR=$PWD/$O EXTRA="$EX" bash tools/render_clip.sh $S $D/_r1080_a1_$K.mp4 $T0 $T1 1920 1080 24 2>&1 | grep -v INFO | tail -3
  exec 9>&-; rmdir $O.claim
  echo "$(date '+%F %T') $K frames=$(ls $O 2>/dev/null | wc -l) wall=$(( $(date +%s)-t ))s（lock の待ちを含む）" >> $LOGT
done
