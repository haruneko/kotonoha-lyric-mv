#!/bin/bash
# [r1080 11-27] 間奏2（通しのコマ 5465〜5992）の 1080 を空 v4（tools/r1080/il2_sky_v4.py：空 B＋2S 星座 v7 の地図＋受け継ぐ星座）で組む。final_v4 は変えない。
#   gs：2D（1920×1080 の F_N.png）を 2 つに分けて描く（キューの別々の仕事。gs_a 5465〜5728、gs_b 5729〜5992）
#   seq：F_N.png を 1 本の連番へ（リンク）／fx：final_v4 と同じ fx（tools/fx1080.py、tools/r1080/s2_final_1080_v7.sh の fx と同じ引数）
#   cmp：final_v4 との差（480）／flicker：flicker_check（480 に縮めた動画）／luma：明るさの跳ね（L-2）
#   ctx：前後を入れた見本（5416〜6040、左＝今の本番 out/tests/pa_1080_final_v1.mp4、右＝新。2S 側は env S2N の連番（既定 final_v5、無ければ止まる）、音つき）。post（seq〜luma）とは別に走らせる
# usage: bash tools/r1080/il2sky_v4_build.sh <出力の頭（例 out/work/r1080/il2sky_v4）> <gs_a|gs_b|seq|fx|cmp|flicker|luma|ctx|post>   （post＝seq〜luma）
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
O=$1; ST=$2
UVP="uv run -q --with pillow --with numpy --with scipy python3"
ENVR="IL2R_W=1920 IL2R_H=1080 IL2_BACK=out/work/r1080/il2/b3c_cs NPROC=${NPROC:-4}"
REF=out/work/r1080/s2/final_v4/seq/F
NOW=out/tests/pa_1080_final_v1.mp4
step() { case $1 in
  gs_a) env $ENVR $UVP tools/r1080/il2_sky_v4.py $O/gs_a 5465 5728 > $O/gs_a.log 2>&1; ls $O/gs_a | wc -l ;;
  gs_b) env $ENVR $UVP tools/r1080/il2_sky_v4.py $O/gs_b 5729 5992 > $O/gs_b.log 2>&1; ls $O/gs_b | wc -l ;;
  seq) test ! -e $O/in; mkdir $O/in
    for n in $(seq 5465 5992); do s=$O/gs_a; [ $n -gt 5728 ] && s=$O/gs_b; ln -s $(realpath $s/F_$n.png) $O/in/c_$(printf %05d $n).png; done; ls $O/in | wc -l ;;
  fx) test ! -e $O/seq/F; mkdir -p $O/seq/F
    python3 tools/fx1080.py apply $O/in/c_%05d.png $O/seq/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 5465 --out-start 5465 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
    ls $O/seq/F | wc -l ;;
  cmp) $UVP - $O/seq/F $REF $O/cmp_v4.json <<'PY'
import sys, json, numpy as np
from PIL import Image
A, B, out = sys.argv[1:4]; r = {}
for n in range(5465, 5993):
    a = np.asarray(Image.open(f'{A}/f_{n:05d}.png').convert('RGB').resize((480, 270), Image.LANCZOS), float)
    b = np.asarray(Image.open(f'{B}/f_{n:05d}.png').convert('RGB').resize((480, 270), Image.LANCZOS), float)
    r[n] = round(float(np.abs(a - b).mean()), 3)
v = list(r.values()); json.dump(dict(per_frame=r, mean=float(np.mean(v)), max=float(np.max(v))), open(out, 'w'))
print('cmp final_v4 mean', round(float(np.mean(v)), 2), 'max', max(v))
PY
    ;;
  ctx) test ! -e $O/ctx; mkdir -p $O/ctx/new $O/ctx/now
    ffmpeg -v error -y -ss $(python3 -c "print(5416/24)") -i $NOW -frames:v 625 -vf scale=960:540:flags=lanczos -start_number 5416 $O/ctx/now/f_%05d.png
    S2N=${S2N:-out/work/r1080/s2/final_v5/seq/F}; test -e $S2N/f_05464.png
    for n in $(seq 5416 5464); do if [ -e $S2N/f_$(printf %05d $n).png ]; then ln -s $(realpath $S2N/f_$(printf %05d $n).png) $O/ctx/new/f_$(printf %05d $n).png; else ln -s $(realpath $O/ctx/now/f_$(printf %05d $n).png) $O/ctx/new/f_$(printf %05d $n).png; fi; done
    for n in $(seq 5465 5992); do ln -s $(realpath $O/seq/F/f_$(printf %05d $n).png) $O/ctx/new/f_$(printf %05d $n).png; done
    for n in $(seq 5993 6040); do ln -s $(realpath $O/ctx/now/f_$(printf %05d $n).png) $O/ctx/new/f_$(printf %05d $n).png; done
    S2SRC="2S（$(basename $(dirname $(dirname $S2N)))）"
    FONT=$LM_FONT_LABEL
    mkdir -p out/conte/il2_stars_more/v4
    ffmpeg -v error -y -framerate 24 -start_number 5416 -i $O/ctx/now/f_%05d.png -framerate 24 -start_number 5416 -i $O/ctx/new/f_%05d.png -ss $(python3 -c "print(5416/24)") -t $(python3 -c "print(625/24)") -i $NOW \
      -filter_complex "[0]scale=960:540,setsar=1,drawtext=fontfile=$FONT:text='いま（本番 v1）':fontcolor=white@0.85:fontsize=24:x=14:y=10[l];[1]scale=960:540,setsar=1,drawtext=fontfile=$FONT:text='新（〜5464 $S2SRC ／ 5465〜5992 間奏2 空 v4 ／ 5993〜 今の本番）':fontcolor=white@0.85:fontsize=20:x=14:y=10[r];[l][r]hstack,drawtext=fontfile=$FONT:text='F %{eif\:n+5416\:d}':fontcolor=white@0.6:fontsize=18:x=14:y=h-28[v]" \
      -map "[v]" -map 2:a -frames:v 625 -c:v libx264 -crf 17 -pix_fmt yuv420p -r 24 -c:a aac -b:a 192k out/conte/il2_stars_more/v4/$(basename $O)_ctx_5416_6040.mp4
    echo ctx done ;;
  flicker) ffmpeg -v error -y -framerate 24 -start_number 5465 -i $O/seq/F/f_%05d.png -vf scale=480:270:flags=lanczos -frames:v 528 -c:v libx264 -crf 12 -pix_fmt yuv420p $O/il2_1080to480.mp4
    uv run -q --with numpy --with opencv-python-headless --with pillow python3 tools/flicker_check.py $O/il2_1080to480.mp4 $O/flicker --verify 0 > $O/flicker.log 2>&1 || true; tail -n 3 $O/flicker.log ;;
  luma) if [ -n "${LM_LUMA_PY:-}" ]; then mkdir -p $O/luma; "$LM_LUMA_PY" "$LM_LUMA_SCRIPT" $O/il2_1080to480.mp4 $O/luma > /dev/null
    "$LM_LUMA_PY" -c "import json;r=json.load(open('$O/luma/luma_flash.json'));print('L-2 over3', r['over3'], 'rises', len(r['rises']))"; fi ;;
esac; }
if [ "$ST" = post ]; then for s in seq fx cmp flicker luma; do step $s; done; else step $ST; fi
