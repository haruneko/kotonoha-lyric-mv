#!/bin/bash
# usage: render_clip.sh <blender_script.py> <out.mp4> <t0> <t1> [w h fps]
set -e
SCRIPT=$1; OUT=$2; T0=$3; T1=$4; W=${5:-256}; H=${6:-144}; FPS=${7:-24}
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"
B="$LM_BLENDER"
WTMP=${LM_WIN_TEMP_WSL}/lm_render
NAME=$(basename "$OUT" .mp4)
FR="$WTMP/$NAME"; rm -rf "$FR"; mkdir -p "$FR"
[ -z "$EXTRA" ] && EXTRA='{}'
CFG=$(python3 -c "import json,sys;print(json.dumps(dict(t0=$T0,t1=$T1,w=$W,h=$H,fps=$FPS,frames=sys.argv[1],tools=sys.argv[2],root=sys.argv[3],notes=sys.argv[4],model=sys.argv[5],**json.loads(sys.argv[6]))))" \
  "$(wslpath -w "$FR")" "$(wslpath -w $ROOT/tools)" "$(wslpath -w $ROOT)" "$(wslpath -w $ROOT/build/notes.json)" "$LM_MODEL_PMX_WIN" "$EXTRA")
START=$(date +%s)
(cd /mnt/c && "$B" -b --python "$(wslpath -w "$ROOT/$SCRIPT")" -- "$CFG" > "$FR.log" 2>&1) || { tail -30 "$FR.log"; exit 1; }
grep -E "Traceback|Error" "$FR.log" | head -5 || true
N=$(ls "$FR" | wc -l); echo "frames=$N blender_sec=$(( $(date +%s)-START ))"
if [ -n "$KEEP_DIR" ]; then rm -rf "$KEEP_DIR"; mkdir -p "$(dirname "$KEEP_DIR")"; mv "$FR" "$KEEP_DIR"; rm -f "$FR.log"; exit 0; fi   # 連番（アルファ付き）のまま残す
ffmpeg -loglevel error -y -framerate $FPS -i "$FR/f_%04d.png" -ss $T0 -t $(python3 -c "print($T1-$T0)") -i $ROOT/assets/Mastering.wav \
  -map 0:v -map 1:a -c:v libx264 -pix_fmt yuv420p -crf 20 -c:a aac -b:a 128k -shortest "$ROOT/$OUT"
rm -rf "$FR" "$FR.log"   # 連番画像は掃除
ls -la "$ROOT/$OUT" | awk '{print $5, $9}'
