"""[r1080 11-26] tools/sabi3_v13_comp.py の倍率版（V6.R。地面の灯る字の大きさ・余白を R 倍。R=1 で元と同じ）。元は変えない。
3S v13（11-25 夜）の 2D。tools/sabi3_v12_comp.py（v12）を読み込み、作者の直しだけ差し替える（元は変えない）。範囲は通しのコマ 6143〜6811（255.96〜283.79）。
作者（3S v12 を見て）：
  「ラスサビの光るやつ、いいんだけど特に光ってる歌詞がわざとらしすぎる、整いすぎているのでちゃんと乱雑においてほしい」
    → 1 空に灯る句（LIT）：位置・大きさ・傾き・字の間隔をばらす。叩きつけの字は変えない。
  「彩りが落ちて灰になったり動きが変、彩りはラスサビではうえに登るだけにしてほしい、登るのと落ちるのは背景の文字や彩りは同時にやらないでほしい」
    → 2 降りて残り火になる粒（FALL・266.9 の残り火）をやめる。背景の降る灰の言葉は、昇る物が画にない カット 2（字の原の寄り 258.24〜259.41）だけ。
       後半の 3D の字の世界は tools/s3v13_world.py（落ちる灰の字・指から落ちる字・手に落ちる字をやめ、追う字は地面から色だけ昇る）。
       上下の動きの表：out/conte/sabi3/v13/check/updown.md
  「歌詞がちらついたりもしててなんか安定しないかなあ」
    → 3 行の字の層（Blender の層）の 1 コマだけの点滅・字の縁の明滅・1 コマの欠け（267.375）を、前後のコマとの画素ごとの中央値で止める。
  「さらさらで手を構えるのは時刻が早い、最後のらくらいで表示されるくらいがいいかなあ」
    → 4 268.6〜270.0（さらさら の「ら」）は手のない画：低い所から字の原を見て、269.12「さ」で奥の灰の字が琥珀に灯り、色だけが昇る（カメラもゆっくり上を向く）。手は 270.0 から（3D のカット 1 の続き）。
  範囲：6812（283.83）から先は終わりの担当（微笑みから小暗転→A1 の画）。
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/sabi3_v13_comp.py frames [Fa Fb] | one F,F,.."""
import math, os, random, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
for k, v in dict(S5_OUTF='out/work/sabi3_v13/comp', S5_OD='out/conte/sabi3/v13', S5_B='out/work/sabi_conte/s3v13_B/conte', S7_B2='out/work/sabi_conte/s3v13_B/conte').items():
    os.environ.setdefault(k, v)
import numpy as np
from PIL import Image, ImageDraw
import s3r_v12 as C12
V7, V6, PS, PA = C12.V7, C12.V6, C12.PS, C12.PA
W, H = C12.W, C12.H; sm = V6.sm; tF = V6.tF; R = V6.R
AM, ACC, GREY = C12.AM, C12.ACC, C12.GREY

# ------------------------------------------------------------ 1 灯る句を乱雑に
def _rand_lits(seed, n, t0, t1, set_id):
    r = random.Random(seed); out = []
    while len(out) < n:
        x, y = r.uniform(-0.30, 1.30), r.uniform(0.04, 0.92)
        if 0.30 < x < 0.70 and y > 0.10: continue          # 顔・体のまわり（寄りの画）は空ける
        if any(abs(x - q['x']) < 0.16 and abs(y - q['y']) < 0.12 for q in out): continue
        out.append(dict(t0=r.uniform(t0, t1), x=x, y=y, col=r.choice([0, 0, 1, 2, 3, 4, 5, 6]), seed=seed * 100 + len(out), set=set_id,
                        s=r.uniform(8.0, 18.0), spread=r.uniform(1.2, 2.2), ang=r.uniform(-0.75, 0.75), n=r.randint(3, 6)))
    return out
LIT13 = _rand_lits(13, 9, 255.90, 256.10, 1) + _rand_lits(29, 11, 262.94, 263.12, 2)
for L_ in LIT13:
    ph = V7.SB.PHR[random.Random(L_['seed'] * 7).randrange(len(V7.SB.PHR))]
    L_['ph'] = ph[:L_['n']]
def fade13(L_, t):
    if L_['set'] == 1: return 1 - sm((t - 256.6) / 1.6)
    return 1 - 0.55 * sm((t - 263.8) / 2.0) - 0.30 * sm((t - 266.47) / 1.4)
def lit13(img, t, z):
    light = np.zeros((H, W, 3)); core = Image.new('RGBA', (W, H), (0, 0, 0, 0)); PAL = V6.PAL
    for L_ in LIT13:
        age = t - L_['t0']
        if age < 0: continue
        r = random.Random(L_['seed']); x, y = L_['x'] * W, L_['y'] * H
        lay_ = V7.SB.phrase_layout(x, y, L_['s'], L_['ph'], r, spread=L_['spread'], ang=L_['ang'])
        k = sm(age / 0.30) * fade13(L_, t); kg = k * (1.0 + 0.5 * math.exp(-max(0.0, age - 0.3) / 0.6))
        c = np.array(PAL[L_['col']], float); cc = tuple(int(v) for v in (GREY + (c - GREY) * k))
        X, Y = V7.to_scr(x, y, z)
        if not (-120 < X < W + 120 and -60 < Y < H + 60): continue
        ly = Image.new('RGBA', (W, H), (0, 0, 0, 0)); V7.draw_phr(ly, lay_, cc, 255, z)
        la = np.asarray(ly).astype(float); light += la[..., :3] * (la[..., 3:] / 255) * kg
        V7.draw_phr(core, lay_, V7.lighten(cc, 0.45 * k), int(150 + 105 * k), z)
        rr = random.Random(L_['seed'] + 1)
        for i in range(8):      # 剥がれた彩りの字：まっすぐ上へ、すぐ褪せる（昇るだけ）
            ch, px, py, ss_, rot = lay_[rr.randrange(len(lay_))]
            tb = rr.uniform(0.0, 2.5); hm = rr.uniform(40, 110); tau = rr.uniform(1.0, 2.2); px = px + rr.uniform(-3, 3)
            a_ = age - tb
            if a_ < 0 or a_ > 3.5 * tau: continue
            yy_ = py - hm * (1 - math.exp(-a_ / tau)); A = 220 * sm(a_ / 0.2) * (1 - sm((a_ - 0.8 * tau) / (1.2 * tau))) * max(0.0, fade13(L_, t))
            if A < 2: continue
            col2 = PAL[(L_['col'] + rr.randrange(3)) % 8]
            pg = Image.new('RGBA', (W, H), (0, 0, 0, 0)); Xp, Yp = V7.to_scr(px, yy_, z)
            V7.SB.paste_c(pg, V7.gtile(ch, 7 * z, col2 + (int(A),)), Xp, Yp)
            pa = np.asarray(pg).astype(float); light += pa[..., :3] * (pa[..., 3:] / 255)
            V7.SB.paste_c(core, V7.gtile(ch, 7 * z, V7.lighten(col2, 0.4) + (int(A),)), Xp, Yp)
    if light.max() > 0:
        V7.add_light(img, V7.bloom_arr(light, z, 1.0)); img.alpha_composite(core)
C12.lit12 = lit13

# ------------------------------------------------------------ 2 落ちる彩りをやめる／降る灰の言葉はカット 2 だけ
C12.FALL['br'] = C12.FALL['br'] * 0.0
_ember0 = C12.ember_level
def ember13(t): return 0.0 if t >= 266.0 else _ember0(t)
C12.ember_level = ember13
_grey0 = V7.grey_words
def grey13(img, t, z):
    if C12.in_insert(V7.CUR['F']): _grey0(img, t, z)
V7.grey_words = grey13

# ------------------------------------------------------------ 3 行の字のちらつき：Blender の行の層を前後 1 コマとの画素ごとの中央値に
_ll0 = V6.line_layers
_LLC = {}
def _ll_cached(t):
    k = round(t * 24)
    if k not in _LLC:
        if len(_LLC) > 12: _LLC.clear()
        _LLC[k] = dict(_ll0(t))
    return _LLC[k]
def line_layers13(t):
    cur = _ll_cached(t); out = []
    for kind, im in cur.items():
        if kind != 'text' or t >= 283.3:
            out.append((kind, im)); continue
        ims = [_ll_cached(t - 1 / 24).get(kind), im, _ll_cached(t + 1 / 24).get(kind)]
        arr = [np.zeros((H, W, 4), np.uint8) if x is None else np.asarray(x) for x in ims]
        if ims[1] is None and (ims[0] is None or ims[2] is None): out.append((kind, None)); continue
        med = np.median(np.stack(arr), 0).astype(np.uint8)
        out.append((kind, Image.fromarray(med, 'RGBA')))
    return out
V6.line_layers = line_layers13

# ------------------------------------------------------------ 4 268.6〜270.0：手のない画（字の原から最初の彩りが昇る）
F_PRE = (6448, int(round(270.0 * 24)))      # 268.625〜269.958
SRC0 = [(0.75, 4.5, 269.12), (-2.2, 6.0, 269.25), (2.8, 7.5, 269.40), (-3.8, 3.2, 269.55), (1.6, 10.0, 269.70), (-0.8, 8.5, 269.85)]      # s3v6_world の さらさら の頭の出どころと同じ場所
_r0 = np.random.default_rng(611)
_px, _py, _pt = [], [], []
for sx, sy, tb in SRC0:
    for k in range(40):
        _px.append(sx + _r0.normal(0, 0.35)); _py.append(sy + _r0.normal(0, 0.35)); _pt.append(tb + 0.25 + k * _r0.uniform(0.02, 0.06))
RISE0 = dict(x=np.array(_px), y=np.array(_py), t0=np.array(_pt), hm=_r0.uniform(1.6, 5.0, len(_px)), tau=_r0.uniform(1.4, 2.8, len(_px)),
             life=_r0.uniform(3.0, 4.5, len(_px)), acc=_r0.uniform(0, 1, len(_px)) < 0.16, br=_r0.uniform(0.6, 1.0, len(_px)))
def pre_cam(t):
    u = sm((t - 268.6) / 1.45)
    pitch = math.radians(-11.0 + 9.0 * u)      # ゆっくり上を向く（昇る彩りを追う）
    return dict(loc=[0.2, 0.8, 0.42 + 0.18 * u], fwd=[0.0, math.cos(pitch), math.sin(pitch)], lens=34.0, shift_x=0.0)
def ground_lit(cam, t, img):
    """出どころのまわりの地面の灰の字が琥珀に灯る（動かない）"""
    x, y, z, fp = C12.proj_pts(C12.GP, cam); px = fp * C12.GSIZE / np.maximum(z, 1e-3)
    lacc = np.zeros((H, W, 3))
    for sx, sy, tb in SRC0:
        k = sm((t - tb) / 0.3)
        if k <= 0: continue
        d = np.hypot(C12.GX - sx, C12.GY - sy)
        ii = np.nonzero((d < 0.55) & (z > 0.3) & (x > -10 * R) & (x < W + 10 * R) & (y > 0) & (y < H + 10 * R))[0]
        for i in ii:
            sq = max(3.0 * R, min(40.0 * R, round(px[i] * 2 / R) / 2 * R)); m = PS.gmask(PS.POOL[C12.GCH[i]], sq); h, w = m.shape
            x0, y0 = int(round(x[i] - w / 2)), int(round(y[i] - h / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
            if xa >= xb or ya >= yb: continue
            col = (ACC if C12.GACC[i] else AM[1]) * k * (1 - 0.4 * d[i] / 0.55)
            lacc[ya:yb, xa:xb] += m[ya - y0:yb - y0, xa - x0:xb - x0, None] * col[None, None]
    if lacc.max() > 0: img = PS.screen(img + lacc * 0.8, PS.bloom(lacc, 1.0, 1.3))
    return img
def pre_frame(F):
    t = tF(F); cam = pre_cam(t); V7.CUR['F'] = F
    img = PS.night_grad(W, H, (6, 8, 20), (14, 18, 38))
    acc, lacc = C12.sky_front(cam, t, PA.lit3(t)); img = PS.screen(img, acc)
    if lacc.max() > 0: img = PS.screen(img, PS.bloom(lacc, 1.0, 1.6))
    img, _ = C12.plain(cam, t, img)
    img = ground_lit(cam, t, img)
    G = RISE0; saved = C12.RISE1, C12.RISE2
    C12.RISE1, C12.RISE2 = G, dict(G, br=G['br'] * 0)
    gli, core = C12.grains_light(cam, t)
    C12.RISE1, C12.RISE2 = saved
    if gli.max() > 0: img = PS.screen(img, PS.bloom(gli, 1.0, 1.5) + core * 1.6)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    pf0 = V6.put_falls; V6.put_falls = lambda *a, **k: None      # 前のカットから落ちてくる行の字はこのカットに持ち込まない（昇る画に落ちる物を出さない）
    try: V6.put_lines(out, t, 1.0)
    finally: V6.put_falls = pf0
    return out.convert('RGB')

_frame7 = V7.frame7
def frame13(F, label=False):
    if F_PRE[0] <= F <= F_PRE[1]: return pre_frame(F)
    return _frame7(F, label)

F0, F1 = 6143, 6811
def frames(a=F0, b=F1):
    od = V6.OUTF; os.makedirs(od, exist_ok=True)
    for F in range(a, b + 1):
        p = f'{od}/F_{F}.png'
        if os.path.exists(p) and not os.environ.get('S13_REDO'): continue
        frame13(F).save(p)
        if F % 48 == 0: print('LOG comp', F, round(tF(F), 2), flush=True)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
    elif m == 'one':
        od = os.environ.get('S13_ONE', 'out/work/sabi3_v13/test'); os.makedirs(od, exist_ok=True)
        for F in sys.argv[2].split(','): frame13(int(F)).save(f'{od}/F_{F}.png')
