"""3S 相手役の静止画 1〜7 のボード（480 の縮尺、out/conte/sabi3/v3/）。tools/sabi3_v3_stills.py boards TAG から呼ぶ。
人物・眉 0.5・叩きつけは本物の層。空・灰の言葉・立ち上る色・顔に当たる色の光は仮（2D ラフ）。"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import sabi3_v3_stills as V3
import sabi3_d1_comp as DC
SB = DC.SB
W, H = 480, 270
OD = 'out/conte/sabi3/v3'
FONT = DC.FONT
GREY = (150, 156, 172)
fT = ImageFont.truetype(FONT, 13); fS = ImageFont.truetype(FONT, 11); fH = ImageFont.truetype(FONT, 18)

def faded_sky(t, seed=5):
    """褪せた世界（前半、相手役の案）：寒色と灰。灰の言葉が砂のように零れ続ける。色は無い"""
    g = np.linspace(0, 1, H)[:, None] ** 1.3
    top, bot = np.array((12, 14, 24.)), np.array((40, 42, 54.))
    img = (top + (bot - top) * g[..., None]) * np.ones((1, W, 1))
    a = 0.22 * DC.BM[..., None]
    img = img * (1 - a) + np.array((118, 124, 142.))[None, None, :] * a
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); r = random.Random(seed)
    for i in range(1400):
        x = r.uniform(0, W); y = DC.band_y(x) + r.gauss(0, 20) if r.random() < 0.5 else r.uniform(0, H)
        A = int(255 * r.uniform(0.15, 0.55)); c = (170, 176, 196)
        d.point((x, y), fill=c + (A,))
    im.alpha_composite(lay)
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for i in range(26):     # 灰の言葉が零れる（句のまとまりで、少し下へ流れた跡）
        ph = SB.PHR[r.randrange(len(SB.PHR))][:6]; x = r.uniform(10, W - 40); y = (r.uniform(-40, H) + 14 * (t - 254)) % (H + 40) - 20
        lay_ = SB.phrase_layout(x, y, r.uniform(6, 8), ph, r, spread=0.8, ang=r.uniform(-0.3, 0.3) + math.pi / 2 * (r.random() < 0.3))
        SB.draw_phrase(gl, lay_, GREY, int(r.uniform(70, 140)))
        for ch, px, py, ss_, rot in lay_[:2]:
            ImageDraw.Draw(gl).line([(px, py - 2), (px, py - 10)], fill=GREY + (40,), width=1)
    im.alpha_composite(gl)
    return im

def rising_from_words(im, t, spots, seed=7, fr=None):
    """灰の言葉から色が立つ（仮）：零れる灰の句の字から、同じ字の形の色の薄片と光の点が上へほどけて昇る。雨の筋にしない（尾は短く、上ほど薄く・広がる）"""
    r = random.Random(seed); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for sx, sy, n in spots:
        ph = SB.PHR[r.randrange(len(SB.PHR))][:5]
        lay_ = SB.phrase_layout(sx, sy, 8, ph, r, spread=0.6, ang=r.uniform(-0.3, 0.3))
        SB.draw_phrase(lay, lay_, GREY, 170)
        for ch, px, py, ss_, rot in lay_:
            for k in range(n):
                u = (k + r.random()) / n; c = DC.PAL[r.randrange(8)]
                y = py - 6 - u * r.uniform(40, 110); x = px + r.gauss(0, 4 + 16 * u)
                A = int(230 * (1 - u) ** 1.2)
                if k % 3 == 0:
                    g = DC.tile(ch, max(5, int(ss_ * (1 + 0.5 * u))), c); g = g.copy(); g.putalpha(g.split()[3].point(lambda v, A=A: int(v * A / 255 * 0.7)))
                    lay.alpha_composite(g.rotate(r.gauss(0, 15), resample=Image.BICUBIC), (int(x - g.width / 2), int(y - g.height / 2)))
                else:
                    d.line([(x, y), (x, y + 3)], fill=c + (A // 2,), width=1); d.point((x, y), fill=c + (A,))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.8))); im.alpha_composite(lay)
    return im

def body_st(tag, t, color_light=0.0):
    src = f'out/work/sabi_conte/{tag}'; T1 = V3.T(t); key = 'conte_%07.2f' % T1
    b9 = Image.open(f'{src}/{key}.png').convert('RGBA')
    bp = f'{src}/conte_brow_{T1:07.2f}.png'
    if os.path.exists(bp):
        br = Image.open(bp).convert('RGBA'); br.putalpha(ImageChops.multiply(br.split()[3].point(lambda v: int(v * 0.5)), b9.split()[3])); b9 = Image.alpha_composite(b9, br)
    if color_light:      # 顔と白い髪に、下と横から色の光（仮）
        a = b9.split()[3]; gy = Image.linear_gradient('L').resize(b9.size)
        cols = Image.new('RGB', b9.size); px = np.zeros((b9.size[1], b9.size[0], 3), float)
        xs = np.linspace(0, 1, b9.size[0])[None, :, None]; ys = np.linspace(0, 1, b9.size[1])[:, None, None]
        px = np.array((255, 160, 90.)) * (1 - xs) + np.array((120, 200, 220.)) * xs
        px = px * (0.4 + 0.6 * ys) + np.array((230, 120, 170.)) * (1 - ys) * 0.3
        L = Image.fromarray(np.clip(px * np.ones((b9.size[1], b9.size[0], 1)), 0, 255).astype(np.uint8)).convert('RGBA')
        L.putalpha(a.point(lambda v: int(v * color_light)))
        rgb = ImageChops.screen(b9.convert('RGB'), Image.composite(L.convert('RGB'), Image.new('RGB', b9.size), L.split()[3]))
        b9 = Image.merge('RGBA', (*rgb.split(), a))
    pj = json.load(open(f'{src}/proj.json'))[key]
    return b9, pj

def crop_face(b9, r, cs=150):
    bg = Image.new('RGBA', b9.size, (26, 24, 48, 255)); bg.alpha_composite(b9)
    P2 = lambda k: (r[k]['uv'][0] * b9.size[0], r[k]['uv'][1] * b9.size[1])
    L = abs(P2('chin')[1] - P2('brow')[1]); cx = (P2('chin')[0] + P2('brow')[0]) / 2; cy = (P2('chin')[1] + P2('brow')[1]) / 2; hs = 0.85 * L
    return bg.crop((int(cx - hs), int(cy - hs), int(cx + hs), int(cy + hs))).resize((cs, cs), Image.LANCZOS).convert('RGB')

SPOTS2 = [(70, 250, 9), (400, 245, 9), (30, 175, 6), (450, 160, 6), (150, 262, 7), (330, 262, 7)]
def still2(tag, s, light=0.0, spots=SPOTS2, sky='faded'):
    t = s['t']; b9, r = body_st(tag, t, light); b = b9.resize((W, H), Image.LANCZOS)
    im = faded_sky(t) if sky == 'faded' else DC.sky(t)
    if t >= 268.7: im = rising_from_words(im, t, spots[:2 + int(min(4, (t - 268.7) / 1.8))], seed=int(t * 10))
    im = Image.alpha_composite(im, b)
    return im.convert('RGB'), b9, r

def gz(r): g = r['gaze']; return g['camL'], g['camR'], g['neck_yaw_vs_chest']
def board(fn, title, sub, items, crops=True, cols=4):
    """items：[(画 480, 顔の切り抜き or None, 1 行の説明)]"""
    rows = (len(items) + cols - 1) // cols; ch_ = 150 if crops else 0
    B = Image.new('RGB', (cols * 490 + 10, 56 + rows * (H + ch_ + 56)), (22, 22, 26)); d = ImageDraw.Draw(B)
    d.text((10, 6), title, font=fH, fill=(236, 236, 240)); d.text((10, 32), sub, font=fS, fill=(214, 172, 120))
    for i, (im, cr, lab) in enumerate(items):
        x = 10 + (i % cols) * 490; y = 56 + (i // cols) * (H + ch_ + 56)
        B.paste(im, (x, y))
        if cr is not None: B.paste(cr, (x + (480 - 150) // 2, y + H + 2))
        l1, _, l2 = lab.partition('　')
        d.text((x, y + H + ch_ + 4), l1[:36], font=fT, fill=(230, 230, 236)); d.text((x, y + H + ch_ + 4 + 17), (l1[36:] + ' ' + l2).strip(), font=fS, fill=(190, 194, 204))
    B.save(f'{OD}/{fn}', quality=90); print('LOG board', fn, flush=True)

def main(tag):
    os.makedirs(OD, exist_ok=True)
    S = {s['id']: s for s in V3.LIST}; chk = {}
    def lab(s, extra=''):
        cl, cr, ny = gz(body_st(tag, s['t'])[1]); chk[s['id']] = dict(t=s['t'], camL=cl, camR=cr, neck=ny)
        return f"{s['what']}　目線 {cl:.0f}°/{cr:.0f}°・首 {abs(ny):.0f}°{extra}"
    # 2 転換の 4 コマ
    it = []
    for k in ('t1', 't2', 't3', 'm2'):
        im, b9, r = still2(tag, S[k]); it.append((im, crop_face(b9, r), lab(S[k])))
    board('2_transition.jpg', '2 転換の 4 コマ（同じ画角）', '覚悟 → 目が離れる → 眉がほどける（笑わない）→ 口を閉じた微笑み。空・立ち上る色は仮', it, cols=4)
    # 3 275.9 の微笑み 3 案 × 首 20°／10°
    it = []
    for k in ('m1', 'm2', 'm3', 'm4', 'm5', 'm6'):
        im, b9, r = still2(tag, S[k]); it.append((im, crop_face(b9, r), lab(S[k])))
    board('3_smile_275.9.jpg', '3 275.9 口を閉じた微笑み（声の無い 0.5 秒）', '列＝目元だけ／目元＋口角 弱／比べる用 v2 の中。段＝首 20°／首 10°。480 の実寸。空・立ち上る色は仮', it, cols=3)
    # 4 歌いながらの微笑み
    it = []
    for k in ('s1', 's2', 's3', 's4'):
        im, b9, r = still2(tag, S[k]); it.append((im, crop_face(b9, r), lab(S[k])))
    board('4_singing_smile.jpg', '4 歌いながらの微笑み（目元＋口角 弱、歌う口は 0.5 倍）', '口の形ごとに崩れないか。空・立ち上る色は仮', it, cols=4)
    # 6 終わり
    it = []
    for k in ('e1', 'e2'):
        im, b9, r = still2(tag, S[k]); it.append((im, crop_face(b9, r), lab(S[k])))
    board('6_end.jpg', '6 終わり（カメラを上げず、褪せはじめを見ても微笑んだまま）', '282.8 零れはじめた色を見る／283.6 声の後の口を閉じた微笑み。空・色は仮', it, cols=2)
    # 5 頂点
    it = []
    im, b9, r = still2(tag, S['p1'], light=0.22, spots=SPOTS2); it.append((im, crop_face(b9, r), lab(S['p1'], '・色の光 仮')))
    im, b9, r = still2(tag, S['p2'], spots=SPOTS2); it.append((im, crop_face(b9, r), lab(S['p2'])))
    board('5_peak_277.0.jpg', '5 頂点 277.0：肩上で顔と髪に色の光が当たる版／v3 の胸上', '色の光・空は仮（2D）', it, cols=2)
    # 1 前半の世界：褪せた空＋直した叩きつけ／今の虹の空
    it = []
    fa = lambda t3_: int(round((t3_ - V3.OFF - 96.8) * 24)) + 1
    for t3_, nm in ((256.05, '歌えよ！'), (263.15, '語れよ！')):
        f = fa(t3_); b, a_ = DC.body(f)
        sl = DC.wl('s3v3slam-onlybig_slam_shatter_x2', 'text', t3_)
        for sky, lb in (('faded', '褪せた世界（寒色と灰、灰の言葉が零れる。色は叩きつけの琥珀だけ）'), ('rainbow', '今の虹の空')):
            im = faded_sky(t3_) if sky == 'faded' else DC.sky(t3_)
            im = Image.alpha_composite(im, b)
            if sl is not None:
                gb = sl.filter(ImageFilter.GaussianBlur(5)); gb.putalpha(gb.split()[3].point(lambda v: min(255, int(v * 1.2)))); im.alpha_composite(gb); im.alpha_composite(sl)
            it.append((im.convert('RGB'), None, f'{t3_:.2f} {nm}：{lb}'))
    board('1_first_half_world.jpg', '1 前半の世界：褪せた空 と 今の虹の空（叩きつけは直した並び）',
          '歌えよ！＝歌 左上・え 左下（大きく）・よ 右上・！右下／語れよ！＝語 右・れよ！左（左右を返す）。行の字は叩きつけの間は出さない。人物は下書き d1 の画。空は仮', it, crops=False, cols=2)
    # 7 色の出どころの寄り（人物なし）
    im = faded_sky(272.0); im = rising_from_words(im, 272.0, [(120, 215, 14), (300, 228, 14), (420, 200, 10)], seed=3)
    big = Image.new('RGBA', (W, H)); big = faded_sky(272.0, seed=9)
    big = rising_from_words(big, 272.0, [(160, 200, 22), (330, 215, 22)], seed=4)
    board('7_color_source.jpg', '7 色の出どころ：灰の言葉から色が立つ（寄り、人物なし）', '零れる灰の句の字から、同じ字の形の色の薄片と光の点が上へほどけて昇る。全部仮（2D）',
          [(im.convert('RGB'), None, '広め：3 か所の灰の句から'), (big.convert('RGB'), None, '寄り：2 か所の灰の句から（字の形が残って昇る）')], crops=False, cols=2)
    json.dump(chk, open(f'{OD}/gaze_checks.json', 'w'), ensure_ascii=False, indent=0)
    print('LOG checks', json.dumps(chk, ensure_ascii=False), flush=True)
