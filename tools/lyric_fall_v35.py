"""[v35 11-25] 歌詞の字の落ち方を全曲で「回らずに真下へ、画の下まで」に置き換える 2D の道具（層の連番 → 新しい層の連番）。
作者 11-25「歌詞の落ち方、全編下に落ちるで、ただし二行目で消さなくていいよ下まで落として」。
元：tools/lyrics.py:100-105（exit 'fall'：横 ±0.3・奥 ±0.5・回転 ±1.5 rad の転がり、落ちる間もふわふわのノイズ、f0+40 で隠す）。
やり方（tools/lyric_fall_a2cmp.py・tools/sabi2_v18_2d.py と同じ考え、どの層にも当てられるよう一般化）：
  1. 行ごと：歌い出し＋steady_dt 秒のコマ（全部の字が着いて、まだどれも落ちていない）で、前後 2 コマでも同じ所にある画素（＝浮いている字）を拾う。
     段は y のすき間で分け、段の中は lyrics.layout の字の中心（段の幅で縮尺を合わせる）に近い列で字に分ける。
  2. 字ごと：形（α）を毎コマ当てて浮いている間のずれを追い、下へずれ始めた（または形が崩れた）コマから、元の重さの付いた落ち方で落ち始め f0 を逆算。
  3. 落ち始めの前のコマ（fs）までは元の層のまま（浮遊は残す）。fs の字の形を写し、f0 から真下へだけ、元と同じ速さ
     （6 単位を 29 コマ、QUAD の加速＝d = A·((f−f0)/N)²、A = 6·pxu）で落とし、画の下の縁から出きるまで描く（消さない・行を横切ってよい）。
  4. 元の転がる字は、落ちた字の柱（字の幅＋転がりの余白、字の上の縁から下）で消す。ただし、まだ浮いている字（追ったずれの位置）と、
     入ってくる途中の行の箱は消さない。
usage: python3 tools/lyric_fall_v35.py <cfg.json>
cfg: src（元の text 層の dir）、dst（新しい dir、無いこと）、t0（f_0001 の曲の秒）、lines（行 id の並び）、
     pxu（層の 1 単位の px。既定：幅/(2·7.6·18/32)）、size（字の大きさの単位、既定 0.62）、
     f_range [a, b]（描き直すコマ。外は元へのリンク）、steady_dt（既定 0.2 秒）、steady {行id: コマ}、box {行id: [x0,y0,x1,y1]}（字を拾う範囲）、
     skip_units {行id: [字の番号…]}（その字は扱わない＝元のまま。例 叩きつけで消える字）、fall_n（既定 29）、fall_units（既定 6.0）、
     fname（既定 'f_{:04d}.png'）、keep_boxes [[fa, fb, x0, y0, x1, y1], …]（このコマの間この箱は消さない）、nproc
出力：dst/f_####.png（全コマ）、dst/_plan.json（字ごとの f0・fs・箱）"""
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from numpy.lib.stride_tricks import sliding_window_view as swv
ROOT = os.environ['LM_ROOT']
KANJI_K = 1.35
def is_kanji(ch): return '一' <= ch <= '鿿' or ch in '々〆'
def shift2(m, dy, dx):
    """ずらし（端で回り込まない）"""
    dy, dx = int(dy), int(dx); o = np.zeros_like(m); H, W = m.shape[:2]
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    o[yd, xd] = m[ys, xs]; return o
def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

class Layer:
    def __init__(s, cfg):
        s.cfg = cfg; s.src = cfg['src']; s.t0 = float(cfg['t0']); s.fps = 24; s.fname = cfg.get('fname', 'f_{:04d}.png')
        a = s.alpha(s._first())
        s.H, s.W = a.shape; s.k = s.W / 480.0
        s.pxu = float(cfg.get('pxu') or s.W / (2 * 7.6 * 18 / 32)); s.size = float(cfg.get('size', 0.62))
        s.N = float(cfg.get('fall_n', 29.0)); s.A = float(cfg.get('fall_units', 6.0)) * s.pxu
        s._c = {}
    def _first(s):
        a, b = s.cfg['f_range']; return a
    def path(s, f): return os.path.join(s.src, s.fname.format(f))
    def rgba(s, f):
        if f not in s._c:
            if len(s._c) > 80: s._c.clear()
            p = s.path(f)
            s._c[f] = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32) if os.path.exists(p) else None
        return s._c[f]
    def alpha(s, f):
        p = s.path(f)
        return np.asarray(Image.open(p).convert('RGBA'))[..., 3].astype(np.float32)
    def A_(s, f):
        x = s.rgba(f); return None if x is None else x[..., 3]
    def fidx(s, t): return int(round((t - s.t0) * s.fps)) + 1
    def tsec(s, f): return s.t0 + (f - 1) / s.fps

def layout_rows(line, size):
    kana = size / KANJI_K; sp = kana * 0.55
    rows, cur = [], []
    for i, u in enumerate(line['units']):
        if u['text'] == '/': rows.append(cur); cur = []
        else: cur.append((i, u))
    rows.append(cur); out = []
    for row in rows:
        adv = lambda u: (size if is_kanji(u['text']) else kana) * 1.04 if u['start'] else (sp if u['text'] == ' ' else 0)
        wd = sum(adv(u) for _, u in row); x = -wd / 2; cen = []
        for i, u in row:
            a = adv(u)
            if u['start']: cen.append((i, u, x + a / 2, size if is_kanji(u['text']) else kana))
            x += a
        out.append((wd, cen))
    return out

def segment(L, line, cfg):
    lid = line['id']; first = min(u['start'] for u in line['units'] if u.get('start'))
    u0 = min((u for u in line['units'] if u.get('start')), key=lambda u: u['start'])
    def stable(f):
        a = L.A_(f)
        if a is None: return None, None
        m = a > 20
        for d in (-2, 2):
            b = L.A_(f + d)
            if b is not None: m &= ndi.binary_dilation(b > 20, iterations=max(1, round(1.5 * L.k)))
        if lid in cfg.get('box', {}):
            x0, y0, x1, y1 = cfg['box'][lid]; bm = np.zeros_like(m); bm[max(0, y0):y1, max(0, x0):x1] = True; m &= bm
        return a, m
    fs = cfg.get('steady', {}).get(lid)
    if not fs:      # 全部の字が着いて止まっているコマ：止まっている画素がいちばん多いコマ（行の頭の 0.3 秒前〜最初の字が落ちうるまで）。97% 以上なら早い方
        cand = []
        for f in range(L.fidx(first - 0.3), L.fidx(u0['end'] + 0.55) + 1):
            a, m = stable(f)
            if m is not None: cand.append((int(m.sum()), f))
        mx = max(c for c, _ in cand); fs = min(f for c, f in cand if c >= 0.97 * mx)
    a, m = stable(fs)
    lab, n = ndi.label(ndi.binary_dilation(m, iterations=max(1, round(1 * L.k))))
    sl = ndi.find_objects(lab)
    comps = [(i + 1, (s_[0].start + s_[0].stop) / 2) for i, s_ in enumerate(sl) if (lab[s_] == i + 1).sum() >= 12 * L.k * L.k]
    rows = layout_rows(line, L.size); R = len(rows)
    if not comps: raise RuntimeError(f'{lid}: no stable glyphs at f{fs}')
    ys = sorted(c[1] for c in comps)
    gaps = sorted(((ys[i + 1] - ys[i], i) for i in range(len(ys) - 1)), reverse=True)[:R - 1]
    ycuts = sorted((ys[i] + ys[i + 1]) / 2 for _, i in gaps)
    keep = np.isin(lab, [c[0] for c in comps]) & m
    yy_ = np.arange(L.H)[:, None]; xx_ = np.arange(L.W)[None, :]
    G = []; skip = set(cfg.get('skip_units', {}).get(lid, []))
    for r, (wd, cen) in enumerate(rows):
        rm = np.ones((L.H, L.W), bool)
        if r > 0: rm &= yy_ > ycuts[r - 1]
        if r < R - 1: rm &= yy_ <= ycuts[r]
        mrow = rm & keep
        if not mrow.any(): print('WARN', lid, 'row', r, 'empty', flush=True); continue
        xs = np.nonzero(mrow.any(0))[0]; x0r, x1r = xs.min(), xs.max()
        # 段の幅（字面）→ 縮尺。字面の幅 ≒ 送りの和 − 両端の字の余白（字の大きさの 0.04＋かなの横の余り）
        ink_u = wd - 0.5 * (cen[0][3] * 0.12 + cen[-1][3] * 0.12)
        sc = (x1r - x0r) / max(ink_u, 1e-3); cx = (x0r + x1r) / 2
        pc = [(i, u, cx + xc * sc, sz) for i, u, xc, sz in cen]
        prof = (a * mrow).sum(0); occ = prof > 0
        # 列の切れ目：字の数ぶんの切り方を、(a) 字面の幅が組み方の幅に近い (b) 切る所が薄い（すき間なら 0）の和が小さくなるように選ぶ（DP）
        exw = [sz * (0.94 if is_kanji(u['text']) else 0.80) * L.pxu * float(cfg.get('glyph_scale', 1.0)) for _, u, _, sz in pc]
        cands = [x for x in range(x0r + 1, x1r) if (not occ[x]) or (prof[x] <= prof[x - 1] and prof[x] <= prof[x + 1])]
        pm = float(prof.max()) + 1e-6
        def gw_(lo, hi):
            xs_ = np.nonzero(occ[lo:hi])[0]
            return 0.0 if not len(xs_) else float(xs_[-1] - xs_[0] + 1)
        P_ = [x0r] + cands + [x1r + 1]; n_ = len(pc); INF = 1e18
        best = {(0, 0): (0.0, None)}
        for j in range(n_):
            for (ji, ci), (cv, _) in list(best.items()):
                if ji != j: continue
                rng_ = range(ci + 1, len(P_)) if j < n_ - 1 else [len(P_) - 1]
                for cn in rng_:
                    w_ = gw_(P_[ci], P_[cn]); e = ((w_ - exw[j]) / exw[j]) ** 2
                    if e > 4: 
                        if w_ > exw[j]: break
                        continue
                    v = cv + e + (0.6 * prof[P_[cn]] / pm if cn < len(P_) - 1 else 0)
                    if (j + 1, cn) not in best or v < best[(j + 1, cn)][0]: best[(j + 1, cn)] = (v, (j, ci))
        key = (n_, len(P_) - 1)
        if os.environ.get("LF_DBG"): print("DBG row", r, "x", x0r, x1r, "sc %.1f" % sc, "exw", [round(e) for e in exw], "pred", [round(p_[2]) for p_ in pc], "cands", cands, "prof", [int(prof[c]) for c in cands])
        if key in best:
            cuts = []; k_ = key
            while best[k_][1] is not None: cuts.append(P_[k_[1]]); k_ = best[k_][1]
            cuts = sorted(cuts)[:-1]
            bnd = [x0r - 3] + [c - 0.5 for c in cuts] + [x1r + 3]
        else:
            print('WARN', lid, 'row', r, 'dp failed', flush=True)
            bnd = [x0r - 3] + [(pc[j][2] + pc[j + 1][2]) / 2 for j in range(n_ - 1)] + [x1r + 3]
        # 字の分け方：つながった画素のかたまりごとに、いちばん近い字の中心へ（字の幅より広いかたまり＝となりと触れている所だけ列で切る）
        own = np.full((L.H, L.W), -1, np.int32)
        clab, cn = ndi.label(mrow & (a > 4))
        for ci, csl in enumerate(ndi.find_objects(clab), 1):
            cm = clab[csl] == ci; cys, cxs = np.nonzero(cm); cxs = cxs + csl[1].start; cys = cys + csl[0].start
            wgt = a[cys, cxs]; mx = float((cxs * wgt).sum() / max(wgt.sum(), 1e-6))
            j = int(np.searchsorted(np.array(bnd[1:-1]), mx, side='left')); gw = pc[j][3] * sc
            if cxs.max() - cxs.min() > 1.25 * gw:
                jj = np.searchsorted(np.array(bnd[1:-1]), cxs, side='left'); own[cys, cxs] = jj
            else: own[cys, cxs] = j
        if cfg.get('assign', 'lit') == 'lit':
            o2 = assign_lit(L, pc, mrow, a, sc, cfg, fs, own)
            if o2 is not None: own = o2
            elif os.environ.get('LF_DBG'): print('DBG lit-assign failed', lid, r)
        for j, (i, u, ux, sz) in enumerate(pc):
            gm = own == j
            if not gm.any() or i in skip: continue
            gm = ndi.binary_dilation(gm, iterations=1) & ~((own >= 0) & (own != j))
            yy, xx = np.nonzero(gm)
            G.append(dict(lid=lid, k=i, ch=u['text'], end=u['end'], row=r, steady=fs, mask=gm,
                          box=[int(yy.min()), int(yy.max()), int(xx.min()), int(xx.max())], gpx=sz * sc))
    return G

def chroma(L, f):
    x = L.rgba(f)
    if x is None: return None
    return (x[..., :3].max(-1) - x[..., :3].min(-1)) * x[..., 3] / 255

def assign_lit(L, pc, mrow, a, sc, cfg, steady, own0):
    """字の分け方（重なった字にも効く）：字は歌われる頭で 2 コマで点く（色が付く）。点いた所＝色の差（頭+2 コマ − 頭−1 コマ）の形を、
    steady のコマの α に小さくずらして合わせ、その字の画素とする。どれにもかからない画素はいちばん近い字へ"""
    P = []; idx = np.nonzero(mrow)
    for j, (i, u, ux, sz) in enumerate(pc):
        fa = L.fidx(u['start'])
        c1, c0 = chroma(L, fa + 2), chroma(L, fa - 1)
        if c1 is None or c0 is None: return None
        M = (c1 - c0) > float(cfg.get('lit_thr', 35))
        M = ndi.binary_opening(M, iterations=1) if M.sum() > 60 else M
        gw = sz * L.pxu; yy_, xx_ = np.nonzero(M)
        if len(yy_):
            near = np.abs(xx_ - ux) < 1.2 * gw
            M2 = np.zeros_like(M); M2[yy_[near], xx_[near]] = True; M = M2
        if M.sum() < 0.12 * gw * gw:
            if os.environ.get('LF_DBG'): print('DBG lit none', u['text'], int(M.sum()), round(0.12 * gw * gw))
            P.append(ndi.binary_erosion(own0 == j, iterations=1) & mrow); continue      # 点くのが見えない字（入る前に歌い出す字など）は列で分けた形
        best = None
        for dy in range(-7 - (round(45 * L.k) if fa + 2 < steady else 0), 8 + (round(45 * L.k) if fa + 2 < steady else 0)):
            for dx in range(-7, 8):
                sh = shift2(M, dy, dx); v = float((a * sh * mrow).sum())
                if best is None or v > best[0]: best = (v, dy, dx)
        P.append(ndi.binary_dilation(shift2(M, best[1], best[2]), iterations=1) & mrow)
    n = len(P); cov = np.array([p_[idx] for p_ in P])                 # (n, npx)
    dist = np.array([ndi.distance_transform_edt(~p_)[idx] for p_ in P])
    cnt = cov.sum(0)
    own_ = np.where(cnt >= 1, np.argmin(np.where(cov, dist, 1e9) + 0, 0), np.argmin(dist, 0))
    # 2 つ以上にかかる所：その字の芯（侵食した形）までの距離で決める
    multi = cnt >= 2
    if multi.any():
        core = np.array([ndi.distance_transform_edt(~ndi.binary_erosion(p_, iterations=1))[idx] for p_ in P])
        own_[multi] = np.argmin(np.where(cov[:, multi], core[:, multi], 1e9), 0)
    out = np.full(mrow.shape, -1, np.int32); out[idx] = own_
    return out

def match(L, G, f, dyr, P):
    y0, y1, x0, x1 = G['box']
    tpl = G['tpl']; h, w = tpl.shape
    a = L.A_(f)
    if a is None: return (-2, 0, 0)
    ya, yb = y0 + dyr[0], y1 + 1 + dyr[1]; xa, xb = x0 - P, x1 + 1 + P
    pad = np.zeros((yb - ya, xb - xa), np.float32)
    sy0, sy1, sx0, sx1 = max(0, ya), min(L.H, yb), max(0, xa), min(L.W, xb)
    if sy0 < sy1 and sx0 < sx1: pad[sy0 - ya:sy1 - ya, sx0 - xa:sx1 - xa] = a[sy0:sy1, sx0:sx1]
    win = swv(pad, (h, w))                       # (ndy, ndx, h, w)
    tn = tpl - tpl.mean(); tnn = np.sqrt((tn * tn).sum()) + 1e-6
    wm = win.mean(axis=(2, 3), keepdims=True); wn = win - wm
    num = np.einsum('ijkl,kl->ij', wn, tn); den = tnn * (np.sqrt((wn * wn).sum(axis=(2, 3))) + 1e-6)
    c = num / den; iy, ix = np.unravel_index(np.argmax(c), c.shape)
    return (float(c[iy, ix]), int(ix) - P, int(iy) + dyr[0])

def plan(L, G, cfg):
    fs0 = G['steady']; y0, y1, x0, x1 = G['box']
    G['tpl'] = (L.A_(fs0) * G['mask'])[y0:y1 + 1, x0:x1 + 1]
    fe = L.fidx(G['tlow']); off = {}; P = max(4, round(6 * L.k)); dmax = round(40 * L.k)
    flim = L.fidx(G['end'] + float(cfg.get('max_wait', 6.0)))
    for f in range(fs0, flim):
        if L.A_(f) is None: break
        c, dx, dy = match(L, G, f, (-round(6 * L.k), round(6 * L.k)) if f < fe else (-round(6 * L.k), dmax), P)
        if f >= fe:
            rec = [off[k][1] for k in range(f - 6, f) if k in off]
            base = float(np.mean(rec)) if rec else 0.0
            if c < 0.55 or dy - base >= 4 * L.k:
                d = max(0.0, dy - base) if c >= 0.55 else 3.0 * L.k
                G['f0'] = f - L.N * math.sqrt(max(d, 0.5) / L.A); G['how'] = 'measured c=%.2f d=%.1f' % (c, d); break
        off[f] = (dx, dy)
    if 'f0' not in G:      # 落ち始めが見つからない（層の終わりまで浮いている・別の消え方）：この字は扱わない（元のまま）
        G['skip'] = True; G['f0'] = 1e9; G['how'] = 'not-found (kept original)'; G['off'] = off; G['fs'] = 10 ** 9; G['pm'] = G['mask']; G['pbox'] = G['box']
        return G
    G['off'] = off; G['fs'] = int(math.floor(G['f0']))
    while G['fs'] not in off and G['fs'] > fs0: G['fs'] -= 1
    if G['fs'] not in off: off[G['fs']] = (0, 0)
    dx, dy = off[G['fs']]
    pm = shift2(G['mask'], dy, dx); G['pm'] = pm
    yy, xx = np.nonzero(pm); G['pbox'] = [int(yy.min()), int(yy.max()), int(xx.min()), int(xx.max())]
    return G

def sprites(L, Gs):
    """写し取り：fs のコマで、ほかの字（まだその場にいる字）の芯にかかる画素は除く（となりの字の欠片を連れて落ちない）"""
    for G in Gs:
        f = G['fs']; oth = np.zeros((L.H, L.W), bool)
        for H_ in Gs:
            if H_ is G or not (H_['steady'] <= f <= H_['fs']) or f not in H_['off']: continue
            dx, dy = H_['off'][f]; oth |= shift2(ndi.binary_erosion(H_['mask'], iterations=1), dy, dx)
        own = ndi.binary_dilation(G['pm'], iterations=1) & ~oth
        G['spr'] = L.rgba(f) * own[..., None]

def build(cfg):
    L = Layer(cfg)
    lines = {l['id']: l for l in json.load(open(os.path.join(ROOT, cfg.get('lines_json', 'build/lines.json'))))}
    Gs = []
    for lid in cfg['lines']:
        gs = segment(L, lines[lid], cfg)
        i = cfg['lines'].index(lid); nxt = lines[cfg['lines'][i + 1]] if i + 1 < len(cfg['lines']) else None
        le = max(u['end'] for u in lines[lid]['units'] if u.get('start'))
        nx = min(u['start'] for u in nxt['units'] if u.get('start')) - 0.4 if nxt else 1e9
        for G in gs:
            # 落ち始めの下限（lyrics.place_line：min(字の終わり+0.6, t_exit)、t_exit ≒ min(行の終わり+0.05, 次の行の頭−0.4)）。cfg t_exit {行id: 秒} で上書き
            G['tlow'] = (cfg['t_exit'][lid] if lid in cfg.get('t_exit', {}) else min(G['end'] + 0.6, le + 0.05, nx)) - 0.08
            plan(L, G, cfg)
            if G.get('skip'): print('WARN', lid, G['ch'], 'fall not found, kept original', flush=True)
            print('LOG', lid, G['row'], G['ch'], 'f0 %.1f (%.2fs)' % (G['f0'], L.tsec(G['f0'])), G['how'], flush=True)
        Gs += [G for G in gs if not G.get('skip')]
    for bi, B in enumerate(cfg.get('blobs', [])):      # 行の頭が層に無い（カットの頭に前の行の残りだけある）とき：浮いている字のかたまりを 1 字ずつ
        f = B['f']; a = L.A_(f); m = a > 20
        for d in (-2, 2):
            b = L.A_(f + d)
            if b is not None: m &= ndi.binary_dilation(b > 20, iterations=max(1, round(1.5 * L.k)))
        x0, y0, x1, y1 = B['box']; bm = np.zeros_like(m); bm[max(0, y0):y1, max(0, x0):x1] = True; m &= bm
        lab, n = ndi.label(ndi.binary_dilation(m, iterations=max(2, round(2 * L.k))))
        for ci, csl in enumerate(ndi.find_objects(lab), 1):
            gm = (lab == ci) & (a > 4)
            if gm.sum() < 20 * L.k * L.k: continue
            gm = ndi.binary_dilation(gm, iterations=1); yy, xx = np.nonzero(gm)
            G = dict(lid=B.get('id', f'blob{bi}'), k=ci, ch='?', end=B['tlow'], row=0, steady=f, mask=gm,
                     box=[int(yy.min()), int(yy.max()), int(xx.min()), int(xx.max())], gpx=yy.max() - yy.min(), tlow=B['tlow'])
            plan(L, G, cfg); Gs.append(G)
            print('LOG blob', G['lid'], G['box'], 'f0 %.1f (%.2fs)' % (G['f0'], L.tsec(G['f0'])), G['how'], flush=True)
    sprites(L, Gs)
    # 入ってくる途中の行の箱（行の頭の 1.6 秒前から steady まで）：消さない
    arr = []
    for lid in cfg['lines']:
        g = [G for G in Gs if G['lid'] == lid]
        if not g: continue
        first = min(u['start'] for u in lines[lid]['units'] if u.get('start'))
        rh = max(G['box'][1] - G['box'][0] for G in g)
        arr.append((L.fidx(first - 1.6), g[0]['steady'], min(G['box'][0] for G in g) - int(1.8 * rh), max(G['box'][1] for G in g) + int(0.4 * rh),
                    min(G['box'][2] for G in g) - int(0.5 * rh), max(G['box'][3] for G in g) + int(0.5 * rh)))
    return L, Gs, arr

def drop(L, G, f): return L.A * (max(0.0, f - G['f0']) / L.N) ** 2

def frame(L, Gs, arr, cfg, f):
    o = L.rgba(f)
    if o is None: return None
    out = o.copy(); H, W = L.H, L.W
    E = np.zeros((H, W), bool); K = np.zeros((H, W), bool)
    for G in Gs:
        if G['fs'] < f <= G['f0'] + 48:
            y0, y1, x0, x1 = G['pbox']; gh = max(y1 - y0, x1 - x0)
            m = int(0.55 * gh + 0.35 * L.pxu)
            E[max(0, y0 - m):, max(0, x0 - m):min(W, x1 + m + 1)] = True
        elif G['steady'] <= f <= G['fs'] and f in G['off']:
            dx, dy = G['off'][f]; K |= ndi.binary_dilation(shift2(G['mask'], dy, dx), iterations=2)
    for fa, fb, y0, y1, x0, x1 in arr:
        if fa <= f < fb: K[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    for fa, fb, x0, y0, x1, y1 in cfg.get('keep_boxes', []):
        if fa <= f <= fb: K[max(0, y0):y1, max(0, x0):x1] = True
    out[E & ~K] = 0
    for G in Gs:
        if f <= G['fs']: continue
        d = drop(L, G, f)
        if G['pbox'][0] + d >= H: continue
        di = int(math.floor(d)); fr = d - di; spr = G['spr']; sh = np.zeros_like(spr)
        for oo, w in ((di, 1 - fr), (di + 1, fr)):
            if oo < H: sh[oo:] += spr[:H - oo] * w
        sa = sh[..., 3:4] / 255; oa = out[..., 3:4] / 255; na = sa + oa * (1 - sa)
        rgb = (sh[..., :3] * sa + out[..., :3] * oa * (1 - sa)) / np.maximum(na, 1e-6)
        out = np.concatenate([rgb, na * 255], 2)
    return np.clip(out, 0, 255).astype(np.uint8)

_S = {}
def _init(cfgp):
    cfg = json.load(open(cfgp)); L, Gs, arr = build_cached(cfg); _S.update(cfg=cfg, L=L, Gs=Gs, arr=arr)
def build_cached(cfg):
    import pickle
    pk = os.path.join(cfg['dst'], '_plan.pkl')
    if os.path.exists(pk): return pickle.load(open(pk, 'rb'))
    r = build(cfg); r[0]._c = {}
    for G in r[1]: G.pop('tpl', None)
    pickle.dump(r, open(pk, 'wb')); return r
def _work(f):
    cfg, L, Gs, arr = _S['cfg'], _S['L'], _S['Gs'], _S['arr']
    o = frame(L, Gs, arr, cfg, f)
    if o is not None: Image.fromarray(o, 'RGBA').save(os.path.join(cfg['dst'], L.fname.format(f)))
    return f

if __name__ == '__main__':
    cfgp = sys.argv[1]; cfg = json.load(open(cfgp)); os.chdir(ROOT)
    assert not os.path.exists(cfg['dst']) or os.environ.get('LF_RESUME'), cfg['dst']
    os.makedirs(cfg['dst'], exist_ok=True)
    L, Gs, arr = build_cached(cfg)
    json.dump([dict(lid=G['lid'], k=G['k'], ch=G['ch'], row=G['row'], steady=G['steady'], f0=G['f0'], fs=G['fs'], how=G['how'], box=G['pbox'],
                    t0=L.tsec(G['f0'])) for G in Gs] + [dict(A=L.A, N=L.N, pxu=L.pxu, W=L.W, H=L.H)], open(os.path.join(cfg['dst'], '_plan.json'), 'w'), ensure_ascii=False, indent=0)
    a, b = cfg['f_range']
    from multiprocessing import Pool
    with Pool(int(cfg.get('nproc', 6)), initializer=_init, initargs=(cfgp,)) as pool:
        n = sum(1 for _ in pool.imap_unordered(_work, range(a, b + 1), chunksize=4))
    # 範囲の外は元へのリンク（層を丸ごと置き換えられるように）
    for fn in os.listdir(cfg['src']):
        if fn.endswith('.png') and not os.path.exists(os.path.join(cfg['dst'], fn)):
            os.symlink(os.path.realpath(os.path.join(cfg['src'], fn)), os.path.join(cfg['dst'], fn))
    print('LOG frames', n, 'glyphs', len(Gs), flush=True)
