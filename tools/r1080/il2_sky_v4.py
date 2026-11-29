"""[r1080 11-27] 間奏2 の空 v4：作者が選んだ空 B（tools/r1080/il2_stars_v3.py IL2V3_MODE=b、p2 の足し星＋点の星）に、2S 言葉の星座 v7 の「空の地図」を重ねて描く入口。元は変えない。
作者 11-27：B「動画の右が素敵」。2S 星座 v7（作者 OK）：空は 1 つ、星座は世界に固定・剛体、字は歪めない（字の中の回りと大きさだけ）、灯ると琥珀、灯らない星座も灰で見える。
共有の地図：tools/r1080/sky_map_2s_il2.json（2S の担当が書き出し。vec は 2S の世界＝s2sky_gc の R の後、写しは sabi2_v8_sky.project と同じ、カット 7 は EXTRA_DY も）。
作り：
  0. 字の星（B の札）は歪めない：遠近の縮み・傾きをやめ、字の中の回り（字ごと ±25°、ゆっくり ±5°）・大きさ（±8%）・ふわふわの位置（±0.004 rad）だけ。カメラのロールで世界と一緒に回る。
     IL2V4_FLAT=0 で B のまま（札）。
  1. 2S から：S2.ROWS の端の字から生まれた色の星（kind 'g'）は 2S v7 では出ないので受け継がない（帯の 'b' だけ）。2S の最後のコマの空（IL-1 の下の地）は
     端の字の代わりに地図の灯らない星座（2S の画に入る物）を描く（2S v7 の draw_field と同じ）。これは IL-1 で今の 2S の空と同じく下へ流れて出ていく。
  2. 回転 1 つ（R_MAP）：2S の 227.71 の見え（rec.cam＋EXTRA_DY）の画の点と、IL-1 の頭の見え（s2_to_pic → 絵の座標 → 天球の向き）が同じ点を指すよう、
     2S の画の中の格子で最小二乗（Kabsch）。地図の星座のうち 2S の 227.71 の画に入らない物は、この回転で間奏2 の天球に置く（IL-1 でも同じ向き）。
     IL-1 の頭の見えは 2S の画を平らに伸ばした物（回転ではない）なので、回転の当てはめの残り（ずれ）は 2S の画の端で数 % ある。画に入る星座はこのため回転でなく 1 の描き方。
  3. 受け継ぐ星座（剥がれた 12 星：ららららら・ららららららら）：5465 で地図の handover の位置・速さ（1080 で vy＝−90 px/秒）から、琥珀の点のまま昇り続け、
     夜空の高い所で同じ形（剛体、大きさは 2S の画と同じくらいに見える倍率）に組み直る。着くのは折れ線の順（231.4〜）。着くと字が琥珀で灯り直り、前の星との線が走る。
  4. 回り込みの空（2S で見なかった方位）：同じ作りの星座を足す（MAP_IL2。言の葉は 2S の地図に無い句、置き場はカメラが見る順と言の葉の中身で）。灯らない（灰）。
     2S の世界の向きにも直して書き出す（共有の地図に足せるよう）：python3 tools/r1080/il2_sky_v4.py export OUT.json
  消え方：247.06 から天球の星と同じ（外→中へ 0.9 秒ずらし、暗く 1.18 秒）。後ろ頭の後ろ。
usage: il2_gs_r.py と同じ（IL2R_W／IL2R_H／IL2_BACK／NPROC／IL2R_LIST、引数 OUT N0 N1）。IL2V4_CONST=0 で星座を描かない（B の平らな字だけ）。"""
import os, sys, math, json, runpy, zlib
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/r1080')
os.environ.setdefault('IL2V3_MODE', 'b')
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import il2_stars_v3 as S3
import il2_stars_more_v1 as M

FLAT = os.environ.get('IL2V4_FLAT', '1') == '1'
CONST_ON = os.environ.get('IL2V4_CONST', '1') == '1'
ROWS_F = os.environ.get('IL2V4_ROWSF', '1') == '1'      # 0：2S の端の字の色の星も受け継ぐ（B と平らな字だけを比べる時）
FIT_TOP = float(os.environ.get('IL2V4_FITTOP', '0.35'))
SKYMAP = json.load(open(ROOT + '/tools/r1080/sky_map_2s_il2.json'))
GL = SKYMAP['glyph']; UNLIT = tuple(GL['unlit_rgb']); LITC = tuple(GL['lit_rgb']); GLOW = tuple(GL['glow_rgb']); STARC = tuple(GL['star_rgb'])
T_J = SKYMAP['handover']['t']; T_X0 = 234.8
def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- 0. 平らな字（字の中の回りと大きさだけ）
def card_flat(key, x, y, t):
    IL = S3.M_IL[0]; R, ray, zk = S3.cam_ctx(); d = ray(x, y)
    up = np.array([0.0, 1.0, 0.0]); b1 = np.cross(up, d); b1 /= max(1e-6, np.linalg.norm(b1)); b2 = np.cross(d, b1)
    p = S3.params(key); k = ss((t - T_J) / 1.5)
    rho = (p['rho'] + math.radians(5) * math.sin(2 * math.pi * t / p['pr'] + p['fr'])) * k
    c_, s_ = math.cos(rho), math.sin(rho); g1 = c_ * b1 + s_ * b2; g2 = -s_ * b1 + c_ * b2
    Jx = S3.jac(R, d, g1, IL.FOC); Jy = -S3.jac(R, d, g2, IL.FOC)
    # 画の上の向きだけ取り出して回りと大きさにする（遠近の縮み・斜めの歪みは捨てる）
    ang = math.atan2(Jx[1], Jx[0]); sc = 0.92 + 0.16 * p['u'] * 0 + 0.16 * ((p['fp'] / 6.3) % 1)
    A = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]) * sc
    bo = S3.BOB * k * (math.sin(2 * math.pi * t / p['pb'][0] + p['fb'][0]) * b1 + math.sin(2 * math.pi * t / p['pb'][1] + p['fb'][1]) * b2)
    off = S3.jac(R, d, bo, IL.FOC) * zk
    return A, off, 1.0
S3.GLYPH_FRAC[1] = float(os.environ.get('IL2V4_G1', '0.20'))      # 作者 11-27「減らす（20%）」：小さい段 1 の星のうち平らな字にする割合 30%→20%（残りは点の星）
if FLAT: S3.card = card_flat; S3.GL_K = float(os.environ.get('IL2V4_GLK', '1.0'))      # 札の縮みで減った光を戻す 1.25 は平らな字には要らない（B の字の明るさのまま）

# ---------------------------------------------------------------- 地図・回転・受け継ぐ星座
X = {}
def proj2s(D, V, rec):
    """2S の画（D.W×D.H、960）への写し（画の外も）。sabi2_v15_sky.project と同じ式で、範囲で切らない"""
    f = np.array(rec['cam']['fwd'], float); f /= np.linalg.norm(f); up = np.array((0, 0, 1.0))
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); fp = rec['cam']['lens'] / 36.0 * D.W
    V = np.asarray(V, float).reshape(-1, 3); z = V @ f
    x = D.W / 2 + fp * (V @ r) / np.maximum(z, 1e-3); y = D.H / 2 - fp * (V @ u) / np.maximum(z, 1e-3) + float(getattr(D.SK, 'EXTRA_DY', 0.0))
    return x, y, z > 0.2
def unproj2s(D, X_, Y_, rec):
    f = np.array(rec['cam']['fwd'], float); f /= np.linalg.norm(f); up = np.array((0, 0, 1.0))
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); fp = rec['cam']['lens'] / 36.0 * D.W
    v = f[None] + ((X_ - D.W / 2) / fp)[:, None] * r[None] - ((Y_ - float(getattr(D.SK, 'EXTRA_DY', 0.0)) - D.H / 2) / fp)[:, None] * u[None]
    return v / np.linalg.norm(v, axis=1, keepdims=True)

def build(V):
    """init の後：回転 R_MAP、星座ごとの描き方、受け継ぐ 12 星の道"""
    IL = V.IL; D = V.D; S2 = V.S2
    rec = D.S.rec(T_J); X['rec'] = rec
    gx, gy = np.meshgrid(np.linspace(0, D.W, 13), np.linspace(0, D.H * FIT_TOP, 6)); gx = gx.ravel(); gy = gy.ravel()      # 当てはめは 2S の画の上の方（夜空へ続く所）で
    vs = unproj2s(D, gx, gy, rec)
    ds = np.array([pic_to_dir(IL, *s2_to_pic(S2, x, y)) for x, y in zip(gx, gy)])
    Mx = ds.T @ vs; U, _, Vt = np.linalg.svd(Mx); R = U @ Vt      # 2S の世界は右手系（東・北・上）、間奏2 の天球は左手系（右・上・前）なので、直交の写し（det −1）を許す＝座標の向きの違いを含めて 1 つの回転
    res = np.degrees(np.arccos(np.clip(np.sum((vs @ R.T) * ds, 1), -1, 1)))
    X['R'] = R; X['res'] = (float(res.mean()), float(res.max()))
    print('LOG il2v4 R_MAP residual deg mean/max', round(res.mean(), 2), round(res.max(), 2), flush=True)
    C = SKYMAP['constellations']; X['consts'] = []
    for c in C:
        V_ = np.array([s['vec'] for s in c['stars']]); x, y, ok = proj2s(D, V_, rec)
        inside = bool(np.any(ok & (x > -20) & (x < D.W + 20) & (y > -20) & (y < D.H + 20)))
        peel = c['lit_cut'] == 7
        X['consts'].append(dict(c=c, V=V_, inside=inside, peel=peel, Drot=V_ @ R.T,
                                Dwarp=np.array([pic_to_dir(IL, *s2_to_pic(S2, a, b)) for a, b in zip(x, y)]) if inside else None))
    # 受け継ぐ 12 星
    hs = SKYMAP['handover']['stars_1080']; yc, z = S2.view_at(227.7)
    groups = {}
    for h in hs: groups.setdefault(h['const'], []).append(h)
    TGT_C = {5: (0.60, 0.12, 2.4), 4: (0.30, 0.20, 2.4)}      # 組み直る所（234.8 の画の絵の座標）と大きさの倍率（角の大きさに）
    X['inh'] = []
    for gi, (ci, hl) in enumerate(sorted(groups.items(), key=lambda q: q[1][0]['peel_t'])):
        cc = X['consts'][ci]; Vr = cc['Drot']; cen = Vr.mean(0); cen /= np.linalg.norm(cen)
        tx, ty, scl = TGT_C.get(ci, (0.5, 0.3, 1.9)); tc = pic_to_dir(IL, tx, ty)
        Rr = rot_between(cen, tc); Vt_ = (Vr @ Rr.T)
        Vt_ = tc[None] + (Vt_ - tc[None]) * scl; Vt_ /= np.linalg.norm(Vt_, axis=1, keepdims=True)
        for h in hl:
            si = h['star']; P0 = np.array(s2_to_pic(S2, h['x'] / 2, h['y'] / 2)); V0 = np.array([0.0, h['vy'] / 2 / 2 / (270 * z)])
            T = np.array(dir_to_pic(IL, Vt_[si])); ta = 231.4 + 0.9 * gi + 0.22 * si
            X['inh'].append(dict(ci=ci, si=si, ch=h['ch'], P0=P0, V0=V0, T=T, ta=ta, d=Vt_[si], st=cc['c']['stars'][si]))
    X['inh_by'] = {}
    for q in X['inh']: X['inh_by'].setdefault(q['ci'], []).append(q)
    # 回り込みの空の星座
    X['il2'] = [dict(c=e, Drot=e['D']) for e in build_il2(IL)]
    print('LOG il2v4 consts inside2S', sum(c['inside'] for c in X['consts']), 'rot', sum((not c['inside']) and not c['peel'] for c in X['consts']), 'inherit', len(X['inh']), 'il2 new', len(X['il2']), flush=True)

def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b); s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3)
    vx = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); return np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)
def s2_to_pic(S2, X_, Y_): return S2.s2_to_pic(X_, Y_)
def pic_to_dir(IL, xs, ys): return IL.ray_of_screen(*IL.il1_xy(xs, ys))
def dir_to_pic(IL, d):
    c = IL.R0.T @ d; return (IL.W / 2 + IL.FOC * c[0] / c[2]) / IL.W, (IL.H / 2 - IL.FOC * c[1] / c[2]) / IL.H

# ---- 4. 回り込みの空の星座（言の葉は 2S の地図に無い単独で意味の通る句。置き場：見る時刻・画の点・幅°・回し°）
#   カメラは 236〜247 に右→左へ流れる（画の右上から入り左下へ）。見る順に言の葉の中身を並べる。
#   受け継ぐ星座（ららららららら）から 16°、らららららから 13°、互いに 13° 以上離す（ららららら・らららららららら・ららららららを動かした）。
IL2_NEW = [
    # (言の葉, 出典, 置く時刻, 画の x/W, y/H, 幅°, 回し°)
    ('ららららら', 'この曲 2A', 238.0, 0.92, 0.16, 7.5, -6),            # 間奏はらららららの星空（作者 11-24）。頭の右上
    ('らららら', '曲B', 236.5, 0.10, 0.55, 5.5, 8),                 # 左の低い所、遠い
    ('らららららららら', '曲I', 240.5, 0.32, 0.08, 9.0, 4),    # 真上を渡る
    ('ららららららら', '曲F', 242.0, 0.86, 0.42, 8.0, 10),            # 右から入ってきて流れていく所
    ('らららららららら', '曲E', 243.5, 0.70, 0.12, 9.0, -8),
    ('らららららら', '曲A', 241.0, 0.62, 0.62, 7.0, 14),          # 天の川の帯のそば（帯に沿う向き）
    ('らららららら', '曲F', 244.5, 0.46, 0.06, 7.0, -4),
    ('らららららららら', '曲G', 245.5, 0.78, 0.30, 8.5, 6),
    ('らららららら', 'この曲 2A', 246.6, 0.50, 0.24, 7.5, -10),           # 回り込みの終わり、褪せる直前の見上げる先（247.06 から褪せる）
]
def build_il2(IL):
    import s2_constellation_v7 as C7
    out = []
    for text, src, t0, fx, fy, size, rot in IL2_NEW:
        R, _ = IL.cam(t0); c = np.array([(fx * IL.W - IL.W / 2) / IL.FOC, -(fy * IL.H - IL.H / 2) / IL.FOC, 1.0]); c /= np.linalg.norm(c); cen = R @ c
        # 星座の平面：画の右（R の x）と上（R の y）を天球の接平面へ
        e1 = R @ np.array([1.0, 0, 0]); e1 -= (e1 @ cen) * cen; e1 /= np.linalg.norm(e1); e2 = np.cross(cen, e1)
        P = C7.fig_points(text); th = math.radians(rot); s = math.radians(size)
        Q = P @ np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]).T * s
        V_ = cen[None] + Q[:, :1] * e1[None] - Q[:, 1:2] * e2[None]; V_ /= np.linalg.norm(V_, axis=1, keepdims=True)
        r = np.random.default_rng(zlib.crc32(('il2v4g', text).__repr__().encode()))
        stars = [dict(glyph=ch, glyph_rot_deg=float(r.uniform(-12, 12)), glyph_scale=float(r.uniform(0.92, 1.08)), mag=float(1.0 if i == 0 else r.uniform(0.55, 1.0))) for i, ch in enumerate(text)]
        out.append(dict(phrase=text, source=src, D=V_, stars=stars, size_deg=size))
    return out

# ---------------------------------------------------------------- 描き（2S v7 の見え：灰の明朝の字・小さな星の点・淡い線、灯ると琥珀）
SS = int(os.environ.get('IL2V4_SS', '3'))      # 星座を描く倍率（部分画素の置き。整数の画素に丸めると動く時に 1 画素ずつ跳ねてちらつく：il2sky_v4 の flicker_check で出た）
def draw_consts(img, figs, K):
    """figs：[(pts[(x,y) or None], stars(dict), lit[i] 0〜1, alpha[i] 0〜1, gpx)]。img は RGBA。
    星座ごとに、その周りだけを SS 倍で描いて縮めて重ねる（字・線・星の点が部分画素で動く）"""
    for f in figs: draw_one(img, f, K)
def draw_one(img, fig, K):
    import sb_v7_panels as P7
    pts, stars, lit, al, gpx0 = fig
    W, H = img.size; k = K * SS
    q = [p for p, a in zip(pts, al) if p is not None and a > 0.01]
    if not q: return
    mg = gpx0 * 1.4 + 16 * K
    x0 = int(math.floor(min(p[0] for p in q) - mg)); y0 = int(math.floor(min(p[1] for p in q) - mg))
    x1 = int(math.ceil(max(p[0] for p in q) + mg + gpx0)); y1 = int(math.ceil(max(p[1] for p in q) + mg + gpx0))
    if x1 < 0 or y1 < 0 or x0 > W or y0 > H: return
    bw, bh = (x1 - x0) * SS, (y1 - y0) * SS
    if bw <= 0 or bh <= 0 or bw * bh > 4.5e7: return
    def L(p): return ((p[0] - x0) * SS, (p[1] - y0) * SS)
    grey = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); lay = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    st = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); sd = ImageDraw.Draw(st); ln = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); ld = ImageDraw.Draw(ln)
    for i in range(len(pts) - 1):
        p, q_ = pts[i], pts[i + 1]
        if p is None or q_ is None: continue
        a = min(al[i], al[i + 1]); l_ = min(lit[i], lit[i + 1])
        col = (150, 162, 196, int(85 * a)) if l_ < 0.05 else GLOW + (int((42 + 90 * l_) * a),)
        if col[3] > 2: ld.line([L(p), L(q_)], fill=col, width=max(1, int(round(1.5 * k))))
    for i, (p, s) in enumerate(zip(pts, stars)):
        if p is None or al[i] <= 0.01: continue
        X_, Y_ = L(p); a = al[i]; L_ = lit[i]; mag = s.get('mag', 1.0)
        gpx = gpx0 * SS * s.get('glyph_scale', 1.0); gx, gy = X_ + gpx * 0.55, Y_ + gpx * 0.55
        if a * (1 - min(1.0, L_ * 1.4)) > 0.01:
            P7.paste_c(grey, P7.glyph_tile(s['glyph'], gpx, UNLIT + (int(235 * a * (1 - min(1.0, L_ * 1.4))),)).rotate(s.get('glyph_rot_deg', 0), resample=Image.BICUBIC), gx, gy)
        r0 = (1.1 + 0.9 * mag) * k
        sd.ellipse([X_ - r0, Y_ - r0, X_ + r0, Y_ + r0], fill=STARC + (int((200 + 55 * L_) * a),))
        if L_ > 0.02:
            P7.paste_c(lay, P7.glyph_tile(s['glyph'], gpx * (1 + 0.06 * L_), LITC + (int(255 * min(1.0, 0.35 + 0.8 * L_) * a),)).rotate(s.get('glyph_rot_deg', 0), resample=Image.BICUBIC), gx, gy)
            rg = (5 + 7 * L_ * mag) * k
            sd.ellipse([X_ - rg, Y_ - rg, X_ + rg, Y_ + rg], fill=GLOW + (int(55 * L_ * a),))
            sd.ellipse([X_ - r0 * 1.3, Y_ - r0 * 1.3, X_ + r0 * 1.3, Y_ + r0 * 1.3], fill=(255, 246, 228, int(255 * L_ * a)))
    out = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    out.alpha_composite(ln.filter(ImageFilter.GaussianBlur(0.8 * k))); out.alpha_composite(grey)
    gl = lay.filter(ImageFilter.GaussianBlur(2.0 * k)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
    out.alpha_composite(gl); out.alpha_composite(st.filter(ImageFilter.GaussianBlur(1.6 * k))); out.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.5 * k))); out.alpha_composite(lay)
    out = out.convert('RGBa').reduce(SS).convert('RGBA')      # 透けを掛けた色で縮める（縁が黒ずまない）
    # 画の外にはみ出す所を切って重ねる
    cx0, cy0 = max(0, -x0), max(0, -y0); cx1, cy1 = min(out.width, W - x0), min(out.height, H - y0)
    if cx1 <= cx0 or cy1 <= cy0: return
    img.alpha_composite(out.crop((cx0, cy0, cx1, cy1)), (x0 + cx0, y0 + cy0))

def field_2s(V, img, t):
    """2S の最後のコマの空の代わりの draw_field：地図の灯らない星座のうち 2S の画に入る物（剥がれた星座は除く）。2S v7 と同じ見え（1080 で字 31px）"""
    D = V.D; rec = D.S.rec(T_J); k = img.size[0] / 1920.0; figs = []
    for cc in X['consts']:
        if not cc['inside'] or cc['peel']: continue
        x, y, ok = proj2s(D, cc['V'], rec)
        pts = [(float(a), float(b)) if o else None for a, b, o in zip(x, y, ok)]
        figs.append((pts, cc['c']['stars'], [0.0] * len(pts), [1.0] * len(pts), GL['px_1080'] * k))
    draw_consts(img, figs, k)

def herm(q, t):
    if t >= q['ta']: return q['T']
    Dt = q['ta'] - T_J; s = max(0.0, (t - T_J) / Dt)
    h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s; h01 = -2 * s ** 3 + 3 * s ** 2
    return h00 * q['P0'] + h10 * Dt * q['V0'] + h01 * q['T']

def overlay_figs(V, t, mode):
    """mode 'il1'：IL-1 の画（view_at）、'sph'：天球のカメラ。返り値 figs"""
    IL = V.IL; W, H = IL.W, IL.H; K = W / 1920.0
    if mode == 'il1':
        yc, z = V.view_at(t)
        def scr_pic(xs, ys): return ((xs - 0.5) * W * z + W / 2, (ys - yc) * H * z + H / 2)
        def scr_dir(d): return scr_pic(*dir_to_pic(IL, d))
    else:
        R, _ = IL.cam(t)
        def scr_dir(d):
            c = R.T @ d
            if c[2] <= 0.05: return None
            return (W / 2 + IL.FOC * c[0] / c[2], H / 2 - IL.FOC * c[1] / c[2])
    dk = V.dk_f(t)
    def fade(p):
        if p is None or mode == 'il1': return 1.0
        rn = min(1.0, math.hypot(p[0] - W / 2, p[1] - H / 2) / math.hypot(W / 2, H / 2)); toff = V.T_F0 + 0.9 * (1 - rn)
        return (1 - min(1.0, max(0.0, (t - toff) / 0.45))) * dk ** 0.5
    def vis(p, m=60): return p is not None and -m * K * 2 < p[0] < W + m * K * 2 and -m * K * 2 < p[1] < H + m * K * 2
    figs = []; ap = ss((t - 228.6) / 2.5)      # 夜空と一緒に現れる（2S の画に入らなかった所）
    for cc in X['consts']:
        if cc['peel']: continue
        if cc['inside']:
            if mode == 'il1': continue      # IL-1 では 2S の最後のコマの空（下の地）に入っている
            ds = cc['Dwarp']
        else: ds = cc['Drot']
        pts = [scr_dir(d) for d in ds]
        if not any(vis(p) for p in pts): continue
        al = [fade(p) * (ap if not cc['inside'] else 1.0) for p in pts]
        figs.append((pts, cc['c']['stars'], [0.0] * len(pts), al, 24 * K))
    for cc in X['il2']:
        pts = [scr_dir(d) for d in cc['Drot']]
        if not any(vis(p) for p in pts): continue
        figs.append((pts, cc['c']['stars'], [0.0] * len(pts), [fade(p) * ap for p in pts], GL['px_1080'] * K))
    # 受け継ぐ星座
    for ci, qs in X['inh_by'].items():
        qs = sorted(qs, key=lambda q: q['si']); pts = []; lit = []; al = []; sts = []
        for q in qs:
            if mode == 'il1' and t < T_X0: p = scr_pic(*herm(q, t))
            else: p = scr_dir(q['d'])
            u = ss((t - q['ta']) / 0.4)
            pts.append(p); lit.append(0.6 + 0.35 * u); al.append(fade(p)); sts.append(dict(q['st'], glyph=q['ch']))
        # 着く前は字なし（2S で字は薄れた）：字の濃さは u で。点と線は着いた所から
        figs.append(('inh', pts, sts, lit, al, [ss((t - q['ta']) / 0.4) for q in qs]))
    return figs

def draw_overlay(V, img, t, mode):
    """受け継ぐ星座の昇る点は t（T_J からの経過）で大きさ・にじみが変わる"""
    figs = overlay_figs(V, t, mode); K = V.IL.W / 1920.0
    plain = [f for f in figs if f[0] != 'inh']
    draw_consts(img, plain, K)
    for _, pts, sts, lit, al, gu in [f for f in figs if f[0] == 'inh']:
        # 星の点（琥珀）は昇る間もずっと。字と線は着いてから
        n = len(pts)
        lines = [(pts[i], pts[i + 1]) for i in range(n - 1)]
        fig_full = (pts, sts, lit, [a * g for a, g in zip(al, gu)], GL['px_1080'] * K)
        draw_consts(img, [fig_full], K)
        for p, a, g in zip(pts, al, gu):      # 昇る琥珀の点（着くまで）。部分画素で
            if p is None or a * (1 - g) < 0.01: continue
            kj = ss((t - T_J) / 1.5); r0 = (2.6 + 1.4 * kj) * K * SS; rg = (6 + 8 * kj) * K * SS; m = int(rg / SS) + 4      # 5465 は 2S の最後のコマと同じ小さな点（r 約 2.6px／1080）、1.5 秒で琥珀のにじみへ
            x0, y0 = int(math.floor(p[0])) - m, int(math.floor(p[1])) - m; n = 2 * m * SS
            st = Image.new('RGBA', (n, n), (0, 0, 0, 0)); sd = ImageDraw.Draw(st); cx, cy = (p[0] - x0) * SS, (p[1] - y0) * SS
            sd.ellipse([cx - rg, cy - rg, cx + rg, cy + rg], fill=GLOW + (int((30 + 30 * kj) * a * (1 - g)),))
            sd.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=(255, 240, 210, int(255 * a * (1 - g))))
            o = Image.new('RGBA', (n, n), (0, 0, 0, 0)); o.alpha_composite(st.filter(ImageFilter.GaussianBlur((0.8 + 1.6 * kj) * K * SS))); o.alpha_composite(st); o = o.convert('RGBa').reduce(SS).convert('RGBA')
            W_, H_ = img.size; cx0, cy0 = max(0, -x0), max(0, -y0); cx1, cy1 = min(o.width, W_ - x0), min(o.height, H_ - y0)
            if cx1 > cx0 and cy1 > cy0: img.alpha_composite(o.crop((cx0, cy0, cx1, cy1)), (x0 + cx0, y0 + cy0))

# ---------------------------------------------------------------- 差し替え
def patch_v4(V18):
    S3.patch_both(V18)
    V = V18.V; IL = V.IL
    _i2 = V.S2._init
    def s2_init(*a, **kw):
        r = _i2(*a, **kw)
        V.S2.ROWS[:] = [q for q in V.S2.ROWS if q['kind'] == 'b']      # 2S v7 と同じ（端の字の色の星は出ない）
        if hasattr(V.S2.SK, 'GREL'): V.S2.SK.GREL.clear()
        return r
    if ROWS_F: V.S2._init = s2_init
    if not CONST_ON: return
    _bf = V.B.draw_field
    def draw_field(img, t, *a, **kw):
        if abs(t - T_J) < 0.05 and X: return field_2s(V, img, t)
        return _bf(img, t, *a, **kw)
    V.B.draw_field = draw_field
    _vi = V.init
    def v_init():
        if V._R: return
        # 回転・星座は 2S の状態（rec・EXTRA_DY）が要るので、init の中で sky2 を描く前に作る
        _sky = V.SK.sky
        def sky(*a, **kw):
            if not X: build(V)
            return _sky(*a, **kw)
        V.SK.sky = sky
        try: _vi()
        finally: V.SK.sky = _sky
        if not X: build(V)
        if not getattr(IL.her3, '_v4', False):      # il2_gs_r は読み込みの後で IL.her3 を宵闇の色の物に替えるので、ここで包む
            _her = IL.her3
            def her3(img, t, dk):
                draw_overlay(V, img, t, 'sph'); return _her(img, t, dk)
            her3._v4 = True; IL.her3 = her3
    V.init = v_init
    _il1 = V.il1_16
    def il1_16(t):
        img = _il1(t); draw_overlay(V, img, t, 'il1'); return img
    V.il1_16 = il1_16
    print('LOG il2v4 patched flat', FLAT, 'const', CONST_ON, flush=True)
M.patch = patch_v4

if __name__ == '__main__':
    sys.argv = [ROOT + '/tools/r1080/il2_gs_r_s2gc.py'] + sys.argv[1:]
    runpy.run_path(sys.argv[0], run_name='__main__')
