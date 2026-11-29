"""[r1080 11-26] 歌詞の「真下へ・下まで」の落とし直し（tools/lyric_fall_v57.py／lyric_fall_v35.py）を、480 で決めた計画のまま大きい層へ当てる。
480 で測った字ごとの計画（_plan.pkl：字の形・落ち始め f0・写すコマ fs・浮いている間のずれ・消す柱）はそのまま使い、
  - 消す柱 E と守る所 K は 480 で元と同じ式で作ってから、画素の倍率（1920/480＝4）で拡大する
  - 落ちる字の形は、大きい層の fs のコマから、480 で決めた字の持ち分（own）を拡大した型で写す
  - 落ちる量は 480 の量×倍率（同じ 6 単位を 29 コマの重さの付いた落ち方）
なので、1080 で字の切り分けを測り直さない（測り直すと字の分け方・落ち始めが 480 と変わりうる）。480 の通しと同じ字が同じコマで落ちる。
usage: uv run --with pillow --with numpy --with scipy python3 tools/lyric_fall_up.py <cfg.json（480 で使った物）> <480 の dst（_plan.pkl のある所）> <大きい層の src> <新しい dst（無いこと）> [v57|v35] [nproc]
  範囲（cfg の f_range）の外のコマは src へのリンク（元の道具と同じ）。
  [v61c] patch_from・spr_clear・under にも対応（11-26。patch_from の位置と傾きは 480 の層で探し直し、同じ変換で大きい層から写す）。"""
import json, math, os, sys, pickle, importlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
ROOT = os.environ['LM_ROOT']
sys.path.insert(0, os.path.join(ROOT, 'tools'))

def load_plan(pk, mod):
    class U(pickle.Unpickler):
        def find_class(s, m, n):
            if m == '__main__': return getattr(mod, n)
            return super().find_class(m, n)
    return U(open(pk, 'rb')).load()

_S = {}
def up(m, k): return np.kron(m, np.ones((k, k), bool)) if m.dtype == bool else np.kron(m, np.ones((k, k)))

def _init(cfgp, plan_dir, src, dst, ver):
    mod = importlib.import_module('lyric_fall_v57' if ver == 'v57' else 'lyric_fall_v35')
    cfg = json.load(open(cfgp)); L, Gs, arr = load_plan(os.path.join(plan_dir, '_plan.pkl'), mod)
    assert not cfg.get('keep_big'), 'keep_big は 480 の画が要るので未対応'
    f0 = os.path.join(src, L.fname.format(cfg['f_range'][0]))
    W1, H1 = Image.open(f0).size; k = W1 // L.W
    assert W1 == L.W * k and H1 == L.H * k, (W1, H1, L.W, L.H)
    spr = {}
    for i, G in enumerate(Gs):      # 写し取りの型（tools/lyric_fall_v57.py sprites と同じ式を 480 で）→ 拡大して大きい層の fs のコマから写す
        if G.get('track') or G['fs'] >= 10 ** 8: continue
        f = G['fs']; oth = np.zeros((L.H, L.W), bool)
        for H_ in Gs:
            if H_ is G or not (H_['steady'] <= f <= H_['fs']) or f not in H_['off']: continue
            dx, dy = H_['off'][f]; oth |= mod.shift2(ndi.binary_erosion(H_['mask'], iterations=1), dy, dx)
        own = up(ndi.binary_dilation(G['pm'], iterations=1) & ~oth, k)
        if not own.any(): continue
        p = os.path.join(src, L.fname.format(f))
        if not os.path.exists(p): print('WARN no fs frame', p, flush=True); continue
        im = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)
        yy, xx = np.nonzero(own); y0, y1, x0, x1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
        spr[i] = (y0, x0, im[y0:y1, x0:x1] * own[y0:y1, x0:x1, None])
        for rl, kt, fm, bx0, by0, bx1, by1 in cfg.get('patch_from', []):      # [v61c] tools/lyric_fall_v57.py patch_sprite を倍率で
            if rl == G['lid'] and kt == G['k']: spr[i] = patch_up(mod, L, G, fm, (bx0, by0, bx1, by1), k, src, spr[i])
        for rl, kt, bx0, by0, bx1, by1 in cfg.get('spr_clear', []):            # [v61c] 写し取りの箱（steady の座標）を空にする
            if rl == G['lid'] and kt == G['k']:
                dx, dy = G['off'][G['fs']]; sy0, sx0, a_ = spr[i]; a_ = a_.copy()
                ya, yb, xa, xb = max(0, by0 + dy) * k - sy0, max(0, by1 + dy) * k - sy0, max(0, bx0 + dx) * k - sx0, max(0, bx1 + dx) * k - sx0
                a_[max(0, ya):max(0, yb), max(0, xa):max(0, xb)] = 0; spr[i] = (sy0, sx0, a_)
    _S.update(cfg=cfg, L=L, Gs=Gs, arr=arr, k=k, src=src, dst=dst, spr=spr, ver=ver, W=W1, H=H1)

def patch_up(mod, L, G, fm, bx, k, src, sp):
    """[v61c] patch_from：字の形のうち重なって fs で取れない所（箱 bx、steady の座標、480）を、字が離れたコマ fm の画素で埋める。
    位置と傾き（th, mdx, mdy）は tools/lyric_fall_v57.py patch_sprite と同じ相関で 480 の層から探し、同じ変換で大きい層の fm のコマから写す"""
    y0, y1, x0, x1 = G['box']; As = L.A_(G['steady']); Am = L.A_(fm)
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    use = ~((xx >= bx[0]) & (xx < bx[2]) & (yy >= bx[1]) & (yy < bx[3]))
    ty, tx = yy[use].astype(float), xx[use].astype(float); T = (As * G['mask'])[y0:y1 + 1, x0:x1 + 1][use]; Tn = T - T.mean()
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    def corr(th, dx, dy):
        c, s_ = math.cos(math.radians(th)), math.sin(math.radians(th))
        qy = cy + dy + s_ * (tx - cx) + c * (ty - cy); qx = cx + dx + c * (tx - cx) - s_ * (ty - cy)
        v = ndi.map_coordinates(Am, [qy, qx], order=1, cval=0.0); vn = v - v.mean()
        return float((vn * Tn).sum() / (math.sqrt((vn * vn).sum() * (Tn * Tn).sum()) + 1e-6))
    R = round(6 * L.k)
    best = max((corr(0, dx, dy), 0.0, dx, dy) for dy in range(-R, round(120 * L.k) + 1, 2) for dx in range(-round(40 * L.k), round(40 * L.k) + 1, 2))
    for _ in range(2):
        _, th0, dx0, dy0 = best
        best = max([best] + [(corr(th, dx, dy), th, dx, dy) for th in np.arange(th0 - 6, th0 + 6.01, 0.5) for dx in (dx0 - 1, dx0, dx0 + 1) for dy in (dy0 - 1, dy0, dy0 + 1)])
    c0, th, mdx, mdy = best; fdx, fdy = G['off'][G['fs']]
    # 大きい層の箱の画素 → 480 の座標 → fm の 480 の座標 → 大きい層の fm の座標
    ry, rx = np.mgrid[bx[1] * k:bx[3] * k, bx[0] * k:bx[2] * k].astype(float); ry = (ry + 0.5) / k - 0.5; rx = (rx + 0.5) / k - 0.5
    c, s_ = math.cos(math.radians(th)), math.sin(math.radians(th))
    qy = (cy + mdy + s_ * (rx - cx) + c * (ry - cy) + 0.5) * k - 0.5; qx = (cx + mdx + c * (rx - cx) - s_ * (ry - cy) + 0.5) * k - 0.5
    im = np.asarray(Image.open(os.path.join(src, L.fname.format(fm))).convert('RGBA')).astype(np.float32)
    al = ndi.map_coordinates(im[..., 3], [qy, qx], order=1, cval=0.0)
    rgb = [ndi.map_coordinates(im[..., i] * im[..., 3], [qy, qx], order=1, cval=0.0) / np.maximum(al, 1e-6) for i in range(3)]
    pat = np.stack(rgb + [al], -1)
    sy0, sx0, a_ = sp; oy, ox = (bx[1] + fdy) * k, (bx[0] + fdx) * k; h, w = pat.shape[:2]
    Y0, X0 = min(sy0, oy), min(sx0, ox); Y1, X1 = max(sy0 + a_.shape[0], oy + h), max(sx0 + a_.shape[1], ox + w)
    Y0, X0 = max(0, Y0), max(0, X0); Y1, X1 = min(L.H * k, Y1), min(L.W * k, X1)
    o = np.zeros((Y1 - Y0, X1 - X0, 4), np.float32); o[sy0 - Y0:sy0 - Y0 + a_.shape[0], sx0 - X0:sx0 - X0 + a_.shape[1]] = a_
    py0, px0 = max(0, Y0 - oy), max(0, X0 - ox); py1, px1 = min(h, Y1 - oy), min(w, X1 - ox)
    o[oy + py0 - Y0:oy + py1 - Y0, ox + px0 - X0:ox + px1 - X0] = pat[py0:py1, px0:px1]
    print('LOG patch_from', G['lid'], G['k'], G['ch'], 'fm', fm, 'c %.3f' % c0, 'th %.1f' % th, 'off', (mdx - fdx, mdy - fdy), int((al > 20).sum()), 'px', flush=True)
    return (Y0, X0, o)

def frame(f):
    cfg, L, Gs, arr, k = _S['cfg'], _S['L'], _S['Gs'], _S['arr'], _S['k']; H, W = _S['H'], _S['W']
    p = os.path.join(_S['src'], L.fname.format(f))
    if not os.path.exists(p): return None
    out = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32).copy()
    E = np.zeros((L.H, L.W), bool); K = np.zeros((L.H, L.W), bool)
    track = cfg.get('arr_mode') == 'track' and _S['ver'] == 'v57'
    for G in Gs:      # 480 で元と同じ式
        if G['fs'] < f <= G['f0'] + 48:
            y0, y1, x0, x1 = G['pbox']; gh = max(y1 - y0, x1 - x0); m = int(0.55 * gh + 0.35 * L.pxu)
            E[max(0, y0 - m):, max(0, x0 - m):min(L.W, x1 + m + 1)] = True
        elif (f <= G['fs'] and f in G['off'] and (G['steady'] <= f or track)) if _S['ver'] == 'v57' else (G['steady'] <= f <= G['fs'] and f in G['off']):
            dx, dy = G['off'][f]; K |= ndi.binary_dilation(_shift(G['mask'], dy, dx), iterations=2)
    for fa, fb, y0, y1, x0, x1 in ([] if track else arr):
        if fa <= f < fb: K[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    for fa, fb, x0, y0, x1, y1 in cfg.get('keep_boxes', []):
        if fa <= f <= fb: K[max(0, y0):y1, max(0, x0):x1] = True
    out[up(E & ~K, k)] = 0
    for i, G in enumerate(Gs):
        if f <= G['fs'] or i not in _S['spr']: continue
        d = L.A * (max(0.0, f - G['f0']) / L.N) ** 2 * k
        if G['pbox'][0] * k + d >= H: continue
        y0, x0, s = _S['spr'][i]; di = int(math.floor(d)); fr = d - di
        h, w = s.shape[:2]; ya = y0 + di; yb = min(H, ya + h + 1)
        if ya >= H: continue
        sh = np.zeros((yb - ya, w, 4), np.float32)
        for oo, wt in ((0, 1 - fr), (1, fr)):
            n = min(h, yb - ya - oo)
            if n > 0: sh[oo:oo + n] += s[:n] * wt
        reg = out[ya:yb, x0:x0 + w]
        sa = sh[..., 3:4] / 255; oa = reg[..., 3:4] / 255; na = sa + oa * (1 - sa)
        if '%s:%d' % (G['lid'], G['k']) in cfg.get('under', []): rgb = (reg[..., :3] * oa + sh[..., :3] * sa * (1 - oa)) / np.maximum(na, 1e-6)   # [v61c] 元の層の後ろを落ちる
        else: rgb = (sh[..., :3] * sa + reg[..., :3] * oa * (1 - sa)) / np.maximum(na, 1e-6)
        out[ya:yb, x0:x0 + w] = np.concatenate([rgb, na * 255], 2)
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(_S['dst'], L.fname.format(f)))
    return f

def _shift(m, dy, dx):
    dy, dx = int(dy), int(dx); o = np.zeros_like(m); H, W = m.shape[:2]
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    o[yd, xd] = m[ys, xs]; return o

if __name__ == '__main__':
    cfgp, plan_dir, src, dst = sys.argv[1:5]; ver = sys.argv[5] if len(sys.argv) > 5 else 'v57'; nproc = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    os.chdir(ROOT); assert not os.path.exists(dst), dst; os.makedirs(dst)
    cfg = json.load(open(cfgp)); a, b = cfg['f_range']
    from multiprocessing import Pool
    import time; t = time.time()
    with Pool(nproc, initializer=_init, initargs=(cfgp, plan_dir, src, dst, ver)) as pool:
        n = sum(1 for r in pool.imap_unordered(frame, range(a, b + 1), chunksize=4) if r)
    for fn in os.listdir(src):
        if fn.endswith('.png') and not os.path.exists(os.path.join(dst, fn)):
            os.symlink(os.path.realpath(os.path.join(src, fn)), os.path.join(dst, fn))
    print('LOG frames', n, 'sec %.1f' % (time.time() - t), flush=True)
