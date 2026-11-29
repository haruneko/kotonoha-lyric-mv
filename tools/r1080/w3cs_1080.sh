#!/bin/bash
# [r1080 11-27] 1A′ 頭 W3（6620〜6811）の 1080 を「りりせだけ 2 コマ（世界は毎コマ）」で組む。
#   s3v66W3_cs1080（tools/r1080/s3cs_blender.sh warp）→ tools/r1080/camstep_warp_dir.py（1 コマ 80 px＝480 の 20 px 超は s3v66W3_1080 の絵）
#   → tools/r1080/s3end_build.sh（BW＝ずらした conte、BA・PRE・S3RA＝カメラの見えも 2 コマの 3S out/work/r1080/s3cs、F8 は 1A′ 後半の 1080、NPROC=3）
# usage: bash tools/r1080/w3cs_1080.sh <OUTD（新しい）>
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; cd "$LM_ROOT"
D=$1; test ! -e $D
UVP="uv run -q --with pillow --with numpy --with opencv-python-headless python3"
WB=out/work/r1080/w3cs/s3v66W3_cs1080W/conte
test -e $WB || WARP_FB_PX=80 WARP_FB_DIR=out/work/sabi_conte/s3v66W3_1080/conte $UVP tools/r1080/camstep_warp_dir.py out/work/sabi_conte/s3v66W3_cs1080/conte $WB 1920 1080
$UVP tools/r1080/verify_png.py $WB
export RES=1080 OUTD=$D BW=$WB BA=out/work/r1080/s3cs/B/conte PRE=out/work/r1080/s3cs/comp S3RA=out/work/r1080/s3cs/A/conte SUF=_f8 SEAM_A1=out/work/r1080/a1r/r1080/seq/F8 NPROC=3
for s in bdir comp fxs3 seam seamraw tfx parity; do echo "== $s"; bash tools/r1080/s3end_build.sh $s; done
$UVP tools/r1080/verify_png.py $D/seq_f8/F
$UVP tools/flicker_check.py $D/seq_f8/F $D/flicker --work-width 480 > $D/flicker.txt 2>&1 || true
echo W3CS_DONE
