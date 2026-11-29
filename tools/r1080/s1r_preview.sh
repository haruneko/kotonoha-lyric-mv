#!/bin/bash
# [r1080 11-26] 1 番サビのコマ打ちを作者に見せる 480 の並べ：左＝今の通し v62j（毎コマ）／右＝1080 の新しい 1S（体だけ 2 コマ打ち・カメラの均し・口の混ぜ）を 480 に縮めた物。音つき。
# usage: bash tools/r1080/s1r_preview.sh <1080 の連番 dir（f_%05d.png、通しの 2371〜3093）> <出力 mp4（新しい名前）>
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
D=$1; O=$2; test ! -e $O; mkdir -p $(dirname $O)
F=$LM_FONT_LABEL
ffmpeg -v error -i out/tests/pa_full_v62j_rough.mp4 -framerate 24 -start_number 2371 -i $D/f_%05d.png -filter_complex \
"[0:v]trim=start_frame=2371:end_frame=3094,setpts=N/24/TB,scale=480:270,drawtext=fontfile=$F:text='今（v62j・毎コマ）':x=6:y=4:fontsize=14:fontcolor=white:borderw=2:bordercolor=black[a];\
[1:v]trim=end_frame=723,setpts=N/24/TB,scale=480:270:flags=lanczos,drawtext=fontfile=$F:text='新（1080→480・体 2 コマ打ち）':x=6:y=4:fontsize=14:fontcolor=white:borderw=2:bordercolor=black[b];\
[a][b]hstack,drawtext=fontfile=$F:text='%{eif\:floor(t+98.79)\:d}.%{eif\:mod(floor((t+98.79)*100)\,100)\:d\:2} s':x=w-tw-6:y=h-th-6:fontsize=13:fontcolor=white:borderw=2:bordercolor=black[v];[0:a]atrim=start=98.791667:end=128.916667,asetpts=PTS-STARTPTS[au]" \
  -map '[v]' -map '[au]' -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart $O
echo wrote $O
