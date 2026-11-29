#!/bin/bash
# [r1080 11-26] A1・題字（通しの 0〜1051＝0〜43.82）を 1920x1080 の連番で組む。今の通しの A1（tools/v60_rebuild.sh a1：
#   WORK=… CRED_R=1 CRED_STEP="35.89 36.77" SC=sc_c2 TITLE=_v32_title_sub22_fall4 A1C=_v32_c_v8 LYR=lyfall_v57/a1_text_h2 VAR=D tools/a1v4_scoop_v39.sh、
#   そのあと 1052 コマに切って 480 へ縮めた a1seg_v60b）と同じ組み方で、W・H を 1920x1080 にし、画素で書いた値だけ倍率 K＝1080/360＝3 で伸ばす：
#     - 歌詞の影 gblur sigma 7 → 21（comp）
#     - 彼女の層の被写界深度 BLUR 1.0 → 3.0（色と α の gblur）
#     - クレジットの影 shadowx/shadowy 1 → 3（字の大きさは h* なのでそのまま）
#     - 撮影処理は tools/fx1080.py（粒は base_h=360）。30.1 までと以降で別の値（元と同じ）
#   元は途中を mp4（crf 12〜14）で渡していたが、ここでは無劣化（PNG／yuv444p の中だけ）で渡す。
#   題字の静止マスク mask.png は W・H に対する割合の式なのでそのまま。VAR=D・CRED_R=1 の枝だけを写した（ほかの案・STILL・FLICK は無い）。
# 入力（すべて 1920x1080）：out/work/r1080/a1/{c（0.0＝f_0001）, title（30.1＝f_0001）, sc（透明、0＝f_0001）}、歌詞 LYR（既定 out/work/r1080/a1/text_h2）
# 出力：<out>/{comp, v, q, F}/f_%05d.png（通しのコマ番号 0〜1051。F が assemble_1080 の素）、<out>/times.txt
# usage: bash tools/r1080/a1_compose.sh [出力 dir（既定 out/work/r1080/a1/seq、無いこと）]
set -e
W=1920; H=1080; FPS=24; K=3
: "${LM_ROOT:?source lm_env.sh first}"
ROOT="$LM_ROOT"; cd $ROOT
O=${1:-out/work/r1080/a1/seq}; [ -e $O ] && { echo "既にある $O"; exit 1; }
R=out/work/r1080/a1; A1C=$R/c; TITLE=$R/title; SC=$R/sc; LYR=${LYR:-$R/text_h2}
for d in $A1C $TITLE $SC $LYR; do [ -e $d/f_0001.png ] || { echo "無い $d"; exit 1; }; done
FONT=${LM_FONT_DIR_WSL}/NotoSerifJP-VF.ttf
mkdir -p $O/comp $O/v $O/q $O/F; T=$O/times.txt; t0=$(date +%s)
# 題字は 30.1〜43.82 で 329 コマ（480 の _v32_title_sub22_fall4.mp4 も 329）。722＋329＝1051 なので最後の 1 コマ（1051）は複製（tpad）
N=1052; NA=722; TA=29.5; TS=30.07
# ---- 背景：A1 の世界 0〜30.08（722 コマ）＋題字 30.1〜、歌詞（影つき）を重ねる ----
ffmpeg -loglevel error -y -framerate $FPS -i $A1C/f_%04d.png -framerate $FPS -i $TITLE/f_%04d.png -framerate $FPS -i $LYR/f_%04d.png -filter_complex \
  "[0:v]trim=end_frame=$NA,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0,settb=1/$FPS,fps=$FPS,tpad=stop_mode=clone:stop=1,format=yuv444p[w];[2:v]format=rgba,setpts=PTS-STARTPTS,split[l][l2];[l2]colorchannelmixer=rr=0:rg=0:rb=0:gr=0:gg=0:gb=0:br=0:bg=0:bb=0:ra=0:ga=0:ba=0:aa=0.7,lutrgb=r=3:g=4:b=12,gblur=sigma=$((7 * K))[sh];[w][sh]overlay=eof_action=pass:format=auto[w2];[w2][l]overlay=eof_action=pass:format=auto[v]" \
  -map '[v]' -frames:v $N -pix_fmt rgb24 -start_number 0 $O/comp/f_%05d.png
echo "comp $(( $(date +%s)-t0 ))s" >> $T; t0=$(date +%s)
# ---- 彼女の層（VAR D）----
DIM=0.66; SAT=0.70; NAVY=0.18; BLUR=$((1 * K)).0; OP=0.95; KM=0.55; TR=1; TG=1; TB=1
MY=0.47; TOP=0.45
ffmpeg -loglevel error -y -f lavfi -i color=c=black:s=${W}x${H} -frames:v 1 -vf \
  "format=gray,geq=lum='255*(1-$KM*exp(-pow((X/W-0.5)/0.27,2)-pow((Y/H-$MY)/0.15,2)))*(1-$TOP*max(0,1-Y/H/0.38))'" $O/mask.png
HER="[1:v]format=rgba,setpts=PTS-STARTPTS+$TA/TB,split[h0][hA];
     [hA]alphaextract,split[ha1][h3a];[ha1]gblur=sigma=$BLUR[ha0];
     [h0]format=yuv444p,eq=saturation=$SAT,format=rgb24,
         lutrgb=r='val*$DIM*$TR*(1-$NAVY)+$NAVY*22':g='val*$DIM*$TG*(1-$NAVY)+$NAVY*26':b='val*$DIM*$TB*(1-$NAVY)+$NAVY*52',gblur=sigma=$BLUR,format=gbrp[hc];
     [h3a]nullsink;[hc]null[hb];
     [ha0][2:v]blend=all_mode=multiply,lutyuv=y='val*$OP'[ha];
     [hb][ha]alphamerge[her]"
FG="$HER;
   [0:v]format=gbrp,split[base][src];
   [base][her]overlay=eof_action=pass:format=gbrp:enable='gte(t,$TS)'[v0];
   [v0]format=gbrp[v1];
   [src]format=gbrp[src2];
   [v1][src2]blend=all_mode=lighten:enable='gte(t,$TA)',format=gbrp[v]"
ffmpeg -loglevel error -y -framerate $FPS -start_number 0 -i $O/comp/f_%05d.png -start_number 73 -framerate $FPS -i "$SC/f_%04d.png" -loop 1 -framerate $FPS -i $O/mask.png \
  -filter_complex "$FG" -map '[v]' -frames:v $N -pix_fmt rgb24 -start_number 0 $O/v/f_%05d.png
echo "her $(( $(date +%s)-t0 ))s" >> $T; t0=$(date +%s)
# fx の --set は直後の 1 つしか読まない（fx.py）。元の a1v4_scoop_v39.sh で実際に効いていたのは前半 gmap_op=0.25、後半 glow_thr=210 だけなので、それだけを渡す（同じ見え）
# ---- 撮影処理：30.1 まで（0〜722）と以降（723〜1051）で別（a1v4_scoop_v39.sh と同じ値）----
mkdir -p $O/v1 $O/v3   # 前半・後半を別の連番（リンク）にして別々に処理
for ((i=0; i<N; i++)); do f=$(printf %05d $i); if [ $i -lt 723 ]; then ln -s ../v/f_$f.png $O/v1/f_$f.png; else ln -s ../v/f_$f.png $O/v3/f_$f.png; fi; done
python3 tools/fx1080.py apply $O/v1/f_%05d.png $O/q/f_%05d.png satsuei+gmap+grain --base-h 360 --start 0 --out-start 0 --set gmap_op=0.25 >/dev/null
python3 tools/fx1080.py apply $O/v3/f_%05d.png $O/q/f_%05d.png satsuei+leak+grain --base-h 360 --start 723 --out-start 723 --set glow_thr=210 >/dev/null
echo "fx $(( $(date +%s)-t0 ))s" >> $T; t0=$(date +%s)
# ---- クレジット（CRED_R=1、CRED_STEP="35.89 36.77"、VAR D）----
# 11-26 夜 作者：作詞も同じ名前なので「作曲」→「作詞・作曲」（位置・字・出る時刻は同じ。右揃えなので左へ伸びる）。480 では tools/a1v4_scoop_v39.sh の CRED_R=1 の枝（drawtext の text='作曲　Hal@修羅場P'）
TD=42.85; C1=35.89; C2=36.77
mk() { echo "if(lt(t,$1),0,if(lt(t,$1+0.6),(t-$1)/0.6,if(lt(t,$TD),1,if(lt(t,$TD+0.6),1-(t-$TD)/0.6,0))))"; }
AL1=$(mk $C1); AL2=$(mk $C2)
DT1="fontfile='$FONT':fontcolor=0xEDE9E0:shadowcolor=0x05060F:shadowx=$K:shadowy=$K:alpha='$AL1'"; DT2="fontfile='$FONT':fontcolor=0xEDE9E0:shadowcolor=0x05060F:shadowx=$K:shadowy=$K:alpha='$AL2'"
CRED="drawtext=$DT1:text='歌　彩澄りりせ':fontsize=h*0.046:x=W*0.955-text_w:y=h*0.675,
      drawtext=$DT1:text='Synthesizer V':fontsize=h*0.028:x=W*0.955-text_w:y=h*0.735,
      drawtext=$DT2:text='作詞・作曲　Hal@修羅場P':fontsize=h*0.042:x=W*0.955-text_w:y=h*0.795,
      drawtext=$DT2:text='モデル　ISAO':fontsize=h*0.042:x=W*0.955-text_w:y=h*0.855,
      drawtext=$DT2:text='© AHS':fontsize=h*0.028:x=W*0.955-text_w:y=h*0.915"
ffmpeg -loglevel error -y -framerate $FPS -start_number 0 -i $O/q/f_%05d.png -vf "$CRED" -frames:v $N -pix_fmt rgb24 -start_number 0 $O/F/f_%05d.png
echo "cred $(( $(date +%s)-t0 ))s frames=$(ls $O/F | wc -l)" >> $T
cat $T
