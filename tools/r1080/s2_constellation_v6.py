"""[2S 星座 v6 11-27] 設計の見本：v5 の札の字を、向きは固定（揺らさない・形を変えない）にし、星座全体が 1 つの形のまま小さくゆっくり揺れる。v5 は変えない。
作者 11-27（v5 を見て）「動かしすぎ、少し揺れるのはともかくぐにゃぐにゃさせないで。サイズと場所はなんかもう少し考えてほしい、イマイチの場所にある」
  - 字の札の向き（傾き θ・傾ける向き ψ・札の中の回り ρ）は字ごとに決めて、ずっと同じ（v5 の向きの揺れ・形の変わりをやめる）。傾きは v5 の 3 回目と同じ範囲（39〜63°、回り ±30°）。
  - 揺れは星座ごとに 1 つ：星・字・線がいっしょに ±SWAY px（1080、既定 2.5）、周期 8〜12 秒（星座ごとに位相）。星座は形を変えない。
  - 置き方は places（1920×1080 の座標・実際の幅、v4／v5 の 0.78 倍の掛けは無し）。"""
import math, os, sys, zlib
ROOT = os.environ['LM_ROOT']
sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import numpy as np
import s2_constellation_v5 as V5
FIGS = V5.FIGS; VOICE = V5.VOICE
SWAY = float(os.environ.get('S2C6_SWAY', '2.5'))

def card_fixed(key, k):
    p = V5.params(key)
    th = min(math.radians(62), math.acos(p['c0'])); psi = p['psi']; rho = p['rho']
    u = np.array([math.cos(psi), math.sin(psi)]); v = np.array([-u[1], u[0]])
    S = math.cos(th) * np.outer(u, u) + np.outer(v, v)
    R = np.array([[math.cos(rho), -math.sin(rho)], [math.sin(rho), math.cos(rho)]])
    return R @ S, 0.6 + 0.4 * math.cos(th)

def sway(text, t, k):
    r = np.random.default_rng(zlib.crc32(repr(('s2c6', text)).encode()))
    px, py = r.uniform(8, 12, 2); fx, fy = r.uniform(0, 6.3, 2)
    return SWAY * k * math.sin(2 * math.pi * t / px + fx), SWAY * k * math.sin(2 * math.pi * t / py + fy)

def draw_places(img, places, t, a=0.85):
    from PIL import Image, ImageDraw, ImageFilter
    W, H = img.size; k = W / 1920.0
    st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    ln = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(ln)
    acc = np.zeros((H, W, 3))
    for ci, (text, src, fig, cx, cy, wpx, rot, flip, *rest) in enumerate(places):
        gpx = (rest[0] if rest else 40) * k; col = VOICE[ci % 3]
        dx, dy = sway(text, t, k)
        pts = [(x + dx, y + dy) for x, y in V5.V4.figure_points(fig, cx * k, cy * k, wpx * k, rot, flip)]
        mags = [1.0, 0.8, 0.92, 0.7, 0.95, 0.75, 0.88, 0.8, 0.9][:len(pts)]
        for i, ((x, y), ch) in enumerate(zip(pts, text)):
            A, bk = card_fixed((text, i), k); m = mags[i]
            cc = np.array(col, float) * 0.65 + np.array((236, 246, 255), float) * 0.35
            V5.put_card(acc, ch, gpx, A, x + gpx * 0.6, y + gpx * 0.6, cc * 1.4 * min(1.0, 0.35 + 0.8 * a) * (0.8 + 0.2 * m) * bk)
            r_ = (2.2 + 2.2 * m) * k
            sd.ellipse([x - r_ * 3.2, y - r_ * 3.2, x + r_ * 3.2, y + r_ * 3.2], fill=col + (int(60 * a),))
            sd.ellipse([x - r_, y - r_, x + r_, y + r_], fill=(244, 250, 255, 255))
            L_ = (8 + 13 * m) * k
            sd.line([(x - L_, y), (x + L_, y)], fill=col + (int(150 * a),), width=max(1, int(round(2 * k)))); sd.line([(x, y - L_), (x, y + L_)], fill=col + (int(150 * a),), width=max(1, int(round(2 * k))))
        for i, j in list(zip(range(len(pts) - 1), range(1, len(pts)))) + FIGS[fig]['ex']:
            ld.line([pts[i], pts[j]], fill=col + (int(165 * a),), width=max(1, int(round(2 * k))))
    img.alpha_composite(ln.filter(ImageFilter.GaussianBlur(1.2 * k))); img.alpha_composite(ln)
    gl = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)); glow = np.asarray(gl.filter(ImageFilter.GaussianBlur(3.0 * k)), float)
    tot = np.clip(acc + glow * 0.6, 0, 255); al = np.clip(tot.max(-1) * 1.5, 0, 255)
    img.alpha_composite(Image.fromarray(np.dstack([tot, al]).astype(np.uint8), 'RGBA'))
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(2.5 * k))); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.8 * k)))
