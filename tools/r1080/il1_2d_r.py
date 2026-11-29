"""[r1080 11-26] tools/il1_v61i_2d.py（間奏1 v62j の 2D、480×270 固定）の解像度の倍率つきの写し。元は変えない。
IL1R_W／IL1R_H（既定 480×270。1080 は 1920 1080）で描く。K＝H/270。K＝1 なら元と同じ画素（確かめ：tools/r1080/il1_2d_r.py cmp）。
倍率を入れた所：星の字の大きさ（SC＝W/480、元から）、ほどける星の選び（画の中ほど ±175px・上 8px・下 30px）、帯より上の 3D の字を消す縁（4px・12px）、
  星を写す時の画の外の余白（palette_amber_sky.project の 12px）。2A の地（PLATE_2A）は 480 の c2a.mp4 で当てた 3 次の面を W×H で評価する。
3D の層（背景透明）は大きさが違えば (W,H) に伸ばして読む（試し用。本番は 1920×1080 の out/work/r1080/il1/full3）。
--- 以下、元の説明 ---
[間奏1 v61i 11-26] 2D の仕上げ：空（1S と同じ星の台帳 seed 77・天の川 seed 2525 の形）＋ほどけて落ちる字の星 ＋ 3D（背景透明）の山と流れ。
作者の決定（docs/il1_author_notes.md）：入りは案 A（1S と同じ空の天の川から色が抜け、字の星が句ごとにほどけて落ち、カメラが下へ追って砂時計の山へ）。
  - 空の地：3D（scenes/il_hourglass.py の haze）と同じ画面の階調（窓座標の式をそのまま。v9 の画と 1〜2 の差）。2A の頭に向けて 141.18〜142.08 で 2A の地へ寄せる。
  - 星・帯：tools/palette_amber_sky.py の台帳（1S・2S・3S と同じ）と tools/sabi1_sky_v1.py の大円の帯（seed 2525）。色は抜けたまま（lit＝0、白と青白）。
    空全体を一つの回転で回し、入りの見上げ（仰角 30°）の画の中ほどを帯が右上がりに横切るようにする（形は同じ、向きだけ。1S の v3 と同じやり方）。
  - 字の星がほどける：帯の上の字の星を、帯に沿って 4〜7 個ずつの組（句）にし、組ごとに 128.95〜131.6 の間にほどけて真下へ落ちる（横に揺らさない）。
    落ちながら 1.3 秒で薄れ、3D の流れ（空の高くから句のまとまりで降る前の曲の歌詞）へ渡す。残った帯と星は 131.0〜132.6 で消える（空の字はみな降りた）。
  - カメラ：3D が書き出した cam.json（コマごとの向き・レンズ）で空を写す（ティルトと一緒に星が動く）。
usage: uv run --with pillow --with numpy --with scipy python3 tools/il1_v61i_2d.py <3D の dir> <cam.json> <出力 dir> F0 F1
  出力は撮影処理の前の 480×270 の f_<F>.png（F＝曲のコマ）。3D の f_0001＝曲のコマ 3084（128.5 秒）"""
import json, math, os, sys
import numpy as np
from PIL import Image
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import palette_amber_sky as PS

W0, H0 = 480, 270
W, H = int(os.environ.get('IL1R_W', W0)), int(os.environ.get('IL1R_H', H0)); FPS = 24
K = H / H0; assert abs(W / W0 - K) < 1e-9, (W, H)
def k(v): return v * K
F3D0 = 3084
SC = W / 480.0

def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ---- 地（il_hourglass.py の haze と同じ式。線形で混ぜて sRGB）
def srgb(x): return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 0), 1 / 2.4) - 0.055) * 255
_X = (np.arange(W) + 0.5) / W; _Y = 1 - (np.arange(H) + 0.5) / H
_f = np.clip(_Y[:, None] - 0.35 * _X[None, :] + 0.175, 0, 1)
_top, _bot = np.array([0.011, 0.015, 0.040]), np.array([0.0037, 0.0043, 0.013])
PLATE = srgb(_bot + (_top - _bot) * _f[..., None])
PLATE_2A = None          # 2A の地（撮影処理の前）。main で out/work/sec2a_float/c2a.mp4 の 25〜60 コマの中央値から作る
T_END0, T_END1 = 141.18, 142.08

# ---- 空の向き：入りの見上げの画の中ほど（仰角 34°）を、帯が画面の右上がり 22° で横切るように極を決め、台帳ごと回す
_d0 = np.array((0.0, 1.0, 0.18)); _d0 /= np.linalg.norm(_d0)
_pa = np.cross(_d0, np.array((1.0, 0, 0))); _pa /= np.linalg.norm(_pa)
POLE2 = math.cos(math.radians(35)) * _pa + math.sin(math.radians(35)) * np.array((1.0, 0, 0)); POLE2 /= np.linalg.norm(POLE2)
if POLE2[2] < 0: POLE2 = -POLE2
_r3 = np.random.default_rng(2525); NB2 = 60000
_e1 = np.cross(POLE2, np.array((0, 0, 1.0))); _e1 /= np.linalg.norm(_e1); _e2 = np.cross(POLE2, _e1)
_th = _r3.uniform(-math.pi, math.pi, NB2); _off = _r3.normal(0, 0.028, NB2) * (1 + 0.5 * np.sin(3 * _th) ** 2)
BANDV2 = ((np.cos(_th)[:, None] * _e1[None] + np.sin(_th)[:, None] * _e2[None]) * np.cos(_off)[:, None] + POLE2[None] * np.sin(_off)[:, None])
BBR2 = _r3.uniform(0.2, 0.8, NB2) * np.exp(-(_off / 0.04) ** 2 / 2); BPH2 = _r3.uniform(0, 6.3, NB2)

def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b); s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3)
    vx = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
    return np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)

BAND_EL, BAND_SLOPE = 32.0, 10.0     # 帯が通る仰角（3D の流れの生まれる高さ＝h_sp に合わせる）と画面の傾き
def setup_sky(az_cam):
    """az_cam：入りのカメラの方位（ラジアン、+y から +x 向き）"""
    global STARV, FINEV, BANDV, POLE
    el = math.radians(BAND_EL); v1 = np.array((math.sin(az_cam) * math.cos(el), math.cos(az_cam) * math.cos(el), math.sin(el)))
    f = v1; r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f)
    T = math.cos(math.radians(BAND_SLOPE)) * r + math.sin(math.radians(BAND_SLOPE)) * u
    P = np.cross(v1, T); P /= np.linalg.norm(P)
    R = rot_between(POLE2, P)
    STARV = (PS.STARV.astype(float) @ R.T); FINEV = (PS.FINEV.astype(float) @ R.T); BANDV = BANDV2 @ R.T; POLE = R @ POLE2

def project(V, cam, W, H):
    """palette_amber_sky.project と同じ。画の外の余白 12px だけ K 倍"""
    f = np.array(cam['fwd'], np.float32); f /= np.linalg.norm(f)
    up = np.array((0, 0, 1), np.float32)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    fp = cam['lens'] / 36.0 * W
    z = V @ f; ok = z > 0.2
    x = W / 2 + fp * (V @ r) / np.maximum(z, 1e-3) + cam.get('shift_x', 0.0) * W; y = H / 2 - fp * (V @ u) / np.maximum(z, 1e-3)
    mg = k(12)
    ok &= (x > -mg) & (x < W + mg) & (y > -mg) & (y < H + mg)
    return x, y, ok
def proj(V, cam):
    x, y, ok = project(V.astype(np.float32), cam, W, H); return x, y, ok

# ---- ほどける字の星（帯の上の星を帯に沿った組に）
DET = None
def setup_detach(cam0):
    global DET
    bw = np.exp(-((STARV @ POLE) / 0.07) ** 2 / 2)
    x, y, ok = proj(STARV, cam0)
    ii = np.nonzero(ok & (bw > 0.30) & (np.abs(x - W / 2) < k(175)) & (y > k(8)) & (y < H - k(30)))[0]     # 流れの上（画の中ほど）の字の星がほどける
    # 帯に沿った角度で並べ、4〜7 個ずつ組にする
    e1 = np.cross(POLE, (0, 0, 1.0)); e1 /= np.linalg.norm(e1); e2 = np.cross(POLE, e1)
    ang = np.arctan2(STARV[ii] @ e2, STARV[ii] @ e1); ii = ii[np.argsort(ang)]
    rng = np.random.default_rng(7301); groups = []; kq = 0
    while kq < len(ii):
        n = int(rng.integers(4, 8)); groups.append(ii[kq:kq + n]); kq += n
    st = np.zeros(PS.NST) + 1e9; dl = np.zeros(PS.NST); g = np.zeros(PS.NST); grp = np.full(PS.NST, -1)
    order = rng.permutation(len(groups))
    for j, gi in enumerate(order):
        t0 = 128.95 + 2.65 * (j / max(1, len(groups) - 1)) ** 0.85 + rng.uniform(-0.08, 0.08)   # 組ごとの時刻（最初はぽつぽつ、だんだん多く）
        for s in groups[gi]:
            st[s] = t0 + rng.uniform(0, 0.22); g[s] = rng.uniform(16, 22); grp[s] = gi      # 字ごとに少しずつずれて（ゆるい句）
    DET = dict(st=st, g=g, grp=grp, n=len(groups), m=len(ii))
    print('LOG detach groups', len(groups), 'stars', len(ii), flush=True)

def sky_k(t): return 0.55 * (1 - ss((t - 131.0) / 1.6))          # 残った帯と星（色の抜けた空）。空の字がみな降りて消える

def stars(cam, t):
    acc = np.zeros((H, W, 3)); k = sky_k(t)
    x, y, ok = proj(STARV, cam)
    bw = np.exp(-((STARV @ POLE) / 0.07) ** 2 / 2)
    keep = (bw > 0.35) | (PS.TIER >= 3) | ((PS.PICK * 7.3) % 1.0 < 0.15)
    tw = 0.85 + 0.15 * np.sin(2 * math.pi * 0.35 * t + PS.STPH)
    a = PS.STBR * (0.30 + 0.70 * bw) * tw * 0.36
    still = t < DET['st']
    if k > 0.003:
        ii = np.nonzero(ok & keep & still)[0]
        acc += PS.glyph_acc((H, W), x[ii], y[ii], PS.TIER[ii], PS.STCOL[ii].astype(float), a[ii] * k, ii, SC, np.ones(len(ii)))
        bx, by, bok = proj(BANDV, cam); kk = np.nonzero(bok)[0]
        ba = BBR2[kk] * 0.70 * k * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + BPH2[kk]))
        ba = ba * (1 - 0.6 * ss((t - 129.2) / 2.4))                       # 帯の粒も字がほどけるにつれて薄く
        acc += PS.C.stars_acc((H, W), bx[kk], by[kk], np.ones(len(kk), int), np.tile(np.array((225, 232, 255.)), (len(kk), 1)), ba, SC)
    # ほどけた字の星：真下へ落ちる（空に対して仰角が下がる）。1.3 秒で薄れる
    dd = np.nonzero((t >= DET['st']) & (t < DET['st'] + 1.6))[0]
    if len(dd):
        tau = t - DET['st'][dd]; drop = np.radians(0.5 * DET['g'][dd] * tau ** 2 + 2.0 * tau)
        V = STARV[dd].copy(); hz = np.sqrt(V[:, 0] ** 2 + V[:, 1] ** 2); el = np.arctan2(V[:, 2], hz) - drop
        V = np.stack([V[:, 0] / hz * np.cos(el), V[:, 1] / hz * np.cos(el), np.sin(el)], 1)
        xd, yd, okd = proj(V, cam)
        fade = np.clip(1 - tau / 1.3, 0, 1) ** 1.2 * (1 + 0.6 * np.exp(-tau / 0.25))      # ほどける瞬間に少しだけ明るく
        ad = np.maximum(a[dd], 0.25) * 2.6 * fade * okd
        acc += PS.glyph_acc((H, W), xd, yd, np.maximum(PS.TIER[dd], 2), np.tile(np.array((236, 238, 248.)), (len(dd), 1)), ad, dd, SC, np.full(len(dd), 1.5))
    return acc

def frame(F, d3, camj):
    t = F / FPS; f3 = F - F3D0 + 1
    c = camj[f3 - 1]; cam = dict(fwd=c['fwd'], lens=c['lens'] * 36.0 / c.get('sensor', 36.0))
    base = PLATE.copy()
    if PLATE_2A is not None and t > T_END0:
        u = ss((t - T_END0) / (T_END1 - T_END0)); base = base * (1 - u) + PLATE_2A * u
    img = PS.screen(base, stars(cam, t))
    im3 = Image.open(f'{d3}/f_{f3:04d}.png').convert('RGBA')
    if im3.size != (W, H): im3 = im3.resize((W, H), Image.BICUBIC)      # 試し用（大きさの違う 3D の層）
    fg = np.asarray(im3, float)
    al = fg[..., 3:4] / 255.0
    kb = sky_k(t) / 0.55
    if kb > 0.003:   # 帯より上の 3D の字は見せない：字は帯から出てくる（帯の中ほどの線より上を消す。帯が消えるにつれて戻す）
        e1 = np.cross(POLE, (0, 0, 1.0)); e1 /= np.linalg.norm(e1); e2 = np.cross(POLE, e1)
        th = np.linspace(-math.pi, math.pi, 4000); C_ = np.cos(th)[:, None] * e1[None] + np.sin(th)[:, None] * e2[None]
        bx, by, bok = proj(C_, cam)
        if bok.sum() > 2:
            o = np.argsort(bx[bok]); yb = np.interp(np.arange(W), bx[bok][o], by[bok][o])
            m = np.clip((np.arange(H)[:, None] - (yb[None, :] - k(4.0))) / k(12.0), 0, 1); m = m * m * (3 - 2 * m)
            al = al * (1 - kb * (1 - m))[..., None]
    out = fg[..., :3] * al + img * (1 - al)
    return Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8))

def plate_2a():
    import subprocess
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'out/work/sec2a_float/c2a.mp4', '-vf', 'select=between(n\\,25\\,60)', '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H0, W0, 3).astype(float)      # c2a.mp4 は 480×270
    m = np.median(a, 0)
    yy_, xx_ = np.mgrid[0:H0, 0:W0]; xn, yn = xx_ / W0 - 0.5, yy_ / H0 - 0.5      # 歌詞・字を外して x・y の 3 次の面を当てる（地だけ）
    A = np.stack([xn ** i * yn ** j for i in range(4) for j in range(4 - i)], -1).reshape(-1, 10); out = np.zeros((H, W, 3))
    yy2, xx2 = np.mgrid[0:H, 0:W]; xn2, yn2 = (xx2 + 0.5) / W - 0.5 / K - 0.5, (yy2 + 0.5) / H - 0.5 / K - 0.5      # 大きい画の画素の中心を 480 の座標で（K＝1 で上と同じ）
    if K == 1: xn2, yn2 = xn, yn
    A2 = np.stack([xn2 ** i * yn2 ** j for i in range(4) for j in range(4 - i)], -1).reshape(-1, 10)
    for c in range(3):
        v = m[..., c].reshape(-1); w = np.ones_like(v, bool)
        for _ in range(4):
            co, *_ = np.linalg.lstsq(A[w], v[w], rcond=None); r = v - A @ co; w = r < 2.5 * np.std(r[w]) + 1.0
        out[..., c] = (A2 @ co).reshape(H, W)
    return out

if __name__ == '__main__':
    d3, camf, out, F0, F1 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    os.makedirs(out, exist_ok=True)
    camj = json.load(open(camf))
    print('LOG r1080 il1', W, H, 'K', K, flush=True)
    c0 = camj[0]; fw = np.array(c0['fwd']); setup_sky(math.atan2(fw[0], fw[1]))
    setup_detach(dict(fwd=camj[F0 - F3D0]['fwd'], lens=c0['lens']))
    PLATE_2A = plate_2a()
    for F in range(F0, F1 + 1):
        frame(F, d3, camj).save(f'{out}/f_{F}.png')
    print('LOG frames', F0, F1, flush=True)
