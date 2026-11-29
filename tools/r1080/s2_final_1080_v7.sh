#!/bin/bash
# [2S 星座 v7 11-27] 2 番サビ＋間奏2（通しのコマ 4742〜5992）の 1080 を、言葉の星座 v7（作者 11-27「よい。灯ってるのは琥珀色中心にね、灰の星座は暗くて見えないので見えるように」）で組み直す。
# tools/r1080/s2_final_1080.sh の写し（元は変えない）。違い：
#   - 2D は tools/r1080/s2c_v7_still.py（s2_c16_r.py・s2_c7_r.py と同じ直しを当ててから、今の端の字・声の色の連鎖の線を外し、星座の空 tools/r1080/s2_constellation_v7.py を描く）。
#     カット 7 は今の端の字から生まれる色の星（ROWS の 'g'）と剥がれの時刻（GREL）も外す（帯から生まれる星は残す）。置き方の記録は今の 960 の物（空のかけら・行の置き場など）。
#     K＝1 で差し替えなし（DRAWER=off）は今の 1080 と画素まで一致（11-27 確かめ済み：通し 4911・5367）。
#   - 11-27 作者「左下に消した星座の彩りがのこってて唐突に現れる」：カット 7 の歌詞の塊から昇る白い粒（LMOTE、224.45〜227.0）を外す（s2c_v7_still.py の中。「う」の 2 粒は残す）。
#     ほかの 2S の色の元（今の端の字・声の色の連鎖の線・端の字から生まれる色の星 ROWS 'g'・剥がれの時刻 GREL）も外してある。帯の崩れから生まれる星（ROWS 'b'）・崩れの粒・帯の灰の字は残す。
#   - 間奏2（5465〜5992）は今の final_v4 と同じ out/work/r1080/il2s2gc_cs/gs（間奏2 の担当が新しい物を出すまで）。
#   - 突き合わせは final_v4 との差（480）、チラつき（flicker_check）、明るさの跳ね（luma_flash、L-2）。
#   - 11-27（v7b）：剥がれた星は剥がれた時の画の位置から画の上で昇る（スワイプ・振り上げで空と一緒に下がって左下から湧かない）。剥がれた時に画に見えていた星だけ。
#     2S の頭の 2B の字の残し（join2b）はやめる（作者が A を選び、2B が自分で字を消す）：joined＝pre（JOIN=1 で今まで通り）。
#     REUSE_C16=<dir> でカット 1〜6 の 2D を流用（剥がれの直しはカット 7 だけ）。
# usage: bash tools/r1080/s2_final_1080_v7.sh <出力の頭（新しい dir）> [c16|c7|join|seq|fx|cmp|flicker|luma|all]
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
O=$1; ST=${2:-all}
UVP="uv run -q --with pillow --with numpy --with scipy python3"
IL2=out/work/r1080/il2s2gc_cs/gs
J2B=${JOIN2B_SRC:-$PWD/out/work/r1080/s2b/seq_t06/F/f_04741.png}
REF=out/work/r1080/s2/final_v4/seq/F
mkdir -p $O
step() { case $1 in
  c16) test ! -e $O/c16; if [ -n "$REUSE_C16" ]; then ln -s $(realpath $REUSE_C16) $O/c16; ls $O/c16/ | grep -c '^f_'; return; fi; NPROC=${NPROC:-6} $UVP tools/r1080/s2c_v7_still.py 1080 4742:5269 $PWD/$O/c16 - x v7 > $O/c16.log 2>&1; ls $O/c16 | grep -c '^f_' ;;
  c7) test ! -e $O/c7; NPROC=${NPROC:-5} $UVP tools/r1080/s2c_v7_still.py 1080 5270:5464 $PWD/$O/c7 - x v7 > $O/c7.log 2>&1; ls $O/c7 | grep -c '^f_' ;;
  join) test ! -e $O/joined; mkdir $O/pre
    for n in $(seq 4742 5269); do ln -s $(realpath $O/c16/f_$n.png) $O/pre/f_$(printf %04d $((n - 4741))).png; done
    for n in $(seq 5270 5464); do ln -s $(realpath $O/c7/f_$n.png) $O/pre/f_$(printf %04d $((n - 4741))).png; done
    if [ "${JOIN:-0}" = 1 ]; then S2R_W=1920 S2R_H=1080 JOIN2B_SRC=$J2B $UVP tools/r1080/sabi2_v19b_join2b_r.py $O/pre $O/joined | tail -1
    else mkdir $O/joined; for f in $O/pre/f_*.png; do ln -s $(realpath $f) $O/joined/$(basename $f); done; ls $O/joined | wc -l; fi ;;
  seq) test ! -e $O/in; mkdir $O/in
    for n in $(seq 4742 5464); do ln -s $(realpath $O/joined/f_$(printf %04d $((n - 4741))).png) $O/in/c_$(printf %05d $n).png; done
    for n in $(seq 5465 5992); do if [ -n "$IL2_IN" ]; then ln -s $(realpath $IL2_IN/c_$(printf %05d $n).png) $O/in/c_$(printf %05d $n).png; else ln -s $(realpath $IL2/F_$n.png) $O/in/c_$(printf %05d $n).png; fi; done      # IL2_IN＝間奏2 の担当の fx 前の連番（c_NNNNN.png）
    ls $O/in | wc -l ;;
  fx) test ! -e $O/seq/F; mkdir -p $O/seq/F
    python3 tools/fx1080.py apply $O/in/c_%05d.png $O/seq/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 4742 --out-start 4742 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
    ls $O/seq/F | wc -l ;;
  cmp)   # final_v4 との差（480 に縮めて、コマごとの平均の差）
    $UVP - $O/seq/F $REF $O/cmp_v4.json <<'PY'
import sys, json, numpy as np
from PIL import Image
A, B, out = sys.argv[1:4]; r = {}
for n in range(4742, 5993):
    a = np.asarray(Image.open(f'{A}/f_{n:05d}.png').convert('RGB').resize((480, 270), Image.LANCZOS), float)
    b = np.asarray(Image.open(f'{B}/f_{n:05d}.png').convert('RGB').resize((480, 270), Image.LANCZOS), float)
    r[n] = round(float(np.abs(a - b).mean()), 3)
s2 = [r[n] for n in range(4742, 5465)]; il = [r[n] for n in range(5465, 5993)]
json.dump(dict(per_frame=r, s2_mean=float(np.mean(s2)), s2_max=float(np.max(s2)), il2_max=float(np.max(il))), open(out, 'w'))
print('cmp 2S mean', round(float(np.mean(s2)), 2), 'max', max(s2), '間奏2 max', max(il))
PY
    ;;
  flicker) ffmpeg -v error -y -framerate 24 -start_number 4742 -i $O/seq/F/f_%05d.png -vf scale=480:270:flags=lanczos -frames:v 1251 -c:v libx264 -crf 12 -pix_fmt yuv420p $O/s2il2_1080to480.mp4
    uv run -q --with numpy --with opencv-python-headless --with pillow python3 tools/flicker_check.py $O/s2il2_1080to480.mp4 $O/flicker --verify 0 > $O/flicker.log 2>&1 || true; tail -n 3 $O/flicker.log ;;
  luma) if [ -n "${LM_LUMA_PY:-}" ]; then mkdir -p $O/luma; "$LM_LUMA_PY" "$LM_LUMA_SCRIPT" $O/s2il2_1080to480.mp4 $O/luma > /dev/null
    "$LM_LUMA_PY" -c "import json;r=json.load(open('$O/luma/luma_flash.json'));print('L-2 over3', r['over3'], 'rises', len(r['rises']))"; fi ;;
esac; }
if [ "$ST" = all ]; then for s in c16 c7 join seq fx cmp flicker luma; do step $s; done; else step $ST; fi
