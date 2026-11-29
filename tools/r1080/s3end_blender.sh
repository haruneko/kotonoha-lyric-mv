#!/bin/bash
# [r1080 11-26] 3S の終わり〜1A′ の頭（v63g、W3 の一回転の回り寄り）の 3D を 1920x1080 で描く。tools/r1080/s3_blender.sh の conte() と同じやり方：
#   保存された cfg.json（out/work/sabi_conte/s3v66W3、tools/sabi3_v65.py B W3 … 580-762、物理あり samples 8）の w/h と out だけ替える → out/work/sabi_conte/s3v66W3_1080
#   Blender は LOCK（キューが仕事ごとに渡す）で flock。bl1／bl2 は直に取らない。
# usage: LOCK=… bash tools/r1080/s3end_blender.sh
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; ROOT="$LM_ROOT"; cd $ROOT
SP="$LM_TMP"
LOCK=${LOCK:-$SP/bl1.lock}
B="$LM_BLENDER"
src=out/work/sabi_conte/s3v66W3; dst=out/work/sabi_conte/s3v66W3_1080; WT=${LM_WIN_TEMP_WSL}/lm_sc/s3v66W3_1080
test -e $src/cfg.json; test ! -e $dst || { echo "既にある $dst"; exit 1; }
rm -rf $WT; mkdir -p $WT out/work/sabi_conte/logs
python3 - "$src/cfg.json" "$WT/cfg.json" "$(wslpath -w $WT)" <<'PY'
import json, sys
c = json.load(open(sys.argv[1], encoding='utf-8')); c.update(w=1920, h=1080, out=sys.argv[3])
json.dump(c, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
PY
t=$(date +%s)
(cd /mnt/c && flock $LOCK "$B" -b --python "$(wslpath -w $ROOT/tools/sabi_conte_s3v5.py)" -- "@$(wslpath -w $WT/cfg.json)" > $ROOT/out/work/sabi_conte/logs/s3v66W3_1080.log 2>&1) || echo "rc=$?"
grep -E "Traceback|Error" out/work/sabi_conte/logs/s3v66W3_1080.log | head -5 || true
cp -r $WT $dst; rm -rf $WT
echo "s3v66W3_1080 files=$(ls $dst/conte | wc -l) sec=$(( $(date +%s)-t ))"
