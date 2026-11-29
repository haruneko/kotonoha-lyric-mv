"""[r1080 11-26] tools/sabi3_v14_comp.py の倍率版（V6.R。灯る字の大きさ・散らし・昇る高さ、地のにじみを R 倍。行の置き場 XF は 480 の値を R 倍で固定できる＝S3R_XF。R=1 で元と同じ）。元は変えない。
3S v14（11-25 夜）の 2D。tools/sabi3_v13_comp.py（v13）を読み込み、作者（通し v47）の直しだけ差し替える（元は変えない）。範囲 6143〜6811。
作者「なんか光るところはもう少しバラバラがよい。天の川が途中でキレてて変。歌詞が落ちるのはいいけど小さすぎて登る彩りとかぶるからちゃんとサイズ他の場面にも寄せてください。
     らららららららららら、舞うところが見えなくて変だから、カメラのズームインしてほしい。立ち上るのが奔流にまけてる。らららららららら、のカメラワーク変」
  1 灯る句：句のまとまりをほどき、字を 1 つずつばらす（位置は句の中心から 10〜48 px、大きさ 6〜20 px、傾き ±50°、灯る時刻も字ごとに 0〜0.5 秒ずらす）。
  2 天の川：前半（台帳の帯を傾けた POLE2）と後半（palette の大円 POLE）で帯が別の物だった（268.6 の切り替えで帯の向き・場所が変わる）。
    前半・字の原の寄り・手のない画・後半の全カットを同じ帯（POLE2）、同じ星の選び方で描く。地平の近くでは帯と星を薄くする（地平で帯がぶつりと切れて見えないように）。
  3 歌詞の大きさ：行の置き場の縮め（0.5〜0.85 倍）をやめ、ほかの場面と同じ 1 倍に（置けない時だけ 0.94 倍）。後半の行の区切りは新しいカット（270.88 の区切りをなくす）。
  4 彩りが（276.18〜280.29）：2D の昇る粒（奔流）を 1/4 に減らし、3D の昇る色の字の光を 1.7 倍に。カメラのズームインは 3D（tools/sabi3_v14.py K4）。
  5 後半のカメラは 3D の s3v14_B（tools/sabi3_v14.py）。
usage: uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/sabi3_v14_comp.py frames [Fa Fb] | one F,F,.."""
import math, os, random, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
SRCB = os.environ.get('S14_B', 'out/work/sabi_conte/s3v14_B/conte')
for k, v in dict(S5_OUTF='out/work/sabi3_v14/comp', S5_OD='out/conte/sabi3/v14', S5_B=SRCB, S7_B2=SRCB).items():
    os.environ.setdefault(k, v)
import numpy as np
from PIL import Image
import s3r_v13 as C13
C12 = C13.C12; V7, V6, PS, PA = C12.V7, C12.V6, C12.PS, C12.PA
W, H = C12.W, C12.H; sm = V6.sm; tF = V6.tF; R = V6.R
AM, ACC, GREY = C12.AM, C12.ACC, C12.GREY
SKYK = float(os.environ.get('SKY_K', '1.0'))

# ------------------------------------------------------------ 1 灯る句を字ごとにばらす
def _scatter(L_):
    r = random.Random(L_['seed'] * 31 + 5); out = []
    for i, ch in enumerate(L_['ph']):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(10, 48) * R
        out.append(dict(ch=ch, x=L_['x'] * W + d * math.cos(a), y=L_['y'] * H + d * math.sin(a) * 0.8, s=r.uniform(6.0, 20.0) * R, rot=r.uniform(-50, 50),
                        dt=r.uniform(0.0, 0.5), col=(L_['col'] + r.choice([0, 0, 1, 3])) % 8))
    return out
for L_ in C13.LIT13: L_['chars'] = _scatter(L_)
def _acc_tile(light, g, X, Y, k=1.0):
    """r1080：V7.SB.paste_c で空の全画面に置いて light に足すのと同じ（字の升の所だけ計算する。画素は同じ）"""
    x0, y0 = int(X - g.width / 2), int(Y - g.height / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + g.width), min(H, y0 + g.height)
    if xa >= xb or ya >= yb: return
    t_ = Image.new('RGBA', g.size, (0, 0, 0, 0)); t_.alpha_composite(g)
    la = np.asarray(t_).astype(float)[ya - y0:yb - y0, xa - x0:xb - x0]
    light[ya:yb, xa:xb] += la[..., :3] * (la[..., 3:] / 255) * k
def lit14(img, t, z):
    light = np.zeros((H, W, 3)); core = Image.new('RGBA', (W, H), (0, 0, 0, 0)); PAL = V6.PAL
    for L_ in C13.LIT13:
        fd = C13.fade13(L_, t)
        for j, c_ in enumerate(L_['chars']):
            age = t - L_['t0'] - c_['dt']
            if age < 0: continue
            k = sm(age / 0.30) * fd; kg = k * (1.0 + 0.5 * math.exp(-max(0.0, age - 0.3) / 0.6))
            col = np.array(PAL[c_['col']], float); cc = tuple(int(v) for v in (GREY + (col - GREY) * k))
            X, Y = V7.to_scr(c_['x'], c_['y'], z)
            if not (-30 * R < X < W + 30 * R and -30 * R < Y < H + 30 * R): continue
            g = V7.gtile(c_['ch'], c_['s'] * z, cc + (255,)).rotate(c_['rot'], resample=Image.BICUBIC, expand=True)
            _acc_tile(light, g, X, Y, kg)
            g2 = V7.gtile(c_['ch'], c_['s'] * z, V7.lighten(cc, 0.45 * k) + (int(150 + 105 * k),)).rotate(c_['rot'], resample=Image.BICUBIC, expand=True)
            V7.SB.paste_c(core, g2, X, Y)
            rr = random.Random(L_['seed'] * 100 + j)
            if rr.random() < 0.6:      # 剥がれた彩りの字：まっすぐ上へ、すぐ褪せる（昇るだけ）
                tb = rr.uniform(0.2, 2.2); hm = rr.uniform(40, 110) * R; tau = rr.uniform(1.0, 2.2); a_ = age - tb
                if 0 <= a_ <= 3.5 * tau:
                    yy_ = c_['y'] - hm * (1 - math.exp(-a_ / tau)); A = 220 * sm(a_ / 0.2) * (1 - sm((a_ - 0.8 * tau) / (1.2 * tau))) * max(0.0, fd)
                    if A >= 2:
                        col2 = PAL[(c_['col'] + rr.randrange(3)) % 8]; Xp, Yp = V7.to_scr(c_['x'] + rr.uniform(-3, 3) * R, yy_, z)
                        _acc_tile(light, V7.gtile(c_['ch'], 7 * R * z, col2 + (int(A),)), Xp, Yp)
                        V7.SB.paste_c(core, V7.gtile(c_['ch'], 7 * R * z, V7.lighten(col2, 0.4) + (int(A),)), Xp, Yp)
    if light.max() > 0:
        V7.add_light(img, V7.bloom_arr(light, z, 1.0)); img.alpha_composite(core)
C12.lit12 = lit14

# ------------------------------------------------------------ 2 一つの天の川（全カット POLE2）。地平の近くは薄く
def _ext(V): return np.clip((np.degrees(np.arcsin(np.clip(V[:, 2], -1, 1))) - 0.5) / 9.0, 0, 1) ** 1.5      # 0°→0、約 10° で 1
EXT_ST = _ext(PS.STARV); EXT_B = _ext(C12.BANDV2); EXT_F = _ext(PS.FINEV)
def sky_front14(cam, t, lit, gain=1.0):
    sc = W / 480.0
    x, y, ok = PS.project(PS.STARV, cam, W, H); ok &= PS.STARV[:, 2] > 0.004
    ii = np.nonzero(ok)[0]
    bw = np.exp(-((PS.STARV[ii] @ C12.POLE2) / 0.07) ** 2 / 2)
    keep = (bw > 0.35) | (PS.TIER[ii] >= 3) | ((PS.PICK[ii] * 7.3) % 1.0 < 0.15)
    ii = ii[keep]; bw = bw[keep]
    tw = 0.85 + 0.15 * np.sin(2 * math.pi * 0.35 * t + PS.STPH[ii])
    a = PS.STBR[ii] * (0.30 + 0.70 * bw) * tw * 0.36 * gain * (0.35 + 0.65 * EXT_ST[ii])
    L = np.clip((lit - PS.RANK[ii]) / 0.06, 0, 1)
    col = PS.STCOL[ii].astype(float) * (1 - L[:, None]) + PS.star_cols('C')[ii] * L[:, None]
    a = a * (1 + 1.8 * L); grow = 1 + 0.25 * L
    acc = PS.glyph_acc((H, W), x[ii], y[ii], PS.TIER[ii], col, a, ii, sc, grow)
    lacc = PS.glyph_acc((H, W), x[ii], y[ii], PS.TIER[ii], col, a * L, ii, sc, grow) if (len(L) and L.max() > 0) else np.zeros((H, W, 3))
    bx, by, bok = PS.project(C12.BANDV2, cam, W, H); bok &= C12.BANDV2[:, 2] > 0.004
    kk = np.nonzero(bok)[0]
    ba = C12.BBR2[kk] * 0.70 * gain * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + C12.BPH2[kk])) * EXT_B[kk]
    bl = np.clip((lit * 0.6 - C12.BRANK2[kk]) / 0.08, 0, 1)
    bcol = np.array((225, 232, 255.))[None] * (1 - bl[:, None]) + AM[2][None] * bl[:, None]
    facc = PS.C.stars_acc((H, W), bx[kk], by[kk], np.ones(len(kk), int), bcol, ba, sc)
    fx, fy, fok = PS.project(PS.FINEV, cam, W, H)
    fw2 = np.exp(-((PS.FINEV @ C12.POLE2) / 0.05) ** 2 / 2)
    fok &= (PS.FINEV[:, 2] > 0.004) & (fw2 > 0.4)
    jj = np.nonzero(fok)[0]
    fa = PS.FIBR[jj] * fw2[jj] * 0.5 * gain * EXT_F[jj]
    facc = facc + PS.C.stars_acc((H, W), fx[jj], fy[jj], np.ones(len(jj), int), np.tile(np.array((225, 232, 255.)), (len(jj), 1)), fa, sc)
    return acc + facc, lacc
C12.sky_front = sky_front14

def sky_B14(t, cam):
    """後半の空：前半と同じ帯・同じ星（sky_front14）。地平より下は字の原の暗い地（3D の字が乗る）。昇る 2D の粒は v12 と同じ（彩りが の間は 1/4）"""
    fw = cam['fwd']; pitch = math.asin(max(-1, min(1, fw[2]))); fpx = cam['lens'] / 36.0 * W; hy = H / 2 + fpx * math.tan(pitch)
    ys = np.arange(H)[:, None].astype(float)
    u = np.clip((hy - ys) / (fpx * 0.9), 0, 1)
    top, hor = np.array((6, 8, 20.)) * SKYK, np.array((16, 20, 40.)) * SKYK      # r1080：tools/sky_lift55_3s.py の空の持ち上げ（SKY_K）をここで
    s = hor + (top - hor) * (u ** 0.6)[..., None]
    gd = np.array((13, 14, 21.)); gnd = gd + (np.array((22, 24, 34.)) - gd) * np.exp(-np.clip(ys - hy, 0, None) / (30.0 * R))[..., None]
    img = np.where((ys > hy)[..., None], gnd, s) * np.ones((1, W, 1))
    acc, lacc = sky_front14(cam, t, PA.lit3(t))
    img = PS.screen(img, acc)
    if lacc.max() > 0: img = PS.screen(img, PS.bloom(lacc, 1.0, 1.5))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    return _rise_B(im, t, cam)
_skyB12 = C12.sky_B12
def _rise_B(im, t, cam):
    """C12.sky_B12 の昇る粒の部分だけ（元の空は使わない）"""
    saved = C12._skyB0; C12._skyB0 = lambda t_, c_: im
    k0 = C12.RISEB['br'].copy()
    if 276.18 <= t < 280.29: C12.RISEB['br'] = k0 * 0.25
    try: return _skyB12(t, cam)
    finally: C12._skyB0 = saved; C12.RISEB['br'] = k0
V6.sky_B = sky_B14

_glow7 = V6.glow_small
def glow14(rgba, k=0.8):
    g = _glow7(rgba, k); t = tF(V7.CUR['F'])
    if 276.18 <= t < 280.29:
        a = np.asarray(g).astype(float) * 1.7; g = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return g
V6.glow_small = glow14

# ------------------------------------------------------------ 3 歌詞の大きさ：1 倍（置けない時だけ 0.94 倍）。後半の区切りは新しいカット
V6.CUTB[:] = [(254.00, (0.80, 0.80)), (261.77, (0.20, 0.80)), (268.60, (0.22, 0.42)), (272.65, (0.70, 0.22)),      # v14b：274.41 で切らない（合わせた案）
              (276.18, (0.50, 0.13)), (280.29, (0.74, 0.76)), (283.82, (0.74, 0.30)), (286.80, (0.30, 0.22)), (291.1, None)]
V6.XF.clear()
def line_xf14(ci):
    if ci in V6.XF: return V6.XF[ci]
    ta, tb_ = V6.CUTB[ci][0], V6.CUTB[ci + 1][0]; tb = None; av = []
    Fa, Fb = int(round(ta * 24)) + 1, min(6811, int(round(tb_ * 24)))
    for F in range(Fa, Fb + 1, 3):
        t = tF(F)
        for kind, im in V6.line_layers(t):
            bb_ = im.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox() if im is not None else None
            if bb_ and kind == 'text' and (F - Fa) < 36: tb = bb_ if tb is None else (min(tb[0], bb_[0]), min(tb[1], bb_[1]), max(tb[2], bb_[2]), max(tb[3], bb_[3]))
        if C13.F_PRE[0] <= F <= C13.F_PRE[1]: continue      # 手のない画（人物なし）
        r = V6.pj(F)
        if r:
            for b in (V6.fbox(r, 0.30), V6.hbox(r)):
                if b: av.append(b)
    if tb is None: V6.XF[ci] = None; return None
    x0, y0, x1, y1 = tb; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; want = (V6.CUTB[ci][1][0] * W, V6.CUTB[ci][1][1] * H); best = None
    def hit(a0, a1, b0, b1): return sum(1 for q in av if not (a1 < q[0] or a0 > q[2] or b1 < q[1] or b0 > q[3]))
    for s_ in (1.0, 0.94):
        for tx in range(20, W - 19, 6):
            for ty in range(14, H - 13, 6):
                hw_, hh = (x1 - x0) * s_ / 2, (y1 - y0) * s_ / 2
                a0, a1, b0, b1 = tx - hw_, tx + hw_, ty - hh, ty + hh
                if a0 < 4 or a1 > W - 4 or b0 < 3 or b1 > H - 3: continue
                nh = hit(a0, a1, b0, b1)
                cst = abs(tx - want[0]) + abs(ty - want[1]) * 1.3 + 200 * (1 - s_) + 400 * nh / max(1, len(av))
                if nh == 0: cst -= 1000
                if best is None or cst < best[0]: best = (cst, tx, ty, s_, nh)
    V6.XF[ci] = (cx, cy) + best[1:4]
    print('LOG line_xf14', ci, V6.XF[ci], 'hits', best[4], 'of', len(av), 'text', tb, flush=True)
    return V6.XF[ci]
V6.line_xf = line_xf14
# 語れよ！のカット（261.77〜268.6）は寄りから引くので、1 倍の行は顔の横に入らない。左下（髪の先と服の上、目にはかからない）に固定する。
V6.XF[1] = tuple(v * R for v in (325.5, 137.5, 150, 250)) + (1.0,)

F0, F1 = 6143, 6811
def frames(a=F0, b=F1):
    od = V6.OUTF; os.makedirs(od, exist_ok=True)
    for F in range(a, b + 1):
        p = f'{od}/F_{F}.png'
        if os.path.exists(p) and not os.environ.get('S14_REDO'): continue
        C13.frame13(F).save(p)
        if F % 48 == 0: print('LOG comp', F, round(tF(F), 2), flush=True)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'frames': frames(*(int(x) for x in sys.argv[2:4])) if len(sys.argv) > 3 else frames()
    elif m == 'one':
        od = os.environ.get('S14_ONE', 'out/work/sabi3_v14/test'); os.makedirs(od, exist_ok=True)
        for F in sys.argv[2].split(','): C13.frame13(int(F)).save(f'{od}/F_{F}.png')
