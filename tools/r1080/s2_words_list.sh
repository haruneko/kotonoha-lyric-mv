#!/bin/bash
# [r1080 11-26 T09] 2 番サビの 2D が読む歌詞の層 6 つを、今の作り（cfg）のまま W×H で描く仕事をキューに出す。
#   cfg の出どころ：エージェントの記録（docs/rebuild_commands_v51.md §1-5 ほか）。2D が読むのは ROWS（s2v1-slam、text＋ghost）・ROWS_ND（s2v1nd-base）・
#   ONLY7（s2aragae_v8e・s2lyr7c2）・UP7（s2lyr7up）・REST7（s2lyr7rest）。s2v1-onlybig は読まれないので描かない。
# usage: bash tools/r1080/s2_words_list.sh <出力の置き場（新しい名前）> <W> <H> [owner]   例：… out/work/r1080/s2/words 1920 1080
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
BASE=$1; W=$2; H=$3; OWN=${4:-s2r_words}; R=tools/render_queue/rq; test ! -e $BASE
U='["2S30","2S31","2S32","2S33","2S34","2S35","2S40","2S41","2S42"]'
DEF='{"S1-1":-0.50,"S1-2":0.50}'
ARA=$(python3 tools/sabi2_v8_aragae_lay.py d)
sub() { local nm=$1 est=$2; shift 2; $R submit --name s2w_$(basename $BASE)_$nm --slot blender --prio 1 --est $est --owner $OWN --section 2S --out $BASE/$nm --guard $BASE/$nm/text --cmd "$(printf '%q ' bash tools/r1080/s2_words_r.sh $BASE $W $H "$@")"; }
sub s2v1-slam_shatter_x2 12 m2_stg_lyrics s2v1-slam_shatter_x2 '{"S1-1":[-0.35,-0.5],"S1-2":[0.40,-0.5],"S1-3":[-0.42,-0.3],"S1-4":[-0.40,-0.35]}' '[[197.6,227.7]]' '' 'text ghost'
sub s2v1nd-base 4 m2_stg_lyrics s2v1nd-base "$DEF" '[[198.0,200.8],[205.2,207.9]]' '{"drop_mat":["2S10","2S11","2S20","2S21","2S22","2S23"]}' text
sub s2aragae_v8e-onlybig_slam_shatter_x2 3 sabi2_aragae_stg s2aragae_v8e-onlybig_slam_shatter_x2 "$DEF" '[[198.0,200.4]]' "$ARA" text
sub s2lyr7c2-onlybig_slam_shatter_x2 3 sabi2_lyr7_stg s2lyr7c2-onlybig_slam_shatter_x2 "$DEF" '[[205.2,207.9]]' '{"bw_lyr7":1,"cam_fit":{"k":0.5735751295336787,"sx":-0.18754857512953363,"sy":-0.05805699481865286}}' text
sub s2lyr7up-slam_shatter_x2 6 sabi2_lyr7_stg s2lyr7up-slam_shatter_x2 "$DEF" '[[212.3,227.71]]' "{\"keep_mat\":$U}" text
sub s2lyr7rest-slam_shatter_x2 6 sabi2_lyr7_stg s2lyr7rest-slam_shatter_x2 "$DEF" '[[212.3,227.71]]' "{\"drop_mat\":$U}" text
