"""3S v1 の許可の静止画を 2D で組む（tools/sabi3_v1_stills.py compose から呼ぶ）。
人物（＋前髪越しの眉 0.5）・叩きつけ・行の字は本物の層。星空・色・零れ／昇り／花吹雪・明転の白は仮（ラフ）。
出力：out/conte/sabi3/v1/<id>.png（960×540）、stills_board.jpg（480 の縮尺）、face_board.jpg（顔の切り抜き）、checks.json"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import sabi3_v1_stills as S
import sabi3_board as SB3
import sb_v7_panels as SB
W, H = 960, 540
OD = 'out/conte/sabi3/v1'
FONT = os.environ['LM_FONT_LABEL']
JOBD = {'main': 'out/work/sabi_conte/s3v1_main2', 'caseA': 'out/work/sabi_conte/s3v1_caseA', 'endface': 'out/work/sabi_conte/s3v1_endface', 'fix5': 'out/work/sabi_conte/s3v1_fix5'}
PAL = dict(amber=(255, 170, 84), gold=(255, 214, 150), verm=(255, 122, 92), rose=(236, 104, 140), violet=(200, 124, 232), blue=(112, 150, 255), teal=(60, 190, 190), green=(132, 212, 140))
COLD = [(150, 170, 230), (120, 150, 220), (180, 190, 240)]
# 時刻ごとの空（仮）：灯った色相・量・沈み・零れ／昇り・舞い
def sky_state(t):
    hues = ['blue']
    if t >= 254.3: hues += ['amber']            # 間奏で昇った暖色の字が星として留まっている
    if t >= 255.0: hues += ['gold']
    if t >= 256.47: hues += ['verm', 'rose']
    if t >= 262.06: hues += ['teal', 'green']
    if t >= 263.53: hues += ['violet']
    amt = 0.45 if t < 255 else 0.6 if t < 256.47 else 0.75 if t < 262 else 0.85 if t < 269 else 0.6 if t < 276.18 else 1.0
    st = dict(hues=hues, amt=amt, white=0.5 if t < 254.9 else 0.0, sink=1.0 if 269 <= t < 276.18 else 0.0,
              rise=1.0 if 275.29 <= t < 276.9 else 0.0, peak=1.0 if 276.18 <= t < 277.95 else 0.0, swirl=1.0 if t >= 277.94 else 0.0,
              relit=1.0 if 265.0 <= t < 269.0 else 0.0, down=1.0 if t >= 282.3 else 0.0)
    return st

def band_y(x): return H * (0.86 - 0.70 * (x / W)) - 46 * math.sin(math.pi * x / W)
def sky(t, rec=None):
    st = sky_state(t); rng = random.Random(3311)
    img = Image.new('RGB', (1, 64)); gp = img.load()
    for j in range(64):
        u = j / 63; c = SB3.mixc((10, 10, 30), (32, 20, 58), u ** 1.4); gp[0, j] = c
    img = img.resize((W, H), Image.BICUBIC).convert('RGBA')
    k_sink = 1.0 - 0.45 * st['sink']
    # 天の川の帯（画の位置で固定、2S の空 C と同じ扱い）。色相が帯に沿って回る：灯った色相だけ色、残りは寒色
    hl = [PAL[h] for h in st['hues']]
    band = Image.new('RGBA', (W // 4, H // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(band)
    for x in range(-10, W // 4 + 10):
        X = x * 4; y = band_y(X) / 4
        c = hl[int((X / W) * len(hl) * 1.6) % len(hl)] if len(hl) > 1 else COLD[0]
        a = int((70 + 60 * st['amt']) * k_sink * (1 + 0.5 * st['peak']))
        d.line([(x, y - 16), (x, y + 16)], fill=c + (min(255, a),), width=2)
    band = band.filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BICUBIC)
    img = Image.alpha_composite(img, band)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    n = int(2600 + 2600 * st['amt'])
    for i in range(n):
        inb = rng.random() < 0.55
        x = rng.uniform(0, W); y = band_y(x) + rng.gauss(0, 34) if inb else rng.uniform(0, H)
        c = hl[rng.randrange(len(hl))] if (rng.random() < 0.35 + 0.6 * st['amt']) else COLD[rng.randrange(3)]
        b = rng.uniform(0.35, 1.0) * k_sink * (1 + 0.35 * st['peak']); s = rng.choice((1.0, 1.0, 1.3, 1.6, 2.2))
        A = int(255 * min(1, b))
        d.ellipse([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=c + (A,))
        if s >= 2.2 and b > 0.7:
            L = 5 + 4 * b; d.line([(x - L, y), (x + L, y)], fill=c + (A // 3,), width=1); d.line([(x, y - L), (x, y + L)], fill=c + (A // 3,), width=1)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2))); img.alpha_composite(lay)
    # 星の字：前の曲の歌詞の句を、帯に沿って小さく（星座ふう、読めるか読めないか）。字どうしを細い線でつなぐ
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
    nph = int(10 + 26 * st['amt'] * (1 + 0.6 * st['peak']))
    for i in range(nph):
        ph = SB.PHR[rng.randrange(len(SB.PHR))][:7]
        x = rng.uniform(30, W - 80); y = band_y(x) + rng.gauss(0, 60)
        s = rng.uniform(9, 12); c = hl[rng.randrange(len(hl))]; A = int(rng.uniform(110, 200) * k_sink)
        lay_ = SB.phrase_layout(x, y, s, ph, rng, spread=0.7, ang=rng.uniform(-0.6, 0.3))
        for (c1, x1, y1, *_), (c2, x2, y2, *_) in zip(lay_, lay_[1:]): gd.line([(x1, y1), (x2, y2)], fill=c + (A // 5,), width=1)
        SB.draw_phrase(gl, lay_, c, A)
    if st['relit']:      # 2S・2B の灰の字の断片が、右の空で順に色を取り戻す
        for k, ph in enumerate(['ららららら', '不確かな', 'ららららららら', 'ららららららら', '今では今では']):
            x = W * 0.78 + rng.gauss(0, 50); y = H * (0.18 + 0.15 * k)
            c = hl[k % len(hl)] if k < 3 else (150, 156, 172)
            SB.draw_phrase(gl, SB.phrase_layout(x, y, 15, ph, rng, spread=0.5), c, 210 if k < 3 else 150)
    img.alpha_composite(gl)
    if st['sink']:       # さらさら：帯が砂時計の砂のように下へ零れる（仮）
        img.alpha_composite(SB3.motes('fall', t, 501))
    if st['rise']: img.alpha_composite(SB3.motes('rise', t, 502))
    if st['peak']: img = ImageChops.screen(img, img.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.35)))
    if st['swirl']: img.alpha_composite(SB3.motes('swirl', t, 503))
    return img, st

def body(job, t, tag=None):
    d = JOBD[job] + ('/' + tag if tag else '')
    T1 = S.T(t); bp = f'{d}/conte_{T1:07.2f}.png'; brp = f'{d}/conte_brow_{T1:07.2f}.png'
    ch = Image.open(bp).convert('RGBA'); a_ = ch.split()[3]
    if os.path.exists(brp):
        br = Image.open(brp).convert('RGBA'); br.putalpha(ImageChops.multiply(br.split()[3].point(lambda v: int(v * 0.5)), a_)); ch = Image.alpha_composite(ch, br)
    pj = json.load(open(d + '/proj.json'))['conte_%07.2f' % T1]
    # 頬の細いリム（左＝琥珀、右＝青緑）：体の縁だけ（仮）
    edge = ImageChops.subtract(a_, a_.filter(ImageFilter.MinFilter(7))).filter(ImageFilter.GaussianBlur(2))
    gx = Image.linear_gradient('L').rotate(90).resize((W, H))
    for col, m in (((255, 176, 110), ImageChops.invert(gx)), ((90, 200, 200), gx)):
        mm = ImageChops.multiply(ImageChops.multiply(edge, m), a_).point(lambda v: int(v * 0.4))
        wl = Image.new('RGBA', (W, H), col + (0,)); wl.putalpha(mm); ch = Image.alpha_composite(ch, wl)
    return ch, pj, a_

def P2(r, k): return (r[k]['uv'][0] * W, r[k]['uv'][1] * H)
def face_box(r):
    qs = [P2(r, k) for k in ('eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow') if k in r]
    ex_ = max(max(q[0] for q in qs) - min(q[0] for q in qs), max(q[1] for q in qs) - min(q[1] for q in qs)); pad = 0.45 * ex_ + 20
    return (min(q[0] for q in qs) - pad, min(q[1] for q in qs) - pad, max(q[0] for q in qs) + pad, max(q[1] for q in qs) + pad)

def wlayer(name, kind, t):
    f = int(round((t - 250.0) * 24)) + 1
    for ff in (f, f - 1, f + 1):
        q = f'out/work/sabi_words/{name}/{kind}/f_{ff:04d}.png'
        if os.path.exists(q):
            im = Image.open(q).convert('RGBA'); return im if im.size == (W, H) else im.resize((W, H))
    return None

def lines(img, t, fb, want):
    parts = [wlayer('s3v1lines-slam_shatter_x2', 'ghost', t), wlayer('s3v1lines-slam_shatter_x2', 'text', t)]
    al = None
    for im in parts:
        if im is not None: al = im.split()[3] if al is None else ImageChops.lighter(al, im.split()[3])
    if al is None or not al.getbbox(): return img, None
    x0, y0, x1, y1 = al.getbbox(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    best = None
    for s_ in (0.85, 0.72, 0.6):
        for tx in range(40, W - 39, 16):
            for ty in range(30, H - 29, 16):
                hw, hh = (x1 - x0) * s_ / 2, (y1 - y0) * s_ / 2
                a0, a1, b0, b1 = tx - hw, tx + hw, ty - hh, ty + hh
                if a0 < 10 or a1 > W - 10 or b0 < 8 or b1 > H - 8: continue
                if not (a1 < fb[0] or a0 > fb[2] or b1 < fb[1] or b0 > fb[3]): continue
                cst = abs(tx - want[0]) + abs(ty - want[1]) * 1.3 + 400 * (0.85 - s_)
                if best is None or cst < best[0]: best = (cst, tx, ty, s_)
    if not best: return img, None
    _, tx, ty, s_ = best
    mv = lambda im: im.transform((W, H), Image.AFFINE, (1 / s_, 0, cx - tx / s_, 0, 1 / s_, cy - ty / s_), resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    gh, tx_ = [mv(im) if im is not None else None for im in parts]
    if gh is not None:
        ga = gh.split()[3].filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.5))
        glow = Image.merge('RGB', [ga.point(lambda v, cc=cc: int(v * cc / 255)) for cc in (255, 196, 150)])
        img = Image.merge('RGBA', (*ImageChops.add(img.convert('RGB'), glow).split(), Image.new('L', (W, H), 255)))
    if tx_ is not None:
        sh = Image.new('RGBA', (W, H), (8, 9, 14, 0)); sh.putalpha(tx_.split()[3].point(lambda v: int(v * 0.7)).filter(ImageFilter.GaussianBlur(8)))
        img.alpha_composite(sh); img.alpha_composite(tx_)
    return img, (tx_.split()[3].getbbox() if tx_ is not None else None)

def veil(img, fb, k):
    fx_, fy_ = (fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2
    m_ = Image.new('L', (W, H), 0); ImageDraw.Draw(m_).ellipse([fx_ - W * 0.30, fy_ - H * 0.55, fx_ + W * 0.30, fy_ + H * 0.60], fill=255)
    m_ = ImageChops.invert(m_.filter(ImageFilter.GaussianBlur(90))).point(lambda v: int(255 * (k * 0.45 + (v / 255) * (1 - k * 0.45)) * min(1.0, k * 1.6)))
    wh = Image.new('RGBA', (W, H), (255, 248, 234, 255)); img = Image.composite(wh, img, m_)
    return ImageChops.screen(img, img.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.4)))

WANT = {'right_low': (W * 0.80, H * 0.80), 'left_low': (W * 0.20, H * 0.80), 'top': (W * 0.5, H * 0.12), 'none': None}
def compose(job, t, tag=None, lyr='none', slam=False, out_id=None, nobody=False, tilt=0):
    img, st = sky(t)
    if nobody:
        r = None; fb = (W, H, W, H)
    else:
        ch, r, a_ = body(job, t, tag); fb = face_box(r)
        img = Image.alpha_composite(img, ch)
        if st['swirl'] or st['rise']:      # 手前にも少し（体の上には描かない）
            fr_ = SB3.motes('swirl' if st['swirl'] else 'rise', t + 1, 177)
            fr_.putalpha(ImageChops.multiply(fr_.split()[3], ImageChops.invert(a_.filter(ImageFilter.MaxFilter(15))).point(lambda v: int(v * 0.55))))
            img = Image.alpha_composite(img, fr_)
    lb = None
    if WANT.get(lyr): img, lb = lines(img, t, fb, WANT[lyr])
    if slam:
        sl = wlayer('s3v1slam4-onlybig_slam_shatter_x2', 'text', t)
        if sl is not None:
            gb = sl.filter(ImageFilter.GaussianBlur(10)); gb.putalpha(gb.split()[3].point(lambda v: min(255, int(v * 1.2))))
            img.alpha_composite(gb); img.alpha_composite(sl); lb = sl.split()[3].getbbox()
    if st['white']: img = veil(img, fb, st['white'])
    img = img.convert('RGB'); os.makedirs(OD, exist_ok=True)
    fn = f'{OD}/{out_id}.png'; img.save(fn)
    return fn, r, fb, lb

# ------------------------------------------------------------ 検査
def mouth_dark(job, t, tag=None):
    """口の中の暗い面積（px）：口の点のまわりの箱で、体の中の輝度 < 75 の画素（目・前髪にかからない箱）"""
    ch, r, a_ = body(job, t, tag)
    mx, my = P2(r, 'mouth'); L = abs(P2(r, 'chin')[1] - P2(r, 'brow')[1]); ex = L
    box = (int(mx - 0.28 * L), int(my - 0.20 * L), int(mx + 0.28 * L), int(my + 0.22 * L))
    A = np.asarray(ch.convert('RGBA')).astype(float)[box[1]:box[3], box[0]:box[2]]
    lum = A[..., :3] @ np.array([0.299, 0.587, 0.114]); m = (lum < 75) & (A[..., 3] > 200)
    return round(float(m.sum()) / (L * L) * 1000, 1), ex     # 顔の長さ（眉〜顎）の 2 乗あたり（‰）
def gaze_of(job, t, tag=None):
    d = JOBD[job] + ('/' + tag if tag else '')
    g = json.load(open(d + '/proj.json'))['conte_%07.2f' % S.T(t)]['gaze']
    return g

STILLS = [  # (out id, job, t, tag, lyr, slam, 期待する目線 'cam'|'off', 題, 2D の注記)
    ('01_254.50_akaten', 'main', 254.50, None, 'none', False, 'cam', '1 明転の途中 254.5（肩上、白が半分引く）', '白・空は仮'),
    ('02_256.05_utaeyo', 'main', 256.05, None, 'none', True, 'cam', '2 歌えよ！ 256.05（叩きつけを左へ）', '空は仮。字は本物'),
    ('03_260.50_hiki', 'main', 260.50, None, 'right_low', False, 'cam', '3 胸上へ引く 260.5（を の伸ばし）', '空は仮。行は本物'),
    ('04_263.15_katareyo', 'main', 263.15, None, 'none', True, 'cam', '4 語れよ！ 263.15（一段寄り）', '空は仮。字は本物'),
    ('05_267.50_kioku_rec', 'fix5', 267.50, None, 'left_low', False, 'off', '5 記憶を 267.5【推し】首 26°＋目で灯った字へ', '空・灰の字は仮。行は本物'),
    ('05A_267.50_kioku_cam', 'caseA', 267.50, None, 'left_low', False, 'cam', '5 記憶を 267.5【案A】カメラ目線', '空・灰の字は仮。行は本物'),
    ('06_275.40_do', 'main', 275.40, None, 'top', False, 'cam', '6 零れど「ど」275.4（目がカメラへ戻る）', '空・昇る色は仮。行は本物'),
    ('07_277.00_irodori_rec', 'main', 277.00, None, 'top', False, 'off', '7 彩りが 277.0【推し】左上の色を見る', '空（頂点）は仮。行は本物'),
    ('07A_277.00_irodori_cam', 'caseA', 277.00, None, 'top', False, 'cam', '7 彩りが 277.0【案A】カメラ目線', '空（頂点）は仮。行は本物'),
    ('08a_281.50_end', 'endface', 281.50, 'a', 'top', False, 'cam', '8 終わり (a) C3 の睨みのまま【推し】', '花吹雪は仮。行は本物'),
    ('08b_281.50_end', 'endface', 281.50, 'b', 'top', False, 'cam', '8 終わり (b) 決意が少しほどける', '花吹雪は仮。行は本物'),
    ('08c_281.50_end', 'endface', 281.50, 'c', 'top', False, 'cam', '8 終わり (c) 目元だけ緩める', '花吹雪は仮。行は本物'),
]
MOUTHS = [('m_ka', 262.15, 'か'), ('m_ta', 262.45, 'た'), ('m_re', 262.75, 'れ'), ('s4', 263.15, 'よ')]
SKYONLY = [('09_255.50_sky', 255.5, '9 空だけ 255.5（暖色が生まれる）'), ('09_266.00_sky', 266.0, '9 空だけ 266.0（全部の色相）'),
           ('09_277.00_sky', 277.0, '9 空だけ 277.0（頂点）'), ('10_283.10_end', 283.1, '10 283.1 終わりの画（空だけ、花吹雪が下へ）')]

def main():
    os.makedirs(OD, exist_ok=True)
    rows = []; chk = {}
    ref_dark, _ = mouth_dark('main', 255.40)
    for oid, job, t, tag, lyr, slam, gexp, title, note in STILLS:
        fn, r, fb, lb = compose(job, t, tag, lyr, slam, oid)
        g = gaze_of(job, t, tag); cam = max(g['camL'], g['camR']); cmin = min(g['camL'], g['camR'])
        ok_g = (cam <= 5.0) if gexp == 'cam' else (cmin >= 25.0)
        dk, ex = mouth_dark(job, t, tag)
        clip = None
        if lb: clip = lb[0] <= 1 or lb[1] <= 1 or lb[2] >= W - 1 or lb[3] >= H - 1
        chk[oid] = dict(t=t, gaze_expect=gexp, camL=g['camL'], camR=g['camR'], gaze_ok=ok_g, head_pitch=g['head_pitch'], neck_yaw=g['neck_yaw_vs_chest'],
                        pitchL=g['pitchL'], mouth_dark=dk, mouth_dark_ratio_vs_ta=round(dk / max(1, ref_dark), 2), words_touch_edge=clip)
        rows.append((fn, title, note, chk[oid]))
        print('LOG', oid, json.dumps(chk[oid], ensure_ascii=False), flush=True)
    for oid, t, title in SKYONLY:
        fn, *_ = compose('main', t, None, 'none', False, oid, nobody=True)
        rows.append((fn, title, '全部仮（2D ラフ）', None))
    for mid, t, ch in MOUTHS:
        dk, _ = mouth_dark('main', t); chk['mouth_' + ch] = dict(t=t, mouth_dark=dk, ratio=round(dk / max(1, ref_dark), 2), **{k: gaze_of('main', t)[k] for k in ('camL', 'camR')})
    chk['ref_ta_dark'] = ref_dark
    json.dump(chk, open(f'{OD}/checks.json', 'w'), ensure_ascii=False, indent=1)
    board(rows)
    faceboard(rows)

def board(rows):
    fT, fC, fS = ImageFont.truetype(FONT, 22), ImageFont.truetype(FONT, 14), ImageFont.truetype(FONT, 12)
    cw, chh, cap, cols = 480, 270, 50, 4
    n = len(rows); rws = (n + cols - 1) // cols
    B = Image.new('RGB', (cols * cw + (cols + 1) * 10, 74 + rws * (chh + cap + 10)), (24, 25, 30)); d = ImageDraw.Draw(B)
    d.text((12, 8), '3S 許可を取る静止画 v1（仕様 v2 §8）　480 の縮尺', font=fT, fill=(236, 236, 240))
    d.text((12, 42), '人物・眉 0.5・叩きつけ・行の字は本物。星空・色・零れ／昇り・花吹雪・明転の白は「仮（2D ラフ）」。目線＝黒目とカメラの角（カメラ 5° 以内／外す 25° 以上）', font=fS, fill=(190, 192, 200))
    for j, (fn, title, note, c) in enumerate(rows):
        x = 10 + (j % cols) * (cw + 10); y = 74 + (j // cols) * (chh + cap + 10)
        B.paste(Image.open(fn).resize((cw, chh), Image.LANCZOS), (x, y))
        d.text((x + 2, y + chh + 3), title, font=fC, fill=(232, 232, 238))
        g = '' if c is None else '目線 %.1f°/%.1f° %s' % (c['camL'], c['camR'], 'OK' if c['gaze_ok'] else 'NG')
        d.text((x + 2, y + chh + 24), f'{note}　{g}', font=fS, fill=(214, 170, 120) if '仮' in note else (176, 180, 190))
    B.save(f'{OD}/stills_board.jpg', quality=90); print('LOG board', f'{OD}/stills_board.jpg', flush=True)

def faceboard(rows):
    fC, fS = ImageFont.truetype(FONT, 14), ImageFont.truetype(FONT, 12)
    items = []
    for oid, job, t, tag, *_ in STILLS: items.append((job, t, tag, oid))
    for mid, t, ch in MOUTHS: items.append(('main', t, None, f'語れよ「{ch}」{t:.2f}'))
    items.append(('main', 255.40, None, '口の基準 255.4「た」'))
    cs, cols = 300, 5; rws = (len(items) + cols - 1) // cols
    B = Image.new('RGB', (cols * (cs + 8) + 8, 40 + rws * (cs + 46)), (24, 25, 30)); d = ImageDraw.Draw(B)
    d.text((10, 8), '3S v1 顔の切り抜き（960 から、眉〜顎の長さで大きさをそろえた。口の暗さ＝口の中の暗い画素÷顔の長さ²、‰）', font=ImageFont.truetype(FONT, 18), fill=(236, 236, 240))
    for j, (job, t, tag, name) in enumerate(items):
        ch, r, a_ = body(job, t, tag)
        bg = Image.new('RGBA', (W, H), (26, 24, 48, 255)); bg.alpha_composite(ch)
        L = abs(P2(r, 'chin')[1] - P2(r, 'brow')[1]); cx = (P2(r, 'chin')[0] + P2(r, 'brow')[0]) / 2; cy = (P2(r, 'chin')[1] + P2(r, 'brow')[1]) / 2
        hs = 0.95 * L
        cr = bg.crop((int(cx - hs), int(cy - hs), int(cx + hs), int(cy + hs))).resize((cs, cs), Image.LANCZOS)
        x = 8 + (j % cols) * (cs + 8); y = 40 + (j // cols) * (cs + 46)
        B.paste(cr.convert('RGB'), (x, y))
        g = gaze_of(job, t, tag); dk, _ = mouth_dark(job, t, tag)
        d.text((x + 2, y + cs + 2), name[:22], font=fC, fill=(232, 232, 238))
        d.text((x + 2, y + cs + 22), '目線 %.1f/%.1f°　口の暗さ %.1f‰' % (g['camL'], g['camR'], dk), font=fS, fill=(176, 180, 190))
    B.save(f'{OD}/face_board.jpg', quality=92); print('LOG faceboard', flush=True)
