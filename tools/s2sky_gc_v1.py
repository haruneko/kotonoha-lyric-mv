"""[2S 空 gc v1 11-26] 2 番サビ（197.6〜227.7、2S の f1〜723）の空を 1S・3S と揃える試し（480 の判定用）。元のスクリプトは変えない（関数を差し替えるだけ）。
作者の決定（docs/todo_1080.md 11-26、docs/code_review_fable_v51.md §2-6）：
  (a) 2S の頭（197.6〜219.6）とカット 7 の背景の星を字の星 S に（台帳 seed 77 のまま。見本 out/conte/sky_unify_mock/src_py/s2_glyph.py と同じ描き方）
  (b) 天の川を画に固定の弧（sabi2_v8_sky／v15_sky の arc_y・band_tex）→ 3S の世界に固定の大円（tools/sabi3_v12_comp.py:53〜58、seed 2525 の粒）へ
向き：3S の大円をそのまま 2S のカメラ（方位 −28°〜36°、カット 7 は −65°）で写すと、カット 3〜7 では帯が地平の下で画に入らない。
  1S v3（tools/sabi1_sky_v3.py）と同じく、空全体（台帳の星・帯の粒・細かい星）を一つの回転で回し、2S の中では世界に固定のまま。
  帯の頂 S2GC_APEX_AZ／EL（既定 −17.85°／7.12°）は、各カットで今の弧（arc_y）に近く通るよう最小二乗で選んだ（カット 7 を 3 倍の重み）。
カット 7 の崩れ（v12〜v16 の割れ目・前線・崩れの粒・昇る星・帯の灰の字）は arc_y（画の弧）から生まれていたので、
  arc_y を「カット 7 の基準のカメラ（225.9 の向き）で大円を写した y」に差し替える。前線（front）・割れ目の x（SRC_X）・時刻・量は今のまま。
  帯の痩せ（band_spill_k）・かけらの灯り（M）は、今と同じ式の lit を大円からの角の距離で作り、帯の粒の明るさに掛ける。
空の地の持ち上げ（tools/sky_lift55_2s.py SKY_K=1.6、5416〜5464 は 1.6→1.0 の smoothstep）も同じ値で掛ける。
  S2GC=0 で今の空（突き合わせ用：s2v21sky_e と同じ画素になること）。
usage:
  c16：NPROC=8 uv run --with pillow --with numpy --with scipy python3 tools/s2sky_gc_v1.py c16 OUT_DIR [F0 F1]      （2S の f1〜528、960）
  c7 ：NPROC=8 uv run --with pillow --with numpy --with scipy python3 tools/s2sky_gc_v1.py c7 OUT_DIR N0 N1         （通しのコマ 5270〜5464、f_(N-4741)、960）"""
import math, os, sys, runpy
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import il2c_v16_common as C
_STARS_ACC0 = C.stars_acc      # 点の描き方（gs_v39_gs_render2 が C.stars_acc を字に替える前に取っておく）

GC = os.environ.get('S2GC', '1') == '1'
AZ = math.radians(float(os.environ.get('S2GC_APEX_AZ', '-17.85')))
EL = math.radians(float(os.environ.get('S2GC_APEX_EL', '7.12')))
BAND_K = float(os.environ.get('S2GC_BAND_K', '1.0'))      # 帯の粒の明るさの掛け（3S と同じ＝1.0）
GEXP = float(os.environ.get('S2GC_GEXP', '0.6'))
GMODE = os.environ.get('S2GC_GMODE', 'hi')      # hi：1 を超える所だけ丸める（v2 から）／all：全部（v1 の見本 out/work/s2sky_gc/v1）
SIG_B = float(os.environ.get('S2GC_SIGB', '0.045'))       # 灯り（lit）の場の幅（rad）。帯の粒の広がり（σ 約 0.03）を覆う

# ---- 3S の天の川（tools/sabi3_v12_comp.py:53〜58 と同じ式・同じ乱数）
_d0 = np.array((0.0, 1.0, 0.18)); _d0 /= np.linalg.norm(_d0)
_pa = np.cross(_d0, np.array((1.0, 0, 0))); _pa /= np.linalg.norm(_pa)
POLE2 = math.cos(math.radians(35)) * _pa + math.sin(math.radians(35)) * np.array((1.0, 0, 0)); POLE2 /= np.linalg.norm(POLE2)
if POLE2[2] < 0: POLE2 = -POLE2
_r3 = np.random.default_rng(2525); NB2 = 60000
_e1 = np.cross(POLE2, np.array((0, 0, 1.0))); _e1 /= np.linalg.norm(_e1); _e2 = np.cross(POLE2, _e1)
_th = _r3.uniform(-math.pi, math.pi, NB2); _off = _r3.normal(0, 0.028, NB2) * (1 + 0.5 * np.sin(3 * _th) ** 2)
BANDV2 = ((np.cos(_th)[:, None] * _e1[None] + np.sin(_th)[:, None] * _e2[None]) * np.cos(_off)[:, None] + POLE2[None] * np.sin(_off)[:, None]).astype(np.float32)
BBR2 = _r3.uniform(0.2, 0.8, NB2) * np.exp(-(_off / 0.04) ** 2 / 2); BPH2 = _r3.uniform(0, 6.3, NB2); BRANK2 = _r3.uniform(0, 1, NB2)

# ---- 空全体を回す（1S v3 と同じ作り）
P_NEW = np.array((-math.sin(AZ) * math.sin(EL), -math.cos(AZ) * math.sin(EL), math.cos(EL)))      # 帯の頂 (AZ, EL) に対する極
def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b); s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3)
    vx = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
    return np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)
R = rot_between(POLE2, P_NEW)
BANDV = (BANDV2.astype(float) @ R.T).astype(np.float32); POLE = R @ POLE2

# ---- 空の地の持ち上げ（sky_lift55_2s.py と同じ。倍率はコマで変わる）
KCUR = [1.6]
def k_of_N(N):
    if N < 5416: return 1.6
    u = (N - 5416) / 48; return round(1.6 - 0.6 * (3 * u * u - 2 * u * u * u), 4)      # s2v21sky_c7ramp/run.sh と同じ
def lift_bg(D):
    bg0 = D.bg
    def bg(cn):
        im = bg0(cn); K = KCUR[0]
        if K == 1.0: return im
        a = np.asarray(im).astype(np.float32); a[..., :3] *= K
        return Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), 'RGBA')
    D.bg = bg

# ---- (a) 字の星（見本 s2_glyph.py と同じ：palette_amber_sky.glyph_acc の足し算、字 S×0.8、光輪は字の画の中だけ）
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
POOL = list('してふくいこれ不ず今けでにえどよわつむざせもがかさ失たとみひうなをら先ゆ抗おは')
SIZES = {1: 4, 2: 6, 3: 8}
_M = {}
def gmask(ch, px):
    k = (ch, px)
    if k not in _M:
        S = 8; f = ImageFont.truetype(FONT, int(round(px * S))); n = int(px * S * 2) + 8; im = Image.new('L', (n, n), 0)
        ImageDraw.Draw(im).text((n // 2, n // 2), ch, fill=255, font=f, anchor='mm')
        bb = im.getbbox(); im = im.crop(bb) if bb else im
        _M[k] = np.asarray(im.resize((max(1, round(im.width / S)), max(1, round(im.height / S))), Image.BOX), float) / 255.0
    return _M[k]
def make_glyph_layer(SK):
    W, H = SK.W, SK.H; SC = W / 480.0; GAIN = {1: 0.71, 2: 1.0, 3: 1.0}
    def star_layer_glyph(t, rec, M, base, gain, size_k, dy):
        acc = np.zeros((H, W, 3))
        x, y, ok = SK.project(SK.STARV, rec)
        for i in np.nonzero(ok)[0]:
            X, Y = float(x[i]), float(y[i])
            if not (0 <= X < W and 0 <= Y < H): continue
            m = float(M[int(Y), int(X)])
            a = SK.STBR[i] * (base + (gain - base) * m ** 1.1) * (0.85 + 0.15 * math.sin(2.9 * t + SK.STPH[i]))
            a = min(1.0, a)
            if a < 0.01: continue
            sz = SK.STSZ[i]; tier = 1 if sz < 1.6 else (2 if sz < 2.0 else 3)
            px = max(3.0, round(SIZES[tier] * 0.8 * SC * (1.0 + size_k * m) * 4) / 4)
            g = gmask(POOL[(int(i) * 2654435761 + 23 * 97531) % len(POOL)], px); h, w = g.shape
            fx0, fy0 = X - w / 2, Y - h / 2; x0, y0 = math.floor(fx0), math.floor(fy0); ax, ay = fx0 - x0, fy0 - y0
            mm = np.zeros((h + 1, w + 1))      # 部分画素の置き（gs_v39_gs_render2 と同じ。パンの間に字が 1 px ずつ跳ねないように）
            mm[:h, :w] += g * (1 - ax) * (1 - ay); mm[:h, 1:] += g * ax * (1 - ay); mm[1:, :w] += g * (1 - ax) * ay; mm[1:, 1:] += g * ax * ay
            h, w = h + 1, w + 1
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
            if xa >= xb or ya >= yb: continue
            acc[ya:yb, xa:xb] += mm[ya - y0:yb - y0, xa - x0:xb - x0, None] * (np.array(SK.STCOL[i], float) * a * 1.15 * GAIN[tier])[None, None]
        hb = np.asarray(Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1 * SC)), float)
        acc = acc + hb * 0.6 * np.clip(acc.max(-1) / 6.0, 0, 1)[..., None]
        al = np.clip(acc.max(-1) / 255.0, 0, 1)
        rgb = acc / np.maximum(al, 1e-4)[..., None]
        return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), (al * 255)[..., None]], -1).astype(np.uint8), 'RGBA')
    return star_layer_glyph

# ---- (b) 大円の帯
def basis(rec):
    f = np.array(rec['cam']['fwd'], np.float64); f /= np.linalg.norm(f); up = np.array((0, 0, 1.0))
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); return f, r, u
def gc_y_cols(rec, W, H, xs):
    """そのカメラで大円が画の列 x を通る y（EXTRA_DY なし）"""
    f, r, u = basis(rec); fp = rec['cam']['lens'] / 36.0 * W; P = POLE
    a = (np.asarray(xs, float) - W / 2) / fp; b = -(f @ P + a * (r @ P)) / (u @ P)
    return H / 2 - b * fp
def make_sky_c(SK):
    W, H = SK.W, SK.H; SC = W / 480.0; XX, YY = SK.XX, SK.YY
    def band_light(t, rec, G):
        """3S の sky_front と同じ帯の粒（BANDV、seed 2525）と帯の上の細かい星（FINEV）。明るさは画の上の G（1＝灯っていない帯）を掛ける"""
        bx, by, bok = SK.project(BANDV, rec)
        kk = np.nonzero(bok)[0]
        gi = G[np.clip(by[kk].astype(int), 0, H - 1), np.clip(bx[kk].astype(int), 0, W - 1)]
        ba = BBR2[kk] * 0.70 * BAND_K * gi * (0.85 + 0.15 * np.sin(2 * math.pi * 0.3 * t + BPH2[kk]))
        col = np.tile(np.array((225, 232, 255.)), (len(kk), 1))
        facc = _STARS_ACC0((H, W), bx[kk], by[kk], np.ones(len(kk), int), col, ba, SC)
        fx, fy, fok = SK.project(SK.FINEV, rec)
        fw2 = np.exp(-((SK.FINEV @ POLE.astype(np.float32)) / 0.05) ** 2 / 2)
        fok &= (fw2 > 0.4)
        jj = np.nonzero(fok)[0]
        gj = G[np.clip(fy[jj].astype(int), 0, H - 1), np.clip(fx[jj].astype(int), 0, W - 1)]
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
        lit = np.clip(Bm * (0.26 + 0.16 * ok_ + 0.85 * np.clip(M * 1.3, 0, 1)), 0, 1)      # 今と同じ式（弧の Bm を大円の Bm に）
        if SK.D.S.cut(t) == 7: lit = np.clip(lit * SK.band_spill_k(t), 0, 1)      # 崩れ：前線の内側の帯が空き、縁が灯る
        G = lit / np.maximum(Bm, 0.05) * np.clip(Bm * 3, 0, 1) / 0.42      # 灯っていない帯（開いた後）＝1
        # 粒は詰まっているので、1 を超える灯り（かけら）は GEXP 乗で丸める（そのままだと灯った所が白い塊になる）。
        # 1 より下（212.9 の前の暗い帯・崩れて空いた所）はそのまま（v1 の見本 GMODE=all は全部を丸めたので、崩れの穴が浅かった）
        G = G ** GEXP if GMODE == 'all' else np.where(G > 1, G ** GEXP, G)
        light = band_light(t, rec, G)
        out = 255 - (255 - base) * (1 - np.clip(light, 0, 255) / 255)      # 3S と同じ screen
        img = SK._np2im(out)
        st = SK.star_layer(t, rec, lit, 0.08 + 0.12 * ok_, 1.0, 0.3, dy)
        img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.6))); img.alpha_composite(st)
        return img, lit
    return sky_c

def patch_sky(SK, kind):
    """kind：'c16'（sabi2_v8_sky）／'c7'（sabi2_v15_sky）"""
    if not GC: return
    SK.STARV = (SK.STARV.astype(float) @ R.T).astype(np.float32)
    SK.FINEV = (SK.FINEV.astype(float) @ R.T).astype(np.float32)
    g = make_glyph_layer(SK)
    if kind == 'c7': SK._star_layer0 = g      # v12 の star_layer（225.6〜227.0 の明るさの持ち上げ）はそのまま、中の描き方だけ字に
    else: SK.star_layer = g
    SK.sky_c = make_sky_c(SK)
    if kind == 'c7':
        W, H = SK.W, SK.H; _tab = {}
        def arc_y(x):
            """カット 7 の基準のカメラ（225.9）で大円を写した y（今の arc_y と同じく EXTRA_DY・振り上げは足さない）"""
            if 'y' not in _tab:
                rec = SK.D.S.rec(225.9); xs = np.arange(-200, W + 201, 2, dtype=float); _tab['x'] = xs; _tab['y'] = gc_y_cols(rec, W, H, xs)
                print('LOG gc arc_y c7', [int(v) for v in np.interp([0, 236, 480, 720, 960], xs, _tab['y'])], flush=True)
            v = np.interp(np.asarray(x, float), _tab['x'], _tab['y'])
            return v if np.ndim(x) else float(v)
        SK.arc_y = arc_y
    print('LOG s2sky_gc patch', kind, 'apex', round(math.degrees(AZ), 2), round(math.degrees(EL), 2), flush=True)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'c16':
        import sabi2_v8_2d as D; lift_bg(D)
        patch_sky(D.SK, 'c16')
        sys.argv = ['sabi2_v19_2d.py', 'c16', 's2v10_on2c'] + sys.argv[2:]
        runpy.run_path(ROOT + '/tools/sabi2_v19_2d.py', run_name='__main__')
    elif m == 'c7':
        os.environ['V12D_OS'] = ROOT + '/out/work/sabi_conte/s2v10_on2b_c7top/conte'      # gs_v39_gs_render2.py と同じ値
        import sabi2_v15_2d as D; lift_bg(D)
        SK = D.SK
        patch_sky(SK, 'c7')
        _sky0 = SK.sky
        def sky(t, te, cn, dy, ch):
            N = int(round((t - D.T0) * D.FPS)) + 1 + 4741; K = k_of_N(N)
            if K != KCUR[0]: KCUR[0] = K; SK._BG = None
            return _sky0(t, te, cn, dy, ch)
        SK.sky = sky
        os.environ['GS_FULL'] = '1'
        sys.argv = ['gs_v39_gs_render2.py', 'c7', 'S'] + sys.argv[2:]
        runpy.run_path(ROOT + '/tools/gs_v39_gs_render2.py', run_name='__main__')
    else: raise SystemExit('c16 | c7')
