"""[r1080 11-26 T10] tools/sabi2_v15b_2d.py の解像度の倍率つきの写し（元は変えない）。2S カット 7（tools/r1080/s2_c7_r.py）で使う。
W,H は tools/r1080/s2r_common.py（S2R_W／S2R_H、既定 960×540）、画素の値は K＝W/960 倍。K＝1 なら元と同じ画素。
倍率を掛けた所：人物の送り CH_KEYS・端の字の描き（画の外の判定 30・星の点 1.0・にじみ σ2.0／σ4.0）・縦のぶれを掛ける閾値 1.5。
縦のぶれの写しの間隔は 1.5 px のまま（K 倍の画では写しが K 倍に増え、縞が出ない）。計画（plan：U_POS・「う」の粒）は 960 で決めて K 倍して入れる。
--- 以下、元の説明 ---
[v15b 11-24] sabi2_v15_2d（＋sabi2_v15_sky）の上に重ねる直し。元のファイルは触らない（関数を差し替えるだけ）。
v15 の試し（out/conte/sabi2/v15/preview_221-229.7.mp4）を見て直した所：
  1. 「舞」223.82 の山が弱い：離れる字を 3 コマ白く明るく（にじみも強く）→ 色の星は 2 コマで出て、はじめ 0.3 秒は少し大きく。
  2. 灰の字が見えない（α 85 の紺の上の灰）：色の抜けた灰の字 (150,158,182) α 0.8 から 0.5〜1 秒で消える。空の 0.5 倍で下へ。
  3. 色の星：大の星は全部十字。半分（24 粒）は左上のゆるい群れへ収まり、残りの大・小の星は昇りながら空に散って残る（作者 11-24「間奏はらららららの星空を見せたい」：色は抜かない。V15B_FEW=1 で旧の 20〜30 粒）。小は 2.2〜3.0 px（960）。
  4. 「う」の間の人物（〜227.72）は顔を画に残す：227.6 ごろに目が画の下の縁、227.68 で前髪と帽子。抜けるのは間奏の頭の層（tools/il2_v15b_head.py、〜228.2）。
  5. 歌詞「う」：227.42 から人物と一緒に下へ沈みながら 227.69 までに消え、白い粒 2 つ。
  6. 終わりの空は紺のまま（間奏の灰へ寄せない）。紺→青は間奏の頭の層で上げる（調整役 11-24：灰の段をなくす）。
  uv run --with pillow --with numpy --with scipy python3 tools/sabi2_v15b_2d.py OUT_DIR [F0 F1]   （f 番号は sabi2 の 2S の番号、既定 563〜723）"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
os.environ.setdefault('V4_SKY', 'C')
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, ROOT + '/tools/r1080')
import sabi2_v15_2d_r as D
sys.modules['sabi2_v15_2d'] = D
from s2r_common import K
SK = D.SK
W, H = D.W, D.H
ss = D.ss

# ---- 4. 人物の送り（px、960）。目の位置は帽子の上から約 130 px 下、画の外へは送り 372 px 以上
D.CH_KEYS = [(t_, v_ * K) for t_, v_ in ((221.47, 0.0), (225.85, 20.0), (227.0, 70.0), (227.3, 115.0), (227.55, 160.0), (227.72, 210.0), (227.95, 320.0), (228.2, 470.0))]      # 11-24 調整役：「う」の間（〜227.72）は顔を画に残し、抜けるのは間奏の頭（il2_v15b_head）
if hasattr(D, '_CHI'): del D._CHI

# ---- 3. 色の星の計画
KEEP_N = 24
def plan():
    SK.plan_v15(D); D.plan_lyric_motes()
    rng = np.random.default_rng(1525)
    for gid, tr in list(SK.GREL.items()):      # 「舞」の 4 字は同じコマでいっせいに
        if tr < 224.0:
            SK.GREL[gid] = 223.82
            for r in SK.COL_ST:
                if r['gid'] == gid: r['tr'] -= tr - 223.82
    bigs = [r for r in SK.COL_ST if r['big']]
    order = {g: i for i, g in enumerate(sorted({r['gid'] for r in bigs}, key=lambda g: SK.GREL[g]))}
    for r in SK.COL_ST:
        if r['big']:
            i = order[r['gid']]; r['keep'] = (i % 2 == 0) and i < 2 * KEEP_N; r['cross'] = True
            r['sz'] = rng.uniform(5.0, 6.0) if r['keep'] else rng.uniform(4.0, 5.0)
            r['fd'] = rng.uniform(226.4, 227.3) if os.environ.get('V15B_FEW') else 1e9      # 11-24 作者「間奏はらららららの星空」→ 既定は色の星を全部残す
        else:
            r['sz'] = rng.uniform(2.2, 3.0); r['keep'] = False
            if not os.environ.get('V15B_FEW'): r['life'] = 99.0; r['br'] *= 0.8      # 小の星も残る（らららららの星空の始まり）
    # 5. 「う」の白い粒
    ly = Image.new('RGBA', (W, H), (0, 0, 0, 0)); D.draw_lyrics(ly, D.tf(D.fo(227.3)), 7)
    a = np.asarray(ly.split()[3]); ys, xs = np.nonzero(a > 80)
    if len(xs):
        cx, cy = float(xs.mean()), float(ys.mean()); U_POS[:] = [cx, cy]
        for j in range(2):
            D.LMOTE.append(dict(tb=227.46 + 0.09 * j, x=cx + rng.normal(0, 5), y=cy + rng.normal(0, 5), v=rng.uniform(45, 60), life=rng.uniform(1.3, 1.7), ph=rng.uniform(0, 6.3)))
    print('LOG v15b keep', sum(1 for r in SK.COL_ST if r.get('keep')), 'big', len(bigs), 'u', U_POS, flush=True)
U_POS = [0.0, 0.0]
_P = []

def col_pos(r, te):
    g = D.FIELD[7][r['gid']]; gx, gy = D.gpos(g, 7, r['tr']); y_tr = gy + D.dyf(r['tr'])
    u = te - r['tr']
    x = gx + r['dx'] + r['sw'] * math.sin(2 * math.pi * r['sf'] * u + r['sp']) - r['sw'] * math.sin(r['sp'])
    y = y_tr + r['dy'] - r['v'] * u * (1 - 0.3 * min(1.0, u / 3.0))
    if r.get('keep'):
        k = ss((te - max(r['tr'], 225.0)) / (227.72 - max(r['tr'], 225.0))) ** 1.3
        x = x + (r['gx'] - x) * k; y = y + (r['gy'] - y) * k
    return x, y

def star_alpha(r, te):
    u = te - r['tr']
    if u <= 0: return 0.0
    if not r['big']:
        if u > r['life']: return 0.0
        a = ss(u / 0.083) * (1 - ss((u - 0.6 * r['life']) / (0.4 * r['life'])))
    else:
        a = ss(u / 0.083)
        if not r['keep']: a *= 1 - ss((te - r['fd']) / 0.7)
    a *= r['br'] * (0.88 + 0.12 * math.sin(3.0 * te + r['ph']))
    return a * (0.85 + 0.15 * ss((te - 225.85) / 0.6))

def draw_stars(items, glow=1.4):
    """items: (x, y, s, col, A, cross)。960 の画に描く（2S と間奏の頭で同じ描き方）"""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, y, s, c, A, cross in items:
        Ai = int(255 * min(1.0, A))
        if Ai < 3: continue
        d.rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=c + (Ai,))
        if cross:
            d.rectangle([x - s / 4, y - s / 4, x + s / 4, y + s / 4], fill=(240, 250, 255, Ai))
            L = 3 + 2.2 * s; d.line([(x - L, y), (x + L, y)], fill=c + (Ai // 2,)); d.line([(x, y - L), (x, y + L)], fill=c + (Ai // 2,))
    g = lay.filter(ImageFilter.GaussianBlur(glow)); g.putalpha(g.split()[3].point(lambda v: min(255, int(v * 0.9))))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay); return out

def colour_items(te):
    LM = SK.lyr_map(); its = []
    for r in SK.COL_ST:
        a = star_alpha(r, te)
        if a < 0.01: continue
        x, y = col_pos(r, te)
        if not (-10 < x < W + 10 and -10 < y < H + 10): continue
        A = a * float(LM[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))])
        s = r['sz'] * (1 + 0.35 * (1 - ss((te - r['tr']) / 0.3)))      # 出た所で少し大きく、0.3 秒で落ち着く
        its.append((x, y, s, tuple(int(v) for v in r['col']), A, r['cross']))
    return its

# ---- 1・2. 字：離れる 3 コマ前から白く明るく、離れたら色の抜けた灰の字
GREY = (150, 158, 182)
def gstate(g, te):
    x, y = D.gpos(g, 7, te); tr = SK.GREL.get(g['gid'])
    if tr is None or te < tr: return x, y + D.dyf(te), None
    life = 0.5 + 0.5 * ((g['gid'] * 7919) % 100) / 100.0
    return x, y + D.dyf(tr) + 0.5 * (D.dyf(te) - D.dyf(tr)), 1 - ss((te - tr - 0.08) / life)
def draw_field(img, t):
    te = D.teff(t); F = D.field(7); grey = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lit = []
    for g in F:
        if g['li'] == 0: continue
        x, y, k = gstate(g, te)
        if not (-30 * K < x < W + 30 * K and -30 * K < y < H + 30 * K): continue
        lf = D.lyr_fade(7, x, y); s_ = g['s'] * D.FK[1]
        if k is not None:      # 色が抜けた灰の字
            if k < 0.01: continue
            D.paste_c(grey, D.glyph_tile(g['ch'], s_, GREY + (int(255 * 0.8 * k * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y); continue
        v = D.LIT.get(7, {}).get(g['gid'])
        if v is None or te < v[0]:      # 灯っていない端の字
            D.paste_c(grey, D.glyph_tile(g['ch'], s_, (100, 108, 132) + (int(150 * 0.45 * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y); continue
        ta, col = v; el = te - ta
        a = max(0.55, min(1.0, el / 0.10) * (0.35 + 0.65 * math.exp(-max(0.0, el - 0.4) / 2.6)))
        tr = SK.GREL.get(g['gid']); w = 0.0
        if tr is not None and te >= tr - 0.125: w = ss((te - (tr - 0.125)) / 0.085); a = 1.0      # 離れる 3 コマ前から
        lit.append((g, x, y, a, col, lf, w))
    img.alpha_composite(grey)
    if lit:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for g, x, y, a, col, lf, w in lit:
            cc = D.mixc(col, (92, 100, 128), min(1.0, a * 1.25)); cc = D.mixc((246, 250, 255), cc, 0.55 * w); s_ = g['s'] * D.FK[1]
            tile = D.glyph_tile(g['ch'], s_ * (1.0 + 0.06 * a + 0.08 * w), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf),)).rotate(g['rot'], resample=Image.BICUBIC)
            D.paste_c(lay, tile, x, y)
            if w > 0.01: D.paste_c(fl, D.glyph_tile(g['ch'], s_ * 1.1, col + (int(255 * w * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
            sx, sy = x - s_ * 0.62, y - s_ * 0.62; A = int(255 * min(1.0, 0.25 + 0.9 * a) * lf)
            sd.rectangle([sx - K, sy - K, sx + K, sy + K], fill=(236, 246, 255, A))
        gl = lay.filter(ImageFilter.GaussianBlur(2.0 * K)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
        img.alpha_composite(gl)
        f2 = fl.filter(ImageFilter.GaussianBlur(4.0 * K)); f2.putalpha(f2.split()[3].point(lambda v: min(255, int(v * 1.6)))); img.alpha_composite(f2)
        img.alpha_composite(st); img.alpha_composite(lay)

# ---- 6. 間奏の最初のコマ
_REF = []
def ref_il():
    if not _REF:
        import il2_2d_v15 as IL
        _REF.append(IL.frame(5465).convert('RGB').resize((W, H), Image.BICUBIC).convert('RGBA'))
    return _REF[0]
TINT = None      # 旧：(226.95, 0.72) で間奏の F5465（灰）へ寄せていた

def frame(t):
    cn = D.S.cut(t); te = D.teff(t)
    assert cn == 7, (t, cn)
    if not _P: plan(); _P.append(1)
    dsk = D.SW_SKY * D.sw_k(te); dy = D.tilt_dy(t, cn) + dsk; SK.EXTRA_DY = dsk
    dch = D.ch_shift(te); P, off = D.char_full(t, cn, te); d0 = D.ch_shift(te - 0.4 / D.FPS)
    if abs(dch - d0) > 1.5 * K:      # 速い所だけ縦のぶれ（0.4 コマ分）
        n = int(abs(dch - d0) / 1.5) + 1; acc = np.zeros((H, W, 4), np.float32)
        for i in range(n):
            a_ = np.asarray(D.crop_shift(P, off, dch + (d0 - dch) * i / (n - 1))).astype(np.float32); a_[..., :3] *= a_[..., 3:4] / 255.0; acc += a_
        acc /= n; rgb = np.where(acc[..., 3:4] > 0, acc[..., :3] / np.maximum(acc[..., 3:4] / 255.0, 1e-3), 0)
        ch = Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), acc[..., 3:4]], 2).astype('uint8'), 'RGBA')
    else: ch = D.crop_shift(P, off, dch)
    img, M = SK.sky(t, te, cn, dy, ch)
    draw_field(img, t)
    bg_ = SK.band_grey(te, D, D.dyf)
    if bg_ is not None: img.alpha_composite(bg_)
    if TINT:      # 11-24 調整役：灰を通さない → 既定は空を寄せない（紺のまま。青へは間奏の頭の層で上げる）
        kt = ss((te - TINT[0]) / TINT[1])
        if kt > 0.001: img = Image.blend(img, ref_il(), kt)
    sp_ = SK.spill_points(t, te, cn, dy)
    if sp_ is not None: img.alpha_composite(sp_)
    img.alpha_composite(draw_stars(colour_items(te)))
    lm = D.lyric_motes(te)
    if lm is not None: img.alpha_composite(lm)
    SK.halo(img, ch); img.alpha_composite(ch)
    ly = Image.new('RGBA', (W, H), (0, 0, 0, 0)); D.draw_lyrics(ly, t, cn)
    if te > 227.3:      # 「う」は人物と一緒に沈んで消える
        k = 1 - ss((te - 227.42) / 0.27); sh = 0.5 * (dch - D.ch_shift(227.3))
        ly = ly.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -sh), resample=Image.BILINEAR, fillcolor=(0, 0, 0, 0))
        ly.putalpha(ly.split()[3].point(lambda v: int(v * k)))
    img.alpha_composite(ly)
    return img

OUT = None
def _init(src, out):
    global OUT
    OUT = out; D.init(src, out)
    if not _P: plan(); _P.append(1)
def render(f):
    im = frame(D.tf(f)).convert('RGB'); im.save(f'{OUT}/f_{f:04d}.png')
    im.resize((480, 270), Image.LANCZOS).save(f'{OUT}_480/f_{f:04d}.png'); return f

if __name__ == '__main__':
    out = sys.argv[1]; f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (563, 723)
    assert not os.path.exists(out) or os.environ.get('V15B_ADD'), out
    os.makedirs(out, exist_ok=True); os.makedirs(out + '_480', exist_ok=True)
    src = ROOT + '/out/work/sabi_conte/s2v9c/conte'
    import multiprocessing as mp
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=_init, initargs=(src, out)) as pool:
        n = sum(1 for _ in pool.imap(render, range(f0, f1 + 1), chunksize=2))
    print('LOG frames', n, flush=True)
