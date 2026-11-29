"""[r1080 11-26] tools/il2_2d_v15.py の解像度の倍率つきの写し（元は変えない）。IL2R_W／IL2R_H（既定 480×270）で大きさを決める。
元から K＝W/480 で伸びる所が多い。足したのは：W,H を env に、天球の星を選ぶ時の画の縁（_in0 の ±8px、星の数と乱数の引き方が変わらないよう K 倍）、
星の層（stars_layer、v16 の通しでは使わない）の縁 ±10px・光条の太さ。
--- 以下、元の説明 ---
[v15 11-24] tools/il2_2d.py の複製。間奏の頭：229.7 より前に出る昇る字を IL_DELAY 秒遅らせる（作者「間奏の頭 2 秒は必要に応じて直してよい」）。ほかは同じ。
間奏 2 回目（227.7〜254.1）の 2D（絵コンテ out/conte/v7full_b の IL-1〜5）。11-22
  IL-1 227.7〜234.8：灰色の世界から、1 字ずつの淡い青の字が昇り、着いた所で星になる。ティルトアップしながら少し引き、夜空が全面へ広がる
  IL-2 234.8〜241.9：引き切った全景。夜空（青と紺の星だけ）の下に言葉の山（tools/il2.sh mtn の透明背景の連番）。ごくゆっくり横へ（星も同じだけ流れる）
  IL-3 241.9〜247.0：胸から上の後ろ姿の影（out/work/sabi_conte/il2_back_v2 のアルファ）。縁だけ青白く光る（逆光）。ごく遅い寄り
  IL-4 247.0〜251.0：星が外側から消え、空が暗闇へ。影の縁も細る
  IL-5 251.0〜254.1：ほぼ黒。縁がかすかに残って 253.5 で黒
色は青と紺だけ（暖色は 3S まで取っておく）。丸いぼけは使わない（星は点と細い光条、昇る字は字の形）。
usage: uv run --with pillow --with numpy python3 tools/il2_2d.py stills <出力 dir> F,F,…  [山の連番 dir]
       uv run --with pillow --with numpy python3 tools/il2_2d.py frames <出力 mp4> [山の連番 dir]
曲のコマ F＝round(秒×24)。間奏は F 5465〜6097（633 コマ）
11-23 v2（IL2_VER=2、既定）：山と後ろ姿をやめ、星空を回すカメラで写し、247 から闇、250 から彩りが全画面に立ち上る（下の v2 の節）。v1 は IL2_VER=1"""
import json, math, os, random, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
W, H, FPS = int(os.environ.get('IL2R_W', 480)), int(os.environ.get('IL2R_H', 270)), 24
K = W / 480; assert abs(H / 270 - K) < 1e-9, (W, H)
FA, FB = 5465, 6098                     # fr(227.7), fr(254.1)
T_IL2, T_IL3, T_OUT0, T_OUT1, T_RIM0 = 234.8, 241.9, 247.0, 251.0, 253.5
MT0 = 5635                              # 山の連番 f_0001 の曲のコマ（tools/il2.sh）
MTD = ROOT + '/out/work/il2/mtn'
BACK = ROOT + '/out/work/sabi_conte/il2_back_v2/conte_0101.00.png'
SERIF = os.environ['LM_FONT_DIR_WSL'] + '/NotoSerifJP-VF.ttf'
OKC = re.compile(r'^[ぁ-ヿ一-鿿々ー]+$')
PHR = [x.strip() for x in open('assets/past_lyric_phrases.txt', encoding='utf-8') if x.strip() and not x.startswith('#')]
POOL = sorted(set(''.join(p for p in PHR if OKC.match(p))))
STARC = [(214, 226, 255), (186, 206, 255), (150, 178, 248), (200, 222, 250), (124, 152, 232)]    # 青白〜紺寄りの青だけ
def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
_FC = {}
def font(s):
    s = max(6, int(s))
    if s not in _FC: _FC[s] = ImageFont.truetype(SERIF, s)
    return _FC[s]
def gtile(ch, s, col, a):
    g = Image.new('RGBA', (int(s * 2), int(s * 2)), (0, 0, 0, 0)); ImageDraw.Draw(g).text((s * 0.5, s * 0.45), ch, font=font(s), fill=col + (int(a),)); return g

# ---------------------------------------------------------------- 空（縦の階調。IL-1 は縦に 2 画面ぶんの絵をティルトアップで見る）
SKY_TOP, SKY_LOW = (12, 18, 50), (36, 52, 108)          # 夜空：上 紺 → 下 明るい青
GREY_TOP, GREY_LOW = (54, 56, 68), (40, 42, 54)         # 灰色の世界（2S の終わりの色の抜けた空気）
def grad(h, top, low):
    k = np.linspace(0, 1, h)[:, None]; c = np.array(top, float)[None] * (1 - k) + np.array(low, float)[None] * k
    return np.repeat(c[:, None, :], W, axis=1)

# 星（画面に対する位置。IL-1 は縦 2 画面の絵の上半分にある）
rng = random.Random(2277)
STARS = []
for i in range(300):
    STARS.append(dict(x=rng.uniform(0, 1), y=rng.uniform(0, 1) ** 1.25, s=rng.choice((1.0, 1.0, 1.0, 1.0, 1.4, 1.4, 1.8, 2.6)), c=rng.choice(STARC),
                      b=rng.uniform(0.35, 1.0), f=rng.uniform(0.2, 0.8), ph=rng.uniform(0, 6.3), gly=rng.random() < 0.04, ch=rng.choice(POOL),
                      ta=228.6 + 5.0 * rng.random(), rot=rng.uniform(-20, 20)))
# 昇る字：灰色の世界（下）から 1 字ずつ昇り、星の場所に着くと字が消えて星が灯る
IL_DELAY = float(os.environ.get('IL2_V15_DELAY', '1.7'))
RISE = []
for i in range(80):
    st = STARS[i * 3]; t0 = 227.4 + 4.6 * rng.random()
    RISE.append(dict(st=st, t0=t0, dur=rng.uniform(2.0, 3.2), x0=st['x'] + rng.gauss(0, 0.05), y0=rng.uniform(1.25, 1.95), ch=rng.choice(POOL),
                     s=rng.uniform(9, 14), c=rng.choice(STARC[:4]), rot=rng.uniform(-25, 25), sw=rng.uniform(0.006, 0.02), wf=rng.uniform(0.6, 1.3)))
    if t0 < 229.7: RISE[-1]['t0'] = t0 = t0 + IL_DELAY      # v15：2S の色の星が白い星になる間（227.72〜229.7）は、早い字の出だしを遅らせる（順が逆戻りしないように）
    st['ta'] = t0 + RISE[-1]['dur'] - 0.15                                          # 字が着いて星になる
    st['from_glyph'] = True

# 11-23：2S の終わり（灰の世界に星の領域がやわらかく浮かんで動く）から入れるように、灰の世界の側にも星の領域を 2 つ置いておく。
#   227.7 の時点で見えていて、ティルトアップで下へ流れ、広がる夜空に混ざる
PATCH = [(0.30, 1.42, 0.13), (0.72, 1.28, 0.11)]
for px_, py_, pr_ in PATCH:
    for i in range(28):
        a_ = rng.uniform(0, 6.283); r_ = pr_ * math.sqrt(rng.random())
        STARS.append(dict(x=px_ + r_ * math.cos(a_) * 0.75, y=py_ + r_ * math.sin(a_) * 0.6, s=rng.choice((1.0, 1.0, 1.4, 1.8)), c=rng.choice(STARC), b=rng.uniform(0.3, 0.8),
                          f=rng.uniform(0.2, 0.8), ph=rng.uniform(0, 6.3), gly=False, ch='', ta=226.0, rot=0.0))
def stars_layer(t, view, alpha_fn=lambda st, x, y: 1.0):
    """view(xs, ys) → 画面の (x, y)（px）か None。星は点（大きいものだけ細い 4 方向の光条）と、まれに小さな字"""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); gl = []
    for st in STARS:
        if t < st['ta']: continue
        p = view(st['x'], st['y'])
        if p is None: continue
        x, y = p
        if not (-10 * K <= x <= W + 10 * K and -10 * K <= y <= H + 10 * K): continue
        a = st['b'] * ss((t - st['ta']) / 0.6) * (0.85 + 0.15 * math.sin(2 * math.pi * st['f'] * t + st['ph'])) * alpha_fn(st, x, y)
        if a <= 0.02: continue
        A = int(255 * min(1.0, a)); col = st['c']
        if st['gly']: gl.append((st, x, y, A)); continue
        r_ = st['s'] * K
        d.ellipse([x - r_ / 2, y - r_ / 2, x + r_ / 2, y + r_ / 2], fill=col + (A,))
        if st['s'] >= 2.6:     # 明るい星だけ短く細い光条
            L = (2.5 + 2 * a) * K
            d.line([(x - L, y), (x + L, y)], fill=col + (int(A * 0.3),), width=max(1, int(round(K)))); d.line([(x, y - L), (x, y + L)], fill=col + (int(A * 0.3),), width=max(1, int(round(K))))
    halo = lay.filter(ImageFilter.GaussianBlur(1.2 * K)); out = Image.alpha_composite(halo, lay)
    for st, x, y, A in gl:
        g = gtile(st['ch'], 8 * K, st['c'], A * 0.7).rotate(st['rot'], resample=Image.BICUBIC); out.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    return out

# ---------------------------------------------------------------- 各カット
def il1(t):
    """ティルトアップ＋引き。縦 2 画面の絵：Y 0〜1 が夜空、1〜2 が灰色の世界（境はぼかす）。灰色の空も時間で紺へ沈む"""
    u = ss((t - 227.7) / (234.0 - 227.7)); yc = 1.5 - 1.0 * u; z = 1.12 - 0.12 * ss((t - 227.7) / 7.1)
    ys = (np.arange(H)[:, None] - H / 2) / (H * z) + yc               # 画面の行 → 絵の Y
    night = np.array(SKY_TOP, float) * (1 - np.clip(ys, 0, 1)) + np.array(SKY_LOW, float) * np.clip(ys, 0, 1)
    gk = np.clip((ys - 0.75) / 0.6, 0, 1); gk = gk * gk * (3 - 2 * gk)
    gw = 1 - ss((t - 229.0) / 5.0) * 0.55                               # 灰の世界も少しずつ色を失った灰から紺へ
    grey = np.array(GREY_TOP, float) * gw + np.array(SKY_LOW, float) * (1 - gw)
    col = night * (1 - gk) + grey[None] * gk
    img = Image.fromarray(np.repeat(col[:, None, :], W, axis=1).clip(0, 255).astype(np.uint8)).convert('RGBA')
    def view(xs, ys_):
        return ((xs - 0.5) * W * z + W / 2, (ys_ - yc) * H * z + H / 2)
    pl = np.zeros((H, W, 4), np.uint8); yy, xx = np.mgrid[0:H, 0:W]; acc = np.zeros((H, W))
    for px_, py_, pr_ in PATCH:     # 星の領域の淡い青み（横長のやわらかい階調。輪郭を作らない）
        X, Y = view(px_, py_); acc += np.exp(-(((xx - X) / (pr_ * W * z * 1.1)) ** 2 + ((yy - Y) / (pr_ * H * z * 1.3)) ** 2))
    pl[..., 0], pl[..., 1], pl[..., 2] = 60, 80, 150; pl[..., 3] = (np.clip(acc, 0, 1) * 55 * (1 - 0.6 * u)).astype(np.uint8)
    img.alpha_composite(Image.fromarray(pl))
    img.alpha_composite(stars_layer(t, view))
    for r in RISE:      # 昇る字（1 字ずつ、まとめない）
        v = (t - r['t0']) / r['dur']
        if v < 0 or v > 1.15: continue
        e = 1 - (1 - min(v, 1.0)) ** 2.2                                # 速く昇って、着く前にゆるむ
        xs = r['x0'] + (r['st']['x'] - r['x0']) * e + r['sw'] * math.sin(r['wf'] * 6.28 * (t - r['t0']))
        ys_ = r['y0'] + (r['st']['y'] - r['y0']) * e
        x, y = view(xs, ys_)
        a = 220 * ss(v / 0.15) * (1 - ss((v - 0.9) / 0.25))
        if a < 3: continue
        s = r['s'] * K * z * (1 - 0.35 * e)
        g = gtile(r['ch'], s, r['c'], a).rotate(r['rot'] * (1 - e), resample=Image.BICUBIC)
        gl = g.filter(ImageFilter.GaussianBlur(1.0 * K)); img.alpha_composite(gl, (int(x - g.width / 2), int(y - g.height / 2)))
        img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    return img

HZ = None
def il2(t, F):
    """夜空の階調＋星（横へ流れる）＋山（透明背景）。地平の境は霞の帯でなじませる"""
    global HZ
    img = Image.fromarray(grad(H, SKY_TOP, (30, 42, 88)).astype(np.uint8)).convert('RGBA')
    pan = (t - T_IL2) / (T_IL3 - T_IL2) * 0.11                            # カメラの回り込み 7°（画角の約 0.11）だけ星が右へ
    img.alpha_composite(stars_layer(t, lambda xs, ys: ((xs + pan) % 1.0 * W, ys * 0.62 * H)))
    p = f'{MTD}/f_{F - MT0 + 1:04d}.png'
    if os.path.exists(p):
        m = Image.open(p).convert('RGBA')
        if m.size != (W, H): m = m.resize((W, H), Image.BICUBIC)
        if HZ is None:
            a = np.asarray(m)[..., 3]; cols = [c for c in list(range(0, int(30 * K))) + list(range(W - int(30 * K), W))]
            HZ = int(np.median([np.argmax(a[:, c] > 128) for c in cols]))
        a_ = np.asarray(m).copy(); lum_ = a_[..., :3].astype(float).mean(axis=2)     # 11-23：地平の際の床（暗い所だけ）を空へ溶かす
        yy_ = np.arange(H)[:, None]; fk = 1 - np.clip((yy_ - HZ + 3 * K) / (26 * K), 0, 1); fk = fk * fk * (3 - 2 * fk) * (yy_ >= HZ - 3 * K)
        a_[..., 3] = (a_[..., 3] * (1 - fk * (lum_ < 45))).astype(np.uint8); m = Image.fromarray(a_)
        img.alpha_composite(m)
        band = np.zeros((H, W, 4), np.uint8); yy = np.arange(H)[:, None]
        k = np.exp(-((yy - HZ) / (9 * K)) ** 2); band[..., 0], band[..., 1], band[..., 2] = 30, 40, 82; band[..., 3] = (k * 70).astype(np.uint8)
        img.alpha_composite(Image.fromarray(band))
    return img

BK = None
def back():
    global BK
    if BK is None:
        b = Image.open(BACK).convert('RGBA').resize((W, H), Image.BICUBIC); BK = b
    return BK
def il3(t):
    """IL-3〜5：夜空の前の後ろ姿の影＋逆光の縁。247.0 から星が外から消え、251 で空は黒、縁は 253.5 で消える"""
    dk = 1 - ss((t - T_OUT0) / (T_OUT1 - T_OUT0))                        # 空の明るさ（1→0）
    top = lerp((0, 0, 0), SKY_TOP, dk); low = lerp((0, 0, 0), (40, 58, 118), dk)
    img = Image.fromarray(grad(H, top, low).astype(np.uint8)).convert('RGBA')
    # 逆光：彼女の後ろ（胸から上の高さ）の空がゆるく明るい。横に広い楕円の階調（丸い光の玉にはしない）
    yy, xx = np.mgrid[0:H, 0:W]; g = np.exp(-(((xx - W * 0.5) / (W * 0.42)) ** 2 + ((yy - H * 0.55) / (H * 0.55)) ** 2))
    gl = np.zeros((H, W, 4), np.uint8); gl[..., 0], gl[..., 1], gl[..., 2] = 70, 100, 190; gl[..., 3] = (g * 150 * dk).astype(np.uint8)
    img.alpha_composite(Image.fromarray(gl))
    cx, cy, rmax = W / 2, H / 2, math.hypot(W / 2, H / 2)
    def a_fn(st, x, y):     # 外から消す：画面の隅（247.0）→ 中心（250.6）
        rn = min(1.0, math.hypot(x - cx, y - cy) / rmax); toff = T_OUT0 + 3.6 * (1 - rn)
        return 1 - ss((t - toff) / 0.45)
    z = 1.0 + 0.035 * ss((t - T_IL3) / (T_OUT1 - T_IL3))                  # ごく遅い寄り
    img.alpha_composite(stars_layer(t, lambda xs, ys: ((xs - 0.5) * W * 1.15 + W / 2, ys * H * 0.95), a_fn))
    b = back(); bw, bh = int(W * z), int(H * z); b = b.resize((bw, bh), Image.BICUBIC).crop(((bw - W) // 2, bh - H, (bw - W) // 2 + W, bh))   # 下端に合わせて寄る（頭は枠の中）
    al = np.asarray(b, float)[..., 3] / 255.0
    lum = (np.asarray(b, float)[..., :3] @ np.array((0.299, 0.587, 0.114))) / 255.0
    rk = 1.0 if t < T_OUT0 else (0.35 + 0.65 * (1 - ss((t - T_OUT0) / (T_OUT1 - T_OUT0)))) if t < T_OUT1 else 0.35 * (1 - ss((t - T_OUT1) / (T_RIM0 - T_OUT1)))
    sil = np.zeros((H, W, 4), float); base = np.array((7, 9, 20), float) * max(dk, rk / 0.35 * 0.5 if t >= T_OUT1 else dk)   # 影の地も空と一緒に黒へ
    sil[..., :3] = base[None, None] + lum[..., None] * np.array((10, 13, 26))[None, None] * dk     # 影の中にかすかな髪の筋
    sil[..., 3] = al * 255
    img.alpha_composite(Image.fromarray(sil.astype(np.uint8)))
    # 縁の光：影の内側 2〜3px（ぼかしたアルファとの差）。上ほど強い。空と一緒に細り、253.5 で消える
    A = Image.fromarray((al * 255).astype(np.uint8)); blur = np.asarray(A.filter(ImageFilter.GaussianBlur(2.2 * K)), float) / 255.0
    rim = np.clip((al - blur) * 2.6, 0, 1) * (0.55 + 0.45 * (1 - np.arange(H)[:, None] / H))
    rl = np.zeros((H, W, 4), np.uint8); rl[..., 0], rl[..., 1], rl[..., 2] = 196, 216, 255; rl[..., 3] = (rim * 255 * rk).astype(np.uint8)
    R = Image.fromarray(rl); img.alpha_composite(R.filter(ImageFilter.GaussianBlur(1.6 * K))); img.alpha_composite(R)
    return img

# ================================================================ v2（11-23 作者「山を直視しすぎると少し退屈。星空をカメラで回しながら写して、りりせの背中は一旦なし。
#   暗くしてからまた 1 サビの前みたいに彩りを立ち上らせて」）。IL2_VER=1 で v1（山・後ろ姿）に戻る
#   227.7〜234.8 IL-1 は v1 のまま（字が昇って星になる・ティルトアップで夜空が広がる）
#   234.8〜247.0 星空を 3D の天球で写す：カメラは見上げながら（25°→62°）横へ振り（0→48°）、ゆっくり回す（ロール 0→-30°）。前へも少し進むので、
#                近くに浮かぶ字の星（淡い青）だけ遠い星と違う速さで流れる（視差）。天の川の帯（細かい星＋粒のある淡い霞）を横切る。色は青と紺だけ
#   247.0〜249.8 星が画面の外側から消え、空は黒へ。カメラは止まっていく（4 小節の暗い所の頭）
#   250.0〜254.1 闇から彩り（琥珀を主に朱・淡い金、少しだけ桃・藤・水色）が全画面に立ち上る。灰の昔の句が闇に浮かび、そこから 1 字ずつ箔が剥がれて昇る＋下の縁の外からも昇る。
#                量は x² で増え（1 サビ前の rise_all の cresc と同じ形）、253.0 以降の箔は上の縁から抜ける。254.1 は満ちたところで 3S（闇から）へ切る
VER = os.environ.get('IL2_VER', '3')       # 11-23 v3 が既定。v2 は IL2_VER=2
T_X0, T_X1 = 234.8, 235.4               # IL-1 → 天球のつなぎ（同じ星が同じ所に写る。背景だけ溶かす）
T_M0, T_M1 = 234.8, 249.6               # カメラが動く間（初めと終わりはゆるむ）
T_D0, T_D1 = 247.0, 249.8               # 暗くなる間
CROLL = float(os.environ.get("IL2_ROLL", 28))     # ロール（度）。横振りと同じ向きに回して、空が回って見えるように
CR2 = (250.0, 254.05)                   # 彩りのクレッシェンド
# v3（11-23 作者「りりせの後ろ姿頭だけ入れるか？？見上げる姿、その周りをくるくる？立ち上る光はホワイトアウトするところまで」）：
#   234.8〜 カメラは見上げるりりせの頭の後ろを回り込む（tools/il2_back3.py の Blender のカメラの向きをそのまま天球にも使う＝回り込みと空の回りが一致）。
#   彼女は逆光の影（紺の地にかすかな髪の筋、縁だけ青白く光る）。247.0〜248.9 に星と一緒に空が黒へ、影の縁も細って消える。
#   彩りは 249.0 から（v2 より 1 秒早く）。252.0 から白が満ちて 254.0 で真っ白（3S の明転へ渡す）
BACK3 = os.environ.get('IL2_BACK', ROOT + '/out/work/il2/b3c')      # v3 は b3a（影だけ）、v3b は b3b（肩まで・74° 回る）
LOOK3 = os.environ.get('IL2_LOOK', 'lit')       # v3b：'lit'＝夜の光で照らす（帽子・リボン・三つ編み・髪の筋が読める）、'sil'＝v3 の影
if VER == '3':
    T_D0, T_D1 = 247.0, 248.9
    CR2 = (249.0, 254.1)
DSPAN = (T_D1 - T_D0) * 0.86            # 星が外から中へ消えていく長さ
FOC = (W / 2) / math.tan(math.radians(35))
P0 = 25.0
def rotm(yaw, pitch, roll):
    y, p, r = map(math.radians, (yaw, pitch, roll))
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), math.sin(p)], [0, -math.sin(p), math.cos(p)]])     # 正で見上げる
    Rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz
# 進み s(t)：速さの山形（1.6 秒で上がり、247.3 から 2.3 秒で下がる）を積分して 0→1
_TT = np.arange(T_M0, T_M1 + 0.001, 1 / 240)
_V = np.array([ss((x - T_M0) / 1.6) * (1 - ss((x - 247.3) / 2.3)) for x in _TT]); _S = np.cumsum(_V); _S /= _S[-1]
def cam_s(t): return float(np.interp(t, _TT, _S))
_QB = np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])      # Blender の世界（本人は −Y を向く）→ 天球の座標（北＝+Z）
_C3 = None
def cam3(t):
    global _C3
    if _C3 is None:
        js = json.load(open(BACK3 + '/cams.json')); _C3 = {int(k): v for k, v in js['cams'].items()}; _C3['lo'] = min(k for k in _C3 if isinstance(k, int)); _C3['hi'] = max(k for k in _C3 if isinstance(k, int))
    F = min(_C3['hi'], max(_C3['lo'], int(round(t * FPS)))); c = _C3[F]; M = np.array(c['R'])
    Rm = np.stack([_QB @ M[:, 0], _QB @ M[:, 1], -(_QB @ M[:, 2])], axis=1)
    P_ = _QB @ (np.array(c['pos']) - np.array(_C3[_C3['lo']]['pos'])) * 12.0       # 近くの字の星の視差だけに使う（12 倍）
    return Rm, P_
def cam(t):
    if VER == '3': return cam3(t)
    s = cam_s(t)
    return rotm(48 * s, P0 + 37 * s, CROLL * s), np.array([0.0, 5.0, 12.0]) * s
R0 = rotm(0, P0, 0)
def ray_of_screen(x, y, R=R0):
    c = np.array([(x - W / 2) / FOC, -(y - H / 2) / FOC, 1.0]); c /= np.linalg.norm(c); return R @ c
def il1_xy(xs, ys): return ((xs - 0.5) * W + W / 2, (ys - 0.5) * H + H / 2)       # IL-1 の 234.8 の見え方（yc=0.5, z=1）
# 星の天球：IL-1 の星はそのまま（234.8 に同じ所へ写る向き）、外は同じ密度で一様に足す。天の川の帯の細かい星も足す
r2 = random.Random(2311)
SV = []     # dict(d=向き, s, c, b, f, ph, ta, gly, ch, rot, near=False)
for st in STARS:
    d = ray_of_screen(*il1_xy(st['x'], st['y'])); SV.append(dict(st, d=d, near=False))
def _in0(d):
    c = R0.T @ d
    if c[2] <= 0.05: return False
    x, y = W / 2 + FOC * c[0] / c[2], H / 2 - FOC * c[1] / c[2]; return -8 * K < x < W + 8 * K and -8 * K < y < H + 8 * K
n_ = 0
while n_ < 2300:
    v = np.array([r2.gauss(0, 1) for _ in range(3)]); v /= np.linalg.norm(v)
    if v[1] < -0.05 or _in0(v): continue
    SV.append(dict(d=v, s=r2.choice((1.0, 1.0, 1.0, 1.0, 1.4, 1.4, 1.8, 2.6)), c=r2.choice(STARC), b=r2.uniform(0.35, 1.0), f=r2.uniform(0.2, 0.8), ph=r2.uniform(0, 6.3),
                   gly=r2.random() < 0.04, ch=r2.choice(POOL), ta=0.0, rot=r2.uniform(-20, 20), near=False)); n_ += 1
# 天の川：カメラの通り道の中ほどの向き m を含み、動く向きに直交する大円（カメラが帯を横切る）
_f0 = rotm(0, P0, 0) @ np.array([0, 0, 1.0]); _f1 = rotm(48, P0 + 37, 0) @ np.array([0, 0, 1.0])
_m = rotm(26, P0 + 21, 0) @ np.array([0, 0, 1.0]); _dv = _f1 - _f0
BN = _dv - _dv.dot(_m) * _m; BN /= np.linalg.norm(BN)                  # 帯の極
BE1 = _m; BE2 = np.cross(BN, BE1)
for i in range(2600):
    ph_ = r2.uniform(-math.pi, math.pi); off = r2.gauss(0, 0.07) * (1 if r2.random() < 0.8 else 2.2)
    v = math.cos(ph_) * BE1 + math.sin(ph_) * BE2 + off * BN; v /= np.linalg.norm(v)
    if v[1] < -0.05 or _in0(v): continue
    SV.append(dict(d=v, s=1.0, c=r2.choice(STARC[:4]), b=r2.uniform(0.18, 0.55), f=r2.uniform(0.2, 0.8), ph=r2.uniform(0, 6.3), gly=False, ch='', ta=0.0, rot=0.0, near=False, band=True))
# 近くに浮かぶ字の星（有限の距離。カメラが進むと遠い星と違う速さで流れる）。淡い青、小さく、丸いぼけにしない
NEAR = []
for i in range(400):
    P = np.array([r2.uniform(-40, 50), r2.uniform(2, 45), r2.uniform(-15, 60)])
    dd = np.linalg.norm(P - np.array([0, 2.5, 6.0]))
    if dd < 9 or dd > 55: continue
    NEAR.append(dict(P=P, gly=r2.random() < 0.45, ch=r2.choice(POOL), c=r2.choice(STARC[:4]), b=r2.uniform(0.3, 0.6), rot=r2.uniform(-25, 25), f=r2.uniform(0.2, 0.7), ph=r2.uniform(0, 6.3)))
SD = np.array([s['d'] for s in SV]); SS_ = np.array([s['s'] for s in SV]); SB = np.array([s['b'] for s in SV]); SC = np.array([s['c'] for s in SV], float)
SF = np.array([s['f'] for s in SV]); SPH = np.array([s['ph'] for s in SV]); STA = np.array([s['ta'] for s in SV]); SGL = np.array([bool(s['gly']) for s in SV])
# 画素ごとのカメラ空間の向き
_yy, _xx = np.mgrid[0:H, 0:W].astype(float)
_DC = np.stack([(_xx + 0.5 - W / 2) / FOC, -(_yy + 0.5 - H / 2) / FOC, np.ones_like(_xx)], -1); _DC /= np.linalg.norm(_DC, axis=-1, keepdims=True)
# 天の川の霞のきめ（帯の経度 × 帯からの離れ）。粒の細かい揺らぎ＋暗い筋。丸い玉にしない
def _smooth(a, sx, sy):
    from numpy.fft import fft2, ifft2, fftfreq
    ky = fftfreq(a.shape[0])[:, None]; kx = fftfreq(a.shape[1])[None]
    return np.real(ifft2(fft2(a) * np.exp(-2 * (math.pi ** 2) * ((kx * sx) ** 2 + (ky * sy) ** 2))))
_nr = np.random.default_rng(77)
BT = sum(_smooth(_nr.standard_normal((160, 1440)), sc_ * 2.2, sc_) * w_ for sc_, w_ in ((7, 0.8), (2.5, 0.7), (1.0, 0.5)))
BT = (BT - BT.mean()) / BT.std()
def band_tex(lon, b):           # lon∈[-π,π]、b∈[-0.4,0.4]（帯からの離れ）
    u = (lon + math.pi) / (2 * math.pi) * 1440; v = (b + 0.4) / 0.8 * 159
    u0 = np.floor(u).astype(int) % 1440; v0 = np.clip(np.floor(v).astype(int), 0, 158); fu = u - np.floor(u); fv = np.clip(v - v0, 0, 1)
    return (BT[v0, u0] * (1 - fu) * (1 - fv) + BT[v0, (u0 + 1) % 1440] * fu * (1 - fv) + BT[v0 + 1, u0] * (1 - fu) * fv + BT[v0 + 1, (u0 + 1) % 1440] * fu * fv)
def splat(acc, x, y, val, sig):
    """点を部分画素で置く（回してもちらつかない）。val：(N,3)、sig：(N,)"""
    ix = np.floor(x).astype(int); iy = np.floor(y).astype(int)
    for dy in (-1, 0, 1, 2):
        for dx in (-1, 0, 1, 2):
            px = ix + dx; py = iy + dy; ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
            w = np.exp(-(((px + 0.5 - x) ** 2 + (py + 0.5 - y) ** 2) / (2 * sig ** 2)))
            np.add.at(acc, (py[ok], px[ok]), val[ok] * w[ok, None])
def sky3d(t):
    R, Cp = cam(t)
    dk = 1 - ss((t - T_D0) / (T_D1 - T_D0))                               # 空の明るさ 1→0
    Dw = _DC @ R.T; el = np.arcsin(np.clip(Dw[..., 1], -1, 1))
    k = np.clip((H / 2 - FOC * np.tan(np.clip(el - math.radians(P0), -1.2, 1.2))) / H, -0.08, 1.25)
    k = np.maximum(k, 0.45 * (cam_s(t) if VER != '3' else ss((t - 234.8) / 12.0)))            # 見上げても暗く沈ませない（間奏は明るめの曲調）
    col = np.array(SKY_TOP, float) + (np.array(SKY_LOW, float) - np.array(SKY_TOP, float)) * k[..., None]
    # 天の川の霞
    bk = Dw @ BN; lon = np.arctan2(Dw @ BE2, Dw @ BE1)
    ba = ss((t - 235.4) / 2.5) * dk
    if ba > 0.001:
        hz = np.exp(-(bk / 0.10) ** 2) * np.clip(0.55 + 0.45 * band_tex(lon, np.clip(bk, -0.39, 0.39)), 0, 1.6)
        hz2 = np.exp(-(bk / 0.05) ** 2) * np.clip(0.4 + 0.6 * band_tex(lon * 1.0 + 1.3, np.clip(bk * 1.5, -0.39, 0.39)), 0, 1.6)
        col += (hz[..., None] * np.array((20, 28, 54)) + hz2[..., None] * np.array((18, 24, 42))) * ba
    col *= dk
    # 星（遠い：向きだけ）
    cs = SD @ R; ok = cs[:, 2] > 0.05
    x = W / 2 + FOC * cs[:, 0] / np.maximum(cs[:, 2], 1e-3); y = H / 2 - FOC * cs[:, 1] / np.maximum(cs[:, 2], 1e-3)
    ok &= (x > -6) & (x < W + 6) & (y > -6) & (y < H + 6) & (t >= STA)
    rn = np.clip(np.hypot(x - W / 2, y - H / 2) / math.hypot(W / 2, H / 2), 0, 1); toff = T_D0 + DSPAN * (1 - rn)      # 外から消す
    a = SB * np.clip((t - STA) / 0.6, 0, 1) * (0.85 + 0.15 * np.sin(2 * math.pi * SF * t + SPH)) * (1 - np.clip((t - toff) / 0.45, 0, 1))
    ok &= a > 0.02
    acc = np.zeros((H, W, 3))
    pt = ok & ~SGL
    sig = np.maximum(0.5, 0.32 * SS_[pt]); val = SC[pt] * (a[pt] * 1.6 * np.minimum(1.0, SS_[pt] / 1.4))[:, None]
    splat(acc, x[pt], y[pt], val, sig)
    big = pt & (SS_ >= 2.6)
    for L in (1.5, 2.5, 3.5):           # 明るい星だけ細い光条（画面に対して縦横）
        v_ = SC[big] * (a[big] * 0.28 * (1 - L / 4.5))[:, None]
        for ox, oy in ((L, 0), (-L, 0), (0, L), (0, -L)): splat(acc, x[big] + ox, y[big] + oy, v_, np.full(big.sum(), 0.5))
    # 近くの字の星
    roll = math.degrees(math.atan2(R[1, 0], R[1, 1]))
    nglyph = []
    for nd in NEAR:
        c_ = R.T @ (nd['P'] - Cp)
        if c_[2] < 1.0: continue
        xx_ = W / 2 + FOC * c_[0] / c_[2]; yy_ = H / 2 - FOC * c_[1] / c_[2]
        if not (-12 < xx_ < W + 12 and -12 < yy_ < H + 12): continue
        dist = float(np.linalg.norm(c_)); rn_ = min(1.0, math.hypot(xx_ - W / 2, yy_ - H / 2) / math.hypot(W / 2, H / 2))
        an = nd['b'] * ss((t - 235.0) / 1.5) * (0.85 + 0.15 * math.sin(6.28 * nd['f'] * t + nd['ph'])) * (1 - ss((t - (T_D0 + DSPAN * (1 - rn_))) / 0.45)) * min(1.0, 1.4 - dist / 55)
        if an < 0.03: continue
        if nd['gly']: nglyph.append((nd, xx_, yy_, an, dist))
        else: splat(acc, np.array([xx_]), np.array([yy_]), np.array([nd['c']], float) * an * 1.5, np.array([0.55]))
    # 星の光をほんの少しにじませる（1px 程度。丸いぼけにはしない）
    stl = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)); hal = np.asarray(stl.filter(ImageFilter.GaussianBlur(1.1 * K)), float)
    img = Image.fromarray(np.clip(col + acc + hal * 0.6, 0, 255).astype(np.uint8)).convert('RGBA')
    for i in np.where(ok & SGL)[0]:
        st = SV[i]; A = int(255 * min(1.0, a[i]) * 0.7)
        g = gtile(st['ch'], 8 * K, tuple(st['c']), A).rotate(st['rot'] - roll, resample=Image.BICUBIC); img.alpha_composite(g, (int(x[i] - g.width / 2), int(y[i] - g.height / 2)))
    for nd, xx_, yy_, an, dist in nglyph:
        s_ = max(6.0, min(11.0, 150 / dist)) * K
        g = gtile(nd['ch'], s_, tuple(nd['c']), int(255 * an)).rotate(nd['rot'] - roll, resample=Image.BICUBIC)
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(0.8 * K)), (int(xx_ - g.width / 2), int(yy_ - g.height / 2)))
        img.alpha_composite(g, (int(xx_ - g.width / 2), int(yy_ - g.height / 2)))
    # IL-1 の昇る字のうち、まだ着いていないもの（同じ向きへ写す）
    for r in RISE:
        v = (t - r['t0']) / r['dur']
        if v < 0 or v > 1.15: continue
        e = 1 - (1 - min(v, 1.0)) ** 2.2
        xs = r['x0'] + (r['st']['x'] - r['x0']) * e + r['sw'] * math.sin(r['wf'] * 6.28 * (t - r['t0'])); ys_ = r['y0'] + (r['st']['y'] - r['y0']) * e
        c_ = R.T @ ray_of_screen(*il1_xy(xs, ys_))
        if c_[2] <= 0.05: continue
        x_, y_ = W / 2 + FOC * c_[0] / c_[2], H / 2 - FOC * c_[1] / c_[2]
        a_ = 220 * ss(v / 0.15) * (1 - ss((v - 0.9) / 0.25))
        if a_ < 3: continue
        g = gtile(r['ch'], r['s'] * K * (1 - 0.35 * e), r['c'], a_).rotate(r['rot'] * (1 - e) - roll, resample=Image.BICUBIC)
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(1.0 * K)), (int(x_ - g.width / 2), int(y_ - g.height / 2))); img.alpha_composite(g, (int(x_ - g.width / 2), int(y_ - g.height / 2)))
    if VER == '3': img = her3(img, t, dk)
    return img
def her3(img, t, dk):
    """見上げるりりせの頭（Blender の透明背景の連番）を逆光の影にして重ねる。縁だけ青白く光り、空と一緒に暗くなる"""
    F = int(round(t * FPS)); p = f'{BACK3}/f_{F - 5635 + 1:04d}.png'
    if not os.path.exists(p): return img
    b = Image.open(p).convert('RGBA')
    if b.size != (W, H): b = b.resize((W, H), Image.BICUBIC)
    ar = np.asarray(b, float); al = ar[..., 3] / 255.0
    if al.max() < 0.01: return img
    lum = (ar[..., :3] @ np.array((0.299, 0.587, 0.114))) / 255.0
    sil = np.zeros((H, W, 4), float)
    if LOOK3 == 'lit':      # 空からのやわらかい明かり：トゥーンの色に夜の青を掛ける（空より暗く）。上ほど明るく、背中は暗がりへ沈む
        vg = (1.05 - 0.55 * (np.arange(H)[:, None] / H))[..., None]
        sil[..., :3] = ar[..., :3] * np.array((0.42, 0.50, 0.76))[None, None] * vg * dk
    else:
        sil[..., :3] = (np.array((9, 12, 28), float)[None, None] + lum[..., None] * np.array((16, 21, 42))[None, None]) * dk
    sil[..., 3] = al * 255
    img.alpha_composite(Image.fromarray(sil.astype(np.uint8)))
    A = Image.fromarray((al * 255).astype(np.uint8)); blur = np.asarray(A.filter(ImageFilter.GaussianBlur(2.0 * K)), float) / 255.0
    rim = np.clip((al - blur) * 2.6, 0, 1) * (0.55 + 0.45 * (1 - np.arange(H)[:, None] / H))
    rl = np.zeros((H, W, 4), np.uint8); rl[..., 0], rl[..., 1], rl[..., 2] = 196, 216, 255; rl[..., 3] = (rim * 255 * dk ** 1.3).astype(np.uint8)
    Rl = Image.fromarray(rl); img.alpha_composite(Rl.filter(ImageFilter.GaussianBlur(1.5 * K))); img.alpha_composite(Rl)
    return img

# ---------------------------------------------------------------- 彩りの立ち上り（250.0〜254.1）
rr = random.Random(2541)
PHR4 = [''.join(c for c in p if c.strip() and not c.isascii() and c not in '、。,.・…「」『』!?！？/／') for p in PHR]; PHR4 = [p for p in PHR4 if len(p) >= 4]
_pch = ''.join(PHR4); HIRA2 = [c for c in _pch if 'ぁ' <= c <= 'ゟ']; OTH2 = [c for c in _pch if not ('ぁ' <= c <= 'ゟ')]
def pchar2(): return rr.choice(HIRA2) if rr.random() < 0.8 else rr.choice(OTH2)
PCOL2 = [(255, 153, 61)] * 7 + [(255, 107, 51)] * 2 + [(255, 214, 133)] * 2 + [(255, 158, 168), (199, 168, 255), (140, 217, 255)]
def cp2(t): x = min(1.0, max(0.0, (t - CR2[0]) / (CR2[1] - CR2[0]))); return x * x
SRC2 = []        # 闇に浮かぶ灰の昔の句（升ごとに 1 句。全画面）
for gy in range(5):
    for gx in range(7):
        txt = rr.choice(PHR4)[:rr.randint(3, 5)]; sz = rr.uniform(7.5, 10.5) * K
        x0 = (gx + rr.uniform(0.1, 0.55)) / 7 * W; y0 = (gy + rr.uniform(0.2, 0.8)) / 5 * H
        chars = [dict(ch=c, x=x0 + j * sz * 1.1, y=y0 + rr.uniform(-1, 1) * K - j * 0.6 * K, s=sz * rr.uniform(0.92, 1.08), rot=rr.uniform(-9, 9), tp=1e9) for j, c in enumerate(txt)]
        SRC2.append(dict(t0=CR2[0] + 0.15 + 1.1 * rr.random(), chars=chars))
FOIL = []
STRAIGHT = VER == '3' and os.environ.get('IL2_STRAIGHT', '1') == '1'
KR = 460.0       # 満ちたときの 1 秒あたりの箔の数
for F in range(int(CR2[0] * FPS), FB):
    t = F / FPS; p = cp2(t); lam = KR * p / FPS; n = int(lam) + (1 if rr.random() < lam - int(lam) else 0)
    for _ in range(n):
        t0 = t + rr.random() / FPS; late = t0 > 253.0; dur = (rr.uniform(1.1, 1.9) if not late else rr.uniform(0.9, 1.3)) * (1.6 - 0.6 * p)
        dep = rr.uniform(0.85, 1.7); sz = 11.5 / dep * rr.uniform(1.0, 1.25) * K
        if rr.random() < 0.05: sz *= 1.6; dep = 0.6         # 手前のまれな大きめ
        pk = (0.75 if late else 0.6) * (0.55 + 0.45 * p)
        if rr.random() < 0.7:
            sg = rr.choice(SRC2)
            if t0 < sg['t0'] + 0.3: sg = min(SRC2, key=lambda q: q['t0'])
            c_ = rr.choice(sg['chars']); c_['tp'] = min(c_['tp'], t0); ch = c_['ch']; x0, y0 = c_['x'], c_['y']
            v1 = -0.15 * H if (late or rr.random() < 0.4) else y0 - rr.uniform(0.35, 0.9) * H
        else:
            ch = pchar2(); x0 = rr.uniform(-0.02, 1.02) * W; y0 = H * rr.uniform(1.04, 1.14); v1 = H * rr.uniform(-0.2, 0.0) if (late or rr.random() < 0.75) else H * rr.uniform(0.15, 0.45)
        if STRAIGHT:      # v3c（作者「立ち上る言葉がフラフラしすぎるからスッと登らせて」）：ほぼ真上へ。横の流れはごくわずか、傾きは一定、字ごとの差は速さで
            x1 = x0 + rr.uniform(-0.006, 0.006) * W; r_ = rr.uniform(-4, 4); r1_ = r_
        else:
            x1 = x0 + rr.uniform(-0.04, 0.04) * W; r_ = rr.uniform(-8, 8); r1_ = rr.uniform(-15, 15)
        FOIL.append(dict(t0=t0, t1=t0 + dur, ch=ch, x0=x0, y0=y0, x1=x1, y1=v1, s=sz, dep=dep, col=rr.choice(PCOL2), pk=pk, rot0=r_, rot1=r1_))
print('LOG il2v2 foils', len(FOIL), 'src', len(SRC2), file=sys.stderr)
_TC = {}
def tile2(ch, s, col):
    k_ = (ch, round(s * 2) / 2, col)
    if k_ not in _TC: _TC[k_] = gtile(ch, s, col, 255)
    return _TC[k_]
def with_a(g, a):
    g = g.copy(); g.putalpha(g.getchannel('A').point(lambda v: int(v * a))); return g
def rise2(t):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    oy = -6 * K * ss((t - CR2[0]) / 4.1)             # ごくゆっくり見上げる（全体が少し下へ）
    sl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for sg in SRC2:
        fa = ss((t - sg['t0']) / 0.7)
        if fa <= 0: continue
        for c in sg['chars']:
            if t >= c['tp'] + 0.15: col, a = (88, 90, 100), 0.30
            elif t >= c['tp']: col, a = (150, 132, 112), 0.42
            else: col, a = (128, 116, 104), 0.34
            g = with_a(tile2(c['ch'], c['s'], col), a * fa).rotate(c['rot'], resample=Image.BICUBIC)
            sl.alpha_composite(g, (int(c['x'] - g.width / 2), int(c['y'] - oy * 0 + oy - g.height / 2)))
    img.alpha_composite(sl)
    fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for f in FOIL:
        if not (f['t0'] <= t < f['t1']): continue
        q = (t - f['t0']) / (f['t1'] - f['t0']); e = (0.35 * q + 0.65 * q * q) if STRAIGHT else (0.5 * q + 0.5 * q * q)      # スッと：なめらかに加速
        x = f['x0'] + (f['x1'] - f['x0']) * e; y = f['y0'] + (f['y1'] - f['y0']) * e + oy
        a = f['pk'] * (ss((t - f['t0']) / 0.15)) * (1 - 0.2 * q) * (1 - ss((t - (f['t1'] - 0.2)) / 0.2))
        if a < 0.01: continue
        g = tile2(f['ch'], f['s'], f['col'])
        sc = 1 + 0.15 * q
        sq = 1.0 if STRAIGHT else (1 - 0.12 * abs(math.sin(q * 3)))      # v3c：めくれ（横の伸び縮み）はやめる
        g = g.resize((max(2, int(g.width * sc * sq)), max(2, int(g.height * sc))), Image.BICUBIC)
        g = with_a(g, a).rotate(f['rot0'] + (f['rot1'] - f['rot0']) * q, resample=Image.BICUBIC)
        (fr if f['dep'] < 0.7 else fl).alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    glow = fl.filter(ImageFilter.GaussianBlur(2.2 * K))
    img.alpha_composite(glow); img.alpha_composite(glow); img.alpha_composite(fl)
    if fr.getbbox(): img.alpha_composite(fr.filter(ImageFilter.GaussianBlur(1.3 * K))); img.alpha_composite(fr.filter(ImageFilter.GaussianBlur(0.6 * K)))
    if VER == '3':      # ホワイトアウト：252.0 から光が満ちる（字の光のにじみが広がり、地が暖かい白へ）。254.0 で真っ白。急に跳ばない（毎コマ単調に増える）
        w = (ss((t - 251.6) / 2.45) ** 1.2) if STRAIGHT else (ss((t - 252.0) / 2.0) ** 1.5)      # 地の白（遅れて満ちる）。v3c は早めに金へ
        g0 = ss((t - 250.8) / 3.0) ** 1.5               # 字の光のにじみ（先に字のまわりから明るくなる）
        if g0 > 0:
            fa = np.asarray(fl, float); fpm = fa[..., :3] * fa[..., 3:4] / 255.0
            fim = Image.fromarray(fpm.clip(0, 255).astype(np.uint8))
            # v3b：光は字の形のまま太らせる（最大値フィルタで字画を太らせてから細いぼかし）。広いぼかしは使わない（丸い玉になる）
            b1 = np.asarray(fim.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.7 * K)), float)
            b2 = np.asarray(fim.filter(ImageFilter.GaussianBlur(1.6 * K)), float)
            a_ = np.asarray(img.convert('RGB'), float)
            a_ = a_ + (b1 * 1.1 + b2 * 0.9) * g0
            # 地：暖色から白へ（色ごとに立ち上がりを変える：赤が先、青が後）。灰色を通らない
            if STRAIGHT:     # v3c：地は下から金の光が満ちてくる（明るい金→白。暗い茶色の面を作らない）
                yn = (np.arange(H)[:, None] / H)
                Lm = np.clip((w * 2.0 - (1 - yn) * 1.0) / 0.8, 0, 1); Lm = Lm * Lm * (3 - 2 * Lm)
                gc = np.array((255, 200, 112), float) + (np.array((255, 249, 238), float) - np.array((255, 200, 112), float)) * (w ** 1.5)
                gr = (Lm[..., None] * gc[None, None] * (0.35 + 0.65 * w)) * np.ones((1, W, 1))
            else:
                gr = 255.0 * np.array((w ** 0.45, w ** 0.75, w ** 1.3))[None, None]
            a_ = 255 - (255 - a_.clip(0, 255)) * (255 - gr) / 255      # スクリーン：字は地より明るいまま
            a_ = a_ + (np.array((255, 249, 238)) - a_) * (w ** 3)
            img = Image.fromarray(a_.clip(0, 255).astype(np.uint8)).convert('RGBA')
    return img

def frame2(F):
    t = F / FPS
    if t < T_X0: return il1(t)
    if t < T_X1:
        k_ = ss((t - T_X0) / (T_X1 - T_X0)); return Image.blend(il1(t), sky3d(t), k_)
    if t < CR2[0]: return sky3d(t)
    return rise2(t)

def frame(F):
    t = F / FPS
    if VER != '1': return frame2(F)
    if t < T_IL2: return il1(t)
    if t < T_IL3: return il2(t, F)
    return il3(t)

if __name__ == '__main__':
    mode = sys.argv[1]
    if len(sys.argv) > 4 or (mode == 'frames' and len(sys.argv) > 3): MTD = sys.argv[-1]
    if mode == 'stills':
        out = sys.argv[2]; os.makedirs(out, exist_ok=True)
        for F in [int(x) for x in sys.argv[3].split(',')]:
            frame(F).convert('RGB').save(f'{out}/il_{F}_{F / FPS:.2f}.png')
    else:
        outp = sys.argv[2]
        P = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', outp], stdin=subprocess.PIPE)
        for F in range(FA, FB):
            P.stdin.write(frame(F).convert('RGB').tobytes())
            if F % 120 == 0: print('F', F, round(F / FPS, 2), flush=True)
        P.stdin.close(); P.wait(); print('done', outp)
