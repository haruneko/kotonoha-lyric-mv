"""[v57 11-26] tools/sabi1_v22_lyr.py の写し。lyric_fall_v57（入りを字ごとに追って守る arr_mode=track・grow）を使うだけ。
[1S v22 11-25] 1 番サビの歌詞の層（sabi_words、960×540）の落ちる字を「真下へ、画の下まで」に置き換える下ごしらえ。
作者 11-25「歌詞の落ち方、全編下に落ちるで、ただし二行目で消さなくていいよ下まで落として」。
tools/lyric_fall_v35.py を使う（元は触らない。字の分け方だけ、ここで直した版に差し替える：段の縮尺と位置を、分けた字の重心に合わせて 3 回直す
＝「那」の阝が「の」に付いていた）。
1S の歌詞は sabi_2d の帯（段の持ち主・置き場の枠・区間の切り替え）で切り出して置き場へずらすので、落ちる字は層の中では消し（erase だけの層）、
写し取った字（sprite）は tools/sabi1_v22_2d.py が、落ち始めに見えていた置き場のずらしのまま、帯・枠・区間に関係なく画の下まで描く。
出力：
  out/work/lyfall_v35/s1_main_text/   … FA_WORDS（fuwa2irm）の text 層から落ちる字を消した層（f_1321〜2056。ほかのコマはリンク）＋ _plan.pkl
  out/work/lyfall_v35/s1_main/{text,ghost}  … sabi_2d が読む形（text＝上、ghost＝元へのリンク）
  out/work/lyfall_v35/s1_rowsB/text/  … FA_ROWS_B（行だけの層、叩きつけの間に使う）から同じ字を消した層（同じ乱数で描いた層なので字の位置は main と同じ）
usage: uv run --with pillow --with numpy --with scipy python3 tools/sabi1_v22_lyr.py <cfg.json>   （cfg は lyric_fall_v35 の形、dst は s1_main_text）"""
import json, math, os, sys, pickle
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import lyric_fall_v57 as LF

def segment(L, line, cfg):
    """LF.segment と同じ。ただし段の中の字の中心（lyrics.layout × 縮尺＋位置）を、分けた字の重さの重心に最小二乗で合わせ直す（3 回）"""
    lid = line['id']; first = min(u['start'] for u in line['units'] if u.get('start'))
    u0 = min((u for u in line['units'] if u.get('start')), key=lambda u: u['start'])
    fs = cfg.get('steady', {}).get(lid) or L.fidx(first + min(float(cfg.get('steady_dt', 0.5)), u0['end'] - u0['start'] + 0.45))
    a = L.A_(fs); m = a > 20
    for d in (-2, 2):
        b = L.A_(fs + d)
        if b is not None: m &= ndi.binary_dilation(b > 20, iterations=max(1, round(1.5 * L.k)))
    if lid in cfg.get('box', {}):
        x0, y0, x1, y1 = cfg['box'][lid]; bm = np.zeros_like(m); bm[max(0, y0):y1, max(0, x0):x1] = True; m &= bm
    lab, n = ndi.label(ndi.binary_dilation(m, iterations=max(1, round(1 * L.k))))
    sl = ndi.find_objects(lab)
    comps = [(i + 1, (s_[0].start + s_[0].stop) / 2) for i, s_ in enumerate(sl) if (lab[s_] == i + 1).sum() >= 12 * L.k * L.k]
    rows = LF.layout_rows(line, L.size); R = len(rows)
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
        xs = np.nonzero(mrow.any(0))[0]; x0r, x1r = xs.min(), xs.max()
        prof = (a * mrow).sum(0); pmax = float(prof.max()) + 1e-6; gh = float(max(1, np.ptp(np.nonzero(mrow.any(1))[0])))
        clab, cn = ndi.label(mrow & (a > 4)); cobj = ndi.find_objects(clab)
        cinfo = []
        for ci, csl in enumerate(cobj, 1):
            cys, cxs = np.nonzero(clab[csl] == ci); cxs = cxs + csl[1].start; cys = cys + csl[0].start
            w_ = a[cys, cxs]; cinfo.append((cys, cxs, float((cxs * w_).sum() / max(w_.sum(), 1e-6))))
        # かなの送りの比 r（漢字の送りに対する）を探す：段の字面を両端に合わせ、境（予想の位置 ±0.3 字の中の濃さのいちばん薄い列）の濃さ＋予想からのずれの 2 乗が最小になる r
        best = None
        for r_ in np.linspace(0.55, 1.05, 21):
            adv = [(sz if LF.is_kanji(u['text']) else L.size * r_) for i, u, xc, sz in cen]
            xs_ = np.cumsum([0] + adv); wd_ = xs_[-1]
            sc = (x1r - x0r) / max(wd_ - 0.12 * (adv[0] + adv[-1]) / 2, 1e-3); x00 = x0r - 0.06 * adv[0] * sc
            pcx = [x00 + (xs_[j] + adv[j] / 2) * sc for j in range(len(adv))]
            bnd = [x0r - 3]; cost = 0.0
            for j in range(len(adv) - 1):
                b_ = x00 + xs_[j + 1] * sc; w5 = max(3, int(0.3 * gh)); lo, hi = max(0, int(b_) - w5), min(L.W, int(b_) + w5 + 1)
                c_ = lo + int(np.argmin(prof[lo:hi])); bnd.append(c_); cost += prof[c_] / pmax + 0.5 * ((c_ - b_) / gh) ** 2
            bnd.append(x1r + 3)
            if best is None or cost < best[0]: best = (cost, r_, bnd, pcx)
        _, r_, bnd, pcx = best
        pc = [(i, u, pcx[j], sz) for j, (i, u, xc, sz) in enumerate(cen)]
        own = np.full((L.H, L.W), -1, np.int32)
        for cys, cxs, mx in cinfo:
            j = int(np.searchsorted(np.array(bnd[1:-1]), mx, side='left'))
            if cxs.max() - cxs.min() > 1.25 * gh: own[cys, cxs] = np.searchsorted(np.array(bnd[1:-1]), cxs, side='left')
            else: own[cys, cxs] = j
        print('LOG seg', lid, r, 'r=%.2f' % r_, 'cost %.2f' % best[0], flush=True)
        for j, (i, u, ux, sz) in enumerate(pc):
            gm = own == j
            if not gm.any() or i in skip: continue
            gm = ndi.binary_dilation(gm, iterations=1) & ~((own >= 0) & (own != j))
            yy, xx = np.nonzero(gm)
            G.append(dict(lid=lid, k=i, ch=u['text'], end=u['end'], row=r, steady=fs, mask=gm,
                          box=[int(yy.min()), int(yy.max()), int(xx.min()), int(xx.max())], gpx=sz * sc))
    return G
# LF.segment = segment   # 11-25：lyric_fall_v35 の新しい分け方（点灯の色＋DP の列の切れ目）を使う。上の版は使わない

CFG = {}
def plan_piece(L, G, cfg):
    """かたまり用の落ち始め：形の合い方が崩れただけでは落ちたとしない（小さなかたまりは浮いて回るだけで合い方が下がる）。
    下へのずれ（4 px 以上、2 コマ続けて増える）か、4 コマ続けて形が見つからない時だけ"""
    fs0 = G['steady']; y0, y1, x0, x1 = G['box']
    G['tpl'] = (L.A_(fs0) * G['mask'])[y0:y1 + 1, x0:x1 + 1]
    fe = L.fidx(G['tlow']); off = {}; P = max(4, round(6 * L.k)); dmax = round(40 * L.k); lost = []; cand = None
    for f in range(fs0, L.fidx(G['end'] + 6.0)):
        if L.A_(f) is None: break
        c, dx, dy = LF.match(L, G, f, (-round(6 * L.k), round(6 * L.k)) if f < fe else (-round(6 * L.k), dmax), P)
        if f >= fe:
            rec = [off[k][1] for k in range(f - 6, f) if k in off]; base = float(np.mean(rec)) if rec else 0.0
            if c >= 0.45 and dy - base >= 4 * L.k:
                if cand is not None and dy > cand[1]:
                    d = cand[1] - cand[2]; G['f0'] = cand[0] - L.N * math.sqrt(max(d, 0.5) / L.A); return G['f0']
                cand = (f, dy, base); continue
            cand = None
            lost = lost + [f] if c < 0.25 else []
            if len(lost) >= 4: G['f0'] = lost[0] - L.N * math.sqrt(3.0 * L.k / L.A); return G['f0']
        off[f] = (dx, dy)
    G['f0'] = 1e9; return G['f0']

def resegment(L, Gs):
    """字の分け方の直し（時間で分ける）：段の中のつながった画素のかたまりを 1 つずつ追って落ち始めを測り、
    となり合って同じ時（±2 コマ）に落ちるかたまりを 1 字にまとめる（「那」の阝・「記」の己のように、列の境で分かれていた偏・旁が元の字に戻る）。
    となりの字と触れて 1 つになったかたまり（字の幅の 1.3 倍より広い）は、その中の濃さのいちばん薄い列で切る。
    小さなかたまり（点・濁点）はいちばん近い大きなかたまりに付ける。同じ時に落ちる 2 字が 1 つになっても、真下へ同じ速さで落ちるので画は同じ"""
    out = []
    keys = sorted(set((G['lid'], G['row']) for G in Gs), key=lambda k: [G['lid'] for G in Gs].index(k[0]))
    for lid, row in keys:
        gs = sorted([G for G in Gs if G['lid'] == lid and G['row'] == row], key=lambda G: G['box'][2])
        st = gs[0]['steady']; a = L.A_(st)
        core = np.zeros((L.H, L.W), bool); colid = np.full((L.H, L.W), -1, np.int32)
        for j, G in enumerate(gs): c_ = G['mask'] & (a > 20); core |= c_; colid[c_] = j
        hs = [G['box'][1] - G['box'][0] for G in gs]; gh = float(np.median(hs))
        lab, n = ndi.label(core)
        pieces = []
        for ci in range(1, n + 1):
            cm = lab == ci; yy, xx = np.nonzero(cm)
            if xx.max() - xx.min() > 1.3 * gh:      # 触れた字：濃さのいちばん薄い列で切る（列の境の近く）
                prof = (a * cm).sum(0); js = sorted(set(colid[cm]) - {-1}); cuts = []
                for j in js[:-1]:
                    bx = gs[j]['box'][3]; lo, hi = max(xx.min() + 3, bx - int(0.35 * gh)), min(xx.max() - 3, bx + int(0.35 * gh))
                    if lo < hi: cuts.append(lo + int(np.argmin(prof[lo:hi])))
                edges = [xx.min() - 1] + sorted(cuts) + [xx.max() + 1]
                for e0, e1 in zip(edges[:-1], edges[1:]):
                    sub = cm.copy(); sub[:, :e0 + 1] = False; sub[:, e1 + 1:] = False
                    if sub.any(): pieces.append(sub)
            else: pieces.append(cm)
        areas = [p_.sum() for p_ in pieces]; big_a = 0.12 * np.median(sorted(areas)[-len(gs):]) if areas else 0
        P = []
        for pm_ in pieces:
            js = colid[pm_]; js = js[js >= 0]; j = int(np.bincount(js).argmax()) if len(js) else 0
            nb = [gs[k] for k in range(max(0, j - 1), min(len(gs), j + 2))]
            yy, xx = np.nonzero(pm_)
            P.append(dict(m=pm_, j=j, area=int(pm_.sum()), tl=min(G_['tlow'] for G_ in nb), end=min(G_['end'] for G_ in nb), cx=float(xx.mean()), box=[yy.min(), yy.max(), xx.min(), xx.max()]))
        bigs = [p_ for p_ in P if p_['area'] >= big_a]
        for p_ in bigs:
            gm = ndi.binary_dilation(p_['m'], iterations=1); yy, xx = np.nonzero(gm)
            C = dict(lid=lid, k=-1, ch='c', end=p_['end'], row=row, steady=st, mask=gm, box=[int(yy.min()), int(yy.max()), int(xx.min()), int(xx.max())], tlow=p_['tl'])
            p_['f0'] = plan_piece(L, C, CFG)
        for p_ in P:
            if p_['area'] < big_a and bigs:
                q = min(bigs, key=lambda b: (max(0, b['box'][2] - p_['box'][3], p_['box'][2] - b['box'][3]) ** 2 + max(0, b['box'][0] - p_['box'][1], p_['box'][0] - b['box'][1]) ** 2)); p_['att'] = q
        # 時間でまとめる：x の順に、となり（すき間 0.35 字以内）で落ち始めが ±2 コマなら同じ字
        bigs.sort(key=lambda p_: p_['box'][2]); groups = []
        for p_ in bigs:
            g = next((g for g in groups if abs(np.median([q['f0'] for q in g]) - p_['f0']) <= 2.0 and min(abs(p_['box'][2] - q['box'][3]) for q in g) < 0.35 * gh + 0.25 * gh * 0 and
                      any(p_['box'][2] - q['box'][3] < 0.35 * gh for q in g)), None)
            if g is None: groups.append([p_])
            else: g.append(p_)
        cores = []
        for g in groups:
            m_ = np.zeros((L.H, L.W), bool)
            for q in g: m_ |= q['m']
            for p_ in P:
                if p_.get('att') is not None and any(p_['att'] is q for q in g): m_ |= p_['m']
            cores.append((g, m_))
        for gi, (g, m_) in enumerate(cores):
            others = np.zeros((L.H, L.W), bool)
            for gj, (_, m2) in enumerate(cores):
                if gj != gi: others |= m2
            gm = ndi.binary_dilation(m_, iterations=1) & ~others & (a > 2) | m_
            js = [q['j'] for q in g]; j = max(set(js), key=js.count); G0 = gs[j]
            yy, xx = np.nonzero(gm)
            G = dict(lid=lid, k=G0['k'], ch=''.join(sorted(set(gs[q['j']]['ch'] for q in g), key=lambda c: [x['ch'] for x in gs].index(c))), end=min(q['end'] for q in g),
                     row=row, steady=st, mask=gm, box=[int(yy.min()), int(yy.max()), int(xx.min()), int(xx.max())], tlow=min(q['tl'] for q in g))
            LF.plan(L, G, CFG); G.pop('tpl', None); out.append(G)
            print('LOG reseg', lid, row, G['ch'], 'f0 %.1f (%.2fs)' % (G['f0'], L.tsec(G['f0'])), 'pieces', len(g), G['how'], flush=True)
    Gs[:] = out

def sprites(L, Gs):
    """LF.sprites と同じ（ほかのまだいる字の芯は除く）。960 の層なので字の縁を 2 px 広く写す"""
    for G in Gs:
        if G.get('track'): continue
        f = G['fs']; oth = np.zeros((L.H, L.W), bool)
        for H_ in Gs:
            if H_ is G or not (H_['steady'] <= f <= H_['fs']) or f not in H_['off']: continue
            dx, dy = H_['off'][f]; oth |= LF.shift2(ndi.binary_erosion(H_['mask'], iterations=1), dy, dx)
        own = ndi.binary_dilation(G['pm'], iterations=max(1, round(1.5 * L.k))) & ~oth
        G['spr'] = L.rgba(f) * own[..., None]
LF.sprites = sprites

def erase(L, Gs, arr, cfg, f, src=None):
    """LF.frame の「消す」だけ（写し取った字は描かない）"""
    if src is not None:
        p = os.path.join(src, L.fname.format(f))
        if not os.path.exists(p): return None
        o = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)
    else: o = L.rgba(f)
    if o is None: return None
    out = o.copy(); H, W = L.H, L.W
    E = np.zeros((H, W), bool); K = np.zeros((H, W), bool)
    for G in Gs:
        if G['fs'] < f <= G['f0'] + 48:
            y0, y1, x0, x1 = G['pbox']; gh = max(y1 - y0, x1 - x0)
            m = int(0.55 * gh + 0.35 * L.pxu)
            E[max(0, y0 - m):, max(0, x0 - m):min(W, x1 + m + 1)] = True
        elif f <= G['fs'] and f in G['off'] and (G['steady'] <= f or cfg.get('arr_mode') == 'track'):
            dx, dy = G['off'][f]; K |= ndi.binary_dilation(LF.shift2(G['mask'], dy, dx), iterations=2)
    for fa, fb, y0, y1, x0, x1 in (arr if cfg.get('arr_mode') != 'track' else []):
        if fa <= f < fb: K[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    if cfg.get('keep_big') and E.any():      # [v57] 大きなかたまり（叩きつけの字など、歌詞の字より大きいもの）は落ちる柱でも消さない
        lab_, n_ = ndi.label(out[..., 3] > 20)
        if n_:
            ar = ndi.sum(np.ones_like(lab_), lab_, index=np.arange(1, n_ + 1)); big = np.nonzero(ar >= float(cfg['keep_big']))[0] + 1
            if len(big): K |= ndi.binary_dilation(np.isin(lab_, big), iterations=2)
    out[E & ~K] = 0
    return np.clip(out, 0, 255).astype(np.uint8)

_S = {}
def _init(cfgp):
    cfg = json.load(open(cfgp)); _S['cfg'] = cfg; _S['plan'] = pickle.load(open(os.path.join(cfg['dst'], '_plan.pkl'), 'rb'))
def _work(job):
    src, dst, f = job; cfg = _S['cfg']; L, Gs, arr = _S['plan']
    o = erase(L, Gs, arr, cfg, f, src)
    if o is not None: Image.fromarray(o, 'RGBA').save(os.path.join(dst, L.fname.format(f)))
    return f

if __name__ == '__main__':
    cfgp = sys.argv[1]; cfg = json.load(open(cfgp)); CFG.update(cfg)
    dst = cfg['dst']; assert not os.path.exists(dst), dst; os.makedirs(dst)
    L, Gs, arr = LF.build(cfg); L._c = {}
    for G in Gs: G.pop('tpl', None)
    pickle.dump((L, Gs, arr), open(os.path.join(dst, '_plan.pkl'), 'wb'))
    json.dump([dict(lid=G['lid'], k=G['k'], ch=G['ch'], row=G['row'], steady=G['steady'], f0=G['f0'], fs=G['fs'], how=G['how'], box=G['pbox'],
                    t0=L.tsec(G['f0'])) for G in Gs] + [dict(A=L.A, N=L.N, pxu=L.pxu, W=L.W, H=L.H)], open(os.path.join(dst, '_plan.json'), 'w'), ensure_ascii=False, indent=0)
    a, b = cfg['f_range']
    jobs = [(cfg['src'], dst, f) for f in range(a, b + 1)]
    rows_src = cfg.get('rows_src'); rows_dst = cfg.get('rows_dst')
    if rows_src:
        assert not os.path.exists(rows_dst), rows_dst; os.makedirs(rows_dst)
        jobs += [(rows_src, rows_dst, f) for f in range(a, b + 1) if os.path.exists(os.path.join(rows_src, L.fname.format(f)))]
    from multiprocessing import Pool
    with Pool(int(cfg.get('nproc', 8)), initializer=_init, initargs=(cfgp,)) as pool:
        n = sum(1 for _ in pool.imap_unordered(_work, jobs, chunksize=4))
    for s_, d_ in ((cfg['src'], dst),) + (((rows_src, rows_dst),) if rows_src else ()):
        for fn in os.listdir(s_):
            if fn.endswith('.png') and not os.path.exists(os.path.join(d_, fn)): os.symlink(os.path.realpath(os.path.join(s_, fn)), os.path.join(d_, fn))
    print('LOG frames', n, 'glyphs', len(Gs), flush=True)
