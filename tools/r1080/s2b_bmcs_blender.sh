#!/bin/bash
# [T06・T17 11-27] 2B の人物を scenes/m2_stg_bmcs.py（cs_split：w 全部・b 背景・t 人物 本当のカメラ・s 人物 打ったカメラ overscan 5%）で 1 回ずつ描く。
#   作者 11-26「世界は毎コマ、りりせだけ 2 コマ」。2D は tools/r1080/bm_camstep_warp.py（W + S' − T + (aT − aS')·B）。
#   b2r（184.4〜197.6）：sec2b.sh render v3 の B2OV（11-23 作者 OK の版、画素一致を確認）＋毛の房の直し rb_over（前髪 F_hair_04・03 の鎖を何とも当てない・減衰 0.9/0.95・関節 0.6 倍＝Bメロ nod と同じ）。
#     b2r のカメラは b3・b4・b5 とも止まっている（dist1・tgt1 無し）ので全コマ w だけ（s は描かれない）。
#   b2t（170.3〜184.4、1 番の時刻 68.25〜82.33 で描く）：r1080 の b2t_r1080 と同じ引数。毛は飛んでいない（flicker_check）ので物理は替えない。
#   キューから呼ぶ（Blender の枠は rq が持つ）。出力 out/work/m2s/fr_<name>（w_/b_/t_/s_####.png・cs_proj.jsonl）。書き出し out/work/t06/<name>_{pos,phys}.jsonl。上書きしない。
# usage: s2b_bmcs_blender.sh b2r|b2t <name> [W H]   env RBO（rb_over の JSON を替える。"none" で付けない）、EXTRA（cfg に足す JSON の断片）
: "${LM_ROOT:?source lm_env.sh first}"
set -e; ROOT="$LM_ROOT"; cd $ROOT
K=$1; N=$2; W=${3:-480}; H=${4:-270}; LR=${LM_WIN_TEMP_WIN}/lm_render; LRW=${LM_WIN_TEMP_WSL}/lm_render
[ -e out/work/m2s/fr_$N ] && { echo "fr_$N がある（上書きしない）"; exit 1; }
mkdir -p out/work/t06
B2OV='"b4_pull":[189.8,192.6,0.55],"b4_fade":[190.0,193.0,0.35],"nod_z":[-1.05,-0.40,-0.73],"b5_f":1.0,"b5_emit":0.5,"b5_phr":[[0.60,0.90,1.2,0.050],[0.82,0.92,1.35,0.046],[0.70,0.74,1.15,0.055],[0.92,0.76,1.3,0.048],[0.52,0.62,1.25,0.050],[0.80,0.62,1.4,0.045],[0.74,0.24,1.2,0.052],[0.94,0.22,1.35,0.046],[0.56,0.12,1.3,0.048],[0.86,0.06,1.25,0.050],[0.46,0.80,1.4,0.046],[0.98,0.94,1.5,0.044]]'
FL='"flutter":true,"touch_char":"彩","fl_amp":0.25,"fl_period":1.4,"fl_sub":0.02,"fl_arc":0.05,"fl_tilt":0.5,"fl_v":1.9,"fl_acc":0.5,"fl_drift":0.35,"fl_straight":true'
MISS='"miss":{"g_cut":1806,"g_land":1914,"dx":0.40,"aim_off":[0,0,0.45],"heap_emit":[0.07,0.14],"heap_n":110}'
X='"wrist_lock":true,"phys_smooth":true,"phys_filter":true,"w":'$W',"h":'$H',"cs_split":true,"overscan":0.05,"phys_probe":"'$LR/${N}_phys.jsonl'"'
[ -n "$EXTRA" ] && X="$X,$EXTRA"      # 例 EXTRA='"norender":true'（物理と書き出しだけ。描かない）
export SCENE=scenes/m2_stg_bmcs.py
if [ $K = b2r ]; then
  RB=${RBO:-'[{"keys":["F_hair_04","F_hair_03"],"nocollide":true,"ld":0.9,"ad":0.95,"ang_k":0.6}]'}
  [ "$RB" != none ] && X="$X"',"rb_over":'$RB
  bash tools/m2_stg_run.sh $N b2 184.375 197.5833 '{"over":{'"$B2OV"'},'"$X"',"pos_dump":"'$LR/${N}_pos.jsonl'"}'
else
  bash tools/m2_stg_run.sh $N touch 68.25 82.3333 '{"over":{'"$FL"','"$MISS"'},'"$X"',"cams":{"t1":{"sx":0.30},"t2":{"sx":0.20}}}'
fi
for s in phys pos; do [ -e $LRW/${N}_$s.jsonl ] && cp $LRW/${N}_$s.jsonl out/work/t06/; done; true
