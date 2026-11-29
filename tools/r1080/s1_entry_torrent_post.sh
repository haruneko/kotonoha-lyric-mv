#!/bin/bash
# [11-27] 1S の入りを言葉の奔流＋白飛びに（作者 11-27「一サビとニサビの入…ラスサビの入りと同じ言葉の奔流」「暗転はいれないで」「白飛びで良さそう」）。
#   握る手を昇る箔なし（claspnr、pillar・rise_all・2 版目の彩りなし）で描き直した物を warp → Bメロの組み（手前の箔の層なし、touch・nod は cs1080a、talk は宙の句 v4 の wv4_1080a）
#   → 奔流（entry_torrent_r.py、着地 L＝100.67、白 99.06〜100.51、叩きつけ「歌えよ！」99.66〜）を 2269〜2415 に重ねる。下地は 〜2370＝Bメロ、2371〜＝箔の層なしの 1S（S1NR）。
#   出す物：<O>/out_B/F（1704〜2370）、<O>/out_1S_head/F（2371〜2415）、並べ（720p、30 MB 未満、音つき、90〜106 s、今＝通し v2｜新）、L-2 と flicker の検査
# usage: S1NR=<箔の層なしの 1S の連番 dir（f_%05d、撮影処理の後）> S1FIN=<今の 1S の連番 dir（2416〜 の並べ用）> bash tools/r1080/s1_entry_torrent_post.sh <tag> <出力 dir（新しい）>
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
TAG=$1; O=$2; test ! -e $O; mkdir -p $O; test -e $S1NR/f_02371.png; test -e $S1NR/f_02415.png
CS=out/work/r1080/bm/cs1080a; WV=out/work/r1080/bm/wv4_1080a
uv run -q --with opencv-python-headless --with numpy python3 tools/r1080/bm_camstep_warp.py out/work/m2s/fr_claspnr_bmcs$TAG $O/cs_clasp 1920 1080
BMCS_NOFRONT=clasp BM_TEXT=out/work/r1080/bm/bm_text_h2k python3 tools/r1080/bm_camstep_compose.py $O/bmseq $CS/cs_touch $WV/cs_talk $CS/cs_nod $O/cs_clasp
python3 -c "import json,sys;json.dump(dict(L=100.67,base=[[1704,2370,sys.argv[1]+'/f_%05d.png'],[2371,3093,sys.argv[2]+'/f_%05d.png']],slam=dict(dir='out/work/r1080/s1/s1r_v1/words/fuwa2irm_full-slam_shatter_x2/text',t0=43.82,**{'from':99.66}),seed=1),open(sys.argv[3],'w'))" $O/bmseq/F $S1NR $O/torrent.json
for r in 2269:2318 2319:2368 2369:2415; do uv run -q --with pillow --with numpy --with scipy python3 tools/r1080/entry_torrent_r.py $O/torrent.json $O/torrent ${r%:*} ${r#*:} > $O/torrent_${r%:*}.log 2>&1 & done; wait
grep -h "Trace\|Error" $O/torrent_*.log && exit 1
mkdir -p $O/out_B/F $O/out_1S_head/F
for n in $(seq 1704 2370); do if [ $n -ge 2269 ]; then s=$O/torrent/f_$(printf %05d $n).png; else s=$O/bmseq/F/f_$(printf %05d $n).png; fi; ln -s $(realpath $s) $O/out_B/F/f_$(printf %05d $n).png; done
for n in $(seq 2371 2415); do ln -s $(realpath $O/torrent/f_$(printf %05d $n).png) $O/out_1S_head/F/f_$(printf %05d $n).png; done
mkdir -p $O/new; for n in $(seq 2160 2544); do if [ $n -le 2370 ]; then s=$O/out_B/F; elif [ $n -le 2415 ]; then s=$O/out_1S_head/F; else s=${S1FIN:-$S1NR}; fi; ln -s $(realpath $s/f_$(printf %05d $n).png) $O/new/f_$(printf %05d $n).png; done
FIN=${FIN:-out/tests/pa_1080_final_v2.mp4}; [ -e $FIN ] || FIN=out/tests/pa_1080_final_v1.mp4
V=out/conte/entry_torrent; F=$LM_FONT_LABEL
L(){ echo "drawtext=fontfile=$F:text='$1':x=8:y=6:fontsize=16:fontcolor=white:borderw=2:bordercolor=black"; }
ffmpeg -v error -ss 90.0 -t 16.0 -i $FIN -framerate 24 -start_number 2160 -i $O/new/f_%05d.png -ss 90.0 -t 16.0 -i assets/kotonoha_master_20261126.wav -filter_complex \
 "[0:v]fps=24,setpts=N/24/TB,scale=640:360:flags=lanczos,$(L '今')[a];[1:v]setpts=N/24/TB,scale=640:360:flags=lanczos,$(L '新：言葉の奔流＋白飛び（昇る箔なし）')[b];[a][b]hstack=2,drawtext=fontfile=$F:text='%{eif\:floor(t+90)\:d}.%{eif\:mod(floor((t+90)*100)\,100)\:d\:2} s':x=w-tw-6:y=h-th-6:fontsize=14:fontcolor=white:borderw=2:bordercolor=black[v]" \
 -map '[v]' -map 2:a -c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -c:a aac -b:a 160k -shortest -movflags +faststart $V/entry1S_torrent_720p_$TAG.mp4
ffmpeg -v error -framerate 24 -start_number 2160 -i $O/new/f_%05d.png -frames:v 385 -vf scale=480:270:flags=lanczos -c:v libx264 -crf 12 -pix_fmt yuv420p $O/new_480.mp4
if [ -n "${LM_LUMA_PY:-}" ]; then "$LM_LUMA_PY" "$LM_LUMA_SCRIPT" $O/new_480.mp4 $O/luma > /dev/null; "$LM_LUMA_PY" -c "import json;r=json.load(open('$O/luma/luma_flash.json'));print('L-2 over3', r['over3'], 'rises', len(r['rises']))"; fi
uv run -q --with numpy --with opencv-python-headless --with pillow python3 tools/flicker_check.py $O/new_480.mp4 $O/flicker --verify 0 > $O/flicker.log 2>&1 || true; tail -n 3 $O/flicker.log
ls -la $V/entry1S_torrent_720p_$TAG.mp4
