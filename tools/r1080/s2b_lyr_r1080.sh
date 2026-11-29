#!/bin/bash
# [r1080 11-26] 2B の歌詞の層（tools/sec2b_lyr.sh の v2d と同じ EXTRA：並び OSF・win_shift WS・drop_mat／keep_mat）を、大きさと時刻の範囲を選んで描く。
#   描画の キュー（tools/render_queue/rq）から出す物：bl1／bl2 は取らない。出力は新しい名前（render_clip.sh は KEEP_DIR と Windows の一時置き場 <名前> を消す）。
#   v2d の WS は記録が無い。sec2b_lyr.sh の既定の WS（v2d を描く 40 秒前に書き換えた版）と同じとして、480 で 2 コマ描いて元の層と比べて確かめる（check）。
# usage: bash tools/r1080/s2b_lyr_r1080.sh <a_text|a_ghost|p1|p2|p3> <出力 dir（無いこと）> <名前（一時置き場、新しいこと）> <W> <H> [T0 T1（既定 170.29167 197.58333）]
: "${LM_ROOT:?source lm_env.sh first}"
set -e; ROOT="$LM_ROOT"; cd $ROOT
J=$1; O=$2; NM=$3; W=$4; H=$5; T0=${6:-170.29167}; T1=${7:-197.58333}
[ -e "$O" ] && { echo "既にある $O"; exit 1; }
export LY_FUWA=1 LY_CUSHION=1 WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION
OSF='"order":["A2-1","A2-2","A2-3","A2-4","B1-1","B1-2","B2-1","B2-2","B2-3","S1-1","S1-2","S1-3","S1-4"],"sub":{"A2-1":"2A-1","A2-2":"2A-2","A2-3":"2A-3","A2-4":"2A-4","B1-1":"2B1-1","B1-2":"2B1-2","B2-1":"2B2-1","B2-2":"2B2-2","B2-3":"2B2-3","S1-1":"2S-1","S1-2":"2S-2","S1-3":"2S-3","S1-4":"2S-4"}'
WS='"win_shift":{"A2-3":[-0.42,0.0],"B1-1":[0.47,-0.30],"B1-2":[0,0.35],"B2-1":[0.45,0.45],"B2-2":[0.55,0.1],"B2-3":[0.60,-0.32],"S1-1":[-0.5,0.0],"S1-2":[0.5,0.0],"S1-3":[0,-0.3],"S1-4":[-0.5,0.3]}'
P24='"2A40","2A41","2A42","2A43","2A44","2A45","2A46","2A47","2A48"'
P23='"2B230","2B231","2B232","2B233","2B234","2B235","2B236"'
case $J in
  a_text|a_ghost) L=${J#a_}; X="{\"plan\":1,\"layer\":\"$L\",\"samples\":8,$OSF,$WS,\"drop_mat\":[$P23,$P24]}" ;;
  p1|p2|p3) M=$(case $J in p1) echo '"2B230","2B231"';; p2) echo '"2B232","2B233"';; p3) echo '"2B234","2B235","2B236"';; esac)
     X="{\"plan\":1,\"layer\":\"text\",\"samples\":8,$OSF,$WS,\"keep_mat\":[$M]}" ;;
  *) echo "job?"; exit 1 ;;
esac
KEEP_DIR=$ROOT/$O EXTRA="$X" bash tools/render_clip.sh scenes/rest_lyrics.py out/tests/$NM.mp4 $T0 $T1 $W $H 24 2>&1 | grep -v INFO | tail -3
