#!/bin/bash
# [r1080 11-26] 2A（142.1〜170.3）の Blender の層を 1920x1080 で描く。作りは今の通しと同じ引数（記録：会話の記録 11-22 21:51Z・21:55Z、
#   docs/rebuild_commands_v51.md の sec2a_lyr）。解像度だけ替える。
#   world：scenes/rest_a2.py（言葉の山の接写、sec2a）142.1〜170.5 → out/work/r1080/s2a/world（f_0001＝142.1、682 コマ）
#   text／ghost：scenes/rest_lyrics.py（2 番の行を 1 番の設定で、fade2a）141.6〜174.0 → out/work/r1080/s2a/lyr/{text,ghost}（f_0001＝141.6）
#     2 番の行は sub で置くので rng_keep は効かない（rest_lyrics.py の条件 lid not in SUB）。描いた後に 480 の層と縮めて突き合わせる。
#   tools/render_clip.sh は KEEP_DIR を rm -rf するので、ここで既にあれば止める。Blender は flock（bl1／bl2 を交互。ほかのエージェントと共用）
# usage: LOCK=… bash tools/r1080/s2a_blender.sh world|text|ghost
: "${LM_ROOT:?source lm_env.sh first}"
set -u; cd "$LM_ROOT"
SP="$LM_TMP"
LOCK=${LOCK:-$SP/bl1.lock}; D=out/work/r1080/s2a; LOGT=$D/times.txt; mkdir -p $D
export LY_FUWA=1 LY_CUSHION=1 WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION
OSF='"order":["A2-1","A2-2","A2-3","A2-4","B1-1","B1-2","B2-1","B2-2","B2-3","S1-1","S1-2","S1-3","S1-4"],"sub":{"A2-1":"2A-1","A2-2":"2A-2","A2-3":"2A-3","A2-4":"2A-4","B1-1":"2B1-1","B1-2":"2B1-2","B2-1":"2B2-1","B2-2":"2B2-2","B2-3":"2B2-3","S1-1":"2S-1","S1-2":"2S-2","S1-3":"2S-3","S1-4":"2S-4"}'
WSB='"win_shift":{"B1-1":[0.45,0.5],"B1-2":[0,0.35],"B2-1":[0.5,0.3],"B2-2":[0.5,0.0],"B2-3":[0.62,0.0],"S1-1":[-0.5,0.0],"S1-2":[0.5,0.0],"S1-3":[0,-0.3],"S1-4":[-0.5,0.3]}'
for K in "$@"; do
  t=$(date +%s)
  case $K in
    world) O=$D/world; [ -e $O ] && { echo "既にある $O"; exit 1; }
           KEEP_DIR=$PWD/$O EXTRA='{"plan":1,"v3":true,"frags":"v8","samples":8,"sec2a":true}' flock $LOCK bash tools/render_clip.sh scenes/rest_a2.py $D/_r1080_s2a_world.mp4 142.1 170.5 1920 1080 24 2>&1 | grep -v INFO | tail -3 ;;
    text|ghost) O=$D/lyr/$K; [ -e $O ] && { echo "既にある $O"; exit 1; }
           KEEP_DIR=$PWD/$O EXTRA="{\"plan\":1,\"layer\":\"$K\",\"samples\":8,$OSF,$WSB,\"fade2a\":1}" flock $LOCK bash tools/render_clip.sh scenes/rest_lyrics.py $D/_r1080_s2a_l$K.mp4 141.6 174.0 1920 1080 24 2>&1 | grep -v INFO | tail -3 ;;
    *) echo "知らない $K"; exit 1 ;;
  esac
  echo "$(date '+%F %T') $K frames=$(ls $O 2>/dev/null | wc -l) wall=$(( $(date +%s)-t ))s（flock の待ちを含む）" >> $LOGT
done
