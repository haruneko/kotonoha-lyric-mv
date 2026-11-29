#!/bin/bash
# [11-27 bmcs] Bメロの「カメラの見えも 2 コマ」：tools/r1080/bm_blender.sh の world と同じ引数で、scenes/m2_stg_bmcs.py の cs_split を描く。
#   1 回の Blender で w（今と同じ全部）・b（人物を映さない背景）・t（人物だけ本当のカメラ）・s（人物だけ打ったカメラ、overscan 5%）と cs_proj.jsonl。
#   出力 out/work/m2s/fr_<part>_bmcs<tag>/（新しい名前。既にあれば止まる）。2D は tools/r1080/bm_camstep_warp.py。
# usage: bash tools/r1080/bm_camstep_blender.sh <W> <H> <tag> <part…（touch talk nod clasp）>   env CS_RANGE='[185,192]' で描くコマを絞る（試し）
: "${LM_ROOT:?source lm_env.sh first}"
set -u; cd "$LM_ROOT"
M=out/work/m2s
W=$1; H=$2; TAG=$3; shift 3
RES="\"w\":$W,\"h\":$H,\"cs_split\":true,\"overscan\":0.05${CS_RANGE:+,\"cs_range\":$CS_RANGE}"
FL='"flutter":true,"touch_char":"彩","fl_amp":0.25,"fl_period":1.4,"fl_sub":0.02,"fl_arc":0.05,"fl_tilt":0.5,"fl_v":1.9,"fl_acc":0.5,"fl_drift":0.35,"fl_straight":true'
COM='"wrist_lock":true,"phys_smooth":true,"phys_filter":true'
T3O='"sol_wrist":[10,0,0],"fl_straight":true,"ots":{"ofs":[-2.6,8.0,2.0],"lens":55,"f":1.4,"sx":-0.10,"sy":0.02}'
NOD='"phys_smooth":true,"rb_over":[{"keys":["F_hair_04","F_hair_03"],"nocollide":true,"ld":0.9,"ad":0.95,"ang_k":0.6}],"phys_filter":true'
RN='"rise_nod":{"cresc":[91.6,98.5],"k":350,"depth":[1.0,1.3]}'
RISE='"pillar":true,"rise_all":{"grid":[9,6],"n_foil":700,"foil_size":0.019,"src_size":0.016,"from_below":0.4,"front":700,"front_u":[-0.02,1.02],"front_depth":[3.0,4.0],"front_size":0.021,"front_emit":1.3,"front_peak":0.95,"cresc":[91.6,98.5],"src_t":94.4,"late_t":98.0,"t_end":99.6},"n_pillar_src":0'
r() { local name=$1; [ -e $M/fr_$name ] && { echo "既にある $M/fr_$name"; return 1; }
      SCENE=scenes/m2_stg_bmcs.py flock ${LOCK:?LOCK} bash tools/m2_stg_run.sh "$@" | grep -a "rc=\|Trace\|Error\|LOG bmcs" | cut -c1-300; }
for N in "$@"; do case $N in
  touch)  r touch_bmcs$TAG touch 71.0 78.5 '{"over":{'"$FL"'},'"$COM"','"$RES"'}' ;;
  talk)   r talk_bmcs$TAG talk3 78.5 89.1 '{"ots":["d2","d4"],"d5_nofoil":true,"over":{"d5_nfall":22,'"$T3O"'},"rib":{"ld":0.5,"ad":0.6,"ang_k":2.0},'"$COM"','"$RES"'}' ;;
  nod)    r nod_bmcs$TAG nod 89.1 94.4 '{'"$NOD"','"$RN"',"front_hide":true,'"$RES"'}' ;;
  clasp)  r clasp_bmcs$TAG clasp 94.4 99.0 '{'"$RISE"','"$COM"',"front_hide":true,'"$RES"'}' ;;
  claspnr) r claspnr_bmcs$TAG clasp 94.4 99.0 '{'"$COM"',"n_rise":0,'"$RES"'}' ;;      # 11-27 作者「1S の入りを言葉の奔流に」：昇る箔（pillar・rise_all・2 版目の彩り）なしの握る手
  *) echo "知らない名前 $N"; exit 1 ;;
esac; done
