#!/bin/bash
# [r1080 11-27] 1S の頭 2371〜2420（98.79〜100.83 秒＝3D の 49〜98）を、Bメロ担当の rise の層（柱 pillar_layer・手前 front_layer）を外して、今の 1S（s1r_v3sand＝v2＋さらさら）と同じ作り・撮影処理で描く。
#   入りを 3S と同じ白飛びの奔流にする（作者 11-27）別の作業が、この上に奔流を重ねる。S1R_NOTAIL=1 を渡すと最後の箔（2D の tail_foils）も外す。
# usage: [S1R_NOTAIL=1] bash tools/r1080/s1_norise_entry.sh <出力 dir（新しい）>   → <出力>/2d/f_0049〜0098.png、<出力>/F/f_02371〜02420.png（fx 済み）
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
O=$1; test ! -e $O
V=out/work/r1080/s1/s1r_v2; WD=out/work/r1080/s1/s1r_v1/words
S1R_NORISE=1 S1R_SRC=$V/conte3d/conte S1R_WORDS=$WD S1R_RISE=out/work/r1080/s1/rise_v16 S22_LYD=$V/fin/lyd S1R_SPR_SRC=$WD/fuwa2irm_full-slam_shatter_x2/text \
  bash tools/r1080/s1_2d_run.sh $O/2d 1920 1080 49:99 8
mkdir -p $O/F
python3 tools/fx1080.py apply $O/2d/f_%04d.png $O/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 49 --out-start 2371 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
uv run -q --with pillow python3 tools/r1080/verify_png.py $O/F
echo NORISE_DONE $(ls $O/F | wc -l)
