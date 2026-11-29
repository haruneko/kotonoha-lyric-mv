#!/bin/bash
# [r1080 11-26] 間奏1（v62j、通し 3094〜3409＝128.9〜142.1）を 1920×1080 の連番にする。今の通しの作り（tools/il1_v61i_post.sh full3）と同じ順：
#   2D（tools/r1080/il1_2d_r.py、元 tools/il1_v61i_2d.py の倍率つき）→ 撮影処理（tools/fx1080.py satsuei+gmap+grain、gmap_op=0.25、--base-h 270）
#   fx：元の il1_v61i_post.sh は `--set gmap_op=0.25 glow_thr=205` と書いているが、tools/fx.py は --set の直後の 1 つしか読まないので glow_thr は既定（225）のまま。
#     ここも gmap_op だけ渡す（480 で両方を試し、間奏1 では同じ画素だった＝205 を超える明るさが無い）。
#   2D は元と同じく 53 コマずつの 6 本に分ける（ほどける星の選びが各本の頭のコマのカメラで決まるので、分け方を元と同じにしないと星の選びが変わる）。
#   2A の頭 3410〜3431 のつなぎ（il1_v62j_join）は 2A の作業の物なのでここでは作らない。
# usage: tools/r1080/il1_r1080.sh [3D dir] [cam.json] [出力 dir]
#   既定：out/work/r1080/il1/full3（キューの il1_full3）、out/work/r1080/il1/full3_cam.json → out/work/r1080/il1/seq/{p2d/f_<F>.png, F/f_%05d.png}
: "${LM_ROOT:?source lm_env.sh first}"
set -e; ROOT="$LM_ROOT"; cd $ROOT
D3=${1:-out/work/r1080/il1/full3}; CAM=${2:-out/work/r1080/il1/full3_cam.json}; O=${3:-out/work/r1080/il1/seq}
test -f $D3/f_0011.png && test -f $D3/f_0326.png && test -f $CAM
test ! -e $O/F || { echo "exists $O/F"; exit 1; }
mkdir -p $O/p2d
export IL1R_W=${IL1R_W:-1920} IL1R_H=${IL1R_H:-1080}
t0=$(date +%s)
for a in 3094 3147 3200 3253 3306 3359; do b=$((a + 52)); [ $b -gt 3409 ] && b=3409
  uv run --with pillow --with numpy --with scipy python3 tools/r1080/il1_2d_r.py $D3 $CAM $O/p2d $a $b 2>&1 | grep -v Install | tail -1 &
done; wait
n=$(ls $O/p2d | grep -c '^f_3[0-9]*\.png$'); echo "2D frames $n ($(( $(date +%s) - t0 ))s)"; test $n -eq 316
mkdir -p $O/F
python3 tools/fx1080.py apply $O/p2d/f_%d.png $O/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 3094 --out-start 3094 --set gmap_op=0.25
n=$(ls $O/F | wc -l); echo "F frames $n ($(( $(date +%s) - t0 ))s)"; test $n -eq 316
