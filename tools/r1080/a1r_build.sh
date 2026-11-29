#!/bin/bash
# [r1080 11-26 T12] 1A′ 後半（通しの 6790〜7497。通しに入るのは 6812〜、6790〜6811 は 1A′ の頭のつなぎの白→紺→「ひ」の素）の 1080。
#   480 の今（v63g の 6812〜＝out/work/ending_hg2/F8）の作り（tools/splice_v61.sh の 2）：
#     OFF1=0,0 tools/ending_hg2_full.py world_v61b lyfall_v57/a1_text_h2 C8 6790 7459 → tools/ending_hg2_post_v61.sh C8 F8 6790
#   1080：
#     世界   out/work/r1080/a1r/world_v61b（キュー 1126195356-rq-seed-1080-a1r_world_v61b、同じ EXTRA で 1920x1080）
#     歌詞   out/work/r1080/a1/text_h2（A1 の 1080 と共用。tools/lyric_fall_up.py で tools/v57_cfg/a1c_h2.json＝a1_text_h2 の計画。「砂」の直し入り）
#     2D     tools/r1080/ending_hg2_full_r.py（倍率版。K=1 で C8 と画素一致を確認）
#     撮影処理 tools/fx1080.py satsuei+gmap+grain --base-h 360 --set gmap_op=0.25（元の post は「--set gmap_op=0.25 glow_thr=205」だが fx.py は --set の直後の 1 つしか読まないので効いていたのは gmap_op だけ）。
#             元は途中を mp4（crf 12）で渡していたが、ここでは無劣化の PNG で渡し、480 への縮めはしない。
#     終わり 7460〜7497 は 7459 の画のまま 7469 から暗くし 7497（312.33）で黒（元と同じ式）。
#   出力：$D/C/C_<i>.png（2D）、$D/fx/f_%05d.png、$D/seq/F/f_%05d.png（6790〜7497、manifest の素）、$D/seq/F8/F_<i>.png（seq/F へのリンク。1A′ の頭の SEAM_A1 に渡す形）
# [end2 11-27] 作者「最後の暗転が惜しい。動画止めるの早すぎ、全尺動画動かしたうえで暗転しないとダメだよ」→ 7459 で止めず、7497 まで全部動かしたまま暗転：
#   世界 f_0680〜0721 を描き足し（キュー a1r_world_tail_1920／_640、EXTRA は同じ＋f_start 680）→ $E/world（〜0683 は元、0684〜 は足した物へのリンク）
#   2D 7460〜7497 は LTAIL=7459,706,7497（歌詞は A1 の f_0707 から突風なので、7459 から遅くして f_0706 で落ち着かせる）。〜7459 は元の C へのリンク。
#   撮影処理は 6790〜7497 を一本で（〜7459 は元の fx と同じになるか確かめる）。暗転は fx の後に、7458（310.71、「ららららら」の終わり）から smoothstep で 7497 に黒。
#   出力 $E/seq_end2/F/f_%05d.png（6790〜7497）、$E/seq_end2/F8/F_<i>.png。
# usage: RES=480|1080 bash tools/r1080/a1r_build.sh c [i0 i1]|fx|seq|parity|flicker|e_world|e_c|e_fx|e_seq|e_check
#   RES=480 は確かめ用（世界 out/work/ending_hg2/world_v61b・歌詞 a1_text_h2 の 640×360 → 最後に 480 へ縮める）。
: "${LM_ROOT:?source lm_env.sh first}"
set -eu; cd "$LM_ROOT"
RES=${RES:-1080}; UVP="uv run -q --with pillow --with numpy --with scipy python3"
if [ $RES = 480 ]; then D=out/work/r1080/a1r/r480; WD=out/work/ending_hg2/world_v61b; LD=out/work/lyfall_v57/a1_text_h2; SC="scale=480:270:flags=lanczos"
else D=out/work/r1080/a1r/r1080; WD=out/work/r1080/a1r/world_v61b; LD=out/work/r1080/a1/text_h2; SC=""; fi
I0=6790; IS=7459; IE=7497; E=${D}_end2
if [ $RES = 480 ]; then WT=out/work/r1080/a1r/world640_v61b_tail; else WT=out/work/r1080/a1r/world_v61b_tail; fi
case $1 in
  c) a=${2:-$I0}; b=${3:-$IS}; mkdir -p $D/C
     OFF1=0,0 $UVP tools/r1080/ending_hg2_full_r.py $WD $LD $D/C $a $b ;;
  fx) n=$(ls $D/C | wc -l); [ $n -ge $((IS - I0 + 1)) ] || { echo "C が足りない $n"; exit 1; }; test ! -e $D/fx; mkdir -p $D/fx
     if [ -z "$SC" ]; then python3 tools/fx1080.py apply $D/C/C_%d.png $D/fx/f_%05d.png satsuei+gmap+grain --base-h 360 --start $I0 --out-start $I0 --set gmap_op=0.25 >/dev/null
     else S=$D/fx640; test ! -e $S; mkdir -p $S
       python3 tools/fx1080.py apply $D/C/C_%d.png $S/f_%05d.png satsuei+gmap+grain --base-h 360 --start $I0 --out-start $I0 --set gmap_op=0.25 >/dev/null
       ffmpeg -v error -framerate 24 -start_number $I0 -i $S/f_%05d.png -vf $SC -pix_fmt rgb24 -start_number $I0 $D/fx/f_%05d.png; fi
     echo "fx $(ls $D/fx | wc -l)" ;;
  seq) test ! -e $D/seq; mkdir -p $D/seq/F $D/seq/F8
     $UVP - $D $I0 $IS $IE <<'PY'
import sys, shutil; import numpy as np; from PIL import Image
D, I0, IS, IE = sys.argv[1], *map(int, sys.argv[2:5]); I_F0 = 7469
for i in range(I0, IS + 1): shutil.copyfile(f'{D}/fx/f_{i:05d}.png', f'{D}/seq/F/f_{i:05d}.png')
st = np.asarray(Image.open(f'{D}/fx/f_{IS:05d}.png').convert('RGB')).astype(float)
for i in range(IS + 1, IE + 1):      # tools/ending_hg2_post_v61.sh と同じ式
    x = 0.0 if i >= IE else (1.0 if i <= I_F0 else 1 - (lambda u: u * u * (3 - 2 * u))((i - I_F0) / (IE - I_F0)))
    Image.fromarray((st * x).astype(np.uint8)).save(f'{D}/seq/F/f_{i:05d}.png')
PY
     for ((i=I0; i<=IE; i++)); do ln -s ../F/f_$(printf %05d $i).png $D/seq/F8/F_$i.png; done
     echo "seq $(ls $D/seq/F | wc -l)" ;;
  parity) O=out/conte/r1080_a1r; mkdir -p $O
     uv run -q --with pillow --with numpy python3 tools/r1080/parity.py $D/seq/F 6812 7498 out/tests/pa_full_v63g_rough.mp4 0 $O/parity${RES}_vs_v63g 6812,6830,6880,6960,7050,7150,7250,7300,7350,7420,7459,7480,7497 ;;
  flicker) $UVP tools/r1080/a1r_flicker.py $D/seq/F out/work/ending_hg2/F8 out/conte/r1080_a1r/flicker${RES} ;;
  e_world) test ! -e $E/world; mkdir -p $E/world
     for ((f=1; f<=721; f++)); do n=$(printf %04d $f); if [ $f -le 683 ]; then ln -s "$(realpath $WD/f_$n.png)" $E/world/f_$n.png; else ln -s "$(realpath $WT/f_$n.png)" $E/world/f_$n.png; fi; done
     echo "world $(ls $E/world | wc -l)" ;;
  e_c) test ! -e $E/C; mkdir -p $E/C
     for ((i=I0; i<=IS; i++)); do ln -s "$(realpath $D/C/C_$i.png)" $E/C/C_$i.png; done
     LTAIL=$IS,706,$IE OFF1=0,0 $UVP tools/r1080/ending_hg2_full_r.py $E/world $LD $E/C $((IS + 1)) $IE; echo "C $(ls $E/C | wc -l)" ;;
  e_fx) test ! -e $E/fx; mkdir -p $E/fx
     if [ -z "$SC" ]; then python3 tools/fx1080.py apply $E/C/C_%d.png $E/fx/f_%05d.png satsuei+gmap+grain --base-h 360 --start $I0 --out-start $I0 --set gmap_op=0.25 >/dev/null
     else S=$E/fx640; mkdir -p $S
       python3 tools/fx1080.py apply $E/C/C_%d.png $S/f_%05d.png satsuei+gmap+grain --base-h 360 --start $I0 --out-start $I0 --set gmap_op=0.25 >/dev/null
       ffmpeg -v error -framerate 24 -start_number $I0 -i $S/f_%05d.png -vf $SC -pix_fmt rgb24 -start_number $I0 $E/fx/f_%05d.png; fi
     echo "fx $(ls $E/fx | wc -l)" ;;
  e_seq) test ! -e $E/seq_end2; mkdir -p $E/seq_end2/F $E/seq_end2/F8
     $UVP - $E $I0 $IE <<'PY'
import sys, shutil; import numpy as np; from PIL import Image
E, I0, IE = sys.argv[1], *map(int, sys.argv[2:4]); FA = 7458      # 310.71「ららららら」の終わりから
for i in range(I0, IE + 1):
    if i < FA: shutil.copyfile(f'{E}/fx/f_{i:05d}.png', f'{E}/seq_end2/F/f_{i:05d}.png'); continue
    u = (i - FA) / (IE - FA); x = 0.0 if i >= IE else 1 - u * u * (3 - 2 * u)
    a = np.asarray(Image.open(f'{E}/fx/f_{i:05d}.png').convert('RGB')).astype(float)
    Image.fromarray(np.clip(np.rint(a * x), 0, 255).astype(np.uint8)).save(f'{E}/seq_end2/F/f_{i:05d}.png')
PY
     for ((i=I0; i<=IE; i++)); do ln -s ../F/f_$(printf %05d $i).png $E/seq_end2/F8/F_$i.png; done
     echo "seq $(ls $E/seq_end2/F | wc -l)" ;;
  e_check) $UVP - $D $E $I0 $IE <<'PY'
import sys; import numpy as np; from PIL import Image
D, E, I0, IE = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:5])
ld = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int16)
nd = sum(int(not np.array_equal(ld(f'{D}/fx/f_{i:05d}.png'), ld(f'{E}/fx/f_{i:05d}.png'))) for i in range(I0, 7458))
print('fx の 6790〜7457 で元と違うコマ', nd)
p = None; rows = []
for i in range(7400, IE + 1):
    a = ld(f'{E}/seq_end2/F/f_{i:05d}.png'); m = np.asarray(Image.open(f'{E}/C/C_{i}.png').convert('RGB')).astype(np.int16) if i <= IE else None
    if p is not None: rows.append((i, round(float(np.abs(a - p).mean()), 3), round(float(np.abs(m - pm).mean()), 3), round(float(a.mean()), 2)))
    p = a; pm = m
for r in rows[::3] + rows[-4:]: print('i %d  diff(F) %.3f  diff(C 暗転前) %.3f  L %.2f' % r)
print('C のコマ間の差の最小（7460〜）', min(r[2] for r in rows if r[0] >= 7460), ' F の最小（〜7496）', min(r[1] for r in rows if r[0] < IE), ' 最後のコマの最大', int(ld(f'{E}/seq_end2/F/f_{IE:05d}.png').max()))
PY
  ;;
  *) echo "c|fx|seq|parity|flicker|e_world|e_c|e_fx|e_seq|e_check"; exit 1 ;;
esac
