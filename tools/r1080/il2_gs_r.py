"""[r1080 11-26] 間奏2（通しの 5465〜5992）の 2D を解像度の倍率つきで描く入口。今の通し（v62j）の 間奏2 の素は
out/work/v52b/il2_dusk_seq（fx52_2s3s.py の IL2、tools/splice_v55.sh 以降そのまま）＝
  - 5465〜5480 head・5481〜5992 body：tools/gs_v39_gs_render2.py（il19d_S、星は小さな字 S）
  - そのうち 5635〜5985：tools/il2_her3_dusk_v52b.py（IL2_HER=dusk、見上げる後ろ頭を宵闇の色に）で描き直した物
この入口は両方を一度に描く（her3 は dusk の描き方で置き換え。後ろ頭の層の無いコマでは元と同じ画）。
仕組み：tools/r1080/il2_2d_v15_r.py・il2_v16_r.py（倍率 K＝W/480 つきの写し。il2_v16_r は gs の patch_il16 を始めから入れてある）を
  sys.modules の 'il2_2d_v15'・'il2_v16' として先に入れ、元の tools/il2_v17.py・il2_v18.py をそのまま読む。
  星の字の大きさ（S：4/6/8px＝480 幅）は stars_acc の sc（＝K）で伸びる（1920 なら 4 倍）。光輪 σ1.1·sc も同じ。
入力：見上げる後ろ頭の連番 IL2_BACK（既定 out/work/il2/b3c、480。1080 は out/work/il2/b3c_r1080。大きさが違えば伸ばして読む）。cams.json も同じ所から読む。
  2S の側（2S の最後の空・人物・崩れの粒、5465〜約 5650）は 960 の 2S の作業のまま描いて伸ばす（2S の 1080 化は掲示板 T10）。
5993〜6097（間奏の終わりの奔流 il2_end v5、6098〜は 3S）はここでは描かない（3S の頭とつながる所で作り直し中の区間に近いので外した）。
usage: [IL2R_LIST=n,n,…] IL2R_W=1920 IL2R_H=1080 IL2_BACK=… NPROC=6 uv run --with pillow --with numpy --with scipy python3 tools/r1080/il2_gs_r.py <OUT（無いこと）> <N0> <N1>  → OUT/F_<N>.png
       python3 tools/r1080/il2_gs_r.py cmp <dir A> <dir B> N0 N1 [step]   ← F_<N>.png どうしの画素の差"""
import os, sys, math
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)

if __name__ == '__main__' and sys.argv[1] == 'cmp':
    import numpy as np
    from PIL import Image
    A, B, n0, n1 = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); st = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    worst = (0, None); ms = []
    for n in range(n0, n1 + 1, st):
        a = np.asarray(Image.open(f'{A}/F_{n}.png').convert('RGB')).astype(int); b = np.asarray(Image.open(f'{B}/F_{n}.png').convert('RGB')).astype(int)
        d = np.abs(a - b); ms.append(d.mean())
        if d.max() > 0: print(n, 'max', d.max(), 'mean', round(float(d.mean()), 4), flush=True)
        if d.max() > worst[0]: worst = (int(d.max()), n)
    print('ALL frames', len(ms), 'mean', round(float(np.mean(ms)), 5), 'worst', worst); sys.exit()

sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
os.environ['V12D_OS'] = ROOT + '/out/work/sabi_conte/s2v10_on2b_c7top/conte'      # gs と同じく 2S の道具を読む前に（読み込み時に使う）
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import il2c_v16_common as C      # 星の字の差し替えは 2S・間奏の道具を読む前に（gs と同じ順。2S の側が読み込み時に C.stars_acc を取る）

# ---- 星を小さな字で（tools/gs_v39_gs_render2.py の stars_acc_glyph・halo_glyph と同じ。MODE=S）
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
POOL = list('してふくいこれ不ず今けでにえどよわつむざせもがかさ失たとみひうなをら先ゆ抗おは')
SIZES = {1: 4, 2: 6, 3: 8}
_MASK = {}; C._GIDS = None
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

import il2_2d_v15_r as IL; sys.modules['il2_2d_v15'] = IL
import il2_v16_r as V; sys.modules['il2_v16'] = V
import il2_v18 as V18
assert V18.V is V and V18.IL is IL

# ---- 見上げる後ろ頭を宵闇の色に（tools/il2_her3_dusk_v52b.py の IL2_HER=dusk と同じ）
TINT = np.array([0.66, 0.70, 0.84])
def her3_dusk(img, t, dk):
    W, H = IL.W, IL.H
    F = int(round(t * IL.FPS)); p = f'{IL.BACK3}/f_{F - 5635 + 1:04d}.png'
    if not os.path.exists(p): return img
    b = Image.open(p).convert('RGBA')
    if b.size != (W, H): b = b.resize((W, H), Image.BICUBIC)
    ar = np.asarray(b, float); al = ar[..., 3] / 255.0
    if al.max() < 0.01: return img
    sil = np.zeros((H, W, 4), float)
    sil[..., :3] = np.clip(ar[..., :3] * TINT[None, None] * 1.0 * dk, 0, 255)
    sil[..., 3] = al * 255
    img.alpha_composite(Image.fromarray(sil.astype(np.uint8)))
    return img
if os.environ.get('IL2_HER', 'dusk') == 'dusk': IL.her3 = her3_dusk

SRC2S = ROOT + '/out/work/sabi_conte/s2v10_on2b/conte'
_PART = []
def set_part(part):
    """head（5465〜5480）は 2S の作りを s2v10_on2b ＋ 2S v15 の色の直しで（gs の head と同じ）。body は il2_v16 の既定（s2v9c）"""
    if part == 'head':
        import sabi2_v19_2d as T19
        _o = V.S2._init; V.S2._init = lambda s_, o_: _o(SRC2S, o_)
        T19.tone_patch(V.S2.D, ROOT + '/tools/sabi2_v15_2d.py')
    _PART.append(part)
OUT = None
def _init(out):
    global OUT
    OUT = out; V18.init18()
def _w(N):
    V18.frame(N).convert('RGB').save(f'{OUT}/F_{N}.png'); return N

if __name__ == '__main__':
    out, N0, N1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    LIST = [int(x) for x in os.environ['IL2R_LIST'].split(',')] if os.environ.get('IL2R_LIST') else None      # 確かめ用：描くコマだけ
    assert not os.path.exists(out), out
    print('LOG r1080 il2', IL.W, IL.H, 'K', IL.K, 'back', IL.BACK3, flush=True)
    import multiprocessing as mp
    os.makedirs(out)
    # head と body は 2S の準備が違うので別の process の群れで（gs と同じく head は 5465〜5480）
    for part, a, b in (('head', N0, min(N1, 5480)), ('body', max(N0, 5481), N1)):
        if a > b: continue
        ctx = mp.get_context('fork')
        def run(part=part, a=a, b=b):
            set_part(part)
            with ctx.Pool(int(os.environ.get('NPROC', '6')), initializer=_init, initargs=(out,), maxtasksperchild=60) as pool:
                fs = [n for n in (LIST or range(a, b + 1)) if a <= n <= b]
                return sum(1 for _ in pool.imap(_w, fs, chunksize=2))
        p = ctx.Process(target=lambda: print('LOG frames', run(), part, flush=True)); p.start(); p.join()
        assert p.exitcode == 0, (part, p.exitcode)
