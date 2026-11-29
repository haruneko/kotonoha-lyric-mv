"""[r1080 11-26] tools/sabi3_v12_comp.py の倍率版（V6.R。画の 1 画素の点・線は R×R の升に、字の原の大きさ・余白・地のにじみを R 倍。R=1 で元と同じ）。元は変えない。
3S v12（11-25 夜）の 2D。作者「ラスサビは推しで作ってみてくれる??」：構成は out/conte/sabi3/v12_env/design.md の推し A、色は palette_amber の推し。
tools/palette_amber_3s.py（＝v7s3 の 2D に琥珀＋差し色・2S の星の台帳の空）を読み込み、前半だけ組み替える（元は変えない）。
  色：差し色 C（くすんだ藤）。頂点で色づく星は 5〜6 割（lit3 の上限 0.56）。茜・地平の帯・色の雲の帯・灯る句の横長の照り返しはなし。
  前半（255.96〜268.6、3D は tools/sabi3_v12.py の s3v12_A）：
    空：2S の台帳。2S のように暗い地に明るい帯（帯の外の細かい粒を減らす＝吹雪に見せない）。地平より下は字の原（灰の字、カメラで写す）。
    255.88 よ！：叩きつけのまわりと空が初めて灯る（星・句）→ 256.6 から褪せ、258.2 でほぼ灰。
    258.24〜259.41：カット 2＝字の原の寄り（人物なし、低いカメラがゆっくり下がる）。259.12「き」で原の字がいくつか琥珀に目覚める。
    259.41 を：字の原から琥珀の光の粒が一斉に昇る（世界の点をカメラで写す＝引きと視差がつく）。地平近くの星も灯る。
    262.94 よ！：二度目。一度目より多く灯り、褪せ切らない。263.53 から粒がゆっくり昇り続ける。
    266.47 を：粒が地へ降りて、字の原に残り火として残る。空の灯りは沈む。
  後半（268.6〜）：v7s3 の芝居・カメラのまま、空と色だけ palette_amber（lit3 の上限だけ 5〜6 割へ）。273・281 の背景の作り足しは BG_ADD。
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/sabi3_v12_comp.py frames [Fa Fb] | one F,F,.. | mux"""
import math, os, random, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
for k, v in dict(S7_A='out/work/sabi_conte/s3v12_A/conte', PA_VAR='C', S5_OUTF='out/work/sabi3_v12/comp', S5_OD='out/conte/sabi3/v12', S5_MP4='s3_v12_full.mp4').items():
    os.environ.setdefault(k, v)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import s3r_pa3s as PA
V7 = PA.V7; V6 = PA.V6; PS = PA.PS
W, H = V6.W, V6.H; R = V6.R; RN = max(1, int(round(R)))
def dot(arr, x, y, val):
    """r1080：480 の 1 画素の点を R×R の升で足す（R=1 は元と同じ arr[round(y), round(x)] += val）"""
    x0 = int(round(x - (RN - 1) / 2)); y0 = int(round(y - (RN - 1) / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + RN), min(H, y0 + RN)
    if xa < xb and ya < yb: arr[ya:yb, xa:xb] += val
sm = V6.sm; tF = V6.tF
AM = [np.array(c, float) for c in PS.AMBER]; ACC = np.array(PS.ACCENTS['C'], float)
GREY = np.array(V7.GREY, float)
F_INS = (int(round(258.235 * 24)) + 1, int(round(259.412 * 24)))        # カット 2（字の原の寄り）のコマ
def in_insert(F): return F_INS[0] <= F <= F_INS[1]

# ------------------------------------------------------------ 色づく星の量（灯って褪せる。頂点は 5〜6 割）
def lit3(t):
    if t < 255.88: return 0.0
    if t < 258.235:      # よ！：一瞬灯って褪せる
        return 0.30 * sm((t - 255.88) / 0.12) * math.exp(-max(0.0, t - 256.3) / 0.75)
    if t < 259.412: return 0.0
    if t < 261.77:       # を：昇った粒が届いて地平近くから（量は小さめ）
        return 0.14 * sm((t - 259.9) / 0.8) * (1 - 0.45 * sm((t - 260.9) / 0.8))
    if t < 268.6:        # 語れよ！：一度目より多く、褪せ切らない。を（266.47）で沈む
        base = 0.08 + 0.36 * sm((t - 262.94) / 0.12) * math.exp(-max(0.0, t - 263.1) / 1.3) if t >= 262.94 else 0.08 * sm((t - 261.77) / 0.3)
        base = max(base, 0.16 * sm((t - 262.94) / 0.2)) if t >= 262.94 else base
        return base * (1 - 0.65 * sm((t - 266.47) / 1.3))
    return 0.06 + 0.50 * V6.cprog(t)
PA.lit3 = lit3
_sky_light0 = PS.sky_light
def _sky_light_safe(W_, H_, cam, t, lit=0.0, var='A', gain=1.0, above=False, lit_boost=1.0):
    try: return _sky_light0(W_, H_, cam, t, lit, var, gain, above, lit_boost)
    except ValueError: return np.zeros((H_, W_, 3)), np.zeros((H_, W_, 3))      # 画に空の星が一つもないコマ（足もとを見下ろす画）
PS.sky_light = _sky_light_safe

# ------------------------------------------------------------ 空（暗い地に明るい帯）
# 前半の正面のカメラ（+y を見る）では PS の大円は地平のすぐ上を横に這い、空の全部が帯になる（吹雪に見える）。
# 2S の画の見え（暗い地を斜めに横切る明るい帯）に寄せるため、前半だけ帯の極を傾ける（正面で高さ約 10°、右へ下がる 35° の斜め）。
_d0 = np.array((0.0, 1.0, 0.18)); _d0 /= np.linalg.norm(_d0)
_pa = np.cross(_d0, np.array((1.0, 0, 0))); _pa /= np.linalg.norm(_pa)
POLE2 = math.cos(math.radians(35)) * _pa + math.sin(math.radians(35)) * np.array((1.0, 0, 0)); POLE2 /= np.linalg.norm(POLE2)
if POLE2[2] < 0: POLE2 = -POLE2
_r3 = np.random.default_rng(2525); NB2 = 60000
_e1 = np.cross(POLE2, np.array((0, 0, 1.0))); _e1 /= np.linalg.norm(_e1); _e2 = np.cross(POLE2, _e1)
_th = _r3.uniform(-math.pi, math.pi, NB2); _off = _r3.normal(0, 0.028, NB2) * (1 + 0.5 * np.sin(3 * _th) ** 2)
BANDV2 = ((np.cos(_th)[:, None] * _e1[None] + np.sin(_th)[:, None] * _e2[None]) * np.cos(_off)[:, None] + POLE2[None] * np.sin(_off)[:, None]).astype(np.float32)
BBR2 = _r3.uniform(0.2, 0.8, NB2) * np.exp(-(_off / 0.04) ** 2 / 2); BPH2 = _r3.uniform(0, 6.3, NB2); BRANK2 = _r3.uniform(0, 1, NB2)
def sky_front(cam, t, lit, gain=1.0):
    """PS.sky_light の前半用：帯の外の星・粒を減らす（2S の空の見え）。地平より下は描かない"""
    sc = W / 480.0
    x, y, ok = PS.project(PS.STARV, cam, W, H); ok &= PS.STARV[:, 2] > 0.004
    ii = np.nonzero(ok)[0]
    bw = np.exp(-((PS.STARV[ii] @ POLE2) / 0.07) ** 2 / 2)                   # 帯の重み
    keep = (bw > 0.35) | (PS.TIER[ii] >= 3) | ((PS.PICK[ii] * 7.3) % 1.0 < 0.15)
    ii = ii[keep]; bw = bw[keep]
    tw = 0.85 + 0.15 * np.sin(2 * math.pi * 0.35 * t + PS.STPH[ii])
    a = PS.STBR[ii] * (0.30 + 0.70 * bw) * tw * 0.36 * gain
    L = np.clip((lit - PS.RANK[ii]) / 0.06, 0, 1)
    col = PS.STCOL[ii].astype(float) * (1 - L[:, None]) + PS.star_cols('C')[ii] * L[:, None]
    a = a * (1 + 1.8 * L); grow = 1 + 0.25 * L
    acc = PS.glyph_acc((H, W), x[ii], y[ii], PS.TIER[ii], col, a, ii, sc, grow)
    lacc = PS.glyph_acc((H, W), x[ii], y[ii], PS.TIER[ii], col, a * L, ii, sc, grow) if (len(L) and L.max() > 0) else np.zeros((H, W, 3))
    bx, by, bok = PS.project(BANDV2, cam, W, H); bok &= BANDV2[:, 2] > 0.004
    kk = np.nonzero(bok)[0]
    ba = BBR2[kk] * 0.70 * gain * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + BPH2[kk]))
    bl = np.clip((lit * 0.6 - BRANK2[kk]) / 0.08, 0, 1)
    bcol = np.array((225, 232, 255.))[None] * (1 - bl[:, None]) + AM[2][None] * bl[:, None]
    facc = PS.C.stars_acc((H, W), bx[kk], by[kk], np.ones(len(kk), int), bcol, ba, sc)
    fx, fy, fok = PS.project(PS.FINEV, cam, W, H)
    fw2 = np.exp(-((PS.FINEV @ POLE2) / 0.05) ** 2 / 2)
    fok &= (PS.FINEV[:, 2] > 0.004) & (fw2 > 0.4)
    jj = np.nonzero(fok)[0]
    fa = PS.FIBR[jj] * fw2[jj] * 0.5 * gain
    facc = facc + PS.C.stars_acc((H, W), fx[jj], fy[jj], np.ones(len(jj), int), np.tile(np.array((225, 232, 255.)), (len(jj), 1)), fa, sc)
    return acc + facc, lacc

def horizon(cam):
    fw = cam['fwd']; pitch = math.asin(max(-1, min(1, fw[2]))); fpx = cam['lens'] / 36.0 * W
    return H / 2 + fpx * math.tan(pitch), fpx

def basis(cam):
    f = np.array(cam['fwd'], float); f /= np.linalg.norm(f); up = np.array((0, 0, 1.0))
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); return f, r, u
def proj_pts(P, cam):
    f, r, u = basis(cam); fp = cam['lens'] / 36.0 * W; v = P - np.array(cam['loc'], float)[None]
    z = v @ f; x = W / 2 + fp * (v @ r) / np.maximum(z, 1e-3); y = H / 2 - fp * (v @ u) / np.maximum(z, 1e-3)
    return x, y, z, fp

# ------------------------------------------------------------ 字の原（世界に固定した灰の字。地面 z=0）
_rg = np.random.default_rng(1212)
NG = 14000
_gu = _rg.uniform(0, 1, NG)
GY = -1.4 + 70.0 * _gu ** 2.2
GX = _rg.uniform(-1, 1, NG) * (1.5 + 0.75 * (GY + 1.6))
GP = np.stack([GX, GY, np.zeros(NG)], 1)
GCH = _rg.integers(0, len(PS.POOL), NG); GBR = _rg.uniform(0.35, 0.85, NG); GROT = _rg.uniform(-40, 40, NG)
GRANK = _rg.uniform(0, 1, NG); GACC = _rg.uniform(0, 1, NG) < 0.16
GSIZE = 0.085
def ember_level(t):
    if t < 259.12: return 0.0
    if t < 259.412: return 0.012 * sm((t - 259.12) / 0.2)      # き：いくつか目覚める
    if t < 259.9: return 0.012 * (1 - sm((t - 259.412) / 0.4))  # を：光が粒になって離れる
    if t < 266.6: return 0.0
    return 0.075 * sm((t - 266.9) / 1.2)                        # を（二つ目）：降りた粒が残り火になる
def plain(cam, t, img):
    hy, fpx = horizon(cam)
    if hy >= H: return img, np.zeros((H, W, 3))
    ys = np.arange(H)[:, None].astype(float)
    gd = np.array((11, 12, 19.)); gnd = gd + (np.array((17, 18, 27.)) - gd) * np.exp(-np.clip(ys - hy, 0, None) / (14.0 * R))[..., None]
    img = np.where((ys > hy)[..., None], gnd * np.ones((1, W, 1)), img)
    x, y, z, fp = proj_pts(GP, cam)
    px = fp * GSIZE / np.maximum(z, 1e-3)
    ok = (z > 0.25) & (x > -20 * R) & (x < W + 20 * R) & (y > hy - 2 * R) & (y < H + 20 * R)
    el = ember_level(t)
    acc = np.zeros((H, W, 3)); lacc = np.zeros((H, W, 3))
    ii = np.nonzero(ok)[0]
    far = ii[px[ii] < 2.6 * R]; near = ii[px[ii] >= 2.6 * R]
    # 遠い字は点（字の面積の平均）
    if len(far):
        a = GBR[far] * np.clip(px[far] / (2.6 * R), 0.05, 1) * 0.09
        for oy in range(RN):
            for ox in range(RN):      # r1080：R×R の升（R=1 は元と同じ 1 画素）
                fx, fy = np.clip(np.round(x[far] - (RN - 1) / 2).astype(int) + ox, 0, W - 1), np.clip(np.round(y[far] - (RN - 1) / 2).astype(int) + oy, 0, H - 1)
                np.add.at(acc, (fy, fx), (GREY[None] * a[:, None]))
    for i in near:
        s = min(60.0 * R, px[i]); sq = max(3.0 * R, round(s * 2 / R) / 2 * R)
        m = PS.gmask(PS.POOL[GCH[i]], sq); h, w = m.shape
        x0, y0 = int(round(x[i] - w / 2)), int(round(y[i] - h / 2))
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xa >= xb or ya >= yb: continue
        lit = el > 0 and GRANK[i] < el
        dim = np.clip(1.4 - z[i] / 25.0, 0.35, 1.0)
        col = (ACC if GACC[i] else AM[1]) * 1.05 if lit else GREY * GBR[i] * 0.55 * dim
        acc[ya:yb, xa:xb] += m[ya - y0:yb - y0, xa - x0:xb - x0, None] * col[None, None]
        if lit: lacc[ya:yb, xa:xb] += m[ya - y0:yb - y0, xa - x0:xb - x0, None] * col[None, None]
    return img + acc, lacc

# ------------------------------------------------------------ 昇る彩り（光の粒）・降りて残り火になる粒（世界の点）
_rp = np.random.default_rng(3131)
def _grains(n, t0, t1, ymax, seed):
    r = np.random.default_rng(seed)
    gy = 0.6 + (ymax - 0.6) * r.uniform(0, 1, n) ** 1.5
    gx = r.uniform(-1, 1, n) * (1.2 + 0.55 * gy)
    return dict(x=gx, y=gy, t0=r.uniform(t0, t1, n), hm=r.uniform(1.8, 6.5, n), tau=r.uniform(0.7, 1.5, n), life=r.uniform(1.6, 2.8, n),
                acc=r.uniform(0, 1, n) < 0.15, br=r.uniform(0.5, 1.0, n))
RISE1 = _grains(900, 259.41, 259.80, 30.0, 41)
RISE2 = _grains(500, 263.53, 266.40, 26.0, 42); RISE2['hm'] *= 0.8; RISE2['tau'] *= 1.8; RISE2['br'] *= 0.55
FALL = _grains(450, 266.47, 266.80, 26.0, 43)
def grains_light(cam, t):
    out = np.zeros((H, W, 3)); core = np.zeros((H, W, 3))
    def draw(G, zf, alpha):
        m = (alpha > 0.01)
        if not m.any(): return
        P = np.stack([G['x'][m], G['y'][m], zf[m]], 1); P2 = np.stack([G['x'][m], G['y'][m], zf[m] - 0.10 * np.sign(G['_v'][m])], 1)
        x, y, z, fp = proj_pts(P, cam); x2, y2, _, _ = proj_pts(P2, cam)
        a = alpha[m]; ac = G['acc'][m]
        for i in range(len(x)):
            if z[i] < 0.3 or not (-5 * R < x[i] < W + 5 * R and -5 * R < y[i] < H + 5 * R): continue
            col = (ACC if ac[i] else AM[0]) * a[i]
            n = 6
            for j in range(n):
                dot(out, x[i] + (x2[i] - x[i]) * j / n, y[i] + (y2[i] - y[i]) * j / n, col * (1 - j / n) ** 1.5 * 0.9)
            dot(core, x[i], y[i], (AM[2] if not ac[i] else ACC * 1.25) * a[i])
    for G in (RISE1, RISE2):
        age = t - G['t0']
        zf = G['hm'] * (1 - np.exp(-np.clip(age, 0, None) / G['tau']))
        al = G['br'] * np.clip(age / 0.12, 0, 1) * (1 - np.clip((age - 0.55 * G['life']) / (0.45 * G['life']), 0, 1)) * (age > 0)
        G['_v'] = np.ones_like(zf)
        draw(G, zf, al)
    age = t - FALL['t0']; d = FALL['tau'] * 0.9 + 0.5
    u = np.clip(age / d, 0, 1); zf = FALL['hm'] * 0.7 * (1 - u * u * (3 - 2 * u))
    al = FALL['br'] * 0.8 * np.clip(age / 0.15, 0, 1) * (1 - np.clip((u - 0.92) / 0.08, 0, 1)) * (age > 0)
    FALL['_v'] = -np.ones_like(zf); draw(FALL, zf, al)
    return out, core

# ------------------------------------------------------------ 灯る句（よ！で初めて。横長の照り返しなし。一度目は褪せ、二度目は残る）
def _L(t0, x, y, col, seed): return dict(t0=t0, x=x, y=y, col=col, seed=seed)
LIT12 = [_L(255.90, 0.70, 0.12, 0, 31), _L(255.94, 0.72, 0.34, 1, 32), _L(255.98, 0.64, 0.84, 4, 33), _L(256.02, 0.05, 0.50, 2, 34),
         _L(255.92, -0.24, 0.24, 6, 35), _L(255.96, 1.22, 0.70, 4, 36), _L(256.00, 1.18, 0.10, 3, 37),
         _L(262.94, 0.92, 0.25, 6, 41), _L(262.96, 0.07, 0.20, 0, 42), _L(262.98, 0.10, 0.84, 4, 43), _L(263.00, 1.25, 0.40, 2, 44),
         _L(262.96, -0.26, 0.66, 4, 45), _L(263.02, 0.88, 0.80, 1, 46)]
for L_ in LIT12: L_['ph'] = V7.SB.PHR[random.Random(L_['seed'] * 7).randrange(len(V7.SB.PHR))][:5]
def fade12(L_, t):
    if L_['t0'] < 260:      # 一度目：256.6 から褪せ、258.2 で灰
        return 1 - sm((t - 256.6) / 1.6)
    return 1 - 0.55 * sm((t - 263.8) / 2.0) - 0.30 * sm((t - 266.47) / 1.4)
def lit12(img, t, z):
    light = np.zeros((H, W, 3)); core = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    PAL = V6.PAL
    for L_ in LIT12:
        age = t - L_['t0']
        if age < 0: continue
        r = random.Random(L_['seed']); x, y = L_['x'] * W, L_['y'] * H
        lay_ = V7.SB.phrase_layout(x, y, 14.0, L_['ph'], r, spread=0.5, ang=0.0)
        k = sm(age / 0.30) * fade12(L_, t); kg = k * (1.0 + 0.5 * math.exp(-max(0.0, age - 0.3) / 0.6))
        c = np.array(PAL[L_['col']], float); g = GREY; cc = tuple(int(v) for v in (g + (c - g) * k))
        X, Y = V7.to_scr(x, y, z)
        if not (-90 < X < W + 90 and -40 < Y < H + 40): continue
        ly = Image.new('RGBA', (W, H), (0, 0, 0, 0)); V7.draw_phr(ly, lay_, cc, 255, z)
        la = np.asarray(ly).astype(float); light += la[..., :3] * (la[..., 3:] / 255) * kg
        V7.draw_phr(core, lay_, V7.lighten(cc, 0.45 * k), int(150 + 105 * k), z)
        rr = random.Random(L_['seed'] + 1)
        for i in range(8):      # 剥がれた彩りの字：まっすぐ上へ、すぐ褪せる（作者 11-25「剥がれた彩りとしての文字は登っていいんだよ、すぐ褪せるし」）
            ch, px, py, ss_, rot = lay_[rr.randrange(len(lay_))]
            tb = rr.uniform(0.0, 2.5); hm = rr.uniform(40, 110); tau = rr.uniform(1.0, 2.2); px = px + rr.uniform(-3, 3)
            a_ = age - tb
            if a_ < 0 or a_ > 3.5 * tau: continue
            yy_ = py - hm * (1 - math.exp(-a_ / tau)); A = 220 * sm(a_ / 0.2) * (1 - sm((a_ - 0.8 * tau) / (1.2 * tau))) * max(0.0, fade12(L_, t))
            if A < 2: continue
            col2 = PAL[(L_['col'] + rr.randrange(3)) % 8]
            pg = Image.new('RGBA', (W, H), (0, 0, 0, 0)); Xp, Yp = V7.to_scr(px, yy_, z)
            V7.SB.paste_c(pg, V7.gtile(ch, 7 * z, col2 + (int(A),)), Xp, Yp)
            pa = np.asarray(pg).astype(float); light += pa[..., :3] * (pa[..., 3:] / 255)
            V7.SB.paste_c(core, V7.gtile(ch, 7 * z, V7.lighten(col2, 0.4) + (int(A),)), Xp, Yp)
    if light.max() > 0:
        V7.add_light(img, V7.bloom_arr(light, z, 1.0))
        img.alpha_composite(core)

# ------------------------------------------------------------ 前半の空＋地＋粒（V6.faded_sky5 の差し替え）
INS_CAM = {}
def ins_cam(t):
    """カット 2：字の原の寄り。低いカメラ（腰より低い）が原を見下ろし、ゆっくり下がる"""
    u = sm((t - 258.235) / 1.18)
    h = 0.62 - 0.20 * u; pitch = math.radians(-20 - 4 * u)
    return dict(loc=[0.35, 1.2 + 0.15 * u, h], fwd=[0.0, math.cos(pitch), math.sin(pitch)], lens=32.0, shift_x=0.0)
def sky12(t):
    F = V7.CUR['F']
    cam = ins_cam(t) if in_insert(F) else PA.cam_of(F)
    img = PS.night_grad(W, H, (6, 8, 20), (14, 18, 38))
    acc, lacc = sky_front(cam, t, lit3(t))
    img = PS.screen(img, acc)
    if lacc.max() > 0: img = PS.screen(img, PS.bloom(lacc, 1.0, 1.6))
    img, gl = plain(cam, t, img)
    if gl.max() > 0: img = PS.screen(img, PS.bloom(gl, 1.0, 1.4))
    if not in_insert(F):
        gli, core = grains_light(cam, t)
        if gli.max() > 0: img = PS.screen(img, PS.bloom(gli, 1.0, 1.5) + core * 1.6)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    z = 1.0 if in_insert(F) else V7.zoom()
    V7.grey_words(out, t, z)
    if not in_insert(F): lit12(out, t, z)
    return out
V6.faded_sky5 = sky12
_body_A0 = V6.body_A
def body_A12(F):
    if in_insert(F):
        e = Image.new('RGBA', (W, H), (0, 0, 0, 0)); return e, e.split()[3]
    return _body_A0(F)
V6.body_A = body_A12

# ------------------------------------------------------------ 後半の背景の作り足し（273 の手の寄り・281 の口元）：灯った星の数だけでは平らなので、
#   画の奥（後ろ）に、昇っていく彩りの光の粒（世界の点、v12 前半と同じ描き方）を足す。照り返しの面は作らない。
RISEB = _grains(2600, 268.9, 283.0, 40.0, 51); RISEB['hm'] = RISEB['hm'] * 1.6 + 1.0; RISEB['tau'] *= 2.2; RISEB['life'] *= 2.0
_rb = np.random.default_rng(52); _ang = _rb.uniform(0, 2 * math.pi, 2600); _rad = 2.5 + 30.0 * _rb.uniform(0, 1, 2600) ** 1.5      # まわり全部（後半のカメラはいろいろな向きを見る）
RISEB['x'] = _rad * np.cos(_ang); RISEB['y'] = _rad * np.sin(_ang)
_skyB0 = V6.sky_B
def sky_B12(t, cam):
    im = _skyB0(t, cam)
    k = 0.0
    if 272.65 <= t < 274.41: k = 1.0
    elif 280.29 <= t < 283.82: k = 1.0 * (1 - sm((t - 282.8) / 1.0))
    elif 268.6 <= t < 283.82: k = 0.45 * V6.cprog(t)
    if k <= 0.01 or 'loc' not in cam: return im
    G = RISEB; age = t - G['t0']
    zf = G['hm'] * (1 - np.exp(-np.clip(age, 0, None) / G['tau']))
    al = G['br'] * k * np.clip(age / 0.3, 0, 1) * (1 - np.clip((age - 0.55 * G['life']) / (0.45 * G['life']), 0, 1)) * (age > 0)
    G['_v'] = np.ones_like(zf)
    out = np.zeros((H, W, 3)); core = np.zeros((H, W, 3))
    m = al > 0.01
    if m.any():
        P = np.stack([G['x'][m], G['y'][m], zf[m]], 1)
        x, y, z, fp = proj_pts(P, cam)
        a = al[m]; ac = G['acc'][m]
        for i in range(len(x)):
            if z[i] < 0.5: continue
            xi, yi = int(round(x[i])), int(round(y[i]))
            if 0 <= xi < W and RN <= yi < H - 4 * RN:
                col = (ACC if ac[i] else AM[0]) * a[i]
                for j in range(5): dot(out, x[i], y[i] + j * R, col * 1.8 * (1 - j / 5) ** 1.5)
                cc_ = (ACC * 1.2 if ac[i] else AM[2]) * a[i] * (1.3 if z[i] < 8 else 1.0)
                dot(core, x[i], y[i], cc_)
                if z[i] < 8 and xi + RN < W: dot(core, x[i] + R, y[i], cc_ * 0.7); dot(core, x[i], y[i] + R, cc_ * 0.7)
    if 280.29 <= t < 283.82:      # 口元の寄り（85 mm で狭い）：画の奥をゆっくり昇る彩りの粒を画の上で足す（後ろの空が平らにならないように）
        rq = np.random.default_rng(77); n = 140
        x0 = rq.uniform(0, W, n); y0 = rq.uniform(-40 * R, H + 60 * R, n); sp = rq.uniform(6 * R, 16 * R, n); br = rq.uniform(0.25, 0.8, n); ac = rq.uniform(0, 1, n) < 0.16
        yy = (y0 - sp * (t - 280.29)) % (H + 80 * R) - 40 * R
        for i in range(n):
            xi, yi = int(x0[i] / R) * RN, int(yy[i] / R) * RN      # r1080：480 の升に（R=1 は元と同じ切り捨て）
            if 0 <= xi < W - RN and 0 <= yi < H - 6 * RN:
                col = (ACC if ac[i] else AM[0]) * br[i] * k
                for j in range(5): out[yi + j * RN:yi + (j + 1) * RN, xi:xi + RN] += col * 1.5 * (1 - j / 5) ** 1.5
                core[yi:yi + RN, xi:xi + RN] += (ACC * 1.2 if ac[i] else AM[2]) * br[i] * k
    if out.max() <= 0: return im
    arr = np.asarray(im).astype(float); rgb = PS.screen(arr[..., :3], PS.bloom(out, 1.0, 1.3) + core * 1.4)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), arr[..., 3:]], -1).astype(np.uint8), 'RGBA')
V6.sky_B = sky_B12

# 行の置き場（前半の 2 カット）は固定する（A と B を別に描いても同じ値。落ちる字もこの値で描かれる）
V6.XF[0] = (124.0, 136.5, 398, 218, 0.72)      # らららららら：右下
V6.XF[1] = (326.0, 138.0, 76, 22, 0.50)        # ららららららら：左上（寄りの頭から引くので、下は肩・服にかかる）

F0, F1 = 6143, 6882
def frames(a=F0, b=F1):
    od = V6.OUTF; os.makedirs(od, exist_ok=True)
    for F in range(a, b + 1):
        p = f'{od}/F_{F}.png'
        if os.path.exists(p) and not os.environ.get('S12_REDO'): continue
        V7.frame7(F).save(p)
        if F % 48 == 0: print('LOG comp', F, round(tF(F), 2), flush=True)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
    elif m == 'one':
        od = os.environ.get('S12_ONE', 'out/work/sabi3_v12/test'); os.makedirs(od, exist_ok=True)
        for F in sys.argv[2].split(','): V7.frame7(int(F)).save(f'{od}/F_{F}.png')
