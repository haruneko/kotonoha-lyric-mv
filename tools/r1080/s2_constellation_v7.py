"""[2S 星座 v7 11-27] 設計の見本：2S の世界の天球に固定の「星座の空」（多くの星座）。灯るのは歌う言葉に結びつく星座だけ。v1〜v6 は変えない。
作者 11-27（v6 を見て）「いやなんでほぼ星座一個しかないの？？あと字が歪むのはキモい。星座って夜空に常に一つだっけ、だから小さくしろ位置を考えろって言ってんだわ、
  なんでそこにおいたの、空いていた以外の内容を考えてよ」「あと文字が背景で落ちてるのと質感違いすぎて変」
  - 空は 1 つ：星座は世界の向き（az、el：tools/s2sky_gc_v1.py の空と同じ世界。字の星 STARV と同じ写し SK.project）に固定。どのカットも、カメラの向いた所の空が見える。
    同じ星座はカットをまたいで同じ所にあり、カメラと一緒に動く（カット 7 の振り上げ・スワイプも空の星と同じ）。人物の後ろ（人物の層の下）に描く。
  - 星座は 1 つずつ前の曲・この曲の言の葉 1 つ（単独で意味の通る句）。字の数＝星の数。絵は字ごとに決まる不揃いな折れ線（左から右へ読み進む向き）。
  - 灯っていない星座：小さく淡い星の点＋淡い線＋端の字と同じ質の灰の字（sb_v7_panels.glyph_tile、明朝、色 (92,100,128)、透け）。
  - 灯る：そのカットで歌う言葉に意味で結びつく星座だけ、歌う音に合わせて折れ線の順に（1 音に 1〜3 星）。灯った字は星の光に照らされる（暖かい白のにじみ、明るく）。一度灯った星座は灯ったまま（同じ空）。
  - 字は歪めない（透視の縮みなし）。字ごとの回り（±12°）と大きさの違いだけ。星座は剛体で揺らさない（空の星と同じく世界に固定）。
  - カット 7：灯った星座は 223.82（舞）から折れ線の順に星ごとに剥がれ、字と星が昇って薄れる（見本）。"""
import math, os, sys, zlib
ROOT = os.environ['LM_ROOT']
sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import numpy as np

# (言の葉, 出典, az°, el°, 大きさ°（幅）, 回し°, 灯るカット)。az は世界の方位（+y から +x へ）、el は仰ぎ（s2sky_gc の空の世界）
MAP = [
    # 灯る星座（内容で選び、そのカットの画の中で意味のある所に）
    ('ららららららら', '曲D', -37.4, 0.6, 6.0, -8, 2),
    ('らららららららら', '曲D', 41.0, -2.0, 5.0, -10, 4),
    ('ららららららら', '曲G', 31.0, 0.8, 5.0, 6, 5),
    ('らららららららら', 'この曲 2A', 45.5, 0.4, 4.6, 8, 6),
    ('ららららら', '曲F', -73.5, 2.6, 3.8, -4, 7),
    ('ららららららら', '曲I', -80.0, 6.5, 4.6, 18, 7),
    # 灯らない星座（空に常にある）
    ('らららららららら', 'この曲 2B', -18.0, 9.0, 4.2, 10, None),
    ('ららららら', 'この曲 2B', -4.0, 3.0, 2.8, -12, None),
    ('ららららららら', 'この曲 2B', -52.0, 8.5, 3.8, 4, None),
    ('ららららららら', '曲B', -27.0, 9.5, 4.0, -6, None),
    ('ららららら', '曲B', -46.0, -6.5, 3.2, 12, None),
    ('らららららら', '曲D', -60.0, -2.0, 3.0, -10, None),
    ('ららららららら', '曲C', 12.0, 7.0, 3.6, 8, None),
    ('らららららら', '曲C', 21.0, -8.0, 3.2, -8, None),
    ('らららら', '曲G', 51.0, -6.0, 2.4, 6, None),
    ('らららららららら', '曲G', 16.0, -7.0, 4.0, -4, None),
    ('ららららら', '曲E', 38.0, 5.5, 3.0, 10, None),
    ('らららららら', '曲E', 2.0, -6.0, 3.4, -6, None),
    ('らららら', '曲H', -86.0, -9.0, 2.6, 8, None),
    ('ららららら', '曲H', -63.0, 10.5, 3.0, -8, None),
    ('ららららららら', '曲I', -68.0, 15.0, 4.4, 6, None),
    ('らららららら', '曲C', -41.0, -10.0, 3.0, 8, None),
    ('らららららららら', '曲A', -21.0, -10.5, 4.2, -6, None),
    ('らららららららら', '曲D', -45.0, 4.0, 3.8, 10, None),
    ('らららら', '曲G', -56.0, -11.0, 2.4, -8, None),
    ('らららら', '曲E', -92.0, 2.0, 2.4, 6, None),
    ('らららららららら', '曲A', 47.0, -10.0, 4.0, 8, None),
    ('らららららら', '曲I', -88.0, -5.0, 3.0, -6, None),
    ('ららららららら', '曲A', 54.0, 3.0, 3.6, -10, None),
    ('らららららら', '曲F', -12.0, -4.0, 3.0, 10, None),
    ('ららららららら', '曲G', 30.0, 10.0, 3.8, -6, None),
    ('らららららら', 'この曲 2A', -33.0, -8.0, 3.2, 6, None),
]
GREY = (92, 100, 128); WARM = (255, 238, 212); LITC = (206, 212, 230)
# 11-27 作者「よい。灯ってるのは琥珀色中心にね、灰の星座は暗くて見えないので見えるように」→ 灯りは琥珀（叩きつけの字の抑えた琥珀の仲間）、灰は同じ質のまま明るく
AMBER = (255, 192, 112); LIT_AMB = (246, 208, 152); GREY_U = (128, 138, 172)

def fig_points(text):
    """字ごとに決まる不揃いな折れ線（左から右へ読み進む）：大きさ 1 に正規化した (x, y)、y は下向き"""
    n = len(text); r = np.random.default_rng(zlib.crc32(('s2c7fig', text).__repr__().encode()))
    for _ in range(200):
        pts = [(0.0, 0.0)]; sgn = r.choice([-1, 1]); ok = True
        for i in range(1, n):
            if r.random() < 0.7: sgn = -sgn      # 上下に折れる（文字の行にしない）
            ang = sgn * r.uniform(0.45, 1.35)      # 左から右へ（後戻りしない）
            L = r.uniform(0.6, 1.4); x, y = pts[-1]; pts.append((x + L * math.cos(ang), y + L * math.sin(ang)))
        P = np.array(pts)
        if np.ptp(P[:, 1]) < 0.42 * np.ptp(P[:, 0]): continue      # 横に細長い（行に見える）のはやめる
        d = min(np.hypot(*(P[i] - P[j])) for i in range(n) for j in range(i + 1, n))
        if d < 0.55: continue
        # 3 つ続いて一直線に近い所を作らない
        bad = False
        for i in range(n - 2):
            v1, v2 = P[i + 1] - P[i], P[i + 2] - P[i + 1]
            c = (v1 @ v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
            if c > 0.93: bad = True; break
        if bad: continue
        break
    P = P - P.mean(0); w = np.ptp(P[:, 0]); return P / max(w, 1e-6)

def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def world_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])

def star_vectors(ent):
    text, src, az, el, size, rot = ent[:6]
    c = world_dir(az, el); a, e = math.radians(az), math.radians(el)
    east = np.array([math.cos(a), -math.sin(a), 0.0]); north = np.array([-math.sin(a) * math.sin(e), -math.cos(a) * math.sin(e), math.cos(e)])
    P = fig_points(text); th = math.radians(rot); s = math.radians(size)
    R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]); Q = P @ R.T * s
    V = c[None] + Q[:, :1] * east[None] - Q[:, 1:2] * north[None]
    return (V / np.linalg.norm(V, axis=1, keepdims=True)).astype(np.float32)

STARV7 = [star_vectors(e) for e in MAP]

def units_by_cut(D):
    us = [(ts, te) for ts, te, tx in D.sung() if ts < 224.2]
    out = {}
    for ts, te in us: out.setdefault(D.cut_at(ts), []).append((ts, te))
    return out

LIT = {}      # (星座の番号, 星の番号) → 灯る時刻
def plan_lighting(D):
    LIT.clear(); U = units_by_cut(D)
    for ci, e in enumerate(MAP):
        cn = e[6]
        if cn is None: continue
        us = U.get(cn, []); n = len(e[0])
        if not us: continue
        others = [cj for cj, f in enumerate(MAP) if f[6] == cn]
        # カットに 2 つ灯るとき（カット 7）は音を前後に分ける
        k = others.index(ci); m = len(others); seg = us[len(us) * k // m: len(us) * (k + 1) // m] or us[-1:]
        du = [max(0.25, min(te - ts, 1.6)) for ts, te in seg]; cnt = [1] * len(seg) if n >= len(seg) else [0] * len(seg)
        rest = n - sum(cnt)
        while rest > 0:
            j = max(range(len(seg)), key=lambda j: du[j] / (cnt[j] + 1) if cnt[j] < 3 else -1)
            if cnt[j] >= 3: break
            cnt[j] += 1; rest -= 1
        si = 0
        for (ts, te), c_ in zip(seg, cnt):
            for q in range(c_):
                if si >= n: break
                LIT[(ci, si)] = ts + q * min(0.12, (te - ts) / max(1, c_)); si += 1
    return LIT

def lit_a(ci, si, t):
    ta = LIT.get((ci, si))
    if ta is None or t < ta: return 0.0
    el = t - ta; v = min(1.0, el / 0.10) * (0.55 + 0.45 * math.exp(-max(0.0, el - 0.4) / 2.6))
    if MAP[ci][6] is not None and MAP[ci][6] < 6: v *= 1 - 0.85 * ss((t - 216.4) / 2.0)      # カット 6「らららららららら」：前に灯った星座が褪せる
    return v

PEEL0 = 223.82
REC_AT = [None]      # 剥がれた時のカメラ（描く側が rec の関数を入れる。カット 7 は 223.8〜225.9 カメラが止まっている）
_PXY = {}
def peel_tp(ci, si): return PEEL0 + 0.5 * [c for c, f in enumerate(MAP) if f[6] == 7].index(ci) + 0.08 * si
def peel_xy(ci, si, SK, W, H):
    """剥がれた時の画の位置（その時に画の中に見えていた星だけ。見えていなければ None）"""
    key = (ci, si, W)
    if key not in _PXY:
        tp = peel_tp(ci, si); rec = REC_AT[0](tp) if REC_AT[0] else None; v = None
        if rec is not None:
            ed = getattr(SK, 'EXTRA_DY', 0.0); SK.EXTRA_DY = 0.0      # 剥がれる 223.8〜224.9 はスワイプ（225.95〜）の前
            x, y, ok = SK.project(STARV7[ci][si:si + 1], rec); SK.EXTRA_DY = ed
            if ok[0] and 0 <= x[0] < W and 0 <= y[0] < H: v = (float(x[0]), float(y[0]))
        _PXY[key] = v
    return _PXY[key]
def peel(ci, si, t):
    """カット 7 の剥がれ（見本）：灯った星座は 223.82 から星座ごと 0.5 秒・星ごと 0.08 秒ずつ。戻り値 (昇る量 0〜, 消え 0〜1)"""
    if (ci, si) not in LIT or t < PEEL0 or MAP[ci][6] != 7: return 0.0, 1.0      # 剥がれるのはカット 7 で灯った星座（ほかはカット 6 で褪せている）
    order = [c for c, e in enumerate(MAP) if e[6] == 7]; j = order.index(ci)
    tp = PEEL0 + 0.5 * j + 0.08 * si
    if t < tp: return 0.0, 1.0
    u = t - tp; return u, 1.0 - min(1.0, u / 1.4) ** 1.5

def draw(img, t, rec, SK, D, lyr_fade=None, peel_on=True):
    """img（RGBA、W×H）に星座の空を描く。写しは SK.project（字の星と同じ。カット 7 は EXTRA_DY も入る）"""
    from PIL import Image, ImageDraw, ImageFilter
    import sb_v7_panels as P7
    W, H = img.size; k = W / 1920.0
    grey = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st); ln = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(ln)
    for ci, (e, V) in enumerate(zip(MAP, STARV7)):
        x, y, ok = SK.project(V, rec)
        if not ok.any() and not (peel_on and e[6] == 7 and t >= PEEL0): continue      # 剥がれて昇る星は、星座が画の外へ流れても描く
        n = len(e[0]); r = np.random.default_rng(zlib.crc32(('s2c7g', e[0]).__repr__().encode()))
        rots = r.uniform(-12, 12, n); szs = r.uniform(0.92, 1.08, n); mags = r.uniform(0.55, 1.0, n); mags[0] = 1.0
        P = []
        for si in range(n):
            X, Y = float(x[si]), float(y[si]); up, kf = peel(ci, si, t) if peel_on else (0.0, 1.0)
            if up > 0:      # 剥がれた後は、剥がれた時の画の位置から画の上で昇る（後のスワイプ・振り上げで空と一緒に下がらない）。剥がれた時に画に見えていた星だけ
                pxy = peel_xy(ci, si, SK, W, H)
                if pxy is None: continue
                X, Y = pxy
            Y -= up * 90 * k; a0 = lit_a(ci, si, t); a = a0 * kf
            lf = lyr_fade(X, Y) if lyr_fade else 1.0
            P.append((X, Y, a, lf, kf, bool(ok[si])))
            if up > 0:      # 剥がれた後：字は薄れ、星の点は琥珀の光のまま昇り続ける（画の上へ抜ける）
                ra = 0.85 * min(1.0, up / 0.3); rg = 6 * k
                sd.ellipse([X - rg, Y - rg, X + rg, Y + rg], fill=AMBER + (int(60 * ra),)); sd.ellipse([X - 1.8 * k, Y - 1.8 * k, X + 1.8 * k, Y + 1.8 * k], fill=(255, 236, 200, int(255 * ra)))
            if not ok[si] or kf <= 0.01: continue
            gpx = 31 * k * szs[si]; gx, gy = X + gpx * 0.55, Y + gpx * 0.55
            # 灯っていない：端の灰の字と同じ（明朝・色・透け）
            P7.paste_c(grey, P7.glyph_tile(e[0][si], gpx, GREY_U + (int(255 * lf * kf * (1 - min(1.0, a0 * 1.4))),)).rotate(rots[si], resample=Image.BICUBIC), gx, gy)
            r0 = (1.1 + 0.9 * mags[si]) * k
            sd.ellipse([X - r0, Y - r0, X + r0, Y + r0], fill=(226, 234, 252, int(235 * lf * kf)))
            if a > 0.02:      # 灯った：星の光に照らされた字（暖かい白、明るく）
                cc = P7.mixc(LIT_AMB, GREY_U, min(1.0, a * 1.25))      # 同じ字（同じ書体・太さ）を琥珀の光で明るく
                P7.paste_c(lay, P7.glyph_tile(e[0][si], gpx * (1 + 0.06 * a), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf * kf),)).rotate(rots[si], resample=Image.BICUBIC), gx, gy)
                rg = (5 + 7 * a * mags[si]) * k
                sd.ellipse([X - rg, Y - rg, X + rg, Y + rg], fill=AMBER + (int(70 * a * lf * kf),))
                sd.ellipse([X - r0 * 1.3, Y - r0 * 1.3, X + r0 * 1.3, Y + r0 * 1.3], fill=(255, 238, 205, int(255 * a * lf * kf)))
        for si in range(n - 1):
            xa, ya, aa, la, ka, oa = P[si]; xb, yb, ab, lb, kb, ob = P[si + 1]
            if not (oa and ob): continue
            l = min(la, lb) * min(ka, kb); al = min(aa, ab)
            col = (160, 172, 206, int(110 * l)) if al < 0.05 else AMBER + (int((60 + 100 * al) * l),)
            if col[3] > 2: ld.line([(xa, ya), (xb, yb)], fill=col, width=max(1, int(round(1.5 * k))))
    img.alpha_composite(ln.filter(ImageFilter.GaussianBlur(0.8 * k)))
    img.alpha_composite(grey)
    gl = lay.filter(ImageFilter.GaussianBlur(2.0 * k)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
    img.alpha_composite(gl); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(1.6 * k))); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.5 * k))); img.alpha_composite(lay)

def sky_map(path):
    """平らな空の図（az × el、正距円筒）に全部の星座と言の葉"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf', 18); fb = ImageFont.truetype(os.environ['LM_FONT_DIR_WSL'] + '/BIZ-UDMinchoM.ttc', 20)
    AZ0, AZ1, EL0, EL1, S = -100, 65, -16, 22, 12.0
    Wm, Hm = int((AZ1 - AZ0) * S) + 40, int((EL1 - EL0) * S) + 120
    im = Image.new('RGB', (Wm, Hm), (12, 15, 32)); d = ImageDraw.Draw(im)
    def xy(v):
        az = math.degrees(math.atan2(v[0], v[1])); el = math.degrees(math.asin(max(-1, min(1, v[2])))); return 20 + (az - AZ0) * S, 20 + (EL1 - el) * S
    for az in range(-100, 66, 10):
        x = 20 + (az - AZ0) * S; d.line([(x, 20), (x, 20 + (EL1 - EL0) * S)], fill=(30, 36, 60)); d.text((x + 2, 22 + (EL1 - EL0) * S), f'{az}°', fill=(90, 100, 130), font=f)
    for el in range(-15, 23, 5):
        y = 20 + (EL1 - el) * S; d.line([(20, y), (20 + (AZ1 - AZ0) * S, y)], fill=(30, 36, 60)); d.text((2, y - 9), f'{el}', fill=(90, 100, 130), font=f)
    cams = [(1, -11.1, 6.0, 85), (2, -28, -2, 50), (3, 17.6, 4, 85), (4, 30, -3, 50), (5, 24, -2, 50), (6, 36, -2, 75), (7, -65, -2, 50)]
    for cn, az, el, lens in cams:      # カットの画の範囲（おおよそ）
        hw = math.degrees(math.atan(18 / lens)); hh = math.degrees(math.atan(10.125 / lens))
        d.rectangle([20 + (az - hw - AZ0) * S, 20 + (EL1 - el - hh) * S, 20 + (az + hw - AZ0) * S, 20 + (EL1 - el + hh) * S], outline=(70, 80, 60))
        d.text((24 + (az - hw - AZ0) * S, 22 + (EL1 - el - hh) * S), f'カット{cn}', fill=(120, 140, 90), font=f)
    for ci, (e, V) in enumerate(zip(MAP, STARV7)):
        pts = [xy(v) for v in V]; litc = e[6] is not None; col = (255, 225, 170) if litc else (150, 165, 200)
        for p, q in zip(pts, pts[1:]): d.line([p, q], fill=col, width=2 if litc else 1)
        for (x, y), ch in zip(pts, e[0]): d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col); d.text((x + 4, y + 1), ch, fill=col, font=fb)
        d.text((pts[0][0] - 10, pts[0][1] - 26), f'{e[0]}（{e[1]}）' + (f' ← カット{e[6]}で灯る' if litc else ''), fill=col, font=f)
    im.save(path)

if __name__ == '__main__' and sys.argv[1] == 'map':
    sky_map(sys.argv[2])

def handover(SK, rec, t, W, H):
    """t（227.7083＝5464 の次）での剥がれた星の画の位置（W×H）・速さ（px/秒、カメラの動きは含まない）"""
    out = []
    for ci, (e, V) in enumerate(zip(MAP, STARV7)):
        if e[6] != 7: continue
        for si in range(len(e[0])):
            up, kf = peel(ci, si, t); k = W / 1920.0; pxy = peel_xy(ci, si, SK, W, H)
            if pxy is None: continue
            out.append(dict(const=ci, star=si, ch=e[0][si], x=pxy[0], y=pxy[1] - up * 90 * k, vy=-90 * k, x_peel=pxy[0], y_peel=pxy[1],
                            in_frame=bool(-20 < pxy[1] - up * 90 * k < H + 20), peel_t=float(peel_tp(ci, si)), screen_space_after_peel=True))
    return out

def export_json(path, D, SK, rec_T):
    import json
    sys.path.insert(0, ROOT + '/tools'); import s2sky_gc_v1 as GCV
    plan_lighting(D)
    cons = []
    for ci, (e, V) in enumerate(zip(MAP, STARV7)):
        n = len(e[0]); r = np.random.default_rng(zlib.crc32(('s2c7g', e[0]).__repr__().encode()))
        rots = r.uniform(-12, 12, n); szs = r.uniform(0.92, 1.08, n); mags = r.uniform(0.55, 1.0, n); mags[0] = 1.0
        cons.append(dict(id=ci, phrase=e[0], source=e[1], center_az_deg=e[2], center_el_deg=e[3], size_deg=e[4], rot_deg=e[5], lit_cut=e[6],
                         stars=[dict(i=si, glyph=e[0][si], vec=[round(float(v), 6) for v in V[si]], glyph_rot_deg=round(float(rots[si]), 2), glyph_scale=round(float(szs[si]), 3),
                                     mag=round(float(mags[si]), 3), lit_t=LIT.get((ci, si)), peel_t=(PEEL0 + 0.5 * [c for c, f in enumerate(MAP) if f[6] == 7].index(ci) + 0.08 * si) if e[6] == 7 else None)
                                for si in range(n)],
                         lines=[[si, si + 1] for si in range(n - 1)]))
    W, H = 1920, 1080
    js = dict(
        note='2S 言葉の星座 v7 の空の地図（tools/r1080/s2_constellation_v7.py）。vec は 2S の世界の向き（tools/s2sky_gc_v1.py の空：台帳の星 STARV に R を掛けた後と同じ世界。x＝東、y＝北、z＝上、az は +y から +x へ）。'
             '画への写しは sabi2_v8_sky.project と同じ（カメラ rec.cam.fwd・lens、fp＝lens/36·W、上は世界の z）。カット 7 は EXTRA_DY（スワイプ）も足す。',
        world=dict(R_3S_to_2S=[[round(float(v), 8) for v in row] for row in GCV.R], apex_az_deg=round(math.degrees(GCV.AZ), 4), apex_el_deg=round(math.degrees(GCV.EL), 4)),
        glyph=dict(font='BIZ UD 明朝（sb_v7_panels.MIN）', px_1080=31, unlit_rgb=GREY_U, lit_rgb=LIT_AMB, glow_rgb=AMBER, star_rgb=[226, 234, 252]),
        peel=dict(t0=PEEL0, per_const_s=0.5, per_star_s=0.08, rise_px_per_s_1080=90, glyph_fade_s=1.4, star_point_continues=True),
        handover=dict(t=227.7083, frame_out=5464, frame_in=5465, stars_1080=handover(SK, rec_T, 227.7083, W, H)),
        constellations=cons)
    json.dump(js, open(path, 'w'), ensure_ascii=False, indent=1)
