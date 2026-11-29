"""[2S 星座 v5 11-27] 設計の見本：v4（描ききった星座を手で置く）を小さく（幅 0.78 倍）、字を正面向きの平らな字から「空に浮かぶ小さな札」に。v4 は変えない。
作者 11-27（v4 を見て）「そも星座が少し大きいのとこれも文字が真正面向いてない？？」
  - 札とふわふわは間奏2 の案 B（tools/r1080/il2_stars_v3.py、作者「動画の右が素敵」）と同じ考え：字ごとに空での向き（見る向きから θ 傾ける・傾ける向き ψ・札の中の回り ρ）を持ち、
    縮み（傾ける向きに cos θ）と回りで画へ写す。ふわふわは 0 を中心にゆっくり：位置 ±4 px（1080）・周期 5〜9 秒、θ ±8°（7〜12 秒）、ρ ±4°（6〜10 秒）、ψ ±12°（9〜14 秒）、字ごとに位相。
    星座の字は読めるように傾きは控えめ（cos θ 0.72〜0.95＝16〜44°、ρ ±14°、真横に近い札は作らない）。間奏2 の 2D の札は天球の透視から作るが、2S は画の上の札で同じ見えを作る（遠い札の写り＝傾ける向きへの縮み＋回り）。
  - 星は字を運ぶ光の点：字と一緒にふわふわし、線は星について動く。
  - 明るさは傾きで少し落とす（0.6＋0.4 cos θ、間奏2 と同じ）。"""
import math, os, sys, zlib
ROOT = os.environ['LM_ROOT']
sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import numpy as np
import s2_constellation_v4 as V4
FIGS = V4.FIGS; VOICE = V4.VOICE
SHRINK = float(os.environ.get('S2C5_SHRINK', '0.78'))
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
# 札の傾きと揺れ・字の大きさと太さ（v5 の 1 回目：C0 0.72〜0.95・RHO 14・AMP 1・GK 0.92・BOLD 0。レビュー「まだ正面向き・字が小さい」で 2 回目：C0 0.50〜0.82・RHO 24・AMP 1.8・GK 1.2・BOLD 3・位置 ±4 px。直した後のレビュー「まだ正面・動きが見えない・覚が潰れる」で 3 回目の既定に：傾き 39〜63°・回り ±30°・揺れ 2.5 倍・位置 ±9 px・太さ 2・にじみ 0.6）
C0 = tuple(float(v) for v in os.environ.get('S2C5_C0', '0.45,0.78').split(',')); RHO = float(os.environ.get('S2C5_RHO', '30'))
AMP = float(os.environ.get('S2C5_AMP', '2.5')); GK = float(os.environ.get('S2C5_GK', '1.2')); BOLD = int(os.environ.get('S2C5_BOLD', '2')); BOB = float(os.environ.get('S2C5_BOB', '9'))
FIGS['hook8'] = dict(name='鉤（8、閉じない）', pts=[(0.0, 0.55), (0.12, 0.20), (0.30, 0.05), (0.48, 0.20), (0.58, 0.50), (0.74, 0.74), (0.90, 0.64), (1.0, 0.30)], ex=[])

def params(key):
    r = np.random.default_rng(zlib.crc32(repr(('s2c5', key)).encode()))
    return dict(c0=r.uniform(C0[0], C0[1]), psi=r.uniform(0, 2 * math.pi), rho=math.radians(r.uniform(-RHO, RHO)),
                pb=r.uniform(5, 9, 2), fb=r.uniform(0, 6.3, 2), pt=r.uniform(7, 12), ft=r.uniform(0, 6.3), pr=r.uniform(6, 10), fr=r.uniform(0, 6.3),
                pp=r.uniform(9, 14), fp=r.uniform(0, 6.3))

def card(key, t, k):
    """(A 2×2：字の px → 画の px、ずれ dx,dy、明るさの掛け)。k＝W/1920"""
    p = params(key)
    th = max(0.0, min(math.radians(62), math.acos(p['c0']) + math.radians(8 * AMP) * math.sin(2 * math.pi * t / p['pt'] + p['ft'])))
    psi = p['psi'] + math.radians(12 * AMP) * math.sin(2 * math.pi * t / p['pp'] + p['fp'])
    rho = p['rho'] + math.radians(4 * AMP) * math.sin(2 * math.pi * t / p['pr'] + p['fr'])
    u = np.array([math.cos(psi), math.sin(psi)]); v = np.array([-u[1], u[0]])
    S = math.cos(th) * np.outer(u, u) + np.outer(v, v)      # 傾ける向きへ縮む
    R = np.array([[math.cos(rho), -math.sin(rho)], [math.sin(rho), math.cos(rho)]])
    off = BOB * k * np.array([math.sin(2 * math.pi * t / p['pb'][0] + p['fb'][0]), math.sin(2 * math.pi * t / p['pb'][1] + p['fb'][1])])
    return R @ S, off, 0.6 + 0.4 * math.cos(th)

_HM = {}
def hmask(ch, px, SS=4):
    from PIL import Image, ImageDraw, ImageFont
    kk = (ch, round(px * 4) / 4)
    if kk not in _HM:
        f = ImageFont.truetype(FONT, max(4, int(round(px * SS)))); n = int(px * SS * 2) + 8; im = Image.new('L', (n, n), 0)
        ImageDraw.Draw(im).text((n // 2, n // 2), ch, fill=255, font=f, anchor='mm', stroke_width=BOLD, stroke_fill=255); bb = im.getbbox(); _HM[kk] = im.crop(bb) if bb else im
    return _HM[kk]

def put_card(acc, ch, px, A, X, Y, val, SS=4):
    """il2_stars_v3.put_card と同じ写し方（字の像を A で画へ）"""
    from PIL import Image
    m = hmask(ch, px, SS); w, h = m.size
    cs = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [-w / 2, h / 2], [w / 2, h / 2]]) / SS
    q = cs @ A.T; x0 = math.floor(X + q[:, 0].min()) - 1; y0 = math.floor(Y + q[:, 1].min()) - 1
    ow = math.ceil(X + q[:, 0].max()) + 2 - x0; oh = math.ceil(Y + q[:, 1].max()) + 2 - y0
    Ai = np.linalg.inv(A); cx, cy = (X - x0) * SS, (Y - y0) * SS
    a, b, c, d_ = Ai[0, 0], Ai[0, 1], Ai[1, 0], Ai[1, 1]
    o = m.transform((ow * SS, oh * SS), Image.AFFINE, (a, b, w / 2 - a * cx - b * cy, c, d_, h / 2 - c * cx - d_ * cy), resample=Image.BILINEAR).reduce(SS)
    g = np.asarray(o, float) / 255.0
    H, W = acc.shape[:2]; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + ow), min(H, y0 + oh)
    if xa >= xb or ya >= yb: return
    acc[ya:yb, xa:xb] += g[ya - y0:yb - y0, xa - x0:xb - x0, None] * np.asarray(val, float)[None, None]

def draw_places(img, places, t, a=0.85):
    """描ききった星座（v4 の置き方を中心で SHRINK 倍）を、字は札・ふわふわで。places の座標は 1920×1080"""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = img.size; k = W / 1920.0
    st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    ln = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(ln)
    acc = np.zeros((H, W, 3))
    for ci, (text, src, fig, cx, cy, wpx, rot, flip, *rest) in enumerate(places):
        gpx = (rest[0] if rest else 36) * k * GK; col = VOICE[ci % 3]
        pts = V4.figure_points(fig, cx * k, cy * k, wpx * k * SHRINK, rot, flip)
        mags = [1.0, 0.8, 0.92, 0.7, 0.95, 0.75, 0.88, 0.8, 0.9][:len(pts)]
        moved = []
        for i, ((x, y), ch) in enumerate(zip(pts, text)):
            A, off, bk = card((text, i), t, k); x, y = x + off[0], y + off[1]; moved.append((x, y))
            m = mags[i]; cc = np.array(col, float) * 0.65 + np.array((236, 246, 255), float) * 0.35
            put_card(acc, ch, gpx, A, x + gpx * 0.6, y + gpx * 0.6, cc * 1.4 * min(1.0, 0.35 + 0.8 * a) * (0.8 + 0.2 * m) * bk)
            r_ = (2.2 + 2.2 * m) * k
            sd.ellipse([x - r_ * 3.2, y - r_ * 3.2, x + r_ * 3.2, y + r_ * 3.2], fill=col + (int(60 * a),))
            sd.ellipse([x - r_, y - r_, x + r_, y + r_], fill=(244, 250, 255, 255))
            L_ = (8 + 13 * m) * k
            sd.line([(x - L_, y), (x + L_, y)], fill=col + (int(150 * a),), width=max(1, int(round(2 * k)))); sd.line([(x, y - L_), (x, y + L_)], fill=col + (int(150 * a),), width=max(1, int(round(2 * k))))
        edges = list(zip(range(len(pts) - 1), range(1, len(pts)))) + FIGS[fig]['ex']
        for i, j in edges: ld.line([moved[i], moved[j]], fill=col + (int(165 * a),), width=max(1, int(round(2 * k))))
    img.alpha_composite(ln.filter(ImageFilter.GaussianBlur(1.2 * k))); img.alpha_composite(ln)
    gl = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)); glow = np.asarray(gl.filter(ImageFilter.GaussianBlur(3.0 * k)), float)
    tot = np.clip(acc + glow * 0.6, 0, 255); al = np.clip(tot.max(-1) * 1.5, 0, 255)
    img.alpha_composite(Image.fromarray(np.dstack([tot, al]).astype(np.uint8), 'RGBA'))
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(2.5 * k))); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.8 * k)))
