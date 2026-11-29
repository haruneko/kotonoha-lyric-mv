"""[r1080 11-26] tools/sabi3_v14b_comp.py の倍率版（V6.R。遠くの細かい字の大きさ・余白、行の置き場 XF を R 倍。R=1 で元と同じ）。元は変えない。
3S v14b（11-25 夜）の 2D。tools/sabi3_v14_comp.py（v14 の 2D の直し：灯る句をばらす・一つの天の川・歌詞 1 倍・彩りが の奔流を減らす）を読み込み、
作者が仮当て（out/conte/sabi3/v14/check/cam_merged_pv_268_284.mp4）を見ての直しを足す（元は変えない）。後半の 3D は s3v14b_B（tools/sabi3_v14b.py）。範囲 6143〜6811。
作者「大体良いです。遠くに細かい文字が舞い上がるの入れてもう少し量増やしてほしいです。細かい読めないくらいの足したい感じ。」
  1 遠くで舞い上がる細かい字（読めない 3〜5 px）：世界の点（本人から 7〜45 m）から昇るだけ。出す区間は、背景で落ちる物のない所全部：
      255.96〜258.24（歌えよ！の後）、259.41〜268.6（を から語れよ！の引き）、268.6〜283.8（後半ぜんぶ）。字の原の寄り 258.24〜259.41（降る灰の言葉がある）には出さない。
      量は 259.41 の を から増え、269.12（さらさら の さ）からさらに増える。
  2 K4 の終わりで口が画の外に出ない（3D の狙い 1.43 m、tools/sabi3_v14b.py）。
  3 彩りが（276.18〜280.29）は天の川の帯が歌詞の後ろを明るく横切る → この区間だけ帯の明るさを 0.4 倍（帯は全カット同じ一本のまま）。
  4 K3（逆光の影）→ K4（明るい寄り）の明るさの跳び：K3 の終わり 1 秒で影を 0.78 → 0.45 に薄め、K4 の頭 0.5 秒は人物を 0.75 倍から戻す。
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/sabi3_v14b_comp.py frames [Fa Fb] | one F,F,.."""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
SRCB = os.environ.get('S14_B', 'out/work/sabi_conte/s3v14b_B/conte')
os.environ.setdefault('S14_B', SRCB)
for k, v in dict(S5_OUTF='out/work/sabi3_v14/comp', S5_OD='out/conte/sabi3/v14').items(): os.environ.setdefault(k, v)
import numpy as np
from PIL import Image
import s3r_v14 as C14
C13, C12 = C14.C13, C14.C12; V7, V6, PS, PA = C12.V7, C12.V6, C12.PS, C12.PA
W, H = C12.W, C12.H; sm = V6.sm; tF = V6.tF; R = V6.R
def smv(x): x = np.clip(x, 0.0, 1.0); return x * x * (3 - 2 * x)
AM, ACC = C12.AM, C12.ACC

# ------------------------------------------------------------ 1 遠くで舞い上がる細かい字
_rf = np.random.default_rng(1414)
NF = 14000
_ang = _rf.uniform(0, 2 * math.pi, NF); _rad = 7.0 + 38.0 * _rf.uniform(0, 1, NF) ** 1.3
FX, FY = _rad * np.cos(_ang), _rad * np.sin(_ang)
FT0 = np.concatenate([_rf.uniform(255.9, 258.2, 1000), _rf.uniform(259.41, 268.6, 4000), _rf.uniform(268.9, 283.8, NF - 5000)])
FV = _rf.uniform(0.35, 0.9, NF); FLIFE = _rf.uniform(4.0, 7.5, NF); FBR = _rf.uniform(0.35, 0.85, NF)
FCH = _rf.integers(0, len(PS.POOL), NF); FCOL = _rf.uniform(0, 1, NF)
def fine_gate(t):
    """背景で落ちる物がある間（字の原の寄り）は出さない"""
    return 0.0 if 258.235 <= t < 259.412 else 1.0
def fine_light(cam, t):
    out = np.zeros((H, W, 3))
    if fine_gate(t) <= 0: return out
    age = t - FT0; m = (age > 0) & (age < FLIFE)
    if not m.any(): return out
    ii = np.nonzero(m)[0]
    P = np.stack([FX[ii], FY[ii], 0.2 + FV[ii] * age[ii]], 1)
    x, y, z, fp = C12.proj_pts(P, cam)
    a = FBR[ii] * smv(age[ii] / 0.6) * (1 - smv((age[ii] - 0.6 * FLIFE[ii]) / (0.4 * FLIFE[ii])))
    px = fp * 0.16 / np.maximum(z, 1e-3)
    ok = (z > 2.0) & (x > -4 * R) & (x < W + 4 * R) & (y > -4 * R) & (y < H + 4 * R) & (a > 0.02)
    for i in np.nonzero(ok)[0]:
        sq = float(min(5.0 * R, max(3.0 * R, round(px[i] * 2 / R) / 2 * R))); g = PS.gmask(PS.POOL[FCH[ii[i]]], sq); h, w = g.shape
        x0, y0 = int(round(x[i] - w / 2)), int(round(y[i] - h / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xa >= xb or ya >= yb: continue
        c = FCOL[ii[i]]; col = AM[2] if c < 0.55 else (AM[0] if c < 0.84 else ACC * 1.1)
        out[ya:yb, xa:xb] += g[ya - y0:yb - y0, xa - x0:xb - x0, None] * col[None, None] * a[i] * 1.5
    return out
_grains0 = C12.grains_light
def grains14b(cam, t):
    gl, core = _grains0(cam, t)
    return gl, core + fine_light(cam, t) * 0.65
C12.grains_light = grains14b
_skyB14 = V6.sky_B
def sky_B14b(t, cam):
    im = _skyB14(t, cam)
    if 'loc' not in cam: return im
    L = fine_light(cam, t)
    if L.max() <= 0: return im
    a = np.asarray(im).astype(float); rgb = PS.screen(a[..., :3], L + PS.bloom(L, 1.0, 0.5))
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., 3:]], -1).astype(np.uint8), 'RGBA')
V6.sky_B = sky_B14b

# ------------------------------------------------------------ 3 彩りが の帯を弱める（同じ一本のまま）
_BBR2 = C12.BBR2.copy(); _FIBR = PS.FIBR.copy()
_sf14 = C14.sky_front14
def sky_front14b(cam, t, lit, gain=1.0):
    k = 0.4 if 276.18 <= t < 280.29 else 1.0
    if k < 1: C12.BBR2[:] = _BBR2 * k; PS.FIBR[:] = _FIBR * k
    try: return _sf14(cam, t, lit, gain)
    finally: C12.BBR2[:] = _BBR2; PS.FIBR[:] = _FIBR
C12.sky_front = sky_front14b; C14.sky_front14 = sky_front14b

# ------------------------------------------------------------ 4 K3（影）→ K4（寄り）の明るさの跳びを和らげる
def shadow14b(t):
    if 272.65 <= t < 276.18: return 0.62      # 手の横の逆光（元のまま）
    if 276.18 <= t < 280.29: return 0.78 - 0.33 * sm((t - 279.29) / 1.0)
    return 0.0
V6.shadow_amt = shadow14b
_bodyB0 = V6.body_B
def body_B14b(F, t):
    ch = _bodyB0(F, t)
    if 280.29 <= t < 280.80:
        k = 0.75 + 0.25 * sm((t - 280.29) / 0.5)
        a = np.asarray(ch).astype(float); a[..., :3] *= k; ch = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return ch
V6.body_B = body_B14b

# ------------------------------------------------------------ 歌詞の置き場（1 倍のまま、体にかからない所へ）
#   さらさら（268.6〜272.65）は 2 つの行が層の中で違う所に出るので、2 つ目の行（270.92〜）から新しい置き場（前の行は 270.9 で消えている）。
#   1 つ目は正面の手の画の左の空き、2 つ目は右の空き。舞う（280.29〜）は 0.94 倍になっていたのを 1 倍に。
V6.CUTB.insert(3, (270.92, (0.85, 0.30)))
_x1 = V6.XF.get(1); V6.XF.clear(); V6.XF[1] = _x1
V6.XF[2] = tuple(v * R for v in (293.0, 93.5, 176, 116)) + (1.0,)
V6.XF[3] = tuple(v * R for v in (302.0, 83.0, 425, 83)) + (1.0,)
V6.XF[6] = tuple(v * R for v in (237.0, 188.5, 350, 188)) + (1.0,)

F0, F1 = 6143, 6811
def frames(a=F0, b=F1):
    od = V6.OUTF; os.makedirs(od, exist_ok=True)
    for F in range(a, b + 1):
        p = f'{od}/F_{F}.png'
        if os.path.exists(p) and not os.environ.get('S14_REDO'): continue
        C13.frame13(F).save(p)
        if F % 48 == 0: print('LOG comp', F, round(tF(F), 2), flush=True)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
    elif m == 'one':
        od = os.environ.get('S14_ONE', 'out/work/sabi3_v14/test_b'); os.makedirs(od, exist_ok=True)
        for F in sys.argv[2].split(','): C13.frame13(int(F)).save(f'{od}/F_{F}.png')
