#!/bin/bash
# [r1080 11-26] 3S（6143〜6619）の 1080 を「カメラの見えも 2 コマ」で組み直す（作者「りりせが出る場所全部」）。tools/r1080/s3_build.sh の comp・fx・parity の写しで、
#   人物の層だけ cam_step で描いた物（tools/r1080/s3cs_blender.sh）を tools/r1080/camstep_warp_dir.py でずらした物に替える。行・叩きつけ・奔流（5993〜6142）・置き場 xf480 は今の 1080（out/work/r1080/s3）を使う。
# usage: bash tools/r1080/s3cs_build.sh <出力 dir（新しい）>   （A＝s3v12_A_cs1080、B＝s3v16_B_cs1080 の後）
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; cd "$LM_ROOT"
D=$1; test ! -e $D; mkdir -p $D; S=out/work/r1080/s3
SLAM=sabi_words/s3v6bslam3r1080-onlybig_slam_shatter_x2
UVP="uv run -q --with pillow --with numpy --with scipy --with matplotlib --with opencv-python-headless python3"
WARP_FB_DIR=out/work/sabi_conte/s3v12_A_1080/conte $UVP tools/r1080/camstep_warp_dir.py out/work/sabi_conte/s3v12_A_cs1080/conte $D/A/conte 1920 1080
WARP_FB_DIR=out/work/sabi_conte/s3v16_B_1080/conte $UVP tools/r1080/camstep_warp_dir.py out/work/sabi_conte/s3v16_B_cs1080/conte $D/B/conte 1920 1080
$UVP tools/r1080/verify_png.py $D/A/conte $D/B/conte
S3R_W=1920 S3R_OUT=$D/comp S3R_A=$D/A/conte S3R_B=$D/B/conte S5_LINES=r1080/s3/lines S5_SLAM=$SLAM S3R_XF=$S/xf480.json NPROC=${NPROC:-6} bash tools/r1080/s3r/s3r_par.sh 6143 6619
L=$D/link; mkdir -p $L $D/seq/F
for ((n=5993; n<=6619; n++)); do
  if [ $n -lt 6143 ]; then s=$S/il2end/F/F_$n.png; else s=$D/comp/F_$n.png; fi
  test -e $s || { echo "無い $s"; exit 1; }; ln -s "$(realpath $s)" $L/s_$n.png; done
python3 tools/fx1080.py apply $L/s_%d.png $D/seq/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 5993 --out-start 5993 --set gmap_op=0.25
$UVP tools/r1080/verify_png.py $D/seq/F
uv run -q --with pillow --with numpy python3 tools/r1080/parity.py $D/seq/F 5993 6620 out/tests/pa_full_v62j_rough.mp4 0 $D/parity_vs_v62j 6000,6145,6180,6260,6300,6400,6450,6500,6560,6610
$UVP tools/flicker_check.py $D/seq/F $D/flicker --work-width 480 > $D/flicker.txt 2>&1 || true
echo BUILD_DONE
