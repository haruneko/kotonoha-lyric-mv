#!/bin/bash
# [r1080 11-26] 1 番サビの 1080 本番（作者 11-26：体もカメラの見えも 2 コマ打ちの「右」に決定）。キューの cpu2d から。
#   tools/r1080/s1_camstep_warp.py（1920x1080、1 コマ 20 px 超の振りは毎コマのカメラの絵 s1r_v1/conte3d へ）→ tools/r1080/s1_final_1080.sh（歌詞は s1r_v1/words と同じ 1080 の層）
#   → 突き合わせ（s1_final の中）・flicker_check・コマ打ちの割合
# usage: bash tools/r1080/s1r_cs2_1080_post.sh <A tag> <B tag> <出力 dir（新しい）>
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
TA=$1; TB=$2; O=$3; test ! -e $O
UV="uv run -q --with pillow --with numpy --with scipy --with opencv-python-headless"
WARP_FB_DIR=out/work/r1080/s1/s1r_v1/conte3d/conte $UV python3 tools/r1080/s1_camstep_warp.py $TA $TB $O/conte3d 1920 1080
$UV python3 tools/r1080/verify_png.py $O/conte3d/conte
bash tools/r1080/s1_final_1080.sh $O/fin $O/conte3d/conte out/work/r1080/s1/s1r_v1/words
$UV python3 tools/r1080/verify_png.py $O/fin/seq/F
C=$O/check; mkdir -p $C
$UV python3 tools/r1080/s1r_check.py koma $O/conte3d/conte/proj_anim.json > $C/koma.txt
$UV python3 tools/flicker_check.py $O/fin/seq/F $C/flicker --work-width 480 > $C/flicker.txt 2>&1 || true
echo POST_DONE
