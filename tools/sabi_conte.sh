#!/bin/bash
# サビの動くコンテ（tools/sabi_conte.py）を描いてまとめる。
#   tools/sabi_conte.sh stills "秒,秒,…" [tag]   → out/work/sabi_conte/<tag>/  conte_*.png wide_*.png（物理なし、確認用）
#   tools/sabi_conte.sh anim [tag]               → out/work/sabi_conte/<tag>/{conte,wide}/f_####.png、.blend、.vmd
#   tools/sabi_conte.sh mux [tag] [ver]          → out/tests/m2/sabi_conte_<ver>.mp4／_wide.mp4、検品の一覧 out/tests/m2/chk/sabi_conte_<ver>_sheet.png／_cuts.png
# 振りの直しは tools/sabi_conte.py の PERF（曲の秒のキー）と CUTS。EXTRA='{"over":{…}}' で上書きもできる。
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; cd $ROOT
B="$LM_BLENDER"
MODE=$1
run_blender() {   # $1=tag $2=json
  local TAG=$1 J=$2 WT=${LM_WIN_TEMP_WSL}/lm_sc/$1
  rm -rf "$WT"; mkdir -p "$WT" out/work/sabi_conte/logs
  local CFG=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);d.update(json.loads(sys.argv[5] or '{}'));d['tools']=sys.argv[2];d['root']=sys.argv[3];d['out']=sys.argv[4];print(json.dumps(d,ensure_ascii=False))" "$J" "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" "$(wslpath -w $WT)" "$EXTRA")
  local LOG=$ROOT/out/work/sabi_conte/logs/$TAG.log S=$(date +%s)
  (cd /mnt/c && "$B" -b --python "$(wslpath -w $ROOT/tools/sabi_conte.py)" -- "$CFG" > "$LOG" 2>&1); echo "rc=$? sec=$(( $(date +%s)-S ))"
  grep -E "^LOG|Traceback|Error|cycle" "$LOG" | head -40
  rm -rf out/work/sabi_conte/$TAG; cp -r "$WT" out/work/sabi_conte/$TAG && rm -rf "$WT"
}
if [ "$MODE" = stills ]; then
  TAG=${3:-st}; LIST="[$2]"
  run_blender $TAG "{\"mode\":\"stills\",\"stills\":$LIST,\"phys\":false,\"samples\":8}"
elif [ "$MODE" = build ]; then   # 11-21：描かずに .blend だけ（手首の検査 tools/wrist_probe.py 用。物理なし）
  TAG=${2:-bd}
  run_blender $TAG "{\"mode\":\"build\",\"phys\":false,\"save_blend\":true}"
elif [ "$MODE" = anim ]; then
  TAG=${2:-v1}
  run_blender $TAG "{\"mode\":\"anim\",\"phys\":true,\"samples\":8,\"save_blend\":true,\"save_vmd\":true}"
elif [ "$MODE" = mux ]; then
  TAG=${2:-v1}; VER=${3:-v1}; F=out/work/sabi_conte/$TAG; O=out/tests/m2; mkdir -p $O/chk
  FONT=$LM_FONT_LABEL
  CUTS=$(python3 - <<'PY'
cuts=[(1,98.80,99.71),(2,99.71,102.50),(3,102.50,106.70),(4,106.70,110.00),(5,110.00,113.80),(6,113.80,117.40),(7,117.40,120.88),(8,120.88,122.65),(9,122.65,129.6)]
import os
c=os.environ.get('CUTS_OVR')
print(','.join("drawtext=fontfile="+os.environ['LM_FONT_LABEL']+":text='cut %d':x=w-tw-6:y=4:fontsize=13:fontcolor=white:borderw=2:bordercolor=black:enable='between(t,%.4f,%.4f)'"%(n,a-98.8,b-98.8-0.001) for n,a,b in cuts))
PY
)
  LBL="drawtext=fontfile=$FONT:text='%{eif\\:floor(t+98.8)\\:d}.%{eif\\:mod(floor((t+98.8)*100)\\,100)\\:d\\:2} s':x=6:y=4:fontsize=13:fontcolor=white:borderw=2:bordercolor=black"
  ffmpeg -v error -y -framerate 24 -start_number 49 -i $F/conte/f_%04d.png -ss 98.8 -t 30.7 -i assets/Mastering.wav -vf "$LBL,$CUTS" -map 0:v -map 1:a -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest -movflags +faststart $O/sabi_conte_$VER.mp4
  ffmpeg -v error -y -framerate 24 -start_number 49 -i $F/wide/f_%04d.png -ss 98.8 -t 30.7 -i assets/Mastering.wav -vf "$LBL,$CUTS" -map 0:v -map 1:a -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest -movflags +faststart $O/sabi_conte_${VER}_wide.mp4
  # 0.25 秒ごと（6 コマごと）の一覧（コンテと引きを上下に）
  ffmpeg -v error -y -i $O/sabi_conte_$VER.mp4 -vf "select='not(mod(n\\,6))',scale=240:-1,tile=12x11" -frames:v 1 -vsync 0 $O/chk/sabi_conte_${VER}_sheet.png
  ffmpeg -v error -y -i $O/sabi_conte_$VER.mp4 -vf "select='not(mod(n\\,6))',scale=240:-1,tile=12x11" -vsync 0 $O/chk/sabi_conte_${VER}_sheet_%d.png
  ffmpeg -v error -y -i $O/sabi_conte_${VER}_wide.mp4 -vf "select='not(mod(n\\,6))',scale=240:-1,tile=12x11" -vsync 0 $O/chk/sabi_conte_${VER}_wide_sheet_%d.png
  # カットの前後 ±4 コマ（各カット 1 行・9 コマ）
  SEL=$(python3 -c "
cuts=[99.71,102.50,106.70,110.00,113.80,117.40,120.88,122.65]
fs=[]
for c in cuts:
  f0=round((c-98.8)*24)
  fs+= [f0+k for k in range(-4,5)]
print('+'.join('eq(n\\\\,%d)'%f for f in fs))")
  ffmpeg -v error -y -i $O/sabi_conte_$VER.mp4 -vf "select='$SEL',scale=240:-1,tile=9x8" -frames:v 1 -vsync 0 $O/chk/sabi_conte_${VER}_cuts.png
  ls -la $O/sabi_conte_$VER*.mp4 $O/chk/sabi_conte_${VER}*
fi
