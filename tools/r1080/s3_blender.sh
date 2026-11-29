#!/bin/bash
# [r1080 11-26] 3S（〜6619）と間奏2 の終わりの奔流の 1080 に要る Blender の層を 1920x1080 で描く。引数は今の通し（v62j の 3S＝out/work/sabi3_rim59r/comp）を作った時のまま、解像度と出力先だけ替える。
#   A    ：人物 前半（tools/sabi3_v12.py A の層 out/work/sabi_conte/s3v12_A、保存された cfg.json をそのまま。w/h と out だけ）→ out/work/sabi_conte/s3v12_A_1080
#   B    ：人物 後半（tools/sabi3_v16.py B の層 s3v16_B、399〜678、体は 2 コマ打ち koma 2 のまま）→ out/work/sabi_conte/s3v16_B_1080
#   lines：行の歌詞層（記録：11-24 12:01Z の sabi3_words.sh s3d1lines2-slam_shatter_x2 480 270）→ out/work/sabi_words/s3d1lines2r1080-slam_shatter_x2/text
#   slam ：叩きつけの層（記録：11-24 17:24Z の sabi3_v6b_slam.sh s3v6bslam3-onlybig_slam_shatter_x2 480 270）→ out/work/sabi_words/s3v6bslam3r1080-onlybig_slam_shatter_x2/text
#   Blender は LOCK（キューが仕事ごとに渡す）で flock。bl1／bl2 は直に取らない。
# usage: LOCK=… bash tools/r1080/s3_blender.sh A|B|lines|slam
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; ROOT="$LM_ROOT"; cd $ROOT
SP="$LM_TMP"
LOCK=${LOCK:-$SP/bl1.lock}
B="$LM_BLENDER"
conte() {      # $1 元の tag、$2 新しい tag
  local src=out/work/sabi_conte/$1 dst=out/work/sabi_conte/$2 WT=${LM_WIN_TEMP_WSL}/lm_sc/$2
  test -e $src/cfg.json; test ! -e $dst || { echo "既にある $dst"; exit 1; }
  rm -rf $WT; mkdir -p $WT out/work/sabi_conte/logs
  python3 - "$src/cfg.json" "$WT/cfg.json" "$(wslpath -w $WT)" <<'PY'
import json, sys
c = json.load(open(sys.argv[1], encoding='utf-8')); c.update(w=1920, h=1080, out=sys.argv[3])
json.dump(c, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
PY
  local t=$(date +%s)
  (cd /mnt/c && flock $LOCK "$B" -b --python "$(wslpath -w $ROOT/tools/sabi_conte_s3v5.py)" -- "@$(wslpath -w $WT/cfg.json)" > $ROOT/out/work/sabi_conte/logs/$2.log 2>&1) || echo "rc=$?"
  grep -E "Traceback|Error" out/work/sabi_conte/logs/$2.log | head -5 || true
  cp -r $WT $dst; rm -rf $WT
  echo "$2 files=$(ls $dst/conte | wc -l) sec=$(( $(date +%s)-t ))"
}
case $1 in
  A) conte s3v12_A s3v12_A_1080 ;;
  B) conte s3v16_B s3v16_B_1080 ;;
  lines) test ! -e out/work/sabi_words/s3d1lines2r1080-slam_shatter_x2
     LOCK=$LOCK RANGES='[[254.0, 283.3]]' LAYERS='text' SW_EXTRA='{"slam_layout":{"歌":[[9,0,1,0],[9,0,1,0],[9,0,1,0],[9,0,1,0]],"語":[[9,0,1,0],[9,0,1,0],[9,0,1,0],[9,0,1,0]]}}' \
       bash tools/sabi3_words.sh s3d1lines2r1080-slam_shatter_x2 1920 1080 ;;
  slam) test ! -e out/work/sabi_words/s3v6bslam3r1080-onlybig_slam_shatter_x2
     SW=$(python3 -c "
import sys,json; sys.path.insert(0,'tools'); sys.argv=['x']
import sabi3_v3_stills as V; print(json.dumps(dict(slam_layout=V.SLAM_V3), ensure_ascii=False))")
     LOCK=$LOCK RANGES='[[254.9,257.6],[261.9,264.6]]' LAYERS=text SW_EXTRA="$SW" bash tools/sabi3_v6b_slam.sh s3v6bslam3r1080-onlybig_slam_shatter_x2 1920 1080 ;;
  *) echo "A|B|lines|slam"; exit 1 ;;
esac
