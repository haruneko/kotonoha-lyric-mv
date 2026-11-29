#!/bin/bash
# 間奏（128.5〜143.65）：A1 の砂時計の山へ言葉が降り続ける（scenes/il_hourglass.py）→ out/tests/pa/v/_raw_il_<版>.mp4 と一覧画像
# usage: il_hourglass.sh [v2|v3|v4|v5|v6|v7|v8] [w h]   （v8：11-16 直し。XADD='{…}' で設定の上書き、STILLS=秒,… KEEP=dir で静止画だけ、OUT で出力名）   （既定 v2、480×270、24fps。_raw_il.mp4 と同じ 363 コマ）
#   v2：1 語ずつの流れ（a1v3_c と同じ）／v3：ゆるい房で降り、漏斗を少し広げる／v4：作者の前の曲の歌詞の断片（assets/past_lyric_phrases.txt）が読める並びのまま降る（棒状で不採用）／v5：同じ断片を 1 字ずつの花びらとしてゆるくまとめて降らせる（砂時計感が減った）／v6：v5 の花びらのまま、短い断片をたくさん細い流れにして砂時計感を戻し、読める大きめの断片は少しだけカメラ寄りに
#   Blender は flock で 1 本ずつ（LOCK で錠のファイルを変えられる）
set -e
VER=${1:-v2}; W=${2:-480}; H=${3:-270}
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; cd $ROOT
LOCK=${LOCK:-$LM_TMP/bl1.lock}
mkdir -p "$(dirname "$LOCK")"
case $VER in
  v2) X='{}' ;;
  v3) X='{"clump":1,"lam":0.9,"funnel":[2.0,13.0]}' ;;
  v4) X='{"clump":2,"lam":0.5,"funnel":[2.0,13.0]}' ;;
  v5) X='{"clump":3,"lam":0.75,"gsz":1.7,"big":0.3,"funnel":[1.5,10.0]}' ;;
  v6) X='{"clump":4,"lam":1.4,"gsz":1.7,"big":0.12,"small_sp":0.28,"funnel":[0.6,9.0]}' ;;
  v7) X='{"clump":4,"lam":1.4,"gsz":1.7,"big":0.0,"small_sp":0.28,"funnel":[0.6,9.0],"cam_v7":1,"cam_v7_k":2.2,"cam_v7_dz1":-1.8,"thin_land":[139.6,140.7],"last":{"t":141.0,"frag":"らららららららら","stagger":0.13,"gs":1.0},"haze":true,"haze_tint":[0.62,0.66,0.92]}' ;;   # plan_v7 §7：引き→冒頭の画角へ T.U、137.6〜細る、141.0 最後の句。区間は 128.5〜142.6
  v9) X='{"clump":4,"lam":2.6,"grain":1.7,"gsz":1.7,"big":0.0,"small_sp":0.28,"funnel":[0.7,18.5],"cam_v7":1,"cam_v7_k":2.2,"end_a1":1,"fstop_end":2.37,"thin_land":[139.6,140.7],"last":{"t":141.0,"frag":"らららららららら","stagger":0.13,"gs":1.0},"haze":true,"haze_mat":"floor","haze_tint":[0.90,0.91,0.97],"fog_r":[4.0,10.0,0.5]}' ;;   # 11-16 v9：v8 から頭の −0.6EV を外しただけ（128.9 は切り替えるだけ）
  v8) X='{"clump":4,"lam":2.6,"grain":1.7,"gsz":1.7,"big":0.0,"small_sp":0.28,"funnel":[0.7,18.5],"cam_v7":1,"cam_v7_k":2.2,"end_a1":1,"fstop_end":2.37,"thin_land":[139.6,140.7],"last":{"t":141.0,"frag":"らららららららら","stagger":0.13,"gs":1.0},"haze":true,"haze_mat":"floor","haze_tint":[0.90,0.91,0.97],"fog_r":[4.0,10.0,0.5],"ev_in":[[128.5,-0.6],[128.9,-0.6],[129.4,0.0]]}' ;;   # 11-16 直し 8：流れの幅と字の数を v6 に（lam・1 字の粒）、終わりは a1v3_c の 26.5 秒のカメラ、裾を距離の霧で薄く、頭 0.5 秒は −0.6EV
  2a) X='{"clump":4,"lam":2.6,"grain":1.7,"gsz":1.7,"big":0.0,"small_sp":0.28,"funnel":[0.7,18.5],"cam_v7":1,"cam_v7_k":2.2,"end_a1":1,"fstop_end":2.37,"thin_land":[139.6,140.7],"last":{"t":141.0,"frag":"らららららららら","stagger":0.13,"gs":1.0},"haze":true,"haze_mat":"floor","haze_tint":[0.90,0.91,0.97],"fog_r":[4.0,10.0,0.5],"stream_t1":142.6,"render_from":142.1}' ;;   # 11-22 2A（142.1〜170.3）：v9 と同じ山・流れを 128.5 から作り、142.1 から描く。カメラ（cam_keys）・字の色（tint）・2A-4 の降る字（stream2）は XADD で（tools/sec2a.sh）
  il2) X='{"clump":4,"lam":1.2,"grain":0.8,"gsz":1.7,"big":0.0,"small_sp":0.28,"funnel":[0.7,18.5],"haze":true,"haze_mat":"floor","haze_tint":[0.90,0.91,0.97],"fog_r":[4.0,10.0,0.5],"transparent":1}' ;;   # 11-22 間奏 IL-2：夜空の下の山（背景は透明、空は 2D）。カメラは XADD の cam_keys
  *) echo "unknown version $VER"; exit 1 ;;
esac
[ -n "$XADD" ] && X=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);d.update(json.loads(sys.argv[2]));print(json.dumps(d,ensure_ascii=False))" "$X" "$XADD")   # XADD：試しの上書き（JSON）
OUT=${OUT:-out/tests/pa/v/_raw_il_$VER.mp4}
T1=143.65; { [ "$VER" = v7 ] || [ "$VER" = v8 ] || [ "$VER" = v9 ]; } && T1=142.6
[ "$VER" = 2a ] && T1=170.3
T0=${IL_T0:-128.5}; T1=${IL_T1:-$T1}   # 11-22：区間を変えるとき（既定は今までどおり 128.5〜）
if [ -n "$STILLS" ]; then   # STILLS="129.0,133.0" KEEP=<dir>：静止画だけ（960×540 などは引数の w h）
  X=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);d['stills']=json.loads('['+sys.argv[2]+']');print(json.dumps(d,ensure_ascii=False))" "$X" "$STILLS")
  EXTRA="$X" KEEP_DIR=$KEEP flock "$LOCK" bash tools/render_clip.sh scenes/il_hourglass.py out/tests/_il_stills.mp4 $T0 $T1 $W $H 24 | grep -v INFO | tail -2
  exit 0
fi
if [ -n "$KEEP" ]; then   # 11-22：KEEP=<dir> で連番（アルファ付き）のまま残す（2A は render_from のコマ番号から始まる）
  EXTRA="$X" KEEP_DIR=$KEEP flock "$LOCK" bash tools/render_clip.sh scenes/il_hourglass.py $OUT $T0 $T1 $W $H 24 | grep -v INFO | tail -2
  exit 0
fi
EXTRA="$X" flock "$LOCK" bash tools/render_clip.sh scenes/il_hourglass.py $OUT $T0 $T1 $W $H 24 | grep -v INFO | tail -2
ffmpeg -loglevel error -y -i $OUT -vf "fps=1/1.25,scale=320:-1,tile=4x3" -frames:v 1 out/tests/pa/v/_raw_il_${VER}_sheet.png
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames,width,height -of csv=p=0 $OUT
