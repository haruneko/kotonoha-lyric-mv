"""[r1080 11-26] tools/il2_end_torrent_v4.py（通しの奔流 5993〜6142＝out/conte/il2_end/v5）の倍率版。元は変えない。
  TW（描く幅、既定 960）・OW（出す幅、既定 480）。元は 960 で描いて 480 に縮めていた。1080 は TW=OW=1920（縮めない）。
  画素の値（字の大きさ・速さ・ぼかし・升）は Q＝TW/960 倍。回る速さ（om）は元の速さ（÷Q）で決める。叩きつけの字は tools/r1080/s3r/s3r_v7.py（S3R_W＝OW、S5_SLAM）で重ねる。
  描くのは奔流のコマ（N0〜N_S3−1）だけ。前後（通し v42・3S）は持たない。
  TW=1920 OW=1920 S3R_W=1920 S5_SLAM=… uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/r1080/il2_end_torrent_r.py <出力 dir> <n0> <n1>
[間奏2 の明け v4 11-26] v3 の写し。3S の頭の暗い 1 コマが 2 回（歌 6119・よの着地 6144）入るのを 1 つにする（作者 11-26「1 つにする」、docs/code_review_fable_v51.md §2-8）：
  歌 254.958（6119）の叩きつけの暗い板を出さず、そのコマには次のコマ（6120、明るい明滅の上の歌）の層を前倒しで重ねる（歌は拍どおり 6119 に着く）。6144 のよの着地の暗い板は 3S の連番のまま残る。ほかは v3 と同じ。
  uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/il2_end_torrent_v4.py v5   （out/conte/il2_end/v4 は暗い板と次の歌を両方外した試し。使わない）
[間奏2 の明け 11-25 夜 動く絵コンテ v3] v2（tools/il2_end_torrent_v2.py）への作者の言葉：
  「奔流の表現もう少し題字の前のに寄せてほしい、方向はうえに登るで。んで明転からの場面転換が時刻が早すぎる、歌え「よ」で着地したいー」
1. 奔流を題字の前の奔流（scenes/a1v3_c.py の g1/g2、tools/gust.py）の作りに寄せる。向きは下から上のまま。
   - 字は 1〜3 字の塊（heap.glyph_chunks と同じ切り方、assets/heap_words.txt＝題字の奔流と同じ言葉）。塊は進む向き（上）に沿って並ぶ（縦書き）。
   - 塊は進む向きを軸にロールする（gust.py：角度＝τ·速さ·0.35＋位相）。2D では幅が |cos| に縮み、裏は暗く鏡に、ほぼ真横では細い板になる。
   - 厚み（extrude）の暗い側面、奥ほど地の紺へ霞む（glyph_material の fog）、語ごとの明るさの散らし（vary 0.62〜1）。
   - 速さは v0＋a·τ（上ほど速い）、出る時刻は後ほど密（rate_pow）。量は題字並みに多い。glow は全体の時刻で上がり、字が光って白へ（gust.py の glow）。
   - 横のうねり（gust.py の swirl）は入れない（作者 11-23「スッと登らせて」、メモ「昇る字を左右に揺らさない」）。
   - 色は v2 と同じ琥珀（1S の PCOL）。題字の白い面を琥珀〜淡いクリームの面に置き換えた形。
2. 白からの場面転換を、歌え「よ」に着地させる。
   - 楽譜（assets/song_full_20261122.svp）：歌 255.000、え 255.588、よ 255.882〜256.471。3S の叩きつけの層（sabi_words/s3v6bslam3-onlybig_slam_shatter_x2）は
     歌 254.958（暗い板）・え 255.5〜・よ 255.71〜飛んで 255.958 に着地（暗い板＋「！」）。
   - 254.12〜254.95（息、ほぼ無音）：奔流が満ちきって光りはじめる（題字の glow の段）。
   - 254.958 歌：叩きつけの字（3S と同じ層・同じ影・同じまわりの色）が奔流の上に落ちる。叩きつけの暗い板の 1 コマも 3S のまま。
   - 255.0〜255.8（歌・え）：奔流が吹き抜けて白に満ちる（下から）。歌・えの字は白の上に残る。
   - 255.958（よの着地）：3S の画（v7s3 の comp F_6143〜、よの叩きつけの暗い板）へ切る。白はここまで。以後は v7s3 のまま。
     v7s3 の頭の「白が顔のまわりから晴れる明転」（254.04〜254.86）は使わない（顔は よ の後に出る）。
作り：960×540 で描いて 480×270 に縮める。245〜249.70 は通し v42、255.958〜260 は v7s3 の comp。
  uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/il2_end_torrent_v3.py [tag]"""
import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
OUT = sys.argv[1]; NA, NB = int(sys.argv[2]), int(sys.argv[3])
os.makedirs(OUT + '/F', exist_ok=True)
SRC = 'out/tests/pa_full_v42_rough.mp4'
S3 = 'out/work/sabi3_v7s3/comp'
W = int(os.environ.get('TW', '960')); H = W * 9 // 16; Q = W / 960.0; QN = int(round(Q))
OW = int(os.environ.get('OW', '480')); OH = OW * 9 // 16
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSerifJP-VF.ttf'
T_A, T_B, T_END = 245.0, 260.0, 255.958
N0 = 5993                         # 249.708 から描く
N_S3 = round(T_END * 24)          # 6143：ここから v7s3
T_CR0, T_CR1 = 249.80, 254.10     # 出る量のクレッシェンド（後ほど密）
G0, G1 = 254.05, 255.55           # glow（題字は 28.6〜29.9 で上がる）
WH0, WH1 = 254.35, 255.80         # 白へ抜ける明るさの曲線
CREAM = np.array([253, 248, 236], np.float32) / 255
BGC = np.array([0.010, 0.013, 0.030], np.float32)     # 紺の闇（光の量）
SIDE = np.array([0.035, 0.04, 0.085], np.float32)     # 側面（glyph_material の side）
PCOL = [(1.0, 0.60, 0.24)] * 7 + [(1.0, 0.42, 0.20)] * 1 + [(1.0, 0.84, 0.52)] * 2
DESAT = 0.15
rng = random.Random(1126)
SIDE_FADE = 0.0

def ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0.0, 1.0); return x * x * (3 - 2 * x)

# ---- 言葉（題字の奔流と同じ：heap_words を 1〜3 字の塊に）
def glyph_chunks(words, seed=5, p=(0.55, 0.35, 0.10)):
    r = random.Random(seed); out = []; seen = set()
    for w in words:
        i = 0
        while i < len(w):
            x = r.random(); n = 1 if x < p[0] else (2 if x < p[0] + p[1] else 3)
            c = w[i:i + n]; i += n
            if c.strip() and c not in seen: seen.add(c); out.append(c)
    return out
WORDS = [l.split('#')[0].strip() for l in open('assets/heap_words.txt', encoding='utf-8') if l.split('#')[0].strip()]
CHUNKS = glyph_chunks(WORDS)
print('chunks', len(CHUNKS), flush=True)

_font = {}
def font(sz):
    if sz not in _font:
        f = ImageFont.truetype(FONT, sz); f.set_variation_by_name('Medium'); _font[sz] = f
    return _font[sz]
_base = {}
def base_sprite(txt, sz):
    """縦書きの塊（字の間 1.05 字）。値は 0〜1"""
    k = (txt, sz)
    if k not in _base:
        pad = 2 * QN; hh = int(sz * (1.05 * len(txt) - 0.05)) + 2 * pad; ww = sz + 2 * pad
        im = Image.new('L', (ww, hh), 0); d = ImageDraw.Draw(im)
        for i, ch in enumerate(txt): d.text((ww / 2, pad + sz * (0.5 + 1.05 * i)), ch, font=font(sz), fill=255, anchor='mm')
        _base[k] = im
    return _base[k]
_spr = {}
def sprite(txt, sz, q, back, blur, L):
    """q＝幅の割合（|cos|、8 段）、back＝裏（鏡）。L＝縦の尾（px）。(面, 側面) の 2 枚を返す"""
    k = (txt, sz, q, back, blur, L)
    if k not in _spr:
        if len(_spr) > 4000: _spr.clear()      # r1080：メモリ（結果は同じ）
        b = base_sprite(txt, sz)
        if back: b = b.transpose(Image.FLIP_LEFT_RIGHT)
        w2 = max(1, int(round(b.width * q)))
        f = b.resize((w2, b.height), Image.BILINEAR)
        if blur: f = f.filter(ImageFilter.GaussianBlur(blur))
        a = np.asarray(f, np.float32) / 255
        # 側面：厚み（extrude 0.05→ 2D では字の幅の 0.10×sin）。面の横にずらした写しで、面の外にだけ出る
        ext = max(1, int(round(sz * 0.10 * math.sqrt(max(0.0, 1 - q * q)))))
        s = np.zeros((a.shape[0], a.shape[1] + ext), np.float32)
        for i in range(ext + 1): s[:, i:i + a.shape[1]] = np.maximum(s[:, i:i + a.shape[1]], a)
        a = np.pad(a, ((0, 0), (0, ext)))
        if L >= 2:
            def tail(x):
                o = np.zeros((x.shape[0] + L, x.shape[1]), np.float32)
                for i in range(L): o[i:i + x.shape[0]] += x
                return o / L
            a, s = tail(a), tail(s)
        _spr[k] = (a, np.clip(s, 0, 1))
    return _spr[k]

# ---- 塊を出す（gust.build と同じ形：出る時刻は後ほど密、v0・acc は語ごと）
G = []
def cresc(t): x = min(1.0, max(0.0, (t - T_CR0) / (T_CR1 - T_CR0))); return x * x
LAM = 950.0
t = T_CR0 - 0.05
while t < T_END:
    lam = LAM * max(0.01, cresc(t)) * (1.0 + 0.6 * ss(254.1, 255.2, t)); t += rng.expovariate(lam)
    z = rng.uniform(0.9, 3.4)                   # 奥行き（大きさ・速さ ∝ 1/z）
    sz = int(round(52 * Q / z * rng.uniform(0.9, 1.1)))
    V = (260 + 900 * cresc(t)) * rng.uniform(0.85, 1.15)      # 中ほど（z≈1.6）の速さの元（960 の画素/秒）
    v = V * 1.6 / z
    G.append(dict(t0=t, txt=rng.choice(CHUNKS), x=rng.uniform(-0.03, 1.03) * W, y0=H + sz * 3.4, v=v * Q, a=0.8 * v * Q, sz=max(int(9 * Q), sz), z=z,
                  ph=rng.uniform(0, 6.283), om=rng.uniform(0.25, 0.45) * 0.35 * v / 60, vary=rng.uniform(0.62, 1.0),
                  col=np.array(rng.choice(PCOL), np.float32), bl=0.0 if z < 2.4 else 0.7 * Q))
# 手前を吹き抜ける大きな塊（題字の gust2 の、カメラのすぐ前を抜ける語）：254.5〜255.6
for i in range(30):
    t0 = 254.45 + 1.15 * (i / 30) ** 0.8 + rng.uniform(-0.03, 0.03); z = rng.uniform(0.22, 0.5); sz = int(52 * Q / z)
    v = rng.uniform(1400, 2000)
    G.append(dict(t0=t0, txt=rng.choice(CHUNKS), x=rng.uniform(0.0, 1.0) * W, y0=H + sz * 2.2, v=v * Q, a=900 * Q, sz=sz, z=z,
                  ph=rng.uniform(0, 6.283), om=rng.uniform(2.5, 4.0), vary=rng.uniform(0.8, 1.0), col=np.array(rng.choice(PCOL), np.float32), bl=rng.choice([0.0, 2.0, 4.0]) * Q))
G.sort(key=lambda g: -g['z'])     # 奥から手前へ重ねる
print('chunks out', len(G), flush=True)

BQ = 4 * QN      # r1080：升は 960 の 4 画素と同じ大きさ（小さい画は 960 と同じ 240×135）
def blur3(acc, s):
    small = acc.reshape(H // BQ, BQ, W // BQ, BQ, 3).mean((1, 3))
    small = ndi.gaussian_filter(small, (s / 4, s / 4, 0))
    return np.repeat(np.repeat(small, BQ, 0), BQ, 1)
YY = (np.arange(H, dtype=np.float32) / H)[:, None, None]
LUM = np.array([0.299, 0.587, 0.114], np.float32)

def torrent(n):
    t = n / 24.0
    gl = 2.6 * ss(G0, G1, t) ** 2                      # glow（gust.py：((t−g0)/(g1−g0))²·peak）
    img = np.ones((H, W, 3), np.float32) * BGC * ss(249.70, 250.60, t)
    glow = np.zeros((H, W, 3), np.float32)
    global SIDE_FADE; SIDE_FADE = float(ss(G0, G0 + 1.0, t))
    for g in G:
        dt = t - g['t0']
        if dt < 0: continue
        y = g['y0'] - g['v'] * dt - 0.5 * g['a'] * dt * dt
        if y < -g['sz'] * 4: continue
        vnow = g['v'] + g['a'] * dt
        phi = g['ph'] + g['om'] * dt
        c = math.cos(phi); q = max(0.06, round(abs(c) * 8) / 8); back = c < 0
        L = int(min(vnow / 110, 0.3 * g['sz']))      # vnow・sz は Q 倍済み → L も Q 倍
        a, s = sprite(g['txt'], g['sz'], q, back, g['bl'], L)
        h_, w_ = a.shape
        top = int(round(y - (h_ - L) / 2)); left = int(round(g['x'] - w_ / 2))
        if top >= H or top + h_ <= 0 or left >= W or left + w_ <= 0: continue
        y0_, y1_ = max(0, top), min(H, top + h_); x0_, x1_ = max(0, left), min(W, left + w_)
        aa = a[y0_ - top:y1_ - top, x0_ - left:x1_ - left, None]; sa = s[y0_ - top:y1_ - top, x0_ - left:x1_ - left, None]
        fog = min(0.55, max(0.0, (g['z'] - 1.2) / 4.0))            # 奥ほど地へ霞む
        face = (g['col'] * 0.78 + CREAM * 0.22) * 1.7 * g['vary'] * (0.55 if back else 1.0) * (0.5 + 0.5 * abs(c))      # 面は明るい琥珀（題字の白い面の置き換え）
        face = face * (1 - fog) + BGC * fog
        side = SIDE * (1 - fog) + BGC * fog
        reg = img[y0_:y1_, x0_:x1_]
        sa = sa * (1 - SIDE_FADE)          # glow が上がると側面の暗さは光に飲まれる
        reg[:] = reg * (1 - sa) + side * sa
        reg[:] = reg * (1 - aa) + face * aa
        if gl > 0: glow[y0_:y1_, x0_:x1_] += aa * gl * (1 - fog) * (g['col'] * 0.5 + 0.5)
    # 光のにじみ（字の形の細いにじみ＋広いもや）と下から満ちる明かり
    p = cresc(t)
    light = img + blur3(img, 5) * 0.20 + blur3(img, 24) * (0.25 + 0.4 * p) + glow + blur3(glow, 6) * 0.8 + blur3(glow, 22) * 0.8
    gr = 0.9 * ss(254.6, 255.75, t)
    light = light + (np.clip((YY - (1.0 - 1.25 * (0.3 + 0.7 * ss(254.5, 255.7, t)))) / 0.8, 0, 1) ** 1.6) * gr * np.array([1.0, 0.74, 0.46], np.float32)
    return light, t

def tone(lt, E):
    o = 1.0 - np.exp(-E * lt * 1.6)
    wv = ss(0.55, 1.0, o.min(-1, keepdims=True))
    o = o * (1 - wv) + CREAM * wv * o.max(-1, keepdims=True)
    gm = o.mean(-1, keepdims=True); return o * (1 - DESAT) + gm * DESAT
Yof = lambda o: float((o @ LUM).mean() * 255)
Y_WH0 = float(os.environ.get('Y_WH0', '0'))
_Y = {}
def frame_torrent(n):
    light, t = torrent(n)
    E = 1.0
    if t > WH0:
        tgt = Y_WH0 + (247.5 - Y_WH0) * float(ss(WH0, WH1, t))
        if Yof(tone(light[::BQ, ::BQ], 1.0)) < tgt:
            lo, hi = 1.0, 400.0
            for _ in range(22):
                mid = math.sqrt(lo * hi)
                if Yof(tone(light[::BQ, ::BQ], mid)) < tgt: lo = mid
                else: hi = mid
            E = math.sqrt(lo * hi)
    out = tone(light, E)
    k = float(ss(WH1 - 0.1, WH1 + 0.05, t))
    out = out * (1 - k) + CREAM * k
    _Y[n] = Yof(out[::2, ::2])
    if os.environ.get('IL2_LOG'): print('Y', n, round(t, 3), round(_Y[n], 1), 'E', round(E, 2), flush=True)
    img = Image.fromarray(np.clip(out * 255 + np.random.default_rng(n).uniform(-0.5, 0.5, out.shape), 0, 255).astype(np.uint8))
    return img if (OW, OH) == (W, H) else img.resize((OW, OH), Image.LANCZOS)

# ---- 叩きつけの字（3S と同じ層・同じ重ね方：sabi3_v6c_end_comp.frame の F < FCUT の枝から、字の所だけ）
_V6 = None
def v6():
    global _V6
    if _V6 is None:
        sys.path.insert(0, ROOT + '/tools/r1080/s3r'); os.environ['S3R_W'] = str(OW)
        import s3r_v7 as V7      # r1080：倍率版（S3R_W＝OW）。S5_SLAM は環境で（既定は 480 の層）
        _V6 = V7.V6
    return _V6
def put_slam(img, t):
    V6 = v6()
    sl = V6.lay(V6.SLAM, 'text', t)
    if sl is None or not sl.getbbox(): return img
    img = img.convert('RGBA')
    flash = (np.asarray(sl.split()[3]) > 10).mean() > 0.6
    if flash and np.asarray(sl.convert('L'))[np.asarray(sl.split()[3]) > 10].mean() < 90:      # v4：暗い板（歌 6119）は出さず、次のコマ（白い明滅の上の歌）の層を前倒しで重ねる
        sl = V6.lay(V6.SLAM, 'text', t + 1 / 24); flash = True
    if not flash:
        ramp = 1.0
        for k_ in (1, 2):
            pv = V6.lay(V6.SLAM, 'text', t - k_ / 24)
            if pv is None or (np.asarray(pv.split()[3]) > 10).mean() > 0.6 or not pv.getbbox(): ramp = min(ramp, k_ / 3.0)
        V6.slam_colour(img, sl, t, None, ramp)
    ds = Image.new('RGBA', (OW, OH), (10, 10, 16, 0)); ds.putalpha(sl.split()[3].filter(ImageFilter.GaussianBlur(3 * V6.R)).point(lambda v: int(v * 0.75)))
    img.alpha_composite(ds, (V6.RI(3), V6.RI(4))); img.alpha_composite(sl)
    return img.convert('RGB')

for n in range(max(NA, N0), min(NB, N_S3 - 1) + 1):
    im = frame_torrent(n)
    if n / 24 >= 254.9: im = put_slam(im, n / 24)
    im.save(f'{OUT}/F/F_{n}.png')
    if n % 12 == 0: print('frame', n, round(n / 24, 2), flush=True)
