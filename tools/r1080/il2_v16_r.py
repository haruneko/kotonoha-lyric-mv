"""[r1080 11-26] tools/il2_v16.py の解像度の倍率つきの写し（元は変えない）。IL2R_W／IL2R_H（既定 480×270）、K＝W/480。
  - tools/gs_v39_gs_render2.py の patch_il16（星を小さな字で描くための星ごとの鍵 C._GIDS）を始めから入れてある（tools/r1080/il2_gs_r.py が使う）
  - 画素の値を K 倍：星の大きさ（stars_acc・halo の sc＝K。字の星の S の 4/6/8px も sc で伸びる）、画の縁の ±6/8/10/12px、
    灰白の字の星 7/8px・近くの字の星 6〜11px・そのにじみ σ0.8、2S の空の地のメディアン 9・σ8・左右の足し 60px・上 6 行、
    立ち上りの灰の句（7.5〜10.5px、ゆらぎ ±1・0.6px/字）・箔（11.5px）、見上げの 6px、箔の光 σ2.2/1.3/0.6、満ちる光の最大値 3・σ0.7/1.6
  - 2S の側（sabi2_v16_2d：人物・崩れの粒・2S の最後の空）は 960 の作業のまま描いてから W,H へ（to_il は 2S の画の座標のまま＝元の 480 の値）。
    2S の 1080 化は 2S の作業（掲示板 T10）。ここでは 960 の 2S を伸ばして使う
--- 以下、元の説明 ---
[il2c v16 11-24] 間奏 2（227.71〜254.1、曲のコマ F 5465〜6097）を通しで描く。カメラ・見上げるりりせの影（逆光）は tools/il2_2d_v15.py（v3、b3c）のまま。
作者 11-24：「1 は間奏はらららららの星空を見せたい。…歌えよの前に一気に褪せさせて暗くしてから金色を立ち上らせる」「2 は推奨で」（立ち上りは無彩〜淡い金で白へ）
  「方向は合ってるから星の出来方固まり方とかは数値で見ながら決めてね…暖色を使わない縛りしてたろうからそこも合わせて確認」。
流れ：
  227.71〜234.8 IL-1（ティルトアップ）：下は 2S の最後のコマの空そのもの（灰を通さない）。2S で字・帯から剥がれた色の星（tools/sabi2_v16_2d.ROWS）が
     同じ速さのまま昇り続け、絵の上半分の星座の置き場へゆるんで収まる（エルミート補間、着くのは 231.4〜234.4）。上の夜空の星も 228.6〜233.6 に灯り、
     色は 228.3〜232.8 で淡い色かららららららへ。昇る字は灰白（言葉に色は無い）、着いた所で色の星が灯る。
  234.8〜247.06 天球（il2_2d_v15 の cam3）：同じ星（受け継いだ色の星を含む）を 1 種類の描き方で。天の川は 2S と同じ扱い＝言葉でできた色の無い帯（細かい白い点＋薄い霞）。
  247.06〜248.24（1 小節）：一気に褪せる（彩度 0.3 秒で 0）→ 暗く（1.18 秒で 0）。星は外から中へ 0.9 秒ずらして消える。影の縁も一緒に。
  248.24〜249.41（1 小節）：闇。
  249.41〜254.1（4 小節）：闇に灰の昔の句、そこから字が剥がれて昇る。字の色は 無彩（銀）→ 淡い金 → 白。地は下から淡い金の光が満ちて白へ（254.0 で白）。
色の決まり（out/conte/il2c/warm_audit.md）：間奏の空は 12 色相（暖色を含む。金 45〜60° は半分）。立ち上りの金は淡い金だけ（琥珀・朱は使わない）。3S は触らない。
  uv run --with pillow --with numpy --with scipy python3 tools/il2_v16.py OUT_DIR [F0 F1]   （連番 F_%d.png、480×270）"""
import math, os, random, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/r1080')
import numpy as np
from PIL import Image, ImageFilter
import il2_2d_v15_r as IL
import sabi2_v16_2d as S2
import il2c_v16_common as C
D = S2.D; SK = S2.SK; B = S2.B
W, H, FPS = IL.W, IL.H, 24
K = IL.K; H0 = 270
def kodd(v): n = int(round(v * K)); return n if n % 2 else n + 1
ss = IL.ss
T_J = S2.T_J
T_X0, T_X1 = IL.T_X0, IL.T_X1
SKY_TOP, SKY_LOW = (10, 14, 40), (28, 40, 86)      # 夜空（v15 の (12,18,50)・(36,52,108) より少し沈める：色の星を立たせる）
T_F0, BAR = 247.06, 60 / 102 * 2                     # 褪せの頭、1 小節（6/8、付点 4 分＝102）
T_DARK = T_F0 + BAR                                  # 248.24 で闇
CR = (T_F0 + 2 * BAR, 254.1)                         # 金の立ち上り 249.41〜
def sat_k(t):
    """空の星の彩度の掛け：淡い色 → ららららら（228.3〜232.8）、247.06 から 0.3 秒で 0"""
    return (0.3 + 0.7 * ss((t - 228.3) / 4.5)) * (1 - ss((t - T_F0) / 0.3))
def dk_f(t): return 1 - ss((t - T_F0) / BAR)
def desat(col, k):
    """彩度を k 倍（明るさはそのまま）"""
    col = np.asarray(col, float); L = col @ np.array([0.299, 0.587, 0.114])
    return L[..., None] + (col - L[..., None]) * k if col.ndim > 1 else L + (col - L) * k

# ---------------------------------------------------------------- 準備：2S の状態・星の色
_R = {}
def init():
    if _R: return
    S2._init(ROOT + '/out/work/sabi_conte/s2v9c/conte', '/tmp/none_il16')
    rng = np.random.default_rng(1617)
    # 上の夜空の星（IL.STARS）：PATCH（灰の世界の側の星の領域）は使わない。段と色
    keep = [i for i, st in enumerate(IL.STARS) if not (st['ta'] == 226.0 and not st['gly'])]
    tmap = {1.0: 1, 1.4: 2, 1.8: 2, 2.6: 3}
    for st in IL.STARS:
        st['tier'] = tmap[st['s']]; h = C.pick_hue(rng)
        sat = {1: rng.uniform(0.40, 0.60), 2: rng.uniform(0.55, 0.80), 3: rng.uniform(0.50, 0.70)}[st['tier']]
        st['rgb'] = C.hsv(h, sat, 1.0)
    _R['keep'] = keep
    # 天球の星：IL.SV の順は STARS → 一様 → 帯。STARS の分は上と同じ色
    ns = len(IL.STARS); SV = IL.SV; tier = np.zeros(len(SV), int); rgb = np.zeros((len(SV), 3)); use = np.ones(len(SV), bool); band = np.zeros(len(SV), bool)
    for i, s in enumerate(SV):
        if i < ns:
            st = IL.STARS[i]; tier[i] = st['tier']; rgb[i] = st['rgb']; use[i] = i in set(keep)
        elif s.get('band'):
            tier[i] = 1; rgb[i] = C.hsv(rng.uniform(200, 240), rng.uniform(0.0, 0.08), 1.0) * 0.95; band[i] = True
        else:
            tier[i] = tmap[s['s']]; rgb[i] = C.hsv(C.pick_hue(rng), {1: rng.uniform(0.40, 0.60), 2: rng.uniform(0.55, 0.80), 3: rng.uniform(0.50, 0.70)}[tier[i]], 1.0)
    # 帯の小さな灰の字（言葉でできた天の川）：帯の星の 3% を字に
    gly = IL.SGL.copy(); bi = np.where(band)[0]; gsel = bi[rng.random(len(bi)) < 0.03]; gly[gsel] = True
    chs = [None] * len(SV)
    for i in gsel: chs[i] = IL.POOL[int(rng.integers(0, len(IL.POOL)))]
    # 受け継ぐ色の星（2S）：天球の向き
    rows = S2.ROWS
    dI = np.array([IL.ray_of_screen(*IL.il1_xy(r['T'][0], r['T'][1])) for r in rows])
    bmul = np.where(band, 0.55, 1.0)      # 白い帯の星は少し控える（色の星を主に）
    _R.update(tier=tier, rgb=rgb, use=use, band=band, gly=gly, chs=chs, rows=rows, dI=dI, bmul=bmul)
    # 2S の最後のコマの空（人物・色の星・粒なし）と地
    dy_end = D.tilt_dy(T_J, 7) + D.SW_SKY * D.sw_k(T_J); D.SK.EXTRA_DY = D.SW_SKY * D.sw_k(T_J)
    empty = Image.new('RGBA', (D.W, D.H), (0, 0, 0, 0))
    sky2, _ = SK.sky(T_J, T_J, 7, dy_end, empty); B.draw_field(sky2, T_J)
    sky2 = sky2.convert('RGB').resize((W, H), Image.LANCZOS)
    G2 = np.asarray(sky2.filter(ImageFilter.MedianFilter(kodd(9))).filter(ImageFilter.GaussianBlur(8 * K)), np.float32)
    DET2 = np.asarray(sky2, np.float32) - G2; PADX = int(round(60 * K))
    DW = np.pad(DET2, ((0, 0), (PADX, PADX), (0, 0)), mode='reflect')
    MW = np.zeros((H, W + 2 * PADX), np.uint8); MW[:] = 255
    _R.update(dy_end=dy_end, sky2=sky2, G2=G2, G2prof=G2.mean(1), G2top=G2[:int(round(6 * K))].reshape(-1, 3).mean(0), PADX=PADX,
              DET2w=Image.fromarray(np.clip(DW + 128, 0, 255).astype(np.uint8)), M2w=Image.fromarray(MW))
    P, off = D.char_full(T_J, 7, T_J); _R.update(P=P, off=off)
    print('LOG il16 init: rows', len(rows), 'sky stars', int(use.sum()), 'band glyphs', len(gsel), 'G2top', _R['G2top'].round(1), flush=True)

# ---------------------------------------------------------------- 受け継いだ色の星の位置（IL-1 の絵の座標）
def herm(r, t):
    if t >= r['ta']: return r['T']
    Dt = r['ta'] - T_J; s = (t - T_J) / Dt
    h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s; h01 = -2 * s ** 3 + 3 * s ** 2
    return h00 * r['P0'] + h10 * Dt * r['V0'] + h01 * r['T']
def inh_state(t):
    """(xs, ys, 段, 色, 濃さ, 大きさの掛け)。色と濃さは 2S の式を続ける"""
    out = []
    for r in _R['rows']:
        p = herm(r, t); a = S2.alpha(r, t); c = S2.colour(r, t); g = S2.grow(r, t)
        out.append((p[0], p[1], r['tier'], c, a, g))
    return out

# ---------------------------------------------------------------- IL-1（227.71〜235.4）
def view_at(t): return S2.view_at(t)
def to_il(layer, t, scale=2, fill=None):
    yc0, z0 = view_at(227.7); yc, z = view_at(t); r = z / z0; sy = scale * H0 * z * (yc0 - yc); cx, cy = 240 * scale, 135 * scale      # [r1080] 2S の画（960）の座標のまま
    if fill is None: fill = {'L': 0, 'RGB': (0, 0, 0)}.get(layer.mode, (0, 0, 0, 0))
    return layer.transform(layer.size, Image.AFFINE, (1 / r, 0, cx - cx / r, 0, 1 / r, cy - (cy + sy) / r), resample=Image.BILINEAR, fillcolor=fill)
def to_il_wide(layer, t):
    """左右に PADX 足した 2S の画（480 幅＋2×PADX）→ 間奏の t の見え方（480×270）"""
    yc0, z0 = view_at(227.7); yc, z = view_at(t); r = z / z0; sy = H * z * (yc0 - yc); cx, cy = W / 2, H / 2; ox = _R['PADX']
    fill = 0 if layer.mode == 'L' else (128, 128, 128)
    return layer.transform((W, H), Image.AFFINE, (1 / r, 0, cx - cx / r + ox, 0, 1 / r, cy - (cy + sy) / r), resample=Image.BILINEAR, fillcolor=fill)
def pic_xy(xs, ys, t, yc, z):
    """IL-1 の絵の座標 → 画。234.8 からは天球のカメラで写す（天球へのつなぎで星が二重にならない）"""
    if t < T_X0: return (xs - 0.5) * W * z + W / 2, (ys - yc) * H * z + H / 2
    R, _ = IL.cam(t); c = IL.ray_of_screen(*IL.il1_xy(xs, ys)) @ R
    if c[2] <= 0.05: return -99.0, -99.0
    return W / 2 + IL.FOC * c[0] / c[2], H / 2 - IL.FOC * c[1] / c[2]
def il1_16(t):
    yc, z = view_at(t)
    ys = (np.arange(H)[:, None] - H / 2) / (H * z) + yc
    # 地：2S の最後のコマの縦の階調から、3.0 秒で夜空の階調へ（灰を通らない・上下で明るさが逆転しない）
    w = ss((t - T_J) / 3.0)
    seam = 1.5 - 0.5 / 1.12                                                    # 2S の画の上の縁（絵の座標）
    night = np.array(SKY_TOP, float) * (1 - np.clip(ys, 0, 1)) + np.array(SKY_LOW, float) * np.clip(ys, 0, 1)
    yc0, z0 = view_at(227.7); Y2 = np.clip((ys[:, 0] - yc0) * H * z0 + H / 2, 0, H - 1)
    g2 = np.stack([np.interp(Y2, np.arange(H), _R['G2prof'][:, c]) for c in range(3)], -1)
    col = g2 * (1 - w) + night * w
    base = np.repeat(col[:, None, :], W, axis=1)
    # 2S の空の星（地からの差分）を同じティルトで。左右は折り返して足し、引きで縁が見えないように
    det = np.asarray(to_il_wide(_R['DET2w'], t), np.float32) - 128
    m2 = np.asarray(to_il_wide(_R['M2w'], t), np.float32)[..., None] / 255.0
    wr = 0.10 * ss((t - T_J) / 1.0)                                            # 上の縁を時間でやわらげる（227.71 は 2S のまま）
    ed = np.clip((ys - seam) / max(1e-3, wr), 0, 1)[..., None] if wr > 1e-3 else np.ones((H, 1, 1))
    base = base + det * m2 * ed
    # 星（上の夜空・受け継いだ色の星）を 1 種類の描き方で
    sk = sat_k(t); X = []; Y = []; T_ = []; CL = []; A = []; G = []; K_ = []
    for i in _R['keep']:
        st = IL.STARS[i]
        if t < st['ta'] or st['gly']: continue
        x, y = pic_xy(st['x'], st['y'], t, yc, z)
        if not (-8 * K < x < W + 8 * K and -8 * K < y < H + 8 * K): continue
        a = st['b'] * ss((t - st['ta']) / 0.6) * (0.85 + 0.15 * math.sin(2 * math.pi * st['f'] * t + st['ph']))
        X.append(x); Y.append(y); T_.append(st['tier']); CL.append(desat(st['rgb'], sk)); A.append(a); G.append(1.0); K_.append(('s', i))
    for _j, (xs, ys_, tr, c, a, g) in enumerate(inh_state(t)):
        x, y = pic_xy(xs, ys_, t, yc, z)
        X.append(x); Y.append(y); T_.append(tr); CL.append(c); A.append(a); G.append(g); K_.append(('r', _j))
    C._GIDS = K_; acc = C.halo(C.stars_acc((H, W), X, Y, T_, np.array(CL), A, sc=K, grow=G), K)
    img = Image.fromarray(np.clip(base + acc, 0, 255).astype(np.uint8)).convert('RGBA')
    # 夜空の小さな字の星（灰白）
    for i in _R['keep']:
        st = IL.STARS[i]
        if not st['gly'] or t < st['ta']: continue
        x, y = pic_xy(st['x'], st['y'], t, yc, z)
        if not (-10 * K < x < W + 10 * K and -10 * K < y < H + 10 * K): continue
        A_ = int(255 * min(1.0, st['b'] * ss((t - st['ta']) / 0.6)) * 0.6)
        g = IL.gtile(st['ch'], 8 * K, (196, 200, 212), A_).rotate(st['rot'], resample=Image.BICUBIC); img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    # 昇る字（灰白。着いた所で色の星が灯る＝上の星）
    for r in IL.RISE:
        v = (t - r['t0']) / r['dur']
        if v < 0 or v > 1.15: continue
        e = 1 - (1 - min(v, 1.0)) ** 2.2
        xs = r['x0'] + (r['st']['x'] - r['x0']) * e + r['sw'] * math.sin(r['wf'] * 6.28 * (t - r['t0'])); ys_ = r['y0'] + (r['st']['y'] - r['y0']) * e
        x, y = pic_xy(xs, ys_, t, yc, z)
        a = 200 * ss(v / 0.15) * (1 - ss((v - 0.9) / 0.25))
        if a < 3: continue
        g = IL.gtile(r['ch'], r['s'] * K * z * (1 - 0.35 * e), (206, 210, 222), a).rotate(r['rot'] * (1 - e), resample=Image.BICUBIC)
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(1.0 * K)), (int(x - g.width / 2), int(y - g.height / 2))); img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    # 2S の崩れの粒・「う」の粒・人物（960 で描いて同じティルトで）
    if t < 229.5:
        ov = Image.new('RGBA', (D.W, D.H), (0, 0, 0, 0))
        sp = SK.spill_points(t, t, 7, _R['dy_end'])
        if sp is not None:
            fa = 1 - ss((t - 227.72) / 1.2); sp.putalpha(sp.split()[3].point(lambda v: int(v * fa))); ov.alpha_composite(sp)
        lm = D.lyric_motes(t)
        if lm is not None: ov.alpha_composite(lm)
        ov = to_il(ov, t)
        dch = D.ch_shift(t)
        if dch < 560:
            P, off = _R['P'], _R['off']; d0 = D.ch_shift(t - 0.4 / 24); n = int(abs(dch - d0) / 1.5) + 1; acc2 = np.zeros((D.H, D.W, 4), np.float32)
            for i in range(n):
                a_ = np.asarray(D.crop_shift(P, off, dch + (d0 - dch) * i / max(1, n - 1))).astype(np.float32); a_[..., :3] *= a_[..., 3:4] / 255.0; acc2 += a_
            acc2 /= n; rgb = np.where(acc2[..., 3:4] > 0, acc2[..., :3] / np.maximum(acc2[..., 3:4] / 255.0, 1e-3), 0)
            ch = Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), acc2[..., 3:4]], 2).astype('uint8'), 'RGBA')
            SK.halo(ov, ch); ov.alpha_composite(ch)
        img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    return img

# ---------------------------------------------------------------- 天球（234.8〜249.41）
def sky3d16(t):
    R, Cp = IL.cam(t)
    dk = dk_f(t); sk = sat_k(t)
    Dw = IL._DC @ R.T; el = np.arcsin(np.clip(Dw[..., 1], -1, 1))
    k = np.clip((H / 2 - IL.FOC * np.tan(np.clip(el - math.radians(IL.P0), -1.2, 1.2))) / H, -0.08, 1.25)
    k = np.maximum(k, 0.45 * ss((t - 234.8) / 12.0))
    col = np.array(SKY_TOP, float) + (np.array(SKY_LOW, float) - np.array(SKY_TOP, float)) * k[..., None]
    # 天の川：言葉でできた色の無い帯。霞は薄い下敷き（v15 の青い雲の 0.45 倍、無彩寄り）
    bk = Dw @ IL.BN; lon = np.arctan2(Dw @ IL.BE2, Dw @ IL.BE1)
    ba = ss((t - 235.4) / 2.5) * dk
    if ba > 0.001:
        hz = np.exp(-(bk / 0.10) ** 2) * np.clip(0.55 + 0.45 * IL.band_tex(lon, np.clip(bk, -0.39, 0.39)), 0, 1.6)
        hz2 = np.exp(-(bk / 0.05) ** 2) * np.clip(0.4 + 0.6 * IL.band_tex(lon * 1.0 + 1.3, np.clip(bk * 1.5, -0.39, 0.39)), 0, 1.6)
        col += (hz[..., None] * np.array((13, 15, 22)) + hz2[..., None] * np.array((11, 12, 17))) * ba
    col = desat(col, 0.35 + 0.65 * (1 - ss((t - T_F0) / 0.3))) * dk
    # 星：天球の星＋受け継いだ色の星
    SD = np.concatenate([IL.SD, _R['dI']]); n0 = len(IL.SD)
    use = np.concatenate([_R['use'], np.ones(len(_R['dI']), bool)])
    STA = np.concatenate([IL.STA, np.full(len(_R['dI']), 0.0)])
    gly = np.concatenate([_R['gly'], np.zeros(len(_R['dI']), bool)])
    cs = SD @ R; ok = (cs[:, 2] > 0.05) & use
    x = W / 2 + IL.FOC * cs[:, 0] / np.maximum(cs[:, 2], 1e-3); y = H / 2 - IL.FOC * cs[:, 1] / np.maximum(cs[:, 2], 1e-3)
    ok &= (x > -6 * K) & (x < W + 6 * K) & (y > -6 * K) & (y < H + 6 * K) & (t >= STA)
    rn = np.clip(np.hypot(x - W / 2, y - H / 2) / math.hypot(W / 2, H / 2), 0, 1); toff = T_F0 + 0.9 * (1 - rn)      # 外から中へ 0.9 秒ずらして消える
    tw = 0.85 + 0.15 * np.sin(2 * math.pi * np.concatenate([IL.SF, np.full(len(_R['dI']), 0.45)]) * t + np.concatenate([IL.SPH, [r['ph'] for r in _R['rows']]]))
    b = np.concatenate([IL.SB, [r['br'] for r in _R['rows']]])
    a = b * np.concatenate([_R['bmul'], np.ones(len(_R['dI']))]) * np.clip((t - STA) / 0.6, 0, 1) * tw * (1 - np.clip((t - toff) / 0.45, 0, 1)) * dk ** 0.5
    a[n0:] = np.array([S2.alpha(r, t) for r in _R['rows']]) * (1 - np.clip((t - toff[n0:]) / 0.45, 0, 1)) * dk ** 0.5
    ok &= a > 0.02
    rgb = np.concatenate([desat(_R['rgb'], sk), desat(np.array([S2.colour(r, t) for r in _R['rows']]), 1 - ss((t - T_F0) / 0.3))])
    tier = np.concatenate([_R['tier'], [r['tier'] for r in _R['rows']]])
    pt = ok & ~gly
    C._GIDS = [('s', int(k_)) if k_ < n0 else ('r', int(k_ - n0)) for k_ in np.where(pt)[0]]; acc = C.halo(C.stars_acc((H, W), x[pt], y[pt], tier[pt], rgb[pt], a[pt], sc=K), K)
    img = Image.fromarray(np.clip(col + acc, 0, 255).astype(np.uint8)).convert('RGBA')
    roll = math.degrees(math.atan2(R[1, 0], R[1, 1]))
    for i in np.where(ok & gly)[0]:      # 小さな字の星（灰白）
        ch = IL.SV[i]['ch'] if i < len(IL.SV) and IL.SV[i].get('ch') else _R['chs'][i]
        if not ch: continue
        A_ = int(255 * min(1.0, a[i]) * 0.6)
        g = IL.gtile(ch, (7 if _R['band'][i] else 8) * K, (190, 194, 206), A_).rotate(IL.SV[i]['rot'] - roll, resample=Image.BICUBIC); img.alpha_composite(g, (int(x[i] - g.width / 2), int(y[i] - g.height / 2)))
    # 近くの字の星（灰白の字／色の点）。視差は v15 のまま
    pts = []; _NK = []
    for _ni, nd in enumerate(IL.NEAR):
        c_ = R.T @ (nd['P'] - Cp)
        if c_[2] < 1.0: continue
        xx_ = W / 2 + IL.FOC * c_[0] / c_[2]; yy_ = H / 2 - IL.FOC * c_[1] / c_[2]
        if not (-12 * K < xx_ < W + 12 * K and -12 * K < yy_ < H + 12 * K): continue
        dist = float(np.linalg.norm(c_)); rn_ = min(1.0, math.hypot(xx_ - W / 2, yy_ - H / 2) / math.hypot(W / 2, H / 2))
        an = nd['b'] * ss((t - 235.0) / 1.5) * (0.85 + 0.15 * math.sin(6.28 * nd['f'] * t + nd['ph'])) * (1 - ss((t - (T_F0 + 0.9 * (1 - rn_))) / 0.45)) * min(1.0, 1.4 - dist / 55) * dk ** 0.5
        if an < 0.03: continue
        if nd['gly']:
            s_ = max(6.0, min(11.0, 150 / dist)) * K
            g = IL.gtile(nd['ch'], s_, (200, 204, 216), int(255 * an)).rotate(nd['rot'] - roll, resample=Image.BICUBIC)
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(0.8 * K)), (int(xx_ - g.width / 2), int(yy_ - g.height / 2))); img.alpha_composite(g, (int(xx_ - g.width / 2), int(yy_ - g.height / 2)))
        else:
            if 'rgb' not in nd: nd['rgb'] = C.hsv(C.pick_hue(np.random.default_rng(int(nd['ph'] * 1e4))), 0.5, 1.0)
            pts.append((xx_, yy_, desat(nd['rgb'], sk), an)); _NK.append(('n', _ni))
    if pts:
        C._GIDS = _NK; xx, yy, cc, aa = zip(*pts); acc2 = C.halo(C.stars_acc((H, W), xx, yy, [2] * len(xx), np.array(cc), aa, sc=K), K)
        im2 = np.asarray(img.convert('RGB'), float) + acc2; img = Image.fromarray(np.clip(im2, 0, 255).astype(np.uint8)).convert('RGBA')
    for r in IL.RISE:      # まだ着いていない昇る字（灰白）
        v = (t - r['t0']) / r['dur']
        if v < 0 or v > 1.15: continue
        e = 1 - (1 - min(v, 1.0)) ** 2.2
        xs = r['x0'] + (r['st']['x'] - r['x0']) * e + r['sw'] * math.sin(r['wf'] * 6.28 * (t - r['t0'])); ys_ = r['y0'] + (r['st']['y'] - r['y0']) * e
        c_ = R.T @ IL.ray_of_screen(*IL.il1_xy(xs, ys_))
        if c_[2] <= 0.05: continue
        x_, y_ = W / 2 + IL.FOC * c_[0] / c_[2], H / 2 - IL.FOC * c_[1] / c_[2]
        a_ = 200 * ss(v / 0.15) * (1 - ss((v - 0.9) / 0.25))
        if a_ < 3: continue
        g = IL.gtile(r['ch'], r['s'] * K * (1 - 0.35 * e), (206, 210, 222), a_).rotate(r['rot'] * (1 - e) - roll, resample=Image.BICUBIC)
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(1.0 * K)), (int(x_ - g.width / 2), int(y_ - g.height / 2))); img.alpha_composite(g, (int(x_ - g.width / 2), int(y_ - g.height / 2)))
    return IL.her3(img, t, dk)

# ---------------------------------------------------------------- 金の立ち上り（249.41〜254.1）：無彩 → 淡い金 → 白
rr = random.Random(2541)
def cp(t): x = min(1.0, max(0.0, (t - CR[0]) / (CR[1] - CR[0]))); return x * x
SILVER, PGOLD, WWHITE = np.array((206, 210, 218.0)), np.array((250, 220, 152.0)), np.array((255, 242, 218.0))
def foil_col(t0):
    q = (t0 - CR[0]) / (CR[1] - CR[0])
    c = SILVER + (PGOLD - SILVER) * ss((q - 0.18) / 0.37)
    c = c + (WWHITE - c) * ss((q - 0.62) / 0.28)
    return tuple(int(v) for v in np.clip(c + np.array([rr.uniform(-5, 5)] * 3), 0, 255))
SRC = []
for gy in range(5):
    for gx in range(7):
        txt = rr.choice(IL.PHR4)[:rr.randint(3, 5)]; sz = rr.uniform(7.5, 10.5) * K
        x0 = (gx + rr.uniform(0.1, 0.55)) / 7 * W; y0 = (gy + rr.uniform(0.2, 0.8)) / 5 * H
        chars = [dict(ch=c, x=x0 + j * sz * 1.1, y=y0 + rr.uniform(-1, 1) * K - j * 0.6 * K, s=sz * rr.uniform(0.92, 1.08), rot=rr.uniform(-9, 9), tp=1e9) for j, c in enumerate(txt)]
        SRC.append(dict(t0=CR[0] + 0.15 + 1.1 * rr.random(), chars=chars))
FOIL = []
for F in range(int(CR[0] * FPS), 6098):
    t = F / FPS; p = cp(t); lam = IL.KR * p / FPS; n = int(lam) + (1 if rr.random() < lam - int(lam) else 0)
    for _ in range(n):
        t0 = t + rr.random() / FPS; late = t0 > 253.0; dur = (rr.uniform(1.1, 1.9) if not late else rr.uniform(0.9, 1.3)) * (1.6 - 0.6 * p)
        dep = rr.uniform(0.85, 1.7); sz = 11.5 / dep * rr.uniform(1.0, 1.25) * K
        if rr.random() < 0.05: sz *= 1.6; dep = 0.6
        pk = (0.75 if late else 0.6) * (0.55 + 0.45 * p)
        if rr.random() < 0.7:
            sg = rr.choice(SRC)
            if t0 < sg['t0'] + 0.3: sg = min(SRC, key=lambda q: q['t0'])
            c_ = rr.choice(sg['chars']); c_['tp'] = min(c_['tp'], t0); ch = c_['ch']; x0, y0 = c_['x'], c_['y']
            v1 = -0.15 * H if (late or rr.random() < 0.4) else y0 - rr.uniform(0.35, 0.9) * H
        else:
            ch = IL.pchar2(); x0 = rr.uniform(-0.02, 1.02) * W; y0 = H * rr.uniform(1.04, 1.14); v1 = H * rr.uniform(-0.2, 0.0) if (late or rr.random() < 0.75) else H * rr.uniform(0.15, 0.45)
        x1 = x0 + rr.uniform(-0.006, 0.006) * W; r_ = rr.uniform(-4, 4)
        FOIL.append(dict(t0=t0, t1=t0 + dur, ch=ch, x0=x0, y0=y0, x1=x1, y1=v1, s=sz, dep=dep, col=foil_col(t0), pk=pk, rot0=r_, rot1=r_))
def rise16(t):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    oy = -6 * K * ss((t - CR[0]) / 4.1)
    sl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for sg in SRC:
        fa = ss((t - sg['t0']) / 0.7)
        if fa <= 0: continue
        for c in sg['chars']:
            if t >= c['tp'] + 0.15: col, a = (96, 98, 104), 0.30
            elif t >= c['tp']: col, a = (150, 150, 152), 0.42
            else: col, a = (124, 124, 128), 0.34
            g = IL.with_a(IL.tile2(c['ch'], c['s'], col), a * fa).rotate(c['rot'], resample=Image.BICUBIC)
            sl.alpha_composite(g, (int(c['x'] - g.width / 2), int(c['y'] + oy - g.height / 2)))
    img.alpha_composite(sl)
    fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for f in FOIL:
        if not (f['t0'] <= t < f['t1']): continue
        q = (t - f['t0']) / (f['t1'] - f['t0']); e = 0.35 * q + 0.65 * q * q
        x = f['x0'] + (f['x1'] - f['x0']) * e; y = f['y0'] + (f['y1'] - f['y0']) * e + oy
        a = f['pk'] * ss((t - f['t0']) / 0.15) * (1 - 0.2 * q) * (1 - ss((t - (f['t1'] - 0.2)) / 0.2))
        if a < 0.01: continue
        g = IL.tile2(f['ch'], f['s'], f['col']); sc = 1 + 0.15 * q
        g = g.resize((max(2, int(g.width * sc)), max(2, int(g.height * sc))), Image.BICUBIC)
        g = IL.with_a(g, a).rotate(f['rot0'], resample=Image.BICUBIC)
        (fr if f['dep'] < 0.7 else fl).alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    glow = fl.filter(ImageFilter.GaussianBlur(2.2 * K))
    img.alpha_composite(glow); img.alpha_composite(glow); img.alpha_composite(fl)
    if fr.getbbox(): img.alpha_composite(fr.filter(ImageFilter.GaussianBlur(1.3 * K))); img.alpha_composite(fr.filter(ImageFilter.GaussianBlur(0.6 * K)))
    # 光が満ちる：字のまわりから（g0）、地は下から淡い金 → 白（w）。毎コマ単調に増える
    w = ss((t - WH0) / (254.0 - WH0)) ** WHP
    g0 = ss((t - (WH0 - 0.6)) / (254.0 - WH0 + 0.4)) ** 1.5
    if g0 > 0:
        fa = np.asarray(fl, float); fpm = fa[..., :3] * fa[..., 3:4] / 255.0
        fim = Image.fromarray(fpm.clip(0, 255).astype(np.uint8))
        b1 = np.asarray(fim.filter(ImageFilter.MaxFilter(kodd(3))).filter(ImageFilter.GaussianBlur(0.7 * K)), float)
        b2 = np.asarray(fim.filter(ImageFilter.GaussianBlur(1.6 * K)), float)
        a_ = np.asarray(img.convert('RGB'), float) + (b1 * 1.1 + b2 * 0.9) * g0
        yn = (np.arange(H)[:, None] / H)
        Lm = np.clip((w * 2.0 - (1 - yn) * 1.0) / 0.8, 0, 1); Lm = Lm * Lm * (3 - 2 * Lm)
        gc = np.array((255, 214, 140), float) + (np.array((255, 249, 238), float) - np.array((255, 214, 140), float)) * (w ** 1.5)
        gr = (Lm[..., None] * gc[None, None] * (0.35 + 0.65 * w)) * np.ones((1, W, 1))
        a_ = 255 - (255 - a_.clip(0, 255)) * (255 - gr) / 255
        a_ = a_ + (np.array((255, 249, 238)) - a_) * (w ** 3)
        img = Image.fromarray(a_.clip(0, 255).astype(np.uint8)).convert('RGBA')
    return img
WH0 = float(os.environ.get('IL16_WH0', '250.2')); WHP = float(os.environ.get('IL16_WHP', '0.7'))

def frame(F):
    init(); t = F / FPS
    if t < T_X0: return il1_16(t)
    if t < T_X1: return Image.blend(il1_16(t), sky3d16(t), ss((t - T_X0) / (T_X1 - T_X0)))
    if t < CR[0]: return sky3d16(t)
    return rise16(t)

OUT = None
def _w(F):
    frame(F).convert('RGB').save(f'{OUT}/F_{F}.png'); return F
def _pinit(out):
    global OUT
    OUT = out; init()
if __name__ == '__main__':
    sys.exit('[r1080] tools/r1080/il2_gs_r.py から使う')
    out = sys.argv[1]; F0, F1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (5465, 6097)
    assert not os.path.exists(out) or os.environ.get('IL16_ADD'), out
    os.makedirs(out, exist_ok=True)
    if os.environ.get('IL16_LIST'): Fs = [int(x) for x in os.environ['IL16_LIST'].split(',')]
    else: Fs = list(range(F0, F1 + 1))
    import multiprocessing as mp
    init()
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=_pinit, initargs=(out,)) as pool:
        n = sum(1 for _ in pool.imap(_w, Fs, chunksize=2))
    print('LOG frames', n, flush=True)
