#!/bin/bash
# [r1080 11-26] Bメロ（71.0〜98.8）の Blender の層を 1920x1080 で描く。作りは今の通し（v58 の a2bm）と同じ引数で、解像度だけ替える。
#   元の記録：out/keep/2026-11-26_scratch_rescue/v14/{r14,r16,r17b}.sh（世界）、tools/rebuild_v51/00_blender_layers.sh（歌詞の層）、tools/m2_stg_compose.py の CUTS
#   出力（すべて新しい名前。既にあれば止まる）：
#     out/work/m2s/fr_{touch14,talk3v17b,nod16,claspp16}_1080、fr_rise_v16{n,}_fr_1080（手前の箔の層、元は 960 で描いて 480 に縮めていた）
#     out/work/m2s/lyfuwa2_1080_{text,ghost}（71.0〜78.55・89.05〜94.7）、lyfuwa4t_1080_*（78.45〜89.15、そのあと f_1002〜1019 の右下を消す）、lyfuwa3c_1080_*（94.3〜98.9）
#   歌詞の層は *_1080k（11-26：rng_keep を渡して 11-15/16 の 480 の層と字の置き場・ゆらぎを揃えた版。rng_keep なしの *_1080 は字の並びがずれていて使わない）。
#   Blender は flock（bl1／bl2。ほかのエージェントと共用）で 1 本ずつ。時間は out/work/r1080/bm/times.txt に書く。
# usage: bash tools/r1080/bm_blender.sh world|front|lyr <名前…>
: "${LM_ROOT:?source lm_env.sh first}"
set -u; cd "$LM_ROOT"
SP="$LM_TMP"
LOCK=${LOCK:-$SP/bl1.lock}; M=out/work/m2s; LOGT=out/work/r1080/bm/times.txt; mkdir -p out/work/r1080/bm
RES='"w":1920,"h":1080'
FL='"flutter":true,"touch_char":"彩","fl_amp":0.25,"fl_period":1.4,"fl_sub":0.02,"fl_arc":0.05,"fl_tilt":0.5,"fl_v":1.9,"fl_acc":0.5,"fl_drift":0.35,"fl_straight":true'
COM='"wrist_lock":true,"phys_smooth":true,"phys_filter":true'
T3O='"sol_wrist":[10,0,0],"fl_straight":true,"ots":{"ofs":[-2.6,8.0,2.0],"lens":55,"f":1.4,"sx":-0.10,"sy":0.02}'
NOD='"phys_smooth":true,"rb_over":[{"keys":["F_hair_04","F_hair_03"],"nocollide":true,"ld":0.9,"ad":0.95,"ang_k":0.6}],"phys_filter":true'
RN='"rise_nod":{"cresc":[91.6,98.5],"k":350,"depth":[1.0,1.3]}'
RISE='"pillar":true,"rise_all":{"grid":[9,6],"n_foil":700,"foil_size":0.019,"src_size":0.016,"from_below":0.4,"front":700,"front_u":[-0.02,1.02],"front_depth":[3.0,4.0],"front_size":0.021,"front_emit":1.3,"front_peak":0.95,"cresc":[91.6,98.5],"src_t":94.4,"late_t":98.0,"t_end":99.6},"n_pillar_src":0'
r() { local name=$1; [ -e $M/fr_$name ] && { echo "既にある $M/fr_$name"; return 1; }
      local t=$(date +%s); flock $LOCK bash tools/m2_stg_run.sh "$@" | grep -a "rc=\|Trace\|Error" | cut -c1-200
      echo "$(date '+%F %T') world $name frames=$(ls $M/fr_$name 2>/dev/null | wc -l) wall=$(( $(date +%s)-t ))s（待ちを含む。Blender の実時間は $M/$name.log と rc 行の sec）" >> $LOGT; }
ly() { local tag=$1; shift; [ -e $M/ly${tag}_text ] && { echo "既にある $M/ly${tag}_text"; return 1; }
       local t=$(date +%s); env "$@" LY_FUWA=1 LY_CUSHION=1 WSLENV=${WSLENV:+$WSLENV:}LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION flock $LOCK bash tools/r1080/m2_stg_lyrics_1080.sh $tag
       echo "$(date '+%F %T') lyr $tag text=$(ls $M/ly${tag}_text 2>/dev/null | wc -l) ghost=$(ls $M/ly${tag}_ghost 2>/dev/null | wc -l) wall=$(( $(date +%s)-t ))s" >> $LOGT; }
K=$1; shift
for N in "$@"; do case $K:$N in
  world:touch)  r touch14_1080 touch 71.0 78.5 '{"over":{'"$FL"'},'"$COM"','"$RES"'}' ;;
  world:talk)   r talk3v17b_1080 talk3 78.5 89.1 '{"ots":["d2","d4"],"d5_nofoil":true,"over":{"d5_nfall":22,'"$T3O"'},"rib":{"ld":0.5,"ad":0.6,"ang_k":2.0},'"$COM"','"$RES"'}' ;;
  world:nod)    r nod16_1080 nod 89.1 94.4 '{'"$NOD"','"$RN"',"front_hide":true,'"$RES"'}' ;;
  world:clasp)  r claspp16_1080 clasp 94.4 99.0 '{'"$RISE"','"$COM"',"front_hide":true,'"$RES"'}' ;;
  front:nod)    r rise_v16n_fr_1080 nod 89.1 94.4 '{'"$NOD"','"$RN"',"pillar_only":true,"pillar_layer":"front","layer_nodof":true,'"$RES"'}' ;;
  front:clasp)  r rise_v16_fr_1080 clasp 94.4 99.7 '{'"$RISE"',"pillar_only":true,"pillar_layer":"front","layer_nodof":true,'"$RES"'}' ;;
  lyr:fuwa2)    ly fuwa2_1080k RANGES='[[71.0,78.55],[89.05,94.7]]' ;;      # 既定の WS（tools/m2_stg_lyrics.sh と同じ）
  lyr:fuwa4t)   ly fuwa4t_1080k WS='{"B1-1":[0.58,0.25],"B1-2":[0.58,0.30],"B2-1":[0.52,0.25],"B2-2":[0.52,0.25]}' RANGES='[[78.45,89.15]]'
                uv run -q --with pillow python3 - <<'PY'
from PIL import Image
n = 0
for L in ('text', 'ghost'):
    for f in range(1002, 1020):          # 85.54〜86.25 の右下（元は 480 で横 400px 以降・高さ 0.48 以下）＝B1-2「面」の残り
        p = f'out/work/m2s/lyfuwa4t_1080k_{L}/f_{f:04d}.png'; im = Image.open(p).convert('RGBA'); W, H = im.size
        box = (W * 400 // 480, int(H * 0.48), W, H)
        if im.getchannel('A').crop(box).getbbox(): im.paste((0, 0, 0, 0), box); im.save(p); n += 1
print('cleared', n)
PY
                ;;
  lyr:fuwa3c)   ly fuwa3c_1080k WS='{"B1-1":[0.58,0.25],"B2-1":[0.52,0.25],"B2-2":[3.0,0.25],"B2-3":[-0.64,0.35],"S1-1":[-0.52,0.25]}' RANGES='[[94.3,98.9]]' ;;
  *) echo "知らない名前 $K:$N"; exit 1 ;;
esac; done
