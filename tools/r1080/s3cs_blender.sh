#!/bin/bash
# [r1080 11-26] 3S・1A′ 頭（sabi_conte_s3v5 系、cfg.json を保存してある層）を「カメラの見えも 2 コマ」で描き直す（tools/sabi_conte_s3v5c.py）。キューの blender から。
#   warp ：cam_step＋overscan 0.05（人物の層 f_/b_/c_ は打ったカメラ・(1+2m) 倍の大きさ、字の層 w_ は本当の毎コマのカメラ・元の大きさ）→ 後で tools/r1080/camstep_warp_dir.py
#   whole：cam_step_all（字の層もカメラも全部打つ＝背景ごと 2 コマ、ずらしなし、overscan なし）
# usage: bash tools/r1080/s3cs_blender.sh <元の tag> <新しい tag> <W> <H> <warp|whole>   → out/work/sabi_conte/<新しい tag>（既にあれば止まる）
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; ROOT="$LM_ROOT"; cd $ROOT
B="$LM_BLENDER"
src=out/work/sabi_conte/$1 dst=out/work/sabi_conte/$2 W=$3 H=$4 MODE=$5 WT=${LM_WIN_TEMP_WSL}/lm_sc/$2
test -e $src/cfg.json; test ! -e $dst
rm -rf $WT; mkdir -p $WT out/work/sabi_conte/logs
python3 - "$src/cfg.json" "$WT/cfg.json" "$(wslpath -w $WT)" $W $H $MODE <<'PY'
import json, sys
c = json.load(open(sys.argv[1], encoding='utf-8')); W, H = int(sys.argv[4]), int(sys.argv[5])
c.update(out=sys.argv[3], cam_step=True)
if sys.argv[6] == 'warp': m = 0.05; c.update(overscan=m, core_wh=[W, H], w=int(round(W * (1 + 2 * m))), h=int(round(H * (1 + 2 * m))))
else: c.update(cam_step_all=True, w=W, h=H)
json.dump(c, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
PY
t=$(date +%s)
(cd /mnt/c && "$B" -b --python "$(wslpath -w $ROOT/tools/sabi_conte_s3v5c.py)" -- "@$(wslpath -w $WT/cfg.json)" > $ROOT/out/work/sabi_conte/logs/$2.log 2>&1) || echo "rc=$?"
grep -E "^LOG (koma|cam_step|overscan|anim done)|Traceback|Error" out/work/sabi_conte/logs/$2.log | cut -c1-300 | head -12 || true
grep -q "LOG anim done" out/work/sabi_conte/logs/$2.log
cp -r $WT $dst; rm -rf $WT
echo "$2 files=$(ls $dst/conte | wc -l) sec=$(( $(date +%s)-t ))"
