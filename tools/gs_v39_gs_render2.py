"""星を「ごく小さい字」で描く動画用の連番（tools/v19_glyphstar_test.py と同じ差し替え。ただし星ごとに字を固定・部分画素で置く）。
  part = c7 | head | body ; mode = pt | S | M ; 出力 OUT/f_N.png（480×270、N は通しのコマ番号）
  python3 gs_render.py part mode OUT N0 N1"""
import os, sys, math, re
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import il2c_v16_common as C
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
POOL = list('してふくいこれ不ず今けでにえどよわつむざせもがかさ失たとみひうなをら先ゆ抗おは')      # 歌詞の字のうち、小さくしても四角い板にならない（画の濃淡がはっきりした）字 40
SIZES = {'S': {1: 4, 2: 6, 3: 8}, 'M': {1: 6, 2: 8, 3: 11}}
part, MODE, OUT, N0, N1 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
_ORIG = C.stars_acc; _MASK = {}; C._GIDS = None
def gmask(ch, px):
    k = (ch, px)
    if k not in _MASK:
        S = 8; f = ImageFont.truetype(FONT, int(round(px * S))); n = int(px * S * 2) + 8; im = Image.new('L', (n, n), 0)
        ImageDraw.Draw(im).text((n // 2, n // 2), ch, fill=255, font=f, anchor='mm')
        bb = im.getbbox(); im = im.crop(bb) if bb else im
        w, h = max(1, round(im.width / S)), max(1, round(im.height / S))
        _MASK[k] = np.asarray(im.resize((w, h), Image.BOX), float) / 255.0      # 面積平均（LANCZOS の縁の揺れで枠の中が薄く光らないように）
    return _MASK[k]
def gidx(key):
    kind, j = key; s = {'r': 11, 's': 23, 'n': 37}[kind]
    return ((int(j) * 2654435761 + s * 97531) & 0xffffffff) % len(POOL)
def stars_acc_glyph(shape, x, y, tier, col, a, sc=1.0, grow=None):
    if MODE == 'pt': C._GIDS = None; return _ORIG(shape, x, y, tier, col, a, sc, grow)
    keys = C._GIDS; C._GIDS = None; C._GLY = True
    acc = np.zeros(shape + (3,))
    x = np.asarray(x, float); y = np.asarray(y, float); tier = np.asarray(tier, int); col = np.asarray(col, float).reshape(-1, 3); a = np.asarray(a, float)
    if len(x) == 0: return acc
    assert keys is not None and len(keys) == len(x), ('keys', None if keys is None else len(keys), len(x))
    g = np.ones(len(x)) if grow is None else np.asarray(grow, float)
    for i in range(len(x)):
        if a[i] <= 0.01: continue
        px = max(3.0, round(SIZES[MODE][int(tier[i])] * sc * g[i] * 4) / 4)
        m = gmask(POOL[gidx(keys[i])], px); h, w = m.shape
        fx0, fy0 = x[i] - w / 2, y[i] - h / 2; x0, y0 = math.floor(fx0), math.floor(fy0); ax, ay = fx0 - x0, fy0 - y0
        mm = np.zeros((h + 1, w + 1))      # 部分画素の置き（双一次）：整数への丸めでコマごとに跳ねないように
        mm[:h, :w] += m * (1 - ax) * (1 - ay); mm[:h, 1:] += m * ax * (1 - ay); mm[1:, :w] += m * (1 - ax) * ay; mm[1:, 1:] += m * ax * ay
        h, w = h + 1, w + 1
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(shape[1], x0 + w), min(shape[0], y0 + h)
        if xa >= xb or ya >= yb: continue
        acc[ya:yb, xa:xb] += mm[ya - y0:yb - y0, xa - x0:xb - x0, None] * (col[i] * a[i] * 1.15 * C.GAIN[int(tier[i])])[None, None]
    return acc
C.stars_acc = stars_acc_glyph
C._GLY = False; _HALO = C.halo
def halo_glyph(acc, sc=1.0):
    """字の星の光輪：ぼかしを字の画（光のある画素）の中だけに足す。字の外の四角い板を作らない。字以外（粒）は元の halo"""
    if not C._GLY: return _HALO(acc, sc)
    C._GLY = False
    if os.environ.get('GS_HALO', 'shape') == 'orig': return _HALO(acc, sc)
    im = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)); h = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1 * sc)), float)
    m = np.clip(acc.max(-1) / 6.0, 0, 1)[..., None]
    return acc + h * 0.6 * m
C.halo = halo_glyph

def sub(src, a, b, n=1):
    assert src.count(a) == n, (a, src.count(a)); return src.replace(a, b)
def patch_s16():
    import sabi2_v16_2d as S16
    src = open(ROOT + '/tools/sabi2_v16_2d.py', encoding='utf-8').read()
    fn = src[src.index('def colour_items(te):'):]; fn = fn[:fn.index('\n_PLAN15B')]
    fn = sub(fn, '    for r in ROWS:', '    for _ri, r in enumerate(ROWS):')
    fn = sub(fn, "its.append((x, y, r['tier'], colour(r, te), A, grow(r, te)))", "its.append((x, y, r['tier'], colour(r, te), A, grow(r, te), ('r', _ri)))")
    fn = sub(fn, '    x, y, tier, col, a, g = zip(*its)', '    x, y, tier, col, a, g, _k = zip(*its); C._GIDS = list(_k)')
    exec(fn, S16.__dict__)
    S16.B.colour_items = S16.colour_items
    S16.B.draw_stars = lambda its, glow=None: S16.draw_items(its)
    return S16
def patch_il16():
    import il2_v16 as V
    src = open(ROOT + '/tools/il2_v16.py', encoding='utf-8').read()
    f1 = src[src.index('def il1_16(t):'):]; f1 = f1[:f1.index('\ndef sky3d16(t):')]
    f1 = sub(f1, 'X = []; Y = []; T_ = []; CL = []; A = []; G = []', 'X = []; Y = []; T_ = []; CL = []; A = []; G = []; K_ = []')
    f1 = sub(f1, "CL.append(desat(st['rgb'], sk)); A.append(a); G.append(1.0)", "CL.append(desat(st['rgb'], sk)); A.append(a); G.append(1.0); K_.append(('s', i))")
    f1 = sub(f1, '    for xs, ys_, tr, c, a, g in inh_state(t):', '    for _j, (xs, ys_, tr, c, a, g) in enumerate(inh_state(t)):')
    f1 = sub(f1, '        X.append(x); Y.append(y); T_.append(tr); CL.append(c); A.append(a); G.append(g)', "        X.append(x); Y.append(y); T_.append(tr); CL.append(c); A.append(a); G.append(g); K_.append(('r', _j))")
    f1 = sub(f1, '    acc = C.halo(C.stars_acc((H, W), X, Y, T_', '    C._GIDS = K_; acc = C.halo(C.stars_acc((H, W), X, Y, T_')
    exec(f1, V.__dict__)
    f2 = src[src.index('def sky3d16(t):'):]; f2 = f2[:f2.index('\ndef cp(t)')]
    f2 = sub(f2, '    acc = C.halo(C.stars_acc((H, W), x[pt]', "    C._GIDS = [('s', int(k_)) if k_ < n0 else ('r', int(k_ - n0)) for k_ in np.where(pt)[0]]; acc = C.halo(C.stars_acc((H, W), x[pt]")
    f2 = sub(f2, '    pts = []', '    pts = []; _NK = []')
    f2 = sub(f2, '    for nd in IL.NEAR:', '    for _ni, nd in enumerate(IL.NEAR):')
    f2 = sub(f2, "            pts.append((xx_, yy_, desat(nd['rgb'], sk), an))", "            pts.append((xx_, yy_, desat(nd['rgb'], sk), an)); _NK.append(('n', _ni))")
    f2 = sub(f2, '        xx, yy, cc, aa = zip(*pts); acc2', '        C._GIDS = _NK; xx, yy, cc, aa = zip(*pts); acc2')
    exec(f2, V.__dict__)
    return V

SRC = ROOT + '/out/work/sabi_conte/s2v10_on2b/conte'
os.environ['V12D_OS'] = ROOT + '/out/work/sabi_conte/s2v10_on2b_c7top/conte'
SP = os.path.join(os.environ['LM_TMP'], 'gs')
if part == 'c7':
    patch_s16()
    import sabi2_v18_2d as S18
    import sabi2_v19_2d as T19
    T19.tone_patch(S18.D, ROOT + '/tools/sabi2_v15_2d.py')
    import lyric_fall_2s_hook as LFH; LFH.install_c7(S18)
    def init(): S18._init(SRC, SP + '/none_c7')
    def frame(N):
        f = N - 4741
        im = S18.B.frame(S18.D.tf(f)).convert('RGB')
        return im if os.environ.get('GS_FULL') else im.resize((480, 270), Image.LANCZOS)
else:
    V = patch_il16()
    import il2_v18 as V18
    if part == 'head':
        import sabi2_v19_2d as T19
        _o = V.S2._init; V.S2._init = lambda s_, o_: _o(SRC, o_)
        T19.tone_patch(V.S2.D, ROOT + '/tools/sabi2_v15_2d.py')
    def init(): V18.init18()
    def frame(N): return V18.frame(N).convert('RGB')
def _w(N):
    frame(N).save(f'{OUT}/f_{N}.png' if part != 'c7' or not os.environ.get('GS_FULL') else f'{OUT}/f_{N - 4741:04d}.png'); return N
if __name__ == '__main__':
    assert not os.path.exists(OUT), OUT
    os.makedirs(OUT)
    import multiprocessing as mp
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=init) as pool:
        n = sum(1 for _ in pool.imap(_w, range(N0, N1 + 1), chunksize=2))
    print('LOG frames', n, part, MODE, flush=True)
