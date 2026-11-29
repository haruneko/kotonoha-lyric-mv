#!/bin/bash
# [r1080 11-26] A2（43.82〜71.0、Bメロへの溶かし 71.0〜71.5 は B の 1080 と混ぜる）の Blender の層を 1920x1080 で描く。作りは今の通しと同じ引数で、解像度だけ替える。
#   world：scenes/rest_a2.py EXTRA {"plan":1,"v3":true,"samples":8,"frags":"v8"} 43.82〜71.2（記録：11-16 00:04Z、out/tests/_v3_a2_v8.mp4＝q5_v9 の A2_SRC）
#          → out/work/r1080/a2/world（f_0001＝43.82）
#   text／ghost：scenes/rest_lyrics.py EXTRA {"plan":1,"layer":…,"samples":8,"rng_keep":…} 43.82〜73.0（記録：11-22 11:57Z、out/work/q5_v9/r_text・r_ghost＝text5・ghost5 の 1〜700）
#          rng_keep は build/lines_rngkeep_1107.json（当時の out/work/_lines_before_irodori.json と同じ中身）。LY_FUWA=1 LY_CUSHION=1。
#          → out/work/r1080/a2/lyr/{text,ghost}（f_0001＝43.82）
#   render_clip.sh は KEEP_DIR を rm -rf するので、ここで既にあれば止める。
#   Blender は 1 本ずつ。bl1／bl2（ほかのエージェントと共用）の空いている方を取る（両方は持たない）。
#   entry：scenes/lab_entry.py {"samples":8,"mode":"slow"} 70.6〜73.0（_v4_entry.mp4）→ out/work/r1080/a2/entry（f_0001＝70.6）
# usage: bash tools/r1080/a2_blender.sh world|text|ghost|entry …
: "${LM_ROOT:?source lm_env.sh first}"
set -u; cd "$LM_ROOT"
SP="$LM_TMP"
D=out/work/r1080/a2; LOGT=$D/times.txt; mkdir -p $D
export LY_FUWA=1 LY_CUSHION=1 WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION
pick() { while :; do for L in bl1 bl2; do exec 9>$SP/$L.lock; flock -n 9 && return; exec 9>&-; done; sleep 20; done; }   # L に取った lock の名前
for K in "$@"; do
  t=$(date +%s)
  case $K in
    world) O=$D/world; S=scenes/rest_a2.py; T0=43.82; T1=71.2; EX='{"plan":1,"v3":true,"samples":8,"frags":"v8"}' ;;
    text|ghost) O=$D/lyr/$K; S=scenes/rest_lyrics.py; T0=43.82; T1=73.0; EX="{\"plan\":1,\"layer\":\"$K\",\"samples\":8,\"rng_keep\":\"build/lines_rngkeep_1107.json\"}" ;;
    entry) O=$D/entry; S=scenes/lab_entry.py; T0=70.6; T1=73.0; EX='{"samples":8,"mode":"slow"}' ;;   # q5 の 71.0〜 の世界（bent＝_v4_entry、記録 docs/session_2026-11-08.md）。溶かしの 71.0〜71.5 だけ使う
    *) echo "知らない $K"; exit 1 ;;
  esac
  [ -e $O ] && { echo "既にある $O"; exit 1; }
  pick      # fd 9 に lock を持ったまま描く（サブシェルにしない）
  echo "$(date '+%F %T') $K start lock=$L" >> $LOGT
  KEEP_DIR=$PWD/$O EXTRA="$EX" bash tools/render_clip.sh $S $D/_r1080_a2_$K.mp4 $T0 $T1 1920 1080 24 2>&1 | grep -v INFO | tail -3
  exec 9>&-
  echo "$(date '+%F %T') $K frames=$(ls $O 2>/dev/null | wc -l) wall=$(( $(date +%s)-t ))s（lock の待ちを含む）" >> $LOGT
done
