"""[r1080 11-26] tools/palette_amber_3s.py の写し（読み込む先を s3r_* に替えただけ。3S で使う所に画素の値はない）。元は変えない。
[palette_amber 11-25 夜] 3 番サビの色の見本（静止画だけ）。tools/sabi3_v7_comp.py（v7s3＝通し v42 の 3S）を読み込み、色と空だけ差し替える（元は変えない）。
作者 11-25 夜：琥珀と少しの差し色、茜の空はやめる。差し色は静止画で並べて決める。
替える所：
  1 色の組 PAL（8 色：琥珀・薔薇・青緑・淡金・空色・水色・藤・淡金）→ 琥珀の系統 4 色＋差し色 1（元の空色の席だけ）。
    叩きつけのまわりの 5 色（hue_field）・灯る句（lit7）・剥がれて昇る字・後半の帯は PAL から引くので一緒に替わる。
  2 後半の 3D の色の字（w_ 層）：画素の色相で元の PAL のどれかを見分け、新しい組の色へ（明るさ・彩度の量は保つ）。2D の見当。
  3 空：前半（base7）・後半（sky_B）とも 2S の星の台帳（tools/palette_amber_sky.py）をそのコマのカメラで写す。後半の茜・地平の橙の帯・色の雲の帯はなし。
    色づく星：歌え「よ」！（255.88）で一度灯って 258.24 までに褪せる、語れ「よ」！（262.94）でもっと灯って一部が残る、さらさら（268.6〜）から増え、彩りが（276.18〜）で空いっぱい。
  4 人物の色の光（body_B）：橙・藤・桃 → 琥珀と差し色。
usage: PA_VAR=A|B|C|D PA_OUT=<dir> uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/palette_amber_3s.py F,F,..."""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
os.environ.setdefault('S7_B2', 'out/work/sabi_conte/s3v7_B_s3all/conte')      # v7s3（splice_v42.sh）
import numpy as np
from PIL import Image as _PILImage
import s3r_v7 as V7
V6 = V7.V6
import s3r_pas as PS
from matplotlib.colors import rgb_to_hsv

VAR = os.environ.get('PA_VAR', 'A')
W, H = V6.W, V6.H
AM = PS.AMBER
ACC = PS.ACCENTS.get(VAR) or AM[1]
OLD8 = [tuple(c) for c in V6.PAL]
NEW8 = [AM[0], AM[3], AM[1], AM[2], ACC, AM[0], AM[1], AM[2]]
V6.PAL[:] = NEW8      # V7.PAL も同じ list

# ---- 色づく星の量
def lit3(t):
    if t < 255.88: return 0.0
    if t < 262.94:
        return 0.03 + 0.34 * V6.sm((t - 255.88) / 0.12) * math.exp(-max(0.0, t - 256.0) / 0.9)
    if t < 268.6:
        return 0.12 + 0.46 * V6.sm((t - 262.94) / 0.12) * math.exp(-max(0.0, t - 263.06) / 1.4)
    c = V6.cprog(t)
    return 0.12 + 0.80 * c
CAM_LAST = {}
def cam_of(F):
    r = V6.pj(F)
    if r: CAM_LAST['c'] = r['cam']; return r['cam']
    return CAM_LAST.get('c')

# ---- 前半の空（base7 の差し替え：z は使わず、カメラのレンズで台帳を写す）
def base7_pa(z):
    F = V7.CUR['F']; t = V6.tF(F); cam = cam_of(F)
    img = PS.night_grad(W, H, (9, 12, 30), (18, 24, 50))
    if cam is not None:
        acc, lacc = PS.sky_light(W, H, cam, t, lit3(t), VAR, gain=1.0)
        img = PS.screen(img, acc)
        if lacc.max() > 0: img = PS.screen(img, PS.bloom(lacc, 1.0, 1.5))
    return np.clip(img, 0, 255).astype(np.uint8)
V7.base7 = base7_pa

# ---- 後半の空（茜なし、夜の星空。地平より下は字の原の暗い地）
WASH = float(os.environ.get('PA_WASH', '0'))      # 昇った彩りの照り返しで空気が染まる量（0＝なし）
def sky_B_pa(t, cam):
    c = V6.cprog(t); fw = cam['fwd']; pitch = math.asin(max(-1, min(1, fw[2])))
    fpx = cam['lens'] / 36.0 * W; hy = H / 2 + fpx * math.tan(pitch)
    ys = np.arange(H)[:, None].astype(float)
    u = np.clip((hy - ys) / (fpx * 0.9), 0, 1)
    top, hor = np.array((8, 10, 26.)), np.array((22, 27, 48.))
    s = hor + (top - hor) * (u ** 0.6)[..., None]
    s = s + np.array(AM[0], float)[None] * (0.10 * WASH * c * np.exp(-u / 0.18))[..., None]
    gd = np.array((13, 14, 21.))
    gnd = gd + (np.array((26, 28, 38.)) - gd) * np.exp(-np.clip(ys - hy, 0, None) / 30.0)[..., None]
    s = np.where((ys > hy)[..., None], gnd, s)
    img = s * np.ones((1, W, 1))
    acc, lacc = PS.sky_light(W, H, cam, t, lit3(t), VAR, gain=1.0, above=True)
    img = PS.screen(img, acc)
    if lacc.max() > 0: img = PS.screen(img, PS.bloom(lacc, 1.0, 1.5))
    nv = V6.sm((t - 288.6) / 1.6)
    if nv > 0:
        gy = np.linspace(0, 1, H)[:, None, None]; navy = V6.NAVY_T * (1 - gy) + V6.NAVY_B * gy
        img = img * (1 - nv) + navy * nv
    return _PILImage.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
V6.sky_B = sky_B_pa

# ---- 3D の色の字（w_ 層）の色を替える
_OH = np.array([rgb_to_hsv(np.array(c, float) / 255)[0] for c in OLD8]) * 360
def recolor(im):
    a = np.asarray(im.convert('RGBA')).astype(float); rgb = a[..., :3] / 255
    hsv = rgb_to_hsv(np.clip(rgb, 0, 1)); h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    m = s > 0.12
    if not m.any(): return im
    d = np.abs(((h[..., None] - _OH[None, None]) + 180) % 360 - 180)
    idx = d.argmin(-1)
    nc = np.array(NEW8, float)[idx] / 255 / (np.array(OLD8, float).max(-1)[idx] / 255)[..., None]      # 新しい色の明るさの差を残す（くすんだ色はくすんだまま）
    k = np.clip(s / 0.55, 0, 1)[..., None]
    out = v[..., None] * (1 - k) + nc * v[..., None] * k
    rgb = np.where(m[..., None], out, rgb)
    return _PILImage.fromarray(np.concatenate([np.clip(rgb * 255, 0, 255), a[..., 3:]], -1).astype(np.uint8), 'RGBA')
class _ImgProxy:
    def __getattr__(self, k): return getattr(_PILImage, k)
    def open(self, p, *aa, **kk):
        im = _PILImage.open(p, *aa, **kk)
        if '/w_' in str(p): return recolor(im)
        return im
V6.Image = _ImgProxy()

# ---- 人物の色の光（橙・藤・桃 → 琥珀・差し色）
import inspect
_src = inspect.getsource(V6.body_B)
for a_, b_ in (('np.array((150, 120, 255.))', 'np.array(%r, float)' % (tuple(float(x) for x in ACC),)),
               ('np.array((240, 110, 170.))', 'np.array(%r, float)' % (tuple(float(x) for x in AM[3]),)),
               ('np.array((255, 150, 90.))', 'np.array(%r, float)' % (tuple(float(x) for x in AM[0]),))):
    assert _src.count(a_) == 1, a_; _src = _src.replace(a_, b_)
exec(_src, V6.__dict__)

if __name__ == '__main__':
    od = os.environ['PA_OUT']; os.makedirs(od, exist_ok=True)
    for F in sys.argv[1].split(','):
        V7.frame7(int(F)).save(f'{od}/F_{F}.png')
