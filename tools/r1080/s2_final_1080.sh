#!/bin/bash
# [r1080 11-26] 2 番サビ＋間奏2（通しのコマ 4742〜5992）の 1080 の本番。作者 11-26：新しい空（字の星＋世界に固定の大円）、2S→間奏2 のつなぎ OK、人物は「カメラも 2 コマ打ち」。
#   入力（キューで描いた物）：
#     人物：out/work/r1080/s2/3d/cs_warp（tools/r1080/s2_camstep_warp.py、1920×1080、カット 7 は _c7top の 1920×1560）
#     歌詞：out/work/r1080/s2/words（tools/r1080/s2_words_list.sh 1920 1080）→ 落ちる字：tools/r1080/s2_lyfall_up.py → $O/lyfall
#     間奏2：out/work/r1080/il2s2gc_cs/gs（tools/r1080/il2_gs_r_s2gc.py、後ろ頭は tools/r1080/il2_back3_camstep.py の b3c_cs）
#     2B の最後のコマ（2S の頭に残す字）：JOIN2B_SRC（既定 out/work/r1080/s2b/b2r480/seq/F/f_04741.png＝今ある 2B の 1080。2B の本番ができたら差し替え）
#   1. 2D：tools/r1080/s2_c16_r.py（1〜528）・s2_c7_r.py（5270〜5464）を 1920×1080 で。置き方は 960 の記録（layout_960.pkl・plan960.pkl）
#   2. tools/r1080/sabi2_v19b_join2b_r.py（2B の終わりの字）
#   3. 撮影処理：tools/fx1080.py を 2S＋間奏2 の一本（4742〜5992）に。設定は今の通しと同じ効き方（fx52：--set gmap_op=0.25 glow_thr=240 diff_op=0.18 ＝ 効くのは gmap_op だけ）、粒は 270 の画素（--base-h 270＝今の 2S・間奏2 の見えを決めた 480 の作業）
#   4. 検査：480 に縮めて 480 の見本（out/conte/s2_sky_decide/s2il2_gc_v2_only.mp4＝作者 OK の新しい空）と比べる（tools/r1080/parity.py）、チラつき（tools/flicker_check.py）
# usage: bash tools/r1080/s2_final_1080.sh <出力の頭（新しい dir）> [lyfall|c16|c7|join|seq|fx|parity|flicker|all]
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
O=$1; ST=${2:-all}
UVP="uv run -q --with pillow --with numpy --with scipy python3"
WP=$PWD/${S2_WARP:-out/work/r1080/s2/3d/cs_warp};      # 人物の組み（S2_WARP で替える。11-27：口の直しを外した cs_warp2）
 WD=$PWD/out/work/r1080/s2/words; IL2=out/work/r1080/il2s2gc_cs/gs
J2B=${JOIN2B_SRC:-$PWD/out/work/r1080/s2b/b2r480/seq/F/f_04741.png}
REF480=out/conte/s2_sky_decide/s2il2_gc_v2_only.mp4
mkdir -p $O
step() { case $1 in
  lyfall) test ! -e $O/lyfall; $UVP tools/r1080/s2_lyfall_up.py $WD $O/lyfall ;;
  c16) test ! -e $O/c16; S2R_W=1920 S2R_H=1080 S2R_SRC=$WP/conte S2R_WORDS=$WD LFH_DIR=$PWD/$O/lyfall NPROC=${NPROC:-6} $UVP tools/r1080/s2_c16_r.py $PWD/$O/c16 1 528 > $O/c16.log 2>&1; ls $O/c16 | grep -c '^f_' ;;
  c7) test ! -e $O/c7; S2R_W=1920 S2R_H=1080 S2R_SRC7=$WP/conte S2R_C7TOP=${WP}_c7top/conte S2R_WORDS=$WD LFH_DIR=$PWD/$O/lyfall S2R_PLAN=$PWD/out/work/r1080/s2c7_plan/plan960.pkl NPROC=${NPROC:-5} \
        $UVP tools/r1080/s2_c7_r.py $PWD/$O/c7 5270 5464 > $O/c7.log 2>&1; ls $O/c7 | grep -c '^f_' ;;
  join) test ! -e $O/joined; mkdir $O/pre
    for f in $(seq 1 528); do ln -s $(realpath $O/c16/f_$(printf %04d $f).png) $O/pre/; done
    for f in $(seq 529 723); do ln -s $(realpath $O/c7/f_$(printf %04d $f).png) $O/pre/; done
    S2R_W=1920 S2R_H=1080 JOIN2B_SRC=$J2B $UVP tools/r1080/sabi2_v19b_join2b_r.py $O/pre $O/joined | tail -1 ;;
  seq) test ! -e $O/in; mkdir $O/in      # 2S＋間奏2 を一本の連番に（通しのコマ番号）
    for n in $(seq 4742 5464); do ln -s $(realpath $O/joined/f_$(printf %04d $((n - 4741))).png) $O/in/c_$(printf %05d $n).png; done
    for n in $(seq 5465 5992); do ln -s $(realpath $IL2/F_$n.png) $O/in/c_$(printf %05d $n).png; done
    ls $O/in | wc -l ;;
  fx) test ! -e $O/seq/F; mkdir -p $O/seq/F
    python3 tools/fx1080.py apply $O/in/c_%05d.png $O/seq/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 4742 --out-start 4742 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
    ls $O/seq/F | wc -l ;;
  parity) ffmpeg -v error -y -i $REF480 -c:v libx264 -crf 12 -an $O/ref480.mp4
    uv run --with pillow --with numpy python3 tools/r1080/parity.py $O/seq/F 4742 5993 $O/ref480.mp4 4742 $O/parity_vs_480 4750,4800,4900,5000,5100,5200,5280,5330,5370,5420,5460,5470,5560,5640,5700,5800,5900,5985 ;;
  flicker)   # 1080 を 480 に縮めた動画と、480 の見本の両方を測って比べる（コマ番号は 0＝4742）
    ffmpeg -v error -y -framerate 24 -start_number 4742 -i $O/seq/F/f_%05d.png -vf scale=480:270:flags=lanczos -frames:v 1251 -c:v libx264 -crf 12 -pix_fmt yuv420p $O/s2il2_1080to480.mp4
    for x in s2il2_1080to480:$O/s2il2_1080to480.mp4 ref480:$O/ref480.mp4; do
      uv run -q --with numpy --with opencv-python-headless --with pillow python3 tools/flicker_check.py ${x#*:} $O/flicker_${x%%:*} --verify 0 > $O/flicker_${x%%:*}.log 2>&1 || true; tail -n 3 $O/flicker_${x%%:*}.log; done ;;
esac; }
if [ "$ST" = all ]; then for s in lyfall c16 c7 join seq fx parity flicker; do step $s; done; else step $ST; fi
