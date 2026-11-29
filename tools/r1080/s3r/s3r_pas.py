"""[r1080 11-26] tools/palette_amber_sky.py の倍率版（R＝S3R_W/480。bloom・字の星の下限・画の外の余白を R 倍。R=1 で元と同じ）。元は変えない。
[palette_amber 11-25 夜] 全曲の色の方向（琥珀と少しの差し色、茜なし）の静止画の見本で使う空。見本専用（本番の描画ではない）。
作者 11-25 夜：「ピンクとか水色とかそういう生き生きしてるの避けて琥珀色と少しの差し色のほうが残酷でよいのでは…一貫して冷たい見た目に覚悟だけ乗せて」
         「（1・2・3 番サビの空を並べて）一番が違いすぎて二番以降に揃えるべき…形を一貫させるべき」
空の形：2S の星の台帳（tools/sabi2_v15_sky.py の乱数 77 の STARV／FINEV をそのまま同じ順に引く）を、そのコマのカメラ（proj_anim の fwd・lens）で画に写す。
  星は小さな字 S（tools/gs_v39_gs_render2.py と同じ字の面積平均の描き方、480 幅で 4／6／8 px）、天の川は世界に固定した大円の帯（細かい星の粒）。
  ※ 2S の天の川は画の位置で固定の弧（band_tex）。見本では世界に固定した大円で代用した（本番で 2S の帯とそろえる）。
色づく星：星ごとに決まった順位 u。lit(t)（0〜1）より u が小さい星が色に灯る（琥珀の系統＋差し色の割合 ACC_SHARE）。"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import il2c_v16_common as C
R = int(os.environ.get('S3R_W', '480')) / 480.0

# ---- 台帳（sabi2_v15_sky.py と同じ乱数・同じ引く順）
_rng = np.random.default_rng(77)
NST = 13000
_az = _rng.uniform(-math.pi, math.pi, NST)
_el = np.arcsin(_rng.uniform(math.sin(math.radians(-35)), math.sin(math.radians(88)), NST))
STARV = np.stack([np.sin(_az) * np.cos(_el), np.cos(_az) * np.cos(_el), np.sin(_el)], 1).astype(np.float32)
STSZ = _rng.choice(np.array([1.4, 1.4, 1.4, 1.8, 1.8, 2.4, 3.2]), NST)
STBR = _rng.uniform(0.5, 1.0, NST)
STPH = _rng.uniform(0, 6.3, NST)
STCOL = np.array([(240, 242, 255), (200, 218, 255), (220, 206, 255)])[_rng.integers(0, 3, NST)]
NFI = 30000
_az2 = _rng.uniform(-math.pi, math.pi, NFI); _el2 = np.arcsin(_rng.uniform(math.sin(math.radians(-35)), math.sin(math.radians(88)), NFI))
FINEV = np.stack([np.sin(_az2) * np.cos(_el2), np.cos(_az2) * np.cos(_el2), np.sin(_el2)], 1).astype(np.float32)
FIBR = _rng.uniform(0.35, 0.9, NFI); FIPH = _rng.uniform(0, 6.3, NFI)
TIER = np.where(STSZ < 1.6, 1, np.where(STSZ < 2.0, 2, 3))
# 色づきの順位（見本だけの追加。台帳の乱数を乱さないよう別の乱数）
_r2 = np.random.default_rng(1125)
RANK = _r2.uniform(0, 1, NST) * np.where(TIER == 3, 0.55, np.where(TIER == 2, 0.8, 1.0))      # 明るい星から先に灯る
PICK = _r2.uniform(0, 1, NST)      # 色の選び
FRANK = _r2.uniform(0, 1, NFI)
# 天の川：世界に固定した大円（極 P）。正面（+y）で高さ約 8°、右（+x）へ下がる斜めの帯
POLE = np.array((0.30, -0.02, 1.0), np.float32); POLE /= np.linalg.norm(POLE)
_d = FINEV @ POLE
FIW = np.exp(-(_d / 0.085) ** 2 / 2)                       # 帯の中ほど濃い
FIN = (_r2.uniform(0, 1, NFI) < 0.06 + 0.94 * FIW)          # 帯の外はまばら
_ds = STARV @ POLE
STW = 0.55 + 0.45 * np.exp(-(_ds / 0.12) ** 2 / 2)         # 字の星も帯の上で少し明るい
# 帯の粒（見本の代用：2S の band_tex の粒の密度に近づけるため、大円のまわりに細かい粒を足す）
NB = 70000
_e1 = np.cross(POLE, np.array((0, 0, 1.0), np.float32)); _e1 /= np.linalg.norm(_e1); _e2 = np.cross(POLE, _e1)
_th = _r2.uniform(-math.pi, math.pi, NB); _off = _r2.normal(0, 0.055, NB) * (1 + 0.6 * np.sin(3 * _th) ** 2)
BANDV = (np.cos(_th)[:, None] * _e1[None] + np.sin(_th)[:, None] * _e2[None]) * np.cos(_off)[:, None] + POLE[None] * np.sin(_off)[:, None]
BANDV = BANDV.astype(np.float32); BBR = _r2.uniform(0.2, 0.8, NB) * np.exp(-(_off / 0.08) ** 2 / 2); BPH = _r2.uniform(0, 6.3, NB); BRANK = _r2.uniform(0, 1, NB)

# ---- 色（見本の組）
AMBER = [(236, 156, 72), (255, 196, 118), (255, 222, 168), (204, 122, 64)]      # 琥珀・蜜・淡い金・焦げた琥珀
ACCENTS = {
    'A': None,                      # 琥珀だけ
    'B': (196, 222, 255),           # 冷たい青白（2S の星の青白と同じ系統）
    'C': (150, 136, 180),           # くすんだ藤（2S の藤の星・服の藤色の縁を、彩度を落として）
    'D': (178, 84, 62),             # 錆びた朱
}
ACC_SHARE = 0.16
def star_cols(var):
    acc = ACCENTS.get(var)
    am = np.array(AMBER, float)[(PICK * 4).astype(int) % 4]
    if acc is None: return am
    isacc = (PICK * 997 % 1.0) < ACC_SHARE
    return np.where(isacc[:, None], np.array(acc, float)[None], am)

# ---- 星の字（gs_v39_gs_render2 と同じ）
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
POOL = list('してふくいこれ不ず今けでにえどよわつむざせもがかさ失たとみひうなをら先ゆ抗おは')
SIZES = {1: 4, 2: 6, 3: 8}
GSC = float(os.environ.get("PA_GSC", "0.8"))      # 見本：2S の 480 の見え（ほぼ点）に寄せる縮め
_MASK = {}
def gmask(ch, px):
    k = (ch, px)
    if k not in _MASK:
        if len(_MASK) > 3000: _MASK.clear()      # r1080：大きい字の型でメモリを食わない（結果は同じ）
        S = 8 if px <= 60 else 4; f = ImageFont.truetype(FONT, int(round(px * S))); n = int(px * S * 2) + 8; im = Image.new('L', (n, n), 0)
        ImageDraw.Draw(im).text((n // 2, n // 2), ch, fill=255, font=f, anchor='mm')
        bb = im.getbbox(); im = im.crop(bb) if bb else im
        w, h = max(1, round(im.width / S)), max(1, round(im.height / S))
        _MASK[k] = np.asarray(im.resize((w, h), Image.BOX), float) / 255.0
    return _MASK[k]
def glyph_acc(shape, x, y, tier, col, a, idx, sc, grow):
    acc = np.zeros(shape + (3,))
    for i in range(len(x)):
        if a[i] <= 0.01: continue
        px = max(3.0 * R, round(SIZES[int(tier[i])] * GSC * sc * grow[i] * 4) / 4)
        m = gmask(POOL[(int(idx[i]) * 2654435761 + 23 * 97531) % len(POOL)], px); h, w = m.shape
        fx0, fy0 = x[i] - w / 2, y[i] - h / 2; x0, y0 = math.floor(fx0), math.floor(fy0); ax, ay = fx0 - x0, fy0 - y0
        mm = np.zeros((h + 1, w + 1))
        mm[:h, :w] += m * (1 - ax) * (1 - ay); mm[:h, 1:] += m * ax * (1 - ay); mm[1:, :w] += m * (1 - ax) * ay; mm[1:, 1:] += m * ax * ay
        h, w = h + 1, w + 1
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(shape[1], x0 + w), min(shape[0], y0 + h)
        if xa >= xb or ya >= yb: continue
        acc[ya:yb, xa:xb] += mm[ya - y0:yb - y0, xa - x0:xb - x0, None] * (col[i] * a[i] * 1.15 * C.GAIN[int(tier[i])])[None, None]
    return acc

def project(V, cam, W, H):
    f = np.array(cam['fwd'], np.float32); f /= np.linalg.norm(f)
    up = np.array((0, 0, 1), np.float32)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    fp = cam['lens'] / 36.0 * W
    z = V @ f; ok = z > 0.2
    x = W / 2 + fp * (V @ r) / np.maximum(z, 1e-3) + cam.get('shift_x', 0.0) * W; y = H / 2 - fp * (V @ u) / np.maximum(z, 1e-3)
    m_ = 12 * W / 480.0; ok &= (x > -m_) & (x < W + m_) & (y > -m_) & (y < H + m_)
    return x, y, ok

def sky_light(W, H, cam, t, lit=0.0, var='A', gain=1.0, above=False, lit_boost=1.0):
    """星空の光（H,W,3、0〜255 の足し算の量）と、灯った星だけの光（にじみ用）を返す。above：地平より下の星を描かない（後半の字の原）"""
    sc = W / 480.0
    x, y, ok = project(STARV, cam, W, H)
    if above: ok &= STARV[:, 2] > 0.005
    ii = np.nonzero(ok)[0]
    tw = 0.85 + 0.15 * np.sin(2 * math.pi * 0.35 * t + STPH[ii])
    a = STBR[ii] * STW[ii] * tw * 0.40 * gain
    base = STCOL[ii].astype(float)
    L = np.clip((lit - RANK[ii]) / 0.06, 0, 1)        # 灯る量
    col = base * (1 - L[:, None]) + star_cols(var)[ii] * L[:, None]
    a = a * (1 + 1.6 * L * lit_boost)
    grow = 1 + 0.25 * L
    acc = glyph_acc((H, W), x[ii], y[ii], TIER[ii], col, a, ii, sc, grow)
    lacc = glyph_acc((H, W), x[ii], y[ii], TIER[ii], col, a * L, ii, sc, grow) if L.max() > 0 else np.zeros((H, W, 3))
    # 天の川の細かい粒
    fx, fy, fok = project(FINEV, cam, W, H)
    if above: fok &= FINEV[:, 2] > 0.005
    fok &= FIN
    jj = np.nonzero(fok)[0]
    fa = FIBR[jj] * (0.25 + 0.75 * FIW[jj]) * 0.55 * gain * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + FIPH[jj]))
    fl = np.clip((lit * 0.8 - FRANK[jj]) / 0.08, 0, 1)      # 頂点では帯の粒も少し色づく
    fcol = np.array((225, 232, 255.))[None] * (1 - fl[:, None]) + np.array(AMBER[2], float)[None] * fl[:, None]
    facc = C.stars_acc((H, W), fx[jj], fy[jj], np.ones(len(jj), int), fcol, fa, sc)
    bx, by, bok = project(BANDV, cam, W, H)
    if above: bok &= BANDV[:, 2] > 0.005
    kk = np.nonzero(bok)[0]
    ba = BBR[kk] * 0.60 * gain * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + BPH[kk]))
    bl = np.clip((lit * 0.8 - BRANK[kk]) / 0.08, 0, 1)
    bcol = np.array((225, 232, 255.))[None] * (1 - bl[:, None]) + np.array(AMBER[2], float)[None] * bl[:, None]
    facc = facc + C.stars_acc((H, W), bx[kk], by[kk], np.ones(len(kk), int), bcol, ba, sc)
    # 字の星の光輪（字の画の中だけ）
    hb = np.asarray(Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1 * sc)), float)
    acc = acc + hb * 0.6 * np.clip(acc.max(-1) / 6.0, 0, 1)[..., None]
    return acc + facc, lacc

def bloom(lacc, sc=1.0, k=1.0):
    """灯った星の光（字の形のにじみ 3 段。丸いぼけにしない）"""
    from scipy import ndimage as ND
    out = np.zeros_like(lacc)
    for r_, w_ in ((0.9, 0.9), (2.4, 1.2), (5.5, 1.0)):
        out += ND.gaussian_filter(lacc, (r_ * sc * R, r_ * sc * R, 0)) * w_
    return out * k

def screen(base, light):
    base = np.asarray(base, float)
    return 255 - (255 - base) * (1 - np.clip(light, 0, 255) / 255)

def night_grad(W, H, top=(9, 12, 30), bot=(18, 24, 50)):
    g = np.linspace(0, 1, H)[:, None, None] ** 1.2
    return np.array(top, float) + (np.array(bot, float) - np.array(top, float)) * g * np.ones((1, W, 1))
