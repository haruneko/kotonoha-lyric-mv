"""[r1080 11-26] 3S の終わり〜1A′ の頭（通しのコマ 6620〜6809、v63g）の 2D の倍率版。v63g の作り（tools/v72_final.sh comp＝tools/sabi3_v67_comp.py comp）を、
3S の倍率版の塔（tools/r1080/s3r/s3r_run.py、R＝S3R_W/480）の上に同じ直しを掛けて描く。元のスクリプトは変えない。
  v67 comp の直し（v65・v66 から）：280.29 の段のなめらか化（天の川の帯 0.4→1、2D の昇る粒 0.25→1、色の字の光 1.7→1、奥の粒 k）、
  歌詞は句ごとに上から落として置く（tools/s3_phrase_drop.py：V67_PHV=2、置き場 V67_SPOTS は 480 の座標、V67_SHK 間に の影）。
  人物の層：S3END_B（6620〜6628 は 3S の B＝K2 の画、6629〜 は W3。tools/r1080/s3end_run.sh が c_/w_/proj を一つの dir に繋ぐ）。
  env：S3R_W（480／1920）、S3R_OUT（出力、新しい名前）、S3END_B、S5_LINES、S5_SLAM、S3R_XF（6620〜6628 の行の置き場）、V67_SPOTS、V67_PHV、V67_SHK
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/r1080/s3end_2d_r.py Fa Fb   （480 の確かめは 6629 6809 を一本で＝元と同じ）"""
import inspect, json, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
sys.path.insert(0, ROOT + '/tools/r1080/s3r'); sys.path.insert(1, ROOT + '/tools')
B3 = os.environ['S3END_B']; os.environ['S3R_B'] = B3; os.environ['S3R_ADD'] = '1'
import s3r_run as RUN
import numpy as np
from PIL import Image, ImageFilter
C16 = RUN.C16; C15 = C16.C15; C14b = C15.C14b; C14 = C14b.C14; C12 = C14.C12; V6 = RUN.V6; PS = C12.PS
V7 = sys.modules['s3r_v7']; sm = V6.sm; tF = V6.tF; W, H = V6.W, V6.H; OUT = RUN.OUT
# 後半の人物の層（6728〜 の S7_B2 も同じ dir）と投影
V7.SRC_B2 = B3
for k, v in json.load(open(B3 + '/proj_anim.json')).items(): V6.PROJ[int(k) + V6.FOFF] = v
X0, X1 = 279.8, 280.8
def wx(t): return sm((t - X0) / (X1 - X0))
def sky_front65(cam, t, lit, gain=1.0):
    k = 0.4 + 0.6 * wx(t) if 276.18 <= t < X1 else 1.0
    if k < 1: C12.BBR2[:] = C14b._BBR2 * k; PS.FIBR[:] = C14b._FIBR * k
    try: return C14b._sf14(cam, t, lit, gain)
    finally: C12.BBR2[:] = C14b._BBR2; PS.FIBR[:] = C14b._FIBR
C12.sky_front = sky_front65; C14.sky_front14 = sky_front65
s12 = inspect.getsource(C12.sky_B12)
o1 = "    elif 280.29 <= t < 283.82: k = 1.0 * (1 - sm((t - 282.8) / 1.0))\n    elif 268.6 <= t < 283.82: k = 0.45 * V6.cprog(t)\n"
assert s12.count(o1) == 1
s12 = s12.replace(o1, "    elif 268.6 <= t < 283.82:\n        _w = sm((t - 279.8) / 1.0); k = (1 - _w) * 0.45 * V6.cprog(t) + _w * (1 - sm((t - 282.8) / 1.0))\n")
o2 = "    if 280.29 <= t < 283.82:"; assert s12.count(o2) == 1
o3 = "col = (ACC if ac[i] else AM[0]) * br[i] * k"; assert s12.count(o3) == 1
s12 = s12.replace(o2, "    if 279.8 <= t < 283.82:").replace(o3, o3 + " * sm((t - 279.8) / 1.0)").replace("def sky_B12(", "def sky_B65(")
exec(compile(s12, C12.__file__, 'exec'), C12.__dict__)
C14._skyB12 = C12.sky_B65
def _rise_B65(im, t, cam):
    saved = C12._skyB0; C12._skyB0 = lambda t_, c_: im
    k0 = C12.RISEB['br'].copy()
    if 276.18 <= t < X1: C12.RISEB['br'] = k0 * (0.25 + 0.75 * wx(t))
    try: return C14._skyB12(t, cam)
    finally: C12._skyB0 = saved; C12.RISEB['br'] = k0
C14._rise_B = _rise_B65
def glow65(rgba, k=0.8):
    t = tF(C14.V7.CUR['F'])
    g = C14._glow7(rgba, k) if C14._glow7 else rgba
    if 276.18 <= t < X1:
        f = 1.7 - 0.7 * wx(t)
        a = np.asarray(g).astype(float) * f; g = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return g
g14 = C14.glow14
for mod in (C15, C14):
    for nm, fn in list(vars(mod).items()):
        if fn is g14: setattr(mod, nm, glow65); print('LOG glow patched', mod.__name__, nm, flush=True)
if V6.glow_small is g14: V6.glow_small = glow65
# 歌詞：句ごとに上から落とす
import s3_phrase_drop as PD
assert PD.W == W, (PD.W, W)
_PH = {}
def phr():
    if 'P' not in _PH: _PH['P'] = PD.Phrases(lambda t: next((im for k, im in V6.line_layers(t) if k == 'text' and im is not None), None), tF)
    return _PH['P']
SPOTS = {k: tuple(v) for k, v in json.load(open(os.environ['V67_SPOTS'])).items()}
_pl0 = C15._pl
def put_lines67(img, t, alpha=1.0):
    if not (276.18 <= t < 283.82): return _pl0(img, t, alpha)
    sp0 = V6.sprites; V6.sprites = lambda name, t0: [q for q in sp0(name, t0) if t0 + (q['f0'] - 1) / 24 < 276.18]
    try: V6.put_falls(img, t, alpha)
    finally: V6.sprites = sp0
    if alpha <= 0.01: return
    PD.draw(img, phr(), SPOTS, t)
C15._pl = put_lines67
print('LOG s3end_2d_r W', W, 'B', B3, 'PHV', os.environ.get('V67_PHV'), 'SHK', PD.SHK, 'spots', SPOTS, flush=True)
if __name__ == '__main__':
    a, b = int(sys.argv[1]), int(sys.argv[2])
    os.makedirs(OUT, exist_ok=True)
    X4 = V6.XF.get(4)
    for F in range(a, b + 1):
        p = f'{OUT}/F_{F}.png'
        if os.path.exists(p): continue
        # v63g（480）は 6629 から描き直した塔が 272.65 のカット（零れど）の行の置き場を人物なしで計算し直していた（ty 176→80）。6629 から先の 零れど の字（行・落ちる字）はその値
        V6.XF[4] = X4 if (F < 6629 or X4 is None) else (X4[0], X4[1], X4[2], X4[3] * 80 / 176, X4[4])
        C16.C13.frame13(F).save(p)
        if F % 24 == 0: print('LOG comp', F, flush=True)
