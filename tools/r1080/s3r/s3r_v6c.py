"""[r1080 11-26] tools/sabi3_v6c_end_comp.py の倍率版（S3R_W＝画の幅、既定 480＝元と同じ画素。R＝W/480 で画素の値を伸ばす）。元は変えない。
[v6c_end 11-25] tools/sabi3_v6b_full_comp.py の複製（元は変えない）。1A' の終わり（docs/ending_1ar_plan_v2.md、作者 11-25）用の違いは 2 つだけ：
  1. 1A' の行の字（283.3〜）は歌っている字も白（琥珀・金を抜く：RGB の最大値の無彩色）。作者 11-25「ok」（1A' は色なし）。
  2. 290.55〜291.0 の通しの仮置き（pa_full_v29）への混ぜをしない（291.0 から先は scenes/ending_1ar_ab.py の世界に続く）。
  環境は v6b_full と同じ（S5_V6=1 S5_V6B=1 …）、出力先 S5_OUTF だけ新しい名前にする。
（元の説明）[v6b_full 11-25] tools/sabi3_v5_comp.py の複製（元は変えない）。違いは叩きつけの閃きの強さだけ：
  元（v6b）は 白→暗→顔 の暗転のコマを 0.45 倍（半分の暗さ）、閃きのコマの薄い所を 0.4 倍にしていた。ここでは両方とも 1S と同じ元の強さ（1.0）。
  作者の判断材料（out/conte/decide_1125/7_slam_compare.mp4）用。
3S v5 の 2D（480×270、通しの F6098〜6985＝254.04〜291.00）。tools/sabi3_v5.py の層（out/work/sabi_conte/s3v5_A・s3v5_B）から。
前半（〜268.58）：褪せた空（tools/sabi3_v3_boards.py faded_sky、許可の 1_first_half_world と同じ）＋人物（眉 0.5、縁の色）＋行の字＋叩きつけ（s3v3slam）
      ＋叩きつけの字のまわりの強い色（作者「色は歌えよ！の歌詞の周りには強めに入れてほしい」：字の形の色のにじみと、字の形のずれた色の残像）。
      行の字は叩きつけが出ている間は出さない（消えてから 0.15 秒で出す）。入りは間奏の白（il16a の最後のコマの色）から、顔のまわりから先に晴れる。
後半（268.63〜）：空と地（tools/sabi3_v4_boards.py sky を直したもの：色のもやは丸くせず横に流れる帯）＋人物だけの層（2D の色の光・逆光の影）＋3D の字（人物は抜き）
      ＋色の字の光のにじみ（字の形、小さく）＋行の字。1A' の頭は灰の世界、零れゆく で下へ、290.55〜291.0 で通しの仮置き（pa_full_v29）へ混ぜる。
usage: uv run --with pillow --with numpy --with matplotlib python3 tools/sabi3_v5_comp.py frames [Fa Fb] | one F | mux | sheets | gaze | spikes | flicker"""
import json, math, os, random, subprocess, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W = int(os.environ.get('S3R_W', '480')); H = W * 9 // 16; FPS = 24; R = W / 480.0      # r1080：倍率
def RI(v): return max(1, int(round(v * R)))      # 画素の整数（R=1 で元の値）
def MF(k): return 2 * int(round((k - 1) / 2 * R)) + 1      # Min/MaxFilter の大きさ（R=1 で元の値）
F0, F1, FCUT = 6098, int(os.environ.get('S5_F1', 6985)), 6448
FOFF = 6049
def tF(F): return (F - 1) / FPS
SRC_A = os.environ.get('S5_A', 'out/work/sabi_conte/s3v5_A/conte'); SRC_B = os.environ.get('S5_B', 'out/work/sabi_conte/s3v5_B/conte')
OUTF = os.environ.get('S5_OUTF', 'out/work/sabi3_v5/comp'); OD = os.environ.get('S5_OD', 'out/conte/sabi3/v5'); MP4 = os.environ.get('S5_MP4', 's3_v5.mp4')
BASE_MP4 = 'out/tests/pa_full_v29_rough_2s14.mp4'; BASE_DIR = 'out/work/sabi3_v5/base'
IL_LAST = 'out/work/il2c/il16a/F_6097.png'
FONT = os.environ['LM_FONT_LABEL']
import sabi3_v3_boards as V3B
import sabi3_v4_boards as V4B
DC = V3B.DC
PAL = [(255, 158, 77), (255, 209, 140), (255, 115, 92), (237, 102, 148), (199, 122, 242), (115, 153, 255), (71, 204, 204), (140, 224, 140)]
if os.environ.get('S5_V6'):      # v6（作者 11-25）：色の組は 1S の 4 色＋2S の声の 3 色＋淡い金だけ（新しい緑・紫なし）
    PAL = [(255, 170, 84), (236, 104, 140), (60, 170, 176), (255, 214, 150), (96, 214, 255), (120, 236, 220), (172, 172, 255), (255, 214, 150)]
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

PROJ = {}
for d in (SRC_A, SRC_B):
    p = d + '/proj_anim.json'
    if os.path.exists(p):
        for k, v in json.load(open(p)).items(): PROJ[int(k) + FOFF] = v
def pj(F): return PROJ.get(F)

# ------------------------------------------------------------ 白（間奏の終わり）
WHITE = tuple(int(x) for x in np.asarray(Image.open(IL_LAST).convert('RGB')).reshape(-1, 3).mean(0)) if os.path.exists(IL_LAST) else (255, 249, 238)

# ------------------------------------------------------------ 前半の褪せた空（v3 の faded_sky と同じ地・帯・灰の言葉。星だけ作り直す：
#   作者（間奏）「星空とわかる感じで、わざとらしくなく」→ 丸い小さな点（ガウスで副画素に置く）、大きさ・明るさは暗い星が多く明るい星が少ない分布、
#   色は白〜わずかに青・橙、帯への寄りは弱く広く（固まりを作らない）。瞬きはしない（明滅の跳びを作らない）
_STARS = None
def stars_layer():
    global _STARS
    if _STARS is not None: return _STARS
    rng = np.random.default_rng(4242); n = 1100
    x = rng.uniform(0, W, n); inb = rng.random(n) < 0.30
    y = np.where(inb, np.array([DC.band_y(v) for v in x]) + rng.normal(0, 34, n), rng.uniform(0, H, n))
    mag = rng.pareto(2.2, n); b = np.clip(0.10 + 0.16 * mag, 0.10, 1.0)          # 暗い星が多い
    sg = np.clip(0.42 + 0.20 * b, 0.42, 0.62)                                      # 明るい星ほどわずかに大きい
    tint = rng.choice(3, n, p=[0.7, 0.18, 0.12]); TC = np.array([(1.0, 1.0, 1.0), (0.86, 0.92, 1.0), (1.0, 0.90, 0.78)])
    acc = np.zeros((H, W, 3)); yy, xx = np.mgrid[-3:4, -3:4]
    for i in range(n):
        cx, cy = int(round(x[i])), int(round(y[i]))
        if not (3 <= cx < W - 3 and 3 <= cy < H - 3): continue
        g = np.exp(-((xx + cx - x[i]) ** 2 + (yy + cy - y[i]) ** 2) / (2 * sg[i] ** 2)); g = g / g.max()
        acc[cy - 3:cy + 4, cx - 3:cx + 4] += g[..., None] * TC[tint[i]] * b[i] * 205
    _STARS = acc; return acc
def faded_sky5(t):
    g = np.linspace(0, 1, H)[:, None] ** 1.3
    top, bot = np.array((12, 14, 24.)), np.array((40, 42, 54.))
    img = (top + (bot - top) * g[..., None]) * np.ones((1, W, 1))
    a = 0.22 * DC.BM[..., None]
    img = img * (1 - a) + np.array((118, 124, 142.))[None, None, :] * a
    img = img + stars_layer() * (1 - img / 255)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    r = random.Random(5)
    for i in range(1400):
        r.uniform(0, W); _ = r.gauss(0, 20) if r.random() < 0.5 else r.uniform(0, H); r.uniform(0.15, 0.55)      # v3 と同じ乱数の並び（灰の言葉の置き場を同じに）
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SB = V3B.SB; GREY = V3B.GREY
    for i in range(26):
        ph = SB.PHR[r.randrange(len(SB.PHR))][:6]; x = r.uniform(10, W - 40); y = (r.uniform(-40, H) + 14 * (t - 254)) % (H + 40) - 20
        lay_ = SB.phrase_layout(x, y, r.uniform(6, 8), ph, r, spread=0.8, ang=r.uniform(-0.3, 0.3) + math.pi / 2 * (r.random() < 0.3))
        SB.draw_phrase(gl, lay_, GREY, int(r.uniform(70, 140)))
        for ch, px, py, ss_, rot in lay_[:2]:
            ImageDraw.Draw(gl).line([(px, py - 2), (px, py - 10)], fill=GREY + (40,), width=1)
    im.alpha_composite(gl)
    lit_places(im, t)
    return im

# 11-25 作者「歌えよ！語れよ！でそれぞれ一個ずつ（色が）ついて、それ以降たくさん」：褪せた前半の世界で、歌えよ！255.0 に 1 か所、語れよ！262.06 にもう 1 か所、
#   灰の言葉の句がその場で色に灯り、色だけが小さい光の点になってまっすぐ上へ剥がれる（字は動かない・揺らさない）。場所は画の奥（帯の上）
LIT = [dict(t0=255.0, x=0.88, y=0.52, col=0, ph='忘れた言葉', seed=31), dict(t0=262.06, x=0.10, y=0.56, col=4, ph='消えない声', seed=37)]
def lit_places(im, t):
    SB = V3B.SB
    for L_ in LIT:
        age = t - L_['t0']
        if age < 0: continue
        r = random.Random(L_['seed']); x, y = L_['x'] * W, L_['y'] * H
        lay_ = SB.phrase_layout(x, y, 10.0, L_['ph'], r, spread=0.5, ang=0.0)
        k = sm(age / 0.25)
        c = np.array(PAL[L_['col']], float); g = np.array(V3B.GREY, float)
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SB.draw_phrase(glow, lay_, tuple(int(v) for v in (g + (c - g) * k)), int(150 + 90 * k))
        hal = glow.filter(ImageFilter.GaussianBlur(2.5)); hal.putalpha(hal.split()[3].point(lambda v: min(255, int(v * 1.6 * k))))
        im.alpha_composite(hal); im.alpha_composite(glow)
        d = ImageDraw.Draw(im); rr = random.Random(L_['seed'] + 1)
        for i in range(10):      # 剥がれた彩りの字：句の字から生まれて、まっすぐ上へ、遅くなり、すぐ褪せる
            ch, px, py, ss_, rot = lay_[rr.randrange(len(lay_))]
            tb = rr.uniform(0.0, 9.0); hm = rr.uniform(40, 110); tau = rr.uniform(1.0, 2.2); px = px + rr.uniform(-3, 3)
            a_ = age - tb
            if a_ < 0 or a_ > 3.5 * tau: continue
            yy = py - hm * (1 - math.exp(-a_ / tau)); A = int(220 * sm(a_ / 0.2) * (1 - sm((a_ - 0.8 * tau) / (1.2 * tau))))
            cc = PAL[(L_['col'] + rr.randrange(3)) % 8]
            # 11-25 作者「剥がれた彩りとしての文字は登っていいんだよ、すぐ褪せるし」：光の点ではなく、その字の形の色が剥がれてまっすぐ昇り、すぐ褪せる
            g = DC.tile(ch, 7, cc).copy(); g.putalpha(g.split()[3].point(lambda v, A=A: int(v * A / 255)))
            im.alpha_composite(g, (int(px - g.width / 2), int(yy - g.height / 2)))

# ------------------------------------------------------------ 前半の人物
def body_A(F):
    f = F - FOFF; ch = Image.open(f'{SRC_A}/f_{f:04d}.png').convert('RGBA'); a_ = ch.split()[3]
    bp = f'{SRC_A}/b_{f:04d}.png'
    if os.path.exists(bp):
        br = Image.open(bp).convert('RGBA'); br.putalpha(ImageChops.multiply(br.split()[3].point(lambda v: int(v * 0.5)), a_)); ch = Image.alpha_composite(ch, br)
    if not os.environ.get('S5_NOTINT'):      # 11-25 作者「人物の明るさも揃えましょう…原則１番で使ってた宵闇の色」：1S と同じ掛け算（tools/sabi_2d.py char_img の TINT）、縁の色の足しはやめる
        return tint(ch), a_
    edge = ImageChops.subtract(a_, a_.filter(ImageFilter.MinFilter(5))).filter(ImageFilter.GaussianBlur(1))
    gx = Image.linear_gradient('L').rotate(90).resize((W, H))
    for col, m in (((255, 176, 110), ImageChops.invert(gx)), ((90, 200, 200), gx)):
        mm = ImageChops.multiply(ImageChops.multiply(edge, m), a_).point(lambda v: int(v * 0.4))
        wl = Image.new('RGBA', (W, H), col + (0,)); wl.putalpha(mm); ch = Image.alpha_composite(ch, wl)
    return ch, a_
TINT = (0.66, 0.70, 0.84)
def tint(ch):
    if os.environ.get('S5_NOTINT'): return ch
    r_, g_, b_, a_ = ch.split()
    return Image.merge('RGBA', (r_.point(lambda v: v * TINT[0]), g_.point(lambda v: v * TINT[1]), b_.point(lambda v: v * TINT[2]), a_))

def P2(r, k): return (r[k]['uv'][0] * W, r[k]['uv'][1] * H)
def inframe(r, k, m=0.0): u, v, z = r[k]['uv']; return z > 0 and -m <= u <= 1 + m and -m <= v <= 1 + m
def fbox(r, pk=0.55):
    ks = [k for k in ('eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow') if inframe(r, k, 0.3)]
    if len(ks) < 2: return None
    qs = [P2(r, k) for k in ks]; L = max(12 * R, abs(P2(r, 'chin')[1] - P2(r, 'brow')[1])); pad = pk * L
    return (min(q[0] for q in qs) - pad, min(q[1] for q in qs) - pad, max(q[0] for q in qs) + pad, max(q[1] for q in qs) + pad)
def hbox(r, pad=10):
    pad = pad * R
    ks = [k for k in ('wristL', 'wristR', 'tipL', 'tipR') if inframe(r, k)]
    if not ks: return None
    qs = [P2(r, k) for k in ks]
    return (min(q[0] for q in qs) - pad, min(q[1] for q in qs) - pad, max(q[0] for q in qs) + pad, max(q[1] for q in qs) + pad)

# ------------------------------------------------------------ 字の層
def lay(name, kind, t, t0=250.0, _depth=0):
    f = int(round((t - t0) * 24)) + 1
    q = f'out/work/{name}/{kind}/f_{f:04d}.png'
    if not os.path.exists(q): return None
    im = Image.open(q).convert('RGBA')
    if kind == 'text' and 'lines' in name:
        a = im.split()[3]; im.putalpha(ImageChops.multiply(a, a.point(lambda v: 255 if v > 40 else int(v * 6))))
    if kind == 'ghost':
        a = im.split()[3]; im.putalpha(a.point(lambda v: 0 if v < 12 else v))
    if 'slam' not in name and _depth < 3:      # 行の層に 1 コマだけ残る大きな板（叩きつけの閃きの残り、画の 1 割以上）→ 前のコマの層を使う
        cov = np.asarray(im.split()[3]).astype(float).mean() / 255
        if cov > 0.08: return lay(name, kind, t - 1 / 24, t0, _depth + 1)
    return im
LINES_DIR = os.environ.get('S5_LINES', 'sabi3_v5/lines'); LINES3 = LINES_DIR + '/s3d1lines2-slam_shatter_x2'; SLAM = os.environ.get('S5_SLAM', 'sabi_words/s3v3slam-onlybig_slam_shatter_x2'); LINES1AR = LINES_DIR + '/pa_fuwa2_full3'      # 行は tools/sabi3_v5_lines.py で落ちる字を真下へ置き直した層
def whiten(im):
    """v6c：1A' の行の字を無彩色に（歌っている字の琥珀・金も白）。明るさは RGB の最大値"""
    if im is None: return None
    a = np.asarray(im).copy(); mx = a[..., :3].max(-1); a[..., 0] = mx; a[..., 1] = mx; a[..., 2] = mx
    return Image.fromarray(a, 'RGBA')
def line_layers(t):
    if t < 283.3: return [(k, lay(LINES3, k, t)) for k in ('ghost', 'text')]
    return [(k, whiten(lay(LINES1AR, k, t, 253.6))) for k in ('ghost', 'text')]
_line_layers0 = line_layers
def line_layers(t):      # v5b：さらさら〜零れど（268.6〜276.2）は剥がれた膜の層（ghost）を出さない（行が重なって読めなくなる）。1 行ずつ
    return [(k, im) for k, im in _line_layers0(t) if k != 'ghost']      # v5b：剥がれた膜の層（ghost）は 3S・1A' の全部で出さない（2S と同じ、1 行ずつ）
SLAM_ON = [(254.90, 256.72), (261.90, 263.97)]       # 叩きつけの字が出ている間（層の alpha から）
def line_gate(t):
    g = 1.0
    for a, b in SLAM_ON:
        if a - 0.1 <= t < b: g = 0.0
        elif b <= t < b + 0.15: g = min(g, (t - b) / 0.15)
    return g

# カット（行の置き場は カットの中で一定）。want＝行の中心の希望（画の割合）
CUTB = [(254.00, (0.80, 0.80)), (261.77, (0.20, 0.80)), (268.60, (0.22, 0.42)), (270.88, (0.30, 0.22)), (272.65, (0.70, 0.22)), (274.41, (0.72, 0.20)),
        (276.18, (0.50, 0.13)), (280.29, (0.74, 0.76)), (283.82, (0.74, 0.30)), (286.80, (0.30, 0.22)), (291.1, None)]
XF = {}
def cut_ix(t): return max(i for i in range(len(CUTB) - 1) if t >= CUTB[i][0] - 1e-6)
def line_xf(ci):
    if ci in XF: return XF[ci]
    ta, tb_ = CUTB[ci][0], CUTB[ci + 1][0]; tb = None; av = []
    Fa, Fb = int(round(ta * 24)) + 1, min(F1, int(round(tb_ * 24)))
    for F in range(Fa, Fb + 1, 3):
        t = tF(F)
        for kind, im in line_layers(t):
            bb_ = im.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox() if im is not None else None
            if bb_ and kind == 'text' and (F - Fa) < 36: tb = bb_ if tb is None else (min(tb[0], bb_[0]), min(tb[1], bb_[1]), max(tb[2], bb_[2]), max(tb[3], bb_[3]))
        r = pj(F)
        if r:
            for b in (fbox(r, 0.30), hbox(r)):
                if b: av.append(b)
    if tb is None: XF[ci] = None; return None
    x0, y0, x1, y1 = tb; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; want = (CUTB[ci][1][0] * W, CUTB[ci][1][1] * H); best = None
    def hit(a0, a1, b0, b1): return any(not (a1 < q[0] or a0 > q[2] or b1 < q[1] or b0 > q[3]) for q in av)
    for s_ in (1.0, 0.85, 0.72, 0.6, 0.5):
        for tx in range(20, W - 19, 6):
            for ty in range(14, H - 13, 6):
                hw_, hh = (x1 - x0) * s_ / 2, (y1 - y0) * s_ / 2
                a0, a1, b0, b1 = tx - hw_, tx + hw_, ty - hh, ty + hh
                if a0 < 4 or a1 > W - 4 or b0 < 3 or b1 > H - 3 or hit(a0, a1, b0, b1): continue
                cst = abs(tx - want[0]) + abs(ty - want[1]) * 1.3 + 200 * (1 - s_)
                if best is None or cst < best[0]: best = (cst, tx, ty, s_)
    XF[ci] = None if not best else (cx, cy) + best[1:]
    print('LOG line_xf', ci, XF[ci], 'text', tb, 'avoid', len(av), flush=True)
    return XF[ci]

_SPR = {}
def sprites(name, t0):
    if name not in _SPR:
        p = f'out/work/{name}/text/sprites/sprites.json'
        _SPR[name] = [dict(s_, t0=t0, im=Image.open(f'out/work/{name}/text/sprites/s_{s_["id"]:04d}.png').convert('RGBA')) for s_ in json.load(open(p))] if os.path.exists(p) else []
        if name == LINES1AR:      # v6c：1A' の落ちる字も白
            for s_ in _SPR[name]: s_['im'] = whiten(s_['im'])
    return _SPR[name]
def put_falls(img, t, alpha=1.0):
    """v6（作者 11-25「歌詞の落ち方、全編下に落ちるで、ただし二行目で消さなくていいよ下まで落として」）：行の層から外した落ちる字を、
       落ち始めのカットの置き換え（XF）を掛けた画の座標で、回さず横に動かさず画の下の縁まで真下へ描く（速さ：480 の層で 29 コマで 335 px）"""
    if alpha <= 0.01 or not os.environ.get('S5_V6'): return
    for name, t0 in ((LINES3, 250.0), (LINES1AR, 253.6)):
        f = (t - t0) * 24 + 1
        for sp in sprites(name, t0):
            n = f - sp['f0']
            if n <= 0: continue
            d = 335.0 * R * (n / 29.0) ** 2
            ts = t0 + (sp['f0'] - 1) / 24; xf = line_xf(cut_ix(ts))
            cx, cy, tx, ty, s_ = xf if xf else (0, 0, 0, 0, 1.0)
            X = s_ * (sp['x0'] - cx) + tx; Y = s_ * (sp['y0'] + d - cy) + ty
            if Y >= H: continue
            g = sp['im'] if s_ == 1.0 else sp['im'].resize((max(1, int(round(sp['im'].width * s_))), max(1, int(round(sp['im'].height * s_)))), Image.LANCZOS)
            if alpha < 1: g = g.copy(); g.putalpha(g.split()[3].point(lambda v: int(v * alpha)))
            L_ = Image.new('RGBA', (W, H), (0, 0, 0, 0)); L_.paste(g, (int(round(X)), int(round(Y)))); img.alpha_composite(L_)

def put_lines(img, t, alpha=1.0):
    put_falls(img, t, alpha)
    if alpha <= 0.01: return
    xf = line_xf(cut_ix(t))
    for kind, im in line_layers(t):
        if im is None: continue
        if xf:
            cx, cy, tx, ty, s_ = xf
            im = im.transform((W, H), Image.AFFINE, (1 / s_, 0, cx - tx / s_, 0, 1 / s_, cy - ty / s_), resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
        if alpha < 1: im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
        if kind == 'text':
            sh = Image.new('RGBA', (W, H), (8, 9, 14, 0)); sh.putalpha(im.split()[3].point(lambda v: int(v * 0.7)).filter(ImageFilter.GaussianBlur(4 * R))); img.alpha_composite(sh)
        img.alpha_composite(im)

# ------------------------------------------------------------ 叩きつけのまわりの色（字の形）
XX = np.linspace(0, 1, W)[None, :]
def hue_field(t, ph=0.0):
    """横に移ろう 5 色（琥珀・薔薇・菫・青・青緑）。字ごとに違う色が乗る"""
    cols = np.array([PAL[0], PAL[1], PAL[4], PAL[6], PAL[2]] if os.environ.get('S5_V6') else [PAL[0], PAL[3], PAL[4], PAL[5], PAL[6]], float)
    u = (XX * 2.2 + 0.35 * t + ph) % 1.0 * 5
    i0 = np.floor(u).astype(int) % 5; i1 = (i0 + 1) % 5; k = (u - np.floor(u))[..., None]
    return (cols[i0] * (1 - k) + cols[i1] * k) * np.ones((H, 1, 1))
def slam_colour(img, sl, t, face, ramp=1.0):
    a = np.asarray(sl.split()[3]).astype(float) / 255.0
    if a.max() < 0.02 or a.mean() > 0.35: return      # 叩きつけの閃きのコマ（画の 1/3 以上）には色をかけない
    halo = np.zeros((H, W)); src = sl.split()[3]
    for r_, w_ in ((2, 1.3), (6, 1.2), (13, 0.8)):
        halo += np.asarray(src.filter(ImageFilter.GaussianBlur(r_ * R))).astype(float) / 255.0 * w_
    halo = np.clip(halo * 1.6 - a * 1.2, 0, 1)
    # 字の形のずれた残像（外へ 3〜6% 大きく、色をずらす）
    ech = np.zeros((H, W, 3)); fx, fy = (face[0] + face[2]) / 2 if face else W / 2, (face[1] + face[3]) / 2 if face else H / 2
    for sc, ph, w_ in ((1.045, 0.33, 1.25), (1.09, 0.66, 0.9)):
        e = src.transform((W, H), Image.AFFINE, (1 / sc, 0, fx - fx / sc, 0, 1 / sc, fy - fy / sc), resample=Image.BICUBIC)
        ea = np.asarray(e.filter(ImageFilter.GaussianBlur(1.2 * R))).astype(float) / 255.0 * (1 - a)
        ech += hue_field(t, ph) * ea[..., None] * w_
    col = (hue_field(t) * halo[..., None] + ech) * ramp
    if face:      # 目にはかけない（顔の上は弱く）
        m = np.ones((H, W)); x0, y0, x1, y1 = [int(v) for v in face]
        yy, xx = np.mgrid[0:H, 0:W]; cx_, cy_ = (x0 + x1) / 2, (y0 + y1) / 2; rx, ry = max(8 * R, (x1 - x0) / 2), max(8 * R, (y1 - y0) / 2)
        d = ((xx - cx_) / rx) ** 2 + ((yy - cy_) / ry) ** 2; m = np.clip(0.35 + 0.65 * (d - 0.6) / 0.6, 0.35, 1.0)
        col = col * m[..., None]
    base = np.asarray(img).astype(float); rgb = base[..., :3]
    cs = np.clip(col, 0, 255); lum = cs.mean(-1, keepdims=True); cs = np.clip(lum + (cs - lum) * 1.6, 0, 255)      # 彩度を上げる
    rgb = rgb * (1 - np.clip(cs.max(-1, keepdims=True) / 255, 0, 1) * 0.55) + cs * 0.55 + (255 - (255 - rgb) * (1 - cs / 255)) * 0.0 + cs * 0.25 * (rgb / 255)
    img.paste(Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), base[..., 3:]], -1).astype(np.uint8)))

# ------------------------------------------------------------ 後半の空と地（v4 の仮の空を直す：色のもやは横に流れる帯、丸くしない。1A' では色を全部抜き、下りで紺へ）
def cprog(t):
    k = 0.22 * sm((t - 269.0) / 1.2) + 0.20 * sm((t - 271.0) / 2.5) + 0.58 * sm((t - 275.3) / 2.0)      # 11-25：さらさら から多く
    return k * (1 - (sm((t - 282.3) / 3.2) if os.environ.get('S5_V6') else sm((t - 283.16) / 2.4)))      # v6：微笑みの後ろで褪せはじめ 285.5 で灰
NAVY_T, NAVY_B = np.array((40, 44, 62.)), np.array((11, 13, 31.))
def sky_B(t, cam):
    c = cprog(t); fw = cam['fwd']; pitch = math.asin(max(-1, min(1, fw[2])))
    fpx = cam['lens'] / 36.0 * W; hy = H / 2 + fpx * math.tan(pitch)
    ys = np.arange(H)[:, None].astype(float)
    u = np.clip((hy - ys) / (fpx * 0.9), 0, 1)
    g_top, g_hor = np.array((14, 15, 22.)), np.array((50, 52, 62.))
    c_top, c_mid, c_hor = np.array((14, 10, 30.)), np.array((52, 28, 72.)), np.array((190, 100, 84.))
    grey = g_hor + (g_top - g_hor) * (u ** 0.6)[..., None]
    col = np.where((u < 0.35)[..., None], c_hor + (c_mid - c_hor) * (u / 0.35)[..., None], c_mid + (c_top - c_mid) * ((u - 0.35) / 0.65)[..., None] ** 0.8)
    s = grey * (1 - c) + col * c
    below = ys > hy
    gd = np.array((16, 16, 22.)) * (1 - c) + np.array((44, 26, 40.)) * c
    s = np.where(below[..., None], gd + ((np.array((60, 50, 58.)) * c + np.array((30, 31, 38.)) * (1 - c)) - gd) * np.exp(-np.clip(ys - hy, 0, None) / 30.0)[..., None], s)
    img = s * np.ones((1, W, 1))
    if c > 0.05:      # 色の帯（横に長い薄い雲、地平線の上）。ゆっくり横へ流れる
        r = random.Random(3); yy, xx = np.mgrid[0:H, 0:W].astype(float); acc = np.zeros((H, W, 3))
        for i in range(int(14 * c) + 1):
            y0 = hy - fpx * r.uniform(0.04, 0.5); x0 = r.uniform(-60, W + 60); r.uniform(0.5, 1.5)      # 帯は動かさない（横に流さない）
            wx, wy = r.uniform(110, 260), r.uniform(5, 12); cc = np.array(PAL[r.randrange(8)], float)
            g = np.exp(-((xx - x0) / wx) ** 2 - ((yy - y0) / wy) ** 2)[..., None]
            acc += g * cc * 0.16 * c
        img = img + acc
    nv = sm((t - 288.6) / 1.6)      # 1A' の下りの終わりで通しの仮置きの紺へ
    if nv > 0:
        gy = np.linspace(0, 1, H)[:, None, None]; navy = NAVY_T * (1 - gy) + NAVY_B * gy
        img = img * (1 - nv) + navy * nv
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')

def glow_small(rgba, k=0.8):
    a = np.asarray(rgba).astype(float) / 255.0
    mx = a[..., :3].max(-1); mn = a[..., :3].min(-1); sat = (mx - mn) / np.maximum(mx, 1e-3)
    m = ((sat > 0.42) & (mx > 0.5)).astype(float) * a[..., 3]
    g = Image.fromarray((a[..., :3] * m[..., None] * 255).astype(np.uint8))
    return g.filter(ImageFilter.GaussianBlur(1.2 * R)).point(lambda v: int(v * k * 0.7))      # 小さいにじみだけ（丸いぼけにしない）

# 人物の 2D の光（後半）：逆光の影（カット 3・4）、顔と髪と手のひらに色の光（色が届いてから）
def shadow_amt(t):
    if 272.65 <= t < 276.18: return 0.62
    if 276.18 <= t < 280.29: return 0.78
    return 0.0
def light_amt(t):
    c = cprog(t)
    if 280.29 <= t < 283.82: return 0.10 + 0.18 * c        # 5：頬・唇・髪に色の光
    if 268.6 <= t < 270.88: return 0.10 * c                  # 1：最初の色が手のひらに淡く
    return 0.0
def body_B(F, t):
    f = F - FOFF; ch = tint(Image.open(f'{SRC_B}/c_{f:04d}.png').convert('RGBA')); a = ch.split()[3]
    sh = shadow_amt(t); li = light_amt(t)
    if sh:
        rgb = np.asarray(ch).astype(float); al = a; er = al.filter(ImageFilter.MinFilter(5))
        dark = rgb[..., :3] * (1 - sh) + np.array((30, 22, 46.)) * sh * 0.4
        rim = np.clip((np.asarray(al).astype(float) - np.asarray(er).astype(float)) / 255.0, 0, 1)[..., None]
        rc = np.array((255, 176, 140.)) * (1 - cprog(t)) * 0.5 + np.array((255, 176, 140.)) * cprog(t)
        dark = dark * (1 - rim) + rc * rim * 0.9 + dark * rim * 0.1
        ch = Image.fromarray(np.concatenate([np.clip(dark, 0, 255), rgb[..., 3:]], -1).astype(np.uint8))
    if li > 0.005:
        xs = np.linspace(0, 1, W)[None, :, None]; ys = np.linspace(0, 1, H)[:, None, None]
        ph = 0.5 + 0.5 * math.sin(0.9 * t)
        px = np.array((255, 150, 90.)) * (1 - xs) * (0.6 + 0.4 * ph) + np.array((150, 120, 255.)) * xs * (1.0 - 0.3 * ph)
        px = px * (0.5 + 0.5 * ys) + np.array((240, 110, 170.)) * (1 - ys) * 0.35
        L = Image.fromarray(np.clip(px * np.ones((H, W, 1)), 0, 255).astype(np.uint8))
        L = Image.composite(L, Image.new('RGB', (W, H)), a.point(lambda v: int(v * li)))
        rgb = ImageChops.screen(ch.convert('RGB'), L); ch = Image.merge('RGBA', (*rgb.split(), a))
    return ch

# ------------------------------------------------------------ 通しの仮置き（渡し）
def base_frame(F):
    p = f'{BASE_DIR}/F_{F}.png'
    if not os.path.exists(p):
        os.makedirs(BASE_DIR, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.4f' % (tF(6960) - 0.5), '-i', BASE_MP4, '-vf', 'fps=24', '-frames:v', '60', f'{BASE_DIR}/raw_%03d.png'], check=True)
        # 合わせ：raw の i 番目の時刻＝(start + (i-1)/24)。近いコマへ名前を付け直す
        st = tF(6960) - 0.5
        for i in range(1, 61):
            q = f'{BASE_DIR}/raw_{i:03d}.png'; FF = int(round((st + (i - 1) / 24) * 24)) + 1
            if os.path.exists(q): os.replace(q, f'{BASE_DIR}/F_{FF}.png')
    return Image.open(p).convert('RGB')

FL = ImageFont.truetype(FONT, 10)
def frame(F, label=True):
    t = tF(F); r = pj(F)
    if F < FCUT:
        img = faded_sky5(t)
        ch, a_ = body_A(F); img = Image.alpha_composite(img, ch)
        put_lines(img, t, line_gate(t))
        sl = lay(SLAM, 'text', t)
        if os.environ.get('S5_V6') and not os.environ.get('S5_V6B') and F in (6119, 6287, 6288): sl = None      # v6b：白→暗→顔 の閃きは 1S・2S と同じに戻す（消さない）      # v6：叩きつけの入りの前の 1 コマの白い板（254.92、画の 1/3）は出さない（1 コマの飛び出し）
        if sl is not None and np.asarray(sl.split()[3]).mean() > 0.85 * 255:      # 叩きつけの 1 コマの暗転（画の全部）は半分の暗さに（1 コマの飛び出しにしない）
            pass      # v6b_full：0.45 倍しない（元の強さ）
        flash = False
        if sl is not None:
            sa_ = np.asarray(sl.split()[3])
            if (sa_ > 10).mean() > 0.6:      # 叩きつけの閃きのコマ（画の全体に薄い白）：薄い所を 4 割に、色はかけない
                flash = True      # v6b_full：薄い所を 4 割にしない（元の強さ）
        if sl is not None and sl.getbbox():
            face = fbox(r) if r else None
            if not flash:
                ramp = 1.0
                if os.environ.get('S5_V6B'):      # v6b：閃きのコマの後と叩きつけの始まりは、字のまわりの色を 3 コマで立ち上げる（色が一度に出る明るさの跳ねを避ける）
                    for k_ in (1, 2):
                        pv = lay(SLAM, 'text', t - k_ / 24)
                        if pv is None or (np.asarray(pv.split()[3]) > 10).mean() > 0.6 or not pv.getbbox(): ramp = min(ramp, k_ / 3.0)
                slam_colour(img, sl, t, face, ramp)
            if os.environ.get('S5_V6'):      # v6：1S・2S と同じ生成りの紙の字（白い光のにじみなし、暗い影を落とす）。5 色は字のまわり（slam_colour）
                ds = Image.new('RGBA', (W, H), (10, 10, 16, 0)); ds.putalpha(sl.split()[3].filter(ImageFilter.GaussianBlur(3 * R)).point(lambda v: int(v * 0.75)))
                img.alpha_composite(ds, (RI(3), RI(4))); img.alpha_composite(sl)
            else:
                gb = sl.filter(ImageFilter.GaussianBlur(5)); gb.putalpha(gb.split()[3].point(lambda v: min(255, int(v * 1.2)))); img.alpha_composite(gb); img.alpha_composite(sl)
        if t < 254.9:      # 明転：間奏の白から、顔のまわりから先に晴れる
            k = 1 - sm((t - 254.04) / 0.82)
            b = fbox(r); fx_, fy_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            m_ = Image.new('L', (W, H), 0); ImageDraw.Draw(m_).ellipse([fx_ - W * 0.30, fy_ - H * 0.55, fx_ + W * 0.30, fy_ + H * 0.60], fill=255)
            m_ = ImageChops.invert(m_.filter(ImageFilter.GaussianBlur(45))).point(lambda v: int(255 * min(1.0, k * 0.55 + (v / 255) * k * 0.6 + max(0, k - 0.6) * 2.0)))
            img = Image.composite(Image.new('RGBA', (W, H), WHITE + (255,)), img, m_)
    else:
        f = F - FOFF
        img = sky_B(t, r['cam'])
        img = Image.alpha_composite(img, body_B(F, t))
        wl = Image.open(f'{SRC_B}/w_{f:04d}.png').convert('RGBA')
        wa = np.asarray(wl).copy()
        if (wa[..., 3] > 30).mean() > 0.02:      # カメラのすぐ前を通る灰の字（画の 3% 以上の大きな板になる、1 コマの飛び出し）は消す
            from scipy import ndimage as ND
            lab, n = ND.label(wa[..., 3] > 8)
            if n:
                sz = ND.sum(np.ones_like(lab), lab, range(1, n + 1)); big = [i + 1 for i, v in enumerate(sz) if v > 0.03 * W * H]
                if big: wa[np.isin(lab, big)] = 0; wl = Image.fromarray(wa)
        img = Image.alpha_composite(img, wl)
        g = glow_small(wl); img = Image.merge('RGBA', (*ImageChops.add(img.convert('RGB'), g).split(), img.split()[3]))
        put_lines(img, t, 0.0 if t < 283.82 and t >= 283.3 else min(1.0, (t - 283.82) / 0.12) if 283.82 <= t < 283.94 else 1.0)      # 1A' の行は題字の画角に戻ってから（寄りの顎にかけない）
        if t >= 290.55 and not os.environ.get('S5_NOBASE'):      # v6c：S5_NOBASE=1 で通しの仮置きへ混ぜない
            k = sm((t - 290.55) / 0.45)
            img = Image.blend(img.convert('RGB'), base_frame(F), k).convert('RGBA')
    img = img.convert('RGB')
    if label:
        d = ImageDraw.Draw(img); d.text((4, 3), '3S v5 %.2f' % t, font=FL, fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
    return img

def frames(a=F0, b=F1):
    os.makedirs(OUTF, exist_ok=True)
    for F in range(a, b + 1):
        frame(F, label=False).save(f'{OUTF}/F_{F}.png')
        if F % 48 == 0: print('LOG comp', F, round(tF(F), 2), flush=True)

def limit(a=int(round(262.30 * 24)) + 1, b=int(round(263.00 * 24)) + 1, mx=9.0):
    """v5b：261.75〜262.75 の明るくなる跳びを 1 秒 3 回までに。この区間だけ、前のコマより平均の明るさが mx 以上上がるコマを前のコマへ寄せる（閃きを 2〜3 コマの立ち上がりにする）"""
    prev = np.asarray(Image.open(f'{OUTF}/F_{a - 1}.png').convert('RGB')).astype(float)
    for F in range(a, b + 1):
        cur = np.asarray(Image.open(f'{OUTF}/F_{F}.png').convert('RGB')).astype(float)
        L = lambda x: (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]).mean()
        d = L(cur) - L(prev)
        if d > mx:
            cur = prev + (cur - prev) * (mx / d); Image.fromarray(np.clip(cur, 0, 255).astype(np.uint8)).save(f'{OUTF}/F_{F}.png'); print('LOG limit', F, round(tF(F), 3), round(d, 1), flush=True)
        prev = cur

def mux():
    os.makedirs(OD, exist_ok=True); out = f'{OD}/{MP4}'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-start_number', str(F0), '-i', f'{OUTF}/F_%d.png', '-ss', '%.4f' % tF(F0), '-i', 'assets/full_20261122.mp3',
                    '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], check=True)
    print('LOG mux', out, flush=True)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
    elif m == 'one':
        os.makedirs('out/work/sabi3_v5/test', exist_ok=True)
        for F in sys.argv[2].split(','): frame(int(F)).save(f'out/work/sabi3_v5/test/F_{F}.png')
    elif m == 'mux': mux()
    elif m == 'limit':
        limit()
        if os.environ.get('S5_V6'):      # v6：よ！の前の小さい跳び 2 コマ（255.79・256.04）だけ前のコマへ寄せる（1 秒 3 回）
            limit(6140, 6140); limit(6146, 6146)
    else:
        import sabi3_v5_checks as CK; getattr(CK, m)()
