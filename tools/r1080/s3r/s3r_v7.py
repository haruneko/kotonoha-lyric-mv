"""[r1080 11-26] tools/sabi3_v7_comp.py の倍率版（V6.R で画素の値を伸ばす。R=1 で元と同じ）。元は変えない。
3S v7（11-25 夜）の 2D。tools/sabi3_v6c_end_comp.py（v40a の 3S＝v6b_full＋v6c と同じ組み）を読み込み、直す所だけ差し替える（元は変えない）。
作者（out/conte/decide_1125/3s_only_v40a.mp4 を見て）：「歌えよ、のあとカメラが引いていくの変かな？引くなら語れよのあとも引いて周りの環境映してほしいし、
  歌えよの段階で複数色が灯ってほしいかなあ、ニサビ途中より入りが地味なのもったいない。あと光る文字が色づいてるだけで光ってないかな。最後のほほ笑みもなんかぐいーーって口動いてキモい」
  1 引き：3D（tools/sabi3_v7.py A）で両方の叩きつけの後に同じ引き（ドリー＋レンズ 62→40）。前半の空（2D）もカメラのレンズに合わせて縮む（空は無限遠＝レンズだけで決まる）。
     空は外側まで描く（星・帯・灰の言葉の句を、引いた画の外まで）。灰の句は引いた画の外で回り込む（画の中で消えたり出たりしない）。
  2 入りの色：歌えよ！の字が出るたび（歌 254.96・え 255.46・よ 255.75・！255.92）に一か所ずつ、空の句が色に灯る（4 色）。同じ時に引いた画の外の 3 か所も灯り、
     引きで見えてくる。語れよ！（262.0〜262.96）でさらに 5 か所。字のまわりの 5 色（slam_colour）はそのまま。
  3 光る：色の字（灯った句・剥がれて昇る字・後半の 3D の色の字）に、明るい芯（白へ寄せる）と、まわりの暗さへにじむ光（字の形のにじみ 3 段、丸いぼけにしない）。
  4 微笑み：後半の 280.29〜は tools/sabi3_v7.py B <案> の層（S7_B2）。
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/sabi3_v7_comp.py frames [Fa Fb] | one F,F,... | mux"""
import json, math, os, random, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
for k, v in dict(S5_V6='1', S5_V6B='1', S5_NOBASE='1', S5_A=os.environ.get('S7_A', 'out/work/sabi_conte/s3v7_A/conte'), S5_B='out/work/sabi_conte/s3v6b_B/conte',
                 S5_LINES='sabi3_v6b/lines', S5_SLAM='sabi_words/s3v6bslam3-onlybig_slam_shatter_x2', S5_OUTF='out/work/sabi3_v7/comp', S5_OD='out/conte/sabi3/v7', S5_MP4='s3_v7.mp4').items():
    os.environ.setdefault(k, v)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from scipy import ndimage as ND
import s3r_v6c as V6
W, H, FOFF = V6.W, V6.H, V6.FOFF; R = V6.R
sm = V6.sm; PAL = V6.PAL; DC = V6.DC; SB = V6.V3B.SB; GREY = V6.V3B.GREY
SRC_B0 = V6.SRC_B
SRC_B2 = os.environ.get('S7_B2', 'out/work/sabi_conte/s3v7_B_s1/conte'); F_B2 = 6049 + 679       # 280.29（カット 5 の頭）から
if os.path.exists(SRC_B2 + '/proj_anim.json'):
    for k, v in json.load(open(SRC_B2 + '/proj_anim.json')).items():
        if int(k) >= 679: V6.PROJ[int(k) + FOFF] = v
CUR = {'F': 6098}
LENS0 = 62.0
def zoom():
    r = V6.pj(CUR['F'])
    if CUR['F'] >= V6.FCUT or not r: return 1.0
    return float(r['cam']['lens']) / LENS0

# ------------------------------------------------------------ 光る（明るい芯＋まわりへにじむ光、字の形）
def bloom_arr(col, z=1.0, k=1.0):
    """col：(H,W,3) の色の字（掛け済み、0〜255）。字の形のにじみ 3 段を足した光を返す（丸いぼけにしない：いちばん広いにじみも字の大きさの数倍まで）"""
    out = np.zeros_like(col)
    for r_, w_ in ((0.9, 0.9), (2.6, 1.5), (6.5, 2.2)):
        out += ND.gaussian_filter(col, (r_ * R * max(0.7, z), r_ * R * max(0.7, z), 0)) * w_
    return out * k
def add_light(img, light):
    a = np.asarray(img).astype(float); rgb = a[..., :3]
    rgb = 255 - (255 - rgb) * (1 - np.clip(light, 0, 255) / 255)        # スクリーン（暗い所ほどよく乗り、白で飽和）
    img.paste(Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., 3:]], -1).astype(np.uint8), 'RGBA'))
def lighten(c, k): return tuple(int(v + (255 - v) * k) for v in c)

def glow7(rgba, k=0.8):
    """後半の 3D の色の字（w_ 層）を光らせる（元 glow_small の差し替え）。返り値は足す RGB"""
    a = np.asarray(rgba).astype(float) / 255.0
    mx = a[..., :3].max(-1); mn = a[..., :3].min(-1); sat = (mx - mn) / np.maximum(mx, 1e-3)
    m = (np.clip((sat - 0.30) / 0.15, 0, 1) * np.clip((mx - 0.35) / 0.15, 0, 1)) * a[..., 3]
    col = a[..., :3] * m[..., None] * 255
    L = bloom_arr(col, 1.0, 0.40) + col * 0.20                                  # 芯：字そのものを足して白へ寄せる
    return Image.fromarray(np.clip(L, 0, 255).astype(np.uint8))

# ------------------------------------------------------------ 前半の空（レンズで縮む。外側まで描く）
CX, CY = W / 2, H / 2
EXT = (-0.42 * W, 1.42 * W, -0.42 * H, 1.42 * H)       # 正準の座標（レンズ 62 の画が 0〜W, 0〜H）。40 mm の画は x −132〜612, y −74〜344
def to_scr(x, y, z): return CX + (x - CX) * z, CY + (y - CY) * z
_ST = None
def stars7():
    global _ST
    if _ST is not None: return _ST
    rng = np.random.default_rng(4242); n = 1100
    x = rng.uniform(0, W, n); inb = rng.random(n) < 0.30
    y = np.where(inb, np.array([DC.band_y(v) for v in x]) + rng.normal(0, 34, n), rng.uniform(0, H, n))
    mag = rng.pareto(2.2, n); b = np.clip(0.10 + 0.16 * mag, 0.10, 1.0)
    tint = rng.choice(3, n, p=[0.7, 0.18, 0.12])
    xs, ys, bs, ts = [x], [y], [b], [tint]
    r2 = np.random.default_rng(4343); need = int(n * ((EXT[1] - EXT[0]) * (EXT[3] - EXT[2]) / (W * H) - 1)); got = 0
    while got < need:
        m_ = 4000; xx = r2.uniform(EXT[0], EXT[1], m_); ib = r2.random(m_) < 0.30
        yy = np.where(ib, np.array([DC.band_y(v) for v in xx]) + r2.normal(0, 34, m_), r2.uniform(EXT[2], EXT[3], m_))
        keep = ~((xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)) & (yy >= EXT[2]) & (yy < EXT[3])
        xx, yy = xx[keep][:need - got], yy[keep][:need - got]; k_ = len(xx)
        mg = r2.pareto(2.2, k_); xs.append(xx); ys.append(yy); bs.append(np.clip(0.10 + 0.16 * mg, 0.10, 1.0)); ts.append(r2.choice(3, k_, p=[0.7, 0.18, 0.12])); got += k_
    x, y, b, tint = np.concatenate(xs), np.concatenate(ys), np.concatenate(bs), np.concatenate(ts)
    _ST = (x, y, b, np.clip(0.42 + 0.20 * b, 0.42, 0.62), tint); return _ST
TC = np.array([(1.0, 1.0, 1.0), (0.86, 0.92, 1.0), (1.0, 0.90, 0.78)])
_BASE = {}
def base7(z):
    key = round(z, 4)
    if key in _BASE: return _BASE[key]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    xc, yc = CX + (xx - CX) / z, CY + (yy - CY) / z
    g = np.clip(yc / H, 0, 1) ** 1.3
    top, bot = np.array((12, 14, 24.)), np.array((40, 42, 54.))
    img = top + (bot - top) * g[..., None]
    by = H * (0.86 - 0.70 * (xc / W)) - 23 * np.sin(np.pi * xc / W)
    a = 0.22 * np.exp(-((yc - by) / 14.0) ** 2)[..., None]
    img = img * (1 - a) + np.array((118, 124, 142.))[None, None, :] * a
    x, y, b, sg, tint = stars7(); sx, sy = to_scr(x, y, z)
    acc = np.zeros((H, W, 3)); py, px = np.mgrid[-3:4, -3:4]
    on = (np.round(sx) >= 3) & (np.round(sx) <= W - 4) & (np.round(sy) >= 3) & (np.round(sy) <= H - 4)
    for i in np.nonzero(on)[0]:
        cx, cy = int(round(sx[i])), int(round(sy[i]))
        gg = np.exp(-((px + cx - sx[i]) ** 2 + (py + cy - sy[i]) ** 2) / (2 * sg[i] ** 2)); gg = gg / gg.max()
        acc[cy - 3:cy + 4, cx - 3:cx + 4] += gg[..., None] * TC[tint[i]] * b[i] * 205
    img = img + acc * (1 - img / 255)
    if len(_BASE) > 6: _BASE.clear()
    _BASE[key] = np.clip(img, 0, 255).astype(np.uint8); return _BASE[key]

_GT = {}
def gtile(ch, s, fill):
    """小さい字も描ける字の板（6 px 未満は 3 倍で描いて縮める）"""
    k = (ch, round(s, 1), fill)
    if k in _GT: return _GT[k]
    if s >= 6 * R: g = SB.glyph_tile(ch, s, fill)
    else:
        g = SB.glyph_tile(ch, s * 3, fill); g = g.resize((max(2, g.width // 3), max(2, g.height // 3)), Image.LANCZOS)
    if len(_GT) > 6000: _GT.clear()
    _GT[k] = g; return g
def draw_phr(img, lay_, fill, alpha, z):
    for ch, px, py, ss, rot in lay_:
        X, Y = to_scr(px, py, z)
        if -20 * R < X < W + 20 * R and -20 * R < Y < H + 20 * R:
            SB.paste_c(img, gtile(ch, ss * z, fill + (alpha,)).rotate(rot, resample=Image.BICUBIC), X, Y)

# 灰の言葉の句（外側まで）。毎秒 14 px（正準）で下へ、外側の帯の中で回り込む
NPH = 70
_PH = None
def phr_set():
    global _PH
    if _PH is None:
        r = random.Random(55); _PH = []
        for i in range(NPH):
            ph = SB.PHR[r.randrange(len(SB.PHR))][:6]
            _PH.append(dict(ph=ph, x=r.uniform(EXT[0], EXT[1]), y0=r.uniform(EXT[2] - 30 * R, EXT[3] + 30 * R), s=r.uniform(6, 8) * R, al=int(r.uniform(70, 140)),
                            ang=r.uniform(-0.3, 0.3) + math.pi / 2 * (r.random() < 0.3), seed=1000 + i))
    return _PH
def grey_words(img, t, z):
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); span = (EXT[3] + 30 * R) - (EXT[2] - 30 * R)
    for p in phr_set():
        y = (p['y0'] - (EXT[2] - 30 * R) + 14 * R * (t - 254)) % span + (EXT[2] - 30 * R)
        r = random.Random(p['seed']); lay_ = SB.phrase_layout(p['x'], y, p['s'], p['ph'], r, spread=0.8, ang=p['ang'])
        draw_phr(gl, lay_, GREY, p['al'], z)
        d = ImageDraw.Draw(gl)
        for ch, px, py, ss_, rot in lay_[:2]:
            X, Y = to_scr(px, py, z); d.line([(X, Y - 2 * R * z), (X, Y - 10 * R * z)], fill=GREY + (40,), width=V6.RI(1))
    img.alpha_composite(gl)

# 灯る句（作者 11-25 夜「歌えよの段階で複数色が灯ってほしい」）。x, y は正準の画の割合（0〜1 が 62 mm の画、外は引きで見えてくる）
def _L(t0, x, y, col, seed): return dict(t0=t0, x=x, y=y, col=col, seed=seed)
LIT7 = [
    # 歌えよ！：字が出るたび一か所（画の中）、と同時に画の外の 3 か所
    _L(254.96, 0.70, 0.12, 0, 31), _L(255.46, 0.72, 0.34, 1, 32), _L(255.75, 0.64, 0.84, 2, 33), _L(255.92, 0.05, 0.50, 4, 34),      # 叩きつけの字の間の空き（頭と よ・！の間、右下）に見える所
    _L(255.20, -0.24, 0.24, 6, 35), _L(255.60, 1.22, 0.70, 5, 36), _L(255.90, 1.18, 0.10, 3, 37),
    # 語れよ！：さらに 5 か所（画の中 3、外 2）
    _L(262.00, 0.92, 0.25, 6, 41), _L(262.50, 0.07, 0.20, 0, 42), _L(262.83, 0.10, 0.84, 1, 43), _L(262.96, 1.25, 0.40, 2, 44), _L(262.96, -0.26, 0.66, 4, 45),
]
for L_ in LIT7:
    L_['ph'] = SB.PHR[random.Random(L_['seed'] * 7).randrange(len(SB.PHR))][:5]
def lit7(img, t, z):
    light = np.zeros((H, W, 3)); core = Image.new('RGBA', (W, H), (0, 0, 0, 0)); wash = np.zeros((H, W, 3))
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    for L_ in LIT7:
        age = t - L_['t0']
        if age < 0: continue
        r = random.Random(L_['seed']); x, y = L_['x'] * W, L_['y'] * H
        lay_ = SB.phrase_layout(x, y, 14.0, L_['ph'], r, spread=0.5, ang=0.0)
        k = sm(age / 0.30); kg = k * (1.0 + 0.5 * math.exp(-max(0.0, age - 0.3) / 0.6))      # 灯る時だけ少し強く（点火）、すぐ落ち着く
        c = np.array(PAL[L_['col']], float); g = np.array(GREY, float); cc = tuple(int(v) for v in (g + (c - g) * k))
        X, Y = to_scr(x, y, z)
        if not (-90 < X < W + 90 and -40 < Y < H + 40): continue
        ly = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_phr(ly, lay_, cc, 255, z)
        la = np.asarray(ly).astype(float)
        light += la[..., :3] * (la[..., 3:] / 255) * kg
        draw_phr(core, lay_, lighten(cc, 0.45 * k), int(150 + 105 * k), z)
        # 帯にかかる淡い色の照り返し（横に長い、丸くしない）
        wash += np.exp(-((xx - X) / (90 * z)) ** 2 - ((yy - Y) / (9 * z)) ** 2)[..., None] * c * 0.16 * k
        rr = random.Random(L_['seed'] + 1)
        for i in range(10):      # 剥がれた彩りの字：句の字から生まれて、まっすぐ上へ、遅くなり、すぐ褪せる（W-3 の例外：ららららららら昇ってよい）
            ch, px, py, ss_, rot = lay_[rr.randrange(len(lay_))]
            tb = rr.uniform(0.0, 9.0); hm = rr.uniform(40, 110); tau = rr.uniform(1.0, 2.2); px = px + rr.uniform(-3, 3)
            a_ = age - tb
            if a_ < 0 or a_ > 3.5 * tau: continue
            yy_ = py - hm * (1 - math.exp(-a_ / tau)); A = 220 * sm(a_ / 0.2) * (1 - sm((a_ - 0.8 * tau) / (1.2 * tau)))
            col2 = PAL[(L_['col'] + rr.randrange(3)) % 8]
            pg = Image.new('RGBA', (W, H), (0, 0, 0, 0)); Xp, Yp = to_scr(px, yy_, z)
            SB.paste_c(pg, gtile(ch, 7 * z, col2 + (int(A),)), Xp, Yp)
            pa = np.asarray(pg).astype(float); light += pa[..., :3] * (pa[..., 3:] / 255)
            SB.paste_c(core, gtile(ch, 7 * z, lighten(col2, 0.4) + (int(A),)), Xp, Yp)
    if light.max() > 0:
        add_light(img, np.clip(wash, 0, 255))
        add_light(img, bloom_arr(light, z, 1.0))
        img.alpha_composite(core)

def sky7(t):
    z = zoom()
    img = Image.fromarray(base7(z)).convert('RGBA')
    grey_words(img, t, z)
    lit7(img, t, z)
    return img

_fbox0 = V6.fbox
def fbox7(r, pk=0.55):
    """行の置き場（line_xf は pk=0.30 で呼ぶ）だけ：前半の引いた画では胸・肩も画に入るので、顔の箱を肩幅まで広げて画の下の縁まで伸ばす（行が服の上に乗らないように）"""
    b = _fbox0(r, pk)
    if b is None or pk != 0.30 or r['cam'].get('cut') not in ('cut1', 'cut2'): return b
    cx, w = (b[0] + b[2]) / 2, (b[2] - b[0])
    return (cx - w * 1.05, b[1], cx + w * 1.05, H)
V6.fbox = fbox7
V6.faded_sky5 = sky7
V6.glow_small = glow7
_frame0 = V6.frame
def frame7(F, label=False):
    CUR['F'] = F
    V6.SRC_B = SRC_B2 if (F >= F_B2 and os.path.exists(f'{SRC_B2}/c_{F - FOFF:04d}.png')) else SRC_B0
    return _frame0(F, label)
V6.frame = frame7

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'frames':
        if len(sys.argv) > 3: V6.frames(int(sys.argv[2]), int(sys.argv[3]))
        else: V6.frames()
    elif m == 'one':
        od = os.environ.get('S7_ONE', 'out/work/sabi3_v7/test'); os.makedirs(od, exist_ok=True)
        for F in sys.argv[2].split(','): frame7(int(F)).save(f'{od}/F_{F}.png')
    elif m == 'mux': V6.mux()
