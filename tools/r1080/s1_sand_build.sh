#!/bin/bash
# [r1080 11-27] 1S の 1080 本番 v2（out/work/r1080/s1/s1r_v2）に「さらさら」の背景の降る字（tools/r1080/s1_sarasara.py、作者 OK の v3b・量 2 割減）を入れた版を作る。
#   2D は字の出る 3D の 405〜585（113.7〜121.1 秒）だけ S1_SAND=1 で描き直し、ほかは v2 の 2D をリンク → 撮影処理（v2 と同じ）→ 突き合わせ（v62j と、v2 と）→ 並べ（1S 全体＋前後、音つき）と ½ 速の寄り
# usage: bash tools/r1080/s1_sand_build.sh <出力 dir（新しい）> <並べ mp4（新しい）> <½ 速の寄り mp4（新しい）>
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
O=$1; PV=$2; SL=$3; test ! -e $O; test ! -e $PV; test ! -e $SL
V=out/work/r1080/s1/s1r_v2; WD=out/work/r1080/s1/s1r_v1/words
S1_SAND=1 S1R_SRC=$V/conte3d/conte S1R_WORDS=$WD S1R_RISE=out/work/r1080/s1/rise_v16 S22_LYD=$V/fin/lyd S1R_SPR_SRC=$WD/fuwa2irm_full-slam_shatter_x2/text \
  bash tools/r1080/s1_2d_run.sh $O/2dnew 1920 1080 405:586 8
mkdir -p $O/2d
for ((f=49; f<=771; f++)); do n=$(printf %04d $f); if [ $f -ge 405 ] && [ $f -le 585 ]; then s=$O/2dnew/f_$n.png; else s=$V/fin/2d/f_$n.png; fi; test -e $s; ln -s "$(realpath $s)" $O/2d/f_$n.png; done
mkdir -p $O/seq/F
python3 tools/fx1080.py apply $O/2d/f_%04d.png $O/seq/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 49 --out-start 2371 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
uv run -q --with pillow python3 tools/r1080/verify_png.py $O/seq/F
uv run -q --with pillow --with numpy python3 tools/r1080/parity.py $O/seq/F 2371 3094 out/tests/pa_full_v62j_rough.mp4 0 $O/parity_vs_v62j 2700,2740,2780,2810,2850
uv run -q --with pillow --with numpy python3 - $O/seq/F $V/fin/seq/F <<'PY' | tee $O/diff_vs_v2.txt
import sys, numpy as np
from PIL import Image
A, B = sys.argv[1], sys.argv[2]; ch = []
for g in range(2371, 3094):
    a = np.asarray(Image.open(f'{A}/f_{g:05d}.png').convert('RGB').resize((480, 270))).astype(int); b = np.asarray(Image.open(f'{B}/f_{g:05d}.png').convert('RGB').resize((480, 270))).astype(int)
    d = float(np.abs(a - b).mean())
    if d > 0.01: ch.append((g, round(d, 2)))
print('changed frames', len(ch), 'first', ch[:1], 'last', ch[-1:], 'max', max(ch, key=lambda x: x[1]) if ch else None)
print('changed g range', (ch[0][0], ch[-1][0]) if ch else None, ' = t', (round(ch[0][0] / 24, 2), round(ch[-1][0] / 24, 2)) if ch else None)
PY
F=$LM_FONT_LABEL
L(){ echo "drawtext=fontfile=$F:text='$1':x=8:y=6:fontsize=20:fontcolor=white:borderw=2:bordercolor=black"; }
# 並べ：1S 全体（2371〜3093）に前後 2 秒ずつ（v62j の 480 を伸ばした物で前後をつなぐ）。左 今（1080 本番 v2）／右 新
K=$O/cmp; mkdir -p $K/a $K/b
ffmpeg -v error -i out/tests/pa_full_v62j_rough.mp4 -vf "trim=start_frame=2323:end_frame=3142,setpts=PTS-STARTPTS,scale=960:540:flags=lanczos" -fps_mode passthrough -start_number 2323 $K/ctx_%05d.png
for ((g=2323; g<3142; g++)); do n=$(printf %05d $g)
  if [ $g -ge 2371 ] && [ $g -le 3093 ]; then ln -s "$(realpath $V/fin/seq/F/f_$n.png)" $K/a/f_$n.png; ln -s "$(realpath $O/seq/F/f_$n.png)" $K/b/f_$n.png
  else ln -s "$(realpath $K/ctx_$n.png)" $K/a/f_$n.png; ln -s "$(realpath $K/ctx_$n.png)" $K/b/f_$n.png; fi; done
ffmpeg -v error -framerate 24 -start_number 2323 -i $K/a/f_%05d.png -framerate 24 -start_number 2323 -i $K/b/f_%05d.png -i out/tests/pa_full_v62j_rough.mp4 -filter_complex \
"[0:v]scale=960:540:flags=lanczos,$(L '今（1080 本番 v2）')[a];[1:v]scale=960:540:flags=lanczos,$(L '新（さらさら v3b・2 割減）')[b];[a][b]hstack,drawtext=fontfile=$F:text='%{eif\:floor(t+96.79)\:d}.%{eif\:mod(floor((t+96.79)*100)\,100)\:d\:2} s':x=w-tw-8:y=h-th-6:fontsize=16:fontcolor=white:borderw=2:bordercolor=black[v];\
[2:a]atrim=start=96.791667:end=130.916667,asetpts=PTS-STARTPTS[au]" -map '[v]' -map '[au]' -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart $PV
# ½ 速の寄り：113.4〜121.2（2722〜2908）、1080 の等倍の x 160〜760・y 140〜680
ffmpeg -v error -framerate 24 -start_number 2722 -i $V/fin/seq/F/f_%05d.png -framerate 24 -start_number 2722 -i $O/seq/F/f_%05d.png -filter_complex \
"[0:v]trim=end_frame=187,crop=600:540:160:140,$(L '今')[a];[1:v]trim=end_frame=187,crop=600:540:160:140,$(L '新')[b];[a][b]hstack,setpts=2*PTS,drawtext=fontfile=$F:text='½ 速  %{eif\:floor(t*0.5+113.42)\:d}.%{eif\:mod(floor((t*0.5+113.42)*100)\,100)\:d\:2} s':x=w-tw-8:y=h-th-6:fontsize=16:fontcolor=white:borderw=2:bordercolor=black[v]" -map '[v]' -r 24 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart $SL
echo SAND_DONE
