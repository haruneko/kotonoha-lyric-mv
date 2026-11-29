"""[r1080 11-27 設計の見本] 間奏2 の字の星 v3：字を「空に浮かぶ小さな札」に（正面を向かない・ふわふわ）、点の星を混ぜる、言の葉の星座。元は変えない。
作者 11-27（p2 を見て）：「うーーーん、全部の文字が正面向いてるからすごくキモい。これ、歌詞と一緒でふわふわさせたい。星座もモチーフにいれるとか？
  ただ文字ってそんなにきれいじゃないから魅せ方難しいねこれ」
設計：out/conte/il2_stars_more/design/design.md の v3。tools/r1080/il2_stars_more_v1.py（p2 の足し星）の上に重ねる。
  1. 向き：字の星（今の星・足し星・受け継ぐ色の星・灰白の字・近くの字）は 1 つずつ天球に固定の向き（法線 n）を持つ札。
     n は見る向き（−d）から θ（cos θ は一様）だけ傾け、傾ける向き ψ と札の中の回り ρ も字ごと。札の 2 本の軸を世界の向きで決めて
     画へ写す（透視の微分）ので、縮み・傾き・カメラのロールでの回りが世界と合う。ほぼ真横の札は細く暗い（明るさ×(0.6＋0.4 cos θ)、cos θ は IL2V3_C0〜1、既定 0.3）。字の明るさは IL2V3_GLK（1.25）で縮みの分を戻す。
  2. ふわふわ（歌詞の LY_FUWA と同じ考え：0 を中心に両側、ゆっくり）：位置は天球の接平面で ±IL2V3_BOB rad（周期 5〜9 秒）、
     傾き θ ±10°（7〜12 秒）、回り ρ ±5°（6〜10 秒）。字ごとに位相。227.71 から 1.5 秒かけて乗せる（2S の最後のコマと同じ形で始まる）。
  3. 点の星を混ぜる（IL2V3_MODE=b/c）：大きな段（段 2・3）・灰白の字・近くの字・星座の字は字のまま、段 1 は 30%、段 4（13px）は 15%、段 0 は 0% が字で、
     ほかは点（il2c_v16_common の点の描き方）。字には柔らかいにじみを足す。
  4. 星座（IL2V3_MODE=c）：2S カット 7 から昇って収まる色の星（受け継ぐ星）のうち、行き先の近い物を言の葉の星座の形へ収める。
     言の葉 1 つに星座 1 つ、字は星座の星に読む順で。細い線は収まった後（234.0〜）に灯る。227.71 の位置・速さは今のまま（エルミートの始まりは同じ）。
env：IL2V3_MODE（a：札＋ふわふわ／b：a＋点を混ぜる／c：b＋星座／d：c をレビューで直した物＝星座の字はほぼ正面・大きく明るく、左→右に読む向き、字の間を広く、頭と明るい字の群れから離す。既定 b）、IL2V3_BOB（既定 0.004 rad）、IL2V3_OFF=1 で何もしない。
     p2 の足し星は IL2X_PRESET（既定 p2 にする）。
usage: il2_gs_r.py と同じ（IL2R_W／IL2R_H／IL2_BACK／NPROC／IL2R_LIST、引数 OUT N0 N1）"""
import os, sys, math, runpy, zlib
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/r1080')
os.environ.setdefault('IL2X_PRESET', 'p2')
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import il2_stars_more_v1 as M

MODE = os.environ.get('IL2V3_MODE', 'b'); OFF = os.environ.get('IL2V3_OFF', '0') == '1'
BOB = float(os.environ.get('IL2V3_BOB', '0.004'))
C0_MIN = float(os.environ.get('IL2V3_C0', '0.3'))      # cos θ の下限（v3 の 1 回目は 0.15：細い札が多く暗すぎた）
GL_K = float(os.environ.get('IL2V3_GLK', '1.25'))     # 字の明るさの掛け（札の縮みで減る光を戻す）
PT_K = float(os.environ.get('IL2V3_PTK', '0.6'))      # 点の星の明るさの掛け（点は字より光が集まるので控える）
T_J = 227.7083
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
GLYPH_FRAC = {0: 0.0, 4: 0.15, 1: 0.30, 2: 1.0, 3: 1.0}
CONST = [('らららららら', 'この曲 2A'), ('ららららら', 'この曲 2A'), ('ららららら', '曲H')]      # 2S カット 7 の星座のららららら（2S 言葉の星座 v2）
ST = dict(t=0.0, R=None, il1=False, yc=0.5, z=1.0)
P = {}

def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def params(key):
    if key not in P:
        h = zlib.crc32(repr(('il2v3', key)).encode()); r = np.random.default_rng(h)
        P[key] = dict(c0=r.uniform(C0_MIN, 1.0), psi=r.uniform(0, 2 * math.pi), rho=math.radians(r.uniform(-25, 25)),
                      pb=r.uniform(5, 9, 2), fb=r.uniform(0, 6.3, 2), pt=r.uniform(7, 12), ft=r.uniform(0, 6.3), pr=r.uniform(6, 10), fr=r.uniform(0, 6.3),
                      pp=r.uniform(9, 14), fp=r.uniform(0, 6.3), u=r.random())
    if MODE == 'd' and key[0] == 'r' and key[1] in CMAP and not P[key].get('cfix'):
        P[key].update(c0=0.97, rho=math.radians(((P[key]['u'] * 2) - 1) * 6), cfix=True)
    return P[key]

_HM = {}
def hmask(ch, px, S=4):
    k = (ch, round(px * 4) / 4)
    if k not in _HM:
        f = ImageFont.truetype(FONT, max(4, int(round(px * S)))); n = int(px * S * 2) + 8; im = Image.new('L', (n, n), 0)
        ImageDraw.Draw(im).text((n // 2, n // 2), ch, fill=255, font=f, anchor='mm'); bb = im.getbbox(); _HM[k] = im.crop(bb) if bb else im
    return _HM[k]

def cam_ctx():
    """今の描きの R と、画の点 → 天球の向き"""
    IL = M_IL[0]
    if ST['il1']:
        def ray(x, y):
            xs = (x - IL.W / 2) / (IL.W * ST['z']) + 0.5; ys = (y - IL.H / 2) / (IL.H * ST['z']) + ST['yc']
            return IL.ray_of_screen(*IL.il1_xy(xs, ys))
        return IL.R0, ray, ST['z']
    R = ST['R']
    def ray(x, y):
        c = np.array([(x - IL.W / 2) / IL.FOC, -(y - IL.H / 2) / IL.FOC, 1.0]); c /= np.linalg.norm(c); return R @ c
    return R, ray, 1.0
def jac(R, d, v, FOC):
    c = R.T @ d; dc = R.T @ v; cz = c[2]
    return np.array([FOC * (dc[0] * cz - c[0] * dc[2]) / cz ** 2, -FOC * (dc[1] * cz - c[1] * dc[2]) / cz ** 2])

def card(key, x, y, t):
    """(A 2×2：字の px → 画の px、位置のずれ dx,dy、明るさの掛け)"""
    IL = M_IL[0]; R, ray, zk = cam_ctx(); d = ray(x, y)
    up = np.array([0.0, 1.0, 0.0]); b1 = np.cross(up, d); b1 /= max(1e-6, np.linalg.norm(b1)); b2 = np.cross(d, b1)
    p = params(key); k = ss((t - T_J) / 1.5)
    th0 = math.acos(p['c0']); th = min(math.radians(82), max(0.0, th0 + math.radians(10) * math.sin(2 * math.pi * t / p['pt'] + p['ft']))) * k
    psi = p['psi'] + math.radians(15) * math.sin(2 * math.pi * t / p['pp'] + p['fp'])
    rho = (p['rho'] + math.radians(5) * math.sin(2 * math.pi * t / p['pr'] + p['fr'])) * k
    n = -math.cos(th) * d + math.sin(th) * (math.cos(psi) * b1 + math.sin(psi) * b2)
    e1 = b1 - (b1 @ n) * n; e1 /= np.linalg.norm(e1); e2 = np.cross(e1, n)       # e2：札の「上」（θ＝0 で b2）
    if e2 @ b2 < 0: e2 = -e2
    c_, s_ = math.cos(rho), math.sin(rho); g1 = c_ * e1 + s_ * e2; g2 = -s_ * e1 + c_ * e2
    Jx = jac(R, d, g1, IL.FOC) * zk; Jy = -jac(R, d, g2, IL.FOC) * zk
    Fx = jac(R, d, b1, IL.FOC) * zk; Fy = -jac(R, d, b2, IL.FOC) * zk
    nrm = math.sqrt(abs(Fx[0] * Fy[1] - Fx[1] * Fy[0])) + 1e-9
    A = np.stack([Jx, Jy], 1) / nrm
    bo = BOB * k * (math.sin(2 * math.pi * t / p['pb'][0] + p['fb'][0]) * b1 + math.sin(2 * math.pi * t / p['pb'][1] + p['fb'][1]) * b2)
    off = jac(R, d, bo, IL.FOC) * zk
    return A, off, 0.6 + 0.4 * math.cos(th)

def put_card(acc, ch, px, A, X, Y, val, S=4):
    m = hmask(ch, px, S); w, h = m.size
    cs = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [-w / 2, h / 2], [w / 2, h / 2]]) / S
    q = cs @ A.T; x0 = math.floor(X + q[:, 0].min()) - 1; y0 = math.floor(Y + q[:, 1].min()) - 1
    ow = math.ceil(X + q[:, 0].max()) + 2 - x0; oh = math.ceil(Y + q[:, 1].max()) + 2 - y0
    if ow <= 0 or oh <= 0 or ow > 400 or oh > 400: return
    try: Ai = np.linalg.inv(A)
    except np.linalg.LinAlgError: return
    cx, cy = (X - x0) * S, (Y - y0) * S
    a, b, c, d_ = Ai[0, 0], Ai[0, 1], Ai[1, 0], Ai[1, 1]
    data = (a, b, w / 2 - a * cx - b * cy, c, d_, h / 2 - c * cx - d_ * cy)
    o = m.transform((ow * S, oh * S), Image.AFFINE, data, resample=Image.BILINEAR).reduce(S)
    g = np.asarray(o, float) / 255.0
    H, W = acc.shape[:2]; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + ow), min(H, y0 + oh)
    if xa >= xb or ya >= yb: return
    acc[ya:yb, xa:xb] += g[ya - y0:yb - y0, xa - x0:xb - x0, None] * val[None, None]

M_IL = [None]; G_ = {}
def draw_items(shape, items, t, lines=None):
    """items：(x, y, px, col, a, key, ch, as_point, tier)。字は札で、点は点の描き方で。返り値：光の量（H,W,3）"""
    C = G_['C']; acc = np.zeros(shape + (3,)); gl = np.zeros(shape + (3,)); pts = []
    for (x, y, px, col, a, key, ch, as_pt, tier) in items:
        if a <= 0.01: continue
        if as_pt: pts.append((x, y, tier, col, a)); continue
        A, off, bk = card(key, x, y, t)
        put_card(gl, ch, px, A, x + off[0], y + off[1], np.asarray(col, float) * a * bk * 1.15 * GL_K * C.GAIN.get(int(tier), 1.0))
    if pts:
        xs, ys, ts, cs, as_ = zip(*pts)
        acc += G_['P0'](shape, np.array(xs), np.array(ys), np.array([t_ if t_ in (1, 2, 3) else 1 for t_ in ts]), np.array(cs), np.array(as_) * PT_K, M_IL[0].K)
    if MODE in ('b', 'c', 'd'):      # 字の柔らかいにじみ
        gi = Image.fromarray(np.clip(gl, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2 * M_IL[0].K))
        acc += np.asarray(gi, float) * 0.35
    if lines is not None: acc += lines
    return acc + gl

def as_point(key, tier):
    if MODE == 'a': return False
    if key[0] == 'r' and key[1] in CMAP: return False
    return params(key)['u'] >= GLYPH_FRAC.get(int(tier), 1.0)

def stars_acc_v3(shape, x, y, tier, col, a, sc=1.0, grow=None):
    """C.stars_acc の差し替え（il1_16 と近くの字の点が呼ぶ）"""
    C = G_['C']; G = G_['G']; keys = C._GIDS; C._GIDS = None; C._GLY = True
    x = np.asarray(x, float); y = np.asarray(y, float); tier = np.asarray(tier, int); col = np.asarray(col, float).reshape(-1, 3); a = np.asarray(a, float)
    if len(x) == 0: return np.zeros(shape + (3,))
    g = np.ones(len(x)) if grow is None else np.asarray(grow, float); t = ST['t']; items = []
    for i in range(len(x)):
        k = keys[i]; ch = G['POOL'][G['gidx'](k)]; px = max(3.0, G['SIZES'][int(tier[i])] * sc * g[i])
        if k[0] == 'r' and k[1] in CMAP:
            ch = CMAP[k[1]][0]; r = M_V[0]._R['rows'][k[1]]; u = ss((t - T_J) / max(0.5, r['ta'] - T_J)); px = px + ((8 if MODE == 'c' else 10) * sc - px) * u; a[i] = min(1.3 if MODE == 'c' else 1.5, a[i] * (1 + (1.2 if MODE == 'c' else 1.8) * u))
        items.append((x[i], y[i], px, col[i], a[i], k, ch, as_point(k, tier[i]), int(tier[i])))
    return draw_items(shape, items, t, const_lines(shape, keys, x, y, a, t))

def halo_v3(acc, sc=1.0):
    C = G_['C']
    if C._GLY: C._GLY = False; return acc
    return G_['halo0'](acc, sc)

# ---------------------------------------------------------------- 星座（MODE c）
CMAP = {}; CFIG = []
def plan_const(IL, V):
    """受け継ぐ色の星のうち、行き先の近い物を星座の形へ。形は不揃いな星図の折れ線（5〜9 星）、字は読む順"""
    from scipy.optimize import linear_sum_assignment
    rng = np.random.default_rng(3141); rows = V._R['rows']
    cen = [(0.24, 0.30), (0.62, 0.20), (0.80, 0.52)] if MODE == 'c' else [(0.10, 0.16), (0.46, 0.08), (0.74, 0.34)]      # d：頭・受け継ぐ明るい字の群れから離す
    used = set(); dI = V._R['dI'].copy()
    for (txt, src), (cx, cy) in zip(CONST, cen):
        n = len(txt); pts = [(cx, cy)]; ang = rng.uniform(0, 2 * math.pi)
        while len(pts) < n:
            a2 = (ang + rng.normal(0, 1.1)) if MODE == 'c' else rng.normal(0, 0.45); st = rng.uniform(0.055, 0.085) if MODE == 'c' else rng.uniform(0.075, 0.095)      # d：左→右に読める向き、字の間を広く
            nx, ny = pts[-1][0] + st * math.cos(a2) * 270 / 480, pts[-1][1] + st * math.sin(a2)
            if not (0.05 < nx < 0.95 and 0.06 < ny < 0.80) or min(math.hypot((nx - px_) * 480 / 270, ny - py_) for px_, py_ in pts) < 0.05: ang += 1.0; continue
            pts.append((nx, ny)); ang = a2
        pts = np.array(pts); cand = [j for j in range(len(rows)) if j not in used]
        Tc = np.array([rows[j]['T'] for j in cand]); cost = np.hypot((Tc[:, None, 0] - pts[None, :, 0]) * 480 / 270, Tc[:, None, 1] - pts[None, :, 1])
        ri, ci = linear_sum_assignment(cost)
        fig = [None] * n
        for a_, b_ in zip(ri, ci):
            j = cand[a_]; used.add(j); r = rows[j]; r['T'] = np.array(pts[b_]); fig[b_] = j
            CMAP[j] = (txt[b_], len(CFIG), b_)
            dist = max(0.0, r['P0'][1] - r['T'][1]); r['ta'] = float(min(234.4, max(231.4, r['ta'])))
            dI[j] = IL.ray_of_screen(*IL.il1_xy(*r['T']))
        CFIG.append(dict(txt=txt, src=src, rows=fig))
    V._R['dI'] = dI
    print('LOG il2v3 constellations', [(f['txt'], f['rows']) for f in CFIG], flush=True)

def const_lines(shape, keys, x, y, a, t):
    if MODE not in ('c', 'd') or not CFIG: return None
    pos = {k[1]: (x[i], y[i], a[i]) for i, k in enumerate(keys) if k[0] == 'r' and k[1] in CMAP}
    if not pos: return None
    lk = ss((t - 234.0) / 1.5)
    if lk <= 0: return None
    S = 4; H, W = shape; im = Image.new('L', (W * S, H * S), 0); dr = ImageDraw.Draw(im); K = M_IL[0].K
    for f in CFIG:
        for j0, j1 in zip(f['rows'][:-1], f['rows'][1:]):
            if j0 in pos and j1 in pos:
                x0, y0, a0 = pos[j0]; x1, y1, a1 = pos[j1]; L = math.hypot(x1 - x0, y1 - y0); gap = (5.5 if MODE == 'c' else 6.5) * K
                if L < 2 * gap: continue
                ux, uy = (x1 - x0) / L, (y1 - y0) / L
                v = int(255 * min(1.0, min(a0, a1) * lk * (0.9 if MODE == 'c' else 1.0)))
                dr.line([((x0 + ux * gap) * S, (y0 + uy * gap) * S), ((x1 - ux * gap) * S, (y1 - uy * gap) * S)], fill=v, width=max(1, int(round(0.7 * K * S))))
    g = np.asarray(im.reduce(S), float) / 255.0
    return g[..., None] * np.array([170, 185, 225.0])[None, None] * 0.75

# ---------------------------------------------------------------- 天球の描き（il2_v16_r.sky3d16 の写し：字の星・灰白の字・近くの字を札で）
M_V = [None]
def sky3d_v3(t):
    V = M_V[0]; IL = V.IL; C = G_['C']; K = IL.K; W, H = IL.W, IL.H; _R = V._R
    R, Cp = IL.cam(t); ST.update(t=t, R=R, il1=False)
    dk = V.dk_f(t); sk = V.sat_k(t)
    Dw = IL._DC @ R.T; el = np.arcsin(np.clip(Dw[..., 1], -1, 1))
    k = np.clip((H / 2 - IL.FOC * np.tan(np.clip(el - math.radians(IL.P0), -1.2, 1.2))) / H, -0.08, 1.25)
    k = np.maximum(k, 0.45 * V.ss((t - 234.8) / 12.0))
    col = np.array(V.SKY_TOP, float) + (np.array(V.SKY_LOW, float) - np.array(V.SKY_TOP, float)) * k[..., None]
    bk = Dw @ IL.BN; lon = np.arctan2(Dw @ IL.BE2, Dw @ IL.BE1)
    ba = V.ss((t - 235.4) / 2.5) * dk
    if ba > 0.001:
        hz = np.exp(-(bk / 0.10) ** 2) * np.clip(0.55 + 0.45 * IL.band_tex(lon, np.clip(bk, -0.39, 0.39)), 0, 1.6)
        hz2 = np.exp(-(bk / 0.05) ** 2) * np.clip(0.4 + 0.6 * IL.band_tex(lon * 1.0 + 1.3, np.clip(bk * 1.5, -0.39, 0.39)), 0, 1.6)
        col += (hz[..., None] * np.array((13, 15, 22)) + hz2[..., None] * np.array((11, 12, 17))) * ba
    col = V.desat(col, 0.35 + 0.65 * (1 - V.ss((t - V.T_F0) / 0.3))) * dk
    SD = np.concatenate([IL.SD, _R['dI']]); n0 = len(IL.SD); nr = len(_R['dI'])
    use = np.concatenate([_R['use'], np.ones(nr, bool)]); STA = np.concatenate([IL.STA, np.full(nr, 0.0)]); gly = np.concatenate([_R['gly'], np.zeros(nr, bool)])
    cs = SD @ R; ok = (cs[:, 2] > 0.05) & use
    x = W / 2 + IL.FOC * cs[:, 0] / np.maximum(cs[:, 2], 1e-3); y = H / 2 - IL.FOC * cs[:, 1] / np.maximum(cs[:, 2], 1e-3)
    ok &= (x > -6 * K) & (x < W + 6 * K) & (y > -6 * K) & (y < H + 6 * K) & (t >= STA)
    rn = np.clip(np.hypot(x - W / 2, y - H / 2) / math.hypot(W / 2, H / 2), 0, 1); toff = V.T_F0 + 0.9 * (1 - rn)
    tw = 0.85 + 0.15 * np.sin(2 * math.pi * np.concatenate([IL.SF, np.full(nr, 0.45)]) * t + np.concatenate([IL.SPH, [r['ph'] for r in _R['rows']]]))
    b = np.concatenate([IL.SB, [r['br'] for r in _R['rows']]])
    a = b * np.concatenate([_R['bmul'], np.ones(nr)]) * np.clip((t - STA) / 0.6, 0, 1) * tw * (1 - np.clip((t - toff) / 0.45, 0, 1)) * dk ** 0.5
    a[n0:] = np.array([V.S2.alpha(r, t) for r in _R['rows']]) * (1 - np.clip((t - toff[n0:]) / 0.45, 0, 1)) * dk ** 0.5
    ok &= a > 0.02
    rgb = np.concatenate([V.desat(_R['rgb'], sk), V.desat(np.array([V.S2.colour(r, t) for r in _R['rows']]), 1 - V.ss((t - V.T_F0) / 0.3))])
    tier = np.concatenate([_R['tier'], [r['tier'] for r in _R['rows']]])
    pt = ok & ~gly; idx = np.where(pt)[0]
    keys = [('s', int(k_)) if k_ < n0 else ('r', int(k_ - n0)) for k_ in idx]
    M.CTX[0] = 'sph'; C._GIDS = keys
    acc = stars_acc_v3((H, W), x[pt], y[pt], tier[pt], rgb[pt], a[pt], sc=K)
    # 灰白の小さな字の星・近くの字の星も札で（今は画に貼る灰の字。ここは足し算の光にする：暗い空の上ではほぼ同じ）
    items = []; roll = 0.0
    for i in np.where(ok & gly)[0]:
        ch = IL.SV[i]['ch'] if i < len(IL.SV) and IL.SV[i].get('ch') else _R['chs'][i]
        if not ch: continue
        items.append((x[i], y[i], (7 if _R['band'][i] else 8) * K * 0.8, np.array((190, 194, 206.0)), min(1.0, a[i]) * 0.6, ('g', int(i)), ch, False, 2))
    pts = []; _NK = []
    for _ni, nd in enumerate(IL.NEAR):
        c_ = R.T @ (nd['P'] - Cp)
        if c_[2] < 1.0: continue
        xx_ = W / 2 + IL.FOC * c_[0] / c_[2]; yy_ = H / 2 - IL.FOC * c_[1] / c_[2]
        if not (-12 * K < xx_ < W + 12 * K and -12 * K < yy_ < H + 12 * K): continue
        dist = float(np.linalg.norm(c_)); rn_ = min(1.0, math.hypot(xx_ - W / 2, yy_ - H / 2) / math.hypot(W / 2, H / 2))
        an = nd['b'] * V.ss((t - 235.0) / 1.5) * (0.85 + 0.15 * math.sin(6.28 * nd['f'] * t + nd['ph'])) * (1 - V.ss((t - (V.T_F0 + 0.9 * (1 - rn_))) / 0.45)) * min(1.0, 1.4 - dist / 55) * dk ** 0.5
        if an < 0.03: continue
        if nd['gly']:
            s_ = max(6.0, min(11.0, 150 / dist)) * K * 0.8
            items.append((xx_, yy_, s_, np.array((200, 204, 216.0)), an * 0.75, ('ng', _ni), nd['ch'], False, 2))
        else:
            if 'rgb' not in nd: nd['rgb'] = C.hsv(C.pick_hue(np.random.default_rng(int(nd['ph'] * 1e4))), 0.5, 1.0)
            pts.append((xx_, yy_, V.desat(nd['rgb'], sk), an)); _NK.append(('n', _ni))
    if items: acc = acc + draw_items((H, W), items, t)
    if pts:
        C._GIDS = _NK; xx, yy, cc, aa = zip(*pts); acc = acc + stars_acc_v3((H, W), xx, yy, [2] * len(xx), np.array(cc), aa, sc=K)
    acc = G_['halo_g'](acc, K)
    img = Image.fromarray(np.clip(col + acc, 0, 255).astype(np.uint8)).convert('RGBA')
    M.CTX[0] = ''
    return IL.her3(img, t, dk)

def patch(V18):
    V = V18.V; IL = V.IL; C = sys.modules['il2c_v16_common']; G = C.stars_acc.__globals__
    import s2sky_gc_v1 as Gc
    M_IL[0] = IL; M_V[0] = V; G_.update(C=C, G=G, P0=Gc._STARS_ACC0, halo0=G['_HALO'], halo_g=G['halo_glyph'])
    C.SIG.setdefault(0, 0.45); C.SIG.setdefault(4, 0.48)
    _init = V18.init18; _d = []
    def init18():
        _init()
        if not _d:
            _d.append(1)
            if MODE in ('c', 'd'): plan_const(IL, V)
    V18.init18 = init18
    C.stars_acc = stars_acc_v3      # にじみ（C.halo）は il2_gs_r の halo_glyph のまま（C._GLY で字のにじみ）
    _il1 = V.il1_16
    def il1_16(t):
        yc, z = V.view_at(t); ST.update(t=t, il1=True, yc=yc, z=z)
        _gt = IL.gtile
        def gtile(ch, s, col, a):      # IL-1 の灰白の字：字ごとの向きの代わりに字で決める札（IL-1 は短く、数も 10 ほど）
            g = _gt(ch, s, col, a); A, off, bk = card(('gt', ch), IL.W / 2, IL.H / 3, t)
            w, h = g.size; Ai = np.linalg.inv(A); cx, cy = w / 2, h / 2
            return g.transform((w, h), Image.AFFINE, (Ai[0, 0], Ai[0, 1], cx - Ai[0, 0] * cx - Ai[0, 1] * cy, Ai[1, 0], Ai[1, 1], cy - Ai[1, 0] * cx - Ai[1, 1] * cy), resample=Image.BICUBIC)
        IL.gtile = gtile
        try: return _il1(t)
        finally: IL.gtile = _gt; ST['il1'] = False
    V.il1_16 = il1_16
    V.sky3d16 = sky3d_v3
    print('LOG il2v3 patched mode', MODE, 'bob', BOB, flush=True)

_patch1 = M.patch
def patch_both(V18):
    _patch1(V18)
    if not OFF: patch(V18)
M.patch = patch_both

if __name__ == '__main__':
    sys.argv = [ROOT + '/tools/r1080/il2_gs_r_s2gc.py'] + sys.argv[1:]
    runpy.run_path(sys.argv[0], run_name='__main__')
