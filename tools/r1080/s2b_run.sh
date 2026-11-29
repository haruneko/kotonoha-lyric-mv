#!/bin/bash
# [r1080 11-26] 2B（通し 4087〜4741）の 2D〜組みを 1 段ずつ（描画のキューの cpu2d から出す）。何も上書きしない（出力があれば止まる）。
#   作り：docs と tools/r1080/s2b_compose.py の説明（今の通し v62j の 2B＝sec2b v4 の 2D＋lyr2 の h3 の落とし＋sec2ab の組み、宵闇なし）。
#   2d   <D> <touch dir> <b2 dir> <歌詞 dir（a・p1〜p3）> [並列数]  → <D>/f2d、<D>/final/{text,ghost}（tools/r1080/sec2b_2d_r.py、1920×1080）
#        声の色の道筋は 480 で選んだ物（ROUTES）。色褪せの借り（4087〜4120）は 2A の 1080 の歌詞の層 out/work/r1080/s2a/lyr（＝480 の pa_fuwa2_full2_2af）
#   fall <D>  → <D>/lyr2_src（141.6＝f_0001 の 1080 の text：〜0689 は 2A の層、0690〜1344 は <D>/final/text、それ以降は透明）→ <D>/text_h3（tools/lyric_fall_up.py、s2ab_h3 の計画）
#   comp <D> <出力 seq dir>  → tools/r1080/s2b_compose.py
# usage: bash tools/r1080/s2b_run.sh 2d|fall|comp …
: "${LM_ROOT:?source lm_env.sh first}"
set -e; ROOT="$LM_ROOT"; cd $ROOT
ROUTES='[[4, 10, 0], [5, 2, 1], [7, 9, 6]]'      # tools/r1080/sec2b_2d_r.py を 480 で回した時の routes（tools/sec2b_2d.py v4 と同じ。画素一致を確かめた）
A2L=out/work/r1080/s2a/lyr
case $1 in
2d)
  D=$2; TD=$3; RD=$4; LY=$5; NP=${6:-4}
  [ -e $D/f2d ] && { echo "既にある $D/f2d"; exit 1; }; mkdir -p $D
  python3 -c "import json,sys;json.dump(dict(lyr=sys.argv[1],lyr_out=sys.argv[2],lyr_old=sys.argv[3]+'/',routes=json.loads(sys.argv[4])),open(sys.argv[5],'w'))" "$LY" "$ROOT/$D/final" "$A2L" "$ROUTES" $D/cfg2d.json
  G0=4087; G1=4742; n=$(( (G1 - G0 + NP - 1) / NP ))
  for i in $(seq 0 $((NP - 1))); do
    a=$((G0 + i * n)); b=$((a + n)); [ $b -gt $G1 ] && b=$G1
    S2B_W=1920 S2B_H=1080 S2B_RANGE=$a:$b uv run -q --with pillow --with numpy python3 tools/r1080/sec2b_2d_r.py $TD $RD out/work/sec2b/v4/pos.jsonl $D/f2d $D/cfg2d.json > $D/2d_$i.log 2>&1 &
  done
  wait; grep -h "Trace\|Error" $D/2d_*.log && exit 1
  echo "2d $(ls $D/f2d | wc -l) $(ls $D/final/text | wc -l) $(ls $D/final/ghost | wc -l)" ;;
fall)
  D=$2; [ -e $D/text_h3 ] && { echo "既にある $D/text_h3"; exit 1; }
  S=$D/lyr2_src; mkdir -p $S
  uv run -q --with pillow python3 -c "from PIL import Image;Image.new('RGBA',(1920,1080),(0,0,0,0)).save('$S/blank.png')"
  for f in $(seq 1 1360); do
    fn=$(printf f_%04d.png $f)
    if [ $f -le 689 ]; then src=$(realpath $A2L/text/$fn); elif [ $f -le 1344 ]; then src=$(realpath $D/final/text/$(printf f_%04d.png $((f - 689)))); else src=$(realpath $S/blank.png); fi
    test -e $src; ln -s $src $S/$fn
  done
  uv run -q --with pillow --with numpy --with scipy python3 tools/lyric_fall_up.py tools/v57_cfg/s2ab_h3.json out/work/lyfall_v57/lyr2_text_h3 $S $D/text_h3 v57 ${NP:-6} | grep -v "^LOG" | tail -3 ;;
comp)
  D=$2; O=$3
  uv run -q --with pillow --with numpy python3 tools/r1080/s2b_compose.py $D/f2d $D/final/ghost $D/text_h3 $O ;;
*) echo "2d|fall|comp"; exit 1 ;;
esac
