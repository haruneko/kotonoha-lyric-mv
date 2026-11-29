#!/bin/bash
# [r1080 11-26] 3S の終わり〜1A′ の頭（6620〜6811、v63g＝tools/v72_final.sh、作者 11-26 OK）の 1080 を組む。RES=480 は元（v63g）と画素が合うかの確かめ。
#   人物の層：6620〜6628 は 3S の B（K2）、6629〜 は W3（s3v66W3／s3v66W3_1080、tools/r1080/s3end_blender.sh）→ tools/r1080/s3end_bdir.py で一つの dir に繋ぐ
#   2D：tools/r1080/s3end_2d_r.py（3S の倍率版の塔 tools/r1080/s3r/ に v63g の直し：280.29 の段のなめらか化・句ごとに落とす歌詞 V67_PHV=2・間に の影 V67_SHK=間に:2.0）
#   つなぎ：tools/r1080/seam_3s_1ar_v8_r.py（v63g のつなぎ v8 の倍率版。1080 は TW=OW=1920）。白→紺→1A′（F8）。
#   撮影処理：tools/fx1080.py satsuei+gmap+grain（効くのは gmap_op=0.25 だけ、粒は 270 の画素）。v63g と同じく 6600 から一本で通す（6600〜6619 は 3S の comp で慣らし）。
#     奔流は 撮影処理前の 3S の上で作ったつなぎに掛け、6788〜6806 で fx 済みの 3S の上で作ったつなぎへまぜて移す（白→紺→F8 に 2 度掛けしない）。
#   1A′ の F8（6790〜）：1080 はまだ無い（T12、world_v61b の後）→ 480 の out/work/ending_hg2/F8 を伸ばす仮。SEAM_A1 で替える。
#   作り直しのための env：OUTD（作業 dir、既定 out/work/r1080/s3end/r$RES）、BW（W3 の conte、既定 s3v66W3／s3v66W3_1080。W3 を描き直したらその dir を渡し OUTD も新しく）、
#     [11-27 s1r1080] BA・PRE・S3RA（3S の B の conte・6600〜6619 の 3S の comp・3S の A の conte）も env で替えられる（「りりせだけ 2 コマ」の 3S out/work/r1080/s3cs を渡す時）
#     SUF（seam／seamraw／tfx／seq の出力名の後ろに付ける。F8 だけ差し替える時など：11-27 は 1A′ 後半の 1080 F8 で SUF=_f8 SEAM_A1=out/work/r1080/a1r/r1080/seq/F8）
# usage: RES=480|1080 [OUTD=… BW=… SUF=… SEAM_A1=…] bash tools/r1080/s3end_build.sh bdir|comp|fxs3|seam|seamraw|tfx|parity
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; cd "$LM_ROOT"
RES=${RES:-1080}; D=${OUTD:-out/work/r1080/s3end/r$RES}; SUF=${SUF:-}; mkdir -p $D
UVP="uv run -q --with pillow --with numpy --with scipy --with matplotlib python3"
if [ $RES = 480 ]; then W=480; BA=out/work/sabi_conte/s3v16_B/conte; BW=${BW:-out/work/sabi_conte/s3v66W3/conte}; PRE=out/work/sabi3_rim59r/comp; LN=(); TW=960
else W=1920; BA=${BA:-out/work/sabi_conte/s3v16_B_1080/conte}; BW=${BW:-out/work/sabi_conte/s3v66W3_1080/conte}; PRE=${PRE:-out/work/r1080/s3/comp}; TW=1920
  LN=(S5_LINES=r1080/s3/lines S5_SLAM=sabi_words/s3v6bslam3r1080-onlybig_slam_shatter_x2 S3R_A=${S3RA:-out/work/sabi_conte/s3v12_A_1080/conte}); fi
A1=${SEAM_A1:-out/work/ending_hg2/F8}
ENV2D=(S3R_W=$W S3END_B=$D/B S3R_XF=out/work/r1080/s3/xf480.json V67_SPOTS=out/work/sabi3_v70/spots.json V67_PHV=2 V67_SHK=間に:2.0 "${LN[@]}")
fxrun() {      # $1 入力の作り（関数名）、$2 最後のコマ、$3 出力 dir
  local L=$3.link; test ! -e $L; test ! -e $3; mkdir -p $L $3
  for ((n=6600; n<=$2; n++)); do ln -s "$(realpath $($1 $n))" $L/s_$n.png; done
  python3 tools/fx1080.py apply $L/s_%d.png $3/f_%05d.png satsuei+gmap+grain --base-h 270 --start 6600 --out-start 6600 --set gmap_op=0.25
  echo "fx $3 $(ls $3 | wc -l)"; }
src_s3() { if [ $1 -lt 6620 ]; then echo $PRE/F_$1.png; else echo $D/comp/F_$1.png; fi; }
src_raw() { if [ $1 -lt 6620 ]; then echo $PRE/F_$1.png; elif [ $1 -lt 6629 ]; then echo $D/comp/F_$1.png; else echo $D/seamraw$SUF/F_$1.png; fi; }
case $1 in
  bdir) python3 tools/r1080/s3end_bdir.py $BA $BW $D/B ;;
  comp) [ -n "${RESUME:-}" ] || test ! -e $D/comp; N=${NPROC:-3}; pids=()      # 1080 は 1 本 3〜5 GB（16 GB で 3 本まで。11-26 に 9 本で OOM）。RESUME=1 で足りないコマだけ
    env "${ENV2D[@]}" S3R_OUT=$D/comp $UVP tools/r1080/s3end_2d_r.py 6620 6628 > $D/comp_head.log 2>&1 & pids+=($!)
    if [ $RES = 480 ]; then env "${ENV2D[@]}" S3R_OUT=$D/comp $UVP tools/r1080/s3end_2d_r.py 6629 6809 > $D/comp_6629.log 2>&1 & pids+=($!)
    else STEP=$(( (6809 - 6629 + N) / N ))
      for ((a=6629; a<=6809; a+=STEP)); do b=$((a + STEP - 1)); [ $b -gt 6809 ] && b=6809
        env "${ENV2D[@]}" S3R_OUT=$D/comp $UVP tools/r1080/s3end_2d_r.py $a $b > $D/comp_$a.log 2>&1 & pids+=($!); done; fi
    rc=0; for p in "${pids[@]}"; do wait $p || rc=1; done; grep -l Traceback $D/comp_*.log && exit 1 || true
    echo "comp $(ls $D/comp | wc -l)"; [ $(ls $D/comp | wc -l) -ge 190 ] || { echo "comp が足りない"; exit 1; } ;;
  fxs3) [ $(ls $D/comp | wc -l) -ge 190 ] || { echo "comp が足りない"; exit 1; }; fxrun src_s3 6809 $D/fxs3 ;;      # 白へのまぜ先（fx 済みの 3S の上のつなぎ）用
  seam|seamraw) if [ $1 = seam ]; then S3=$D/fxs3; O=$D/seam$SUF; else S3=$D/comp; O=$D/seamraw$SUF; fi; test ! -e $O
    if [ $1 = seam ]; then mkdir -p $D/fxs3F; for ((n=6629; n<=6809; n++)); do ln -sf "$(realpath $D/fxs3/f_$(printf %05d $n).png)" $D/fxs3F/F_$n.png; done; S3=$D/fxs3F; fi
    N=${NPROC:-6}; pids=(); STEP=$(( (6811 - 6629 + N) / N ))
    for ((a=6629; a<=6811; a+=STEP)); do b=$((a + STEP - 1)); [ $b -gt 6811 ] && b=6811
      TW=$TW OW=$W SEAM_T0=276.21 SEAM_S3=$S3 SEAM_A1=$A1 $UVP tools/r1080/seam_3s_1ar_v8_r.py $O $a $b > $O.$a.log 2>&1 & pids+=($!); done
    rc=0; for p in "${pids[@]}"; do wait $p || rc=1; done; [ $rc = 0 ] || { tail -3 $O.*.log; exit 1; }
    echo "$1 $(ls $O | wc -l)" ;;
  tfx) fxrun src_raw 6811 $D/tfx$SUF
    O=$D/seq$SUF/F; test ! -e $O; mkdir -p $O
    $UVP - $D $O $SUF <<'PY'
import sys
from PIL import Image
D, O = sys.argv[1], sys.argv[2]; S = sys.argv[3] if len(sys.argv) > 3 else ''
for n in range(6620, 6812):
    a = Image.open(f'{D}/tfx{S}/f_{n:05d}.png').convert('RGB')
    if n >= 6629:
        b = Image.open(f'{D}/seam{S}/F_{n}.png').convert('RGB'); w = min(1.0, max(0.0, (n - 6788) / 18)); a = Image.blend(a, b, w)
    a.save(f'{O}/f_{n:05d}.png')
PY
    echo "seq $(ls $O | wc -l)" ;;
  parity) mkdir -p out/conte/r1080_s3end
    uv run -q --with pillow --with numpy python3 tools/r1080/parity.py $D/seq$SUF/F 6620 6812 out/tests/pa_full_v63g_rough.mp4 0 out/conte/r1080_s3end/parity${RES}${SUF}_vs_v63g 6625,6640,6660,6680,6700,6720,6735,6750,6765,6780,6795,6805,6811 ;;
  *) echo "bdir|comp|fxs3|seam|seamraw|tfx|parity"; exit 1 ;;
esac
