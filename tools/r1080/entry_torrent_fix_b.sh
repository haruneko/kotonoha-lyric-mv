#!/bin/bash
# [11-27] 入りの奔流の組みの直し b：叩きつけの層の「暗い板」のコマ（2S 4787・1S の着地の直前）を重ねない（entry_torrent_r.py の直し）、
#   2S は着地のコマ 4787 を final_v8 のまま（2S の連番はそのコマで人物＋叩きつけに替わっている）。奔流のコマだけ描き直して、出す物を _b で作り直す。
# usage: bash tools/r1080/entry_torrent_fix_b.sh 2s|1s
: "${LM_ROOT:?source lm_env.sh first}"
set -e; cd "$LM_ROOT"
case $1 in
2s) O=out/work/r1080/s2b/entry2s_1080g; test ! -e $O/torrent_b
  for r in 4640:4689 4690:4739 4740:4786; do uv run -q --with pillow --with numpy --with scipy python3 tools/r1080/entry_torrent_r.py $O/torrent.json $O/torrent_b ${r%:*} ${r#*:} > $O/torrent_b_${r%:*}.log 2>&1 & done; wait
  mkdir -p $O/out_2B_b/F $O/out_2S_head_b/F
  for n in $(seq 4087 4741); do if [ $n -ge 4640 ]; then s=$O/torrent_b/f_$(printf %05d $n).png; else s=$O/s2bseq/F/f_$(printf %05d $n).png; fi; ln -s $(realpath $s) $O/out_2B_b/F/f_$(printf %05d $n).png; done
  for n in $(seq 4742 4786); do ln -s $(realpath $O/torrent_b/f_$(printf %05d $n).png) $O/out_2S_head_b/F/f_$(printf %05d $n).png; done
  ls $O/out_2S_head_b/F | wc -l ;;
1s) O=out/work/r1080/bm/entry1s_1080t; test ! -e $O/torrent_b
  for r in 2269:2318 2319:2368 2369:2415; do uv run -q --with pillow --with numpy --with scipy python3 tools/r1080/entry_torrent_r.py $O/torrent.json $O/torrent_b ${r%:*} ${r#*:} > $O/torrent_b_${r%:*}.log 2>&1 & done; wait
  mkdir -p $O/out_B_b/F $O/out_1S_head_b/F
  for n in $(seq 1704 2370); do if [ $n -ge 2269 ]; then s=$O/torrent_b/f_$(printf %05d $n).png; else s=$O/bmseq/F/f_$(printf %05d $n).png; fi; ln -s $(realpath $s) $O/out_B_b/F/f_$(printf %05d $n).png; done
  for n in $(seq 2371 2415); do ln -s $(realpath $O/torrent_b/f_$(printf %05d $n).png) $O/out_1S_head_b/F/f_$(printf %05d $n).png; done
  ls $O/out_1S_head_b/F | wc -l ;;
esac
