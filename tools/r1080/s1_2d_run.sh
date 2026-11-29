#!/bin/bash
# [r1080 11-26] 1 番サビの 2D（tools/r1080/s1_2d_r.py）を v58_rebuild.sh s1 と同じ環境で描く。キュー（rq --slot cpu2d）から呼ぶ。
# usage: bash tools/r1080/s1_2d_run.sh <出力 dir（新しい名前）> <W> <H> [コマ 49:772] [NPROC 8]
#   入力の置き場は環境で渡す（S1R_SRC・S1R_WORDS・S1R_RISE・S1R_SPR_SRC・S1R_PLAN・S22_LYD。無ければ今の 960 の層を伸ばす）
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
O=$1; W=$2; H=$3; FR=${4:-49:772}; N=${5:-8}
source out/work/sabi_conte/kpenv_v17.sh
export NO_GLYPH=1 SRC_TAG=v20b S22_LYD=${S22_LYD:-out/work/lyfall_v57/s1v57} S1R_W=$W S1R_H=$H S1R_OUT=$O NPROC=$N
uv run --with pillow --with numpy --with scipy python3 tools/r1080/s1_2d_r.py $FR
n=$(ls $O | grep -c '^f_')
echo "frames $n"
