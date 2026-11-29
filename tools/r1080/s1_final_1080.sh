#!/bin/bash
# [r1080 11-26] 1 番サビ（通し 2371〜3093）の 1080 の本番：T03（人物）・T04（歌詞）の 1080 の層ができてから、キューの cpu2d で回す。
#   1. tools/r1080/s1_lyr_up.py：1080 の fuwa2irm・fuwa2irBs2 の text から落ちる字を消した層（S22_LYD の形）
#   2. tools/r1080/s1_2d_run.sh 1920 1080：2D（人物・歌詞・空・彩り）。入力は下の環境で 1080 の層へ
#   3. tools/fx1080.py：撮影処理（今の通し＝tools/splice_v35.py s1seg と同じ設定、粒は 270 の画素）
#   4. tools/r1080/parity.py：480 に縮めて通し v62j と比べる
# usage: bash tools/r1080/s1_final_1080.sh <出力の頭（新しい dir）> <人物の連番 dir（proj_anim.json つき 1920x1080）> <sabi_words の 1080 の置き場（fuwa2irm_full-slam_shatter_x2／fuwa2irBs2_…／fuwa2irDs2_… の {text,ghost}）>
#   例：bash tools/r1080/s1_final_1080.sh out/work/r1080/s1/v1 out/work/sabi_conte/fa_v20b_1080/conte out/work/sabi_words_1080
#   Bメロ担当の rise の層は out/work/r1080/s1/rise_v16（add＝fr_rise_v16_a_1080、front_rgba_amber＝fr_rise_v16_fr_1080 を琥珀寄せ）
#   段の持ち主（lyown_v17c）と置き場（lyplace.json）は 960 で決めた物を伸ばして使う（字の切り分けを 1080 で測り直さない）
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
O=$1; SRC=$2; WD=$3
test ! -e $O; test -e $SRC/proj_anim.json; test -d $WD/fuwa2irm_full-slam_shatter_x2/text; test -d out/work/r1080/s1/rise_v16/add/; test -d out/work/r1080/s1/rise_v16/front_rgba_amber
mkdir -p $O
uv run --with pillow --with numpy --with scipy python3 tools/r1080/s1_lyr_up.py $WD/fuwa2irm_full-slam_shatter_x2/text $WD/fuwa2irBs2_full-slam_shatter_x2/text $O/lyd 4
S1R_SRC=$SRC S1R_WORDS=$WD S1R_RISE=out/work/r1080/s1/rise_v16 S22_LYD=$O/lyd S1R_SPR_SRC=$WD/fuwa2irm_full-slam_shatter_x2/text \
  bash tools/r1080/s1_2d_run.sh $O/2d 1920 1080 49:772 8
mkdir -p $O/seq/F
python3 tools/fx1080.py apply $O/2d/f_%04d.png $O/seq/F/f_%05d.png satsuei+gmap+grain --base-h 270 --start 49 --out-start 2371 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
uv run --with pillow --with numpy python3 tools/r1080/parity.py $O/seq/F 2371 3094 out/tests/pa_full_v62j_rough.mp4 0 $O/parity_vs_v62j 2380,2400,2450,2550,2700,2850,2950,3000,3050,3080
