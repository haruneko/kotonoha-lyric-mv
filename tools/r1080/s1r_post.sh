#!/bin/bash
# [r1080 11-26 T03・T04・T14] 1 番サビの 1080 の層ができた後の組み（キューの cpu2d）：
#   1. 人物：tools/r1080/s1_3d_r.py merge（体＋眉 0.5、409〜578 は B の回）
#   2. 歌詞：fuwa2irm＝fuwa2_full に fuwa2ir を重ねた物（元と同じ。ハードリンク）、ほかの層はそのまま名前を合わせて並べる
#   3. 全コマを開けて確かめ（verify_png）→ tools/r1080/s1_final_1080.sh（歌詞の消し→2D→撮影処理→v62j と突き合わせ）
#   4. 検査：コマ打ちの割合・カメラ・proj の飛び・口の窓（tools/r1080/s1r_check.py）、flicker_check（新旧）、480 の並べ（tools/r1080/s1r_preview.sh）
# usage: bash tools/r1080/s1r_post.sh <A の 3D tag> <B の 3D tag> <歌詞 1080 の置き場（full・ir・irA・irA3・irBs2・irDs2）> <出力の頭（新しい dir）> <並べの mp4（新しい名前）>
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
TA=$1; TB=$2; WS=$3; O=$4; PV=$5
test ! -e $O; mkdir -p $O
UV="uv run -q --with pillow --with numpy --with scipy --with opencv-python-headless"
$UV python3 tools/r1080/s1_3d_r.py merge $TA $TB $O/conte3d
WD=$O/words; X=full-slam_shatter_x2
mkdir -p $WD/fuwa2irm_$X/text $WD/fuwa2irm_$X/ghost
for L in text ghost; do cp -l $WS/full/$L/f_*.png $WD/fuwa2irm_$X/$L/; cp -lf $WS/ir/$L/f_*.png $WD/fuwa2irm_$X/$L/; done
for k in irA irA3 irBs2 irDs2; do mkdir -p $WD/fuwa2${k}_$X; cp -rl $WS/$k/text $WD/fuwa2${k}_$X/; done
$UV python3 tools/r1080/verify_png.py $O/conte3d/conte $WD/fuwa2irm_$X/text $WD/fuwa2irm_$X/ghost $WD/fuwa2irA_$X/text $WD/fuwa2irA3_$X/text $WD/fuwa2irBs2_$X/text $WD/fuwa2irDs2_$X/text
bash tools/r1080/s1_final_1080.sh $O/fin $O/conte3d/conte $WD
$UV python3 tools/r1080/verify_png.py $O/fin/seq/F
C=$O/check; mkdir -p $C
OLD=out/work/sabi_conte/fa_v20b/conte; NEW=$O/conte3d/conte
$UV python3 tools/r1080/s1r_check.py koma $NEW/proj_anim.json $OLD/proj_anim.json > $C/koma.txt
$UV python3 tools/r1080/s1r_check.py cam $NEW/proj_anim.json $OLD/proj_anim.json > $C/cam.txt
$UV python3 tools/r1080/s1r_check.py proj2 $NEW/proj_anim.json $OLD/proj_anim.json $C/proj2 > $C/proj2.txt 2>&1 || true
$UV python3 tools/r1080/s1r_check.py mouth $NEW $NEW/proj_anim.json $OLD $OLD/proj_anim.json $C/mouth > $C/mouth.txt 2>&1 || true
$UV python3 tools/flicker_check.py $O/fin/seq/F $C/flicker_new --work-width 480 > $C/flicker_new.txt 2>&1 || true
$UV python3 tools/flicker_check.py out/tests/pa_full_v62j_rough.mp4 $C/flicker_old --work-width 480 --range 2371 3094 > $C/flicker_old.txt 2>&1 || true
bash tools/r1080/s1r_preview.sh $O/fin/seq/F $PV
echo POST_DONE
