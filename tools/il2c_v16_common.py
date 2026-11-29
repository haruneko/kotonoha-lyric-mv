"""[il2c v16 11-24] 2S カット 7〜間奏 2 で共通に使う：らららららの星の色、星の描き方（1 種類）、星座の置き場。
作者 11-24「間奏はらららららの星空を見せたい」「星の出来方固まり方とかは数値で見ながら決めてね」「暖色を使わない縛り…確認して」。
決めた値の根拠は out/conte/il2c/star_metrics.md・warm_audit.md。
星の見た目（out/conte/review_sky/sky_consistency.md「世界の空」）：芯は点、480 幅で 3 段（1.0／1.5／2.2 px＝σ 0.50／0.55／0.75）、
  いちばん上の段だけ細い十字、薄い光輪（ぼかし 1.1 の 0.6 倍）、またたき ±15%。丸いぼけは使わない。"""
import colorsys, math
import numpy as np
from PIL import Image, ImageFilter

# ---- 色相（12 升、30° ずつ）の重み。寒色に少し寄せる（2S の声の色から続く）。金（45〜60°）は終わりの金の立ち上りに取っておくため半分
HUE_W = {0: 0.8, 30: 1.0, 60: 0.5, 90: 0.6, 120: 0.6, 150: 0.8, 180: 1.0, 210: 1.1, 240: 0.8, 270: 1.0, 300: 0.9, 330: 1.0}
def pick_hue(rng):
    ks = list(HUE_W); w = np.array([HUE_W[k] for k in ks], float); w /= w.sum()
    return (ks[int(rng.choice(len(ks), p=w))] + rng.uniform(0, 30)) % 360
def hsv(h, s, v=1.0):
    r, g, b = colorsys.hsv_to_rgb((h % 360) / 360.0, max(0.0, min(1.0, s)), v); return np.array((255 * r, 255 * g, 255 * b))
def rgb_hue(c):
    h, s, v = colorsys.rgb_to_hsv(*(np.asarray(c, float) / 255.0)); return 360 * h, s, v
def hue_lerp(h0, h1, k):
    d = ((h1 - h0 + 180) % 360) - 180; return (h0 + d * k) % 360

# ---- 星の 3 段（480 幅）
SIG = {1: 0.50, 2: 0.55, 3: 0.75}
GAIN = {1: 0.71, 2: 1.0, 3: 1.0}
def splat(acc, x, y, val, sig):
    """acc (H,W,3) に点を部分画素で足す。x,y (N,)、val (N,3)、sig (N,)"""
    if len(x) == 0: return
    H, W = acc.shape[:2]; r = int(math.ceil(3 * float(np.max(sig))))
    ix = np.floor(x).astype(int); iy = np.floor(y).astype(int)
    for dy in range(-r + 1, r + 1):
        for dx in range(-r + 1, r + 1):
            px = ix + dx; py = iy + dy; ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
            if not ok.any(): continue
            w = np.exp(-(((px + 0.5 - x) ** 2 + (py + 0.5 - y) ** 2) / (2 * sig ** 2)))
            np.add.at(acc, (py[ok], px[ok]), val[ok] * w[ok, None])
def stars_acc(shape, x, y, tier, col, a, sc=1.0, grow=None):
    """星を 1 種類の描き方で描いた光の量（H,W,3）。sc＝画の大きさ / 480。grow＝出た所の大きさの掛け（N,）"""
    acc = np.zeros(shape + (3,))
    x = np.asarray(x, float); y = np.asarray(y, float); tier = np.asarray(tier, int); col = np.asarray(col, float).reshape(-1, 3); a = np.asarray(a, float)
    ok = (a > 0.01) & (x > -8 * sc) & (x < shape[1] + 8 * sc) & (y > -8 * sc) & (y < shape[0] + 8 * sc)
    if not ok.any(): return acc
    x, y, tier, col, a = x[ok], y[ok], tier[ok], col[ok], a[ok]
    g = np.ones(len(x)) if grow is None else np.asarray(grow, float)[ok]
    sig = np.array([SIG[t] for t in tier]) * sc * g; gain = np.array([GAIN[t] for t in tier])
    splat(acc, x, y, col * (a * 1.6 * gain)[:, None], sig)
    big = tier == 3
    if big.any():
        for L in (1.5, 2.5, 3.5):      # いちばん上の段だけ細い十字（画に対して縦横）
            v_ = col[big] * (a[big] * 0.28 * (1 - L / 4.5))[:, None]; s_ = np.full(big.sum(), 0.5 * sc)
            for ox, oy in ((L, 0), (-L, 0), (0, L), (0, -L)): splat(acc, x[big] + ox * sc * g[big], y[big] + oy * sc * g[big], v_, s_)
    return acc
def halo(acc, sc=1.0):
    """薄い光輪（1px 程度）。丸いぼけにしない"""
    im = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)); h = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1 * sc)), float)
    return acc + h * 0.6
def acc_rgba(acc):
    """足し算の光を RGBA の層に（暗い地の上ではほぼ足し算）"""
    a = np.clip(acc.max(-1), 0, 255); al = a / 255.0
    rgb = np.where(al[..., None] > 1e-3, np.clip(acc, 0, 255) / np.maximum(al[..., None], 1e-3), 0)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., None]], -1).astype(np.uint8), 'RGBA')

# ---- 星座の置き場（間奏の IL-1 の絵の座標 xs∈[0,1]、ys∈[0,1]＝234.8 に画に写る所）
def constellations(rng, n_groups, sizes, region=(0.06, 0.94, 0.08, 0.90), dmin=0.20, step=(14, 26), W=480, H=270):
    """星座：中心どうしは dmin 以上離す。1 つの星座は折れ線（歩幅 step px、向きはゆるく続く、まれに枝分かれ）。返り値：[(xs, ys, 群れの番号)]"""
    x0, x1, y0, y1 = region; cs = []; tries = 0
    while len(cs) < n_groups and tries < 20000:
        tries += 1; c = (rng.uniform(x0 + 0.05, x1 - 0.05), rng.uniform(y0 + 0.05, y1 - 0.05))
        if all(math.hypot((c[0] - d[0]) * W / H, c[1] - d[1]) >= dmin * W / H for d in cs): cs.append(c)
    pts = []
    for gi, (c, n) in enumerate(zip(cs, sizes)):
        x, y = c[0] * W, c[1] * H; ang = rng.uniform(0, 2 * math.pi); mine = [(x, y)]
        while len(mine) < n:
            if rng.random() < 0.2 and len(mine) >= 3: bx, by = mine[int(rng.integers(0, len(mine) - 1))]; a2 = ang + rng.choice([-1, 1]) * rng.uniform(1.0, 1.8)
            else: bx, by = mine[-1]; a2 = ang + rng.normal(0, 0.55)
            st = rng.uniform(*step); nx, ny = bx + st * math.cos(a2), by + st * math.sin(a2) * 0.85
            if not (x0 * W < nx < x1 * W and y0 * H < ny < y1 * H): ang += 1.2; continue
            if min(math.hypot(nx - px, ny - py) for px, py in mine) < step[0] * 0.8: ang += 0.6; continue
            mine.append((nx, ny)); ang = a2
        pts += [(px / W, py / H, gi) for px, py in mine]
    return pts
def field_points(rng, n, avoid, region=(0.03, 0.97, 0.05, 0.95), dmin=9.0, W=480, H=270, gap=22.0):
    """群れでない星：でたらめに散らす（ほかの散る星と dmin px 以上、星座の星とは gap px 以上＝星座に混ざらない）"""
    x0, x1, y0, y1 = region; pts = []; grp = [(a * W, b * H) for a, b, *_ in avoid]; allp = []; tries = 0
    while len(pts) < n and tries < 50000:
        tries += 1; p = (rng.uniform(x0, x1) * W, rng.uniform(y0, y1) * H)
        if grp and min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in grp) < (gap if tries < 30000 else dmin): continue
        if allp and min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in allp) < dmin: continue
        pts.append((p[0] / W, p[1] / H, -1)); allp.append(p)
    return pts
