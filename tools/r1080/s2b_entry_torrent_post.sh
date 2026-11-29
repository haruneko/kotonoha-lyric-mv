#!/bin/bash
# [11-27] 2S の入りを言葉の奔流＋白飛びに（作者 11-27「白飛びで良さそう…あらがえの待機になる決めポーズは明転後…その前はその前のシーンが続いてほしい」「ラストの1A'みたいに明転するまで気を抜かないように」）
#   2B（b3〜b5、宙の句 v4・b5 の灯る句は行まるごと）を、b5 のまま 199.6 まで描いた物（fr_b2r_wv4<tag>、B5=1 FADE_NONE=1 T1X=199.6、箔なし）から、
#   2D（sec2b_2d_r_wv4.py、g_end 4782、声の色は 199.1〜199.5 まで灯ったまま）→ 歌詞の落とし → 組み（s2b_compose_ext.py、S2B_GB 4782）＝2B の連番 4087〜4781。
#   奔流（entry_torrent_r.py、着地 L＝199.49、白 197.88〜199.33）を 4640〜4787 に重ねる。下地は 〜4781＝2B、4782〜＝2S（out/work/r1080/s2/final_v8、白の下で切り替わる）。
#   叩きつけ「抗え！」（2S の歌詞の層 s2aragae_v8e-onlybig、141.6＝f_0001）は 198.45 から白の上に重ねる（2S の連番の同じ層・同じコマと同じ画）。
#   出す物：<O>/out_2B/F（4087〜4741）、<O>/out_2S_head/F（4742〜4787、2S の担当へ）、並べ（720p、30 MB 未満、音つき、188〜206 s、今＝通し v2｜新）、L-2 と flicker の検査
# usage: bash tools/r1080/s2b_entry_torrent_post.sh <tag> <出力 dir（新しい）>
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
TAG=$1; O=$2; test ! -e $O; mkdir -p $O
POS=out/work/t06/b2r_wv4${TAG}_pos.jsonl; test -s $POS; S2=out/work/r1080/s2/final_v8/seq/F
uv run -q --with opencv-python-headless --with numpy python3 tools/r1080/bm_camstep_warp.py out/work/m2s/fr_b2r_wv4$TAG $O/w_b2r 1920 1080
D=$O/s2b; mkdir -p $D
python3 -c "import json,sys;json.dump(dict(lyr='out/work/r1080/s2b/lyr',lyr_out=sys.argv[1],lyr_old='out/work/r1080/s2a/lyr/',routes=[[4,10,0],[5,2,1],[7,9,6]],fade_all=[199.1,199.5],g_end=4782),open(sys.argv[2],'w'))" "$PWD/$D/final" $D/cfg2d.json
G0=4087; G1=4782; NP=3; n=$(( (G1 - G0 + NP - 1) / NP ))
for i in $(seq 0 $((NP - 1))); do a=$((G0 + i * n)); b=$((a + n)); [ $b -gt $G1 ] && b=$G1
  S2B_W=1920 S2B_H=1080 S2B_RANGE=$a:$b uv run -q --with pillow --with numpy python3 tools/r1080/sec2b_2d_r_wv4.py out/work/t06/w_b2t1080 $O/w_b2r $POS $D/f2d $D/cfg2d.json > $D/2d_$i.log 2>&1 &
done; wait; grep -h "Trace\|Error" $D/2d_*.log && exit 1; ls $D/f2d | wc -l
NP=3 bash tools/r1080/s2b_run.sh fall $D
S2B_GB=4782 uv run -q --with pillow --with numpy python3 tools/r1080/s2b_compose_ext.py $D/f2d $D/final/ghost $D/text_h3 $O/s2bseq
python3 -c "import json,sys;json.dump(dict(L=199.49,base=[[4087,4781,sys.argv[1]+'/f_%05d.png'],[4782,5992,sys.argv[2]+'/f_%05d.png']],slam=dict(dir='out/work/r1080/s2/words/s2aragae_v8e-onlybig_slam_shatter_x2/text',t0=141.6,**{'from':198.45}),seed=2),open(sys.argv[3],'w'))" $O/s2bseq/F $S2 $O/torrent.json
for r in 4640:4689 4690:4739 4740:4787; do uv run -q --with pillow --with numpy --with scipy python3 tools/r1080/entry_torrent_r.py $O/torrent.json $O/torrent ${r%:*} ${r#*:} > $O/torrent_${r%:*}.log 2>&1 & done; wait
grep -h "Trace\|Error" $O/torrent_*.log && exit 1
mkdir -p $O/out_2B/F $O/out_2S_head/F
for n in $(seq 4087 4741); do if [ $n -ge 4640 ]; then s=$O/torrent/f_$(printf %05d $n).png; else s=$O/s2bseq/F/f_$(printf %05d $n).png; fi; ln -s $(realpath $s) $O/out_2B/F/f_$(printf %05d $n).png; done
for n in $(seq 4742 4787); do ln -s $(realpath $O/torrent/f_$(printf %05d $n).png) $O/out_2S_head/F/f_$(printf %05d $n).png; done
# 並べ：188〜206 s。新＝out_2B＋out_2S_head＋2S（4788〜）
mkdir -p $O/new; for n in $(seq 4512 4944); do if [ $n -le 4741 ]; then s=$O/out_2B/F; elif [ $n -le 4787 ]; then s=$O/out_2S_head/F; else s=$S2; fi; ln -s $(realpath $s/f_$(printf %05d $n).png) $O/new/f_$(printf %05d $n).png; done
FIN=${FIN:-out/tests/pa_1080_final_v2.mp4}; [ -e $FIN ] || FIN=out/tests/pa_1080_final_v1.mp4
V=out/conte/entry_torrent; F=$LM_FONT_LABEL
L(){ echo "drawtext=fontfile=$F:text='$1':x=8:y=6:fontsize=16:fontcolor=white:borderw=2:bordercolor=black"; }
ffmpeg -v error -ss 188.0 -t 18.0 -i $FIN -framerate 24 -start_number 4512 -i $O/new/f_%05d.png -ss 188.0 -t 18.0 -i assets/kotonoha_master_20261126.wav -filter_complex \
 "[0:v]fps=24,setpts=N/24/TB,scale=640:360:flags=lanczos,$(L '今')[a];[1:v]setpts=N/24/TB,scale=640:360:flags=lanczos,$(L '新：言葉の奔流＋白飛び、白の下で 2S へ')[b];[a][b]hstack=2,drawtext=fontfile=$F:text='%{eif\:floor(t+188)\:d}.%{eif\:mod(floor((t+188)*100)\,100)\:d\:2} s':x=w-tw-6:y=h-th-6:fontsize=14:fontcolor=white:borderw=2:bordercolor=black[v]" \
 -map '[v]' -map 2:a -c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -c:a aac -b:a 160k -shortest -movflags +faststart $V/entry2S_torrent_720p_$TAG.mp4
ffmpeg -v error -framerate 24 -start_number 4512 -i $O/new/f_%05d.png -frames:v 433 -vf scale=480:270:flags=lanczos -c:v libx264 -crf 12 -pix_fmt yuv420p $O/new_480.mp4
if [ -n "${LM_LUMA_PY:-}" ]; then "$LM_LUMA_PY" "$LM_LUMA_SCRIPT" $O/new_480.mp4 $O/luma > /dev/null; "$LM_LUMA_PY" -c "import json;r=json.load(open('$O/luma/luma_flash.json'));print('L-2 over3', r['over3'], 'rises', len(r['rises']))"; fi
uv run -q --with numpy --with opencv-python-headless --with pillow python3 tools/flicker_check.py $O/new_480.mp4 $O/flicker --verify 0 > $O/flicker.log 2>&1 || true; tail -n 3 $O/flicker.log
ls -la $V/entry2S_torrent_720p_$TAG.mp4
