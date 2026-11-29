"""[r1080 11-26 T10] tools/s2sky_gc_v1.py（2S の空を字の星＋大円に）の解像度の倍率つきの差し替え（元は変えない）。
元をそのまま読み（大円の粒・回転・字の星の描き方 make_glyph_layer・lift_bg・k_of_N はそのまま使う。字の星・帯の粒は SC＝W/480 で元から伸びる）、
W に比例していない 2 か所だけ直した関数を置く：
  - make_sky_c：字の星の層のにじみ GaussianBlur(0.6) → 0.6·K
  - patch_sky（c7）：arc_y の表 xs＝−200〜W+200、2 px ごと → −200·K〜W+200·K、2·K px ごと（960 と同じ所で表を引く＝K 倍の画で同じ弧）
K＝W/960。K＝1 なら元と同じ。使い方は tools/r1080/s2_c7_r.py（c7）。"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import ImageFilter
import s2sky_gc_v1 as G      # 読む前に C.stars_acc が元のままであること（G._STARS_ACC0 に取っておく）
from s2sky_gc_v1 import GC, AZ, EL, R, POLE, BANDV, BBR2, BPH2, BAND_K, GEXP, GMODE, SIG_B, KCUR, k_of_N, lift_bg, make_glyph_layer, basis, gc_y_cols, _STARS_ACC0

def make_sky_c(SK):
    W, H = SK.W, SK.H; SC = W / 480.0; K = W / 960.0; XX, YY = SK.XX, SK.YY
    def band_light(t, rec, G_):
        bx, by, bok = SK.project(BANDV, rec)
        kk = np.nonzero(bok)[0]
        gi = G_[np.clip(by[kk].astype(int), 0, H - 1), np.clip(bx[kk].astype(int), 0, W - 1)]
        ba = BBR2[kk] * 0.70 * BAND_K * gi * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + BPH2[kk]))
        col = np.tile(np.array((225, 232, 255.)), (len(kk), 1))
        facc = _STARS_ACC0((H, W), bx[kk], by[kk], np.ones(len(kk), int), col, ba, SC)
        fx, fy, fok = SK.project(SK.FINEV, rec)
        fw2 = np.exp(-((SK.FINEV @ POLE.astype(np.float32)) / 0.05) ** 2 / 2)
        fok &= (fw2 > 0.4)
        jj = np.nonzero(fok)[0]
        gj = G_[np.clip(fy[jj].astype(int), 0, H - 1), np.clip(fx[jj].astype(int), 0, W - 1)]
        fa = SK.FIBR[jj] * fw2[jj] * 0.5 * BAND_K * gj
        facc = facc + _STARS_ACC0((H, W), fx[jj], fy[jj], np.ones(len(jj), int), np.tile(np.array((225, 232, 255.)), (len(jj), 1)), fa, SC)
        return facc
    def sky_c(t, rec, M, ok_, dy):
        base = np.asarray(SK.bg(), np.float64)[..., :3]
        f, r, u = basis(rec); fp = rec['cam']['lens'] / 36.0 * W; P = POLE
        ed = float(getattr(SK, 'EXTRA_DY', 0.0))
        a = (XX - W / 2) / fp; b = (H / 2 - (YY - ed)) / fp
        d = (f @ P + a * (r @ P) + b * (u @ P)) / np.sqrt(1 + a * a + b * b)
        Bm = np.exp(-(d / SIG_B) ** 2).astype(np.float32)
        lit = np.clip(Bm * (0.26 + 0.16 * ok_ + 0.85 * np.clip(M * 1.3, 0, 1)), 0, 1)
        if SK.D.S.cut(t) == 7: lit = np.clip(lit * SK.band_spill_k(t), 0, 1)
        G_ = lit / np.maximum(Bm, 0.05) * np.clip(Bm * 3, 0, 1) / 0.42
        G_ = G_ ** GEXP if GMODE == 'all' else np.where(G_ > 1, G_ ** GEXP, G_)
        light = band_light(t, rec, G_)
        out = 255 - (255 - base) * (1 - np.clip(light, 0, 255) / 255)
        img = SK._np2im(out)
        st = SK.star_layer(t, rec, lit, 0.08 + 0.12 * ok_, 1.0, 0.3, dy)
        img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.6 * K))); img.alpha_composite(st)      # r1080：0.6 → 0.6·K
        return img, lit
    return sky_c

def patch_sky(SK, kind):
    """元の patch_sky と同じ（c7 の arc_y の表だけ K 倍の目で）"""
    if not GC: return
    SK.STARV = (SK.STARV.astype(float) @ R.T).astype(np.float32)
    SK.FINEV = (SK.FINEV.astype(float) @ R.T).astype(np.float32)
    g = make_glyph_layer(SK)
    if kind == 'c7': SK._star_layer0 = g
    else: SK.star_layer = g
    SK.sky_c = make_sky_c(SK)
    if kind == 'c7':
        W, H = SK.W, SK.H; K = W / 960.0; _tab = {}
        def arc_y(x):
            if 'y' not in _tab:
                rec = SK.D.S.rec(225.9); xs = np.arange(-200, 960 + 201, 2, dtype=float) * K; _tab['x'] = xs; _tab['y'] = gc_y_cols(rec, W, H, xs)
                print('LOG gc arc_y c7', [int(v) for v in np.interp(np.array([0, 236, 480, 720, 960]) * K, xs, _tab['y'])], flush=True)
            v = np.interp(np.asarray(x, float), _tab['x'], _tab['y'])
            return v if np.ndim(x) else float(v)
        SK.arc_y = arc_y
    print('LOG s2sky_gc_r patch', kind, 'apex', round(math.degrees(AZ), 2), round(math.degrees(EL), 2), 'W', SK.W, flush=True)
