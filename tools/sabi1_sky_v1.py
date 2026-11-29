"""[1S 空 v1 11-26] 1 番サビの空を 2S・3S と同じ形にする（計画 docs/sabi1_sky_unify_plan_v1.md）。tools/sabi1_v22_2d.py（通しの 1S）を読み込み、空だけ差し替える（元は変えない）。
作者 11-25「一番が違いすぎて二番以降に揃えるべき…形を一貫させるべき」、11-26 イメージ図（out/conte/sky_unify_mock）「これでよい」、
  空の明るさ「2S・3S の暗さに合わせる」、天の川「3S の大円に揃える」、色は琥珀＋差し色 C、「よ！」で琥珀が灯るのは残す。
  - 地：3S の sky_B14 と同じ色（上 (6,8,20) → 地平 (16,20,40)）。1S は地面が無いので地平より下は地平の色、星も切らない
  - 星・帯：3S の sky_front14 と同じ選び方・強さ（台帳 seed 77、帯は POLE2／BANDV2 seed 2525 を同じ式で作る）。地平の薄れ（EXT）は掛けない
  - よ！（100.58）：lit1（イメージ図と同じ）。125.9〜127.4 で色が抜け、127.1〜128.6 で星が薄れて地が間奏1 の灰紺（SKY_G）へ
  - 入り：99.36〜99.70 で Bメロの地から新しい空へ（今の bg_grad の溶かしと同じ時刻）
  - 灯る星は 3S で間引いた星からも出る（S1K_LITALL=1、既定。灯っていない間の星の数は 3S と同じ）
  - 背景の句：琥珀の系統（S.PAL）。照り返し：S1K_REFL 倍（既定 0.6）
usage: source out/work/sabi_conte/kpenv_v17.sh; NO_GLYPH=1 SRC_TAG=v20b S1K_OUT=<dir> uv run --with pillow --with numpy --with scipy python3 tools/sabi1_sky_v1.py f,f,..|a:b:step"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image
import sabi1_v22_2d as V22
S = V22.S
import palette_amber_sky as PS
W, H = S.W, S.H
SC = W / 480.0
AM = [np.array(c, float) for c in PS.AMBER]
REFL = float(os.environ.get('S1K_REFL', '0.6'))
LITALL = os.environ.get('S1K_LITALL', '1') == '1'
LITW = float(os.environ.get('S1K_LITW', '1.0')); LB = float(os.environ.get('S1K_LB', '1.5')); BLK = float(os.environ.get('S1K_BLK', '2.0'))
S.PAL = tuple(PS.AMBER)

# ---- 3S の天の川（tools/sabi3_v12_comp.py:53〜58 と同じ式・同じ乱数。読み込むと 3S の連鎖が環境を変えるので写す。check_band() で一致を確かめる）
_d0 = np.array((0.0, 1.0, 0.18)); _d0 /= np.linalg.norm(_d0)
_pa = np.cross(_d0, np.array((1.0, 0, 0))); _pa /= np.linalg.norm(_pa)
POLE2 = math.cos(math.radians(35)) * _pa + math.sin(math.radians(35)) * np.array((1.0, 0, 0)); POLE2 /= np.linalg.norm(POLE2)
if POLE2[2] < 0: POLE2 = -POLE2
_r3 = np.random.default_rng(2525); NB2 = 60000
_e1 = np.cross(POLE2, np.array((0, 0, 1.0))); _e1 /= np.linalg.norm(_e1); _e2 = np.cross(POLE2, _e1)
_th = _r3.uniform(-math.pi, math.pi, NB2); _off = _r3.normal(0, 0.028, NB2) * (1 + 0.5 * np.sin(3 * _th) ** 2)
BANDV2 = ((np.cos(_th)[:, None] * _e1[None] + np.sin(_th)[:, None] * _e2[None]) * np.cos(_off)[:, None] + POLE2[None] * np.sin(_off)[:, None]).astype(np.float32)
BBR2 = _r3.uniform(0.2, 0.8, NB2) * np.exp(-(_off / 0.04) ** 2 / 2); BPH2 = _r3.uniform(0, 6.3, NB2); BRANK2 = _r3.uniform(0, 1, NB2)

def sky_stars(cam, t, lit, gain=1.0):
    """3S の sky_front14（tools/sabi3_v14_comp.py:65〜91）と同じ。地平で切らない・地平の薄れなし"""
    x, y, ok = PS.project(PS.STARV, cam, W, H)
    ii = np.nonzero(ok)[0]
    bw = np.exp(-((PS.STARV[ii] @ POLE2) / 0.07) ** 2 / 2)
    keep = (bw > 0.35) | (PS.TIER[ii] >= 3) | ((PS.PICK[ii] * 7.3) % 1.0 < 0.15)
    L = np.clip((lit - PS.RANK[ii]) / 0.06, 0, 1)
    if LITALL: keep = keep | (L > 0)          # 灯る星は間引いた星からも出る（暗い所に琥珀が灯る。灯っていない間は 3S と同じ数）
    vis = np.where(keep & ~((bw > 0.35) | (PS.TIER[ii] >= 3) | ((PS.PICK[ii] * 7.3) % 1.0 < 0.15)), L, 1.0)
    ii = ii[keep]; bw = bw[keep]; L = L[keep]; vis = vis[keep]
    tw = 0.85 + 0.15 * np.sin(2 * math.pi * 0.35 * t + PS.STPH[ii])
    a = PS.STBR[ii] * ((0.30 + 0.70 * bw) * (1 - L) + LITW * L) * tw * 0.36 * gain * vis      # 灯った星は帯の外でも帯の上と同じ明るさ（LITW）
    col = PS.STCOL[ii].astype(float) * (1 - L[:, None]) + PS.star_cols('C')[ii] * L[:, None]
    a = a * (1 + 1.8 * LB * L); grow = 1 + 0.25 * L
    acc = PS.glyph_acc((H, W), x[ii], y[ii], PS.TIER[ii], col, a, ii, SC, grow) if len(ii) else np.zeros((H, W, 3))
    lacc = PS.glyph_acc((H, W), x[ii], y[ii], PS.TIER[ii], col, a * L, ii, SC, grow) if (len(L) and L.max() > 0) else np.zeros((H, W, 3))
    bx, by, bok = PS.project(BANDV2, cam, W, H)
    kk = np.nonzero(bok)[0]
    ba = BBR2[kk] * 0.70 * gain * band_k(t) * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + BPH2[kk]))
    bl = np.clip((lit * 0.6 - BRANK2[kk]) / 0.08, 0, 1)
    bcol = np.array((225, 232, 255.))[None] * (1 - bl[:, None]) + AM[2][None] * bl[:, None]
    facc = PS.C.stars_acc((H, W), bx[kk], by[kk], np.ones(len(kk), int), bcol, ba, SC)
    fx, fy, fok = PS.project(PS.FINEV, cam, W, H)
    fw2 = np.exp(-((PS.FINEV @ POLE2) / 0.05) ** 2 / 2)
    fok &= (fw2 > 0.4)
    jj = np.nonzero(fok)[0]
    fa = PS.FIBR[jj] * fw2[jj] * 0.5 * gain * band_k(t)
    facc = facc + PS.C.stars_acc((H, W), fx[jj], fy[jj], np.ones(len(jj), int), np.tile(np.array((225, 232, 255.)), (len(jj), 1)), fa, SC)
    return acc + facc, lacc

def band_k(t):
    """「彩りが」の間は帯を 0.4 倍（3S の sabi3_v14b_comp.py 3 と同じ。帯が歌詞の後ろを横切らないように）"""
    return 1 - 0.6 * S._ss((t - 120.6) / 0.4) * (1 - S._ss((t - 125.3) / 0.6))
YO = 100.58
def lit1(t):
    """イメージ図（tools/palette_amber_1s.py）と同じ灯り。色が抜けるのは 125.9〜127.4"""
    if t < YO: return 0.0
    k = S._ss((t - YO) / 0.5)
    flash = 0.16 * math.exp(-max(0.0, t - YO - 0.3) / 0.7)
    return (0.20 * k + flash * k) * (1 - S._ss((t - 125.9) / 1.5))
def star_k(t): return 1 - S._ss((t - 127.1) / 1.5)          # 星と帯が薄れて消える
def grey_k(t): return S._ss((t - 127.1) / 1.5)              # 地が間奏1 の灰紺へ

TOP, HOR = np.array((6, 8, 20.)), np.array((16, 20, 40.))
GLIFT = float(os.environ.get('S1K_GLIFT', '1.0'))      # 地の持ち上げ（11-26 作者「空を弱く持ち上げる」：撮影処理後の左上の輝度 34〜40。v1 の試作は 1.0）
TOP, HOR = TOP * GLIFT, HOR * GLIFT
def ground(cam, t):
    fw = cam['fwd']; pitch = math.asin(max(-1, min(1, fw[2]))); fpx = cam['lens'] / 36.0 * W; hy = H / 2 + fpx * math.tan(pitch)
    ys = np.arange(H)[:, None].astype(float)
    u = np.clip((hy - ys) / (fpx * 0.9), 0, 1)
    img = (HOR + (TOP - HOR) * (u ** 0.6)[..., None]) * np.ones((1, W, 1))
    g = grey_k(t)
    if g > 0:
        gy = (np.arange(H) / (H - 1))[:, None, None] ** 1.2
        gr = np.array(S.SKY_G[0], float) + (np.array(S.SKY_G[1], float) - np.array(S.SKY_G[0], float)) * gy
        img = img * (1 - g) + gr * np.ones((1, W, 1)) * g
    return img
def sky(t):
    r = S.pj(t)
    if r is None: return Image.fromarray(np.zeros((H, W, 3), np.uint8)).convert('RGBA')
    cam = r['cam']; img = ground(cam, t)
    sk = star_k(t)
    if sk > 0.005:
        acc, lacc = sky_stars(cam, t, lit1(t), gain=sk)
        img = PS.screen(img, acc)
        if lacc.max() > 0: img = PS.screen(img, PS.bloom(lacc, SC, BLK))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')

_T = [None]
def bg_grad(top=None, bot=None): return sky(_T[0])       # 入り（t < 99.70）の Bメロの地からの溶かしの先
S.bg_grad = bg_grad
S.bg_v15 = lambda t: sky(t)
S.draw_stars = lambda img, t, recs: None
_frame0 = S.frame
def frame(t):
    _T[0] = t; return _frame0(t)
S.frame = frame
_ci0 = S.char_img
def char_img(t, r, warm=0.0, sweep=None, dark=None):
    """照り返しを REFL 倍（照り返しの無い画との間をとる）"""
    if (warm <= 0 and sweep is None) or REFL == 1.0: return _ci0(t, r, warm, sweep, dark)
    c1, a = _ci0(t, r, warm, sweep, dark)
    if REFL <= 0: return _ci0(t, r, 0.0, None, dark)
    c0, _ = _ci0(t, r, 0.0, None, dark)
    return Image.blend(c0, c1, REFL), a
S.char_img = char_img

def check_band():
    """3S の帯と同じか（別の process で 3S を読み込んで比べる）"""
    import sabi3_v12_comp as C12
    assert np.allclose(C12.POLE2, POLE2) and np.array_equal(C12.BANDV2, BANDV2) and np.array_equal(C12.BBR2, BBR2), 'band differs'
    print('band same as 3S')

if __name__ == '__main__':
    if sys.argv[1] == 'check': check_band(); sys.exit()
    outf = os.environ['S1K_OUT']; os.makedirs(outf, exist_ok=True)
    a = sys.argv[1]
    fs = list(range(*[int(v) for v in a.split(':')])) if ':' in a else [int(v) for v in a.split(',')]
    fs = [f for f in fs if not os.path.exists(f'{outf}/f_{f:04d}.png')]
    n = int(os.environ.get('NPROC', '1'))
    if n <= 1:
        V22.init(outf)
        for f in fs: V22.render_one(f); print('done', f, flush=True)
    else:
        from multiprocessing import Pool
        with Pool(n, initializer=V22.init, initargs=(outf,)) as pool:
            for x in pool.imap_unordered(V22.render_one, fs): print('done', x, flush=True)
