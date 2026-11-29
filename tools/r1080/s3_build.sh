#!/bin/bash
# [r1080 11-26] 間奏2 の終わりの奔流（5993〜6142）と 3S（6143〜6619）の 1080 を組む。6620〜（3S の終わり〜1A′ の頭、v63/W3）は別の担当なので描かない。
#   今の通し（v62j）の作り：奔流＝tools/il2_end_torrent_v4.py v5（960→480）、3S＝tools/sabi3_rim59r.py（RIM_K 0.75、SKY_K 2.0）の comp、
#   どちらも tools/fx52_2s3s.py で一本の連番にして satsuei+gmap+grain（--set は最初の gmap_op=0.25 だけが効く）。
#   1080 は倍率版（tools/r1080/il2_end_torrent_r.py、tools/r1080/s3r/）に 1080 の層（tools/r1080/s3_blender.sh）を渡し、fx1080（粒は 270 の画素）で同じ設定。
# usage: bash tools/r1080/s3_build.sh lines|torrent|comp|fx|parity
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; cd "$LM_ROOT"
D=out/work/r1080/s3; mkdir -p $D
SLAM=sabi_words/s3v6bslam3r1080-onlybig_slam_shatter_x2
UVP="uv run -q --with pillow --with numpy --with scipy --with matplotlib python3"
case $1 in
  lines)      # 行の歌詞層：480 で決めた残す字・落ちる字の型を 1080 の層に写す
    $UVP tools/r1080/s3r/s3_lines_up.py out/work/sabi_words/s3d1lines2r1080-slam_shatter_x2/text $D/lines/s3d1lines2-slam_shatter_x2/text ;;
  torrent)    # 奔流 5993〜6142（1920 で描いて縮めない）
    O=$D/il2end; test ! -e $O; N=${NPROC:-6}; pids=()
    for ((a=5993; a<=6142; a+=25)); do b=$((a + 24)); [ $b -gt 6142 ] && b=6142
      TW=1920 OW=1920 S5_SLAM=$SLAM $UVP tools/r1080/il2_end_torrent_r.py $O $a $b > $D/il2end_$a.log 2>&1 & pids+=($!)
      if [ ${#pids[@]} -ge $N ]; then wait ${pids[0]}; pids=("${pids[@]:1}"); fi
    done; for p in "${pids[@]}"; do wait $p; done
    echo "torrent $(ls $O/F | wc -l)" ;;
  comp)       # 3S 6143〜6619
    S3R_W=1920 S3R_OUT=$D/comp S3R_A=out/work/sabi_conte/s3v12_A_1080/conte S3R_B=out/work/sabi_conte/s3v16_B_1080/conte \
      S5_LINES=r1080/s3/lines S5_SLAM=$SLAM S3R_XF=$D/xf480.json NPROC=${NPROC:-6} bash tools/r1080/s3r/s3r_par.sh 6143 6619 ;;
  fx)         # 5993〜6619 を一本の連番にして撮影処理（fx52 と同じ：satsuei+gmap+grain、効いていた gmap_op=0.25 だけ。粒は 270 の画素）
    L=$D/link; test ! -e $L; test ! -e $D/seq; mkdir -p $L $D/seq/F
    for ((n=5993; n<=6619; n++)); do
      if [ $n -lt 6143 ]; then s=$D/il2end/F/F_$n.png; else s=$D/comp/F_$n.png; fi
      test -e $s || { echo "無い $s"; exit 1; }; ln -s "$(realpath $s)" $L/s_$n.png; done
    python3 tools/fx1080.py apply $L/s_%d.png $D/seq/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 5993 --out-start 5993 --set gmap_op=0.25
    echo "fx $(ls $D/seq/F | wc -l)" ;;
  parity)
    mkdir -p out/conte/r1080_s3
    uv run -q --with pillow --with numpy python3 tools/r1080/parity.py $D/seq/F 5993 6620 out/tests/pa_full_v62j_rough.mp4 0 out/conte/r1080_s3/parity_vs_v62j 6000,6060,6110,6119,6130,6145,6180,6195,6260,6300,6400,6450,6470,6500,6560,6610 ;;
  *) echo "lines|torrent|comp|fx|parity"; exit 1 ;;
esac
