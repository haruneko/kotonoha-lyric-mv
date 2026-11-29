"""[r1080 11-26] tools/sabi3_v16_comp.py の写し（後半の人物の層を S3R_B で替えられるだけ。画素の値は持たない）。元は変えない。
3S v16（11-25 夜）の 2D。tools/sabi3_v15_comp.py（v15）を読み込み、作者（通し v49）の直しだけ足す（元は変えない）。範囲 6143〜6860。
作者「宵闇色をちゃんと反映してないのダメだし二コマ落ちはやってほしい、雰囲気は良い」
  1 宵闇の色（L-x）：人物には 1S と同じ掛け算 (0.66, 0.70, 0.84) だけにする。後半の人物に足していた次の 2 つをやめる：
      ・逆光の影（272.65〜280.29、手の横・零れど・彩りが）：人物を暗くし、茜の縁の光 (255,176,140) を足していた（palette でも縁の色は橙のまま）
      ・色の光（268.6〜270.88 と 280.29〜283.82）：顔・髪・手に琥珀と藤の光をスクリーンで足していた
    影をやめたので、v14b の「舞う の頭 0.5 秒を 0.75 倍から戻す」もやめる（明るさの跳びの元がなくなる）。
  2 2 コマ打ち：後半の 3D は s3v16_B（399〜678）・s3v16_B4（679〜812）（tools/sabi3_v16.py、体は 2 コマ、カメラ・字・物理は毎コマ）。前半 A（s3v12_A）は元から 2 コマ。
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/sabi3_v16_comp.py frames [Fa Fb]"""
import os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
for k, v in dict(S14_B=os.environ.get('S3R_B', 'out/work/sabi_conte/s3v16_B/conte'), S7_B2='out/work/sabi_conte/s3v16_B4/conte', S5_OUTF=('out/work/sabi3_v16_rim/comp' if os.environ.get('S16_RIM') == 'on' else 'out/work/sabi3_v16/comp'), S5_OD='out/conte/sabi3/v16').items(): os.environ[k] = v
import s3r_v15 as C15
C14b = C15.C14b; C13 = C15.C13; V6 = C15.V6; tF = V6.tF
V6.shadow_amt = lambda t: 0.0
V6.light_amt = lambda t: 0.0
V6.body_B = C14b._bodyB0

# ------------------------------------------------------------ オレンジの縁の切り替え（作者 11-25 夜「らららららのなかではりりせもオレンジの輪郭に囲まれているべきか、そうでなければ色あせたい」、未決）
#   S16_RIM=off（既定）：縁なし、宵闇の色だけ。S16_RIM=on：全カット（前半 A・後半 B）の人物に同じ縁を付ける（暗くはしない。色は元の逆光の縁と同じ (255,176,140)、0.85）。
import numpy as np
from PIL import Image, ImageFilter, ImageChops
RIM = os.environ.get('S16_RIM', 'off') == 'on'
RIM_COL = np.array((255, 176, 140.)); RIM_K = 0.85
def add_rim(ch):
    a = ch.split()[3]
    rim = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(5))).filter(ImageFilter.GaussianBlur(1))
    r = np.clip(np.asarray(rim).astype(float) / 255.0, 0, 1)[..., None] * RIM_K
    arr = np.asarray(ch).astype(float); arr[..., :3] = arr[..., :3] * (1 - r) + RIM_COL * r
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
if RIM:
    _bA = V6.body_A
    def body_A_rim(F):
        ch, a = _bA(F); return add_rim(ch), a
    V6.body_A = body_A_rim
    _bB = V6.body_B
    V6.body_B = lambda F, t: add_rim(_bB(F, t))
F0, F1 = 6143, 6860
def frames(a=F0, b=F1):
    od = V6.OUTF; os.makedirs(od, exist_ok=True)
    for F in range(a, b + 1):
        p = f'{od}/F_{F}.png'
        if os.path.exists(p) and not os.environ.get('S16_REDO'): continue
        C13.frame13(F).save(p)
        if F % 48 == 0: print('LOG comp', F, round(tF(F), 2), flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
