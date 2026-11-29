#!/bin/bash
# [r1080 11-26] tools/r1080/s3r/s3r_run.py を NPROC 本に分けて走らせる（区切りの頭は 1 コマ前を描いて捨てる＝元の作りと同じ状態）。
#   env は s3r_run.py と同じ（S3R_W・S3R_OUT・S3R_A・S3R_B・S5_LINES・S5_SLAM・S3R_XF）。S3R_XFLOG を付けると区切りごとの置き場を 1 つの json にまとめる。
# usage: S3R_OUT=… [S3R_W=1920 …] NPROC=8 bash tools/r1080/s3r/s3r_par.sh Fa Fb
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; cd "$LM_ROOT"
A=$1; B=$2; N=${NPROC:-6}; test ! -e "$S3R_OUT" || { echo "既にある $S3R_OUT"; exit 1; }
mkdir -p "$S3R_OUT"; LG=$S3R_OUT.logs; mkdir -p $LG
STEP=$(( (B - A + N) / N )); pids=()
for ((a=A; a<=B; a+=STEP)); do b=$((a + STEP - 1)); [ $b -gt $B ] && b=$B
  env S3R_ADD=1 ${S3R_XFLOG:+S3R_XFLOG=$LG/xf_$a.json} uv run -q --with pillow --with numpy --with scipy --with matplotlib python3 tools/r1080/s3r/s3r_run.py $a $b > $LG/run_$a.log 2>&1 &
  pids+=($!)
done
rc=0; for p in "${pids[@]}"; do wait $p || rc=1; done
[ $rc = 0 ] || { echo "失敗：$LG を見る"; tail -n 3 $LG/run_*.log; exit 1; }
if [ -n "${S3R_XFLOG:-}" ]; then python3 - "$LG" "$S3R_XFLOG" <<'PY'
import json, glob, sys
xf = {}
for p in sorted(glob.glob(sys.argv[1] + '/xf_*.json')):
    for k, v in json.load(open(p)).items():
        assert k not in xf or xf[k] == v, (k, xf[k], v); xf[k] = v
json.dump(xf, open(sys.argv[2], 'w'), indent=0); print('XF', xf)
PY
fi
echo "frames $(ls $S3R_OUT | wc -l)"
