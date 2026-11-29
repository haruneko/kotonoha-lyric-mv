#!/bin/bash
# [r1080 11-26 T03] tools/sabi_conte.sh anim の写し：Blender の本体を tools/sabi_conte_s1r.py（sabi_conte.py＋コマ打ち・カメラの均し・口の混ぜ）にし、
#   出力を out/work/r1080/s1/3d/<tag> へ（既にあれば止まる。消すのは Windows の一時置き場 lm_sc/<tag> だけ）。EXTRA は tools/r1080/s1_3d_r.py が渡す。
# usage: EXTRA='{…}' bash tools/r1080/s1_conte_run.sh <tag>
set -e
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; cd $ROOT
B="$LM_BLENDER"
TAG=$1; DST=out/work/r1080/s1/3d/$TAG; test ! -e $DST
WT=${LM_WIN_TEMP_WSL}/lm_sc/$TAG
rm -rf "$WT"; mkdir -p "$WT" out/work/r1080/s1/3d/logs
J='{"mode":"anim","phys":true,"samples":8,"save_blend":true,"save_vmd":false}'
CFG=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);d.update(json.loads(sys.argv[5] or '{}'));d['tools']=sys.argv[2];d['root']=sys.argv[3];d['out']=sys.argv[4];print(json.dumps(d,ensure_ascii=False))" "$J" "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" "$(wslpath -w $WT)" "$EXTRA")
LOG=$ROOT/out/work/r1080/s1/3d/logs/$TAG.log S=$(date +%s)
echo "$CFG" > $ROOT/out/work/r1080/s1/3d/logs/$TAG.cfg.json
(cd /mnt/c && "$B" -b --python "$(wslpath -w $ROOT/tools/sabi_conte_s1r.py)" -- "$CFG" > "$LOG" 2>&1) || true
echo "sec=$(( $(date +%s)-S ))"
grep -E "^LOG (step|cam_smooth|phys_filter|anim done|end)|Traceback|Error" "$LOG" | cut -c1-400 | head -40
grep -q "^LOG end" "$LOG"
cp -r "$WT" $DST && rm -rf "$WT"
echo "files $(ls $DST/conte | grep -c '^f_') brow $(ls $DST/conte | grep -c '^b_')"
