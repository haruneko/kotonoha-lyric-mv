"""[r1080 11-26] tools/sabi_2d.py（1 番サビの 2D、960×540 固定）の解像度の倍率つきの写し。元のファイルは変えない。
S1R_W／S1R_H（既定 960×540）で描く大きさを決め、画素で直に書いた値（ぼかしの σ・膨らませる幅・ずらし・字の大きさ・歌詞の置き場 lyplace.json など）を
K＝H/540 倍する。K＝1 なら元と同じ画素（tools/r1080/s1_2d_r.py check で確かめる）。
入力の層（人物 fa_*/conte、歌詞 sabi_words、段の持ち主 lyown、Bメロ担当の rise の層）は大きさが違えば (W,H) へ伸ばして読む（1080 の層が無い間の試し用）。
  S1R_SRC：人物の連番（proj_anim.json つき）の置き場（既定は元と同じ out/work/sabi_conte/fa_<SRC_TAG>/conte）
  S1R_LYPLACE：歌詞の置き場（既定は元の fa_<SRC_TAG>/lyplace.json。中身は 960 の画素なので K 倍して使う）
  S1R_WORDS：sabi_words の置き場（既定 out/work/sabi_words）
  S1R_RISE：Bメロ担当の rise の層の置き場（既定は join_988.json の path）
place（置き場を決める）と own（段の持ち主を作る）は元の 960 で済んでいるので、この写しでは走らせない（元の lyplace.json を上書きしないため）。
--- 以下、元の説明 ---
サビ v8 の 2D（docs/conte_v6_fix3.md §2-11）：sabi_conte の 1 コマずつの連番（proj_anim.json つき）に、絵コンテ v6 の 2D を本番として重ねる。
tools/sabi_face_anim.py の FA_V8=1 から使う（単独でも：uv run --with pillow python3 tools/sabi_2d.py TAG）。
重ねるもの（下から）：
  背景：紺の階調＋前の曲の歌詞の句（小さく暗い 3 層、下へ漂う）。98.8〜99.70 は Bメロの終わりの灰紺から紺へ
  入り（98.8〜99.70）：Bメロ担当の柱の層（out/work/m2s/pillar_v7/add、スクリーン）＋最後の箔が上へ抜ける（§2-2）＋Bメロの終わりの灰の降る字と髪の束の引き継ぎ（§2-3）
  舞う彩り（sbS7、§2-6）：顔のまわりの輪の上を昇る字の形の箔（奥＝字の形のままぼかす／手前＝大きくぼけた箔 1〜2 枚）。127.05 から灰へ
  りりせ（寒色）＋照り返し（彩りの来る側の頬と髪の縁）＋入りの暗さ（Bメロと同じ −1.7 段 → 99.70 で L1）
  伸ばす先の 1 字「彩」（113.82〜120.9、bm00 と同じ光の輪・木の葉の揺れの傾き）。118.82〜119.18 は手の後ろの層
  歌詞（out/work/sabi_words/fuwa2_full-slam_shatter_x2）：叩きつけはそのまま、その後の行はカットごとに顔の反対側へ（切りの前で薄れ、切りの後にクッションで入り直す）。顔の上では影を弱める
  sbT（128.5〜128.9）：色の抜けた背景の句が落ちて横 0.48〜0.55 へ絞り込み、背景は間奏の色へ"""
import json, math, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
os.environ.setdefault('SB_SP', os.path.join(os.environ['LM_TMP'], 'sb'))
import sb_v7_panels as SB          # 絵コンテ v6 の 2D の部品（字の箔・句の花びら・階調）
from sb_v7_panels import glyph_tile, paste_c, phrase_layout, draw_phrase, foil, mixc, F, PHR, POOL, AMBER, VERM, PGOLD, GREY, SERIF, MIN
W0, H0 = 960, 540                     # 元の作業の大きさ（画素の値はこの大きさで決めた）
W, H = int(os.environ.get('S1R_W', W0)), int(os.environ.get('S1R_H', H0)); FPS, TS = 24, 96.8
K = H / H0                             # 画素の値の倍率（K＝1 で元と同じ）
assert abs(W / W0 - K) < 1e-9, (W, H)
def k(v): return v * K                  # 長さ（float）
def ki(v): return int(round(v * K))     # 長さ（int）
def kodd(v): n = int(round(v * K)); return n if n % 2 else n + 1      # 奇数の窓
def maxf(im, n):
    """PIL の MaxFilter(n) と同じ（端は端の画素の繰り返し）。大きい窓で PIL は遅いので scipy の分離できる最大値で"""
    import numpy as np
    from scipy import ndimage as ndi
    return Image.fromarray(ndi.maximum_filter(np.asarray(im), size=n, mode='nearest'), im.mode)
def minf(im, n):
    import numpy as np
    from scipy import ndimage as ndi
    return Image.fromarray(ndi.minimum_filter(np.asarray(im), size=n, mode='nearest'), im.mode)
def fit(im, resample=Image.BICUBIC):
    """入力の層を (W,H) に（同じ大きさならそのまま）"""
    return im if im.size == (W, H) else im.resize((W, H), resample)
V14 = os.environ.get('KP_V14') == '1'
FALL = float(os.environ.get('LY_FALL', '140'))
V15 = os.environ.get('KP_V15') == '1'
# v15（11-22 作者「彩りが立ち上ったあとの背景の色変えますか？」「サビ終わりは逆再生した感じで色がなくなるのが好ましい」）
#   色の世界の強さ world(t)：歌えよ！(99.70) から 1.2 秒で 0→1（閃光にしない）、125.9〜128.3 で 1→0（逆再生）
W_IN = (99.70, 100.90); W_OUT = (125.9, 128.3); T_REW = 126.2
SKY_C = ((14, 14, 40), (40, 24, 62))            # 色の夜：上 紺 → 下 深い葡萄色
SKY_G = ((34, 41, 66), (42, 44, 62))            # 終わり：間奏の頭の灰紺（通し v14 の 128.9 の画から）
PAL = ((255, 170, 84), (236, 104, 140), (60, 170, 176), (255, 214, 150))    # 琥珀・薔薇・青緑・淡い金
V17 = os.environ.get('KP_V17') == '1'
V17B = os.environ.get('KP_V17B') == '1'     # v17b（11-22 作者「歌詞が…表示が切れたり位置が飛んだりする」）：行ごとに置き場を 1 つ・段の持ち主の取りこぼしを無くす
if V17: SKY_C = ((22, 24, 58), (56, 34, 82))      # v17 作者「星空と認識できるくらいの間で少しだけ明るく」：空を持ち上げる（まだ夜）
def _ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def world(t):
    if not V15 or t < W_IN[0]: return 0.0
    return _ss((t - W_IN[0]) / (W_IN[1] - W_IN[0])) * (1 - _ss((t - W_OUT[0]) / (W_OUT[1] - W_OUT[0])))
def sink(t): return _ss((t - W_OUT[0]) / (W_OUT[1] - W_OUT[0])) if V15 else 0.0
def bg_v15(t):
    """空の階調（入りは紺から、終わりは間奏の灰紺へ）＋言葉から来る大きな色の場（横長の柔らかい明かり。丸いぼけにしない）。終わりは色の場が下へ沈みながら薄れる"""
    w = world(t); base = SKY_G if t >= W_OUT[0] else ((10, 14, 34), (22, 30, 62))
    img = bg_grad(mixc(SKY_C[0], base[0], w), mixc(SKY_C[1], base[1], w))
    if w <= 0.001: return img
    sw, sh = W // 8, H // 8; lay = Image.new('RGBA', (sw, sh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    dy = sink(t) * 0.55 * sh
    for (cx, cy, rx, ry, c, a, ph) in ((0.18, 0.86, 0.42, 0.30, PAL[0], 0.38, 0.0), (0.88, 0.66, 0.34, 0.26, PAL[1], 0.30, 2.1), (0.64, 0.06, 0.40, 0.22, PAL[2], 0.26, 4.2)):
        x = (cx + 0.03 * math.sin(0.21 * t + ph)) * sw; y = (cy + 0.025 * math.cos(0.17 * t + ph)) * sh + dy
        for kq in range(10, 0, -1):          # 外ほど薄い楕円を重ねる
            f = kq / 10; d.ellipse([x - rx * sw * f, y - ry * sh * f, x + rx * sw * f, y + ry * sh * f], fill=c + (int(255 * a * w * (1 - f) ** 1.3 * 0.8 + 1),))
    lay = lay.filter(ImageFilter.GaussianBlur(k(4))).resize((W, H), Image.BICUBIC)
    if V16:
        lay.putalpha(lay.split()[3].point(lambda v: int(v * 0.6))); img = Image.alpha_composite(img, milky(t, w))
    return Image.alpha_composite(img, lay)
V16 = os.environ.get('KP_V16') == '1'
# v16（11-22 作者「サビの背景は言葉の彩りの星空にするか」）：星＝Bメロの終わりに昇った言葉の彩り。光の点（明るいものだけ細い 4 方向の光条）と小さな字。丸いぼけは使わない
STARS = None
def star_list():
    global STARS
    if STARS is None:
        rng = random.Random(1616); STARS = []
        for i in range(330 if V17 else 230):
            gly = rng.random() < 0.3
            y = rng.uniform(0.0, 1.0) ** 1.35 * H0 * 0.98 * K          # 上ほど多い
            STARS.append(dict(x=rng.uniform(4, W0 - 4) * K, y=y, gly=gly, ch=POOL[int(rng.random() * len(POOL))], s=(rng.uniform(7, 12) if gly else rng.choice((1.0, 1.0, 1.0, 1.5, 1.5, 2.2))) * K,
                              c=rng.choice((PAL[0], PAL[0], PAL[1], PAL[2], PAL[3], PAL[3])), b=rng.uniform(0.45, 1.0), f=rng.uniform(0.2, 0.9), ph=rng.uniform(0, 6.3),
                              ta=99.70 + 1.9 * rng.random() ** 0.8, td=126.0 + 1.4 * rng.random(), D=rng.uniform(0.7, 1.0), tgt=rng.randint(0, 999), rot=rng.uniform(-15, 15)))
    return STARS
def draw_stars(img, t, recs):
    if not V16 or t < 99.70 or t > 128.0: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); gl = []
    cand = [r_ for r_ in recs if r_[0] >= 1 and r_[1]]
    for st in star_list():
        if t < st['ta']: continue
        u_in = min(1.0, (t - st['ta']) / 0.9); e_in = 1 - (1 - u_in) ** 3
        x, y = st['x'], st['y'] + k(36) * (1 - e_in)                   # 下から少し昇って自分の場所に着く（rise の箔の続き）
        a = st['b'] * (0.25 + 0.75 * e_in) * (0.85 + 0.15 * math.sin(2 * math.pi * st['f'] * t + st['ph']))      # またたき ±15%（芯の明るさ。大きな変化はない）
        col = st['c']; sz = st['s']
        if t >= st['td']:          # 逆再生：落ちて背景の句の字へ吸い込まれ、色が灰へ抜けて消える
            u = (t - st['td']) / st['D']
            if u >= 1: continue
            ph = cand[st['tgt'] % len(cand)][1] if cand else None
            if ph:
                _, xt, yt, _, _ = ph[st['tgt'] % len(ph)]
            else:
                xt, yt = x, H + k(20)
            e = u ** 2                                               # 下へ加速
            x = x + (xt - x) * e; y = y + (yt - y) * e
            col = mixc((200, 208, 235), col, u); a *= (1 - u ** 3)
        if a <= 0.02: continue
        A = int(255 * min(1.0, a * (1.2 if V17 else 1.0)))
        if st['gly']:
            gl.append((st, x, y, col, A))
        else:
            r_ = sz
            d.ellipse([x - r_ / 2, y - r_ / 2, x + r_ / 2, y + r_ / 2], fill=col + (A,))
            if sz >= 2.0 * K:          # 明るい星だけ細い光条
                L = k(6 + 4 * a)
                d.line([(x - L, y), (x + L, y)], fill=col + (int(A * 0.45),), width=max(1, ki(1))); d.line([(x, y - L), (x, y + L)], fill=col + (int(A * 0.45),), width=max(1, ki(1)))
    halo = lay.filter(ImageFilter.GaussianBlur(k(1.6))); img.alpha_composite(halo); img.alpha_composite(lay)
    for st, x, y, col, A in gl:
        paste_c(img, glyph_tile(st['ch'], int(st['s']), col + (int(A * 0.85),)).rotate(st['rot'], resample=Image.BICUBIC), x, y)
def milky(t, w):
    """淡い天の川：左下→右上の斜めの帯（琥珀→薔薇→青緑）。終わりは沈みながら薄れる"""
    sw, sh = W // 6, H // 6; lay = Image.new('RGBA', (sw * 2, sh * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for kq in range(12):
        u = kq / 11; c = mixc(PAL[2], mixc(PAL[1], PAL[0], min(1, u * 2)), max(0, u * 2 - 1)) if u > 0.5 else mixc(PAL[1], PAL[0], u * 2)
        cx = sw * (0.3 + 1.4 * u); cy = sh * (1.45 - 0.9 * u)
        d.ellipse([cx - sw * 0.28, cy - sh * 0.16, cx + sw * 0.28, cy + sh * 0.16], fill=c + (int((96 if V17 else 60) * w),))
    lay = lay.filter(ImageFilter.GaussianBlur(k(9))).crop((sw // 2, sh // 2, sw // 2 + sw, sh // 2 + sh)).resize((W, H), Image.BICUBIC)
    if sink(t) > 0: lay = lay.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -sink(t) * 0.5 * H), fillcolor=(0, 0, 0, 0))
    return lay
def ph_color(rr, w):
    """背景の句の色：句ごとに琥珀・薔薇・青緑・淡い金（色の世界の強さで灰と混ぜる）"""
    return mixc(PAL[int(rr * 997) % 4], (200, 208, 235), 0.62 * w)      # v14：段の下の縁から下へ落ちた字が薄れきるまでの距離（層の px）
TINT = (0.66, 0.70, 0.84)
def tf(f): return TS + (f - 1) / FPS
def fr(t): return int(round((t - TS) * FPS)) + 1
CUTS = [(1, 96.8, 103.2), (2, 103.2, 106.76), (3, 106.76, 110.3), (4, 110.3, 113.82), (5, 113.82, 117.35), (6, 117.35, 120.88), (7, 120.88, 128.6), (8, 128.6, 131.0)]
def cut_of(t): return [c for c, a, b in CUTS if a <= t < b][0]

class Ctx:
    def __init__(self, tag):
        src0 = f'out/work/sabi_conte/fa_{os.environ.get("SRC_TAG") or tag}/conte'      # SRC_TAG：3D の連番は別の版のを使う（2D だけ描き直す時）
        self.src = os.environ.get('S1R_SRC') or src0
        self.PA = json.load(open(self.src + '/proj_anim.json'))
        self.J = json.load(open('out/conte/v6/join_988.json'))
        self.words = os.environ.get('FA_WORDS', 'fuwa2_full-slam_shatter_x2')
        self.fl = json.loads(os.environ.get('KP_V8_FL', '[0.020, 1.15, 0.010]'))
        lp = os.environ.get('S1R_LYPLACE') or (src0 + '/../lyplace.json')
        self.lyp = json.load(open(lp)) if os.path.exists(lp) else None
        if self.lyp and K != 1:      # [r1080] 置き場（960 の画素）を K 倍
            self.lyp = {n_: ([v * K for v in xy] if isinstance(xy, list) else xy) for n_, xy in self.lyp.items()}
CTX = None

# ---------------------------------------------------------------- 投影（proj_anim.json）
def pj(t):
    return CTX.PA.get(str(fr(t)))
def P2(r, k): return (r[k]['uv'][0] * W, r[k]['uv'][1] * H)
def face_poly(r, k=1.7):
    pts = [P2(r, n) for n in ('eyeL', 'eyeR', 'brow', 'nose', 'mouth', 'chin', 'cheekL', 'cheekR') if n in r]
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    pts = sorted(pts, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts], (cx, cy)
def face_mask(r, grow=0, k=1.7):
    poly, _ = face_poly(r, k); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    return maxf(m, ki(grow) * 2 + 1) if grow else m
def face_px(r):
    """顔の幅（px）の目安：目の間の距離の 3.2 倍"""
    a, b = P2(r, 'eyeL'), P2(r, 'eyeR'); return max(k(40.0), math.dist(a, b) * 3.2)

# ---------------------------------------------------------------- 背景
def bg_grad(top=(10, 14, 34), bot=(22, 30, 62)):
    img = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / (H - 1); d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(top, bot)) + (255,))
    return img
_BGP = {}
def _bg_recs0(t):
    if V15:     # v15：背景の句の落ちる速さを 1.7 倍（毎秒 18/30/46px → 31/51/78px）。ゆっくり過ぎて宙に留まって見え、落ちきらなかった
        return SB.bg_phrases(98.8 + (t - 98.8) * float(os.environ.get('BG_FALL_K', '1.7')))
    return SB.bg_phrases(t)
def bg_recs(t):
    """[r1080] 句の並び（sb_v7_panels.bg_phrases は 960 の画素で決める）を K 倍：位置・字の大きさ・層のぼけ。乱数の引き方は元と同じ"""
    rs = _bg_recs0(t)
    if K == 1: return rs
    return [(li, [(ch, x * K, y * K, s * K, rot) for ch, x, y, s, rot in ph], al, bl * K, rr) for li, ph, al, bl, rr in rs]
def draw_bg_phrases(img, t, recs, avoid=None, keep_out=(), alpha_k=1.0, peeled=None, fall=None):
    """前の曲の句（3 層）。avoid＝体のまわり（L）、keep_out＝歌詞の枠（矩形）。peeled：句の番号 → 剥がれた度合い 0〜1（剥がれると 3 割暗い灰）"""
    for li in range(3):
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); bl = None
        for i, (l, ph, al, b, rr) in enumerate(recs):
            if l != li: continue
            bl = b; fill = ph_color(rr, world(t)) if V15 else (200, 208, 235); a = al
            if peeled and i in peeled:
                pk = peeled[i]; fill = mixc(tuple(int(v * 0.7) for v in (200, 208, 235)), mixc((236, 200, 160), fill, 0.25), pk); a = int(al * (1 - 0.15 * pk))
            if fall: ph = fall(ph, li)
            if not V15:      # v15：句ごと消すのをやめる（体のそば・歌詞の枠に触れた瞬間に句が丸ごと消え、落ちきらなかった）
                if avoid is not None and any(avoid.getpixel((min(W - 1, max(0, int(x))), min(H - 1, max(0, int(y))))) > 0 for _, x, y, _, _ in ph): continue
                if any(bx[0] - k(30) < x < bx[2] + k(30) and bx[1] - k(30) < y < bx[3] + k(30) for bx in keep_out for _, x, y, _, _ in ph): continue
            draw_phrase(lay, ph, fill, int(a * alpha_k))
        if bl: lay = lay.filter(ImageFilter.GaussianBlur(bl))
        if V15 and keep_out:      # 歌詞の枠の上だけ、なだらかに 2 割まで沈める（句は落ち続け、枠を抜ければ戻る）。体の後ろは人物が隠すだけ
            km = Image.new('L', (W, H), 0); kd = ImageDraw.Draw(km)
            for bx in keep_out: kd.rectangle([bx[0] - k(20), bx[1] - k(20), bx[2] + k(20), bx[3] + k(20)], fill=205)
            km = km.filter(ImageFilter.GaussianBlur(k(22))); lay.putalpha(ImageChops.multiply(lay.split()[3], ImageChops.invert(km)))
        w_ = world(t)
        if w_ > 0.01:      # v15：句から来る明かり（句の形のまま大きくにじませる）
            gl = lay.filter(ImageFilter.GaussianBlur(k(9 + 4 * li))); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 2.2 * w_))))
            img.alpha_composite(gl)
        img.alpha_composite(lay)

# ---------------------------------------------------------------- v15：逆再生の箔の群れ（上の縁の外から降りて背景の句の字へ吸い込まれ、灰になる）
RET = None
def return_flock(img, t, recs, avoid):
    global RET
    if not V15 or V16 or not (126.4 <= t < 128.2): return      # v16 は星の落ちに置き換え
    if RET is None:
        rng = random.Random(1526); RET = []
        cand = [i for i, r_ in enumerate(recs) if r_[0] >= 1]
        for j in range(80):
            tl = 126.8 + 1.1 * (j / 79) ** 0.9 + rng.uniform(-0.08, 0.08); D = rng.uniform(0.6, 0.9)
            RET.append(dict(i=cand[j % len(cand)], k=rng.randint(0, 3), tl=tl, D=D, dx=rng.uniform(-50, 50) * K, c=rng.choice((PAL[0], PAL[0], PAL[1], PAL[2], PAL[3])), rot=rng.uniform(-20, 20)))
    for f_ in RET:
        u = (t - (f_['tl'] - f_['D'])) / f_['D']
        if not (0 <= u <= 1): continue
        ph = recs[f_['i']][1]
        if not ph: continue
        ch, xt, yt, st, _ = ph[f_['k'] % len(ph)]
        if avoid is not None and 0 <= int(xt) < W and 0 <= int(yt) < H and avoid.getpixel((int(xt), int(yt))) > 0: continue
        e = 1 - (1 - u) ** 2.2          # 速く入って、句の字の所で止まる（立ち上りで上の縁から抜けた箔の逆）
        y = -0.08 * H + (yt + 0.08 * H) * e; x = xt + f_['dx'] * (1 - u) ** 2
        foil(img, ch, x, y, st * (1.8 - 0.8 * u), 0.15 + 0.85 * u ** 3, mixc((200, 208, 235), f_['c'], u ** 1.3), rot0=f_['rot'] * (1 - u))

# ---------------------------------------------------------------- 入り（98.8〜99.70）
_CARRY = {}
def carry_layer():
    """§2-3：Bメロの終わり（握る手の最後のコマ）の灰の降る字（時・を・て・が）と横 0.72 の髪の束。Bメロ担当の画から、細い明るい形だけを抜き出す"""
    if 'img' in _CARRY: return _CARRY['img']
    src = os.environ.get('BM_LAST', 'out/work/m2s/fr_claspp8/f_0249.png')      # 11-16 v9：Bメロの最終版（fr_claspp8）
    bm = Image.open(src).convert('RGB').resize((W, H), Image.BICUBIC)
    g = bm.convert('L'); bgl = g.filter(ImageFilter.MedianFilter(kodd(21)))
    th = maxf(ImageChops.subtract(g, bgl).point(lambda v: 255 if v > 14 else 0), kodd(3))
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    d.rectangle([0, 0, W, H], fill=255)
    d.rectangle([int(0.30 * W), int(0.12 * H), int(0.60 * W), H], fill=0)        # 柱（柱の層が受け持つ）
    d.rectangle([int(0.52 * W), int(0.45 * H), W, H], fill=0)                    # 手（サビ側の人物が受け持つ）
    d.rectangle([int(0.78 * W), int(0.30 * H), W, H], fill=0)
    keep = ImageChops.multiply(th, m)
    if CTX.J.get('rise_layer_v13'):     # v13b：琥珀の箔は rise の層が受け持つので、引き継ぐのは灰の字と髪の束だけ（色の薄い画素）
        hsv = bm.convert('HSV'); sat = hsv.split()[1].point(lambda v: 255 if v < 60 else 0)
        keep = ImageChops.multiply(keep, sat)
    hair_m = keep                                           # 髪の束（横 0.72）も細い明るい形として keep に入る
    a = keep.filter(ImageFilter.GaussianBlur(k(0.8)))
    lay = bm.convert('RGBA'); lay.putalpha(a)
    _CARRY['img'] = (lay, hair_m); return _CARRY['img']

def pillar_layer(t, r0):
    """Bメロ担当の柱の層（黒地の RGB）。カメラが 99.36 から顔へ振り上がる分（上を向いた角度）だけ下へずらし、99.5 までに消す"""
    L = CTX.J[os.environ.get('PILLAR_KEY') or ('rise_layer_v13' if CTX.J.get('rise_layer_v13') else 'pillar_layer_v8')]      # v13：Bメロ担当の画面全体から昇る彩りの層があればそれを
    n = 145 + int(math.floor((t - L.get('first_time', 94.4)) * 24 + 1e-6))
    p = os.path.join(ROOT, os.environ.get('S1R_RISE') or L['path'], 'add', 'f_%04d.png' % min(n, 271))     # v9：Bメロ最終版の柱の層 pillar_v8
    if not os.path.exists(p): return None
    pl = Image.open(p).convert('RGB').resize((W, H))
    r = pj(t); dy = cam_tilt_px(r0, r)
    if abs(dy) > 0.5: pl = pl.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -dy), fillcolor=(0, 0, 0))
    k_ = 1.0 if t < 99.30 else max(0.0, 1 - (t - 99.30) / 0.20)
    if os.environ.get('KP_V13') == '1':
        if CTX.J.get('rise_layer_v13') and (not os.environ.get('PILLAR_KEY') or os.environ['PILLAR_KEY'].startswith('rise')):   # v15：rise_layer_v15 なども同じ扱い
            # v13b：画面全体から昇る彩りの層。箔の群れが自分で上の縁から抜けるので、振り上げのずれは 3 割だけ（抜けていく向きを消さない）、99.45〜99.65 で消す
            _tf = float(os.environ.get('RISE_FADE', '99.45'))
            dy *= float(os.environ.get('RISE_TILT_K', '0.3')); k_ = 1.0 if t < _tf else max(0.0, 1 - (t - _tf) / 0.2)
        else:
            k_ = 1.0 if t < 99.0 else max(0.0, 1 - (t - 99.0) / 0.2)     # v13：振り上げが 98.95 からなので早く消す（ずらした層の黒い縁を出さない）
    if abs(dy) > 0.5:
        bgc = pl.getpixel((W // 2, ki(2))); pl = Image.open(p).convert('RGB').resize((W, H)).transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -dy), fillcolor=bgc)
    if k_ < 1: pl = pl.point(lambda v: int(v * k_))
    return pl
def front_layer(t):
    """v15：Bメロ担当の rise の層の手前（人物の上に重ねる front_rgba）。後ろの層と同じ番号・同じ消え方（RISE_FADE の秒から 0.2 秒）"""
    key = os.environ.get('PILLAR_KEY')
    L = CTX.J.get(key) if key else None
    if not L: return None
    fo = os.environ.get('RISE_FRONT', 'front_rgba')
    n = 145 + int(math.floor((t - L.get('first_time', 94.4)) * 24 + 1e-6))
    p = os.path.join(ROOT, os.environ.get('S1R_RISE') or L['path'], fo, 'f_%04d.png' % min(n, int(L.get('last_file', 'f_0271.png')[2:6])))
    if not os.path.exists(p): return None
    fl = Image.open(p).convert('RGBA').resize((W, H))
    t0 = float(os.environ.get('RISE_FADE', '99.45')); k_ = 1.0 if t < t0 else max(0.0, 1 - (t - t0) / 0.2)
    if k_ < 1: fl.putalpha(fl.split()[3].point(lambda v: int(v * k_)))
    return fl
def cam_tilt_px(r0, r):
    """r0 のカメラから r のカメラへ、上を向いた角度ぶんの画面の縦のずれ（px、下へ＋）。遠くの背景のずれ"""
    f0, f1 = r0['cam']['fwd'], r['cam']['fwd']
    p0 = math.degrees(math.asin(max(-1, min(1, f0[2])))); p1 = math.degrees(math.asin(max(-1, min(1, f1[2]))))
    vf = 2 * math.degrees(math.atan(10.125 / r['cam']['lens']))
    return (p1 - p0) / vf * H

TAIL = None
FLOCK = None
def tail_flock(img, t):
    """v13：柱をやめたので、柱の尻の代わりに「箔の群れが上の縁から抜ける」：画面の幅に散った箔が 98.95 から加速して昇り、99.45〜99.65 に上の縁から抜ける（毎秒 0.6 画面以上）"""
    global FLOCK
    if FLOCK is None:
        rng = random.Random(1313); FLOCK = []
        for i in range(26):
            FLOCK.append(dict(x=rng.uniform(0.06, 0.94) * W, y0=rng.uniform(0.35, 1.05) * H, ch=POOL[int(rng.random() * len(POOL))], s=rng.uniform(22, 38) * K,
                              c=rng.choice((AMBER, AMBER, VERM, PGOLD)), rot=rng.uniform(-25, 25), te=rng.uniform(99.45, 99.65), ph=rng.uniform(0, 6), sw=rng.uniform(5, 14) * K))
    for f_ in FLOCK:
        if t < 98.95 or t > f_['te'] + 0.05: continue
        u = (t - 98.95) / (f_['te'] - 98.95); y = f_['y0'] + (-0.06 * H - f_['y0']) * (0.35 * u + 0.65 * u * u)
        x = f_['x'] + f_['sw'] * math.sin(t * 6 + f_['ph'])
        foil(img, f_['ch'], x, y, f_['s'], 0.15 + 0.35 * u, f_['c'], rot0=f_['rot'])

def tail_foils(img, t):
    """§2-2：柱の最後の箔（尻）が画面の中を毎秒 0.6 画面以上の速さで上へ動き、99.5〜99.6 に上の縁から抜ける"""
    global TAIL
    if TAIL is None:
        rng = random.Random(99); TAIL = []
        pu = CTX.J['pillar']['screen_u_after_pan']
        for i in range(11):
            TAIL.append(dict(x=(pu + rng.uniform(-0.06, 0.06)) * W, y0=rng.uniform(0.38, 0.82) * H, ch=POOL[int(rng.random() * len(POOL))], s=rng.uniform(26, 40) * K,
                             c=rng.choice((AMBER, AMBER, VERM, PGOLD)), rot=rng.uniform(-25, 25), te=99.50 + 0.10 * i / 10, ph=rng.uniform(0, 6)))
    for f_ in TAIL:
        if t < 98.95 or t > f_['te'] + 0.05: continue
        # 98.95 から動き始め、加速して te に上の縁（y = −0.06H）を抜ける。速さは常に 0.6 H/秒 以上
        u = (t - 98.95) / (f_['te'] - 98.95); y = f_['y0'] + (-0.06 * H - f_['y0']) * (0.35 * u + 0.65 * u * u)
        x = f_['x'] + k(8) * math.sin(t * 6 + f_['ph'])
        foil(img, f_['ch'], x, y, f_['s'], 0.15 + 0.35 * u, f_['c'], rot0=f_['rot'])

# ---------------------------------------------------------------- 舞う彩り（sbS7、§2-6）
PET = None
def petal_schedule():
    """同時に 12〜18 枚。120.9 に 3 枚 → 124.1 で最大 18 枚 → 126.4 まで保ち、127.05 からその量のまま灰へ。字の高さ 5〜8%H、寿命 3.0〜3.6 秒"""
    rng = random.Random(1916); out = []
    NS = 34
    for s in range(NS):
        a = 120.9 if s < 5 else 120.9 + (123.0 - 120.9) * ((s - 4) / (NS - 5)) ** 0.8
        t = (a - 1.2 + 0.2 * s) if s < 5 else a + rng.uniform(0, 0.3)      # 最初の数枚は 120.9 にもう舞っている
        if s < 5: ang0 = (0.02, 0.98, 0.10, 0.95, 0.06)[s]                   # v9：最初の数枚は顔の横（大寄りでも画の中・体の外）
        while t < 128.6:
            life = rng.uniform(3.0, 3.6)
            front = (s % 9 == 4)          # 手前の大きくぼけた箔（同時に 1〜2 枚）
            out.append(dict(t0=t, life=life, ang=(ang0 if s < 5 and t < 121.5 else rng.uniform(0, 1)), rad=rng.uniform(0.25, 0.40), front=front and s in (4, 13, 22),
                            ch=POOL[int(rng.random() * len(POOL))], h=rng.uniform(0.05, 0.08) * H * (2.0 if front else 1.0),
                            c=rng.choice((AMBER, AMBER, AMBER, VERM, PGOLD)), rot=rng.uniform(-18, 18), sw=rng.uniform(0.03, 0.05) * W,
                            sp=rng.uniform(2.0, 3.0), sph=rng.uniform(0, 6.28), rise=rng.uniform(22, 42) * K))
            t += life + rng.uniform(0.0, 0.25)
    return out
def col_at(t): return 1.0 if t < 127.05 else max(0.0, 1 - (t - 127.05) / (128.9 - 127.05))
def petals(img_back, img_front, t, r, masks, boxes):
    """顔から画面幅 0.25〜0.4 の輪の上で生まれ、横に 0.03〜0.05 揺れながら昇る。顔の前と体のそばには置かない（masks）。歌詞の枠（boxes）も避ける"""
    global PET
    if PET is None: PET = petal_schedule()
    _, (cx, cy) = face_poly(r); col = col_at(t); n = 0
    t_real = t; g_rew = 0.0
    if V15:
        col = max(world(t), 0.0) if t >= W_OUT[0] else 1.0
        if t > T_REW: g_rew = min(1.0, (t - T_REW) / 1.7); t = T_REW - (t - T_REW) * 1.6      # 逆再生：自分の道筋を 1.6 倍速で巻き戻し、生まれた所へ戻る
    for p in PET:
        u = (t - p['t0']) / p['life']
        if not (0 <= u <= 1): continue
        # 輪の上の角度：顔の上と横（下 90° の扇は体なので使わない）。角度は −200°〜20°（画面の上が −90°）
        th = math.radians(-178 + 176 * p['ang'])      # 顔の上の半円（体にかからない）
        x0 = cx + math.cos(th) * p['rad'] * W; y0 = cy + math.sin(th) * p['rad'] * W * 0.40 + k(30)
        el = t - p['t0']
        x = x0 + p['sw'] * math.sin(el * 2 * math.pi / p['sp'] + p['sph']); y = y0 - p['rise'] * el
        if not (-k(60) < x < W + k(60) and -k(60) < y < H + k(60)): continue
        xi, yi = int(x), int(y)
        inside = 0 <= xi < W and 0 <= yi < H
        if p['front'] and inside and any(m.getpixel((xi, yi)) > 0 for m in masks): continue          # 手前の箔は顔・体のそばに置かない
        if not p['front'] and inside and masks[1].getpixel((xi, yi)) > 0: continue                 # 奥の箔は顔の前に置かない（体の後ろは隠れるだけ）
        hid = (not p['front']) and inside and masks[0].getpixel((xi, yi)) > 0
        if p['front'] and any(b[0] - k(20) < x < b[2] + k(20) and b[1] - k(20) < y < b[3] + k(20) for b in boxes): continue
        if n >= 18: break                       # 同時に 18 枚まで（見えている数）
        c = mixc(p['c'], GREY, col)
        lu = 1 - (1 - u) * (1 - g_rew) if g_rew > 0 else u      # 巻き戻しの間に薄れて、生まれた所で消える
        if p['front']:
            foil(img_front, p['ch'], x, y, p['h'], lu, c, rot0=p['rot'], far=True)
        else:
            foil(img_back, p['ch'], x, y, p['h'], lu, c, rot0=p['rot'], far=False)      # 奥：字の形のまま（層ごと軽くぼかす）
        if not hid: n += 1
    return n

# ---------------------------------------------------------------- りりせ
def char_img(t, r, warm=0.0, sweep=None, dark=None):
    f = fr(t); p = f'{CTX.src}/f_{f:04d}.png'
    ch = fit(Image.open(p).convert('RGBA'))
    if V14 and t < 99.70:       # v14：入りの口元〜首の寄りを上の縁のまま 1.07 倍に（70mm→75mm 相当）。下の縁の指先のかけらを画の外へ（上の縁は変えない＝目は入らない）
        k_ = float(os.environ.get('V14_IN_ZOOM', '1.07')); ch = ch.transform((W, H), Image.AFFINE, (1 / k_, 0, W / 2 * (1 - 1 / k_), 0, 1 / k_, 0), resample=Image.BICUBIC)
    rr, g, b, a = ch.split()
    m = TINT if dark is None else tuple(TINT[i] * dark[i] for i in range(3))
    ch = Image.merge('RGBA', (rr.point(lambda v: v * m[0]), g.point(lambda v: v * m[1]), b.point(lambda v: v * m[2]), a))
    if warm > 0 or sweep is not None:      # 照り返し：彩りの来る側（画の右）の頬と髪の縁だけ。頬 0.26→0.4（§2-6）
        poly, (cx, cy) = face_poly(r); fw = max(p_[0] for p_ in poly) - min(p_[0] for p_ in poly)
        sideg = Image.linear_gradient('L').rotate(90).resize((W, H)).transform((W, H), Image.AFFINE, (1, 0, -(cx - W / 2) * 1.0, 0, 1, 0)).point(lambda v: max(0, (v - 128) * 2))
        near = Image.new('L', (W, H), 0); ImageDraw.Draw(near).ellipse([cx - fw * 1.3, cy - fw * 1.6, cx + fw * 1.5, cy + fw * 1.1], fill=255); near = near.filter(ImageFilter.GaussianBlur(k(20)))
        fm = ImageChops.multiply(face_mask(r, 10).filter(ImageFilter.GaussianBlur(k(22))), sideg).point(lambda v: int(v * warm))
        edge = ImageChops.subtract(a, minf(a, kodd(9))).filter(ImageFilter.GaussianBlur(k(2)))
        edge = ImageChops.multiply(ImageChops.multiply(edge, near), sideg).point(lambda v: int(v * 0.45 * min(1.0, warm / 0.26)))
        mm = ImageChops.lighter(fm, edge)
        if sweep is not None:
            bx = cx + k(-160 + 320 * sweep)
            sw = Image.new('L', (W, H), 0); ImageDraw.Draw(sw).polygon([(bx - k(30), cy - k(10)), (bx + k(0), cy - k(10)), (bx + k(50), cy + k(110)), (bx + k(20), cy + k(110))], fill=135)
            mm = ImageChops.lighter(mm, ImageChops.multiply(sw.filter(ImageFilter.GaussianBlur(k(22))), a))
        mm = ImageChops.multiply(mm, a)
        wl = Image.new('RGBA', (W, H), (255, 186, 110, 0)); wl.putalpha(mm)
        ch = Image.alpha_composite(ch, wl)
    return ch, a
def body_block(alpha, grow=28): return maxf(alpha.point(lambda v: 255 if v > 20 else 0), ki(grow) * 2 + 1)

# ---------------------------------------------------------------- 伸ばす先の 1 字「彩」
GLYPH_CH = '彩'
def glyph_rot(t):
    A, P, Z = CTX.fl
    if V14:      # v14：傾きは横の揺れに合わせた ±6° だけ（弾み・すり抜けの弱めなし）。sabi_keypose の KP_V14 の flut と同じ位相
        th = 2 * math.pi * (t - 113.82) / P - math.pi / 2
        return math.degrees(0.10 * math.cos(th) * min(1.0, max(0.0, (t - 113.82) / 0.6)))
    th = 2 * math.pi * (t - 113.82) / P - math.pi / 2
    env = min(1.0, max(0.0, (t - 113.82) / 0.6)) * (1.0 if t < 120.4 else max(0.0, 1 - (t - 120.4) / 0.5))
    env *= 1 - 0.6 * min(1.0, max(0.0, (t - 118.4) / 0.3), max(0.0, (119.6 - t) / 0.3))
    kick = 0.0
    if os.environ.get('KP_V13') == '1' and t >= 117.0:      # v13：117.0 の弾みで少し回る
        kick = 9.0 * ((t - 117.0) / 0.08 if t < 117.08 else math.exp(-(t - 117.08) / 0.15))
    return math.degrees(0.28 * math.cos(th) * env) + kick
def glyph(img, t, r, col=1.0, blur=0.0):
    if os.environ.get('NO_GLYPH') == '1': return None      # v19（11-22 作者「サビの彩消しましょう。視線は彩を追うでいいです」）：字も光の輪も描かない（3D の視線は見えない道筋を追ったまま）
    g_ = r.get('glyph')
    if not g_ or not (113.82 <= t < 120.9): return None
    u, v, z = g_['uv']; x, y = u * W, v * H
    if not (-k(80) < x < W + k(80) and -k(80) < y < H + k(80)): return (x, y, 0)
    s = int(0.030 / max(z, 0.2) * (r['cam']['lens'] / 36) * W)
    R = int(s * 3.2); halo = Image.new('RGBA', (R * 2, R * 2), (0, 0, 0, 0)); hd = ImageDraw.Draw(halo)
    for i in range(R, 0, -2):          # 光の輪：暖かい白の放射状の明かり（bm00 の「彩」と同じ作り）
        k_ = 1 - i / R; hd.ellipse([R - i, R - i, R + i, R + i], fill=mixc((255, 236, 200), GREY, col) + (int(70 * k_ ** 1.6),))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    paste_c(lay, halo.filter(ImageFilter.GaussianBlur(R * 0.08)), x, y)
    gg = glyph_tile(GLYPH_CH, s, mixc((255, 240, 205), (205, 210, 225), col) + (255,), font=SERIF).rotate(-glyph_rot(t), resample=Image.BICUBIC)
    gl = gg.filter(ImageFilter.GaussianBlur(s * 0.18)); paste_c(lay, gl, x, y); paste_c(lay, gl, x, y); paste_c(lay, gg, x, y)
    if blur > 0: lay = lay.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(lay)
    return (x, y, s)

# ---------------------------------------------------------------- 歌詞（fuwa2 の層、カットごとのずらし）
def lyr_layers(t):
    out = []
    for kind in ('ghost', 'text'):
        p = f'{WORDS}/{CTX.words}/{kind}/f_{round(t * 24) - round(43.82 * 24) + 1:04d}.png'
        out.append(Image.open(p).convert('RGBA').resize((W, H)) if os.path.exists(p) else None)
    return out
WORDS = os.environ.get('S1R_WORDS', 'out/work/sabi_words')
SPLIT = ki(215); SPLIT_B = ki(308)          # [r1080] 層の px は K 倍。行の上の段（A：句の前半）と下の段（B：句の後半）の境（層の px）
def band(im, which, t=None, kind='text'):
    if im is None: return None
    if V14 and which in ('A', 'B') and t is not None:
        m = own_mask(t, which, kind)
        if m is not None:
            a = ImageChops.multiply(im.split()[3], m); o = im.copy(); o.putalpha(a); return o
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    if which == 'A': d.rectangle([0, 0, W, SPLIT], fill=255)
    elif which == 'B': d.rectangle([0, SPLIT, W, SPLIT_B], fill=255)      # v10：下の段の行だけ（前の行の落ちて散る字を入れない）
    else: d.rectangle([0, 0, W, H], fill=255)
    a = ImageChops.multiply(im.split()[3], m.filter(ImageFilter.GaussianBlur(k(4)))); o = im.copy(); o.putalpha(a); return o
def shift(im, dx, dy):
    if im is None or (abs(dx) < 0.5 and abs(dy) < 0.5): return im
    return im.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
def fade(im, k):
    if im is None or k >= 0.999: return im
    o = im.copy(); o.putalpha(im.split()[3].point(lambda v: int(v * max(0.0, k)))); return o

# ---------------------------------------------------------------- v14：字のかたまりを追って「どの段で生まれた字か」で分ける
# 11-22 作者「歌詞がこぼれるやつ、落ちる先から表示が変な地平線？みたいのに隠される」：band() の矩形（下の段＝層の y 215〜308）の下の縁で、
#   落ちて散る字の下が切れていた。v14 は 1 コマずつ字のかたまりを追い、生まれた段（A：〜215、B：215〜308）の字は落ちても付いていく。
#   ほかの段の落ちる字は入らない（v10 の「前の行の散る字を入れない」はそのまま）。段の下の縁より下へ落ちた分は FALL px かけて滑らかに薄れる
OWN_DIR = None
FA_WORDS_A = os.environ.get('FA_WORDS_A')      # v17b：上の段の字だけの層（tools/sabi_words_keep.py）
def own_dir(): return os.environ.get('LY_OWN_DIR') or f'{CTX.src}/../lyown_{CTX.words}'
def own_mask(t, which, kind):
    p = f'{own_dir()}/{which}_{fr(t):04d}.png'
    if not os.path.exists(p): return None
    m = fit(Image.open(p).convert('L'), Image.BILINEAR)      # [r1080] 段の持ち主は 960 で作った物を伸ばして使う
    if kind == 'ghost': m = maxf(m, kodd(17)).filter(ImageFilter.GaussianBlur(k(5)))
    return m
def build_own(tag):
    raise SystemExit('[r1080] build_own は元の tools/sabi_2d.py で（段の持ち主は 960 で作った物を伸ばして使う）')
    """98.8〜128.95 の text 層を順に見て、段ごとの持ち主の画（L、薄れ込み）を lyown_<words>/{A,B}_####.png に書く"""
    import numpy as np
    from scipy import ndimage as ndi
    od = own_dir(); os.makedirs(od, exist_ok=True)
    prev = None; ys = np.arange(H, dtype=np.float32)[:, None]
    def fade_below(y0):
        k_ = np.clip((ys - y0) / k(FALL), 0, 1); k_ = k_ * k_ * (3 - 2 * k_); return np.broadcast_to(1 - k_, (H, W))
    FA_, FB_ = fade_below(SPLIT), fade_below(308)
    nown = {}
    for f in range(fr(98.8), fr(128.95) + 1):
        t = tf(f); im = lyr_layers(t)[1]
        if im is None: prev = None; continue
        a = np.asarray(im.split()[3]) > 12
        # v17b（11-22）：「彩りが」の層では落ちる「彩」「り」「が」が下の段「ららららららら」を横切り、かたまりがつながって下の段の字が抜けた。
        #   上の段（S1-4 の「彩りが」）だけを描いた層（FA_WORDS_A）がある所では、その字を先に上の段に付け、残りの字だけで持ち主を追う
        aA = None      # FA_WORDS_A はカンマ区切りで複数（S1-3・S1-4 の上の段）。どれかにある所は和
        for nA in (FA_WORDS_A or '').split(','):
            pA = f'out/work/sabi_words/{nA}/text/f_{round(t * 24) - round(43.82 * 24) + 1:04d}.png'
            if nA and os.path.exists(pA):
                x_ = np.asarray(Image.open(pA).split()[3]) > 12; aA = x_ if aA is None else (aA | x_)
        if aA is not None: a = a & ~aA
        lab, n = ndi.label(ndi.binary_dilation(a, iterations=3))
        own = np.zeros((H, W), np.uint8)          # 0 なし 1 A 2 B 3 ほか
        if n:
            idx = np.arange(1, n + 1)
            cy = ndi.center_of_mass(np.ones_like(lab), lab, idx); sl = ndi.find_objects(lab)
            for i, (yy, xx) in zip(idx, cy):
                msk = lab == i; o = 0
                if aA is None and (not V17B or in_slam(t)) and sl[i - 1][0].stop - sl[i - 1][0].start > 90: own[msk] = 4; continue      # v17b：叩きつけの間だけ（ほかでは落ちる字が行に触れると行ごと消えていた）      # 行の字より大きいかたまり（叩きつけの大きな字・その欠片の帯）は段に入れない
                if prev is not None:
                    cnt = [int(np.count_nonzero(pc[msk])) for pc in prev]
                    if max(cnt) > 0: o = int(np.argmax(cnt)) + 1
                if o == 0: o = 1 if yy < SPLIT else (2 if yy < 308 else 3)
                own[msk] = o
        prev = [ndi.maximum_filter(own == c, size=29) for c in (1, 2, 3)]       # 動いた分（1 コマ ±14px）まで同じ持ち主
        if aA is not None and aA.any():
            aAd = ndi.binary_dilation(aA, iterations=3)
            ovB = aAd & ndi.binary_dilation(own == 2, iterations=6)       # 下の段の字に重なった所は下の段にも残す（行が欠けない）
            own[aAd] = 1
            own2 = own.copy(); own2[ovB] = 2
        else: own2 = own
        for w_, code, fd in (('A', 1, FA_), ('B', 2, FB_)):
            m = (((own == code) | (own2 == code)) * fd * 255).astype(np.uint8)
            Image.fromarray(m, 'L').filter(ImageFilter.GaussianBlur(1.2)).save(f'{od}/{w_}_{f:04d}.png')
        nown[f] = int(n)
    print('LOG own', od, len(nown), 'frames', flush=True)

# 歌詞の置き場の区間：(帯, 秒 a, 秒 b, 置き場の名前)。置き場の (dx, dy) は lyplace.json（tools/sabi_2d.py place で顔・手・字の道筋を避けて決める）
SEGS = [('slam1', 'all', 99.30, 101.45), ('B1', 'B', 101.45, 103.20), ('B2', 'B', 103.20, 106.70),
        ('slam2', 'all', 106.70, 108.40), ('B3', 'B', 108.40, 110.30), ('B4', 'B', 110.30, 113.80),
        ('A5', 'A', 113.80, 117.35), ('B6', 'B', 117.35, 120.88), ('A7', 'A', 120.88, 128.95), ('B7', 'B', 122.65, 128.95)]
if V17B:      # 行（段）ごとに置き場は 1 つ：らららららら＝B12、ららららららら＝B34（叩きつけの間も、行だけの層 FA_ROWS_B をその置き場に出す）
    SEGS = [('slam1', 'all', 99.30, 101.45), ('B12', 'B', 101.45, 106.70), ('slam2', 'all', 106.70, 108.40), ('B34', 'B', 108.40, 113.80),
            ('A5', 'A', 113.80, 117.35), ('B6', 'B', 117.35, 120.88), ('A7', 'A', 120.88, 128.95), ('B7', 'B', 122.65, 128.95)]
SLAM_ROW = {'slam1': 'B12', 'slam2': 'B34'}
PLACE_OBST = {'B12': (100.3, 106.70), 'B34': (107.3, 113.80)}      # 置き場を決める時に顔を避ける区間（行が見えている間ずっと）
def in_slam(t): return 99.20 <= t < 101.75 or 106.55 <= t < 108.70      # 叩きつけの字の入りの数コマ前から
def words_layer(name, kind, t):
    p = f'{WORDS}/{name}/{kind}/f_{round(t * 24) - round(43.82 * 24) + 1:04d}.png'
    return Image.open(p).convert('RGBA').resize((W, H)) if name and os.path.exists(p) else None
def seg_box(name):
    if not (CTX.lyp and name + '_box' in CTX.lyp): return None
    b_ = CTX.lyp[name + '_box']; bxm = Image.new('L', (W, H), 0)
    mx, my = (k(90), k(40)) if V17B else (k(40), k(16))      # v17b：枠を広げる（浮いて揺れる字の端が枠で切れていた。前の行の散る字は段の持ち主で除く）
    ImageDraw.Draw(bxm).rectangle([b_[0] - mx, b_[1] - my, b_[2] + mx, b_[3] + k(16) + (k(FALL + 20) if V14 else 0)], fill=255)
    return bxm.filter(ImageFilter.GaussianBlur(k(8))) if V17B else bxm
def lyric_parts(t):
    """今のコマに出す歌詞の部品 [(画, 影の弱め方の顔)]：区間ごとに帯を切り出して置き場へ。区間の頭は 8 コマのクッションで入り、尻は 3 コマで薄れる"""
    gh, tx = lyr_layers(t); parts = []
    for name, bd, a, b in SEGS:
        if not (a - 0.001 <= t < b + 0.001): continue
        dx, dy = (CTX.lyp or {}).get(name, (0, 0))
        k_in = 1.0; oy = 0.0
        e = (t - a) * FPS
        if name not in ('slam1', 'slam2', 'A7', 'B12', 'B34') and e < 8:          # クッション：上から入り、少し沈んでから戻る
            k_in = min(1.0, e / 4); oy = k(-12 * (1 - e / 4)) if e < 4 else k(4 * math.sin(math.pi * (e - 4) / 4))
        k_out = 1.0
        nxt = [s for s in SEGS if abs(s[2] - b) < 0.02 and s[1] in (bd, 'all') and s[0] != name]
        if (b - t) * FPS < 3 and name not in ('A7', 'B7'): k_out = max(0.0, (b - t) * FPS / 3)
        bxm = None
        if CTX.lyp and name + '_box' in CTX.lyp:       # 置き場の枠（60px 広げた）の外の字（前の行の散る字）は出さない
            b_ = CTX.lyp[name + '_box']; bxm = Image.new('L', (W, H), 0); ImageDraw.Draw(bxm).rectangle([b_[0] - k(40), b_[1] - k(16), b_[2] + k(40), b_[3] + k(16) + (k(FALL + 20) if V14 else 0)], fill=255)   # v14：下は落ちる字の分だけ伸ばす（薄れは own_mask で）; bxm = bxm.filter(ImageFilter.GaussianBlur(6))   # v10：前の行の散る字を入れない（枠を詰めた）
        if V17B: bxm = seg_box(name)
        txs = tx
        if V17B and name in SLAM_ROW:      # 叩きつけの間：行の字を抜いた層（FA_SLAM_D）を (0,0) に、行だけの層（FA_ROWS_B）を行の置き場に
            rb = words_layer(os.environ.get('FA_ROWS_B'), 'text', t)
            if rb is not None and rb.split()[3].getbbox() is None: rb = None      # 行がまだ出ていないコマは元の層のまま（叩きつけは作者 OK のまま）
            d_ = words_layer(os.environ.get('FA_SLAM_D'), 'text', t) if rb is not None else None; txs = d_ if d_ is not None else tx
            if rb is not None:
                rn = SLAM_ROW[name]; rdx, rdy = (CTX.lyp or {}).get(rn, (0, 0)); rp = shift(rb, rdx, rdy); rbx = seg_box(rn)
                if rbx is not None: rp.putalpha(ImageChops.multiply(rp.split()[3], rbx))
                parts += [None, rp]
        for kind, im in (('ghost', gh), ('text', txs)):
            if im is None: parts.append(None); continue
            _dy = dy + oy
            if V17B and name == 'A7' and t < 121.6:      # v18b：「彩りが」は上から入るので、入りの間は行の上端を画の縁の薄れ（24px）より内に留める（置き場は同じ）
                _a = (tx if tx is not None else im)
                _bb = band(_a, bd, t, 'text').split()[3].point(lambda v: 255 if v > 24 else 0).getbbox()
                if _bb and _bb[1] + _dy < k(28): _dy = k(28) - _bb[1]
            pc = shift(band(im, bd, t, kind), dx, _dy)
            if bxm is not None: pc.putalpha(ImageChops.multiply(pc.split()[3], bxm))
            if V17B and name in SLAM_ROW: pc.info['slam'] = 1
            parts.append(fade(pc, k_in * k_out))
    if V17B:      # 画の縁で字が途中で切れて見えないよう、縁の 24px で薄れる（落ちて画の外へ出る字・上から入る字）
        em = edge_mask()
        parts = [p_ if p_ is None or p_.info.get('slam') else _mul_a(p_, em) for p_ in parts]      # 叩きつけの字（画からはみ出す大きな字）はそのまま
    return parts
_EM = None
def edge_mask():
    global _EM
    if _EM is None:
        import numpy as np
        y = np.arange(H)[:, None]; x = np.arange(W)[None, :]
        e2, e3, e22 = k(2), k(3), k(22)
        k_ = np.minimum(np.minimum(np.clip((y - e2) / e22, 0, 1), np.clip((H - e3 - y) / e22, 0, 1)), np.minimum(np.clip((x - e2) / e22, 0, 1), np.clip((W - e3 - x) / e22, 0, 1)))
        _EM = Image.fromarray((k_ * 255).astype('uint8'), 'L')
    return _EM
def _mul_a(im, m):
    o = im.copy(); o.putalpha(ImageChops.multiply(im.split()[3], m)); return o

def draw_lyrics(img, t, r, face_soft):
    ps = lyric_parts(t); gh = [p for i, p in enumerate(ps) if i % 2 == 0 and p is not None]; tx = [p for i, p in enumerate(ps) if i % 2 == 1 and p is not None]
    if 99.70 <= t < 101.20 or 106.76 <= t < 108.20:      # 叩きつけの間（白の閃光・砕ける前まで）：層に焼き込まれた次の行が顔にかかる所は抜く（叩きつけの字は作者 OK のまま）
        cf = face_mask(r, 30); ImageDraw.Draw(cf).rectangle([0, 0, W, SPLIT], fill=0); cf = cf.filter(ImageFilter.GaussianBlur(k(6)))   # 下の段（次の行）だけ。叩きつけの字の上の段は触らない
        def cutf(im):
            o = im.copy(); o.putalpha(ImageChops.subtract(im.split()[3], cf)); return o
        gh = [cutf(g) for g in gh]; tx = [cutf(x) for x in tx]
    for g in gh:      # v10：灯の残像（ghost）はにじみだけにする。くっきりした残像は字からずれて重なり、二重の字（「申」「ささら」）に見えたため
        if 99.3 <= t < 101.45 or 106.7 <= t < 108.4:      # 叩きつけの残像（作者 OK）はそのまま
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(10)))); img.alpha_composite(g); continue
        gb = g.filter(ImageFilter.GaussianBlur(k(10))); gb.putalpha(gb.split()[3].point(lambda v: min(255, int(v * 1.4)))); img.alpha_composite(gb)
    for x in tx:
        sh = Image.new('RGBA', (W, H), (3, 4, 12, 0)); sa = x.split()[3].point(lambda v: int(v * 0.75)).filter(ImageFilter.GaussianBlur(k(8)))
        sa = ImageChops.multiply(sa, ImageChops.invert(face_soft.point(lambda v: int(v * 0.7))))       # 顔の上では影を弱める
        sh.putalpha(sa); img.alpha_composite(sh); img.alpha_composite(x)

# ---------------------------------------------------------------- 1 コマ
def frame(t):
    r = pj(t); c = cut_of(t)
    if r is None: return None
    col = col_at(t)
    if V15 and t >= W_OUT[0]: col = world(t)       # v15：照り返し・箔の色も逆再生の色抜けに合わせる
    # 入りの暗さ（Bメロと同じ −1.7 段を人物だけ）→ 99.36〜99.70 で L1
    dark = None
    if t < 99.70:
        kk = 0.0 if t < 99.36 else min(1.0, (t - 99.36) / 0.34); PK = (0.58, 0.51, 0.51)
        dark = tuple(PK[i] + (1 - PK[i]) * kk for i in range(3))
    warm = 0.0; sweep = None
    if t >= 121.5:
        warm = 0.26 + (0.40 - 0.26) * min(1.0, max(0.0, (t - 121.9) / 2.2))
        if t > (W_OUT[0] if V15 else 127.05): warm *= col
        if t < 121.9: sweep = (t - 121.5) / 0.4; warm *= (t - 121.5) / 0.4
    ch, alpha = char_img(t, r, warm=warm, sweep=sweep, dark=dark)
    bb = body_block(alpha, 40)
    # 背景
    if t < 99.70:
        bmbg = (40, 43, 52)
        k_ = 0.0 if t < 99.36 else min(1.0, (t - 99.36) / 0.34)
        img = Image.blend(Image.new('RGBA', (W, H), bmbg + (255,)), bg_grad(), k_)
    elif V15:
        img = bg_v15(t)
    elif t >= 128.5:
        k_ = min(1.0, (t - 128.5) / 0.4); ilc = tuple(json.loads(os.environ.get('IL_BG', '[16, 20, 40]')))
        img = Image.blend(bg_grad(), Image.new('RGBA', (W, H), ilc + (255,)), k_ * 0.85)
    else:
        img = bg_grad()
    boxes = lyric_boxes(t)
    recs = bg_recs(t)
    if t >= 99.36:
        ak = 1.0 if t >= 99.70 else (t - 99.36) / 0.34
        fall = None
        if t >= 127.9:      # sbT：色の抜けた背景の句そのものが落ちる（127.9 からゆっくり、128.5 から加速）。128.5〜128.88 に横 0.48〜0.55 へ絞り込む
            fy = k((20 * (t - 127.9)) + (0 if t < 128.5 else 0.5 * 2600 * (t - 128.5) ** 2))
            conv = 0.0 if t < 128.5 else min(1.0, (t - 128.5) / 0.38)
            ilt = tuple(json.loads(os.environ.get('IL_TXT', '[112, 117, 141]')))
            def fall(ph, li, fy=fy, conv=conv):
                return [(ch_, x + (W * 0.515 - x) * (conv ** 0.8) * 0.92, y + fy * (0.6 + 0.4 * li / 2), s, rr) for ch_, x, y, s, rr in ph]
        peeled = petal_peel(t) if 121.7 <= t else None     # v10：背景の句は歌詞の枠にいつもかけない（keep_out）
        draw_stars(img, t, recs)
        draw_bg_phrases(img, t, recs, avoid=bb, keep_out=boxes, alpha_k=ak * (1.0 if t < 128.5 else 1.0 + 1.2 * min(1.0, (t - 128.5) / 0.38)), peeled=peeled, fall=fall)
        if os.environ.get('S1_SAND') == '1':      # [11-27] 1S さらさらの背景の降る字（tools/r1080/s1_sarasara.py、設計 v3b・量 2 割減）。渡さなければ今と同じ画
            import s1_sarasara; s1_sarasara.draw(img, t, boxes, W, H, k)
        return_flock(img, t, recs, bb)
    # 入りの柱・最後の箔・引き継ぎ
    if t < 99.70:
        _t0 = 98.95 if os.environ.get('KP_V13') == '1' else 99.36     # 振り上げの始まり（v13 は 98.95）
        r0 = CTX.PA[str(fr(_t0))] if str(fr(_t0)) in CTX.PA else r
        pl = None if os.environ.get('S1R_NORISE') == '1' else pillar_layer(t, r0)      # [11-27] S1R_NORISE：入りを 3S と同じ白飛びの奔流にするので Bメロ担当の rise の層（柱・手前）を描かない
        if pl is not None: img = ImageChops.screen(img.convert('RGB'), pl).convert('RGBA')
        tf_ = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        if os.environ.get('KP_V13') == '1' and not (CTX.J.get('rise_layer_v13') and (not os.environ.get('PILLAR_KEY') or os.environ['PILLAR_KEY'].startswith('rise'))): tail_flock(tf_, t)   # rise の層があれば、その箔の群れが抜ける（2D の群れは重ねない）
        elif os.environ.get('S1R_NOTAIL') != '1': tail_foils(tf_, t)      # [11-27] S1R_NOTAIL：最後の箔（2D）も描かない
        img.alpha_composite(tf_)
    # 舞う彩り（奥）
    pb = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pf = Image.new('RGBA', (W, H), (0, 0, 0, 0)); npet = 0
    if 120.9 <= t < 128.9:
        npet = petals(pb, pf, t, r, [bb, face_mask(r, 30)], boxes)
        img.alpha_composite(pb.filter(ImageFilter.GaussianBlur(k(1.2))))
    # 字（手の後ろの層：118.82〜119.18）
    gp = None; behind = (118.82 <= t < 119.18) and not V14      # v14：手は画の外なので後ろの層にしない（0.36 秒だけぼける・隠れるのをやめる）
    if behind: gp = glyph(img, t, r, col, blur=2.0)
    img.alpha_composite(ch)
    if V15 and t < 99.70 and os.environ.get('PILLAR_KEY') and os.environ.get('S1R_NORISE') != '1':
        fl = front_layer(t)
        if fl is not None: img.alpha_composite(fl)
    if not behind: gp = glyph(img, t, r, col)
    if t < 99.10 and not V14:       # v14：98.80 で切るので Bメロの画からの引き継ぎ（灰の字・髪の束）は位置が合わない → やめる。§2-3 Bメロの終わりの灰の降る字と髪の束を引き継ぎ、98.81〜99.1 で薄れる（字は降り続ける）
        lay, _ = carry_layer(); k_ = max(0.0, 1 - (t - 98.8) / 0.30)
        l2 = shift(lay, 0, k(26 * (t - 98.75))); img.alpha_composite(fade(l2, k_))
    if 120.9 <= t < 128.9: img.alpha_composite(pf.filter(ImageFilter.GaussianBlur(k(6))))
    # 歌詞
    fs = face_mask(r, 20).filter(ImageFilter.GaussianBlur(k(16)))
    draw_lyrics(img, t, r, fs)
    return img, dict(n_petal=npet, glyph=gp, boxes=boxes)

def lyric_boxes(t):
    out = []
    for name, bd, a, b in SEGS:
        if a <= t < b and CTX.lyp and name + '_box' in CTX.lyp: out.append(CTX.lyp[name + '_box'])
    return out
_PEEL = {}
def petal_peel(t):
    """背景の句のうち、輪の近くのものから順に剥がれる（剥がれた句は 3 割暗い灰）。121.76〜126.4 に順に、句の 1/3"""
    recs = bg_recs(t); out = {}
    for i, (li, ph, al, bl, rr) in enumerate(recs):
        lim = {0: 0.25, 1: 0.35, 2: 0.5}[li]
        if rr > lim: continue
        tp = 121.76 + (rr / lim) * 4.6
        if t >= tp: out[i] = min(1.0, (t - tp) / 0.4)
    return out

# ---------------------------------------------------------------- 歌詞の置き場を決める（顔・手先・字の道筋を避ける）
def place(tag):
    raise SystemExit('[r1080] place は元の tools/sabi_2d.py で（置き場は 960 で決めた lyplace.json を K 倍して使う）')
    """区間ごとに、帯の字の範囲（その区間の全コマの和）を、顔（広げた多角形）・手先・字の道筋に重ならず、画の内に収まる最小のずらしへ"""
    global CTX
    CTX = Ctx(tag); res = {}
    sc = 4; w, h = W // sc, H // sc
    placed = {}
    for name, bd, a, b in SEGS:
        if name.startswith('slam'): res[name] = (0, 0); continue
        ts = [tf(f) for f in range(fr(a), fr(b))][::2]
        ts_ob = [tf(f) for f in range(fr(PLACE_OBST[name][0]), fr(PLACE_OBST[name][1]))][::2] if V17B and name in PLACE_OBST else ts
        bbox = None; obst = Image.new('L', (w, h), 0); od = ImageDraw.Draw(obst); bxs = []
        tset = set(ts); oset = set(ts_ob)
        for t in sorted(tset | oset):
            for im in (lyr_layers(t)[1:] if t in tset else []):          # 字の芯（text）だけ、はっきりした所（入り・退場の散る字は除く）
                if im is None: continue
                bx = band(im, bd).split()[3].point(lambda v: 255 if v > 150 else 0).getbbox()
                if bx and (bx[3] - bx[1]) < 140: bxs.append(bx)
            r = pj(t)
            if r is None or t not in oset: continue
            poly, _ = face_poly(r, 2.2); od.polygon([(x / sc, y / sc) for x, y in poly], fill=255)
            if os.environ.get('PLACE_BODY', '1') == '1' and name in ('A5', 'B3', 'B4', 'B1', 'B2', 'B6', 'B12', 'B34'):   # v9：顔と体から外れた空きに置く
                al = Image.open(f'{CTX.src}/f_{fr(t):04d}.png').split()[3].resize((w, h)).point(lambda v: 255 if v > 30 else 0)
                obst.paste(255, (0, 0), al)
            for k_ in ('tipR', 'glyph'):
                if k_ in r and (k_ != 'glyph' or 113.82 <= t < 120.9):
                    x, y = P2(r, k_); rad = 60
                    od.ellipse([(x - rad) / sc, (y - rad) / sc, (x + rad) / sc, (y + rad) / sc], fill=255)
        for k_, bx in placed.items():
            if any(s[0] == k_ for s in SEGS if s[2] < b and s[3] > a): od.rectangle([bx[0] / sc - 6, bx[1] / sc - 6, bx[2] / sc + 6, bx[3] / sc + 6], fill=255)
        if bxs:
            q = lambda i, f: sorted(b_[i] for b_ in bxs)[int(f * (len(bxs) - 1))]
            lo, hi = (0.02, 0.98) if V17B else (0.1, 0.9)      # v17b：揺れる字の端まで
            bbox = (q(0, lo), q(1, lo), q(2, hi), q(3, hi))
        if bbox is None: res[name] = (0, 0); continue
        best = None; best2 = None
        side = {'B7': 'right', 'A7': 'left'}.get(name)
        for dy in range(-260, 261, 10):
            for dx in range(-700, 701, 10):
                x0, y0, x1, y1 = bbox[0] + dx, bbox[1] + dy, bbox[2] + dx, bbox[3] + dy
                if x0 < 24 or y0 < 20 or x1 > W - 24 or y1 > H - 20: continue
                if side == 'right' and (x0 + x1) / 2 < W * 0.66: continue
                if side == 'left' and (x0 + x1) / 2 > W * 0.45: continue
                cost = math.hypot(dx, dy * 1.3)
                if best is not None and cost >= best[0]: continue
                cr = obst.crop((int(x0 / sc) - 4, int(y0 / sc) - 4, int(x1 / sc) + 4, int(y1 / sc) + 4))
                if cr.getbbox() is None: best = (cost, dx, dy, (x0, y0, x1, y1))
                elif best is None and dx % 40 == 0 and dy % 20 == 0:
                    ov = sum(cr.histogram()[1:]) + cost * 0.5
                    if best2 is None or ov < best2[0]: best2 = (ov, dx, dy, (x0, y0, x1, y1))
        if best is None: best = best2; print('LOG place overlap', name, best and best[0], flush=True)
        if best is None: res[name] = (0, 0); print('LOG place none', name, flush=True); continue
        res[name] = (best[1], best[2]); res[name + '_box'] = list(best[3]); placed[name] = best[3]
        print('LOG place', name, best[1], best[2], [int(v) for v in best[3]], flush=True)
    json.dump(res, open(CTX.src + '/../lyplace.json', 'w'), ensure_ascii=False, indent=1)
    return res

def render_one(f):
    t = tf(f)
    if not (98.8 - 1e-6 <= t < 128.9): return None
    o = frame(t)
    if o is None: return None
    img, info = o
    img.convert('RGB').save(f'{OUTF}/f_{f:04d}.png')
    return (f, info['n_petal'])
OUTF = None
def init(tag, outf):
    global CTX, OUTF
    CTX = Ctx(tag); OUTF = outf

if __name__ == '__main__':
    tag = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else 'all'
    if mode == 'place': place(tag); sys.exit(0)
    if mode == 'own': CTX = Ctx(tag); build_own(tag); sys.exit(0)
    outf = os.environ['S1R_OUT']; assert not os.path.exists(outf), outf; os.makedirs(outf)
    init(tag, outf)
    fs = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(range(fr(98.8), fr(128.9) + 1))
    from multiprocessing import Pool
    with Pool(int(os.environ.get('NPROC', '8')), initializer=init, initargs=(tag, outf)) as pool:
        res = [x for x in pool.imap(render_one, fs, chunksize=4) if x]
    print('LOG frames', len(res), 'petals max', max([n for _, n in res] or [0]), flush=True)
