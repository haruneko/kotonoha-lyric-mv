"""3S 下書き d1 の 2D（480×270）。人物・眉 0.5・行の字・叩きつけは本物の層。星空・色・零れ／昇り・花吹雪・明転の白は仮（ラフ）。
  uv run --with pillow --with numpy --with matplotlib python3 tools/sabi3_d1_comp.py frames   → out/work/sabi3_d1/comp/f_####.png
  ... sabi3_d1_comp.py mux|sheets|gaze                                                          → out/conte/sabi3/d1/"""
import json, math, os, random, subprocess, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W, H, FPS = 480, 270, 24
OFF = 155.2941
F0, F1 = 49, 748
def t3(f): return 96.8 + (f - 1) / FPS + OFF
SRC = os.environ['D1_SRC'].split(',') if os.environ.get('D1_SRC') else ['out/work/sabi_conte/s3d1_a/conte', 'out/work/sabi_conte/s3d1_b/conte']
OUTF = os.environ.get('D1_OUTF', 'out/work/sabi3_d1/comp'); OD = 'out/conte/sabi3/d1'
FONT = os.environ['LM_FONT_LABEL']
MIN = os.environ['LM_FONT_DIR_WSL'] + '/BIZ-UDMinchoM.ttc'
import sb_v7_panels as SB
def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def pwl(pts, t):
    if t <= pts[0][0]: return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if t < b: return va + (vb - va) * ss((t - a) / (b - a))
    return pts[-1][1]

PAL = [(255, 170, 84), (255, 214, 150), (255, 122, 92), (236, 104, 140), (200, 124, 232), (112, 150, 255), (60, 190, 190), (132, 212, 140)]
HUE_T = [254.3, 255.0, 256.47, 256.8, 263.53, -1, 262.06, 262.4]     # 琥珀・金・朱・薔薇・菫・青（最初から）・青緑・若草
COLD = np.array((150, 168, 228), float)
def hw(h, t): return 1.0 if HUE_T[h] < 0 else ss((t - HUE_T[h]) / 0.6)
AMT = [(254.1, 0.45), (255.0, 0.5), (256.5, 0.65), (262.0, 0.75), (264.0, 0.85), (269.0, 0.85), (270.0, 0.6), (275.29, 0.55), (276.18, 1.0), (284, 1.0)]
SINK = [(268.9, 0.0), (270.0, 1.0), (275.29, 1.0), (276.18, 0.0)]
PEAK = [(276.0, 0.0), (276.4, 1.0), (277.94, 1.0), (278.6, 0.6), (284, 0.6)]
def band_y(x): return H * (0.86 - 0.70 * (x / W)) - 23 * math.sin(math.pi * x / W)

rng = np.random.default_rng(3311)
BG = None
def bg():
    global BG
    if BG is None:
        g = np.linspace(0, 1, H)[:, None] ** 1.4
        top, bot = np.array((10, 10, 30.)), np.array((32, 20, 58.))
        BG = (top + (bot - top) * g[..., None]) * np.ones((1, W, 1))
    return BG
# 帯：x の区間ごとに色相を割り当てたマスク
YY, XX = np.mgrid[0:H, 0:W].astype(float)
BY = np.array([band_y(x) for x in range(W)])
BM = np.exp(-((YY - BY[None, :]) / 14.0) ** 2)
HUEX = ((np.arange(W) / W) * 8 * 1.6).astype(int) % 8
NS = 2800
SX = rng.uniform(0, W, NS); inb = rng.random(NS) < 0.55
SY = np.where(inb, np.array([band_y(x) for x in SX]) + rng.normal(0, 17, NS), rng.uniform(0, H, NS))
SS = rng.choice([0.4, 0.4, 0.5, 0.7, 1.0], NS); SB_ = rng.uniform(0.25, 0.85, NS); SH = rng.integers(0, 8, NS); SPH = rng.uniform(0, 6.3, NS)
SCOL = rng.random(NS)
# 星の字の句（星座ふう、小さく）：白で描いた小片を先に作り、毎コマ色を掛ける
PR = random.Random(77)
PHT = []
for i in range(46):
    ph = SB.PHR[PR.randrange(len(SB.PHR))][:7]
    x = PR.uniform(20, W - 40); y = band_y(x) + PR.gauss(0, 30); s = PR.uniform(5.5, 7.0)
    lay = SB.phrase_layout(x, y, s, ph, PR, spread=0.7, ang=PR.uniform(-0.6, 0.3))
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for (c1, x1, y1, *_), (c2, x2, y2, *_) in zip(lay, lay[1:]): d.line([(x1, y1), (x2, y2)], fill=(255, 255, 255, 50), width=1)
    SB.draw_phrase(im, lay, (255, 255, 255), 255)
    bb = im.getbbox()
    if bb: PHT.append((im.crop(bb), bb[:2], PR.randrange(8), PR.uniform(0.45, 0.8)))
RELIT = []
for k, ph in enumerate(['ららららら', '不確かな', 'ららららららら']):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SB.draw_phrase(im, SB.phrase_layout(W * 0.82 + PR.gauss(0, 15), H * (0.20 + 0.16 * k), 8, ph, PR, spread=0.5), (255, 255, 255), 255)
    bb = im.getbbox(); RELIT.append((im.crop(bb), bb[:2], [0, 3, 6][k], 265.0 + 0.9 * k))
# 零れて止まって昇る粒（さらさら ×3 → と で止まる → ど で昇る）
NP = 520
PX = rng.uniform(0, W, NP); PST = np.array([[269.12, 270.88, 272.65][i % 3] for i in range(NP)]) + rng.uniform(0, 1.2, NP)
PY0 = np.array([band_y(x) for x in PX]) + rng.normal(0, 10, NP); PV = rng.uniform(28, 70, NP); PHU = rng.integers(0, 8, NP)
def particles(t):
    if not (269.0 <= t <= 277.2): return None
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tf = np.minimum(t, 274.12)
    y = PY0 + PV * np.clip(tf - PST, 0, None)
    up = np.clip(t - 275.29, 0, None); y = y - 150 * up * (0.6 + 0.4 * (PV / 70)) * (t > 275.29)
    fade = 1.0 - ss((t - 276.2) / 1.0)
    for i in range(NP):
        if t < PST[i]: continue
        c = PAL[PHU[i]]; a = int(220 * fade)
        tail = 6 if t < 274.12 else (0 if t < 275.29 else -8)
        d.line([(PX[i], y[i]), (PX[i], y[i] - tail)], fill=c + (a // 2,), width=1)
        d.point((PX[i], y[i]), fill=c + (a,))
    return lay
# 舞う：字の花吹雪（渦で舞い、282.3 から下へ流れはじめる）
NW = 150
WC = [SB.POOL[PR.randrange(len(SB.POOL))] for _ in range(NW)]; WA = rng.uniform(0, 6.3, NW); WR = rng.uniform(0.15, 0.95, NW); WS = rng.uniform(0.25, 0.7, NW)
WH = rng.integers(0, 8, NW); WZ = rng.uniform(6, 10, NW)
TILE = {}
def tile(ch, s, c):
    k = (ch, int(s), c)
    if k not in TILE: TILE[k] = SB.glyph_tile(ch, int(s), c + (230,))
    return TILE[k]
def swirl(t):
    if t < 277.94: return None
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); k = ss((t - 277.94) / 1.2)
    for i in range(NW):
        ang = WA[i] + WS[i] * (t - 277.94) * 1.6
        x = W * (0.5 + 0.55 * WR[i] * math.cos(ang)); y = H * (0.92 - 0.9 * WR[i] * (0.55 + 0.45 * math.sin(ang))) - 20 * (t - 277.94)
        y += 45 * max(0.0, t - 282.3) ** 1.3 + 0 * k
        y = y % (H + 40) - 20
        g = tile(WC[i], WZ[i], PAL[WH[i]]); a = g.split()[3].point(lambda v: int(v * k)); g = g.copy(); g.putalpha(a)
        lay.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    return lay

def sky(t):
    amt = pwl(AMT, t); sink = pwl(SINK, t); peak = pwl(PEAK, t) if t >= 276.0 else 0.0
    ks = 1.0 - 0.45 * sink
    W8 = np.array([hw(h, t) for h in range(8)])
    hc = np.array(PAL, float)[HUEX] * W8[HUEX][:, None] + COLD[None, :] * (1 - W8[HUEX][:, None])
    a = (0.30 + 0.25 * amt) * ks * (1 + 0.45 * peak)
    img = bg() * (1 - BM[..., None] * a) + hc[None, :, :] * BM[..., None] * a
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tw = 0.8 + 0.2 * np.sin(SPH + t * 2.3)
    lim = 0.5 + 0.5 * amt
    for i in range(NS):
        if SCOL[i] > lim + 0.2: continue
        c = np.array(PAL[SH[i]]) * hw(SH[i], t) + COLD * (1 - hw(SH[i], t)) if SCOL[i] < 0.35 + 0.6 * amt else COLD
        A = int(255 * min(1.0, SB_[i] * tw[i] * ks * (1 + 0.3 * peak)))
        r = SS[i]; x, y = SX[i], SY[i]
        d.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=tuple(int(v) for v in c) + (A,))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6))); im.alpha_composite(lay)
    nvis = 12 + 34 * amt * (1 + 0.3 * peak)
    for j, (g, (x0, y0), h, al) in enumerate(PHT):
        v = min(1.0, max(0.0, nvis - j))
        if v <= 0: continue
        c = np.array(PAL[h]) * hw(h, t) + COLD * (1 - hw(h, t))
        arr = np.asarray(g).astype(float); arr[..., :3] = arr[..., :3] / 255 * c; arr[..., 3] *= al * v * ks
        im.alpha_composite(Image.fromarray(arr.astype(np.uint8)), (x0, y0))
    for g, (x0, y0), h, tt in RELIT:
        if not (264.5 <= t <= 270.5): continue
        k = ss((t - tt) / 0.8); fo = 1 - ss((t - 269.5) / 1.0); fi = ss((t - 264.5) / 0.5)
        c = np.array(PAL[h]) * k + np.array((150, 156, 172)) * (1 - k)
        arr = np.asarray(g).astype(float); arr[..., :3] = arr[..., :3] / 255 * c; arr[..., 3] *= 0.85 * fo * fi
        im.alpha_composite(Image.fromarray(arr.astype(np.uint8)), (x0, y0))
    p = particles(t)
    if p is not None: im.alpha_composite(p.filter(ImageFilter.GaussianBlur(0.5))); im.alpha_composite(p)
    if peak > 0: im = ImageChops.screen(im, im.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.35 * peak)))
    return im

# ------------------------------------------------------------ 人物と字
PROJ = {}
for d in SRC:
    p = d + '/proj_anim.json'
    if os.path.exists(p): PROJ.update(json.load(open(p)))
def body(f):
    for d in SRC:
        p = f'{d}/f_{f:04d}.png'
        if os.path.exists(p):
            ch = Image.open(p).convert('RGBA'); a_ = ch.split()[3]
            bp = f'{d}/b_{f:04d}.png'
            if os.path.exists(bp):
                br = Image.open(bp).convert('RGBA'); br.putalpha(ImageChops.multiply(br.split()[3].point(lambda v: int(v * 0.5)), a_)); ch = Image.alpha_composite(ch, br)
            edge = ImageChops.subtract(a_, a_.filter(ImageFilter.MinFilter(5))).filter(ImageFilter.GaussianBlur(1))
            gx = Image.linear_gradient('L').rotate(90).resize((W, H))
            for col, m in (((255, 176, 110), ImageChops.invert(gx)), ((90, 200, 200), gx)):
                mm = ImageChops.multiply(ImageChops.multiply(edge, m), a_).point(lambda v: int(v * 0.4))
                wl = Image.new('RGBA', (W, H), col + (0,)); wl.putalpha(mm); ch = Image.alpha_composite(ch, wl)
            return ch, a_
    raise FileNotFoundError(f)
def P2(r, k): return (r[k]['uv'][0] * W, r[k]['uv'][1] * H)
def fbox(f, pk=0.55):
    r = PROJ[str(f)]; qs = [P2(r, k) for k in ('eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow')]
    L = abs(P2(r, 'chin')[1] - P2(r, 'brow')[1]); pad = pk * L
    return (min(q[0] for q in qs) - pad, min(q[1] for q in qs) - pad, max(q[0] for q in qs) + pad, max(q[1] for q in qs) + pad)
def wl(name, kind, t):
    f = int(round((t - 250.0) * 24)) + 1
    q = f'out/work/sabi_words/{name}/{kind}/f_{f:04d}.png'
    if not os.path.exists(q): return None
    im = Image.open(q).convert('RGBA')
    if 'lines' in name and kind == 'text':      # 行の層に残る画の外の叩きつけの薄い閃き（全面）を切る：薄い所だけ消す
        a = im.split()[3]; im.putalpha(ImageChops.multiply(a, a.point(lambda v: 255 if v > 40 else int(v * 6))))
    if 'lines' in name and kind == 'ghost':
        a = im.split()[3]; im.putalpha(a.point(lambda v: 0 if v < 12 else v))
    return im
CUTB = [254.00, 261.77, 268.60, 276.18, 277.94, 284.6]
WANT = [(W * 0.80, H * 0.80), (W * 0.20, H * 0.80), (W * 0.5, H * 0.12), (W * 0.5, H * 0.12), (W * 0.5, H * 0.12)]
XF = {}
def cut_ix(t): return max(i for i in range(5) if t >= CUTB[i] - 1e-6)
def line_xf(ci):
    """カットごとに一定の置き換え（行はカットの中で同じ場所・同じ大きさ）：カットの中の行の字の外枠と顔の箱の和から、顔を避けて希望の場所へ"""
    if ci in XF: return XF[ci]
    fa = int(round((CUTB[ci] - OFF - 96.8) * FPS)) + 1; fb = int(round((CUTB[ci + 1] - OFF - 96.8) * FPS))
    fa, fb = max(F0, fa), min(F1, fb)
    tb = None; fbx = None
    for f in range(fa, min(fb, fa + 40) + 1, 4):      # 行が出そろう頭の 1.7 秒だけで外枠を取る（後で零れる字まで入れると大きすぎて置けない）
        t = t3(f)
        for kind in ('text', 'ghost'):
            im = wl('s3d1lines2-slam_shatter_x2', kind, t)
            bb_ = im.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox() if im is not None else None
            if bb_:
                b = bb_; tb = b if tb is None else (min(tb[0], b[0]), min(tb[1], b[1]), max(tb[2], b[2]), max(tb[3], b[3]))
        if str(f) in PROJ:
            b = fbox(f, 0.30); fbx = b if fbx is None else (min(fbx[0], b[0]), min(fbx[1], b[1]), max(fbx[2], b[2]), max(fbx[3], b[3]))
    if tb is None: XF[ci] = None; return None
    x0, y0, x1, y1 = tb; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; want = WANT[ci]; best = None
    for s_ in (1.0, 0.85, 0.72, 0.6, 0.5, 0.42):
        for tx in range(20, W - 19, 6):
            for ty in range(14, H - 13, 6):
                hw_, hh = (x1 - x0) * s_ / 2, (y1 - y0) * s_ / 2
                a0, a1, b0, b1 = tx - hw_, tx + hw_, ty - hh, ty + hh
                if a0 < 4 or a1 > W - 4 or b0 < 3 or b1 > H - 3: continue
                if fbx and not (a1 < fbx[0] or a0 > fbx[2] or b1 < fbx[1] or b0 > fbx[3]): continue
                cst = abs(tx - want[0]) + abs(ty - want[1]) * 1.3 + 200 * (1 - s_)
                if best is None or cst < best[0]: best = (cst, tx, ty, s_)
    XF[ci] = None if not best else (cx, cy) + best[1:]
    print('LOG line_xf', ci, XF[ci], 'text', tb, 'face', fbx, flush=True)
    return XF[ci]

FL = ImageFont.truetype(FONT, 10)
def frame(f):
    t = t3(f); img = sky(t)
    ch, a_ = body(f); img = Image.alpha_composite(img, ch)
    sw = swirl(t)
    if sw is not None:
        img.alpha_composite(sw.filter(ImageFilter.GaussianBlur(0.4)))       # 奥
        fr_ = sw.copy(); fr_.putalpha(ImageChops.multiply(fr_.split()[3], ImageChops.invert(a_.filter(ImageFilter.MaxFilter(9))).point(lambda v: int(v * 0.5))))
        img.alpha_composite(fr_)
    ci = cut_ix(t); xf = line_xf(ci)
    if xf:
        cx, cy, tx, ty, s_ = xf
        for kind in ('ghost', 'text'):
            im = wl('s3d1lines2-slam_shatter_x2', kind, t)
            if im is None: continue
            im = im.transform((W, H), Image.AFFINE, (1 / s_, 0, cx - tx / s_, 0, 1 / s_, cy - ty / s_), resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
            if kind == 'text':
                sh = Image.new('RGBA', (W, H), (8, 9, 14, 0)); sh.putalpha(im.split()[3].point(lambda v: int(v * 0.7)).filter(ImageFilter.GaussianBlur(4))); img.alpha_composite(sh)
            img.alpha_composite(im)
    sl = wl(os.environ.get('D1_SLAM', 's3d1slam5') + '-onlybig_slam_shatter_x2', 'text', t)
    if sl is not None and sl.getbbox():
        gb = sl.filter(ImageFilter.GaussianBlur(5)); gb.putalpha(gb.split()[3].point(lambda v: min(255, int(v * 1.2)))); img.alpha_composite(gb); img.alpha_composite(sl)
    if t < 254.9:      # 明転：間奏の白から、顔のまわりから先に晴れる
        k = 1 - ss((t - 254.1) / 0.75)
        b = fbox(f); fx_, fy_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        m_ = Image.new('L', (W, H), 0); ImageDraw.Draw(m_).ellipse([fx_ - W * 0.30, fy_ - H * 0.55, fx_ + W * 0.30, fy_ + H * 0.60], fill=255)
        m_ = ImageChops.invert(m_.filter(ImageFilter.GaussianBlur(45))).point(lambda v: int(255 * min(1.0, k * 0.55 + (v / 255) * k * 0.6 + max(0, k - 0.6) * 2.0)))
        img = Image.composite(Image.new('RGBA', (W, H), (255, 248, 234, 255)), img, m_)
    img = img.convert('RGB'); d = ImageDraw.Draw(img)
    d.text((4, 3), '下書き d1（空・色・零れ／昇り・花吹雪は仮）%.2f' % t, font=FL, fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
    if os.environ.get('D1_OLD2') and t >= 268.6:
        d.text((4, 16), '268.6〜 は旧い筋（作者 11-24 の微笑みの筋で作り直す）', font=FL, fill=(255, 210, 120), stroke_width=1, stroke_fill=(0, 0, 0))
    return img

def frames(a=F0, b=F1):
    os.makedirs(OUTF, exist_ok=True)
    for f in range(a, b + 1):
        frame(f).save(f'{OUTF}/f_{f:04d}.png')
        if f % 48 == 0: print('LOG comp', f, round(t3(f), 2), flush=True)

def mux():
    os.makedirs(OD, exist_ok=True)
    out = f'{OD}/' + os.environ.get('D1_MP4', 's3_draft.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-start_number', str(F0), '-i', f'{OUTF}/f_%04d.png', '-ss', '%.4f' % t3(F0), '-i', 'assets/full_20261122.mp3',
                    '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], check=True)
    print('LOG mux', out, flush=True)

def sheets():
    fT = ImageFont.truetype(FONT, 12)
    fs = list(range(F0, F1 + 1, 12)); cols = 8; tw, th = 240, 135
    B = Image.new('RGB', (cols * tw, ((len(fs) + cols - 1) // cols) * (th + 16)), (20, 20, 24)); d = ImageDraw.Draw(B)
    for i, f in enumerate(fs):
        x, y = (i % cols) * tw, (i // cols) * (th + 16)
        B.paste(Image.open(f'{OUTF}/f_{f:04d}.png').resize((tw, th), Image.LANCZOS), (x, y))
        g = PROJ.get(str(f), {}).get('gaze', {})
        d.text((x + 2, y + th + 1), '%.1f 目線 %.1f°' % (t3(f), max(g.get('camL', -1), g.get('camR', -1))), font=fT, fill=(220, 220, 226))
    B.save(f'{OD}/' + os.environ.get('D1_SHEET', 'contact_0.5s.jpg'), quality=88)
    # 顔の切り抜き（人物の層、0.5 秒ごと）
    cs = 150; cols = 10
    C = Image.new('RGB', (cols * cs, ((len(fs) + cols - 1) // cols) * (cs + 16)), (20, 20, 24)); d = ImageDraw.Draw(C)
    for i, f in enumerate(fs):
        ch, _ = body(f); bgc = Image.new('RGBA', (W, H), (26, 24, 48, 255)); bgc.alpha_composite(ch)
        r = PROJ[str(f)]; L = abs(P2(r, 'chin')[1] - P2(r, 'brow')[1]); cx = (P2(r, 'chin')[0] + P2(r, 'brow')[0]) / 2; cy = (P2(r, 'chin')[1] + P2(r, 'brow')[1]) / 2
        hs = 0.95 * L
        if cy - hs > H or cy + hs < 0: crop = Image.new('RGB', (cs, cs), (26, 24, 48))
        else: crop = bgc.crop((int(cx - hs), int(cy - hs), int(cx + hs), int(cy + hs))).resize((cs, cs), Image.LANCZOS).convert('RGB')
        x, y = (i % cols) * cs, (i // cols) * (cs + 16); C.paste(crop, (x, y))
        g = r.get('gaze', {}); d.text((x + 2, y + cs + 1), '%.1f  %.1f°' % (t3(f), max(g.get('camL', -1), g.get('camR', -1))), font=fT, fill=(220, 220, 226))
    C.save(f'{OD}/face_crops_0.5s.jpg', quality=90)
    print('LOG sheets', flush=True)

INTENT = [(254.00, 269.05, 'cam'), (269.05, 269.35, 'tr'), (269.35, 270.62, 'off'), (270.62, 270.95, 'tr'), (270.95, 272.40, 'off'), (272.40, 272.72, 'tr'),
          (272.72, 274.05, 'off'), (274.05, 274.85, 'tr'), (274.85, 280.40, 'cam'), (280.40, 284, 'fwd')]
def intent(t):
    for a, b, k in INTENT:
        if a <= t < b: return k
    return 'tr'
def gaze():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    fm.fontManager.addfont(FONT); plt.rcParams['font.family'] = fm.FontProperties(fname=FONT).get_name()
    ts, gl, gr, bad = [], [], [], []
    for f in range(F0, F1 + 1):
        g = PROJ[str(f)]['gaze']; t = t3(f); ts.append(t); gl.append(g['camL']); gr.append(g['camR'])
        k = intent(t); m = max(g['camL'], g['camR']); n = min(g['camL'], g['camR'])
        if (k == 'cam' and m > 5) or (k == 'off' and n < 25): bad.append((round(t, 2), k, round(g['camL'], 1), round(g['camR'], 1)))
    fig, ax = plt.subplots(figsize=(14, 4), dpi=100)
    for a, b, k in INTENT:
        ax.axvspan(a, b, color={'cam': '#ffd9a0', 'off': '#b8e0c8', 'tr': '#eeeeee', 'fwd': '#c8d4ff'}[k], alpha=0.6, lw=0)
    ax.plot(ts, gl, lw=1, label='左目'); ax.plot(ts, gr, lw=1, label='右目')
    ax.axhline(5, color='r', ls='--', lw=0.8); ax.axhline(25, color='g', ls='--', lw=0.8)
    for x in (255.0, 261.77, 262.06, 268.6, 274.71, 275.29, 276.18, 277.94, 280.59): ax.axvline(x, color='#888', lw=0.5)
    ax.set_xlim(254.1, 283.2); ax.set_ylim(0, 45); ax.set_xlabel('曲の秒'); ax.set_ylabel('黒目とカメラの角（°）')
    ax.set_title('3S 下書き d1：黒目の向き（毎コマ）。橙＝カメラ目線のねらい（5° 以内）、緑＝外すねらい（25° 以上）、灰＝移り、青＝前のまま（カメラが上がる）')
    ax.legend(loc='upper right'); fig.tight_layout(); fig.savefig(f'{OD}/gaze_plot.png')
    json.dump(dict(bad=bad, n=len(ts)), open(f'{OD}/gaze_check.json', 'w'), ensure_ascii=False, indent=0)
    print('LOG gaze bad', len(bad), bad[:20], flush=True)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
    elif m == 'one':
        f = int(sys.argv[2]); os.makedirs(OUTF, exist_ok=True); frame(f).save(f'{OUTF}/test_{f:04d}.png')
    elif m == 'cmp':      # 歌えよ！の叩きつけ：前（左にまとめる）と後（左右の空きを両方、作者 11-24）
        fT = ImageFont.truetype(FONT, 14); ts_ = [float(x) for x in sys.argv[2].split(',')]; rows = [('s3d1slam', '前：左にまとめる（仕様 v2）'), ('s3d1slam5', '後：左右の空きを両方・画面全体（作者 11-24）')]
        B = Image.new('RGB', (len(ts_) * 484 + 4, len(rows) * 294 + 4), (22, 22, 26)); d = ImageDraw.Draw(B)
        for r_, (nm, lab) in enumerate(rows):
            os.environ['D1_SLAM'] = nm
            for c_, tt in enumerate(ts_):
                f = int(round((tt - OFF - 96.8) * FPS)) + 1; im = frame(f)
                B.paste(im, (4 + c_ * 484, 4 + r_ * 294)); d.text((6 + c_ * 484, 276 + r_ * 294), '%s　%.2f 秒' % (lab, t3(f)), font=fT, fill=(230, 230, 236))
        os.makedirs(OD, exist_ok=True); B.save(sys.argv[3], quality=92); print('LOG cmp', sys.argv[3])
    elif m == 'mux': mux()
    elif m == 'sheets': sheets()
    elif m == 'gaze': gaze()
