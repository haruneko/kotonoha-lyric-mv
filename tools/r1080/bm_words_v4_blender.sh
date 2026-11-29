#!/bin/bash
# [11-27 words_v4] 宙に浮かぶ句の設計 v4（作者 11-27「これでよい」、docs/design_words_bm2b_1127.md）を scenes/m2_stg_bmcs_w.py（cfg words_v4）で描く。キューから呼ぶ（LOCK はキューが渡す）。
#   still <tag> <DITHERED|BLENDED>     1 番 d3（81.75 s）の静止画 1 枚（材質・透過の方式の確かめ）→ out/work/m2s/st_wv4still_<tag>/s_01962.png
#   talk  <tag> <W> <H> [method]       1 番 talk3（78.5〜89.1）を cs_split で（tools/r1080/bm_words_blender.sh と同じ引数）→ out/work/m2s/fr_talk_wv4<tag>
#   b2r   <tag> <W> <H> [method]       （env B5=1：b5 の灯る句も v4 で置き直し、b5 の字を 196.9〜197.5 に消す＝作者 11-27 の 2B→2S つなぎ案 A）2 番 b2（184.4〜197.6）を tools/r1080/s2b_bmcs_blender.sh の b2r と同じ引数で → out/work/m2s/fr_b2r_wv4<tag>（pos は out/work/t06/b2r_wv4<tag>_pos.jsonl）
# 出力は新しい名前（既にあれば止まる）。
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; cd "$LM_ROOT"
K=$1; TAG=$2; M=out/work/m2s; LR=${LM_WIN_TEMP_WIN}/lm_render; LRW=${LM_WIN_TEMP_WSL}/lm_render
export SCENE=scenes/m2_stg_bmcs_w.py
COM='"wrist_lock":true,"phys_smooth":true,"phys_filter":true'
T3O='"sol_wrist":[10,0,0],"fl_straight":true,"ots":{"ofs":[-2.6,8.0,2.0],"lens":55,"f":1.4,"sx":-0.10,"sy":0.02}'
TALK='"ots":["d2","d4"],"d5_nofoil":true,"over":{"d5_nfall":22,'"$T3O"'},"rib":{"ld":0.5,"ad":0.6,"ang_k":2.0},'"$COM"
case $K in
  still)
    MT=$3; N=wv4still_$TAG; [ -e $M/st_$N ] && { echo "既にある $M/st_$N"; exit 1; }
    flock ${LOCK:?LOCK} bash tools/m2_stg_run.sh $N talk3 78.5 89.1 '{'"$TALK"',"w":1920,"h":1080,"stills":[81.75],"words_v4":{"method":"'$MT'"}}' | grep -a "rc=\|Trace\|Error\|LOG words_v4" | cut -c1-600 ;;
  talk)
    W=$3; H=$4; MT=${5:-DITHERED}; N=talk_wv4$TAG; [ -e $M/fr_$N ] && { echo "既にある $M/fr_$N"; exit 1; }
    flock ${LOCK:?LOCK} bash tools/m2_stg_run.sh $N talk3 78.5 89.1 '{'"$TALK"',"w":'$W',"h":'$H',"cs_split":true,"overscan":0.05,"words_v4":{"method":"'$MT'"}}' | grep -a "rc=\|Trace\|Error\|LOG words_v4\|LOG bmcs" | cut -c1-600 ;;
  b2r)
    W=$3; H=$4; MT=${5:-DITHERED}; N=b2r_wv4$TAG; [ -z "${RISE_LAYER:-}" ] && { [ -e $M/fr_$N ] || [ -e $M/st_$N ]; } && { echo "既にある $M/fr_$N"; exit 1; }      # env STILL=秒 で静止画、LITDK=[a,b] で b5 の灯る句の奥行き
    FO5=',"fade_out":[196.9,197.5]'; if [ -n "${FADE_NONE:-}" ]; then FO5=',"fade_out":null'; fi      # 11-27：2B の終わりを白まで延ばす時は消さない
    X5=''; if [ -n "${B5:-}" ]; then X5=',"b5":true'"$FO5""${LITDK:+,\"lit_dk\":$LITDK}"; fi
    if [ -n "${RISE:-}" ]; then X5="$X5"',"rise":true'; fi      # 2B→2S の琥珀の箔（世界の画には描かない）
    T1=${T1X:-197.5833}; XR=',"cs_split":true,"overscan":0.05'      # env T1X：b5 を延ばす（2S の入りの白まで）
    if [ -n "${RISE_LAYER:-}" ]; then T1=198.6; XR=',"rise_layer":true'; N=b2rise_wv4$TAG; [ -e $M/fr_$N ] && { echo "既にある $M/fr_$N"; exit 1; }; fi      # 箔だけの層（透過、198.6 まで＝2S の頭へまたぐ分）
    XS=''; if [ -n "${STILL:-}" ]; then XS=',"stills":['$STILL']'; fi
    B2OV='"b4_pull":[189.8,192.6,0.55],"b4_fade":[190.0,193.0,0.35],"nod_z":[-1.05,-0.40,-0.73],"b5_f":1.0,"b5_emit":0.5,"b5_phr":[[0.60,0.90,1.2,0.050],[0.82,0.92,1.35,0.046],[0.70,0.74,1.15,0.055],[0.92,0.76,1.3,0.048],[0.52,0.62,1.25,0.050],[0.80,0.62,1.4,0.045],[0.74,0.24,1.2,0.052],[0.94,0.22,1.35,0.046],[0.56,0.12,1.3,0.048],[0.86,0.06,1.25,0.050],[0.46,0.80,1.4,0.046],[0.98,0.94,1.5,0.044]]'
    RB='[{"keys":["F_hair_04","F_hair_03"],"nocollide":true,"ld":0.9,"ad":0.95,"ang_k":0.6}]'
    flock ${LOCK:?LOCK} bash tools/m2_stg_run.sh $N b2 184.375 $T1 '{"over":{'"$B2OV"'},'"$COM"',"w":'$W',"h":'$H''"$XR"',"rb_over":'"$RB"',"pos_dump":"'$LR/${N}_pos.jsonl'","words_v4":{"method":"'$MT'"'"$X5"'}'"$XS"'}' | grep -a "rc=\|Trace\|Error\|LOG words_v4\|LOG bmcs" | cut -c1-900
    mkdir -p out/work/t06; [ -e $LRW/${N}_pos.jsonl ] && cp $LRW/${N}_pos.jsonl out/work/t06/ ; true ;;
  *) echo "still|talk|b2r"; exit 1 ;;
esac
