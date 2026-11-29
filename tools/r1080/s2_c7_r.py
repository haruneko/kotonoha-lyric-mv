"""[r1080 11-26 T10] 2 番サビ カット 7（通しの 5270〜5464＝2S の f529〜723）の 2D を、解像度の倍率つきで描く入口。
今の描き（960）＝ tools/s2sky_gc_v1.py c7 OUT 5270 5464（out/work/s2sky_gc/v2/c7）と同じ組み立てを、倍率つきの写しで：
  tools/r1080/s2sky_gc_r.py（空を字の星＋大円に）・sabi2_v15_sky_r・sabi2_v15_2d_r・sabi2_v15b_2d_r・sabi2_v16_2d_r・sabi2_v17_2d_r・sabi2_v18_2d_r
  （それぞれ sys.modules の元の名前にも入る）、tools/gs_v39_gs_render2.py c7 S と同じ星の字（stars_acc_glyph・halo_glyph、patch_s16 は v16_r の文で）、
  tools/sabi2_v19_2d.py の tone_patch（v15_2d_r の文で）、落ちる字は tools/r1080/lyric_fall_2s_hook_r.py（無ければ元の lyric_fall_2s_hook）。
計画は 960 で決めて K 倍して入れる：端の字・声の色の連鎖・行の置き場（GXF）・層のずれ・かけら・崩れの粒・灰の字・色の星・歌詞の粒などは
  人物の 3D・歌詞の層の画素や乱数の受け入れで決まるので、K≠1 でそのまま決め直すと別の物になる。K≠1 のときは S2R_PLAN（既定 out/work/r1080/s2c7_plan/plan960.pkl、
  無ければ 960 で作る）を読み、画素の値を K 倍して入れてから描く。K＝1 で S2R_PLAN が無ければ元と同じく各 process で決める。
入力の 3D（out/work/sabi_conte/s2v10_on2b/conte、余白つき s2v10_on2b_c7top/conte 960×780）・歌詞の層（960）は (W,H) へ伸ばして読む（1080 の層ができる前の試し）。
usage:
  S2R_W=1920 S2R_H=1080 [S2R_LIST=n,n,..] [NPROC=4] uv run -q --with pillow --with numpy --with scipy python3 tools/r1080/s2_c7_r.py OUT N0 N1   → OUT/f_(N-4741):04d.png
  S2R_W=960 S2R_H=540 python3 tools/r1080/s2_c7_r.py plan PLAN.pkl      （計画だけ、960 で）
  python3 tools/r1080/s2_c7_r.py cmp <dir A> <dir B> n,n,..|a:b [down]   ← f_*.png どうしの差（down：A を B の大きさへ LANCZOS で縮めて比べる、PSNR も）"""
import os, sys, math, pickle, subprocess
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)

def frames(a):
    fs = []
    for x in a.split(','):
        fs += list(range(int(x.split(':')[0]), int(x.split(':')[1]) + 1)) if ':' in x else [int(x)]
    return fs

if __name__ == '__main__' and sys.argv[1] == 'cmp':
    import numpy as np
    from PIL import Image
    A, B_ = sys.argv[2], sys.argv[3]; down = len(sys.argv) > 5 and sys.argv[5] == 'down'; ms = []; worst = (0, None)
    for n in frames(sys.argv[4]):
        f = n - 4741 if n > 4741 else n
        a = Image.open(f'{A}/f_{f:04d}.png').convert('RGB'); b = Image.open(f'{B_}/f_{f:04d}.png').convert('RGB')
        if down and a.size != b.size: a = a.resize(b.size, Image.LANCZOS)
        a = np.asarray(a).astype(int); b = np.asarray(b).astype(int); d = np.abs(a - b); ms.append(d.mean())
        mse = float((d.astype(float) ** 2).mean()); ps = 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)
        print(n, f, 'max', d.max(), 'mean', round(float(d.mean()), 4), 'psnr', round(ps, 2), 'n>8', int((d.max(2) > 8).sum()), flush=True)
        if d.max() > worst[0]: worst = (int(d.max()), n)
    print('ALL frames', len(ms), 'mean', round(float(np.mean(ms)), 4), 'worst max', worst); sys.exit()

sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s2r_common as RC
K, W, H = RC.K, RC.W, RC.H
import s2sky_gc_r as GC      # （s2sky_gc_v1 を読む＝C.stars_acc の元を取っておく。gs の差し替えより先に）
import il2c_v16_common as C

# ---- s2sky_gc_v1.py c7 と同じ準備
os.environ['V12D_OS'] = os.environ.get('S2R_C7TOP') or (ROOT + '/out/work/sabi_conte/s2v10_on2b_c7top/conte')      # [11-26] 人物の余白つきの連番（カメラも 2 コマ打ちの組みは S2R_C7TOP）
import sabi2_v15_sky_r; sys.modules['sabi2_v15_sky'] = sabi2_v15_sky_r
import sabi2_v15_2d_r as D; sys.modules['sabi2_v15_2d'] = D
assert D.SK is sabi2_v15_sky_r and D.W == W
GC.lift_bg(D)
SK = D.SK
GC.patch_sky(SK, 'c7')
_sky0 = SK.sky
def sky(t, te, cn, dy, ch):
    N = int(round((t - D.T0) * D.FPS)) + 1 + 4741; k = GC.k_of_N(N)
    if k != GC.KCUR[0]: GC.KCUR[0] = k; SK._BG = None
    return _sky0(t, te, cn, dy, ch)
SK.sky = sky

# ---- tools/gs_v39_gs_render2.py（c7 S）と同じ星の字
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
POOL = list('してふくいこれ不ず今けでにえどよわつむざせもがかさ失たとみひうなをら先ゆ抗おは')
SIZES = {1: 4, 2: 6, 3: 8}
_ORIG = C.stars_acc; _MASK = {}; C._GIDS = None
def gmask(ch, px):
    k = (ch, px)
    if k not in _MASK:
        S = 8; f = ImageFont.truetype(FONT, int(round(px * S))); n = int(px * S * 2) + 8; im = Image.new('L', (n, n), 0)
        ImageDraw.Draw(im).text((n // 2, n // 2), ch, fill=255, font=f, anchor='mm')
        bb = im.getbbox(); im = im.crop(bb) if bb else im
        w, h = max(1, round(im.width / S)), max(1, round(im.height / S))
        _MASK[k] = np.asarray(im.resize((w, h), Image.BOX), float) / 255.0
    return _MASK[k]
def gidx(key):
    kind, j = key; s = {'r': 11, 's': 23, 'n': 37}[kind]
    return ((int(j) * 2654435761 + s * 97531) & 0xffffffff) % len(POOL)
def stars_acc_glyph(shape, x, y, tier, col, a, sc=1.0, grow=None):
    keys = C._GIDS; C._GIDS = None; C._GLY = True
    acc = np.zeros(shape + (3,))
    x = np.asarray(x, float); y = np.asarray(y, float); tier = np.asarray(tier, int); col = np.asarray(col, float).reshape(-1, 3); a = np.asarray(a, float)
    if len(x) == 0: return acc
    assert keys is not None and len(keys) == len(x), ('keys', None if keys is None else len(keys), len(x))
    g = np.ones(len(x)) if grow is None else np.asarray(grow, float)
    for i in range(len(x)):
        if a[i] <= 0.01: continue
        px = max(3.0, round(SIZES[int(tier[i])] * sc * g[i] * 4) / 4)
        m = gmask(POOL[gidx(keys[i])], px); h, w = m.shape
        fx0, fy0 = x[i] - w / 2, y[i] - h / 2; x0, y0 = math.floor(fx0), math.floor(fy0); ax, ay = fx0 - x0, fy0 - y0
        mm = np.zeros((h + 1, w + 1))
        mm[:h, :w] += m * (1 - ax) * (1 - ay); mm[:h, 1:] += m * ax * (1 - ay); mm[1:, :w] += m * (1 - ax) * ay; mm[1:, 1:] += m * ax * ay
        h, w = h + 1, w + 1
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(shape[1], x0 + w), min(shape[0], y0 + h)
        if xa >= xb or ya >= yb: continue
        acc[ya:yb, xa:xb] += mm[ya - y0:yb - y0, xa - x0:xb - x0, None] * (col[i] * a[i] * 1.15 * C.GAIN[int(tier[i])])[None, None]
    return acc
C.stars_acc = stars_acc_glyph
C._GLY = False; _HALO = C.halo
def halo_glyph(acc, sc=1.0):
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
    """gs_v39_gs_render2.patch_s16 と同じ（文は v16_r から）"""
    import sabi2_v16_2d_r as S16; sys.modules['sabi2_v16_2d'] = S16
    src = open(ROOT + '/tools/r1080/sabi2_v16_2d_r.py', encoding='utf-8').read()
    fn = src[src.index('def colour_items(te):'):]; fn = fn[:fn.index('\n_PLAN15B')]
    fn = sub(fn, '    for r in ROWS:', '    for _ri, r in enumerate(ROWS):')
    fn = sub(fn, "its.append((x, y, r['tier'], colour(r, te), A, grow(r, te)))", "its.append((x, y, r['tier'], colour(r, te), A, grow(r, te), ('r', _ri)))")
    fn = sub(fn, '    x, y, tier, col, a, g = zip(*its)', '    x, y, tier, col, a, g, _k = zip(*its); C._GIDS = list(_k)')
    exec(fn, S16.__dict__)
    S16.B.colour_items = S16.colour_items
    S16.B.draw_stars = lambda its, glow=None: S16.draw_items(its)
    return S16
S16 = patch_s16()
import sabi2_v18_2d_r as S18
assert S18.D is D and S18.SK is SK and S16.D is D
import sabi2_v19_2d as T19
T19.tone_patch(S18.D, ROOT + '/tools/r1080/sabi2_v15_2d_r.py')
try:
    import lyric_fall_2s_hook_r as LFH
except ImportError:
    import lyric_fall_2s_hook as LFH; print('LOG s2_c7_r: lyric_fall_2s_hook_r が無いので元の落ちる字（K≠1 では置き場がずれる）', flush=True)
LFH.install_c7(S18)
B = S18.B
SRC = os.environ.get('S2R_SRC7') or (ROOT + '/out/work/sabi_conte/s2v10_on2b/conte')      # [11-26] 人物の連番（proj_anim.json）
SP = os.path.join(os.environ['LM_TMP'], 'gs')

# ---- 計画（960 で決めて K 倍）
def dump_plan(path):
    assert K == 1.0, '計画は 960 で決める'
    S18._init(SRC, SP + '/none_c7'); D.lyr_box(7)
    P = dict(FIELD=D.FIELD, EVENTS=D.EVENTS, LIT=D.LIT, SEEDS=D.SEEDS, INHERIT=D.INHERIT, XF=D.XF, GXF=D.GXF, ND_OFF=D.ND_OFF, FLT=list(D._FLT),
             SPLIT_off=D.SPLIT['off'], LMOTE=D.LMOTE, LYRBOX=D.LYRBOX,
             PATCH=SK.PATCH, FR=SK.FR, SPA=SK.SPA, SPF0=SK.SPF0, SPP=SK.SPP, RIS=SK.RIS, COL_ST=SK.COL_ST, GREL=SK.GREL, GREM=SK.GREM, SPCOL=SK.SPCOL,
             U_POS=list(B.U_POS), ROWS=S16.ROWS, TR=S18.TR)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + '.tmp', 'wb') as f: pickle.dump(P, f)
    os.replace(path + '.tmp', path); print('LOG plan dumped', path, flush=True)
def _sd(d, keys, k):
    for q in keys:
        if q in d: d[q] = d[q] * k
def load_plan(path):
    """960 の計画を読み、画素の値を K 倍して各 module に入れる（init の「無ければ決める」が飛ぶ）"""
    P = pickle.load(open(path, 'rb')); k = K
    for cn, F in P['FIELD'].items():
        for g in F: _sd(g, ('x', 'y', 's'), k)
    SEEDS = {cn: [(t, x * k, y * k, c) for t, x, y, c in v] for cn, v in P['SEEDS'].items()}
    xf = lambda v: (v[0] * k, v[1] * k, v[2], (v[3][0] * k, v[3][1] * k))
    XF = {key: xf(v) for key, v in P['XF'].items()}; GXF = {key: xf(v) for key, v in P['GXF'].items()}
    ND = {g: (v[0] * k, v[1] * k) for g, v in P['ND_OFF'].items()}; SO = {g: (v[0] * k, v[1] * k) for g, v in P['SPLIT_off'].items()}
    for r in P['LMOTE']: _sd(r, ('x', 'y', 'v'), k)
    LB = {cn: [tuple(c * k for c in bb) for bb in v] for cn, v in P['LYRBOX'].items()}
    for p in P['PATCH']:
        p['c'] = (p['c'][0] * k, p['c'][1] * k); p['drift'] = (p['drift'][0] * k, p['drift'][1] * k); p['R'] = p['R'] * k
    for f in P['FR']: _sd(f, ('x0', 'y0', 'vx', 'vy', 'ax', 'ay', 'sz'), k)
    _sd(P['SPA'], ('x0', 'y0', 'vx', 'vy', 'sw_a'), k)      # sz は描く所で K 倍
    if P['RIS'] is not None: _sd(P['RIS'], ('x0', 'y0', 'xf', 'yf', 'sz', 'wa'), k)
    for r in P['COL_ST'] or []: _sd(r, ('dx', 'dy', 'v', 'sw', 'gx', 'gy', 'sz'), k)
    for r in P['GREM'] or []: _sd(r, ('x', 'y', 's'), k)
    for r in P['ROWS']: _sd(r, ('dx', 'dy', 'v', 'sw', 'x0', 'y0'), k)
    new = dict(FIELD=P['FIELD'], EVENTS=P['EVENTS'], LIT=P['LIT'], INHERIT=P['INHERIT'], XF=XF, GXF=GXF, LYRBOX=LB, GREL=P['GREL'])
    for nm, dst in (('FIELD', D.FIELD), ('EVENTS', D.EVENTS), ('LIT', D.LIT), ('INHERIT', D.INHERIT), ('XF', D.XF), ('GXF', D.GXF), ('LYRBOX', D.LYRBOX), ('GREL', SK.GREL)):
        dst.clear(); dst.update(new[nm])
    D.SEEDS.clear(); D.SEEDS.update(SEEDS); D.ND_OFF.clear(); D.ND_OFF.update(ND); D.SPLIT['off'].clear(); D.SPLIT['off'].update(SO)
    D._FLT[:] = P['FLT']; D.LMOTE[:] = P['LMOTE']
    SK.PATCH[:] = P['PATCH']; SK.FR[:] = P['FR']
    SK.SPA = P['SPA']; SK.SPF0 = P['SPF0']; SK.SPP = P['SPP']; SK.RIS = P['RIS']; SK.COL_ST = P['COL_ST']; SK.GREM = P['GREM']; SK.SPCOL = P['SPCOL']
    B.U_POS[:] = [v * k for v in P['U_POS']]; B._P[:] = [1]
    S16.ROWS[:] = P['ROWS']; S18.TR.clear(); S18.TR.update(P['TR'])
    if not D._FLT: D._FLT.append((-1.0, -1.0))      # 閃光なし（空のままだと init が層を読み直す）
    print('LOG plan loaded', path, 'K', k, 'field7', len(D.FIELD.get(7, [])), 'rows', len(S16.ROWS), 'spa', len(SK.SPA['tb']), flush=True)

OUT = None
def init():
    S18._init(SRC, SP + '/none_c7')
def _w(N):
    f = N - 4741
    S18.B.frame(S18.D.tf(f)).convert('RGB').save(f'{OUT}/f_{f:04d}.png'); return N

if __name__ == '__main__':
    if sys.argv[1] == 'plan':
        dump_plan(sys.argv[2]); sys.exit()
    OUT, N0, N1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    plan = os.environ.get('S2R_PLAN') or (ROOT + '/out/work/r1080/s2c7_plan/plan960.pkl' if K != 1.0 else None)
    if plan:
        if not os.path.exists(plan):
            env = dict(os.environ, S2R_W='960', S2R_H='540')
            subprocess.run([sys.executable, os.path.abspath(__file__), 'plan', plan], env=env, check=True)
        load_plan(plan)
    assert not os.path.exists(OUT), OUT
    os.makedirs(OUT)
    fs = [n for n in frames(os.environ['S2R_LIST'])] if os.environ.get('S2R_LIST') else list(range(N0, N1 + 1))
    print('LOG r1080 2S c7', W, H, 'K', K, 'frames', len(fs), 'plan', plan, flush=True)
    import multiprocessing as mp
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '4')), initializer=init) as pool:
        n = sum(1 for _ in pool.imap(_w, fs, chunksize=1))
    print('LOG frames', n, flush=True)
