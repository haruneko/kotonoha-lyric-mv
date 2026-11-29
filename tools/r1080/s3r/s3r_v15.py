"""[r1080 11-26] tools/sabi3_v15_comp.py の写し（読み込む先を s3r_* に替えただけ。画素の値は持たない）。元は変えない。
3S v15（11-25 夜）の 2D。tools/sabi3_v14b_comp.py（v14b）を読み込み、作者（通し v48）の直しだけ足す（元は変えない）。範囲 6143〜6860（〜285.79）。
作者「ちゃんと最後の微笑みは真正面にしてほしい。真正面の笑みをラスサビに入る時の奔流が消して1A'にしてほしい。さらさらー以降の光はちょっと足りないかも」
  1 舞う の寄り込みの 3D は s3v15_B4（tools/sabi3_v15.py、正面の微笑みで終わり 286.8 まで続く）。283.82 より後ろは 1A′ の行（ひとつ ふたつ）を描かない
    （金の奔流で消して 1A′ へ渡す担当が重ねる。行はその担当の画で出す）。
  2 さらさら（268.6）以降の光：3D の昇る色の字の光を 1.5 倍（彩りが は v14b の 1.7 倍に掛けて約 2.1 倍）、2D の昇る粒を 1.25 倍、遠くの細かい字を 1.2 倍。
    昇る色の字を一番強く上げ、細かい物は少しだけ（細かい奔流に負けない釣り合いを保つ）。
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/sabi3_v15_comp.py frames [Fa Fb]"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
for k, v in dict(S7_B2='out/work/sabi_conte/s3v15_B4/conte', S5_OUTF='out/work/sabi3_v15/comp', S5_OD='out/conte/sabi3/v15').items(): os.environ.setdefault(k, v)
import numpy as np
from PIL import Image
import s3r_v14b as C14b
C14, C13, C12 = C14b.C14, C14b.C13, C14b.C12; V7, V6 = C12.V7, C12.V6
tF = V6.tF

_glow = V6.glow_small
def glow15(rgba, k=0.8):
    g = _glow(rgba, k)
    if tF(V7.CUR['F']) >= 268.6:
        a = np.asarray(g).astype(float) * 1.5; g = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return g
V6.glow_small = glow15
C12.RISEB['br'] = C12.RISEB['br'] * 1.25
_fine = C14b.fine_light
def fine15(cam, t):
    L = _fine(cam, t); return L * 1.2 if t >= 268.6 else L
C14b.fine_light = fine15
_pl = V6.put_lines
def put_lines15(img, t, alpha=1.0):
    if t >= 283.82: return      # 1A′ の行は奔流の担当の画で
    _pl(img, t, alpha)
V6.put_lines = put_lines15

F0, F1 = 6143, 6860
def frames(a=F0, b=F1):
    od = V6.OUTF; os.makedirs(od, exist_ok=True)
    for F in range(a, b + 1):
        p = f'{od}/F_{F}.png'
        if os.path.exists(p) and not os.environ.get('S15_REDO'): continue
        C13.frame13(F).save(p)
        if F % 48 == 0: print('LOG comp', F, round(tF(F), 2), flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
