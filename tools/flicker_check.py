"""通しの画から「物理のあらぶり」と「チラチラ」を測る（検査だけ。どの出力も書き換えない）。

  uv run --with numpy --with pillow --with opencv-python-headless python tools/flicker_check.py \
      <mp4 か PNG のディレクトリ> <出力ディレクトリ> [--work-width 480] [--top 40] [--strips 30]
      [--range F0 F1] [--provisional F0 F1 ...] [--amp 28]

測り方（平たく）：
  1. 各コマ t の明るさを、前のコマ（t-1）と後のコマ（t+1）から「予想」する。予想は 2 通り：
     そのままの画（止まっている物）と、動きの流れ（オプティカルフロー）でずらした画（動いている物）。
  2. t の画が前の予想とも後の予想とも、同じ向き（どちらより明るい／暗い）に大きく違う画素は
     「1 コマだけ出た／消えた」＝ポップ。滑らかに動く物は予想が当たるので出ない。
  3. 体の 2 コマ打ち（a a b b）は、前か後のどちらかが同じ画なので出ない。2 コマだけ出る物は
     t-1 と t+2 で同じ検査をする（t と t+1 がほぼ同じ時だけ）。
  4. 出た画素を塊にして、形で分ける：細長い＝房・線（物理の候補）、小さい点＝星・字のまたたき、
     面＝字の出入り・口など、画面の大半＝全面の閃き・グリッチ。小さい振れ（圧縮・粒）は別の列（shimmer）。
  5. 近いコマ・近い場所の塊を 1 つの出来事にまとめ、強さ（ポップの量）で並べ、帯（前後のコマと
     ヒートマップの重ね）を作る。

出力：
  frames.csv   コマごと：時刻、歌詞の行、カット、ポップの画素数・量（形ごと）、shimmer
  tiles.csv    コマ×タイル（30×30 px、作業解像度）ごとのポップの量（0 でない所だけ）
  events.csv   出来事の一覧（強い順）：時刻、歌詞の行、形、強さ、続いたコマ数、場所
  strips/      上位の出来事の帯（上段：全体と枠、中段：寄り、下段：寄り＋ヒートマップ）
"""
import argparse, csv, json, os, subprocess, sys
import numpy as np
import cv2

FPS = 24
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILE = 30
SMALL = ('strand', 'spot', 'blob', 'jitter')   # 1 本だけ飛ぶ／またたく小さい物
LONG = 7      # 出来事の中でポップの出たコマがこれ以上なら long（追えない動き）に分ける
BUSY = 0.45   # これより周りが動いている所の小さい物は busy に分ける


# ---------- 入力（流して読む：全体はメモリに持たない） ----------
def probe(src):
    if os.path.isdir(src):
        fs = sorted(f for f in os.listdir(src) if f.lower().endswith('.png'))
        im = cv2.imread(os.path.join(src, fs[0]))
        return im.shape[1], im.shape[0], len(fs)
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries',
                          'stream=width,height,nb_read_packets', '-of', 'json', src], capture_output=True, text=True).stdout
    s = json.loads(out)['streams'][0]
    return int(s['width']), int(s['height']), int(s['nb_read_packets'])


def frames(src, w, h, f0=0, f1=None):
    """(番号, BGR uint8) を f0..f1-1 まで順に返す。"""
    if os.path.isdir(src):
        fs = sorted(f for f in os.listdir(src) if f.lower().endswith('.png'))
        for i in range(f0, min(f1 or len(fs), len(fs))):
            im = cv2.imread(os.path.join(src, fs[i]))
            if im.shape[1] != w:
                im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
            yield i, im
        return
    ss = ['-ss', f'{(f0 - 0.5) / FPS:.6f}'] if f0 > 0 else []   # 正確なシーク（f0 のコマから出る）
    lim = ['-frames:v', str(f1 - f0)] if f1 else []
    p = subprocess.Popen(['ffmpeg', '-v', 'error', *ss, '-i', src, '-vf', f'scale={w}:{h}:flags=area', *lim, '-vsync', '0',
                          '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE, bufsize=w * h * 3 * 4)
    n = w * h * 3
    i = f0
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield i, np.frombuffer(b, np.uint8).reshape(h, w, 3)
        i += 1
    p.stdout.close(); p.wait()


# ---------- 歌詞の行 ----------
class Lyr:
    def __init__(self):
        L = json.load(open(os.path.join(ROOT, 'lyrics.json')))
        self.L = sorted(L, key=lambda x: x['t_from'])
        self.txt = {x['id']: ''.join(u[0] for u in x['units']) for x in L}

    def at(self, t):
        cur = [x for x in self.L if x['t_from'] <= t < x['t_to']]
        if cur:
            x = cur[-1]
            return x['id'], self.txt[x['id']]
        prev = [x for x in self.L if x['t_to'] <= t]
        nxt = [x for x in self.L if x['t_from'] > t]
        a = prev[-1]['id'] if prev else '頭'
        b = nxt[0]['id'] if nxt else '終わり'
        name = {('頭', 'A1-1'): '前奏', ('S1-4', '2A-1'): '間奏1', ('2S-4', '3S-1'): '間奏2'}.get((a, b), f'間（{a}→{b}）')
        return name, ''


# ---------- 中身：ポップの地図 ----------
class Pop:
    def __init__(self, w, h, amp):
        self.w, self.h, self.amp = w, h, amp
        self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        self.gx, self.gy = gx, gy

    def warp_to(self, g0, g1):
        """g1 を g0 に合わせてずらした画（g0(x) ≈ g1(x+flow)）。"""
        fl = self.dis.calc(g0, g1, None)
        return cv2.remap(g1, self.gx + fl[..., 0], self.gy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    @staticmethod
    def side(gt, cands):
        """候補の中で一番近い予想との差（符号つき）。"""
        best = None
        for c in cands:
            r = gt - c
            best = r if best is None else np.where(np.abs(r) < np.abs(best), r, best)
        return best

    def pop(self, G, k):
        """G: {番号: グレー uint8}。k のコマのポップの量（float32, 0..255）。"""
        gt = G[k]; ft = gt.astype(np.float32)
        def pred(j):
            return [G[j].astype(np.float32), self.warp_to(gt, G[j]).astype(np.float32)]
        rl = self.side(ft, pred(k - 1))
        rr = self.side(ft, pred(k + 1))
        p1 = np.where(np.sign(rl) == np.sign(rr), np.minimum(np.abs(rl), np.abs(rr)), 0)
        p = p1
        if k + 2 in G:  # 2 コマだけ出る物（t と t+1 がほぼ同じ時だけ）
            r2 = self.side(ft, pred(k + 2))
            hold = np.abs(ft - G[k + 1].astype(np.float32))
            p2 = np.where(np.sign(rl) == np.sign(r2), np.minimum(np.abs(rl), np.abs(r2)), 0)
            p2 = np.where(hold < 0.5 * p2, p2, 0)
            p = np.maximum(p1, p2)
        return p.astype(np.float32)


def busy_map(G, k, amp, win=41):
    """まわり（41 px 四方）でどれだけの画素が前後のコマと大きく違うか（0..1）。
    奔流・大量の字の中では高い。顔の下の房のように止まった所で 1 本だけ飛ぶ物は低い。"""
    ft = G[k].astype(np.int16)
    ch = ((np.abs(ft - G[k - 1]) > amp) | (np.abs(ft - G[k + 1]) > amp)).astype(np.float32)
    return cv2.blur(ch, (win, win))


def classify(area, L, W, frac):
    if frac > 0.15:
        return 'whole'      # 全面の閃き・グリッチ・カット
    if area > 800:
        return 'big'        # 大きな面の出入り（叩きつけの字・大きな字の出入り・カットの一部）
    if L >= 10 and W <= 6 and L / max(W, 1) >= 3:
        return 'strand'     # 細長い（房・線）＝物理の候補
    if area <= 40:
        return 'spot'       # 小さい点（星・字のまたたき・小さな飛び）
    return 'blob'           # 面（字の出入り・口・大きな飛び）


def match_side(G, k, j, x, y, w, h, sel, tol, R=48, pad=3):
    """k の塊の形（画素の明るさ）を j のコマの ±R px の中で探す。
    返り値：(合った画素の割合, ずれ dx, dy)。重なった別の字に負けないよう、最もよい 3 か所で
    「差が tol 以内の画素の割合」を数えて一番よい所を取る。"""
    gt = G[k]; H, W = gt.shape
    x0, y0 = max(0, x - pad), max(0, y - pad); x1, y1 = min(W, x + w + pad), min(H, y + h + pad)
    tp = gt[y0:y1, x0:x1].astype(np.float32)
    mk = np.zeros_like(tp); mk[y - y0:y - y0 + h, x - x0:x - x0 + w][sel] = 1
    sx0, sy0 = max(0, x0 - R), max(0, y0 - R); sx1, sy1 = min(W, x1 + R), min(H, y1 + R)
    rg = G[j][sy0:sy1, sx0:sx1].astype(np.float32)
    if rg.shape[0] < tp.shape[0] or rg.shape[1] < tp.shape[1]:
        return 0.0, 0, 0
    res = cv2.matchTemplate(rg, tp, cv2.TM_SQDIFF, mask=mk)
    best = (0.0, 0, 0)
    on = mk > 0
    for _ in range(3):
        _, _, loc, _ = cv2.minMaxLoc(res)
        cand = rg[loc[1]:loc[1] + tp.shape[0], loc[0]:loc[0] + tp.shape[1]]
        fr = float((np.abs(cand - tp)[on] < tol).mean())
        if fr > best[0]:
            best = (fr, loc[0] + sx0 - x0, loc[1] + sy0 - y0)
        res[max(0, loc[1] - 2):loc[1] + 3, max(0, loc[0] - 2):loc[0] + 3] = np.inf
    return best


def components(p, amp, busy=None, G=None, k=None, minarea=4):
    m = (p >= amp).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))  # 細い房が切れないように
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
    H, Wd = p.shape
    out = []
    for i in range(1, n):
        a = st[i, cv2.CC_STAT_AREA]
        if a < minarea:
            continue
        x, y, w, h = st[i, :4]
        sel = lab[y:y + h, x:x + w] == i
        e = float(p[y:y + h, x:x + w][sel].sum()) / 255.0
        if a >= 6:
            ys, xs = np.nonzero(sel)
            (_, _), (rw, rh), _ = cv2.minAreaRect(np.stack([xs, ys], 1).astype(np.float32))
            L = max(rw, rh) + 1
        else:
            L = max(w, h)
        Wd_ = a / max(L, 1)
        bz = float(busy[y:y + h, x:x + w][sel].mean()) if busy is not None else 0.0
        cls = classify(a, L, Wd_, a / (H * Wd))
        if G is not None and cls in ('strand', 'spot', 'blob') and a >= 6:
            # 同じ形が前と後のコマの近くにあれば「動いた物」（流れで追えなかった字の落ちなど）。
            # ただし前と後で同じ向きにずれている（出て戻る）のは震え＝あらぶりとして残す。
            amp_mean = float(p[y:y + h, x:x + w][sel].mean())
            tol = max(15.0, 0.35 * amp_mean)
            fl, dxl, dyl = match_side(G, k, k - 1, x, y, w, h, sel, tol)
            fr, dxr, dyr = match_side(G, k, k + 1, x, y, w, h, sel, tol)
            if fl >= 0.6 and fr >= 0.6:
                small = min(np.hypot(dxl, dyl), np.hypot(dxr, dyr)) < 2
                if small or dxl * dxr + dyl * dyr < 0:
                    cls = 'moved'
                else:
                    cls = 'jitter'
        out.append(dict(x=int(x), y=int(y), w=int(w), h=int(h), area=int(a), e=e,
                        cls=cls, L=float(L), W=float(Wd_), busy=bz))
    return out


# ---------- 本体 ----------
def run(a):
    W0, H0, N = probe(a.src)
    w = a.work_width; h = int(round(H0 * w / W0 / 2) * 2)
    os.makedirs(a.out, exist_ok=True)
    f0, f1 = (a.range or [0, N])
    f1 = min(f1, N)
    lyr = Lyr()
    prov = [(a.provisional[i], a.provisional[i + 1]) for i in range(0, len(a.provisional or []), 2)]
    P = Pop(w, h, a.amp)
    G = {}
    ff = open(os.path.join(a.out, 'frames.csv'), 'w', newline='')
    fw = csv.writer(ff)
    fw.writerow(['f', 't', 'line', 'cut', 'pop_px', 'pop_e', 'e_strand', 'e_spot', 'e_blob', 'e_jitter', 'e_big', 'e_whole', 'e_busy', 'e_moved', 'shimmer', 'provisional'])
    tf = open(os.path.join(a.out, 'tiles.csv'), 'w', newline='')
    tw = csv.writer(tf); tw.writerow(['f', 'tx', 'ty', 'e'])
    comps = []   # (f, comp)
    fe = {}      # コマごとの小さい物のポップの量（その場の「いつもの量」を出すため）
    prev_g = None; cuts = set()
    ntx, nty = (w + TILE - 1) // TILE, (h + TILE - 1) // TILE

    def process(k):
        p = P.pop(G, k)
        cs = components(p, a.amp, busy_map(G, k, a.amp), G, k)
        e = {c: 0.0 for c in ('strand', 'spot', 'blob', 'jitter', 'big', 'whole', 'busy', 'moved')}
        for c in cs:
            e['busy' if c['busy'] > BUSY and c['cls'] in SMALL else c['cls']] += c['e']; comps.append((k, c))
        fe[k] = sum(e[c] for c in SMALL) + e['busy']
        shim = float(((p >= 6) & (p < a.amp)).mean())  # 小さい振れの面積の割合
        t = k / FPS
        ln = lyr.at(t)[0]
        pv = int(any(x0 <= k <= x1 for x0, x1 in prov))
        cut = int(k in cuts or (k + 1) in cuts)
        fw.writerow([k, f'{t:.3f}', ln, cut, int((p >= a.amp).sum()), f'{sum(e.values()):.2f}',
                     f"{e['strand']:.2f}", f"{e['spot']:.2f}", f"{e['blob']:.2f}", f"{e['jitter']:.2f}", f"{e['big']:.2f}", f"{e['whole']:.2f}", f"{e['busy']:.2f}", f"{e['moved']:.2f}", f'{shim:.4f}', pv])
        if cs:
            pp = np.pad(np.where(p >= a.amp, p, 0), ((0, nty * TILE - h), (0, ntx * TILE - w)))
            te = pp.reshape(nty, TILE, ntx, TILE).sum((1, 3)) / 255.0
            for ty, tx in zip(*np.nonzero(te > 0.5)):
                tw.writerow([k, tx, ty, f'{te[ty, tx]:.2f}'])

    cv2.setNumThreads(max(1, a.threads))
    for i, im in frames(a.src, w, h, max(0, f0 - 1), min(N, f1 + 2)):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        if prev_g is not None and np.abs(g.astype(np.int16) - prev_g).mean() > a.cut:
            cuts.add(i)
        prev_g = g.astype(np.int16)
        G[i] = g
        k = i - 2  # 2 コマ先まで揃ったら k を測る
        if k - 1 in G and k >= f0 and k < f1:
            process(k)
        for j in [j for j in G if j < i - 4]:
            del G[j]
        if i % 500 == 0:
            print('frame', i, file=sys.stderr, flush=True)
    # 終わりの 2 コマ
    last = max(G)
    for k in (last - 1,):
        if k - 1 in G and k + 1 in G and f0 <= k < f1:
            process(k)
    ff.close(); tf.close()
    json.dump(sorted(cuts), open(os.path.join(a.out, 'cuts.json'), 'w'))

    ev = group(comps, cuts)
    # 目立ち（score）：その出来事の量を、前後 2 秒のいつもの量（中央値）で割り引く。
    # 奔流のようにいつもポップが多い所の 1 つは目立たない、静かな所で 1 本だけ飛ぶ房は目立つ。
    for E in ev:
        win = [fe.get(j, 0.0) for j in range(E['pf'] - 48, E['pf'] + 49) if not (E['f0'] <= j <= E['f1'])]
        E['floor'] = float(np.median(win)) if win else 0.0
        E['score'] = E['e'] / (1 + E['floor'] / 5.0)
    ev.sort(key=lambda E: -E['score'])
    meta = dict(w=w, h=h, scale=W0 / w)
    # 帯と確かめは、小さい物（房・点・面）の上位と、大きい物（叩きつけ・全面）の上位を別に選ぶ
    small = [E for E in ev if E['class'] in SMALL and not E['near_big']][:a.strips]
    large = [E for E in ev if E['class'] in ('big', 'whole')][:max(3, a.strips // 6)]
    busy = [E for E in ev if E['class'] == 'busy'][:max(3, a.strips // 8)]
    long_ = [E for E in ev if E['class'] == 'long'][:max(3, a.strips // 8)]
    sel = sorted(small + large + busy + long_, key=lambda E: -E['score'])
    for E in ev:
        E['sel'] = False
    for r, E in enumerate(sel, 1):
        E['sel'] = True; E['srank'] = r
    if a.verify and sel:
        verify(a, sel, w, h, P, refs(a))
    write_events(a, ev, lyr, prov, meta)
    if a.strips:
        make_strips(a, sel, w, h, P, lyr)


# ---------- 毎回同じに出るか（焼き込み／圧縮しだい）を確かめる ----------
def refs(a):
    """--ref DIR:F0 … PNG の連番（並べた順の 0 番目が通しのコマ F0）。"""
    out = []
    for r in a.ref or []:
        d, o = r.rsplit(':', 1)
        n = len([f for f in os.listdir(d) if f.lower().endswith('.png')])
        out.append((d, int(o), n))
    return out


def box_energy(it, P, fs, box, amp, pad=6):
    """it の画で、fs の各コマの box の中のポップの量の合計。"""
    G = {}
    for i, im in it:
        G[i] = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = x1 + pad, y1 + pad
    tot = 0.0
    for k in fs:
        if k - 1 in G and k + 1 in G and k in G:
            p = P.pop(G, k)[y0:y1, x0:x1]
            tot += float(p[p >= amp].sum()) / 255.0
    return tot


def reencode(src, w, h, f0, f1, crf, tmp):
    """通しの mp4 のその窓だけを別の crf で圧縮し直した画を返す（元の圧縮の跡は残る点に注意）。"""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-crf', str(crf), '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i, im in frames(src, w, h, f0, f1):
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    for j, im in frames(tmp, w, h, 0, f1 - f0):
        yield j + f0, im


def verify(a, sel, w, h, P, R):
    tmp = os.path.join(a.out, '_reenc.mp4')
    for E in sel:
        fs = range(E['f0'], E['f1'] + 1)
        wf0, wf1 = max(0, E['f0'] - 2), E['f1'] + 4
        E['e_win'] = box_energy(frames(a.src, w, h, wf0, wf1), P, fs, E['box'], a.amp)
        for crf in (10, 32):
            E[f'e_crf{crf}'] = box_energy(reencode(a.src, w, h, wf0, wf1, crf, tmp), P, fs, E['box'], a.amp)
        E['e_ref'] = None
        for d, o, n in R:
            if o <= wf0 and wf1 <= o + n:
                E['e_ref'] = box_energy(frames(d, w, h, wf0 - o, wf1 - o), P, [k - o for k in fs],
                                        E['box'], a.amp)
                break
        base = max(E['e_win'], 1e-6)
        q = [E['e_crf10'] / base, E['e_crf32'] / base]
        enc_stable = min(q) >= 0.6 and max(q) <= 1.6
        if E['e_ref'] is not None:
            r = E['e_ref'] / base
            if r >= 0.5:
                kind = '1 焼き込み（PNG の元にもある）'
            elif r < 0.2:
                kind = '2 PNG の元に無い（後から重ねた層・撮影処理・圧縮のどれか）'
            else:
                kind = '1/2 一部だけ PNG の元にもある'
        else:
            kind = '1? 再圧縮しても残る' if enc_stable else '2? 再圧縮で変わる'
        if E['class'] in ('strand', 'jitter'):
            kind += '／3 物理なら描き直しで変わりうる'
        E['kind'] = kind
        E['q'] = q
        print('verify', E['pf'], E['class'], f"{E['e_win']:.1f}", [f'{x:.2f}' for x in q], E['e_ref'], kind, file=sys.stderr, flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


def group(comps, cuts, gap=2, dist=24):
    """近いコマ・近い場所の塊を 1 つの出来事にまとめる。"""
    comps.sort(key=lambda x: x[0])
    ev = []
    open_ = []
    for f, c in comps:
        if c['cls'] == 'moved':   # 追えた動く物は出来事にしない（frames.csv の e_moved には残す）
            continue
        cx, cy = c['x'] + c['w'] / 2, c['y'] + c['h'] / 2
        hit = None
        for E in open_:
            if f - E['f1'] > gap:
                continue
            bx0, by0, bx1, by1 = E['box']
            if f - E['f0'] > 8:      # 長く続く物は別の出来事に分ける（1〜3 コマの飛びを見たい）
                continue
            if max(bx1, c['x'] + c['w']) - min(bx0, c['x']) > 160 or max(by1, c['y'] + c['h']) - min(by0, c['y']) > 160:
                continue
            if bx0 - dist <= cx <= bx1 + dist and by0 - dist <= cy <= by1 + dist:
                hit = E; break
        if hit is None:
            hit = dict(f0=f, f1=f, box=[c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h']], e=0.0, peak=0.0,
                       pf=f, cls={}, n=0, pbox=None)
            ev.append(hit); open_.append(hit)
        hit['f1'] = max(hit['f1'], f)
        b = hit['box']
        hit['box'] = [min(b[0], c['x']), min(b[1], c['y']), max(b[2], c['x'] + c['w']), max(b[3], c['y'] + c['h'])]
        hit['e'] += c['e']; hit['n'] += 1
        hit.setdefault('fs', set()).add(f)
        hit.setdefault('cent', []).append((f, cx, cy, c['e']))
        hit['cls'][c['cls']] = hit['cls'].get(c['cls'], 0) + c['e']
        hit['bz'] = hit.get('bz', 0.0) + c['busy'] * c['e']
        if c['e'] > hit['peak']:
            hit['peak'] = c['e']; hit['pf'] = f; hit['pbox'] = [c['x'], c['y'], c['w'], c['h']]
        open_ = [E for E in open_ if f - E['f1'] <= gap]
    for E in ev:
        E['class'] = max(E['cls'], key=E['cls'].get)
        E['busy'] = E['bz'] / max(E['e'], 1e-6)
        E['nf'] = len(E['fs'])
        # 重心の動き：コマごとの重心（量の重み）の、始めと終わりの距離
        byf = {}
        for f_, x_, y_, e_ in E['cent']:
            a_ = byf.setdefault(f_, [0, 0, 0]); a_[0] += x_ * e_; a_[1] += y_ * e_; a_[2] += e_
        pts = [(v[0] / max(v[2], 1e-9), v[1] / max(v[2], 1e-9)) for _, v in sorted(byf.items())]
        E['travel'] = float(np.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]))
        if E['busy'] > BUSY and E['class'] in SMALL:
            E['class'] = 'busy'   # 動きの多い所（奔流・大量の字）の中：1 本だけ飛ぶ物とは別に数える
        elif E['nf'] >= LONG and E['class'] in SMALL:
            E['class'] = 'long'   # 7 コマ以上続けて出る＝動く字が別の字に重なって通る等（1〜3 コマの飛びではない）
        E['cut'] = int(any(E['f0'] - 1 <= k <= E['f1'] + 2 for k in cuts))
    # 大きな面（叩きつけの字など）の近く（±3 コマ、枠 ±40 px）の小さい物は、その欠片のことが多い
    bigs = [E for E in ev if E['class'] in ('big', 'whole')]
    for E in ev:
        E['near_big'] = int(E['class'] in SMALL + ('busy', 'long') and any(
            B['f0'] - 3 <= E['f1'] and E['f0'] <= B['f1'] + 3 and
            B['box'][0] - 40 <= E['box'][2] and E['box'][0] <= B['box'][2] + 40 and
            B['box'][1] - 40 <= E['box'][3] and E['box'][1] <= B['box'][3] + 40 for B in bigs))
    ev.sort(key=lambda E: -E['e'])
    return ev


def sel_rank(E):
    return E.get('srank', 0)


def write_events(a, ev, lyr, prov, meta):
    with open(os.path.join(a.out, 'events.csv'), 'w', newline='') as fh:
        wr = csv.writer(fh)
        wr.writerow(['rank', 'score', 'floor', 'f_peak', 't_peak', 'f0', 'f1', 'frames', 'pop_frames', 'line', 'lyric', 'class', 'strength', 'peak',
                     'x0', 'y0', 'x1', 'y1', 'near_cut', 'near_big', 'busy', 'provisional', 'cls_mix', 'strip',
                     'e_window', 'crf10_ratio', 'crf32_ratio', 'png_ratio', 'kind'])
        for r, E in enumerate(ev, 1):
            t = E['pf'] / FPS
            lid, txt = lyr.at(t)
            pv = int(any(x0 <= E['pf'] <= x1 for x0, x1 in prov))
            mix = ' '.join(f'{k}:{v:.1f}' for k, v in sorted(E['cls'].items(), key=lambda x: -x[1]))
            wr.writerow([r, f"{E['score']:.2f}", f"{E['floor']:.2f}", E['pf'], f'{t:.3f}', E['f0'], E['f1'], E['f1'] - E['f0'] + 1, E['nf'], lid, txt, E['class'],
                         f"{E['e']:.2f}", f"{E['peak']:.2f}", *E['box'], E['cut'], E['near_big'], f"{E['busy']:.2f}", pv, mix,
                         f"ev{sel_rank(E):03d}_f{E['pf']}.png" if E.get('sel') else '',
                         *( [f"{E['e_win']:.2f}", f"{E['q'][0]:.2f}", f"{E['q'][1]:.2f}",
                             '' if E['e_ref'] is None else f"{E['e_ref'] / max(E['e_win'], 1e-6):.2f}", E['kind']]
                           if 'kind' in E else ['', '', '', '', ''])])
    json.dump(meta, open(os.path.join(a.out, 'meta.json'), 'w'))


# ---------- 帯 ----------
def heat(p, amp):
    v = np.clip(p / 96.0, 0, 1)
    v[p < amp * 0.5] = 0
    hm = cv2.applyColorMap((v * 255).astype(np.uint8), cv2.COLORMAP_HOT)
    return hm, v


def make_strips(a, ev, w, h, P, lyr, half=3, cw=200):
    sd = os.path.join(a.out, 'strips'); os.makedirs(sd, exist_ok=True)
    for r, E in enumerate(ev, 1):
        fc = E['pf']; fa, fb = fc - half, fc + half
        G = {}; IM = {}
        for i, im in frames(a.src, w, h, max(0, fa - 2), fb + 3):
            G[i] = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); IM[i] = im
        x0, y0, x1, y1 = E['box']
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        side = int(min(max(x1 - x0, y1 - y0, 60) * 1.4, h))
        sx = int(np.clip(cx - side / 2, 0, w - side)); sy = int(np.clip(cy - side / 2, 0, h - side))
        cols = []
        for k in range(fa, fb + 1):
            if k not in IM:
                continue
            im = IM[k]
            p = P.pop(G, k) if (k - 1 in G and k + 1 in G) else np.zeros((h, w), np.float32)
            full = cv2.resize(im, (cw, int(cw * h / w)), interpolation=cv2.INTER_AREA)
            s = cw / w
            cv2.rectangle(full, (int(sx * s), int(sy * s)), (int((sx + side) * s), int((sy + side) * s)), (0, 255, 255), 1)
            crop = cv2.resize(im[sy:sy + side, sx:sx + side], (cw, cw), interpolation=cv2.INTER_NEAREST)
            hm, v = heat(p[sy:sy + side, sx:sx + side], a.amp)
            hm = cv2.resize(hm, (cw, cw), interpolation=cv2.INTER_NEAREST)
            v = cv2.resize(v, (cw, cw), interpolation=cv2.INTER_NEAREST)[..., None]
            ov = (crop * (1 - 0.8 * v) + hm * 0.8 * v).astype(np.uint8)
            lab = np.zeros((18, cw, 3), np.uint8)
            col = (0, 200, 255) if k == fc else (220, 220, 220)
            cv2.putText(lab, f'f{k} {k / FPS:.2f}s', (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, 1, cv2.LINE_AA)
            c = np.vstack([lab, full, crop, ov])
            if k == fc:
                cv2.rectangle(c, (0, 0), (cw - 1, c.shape[0] - 1), (0, 200, 255), 2)
            cols.append(c)
        if not cols:
            continue
        strip = np.hstack(cols)
        lid = lyr.at(fc / FPS)[0]
        title = np.zeros((20, strip.shape[1], 3), np.uint8)
        cv2.putText(title, f'#{sel_rank(E)} f{fc} {fc / FPS:.2f}s {lid} {E["class"]} score {E["score"]:.1f} strength {E["e"]:.1f} frames {E["f0"]}-{E["f1"]}'
                    + (f' | kind {E["kind"].split()[0]} crf10 x{E["q"][0]:.2f} crf32 x{E["q"][1]:.2f}'
                       + ('' if E['e_ref'] is None else f' png x{E["e_ref"] / max(E["e_win"], 1e-6):.2f}') if 'kind' in E else ''),
                    (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(os.path.join(sd, f'ev{sel_rank(E):03d}_f{fc}.png'), np.vstack([title, strip]))


# ---------- 周期的な止まり（タイムスタンプの丸めなどで、動く字が n コマに 1 回だけ止まる） ----------
def cadence(a):
    """タイル（30 px）ごとに「前のコマから変わった画素の数」c(t) を数え、動いている所で
    c(t) がまわりより急に少ない（＝そのコマだけ止まった／前のコマの絵が出た）コマを lo とする。
    36 コマの窓で lo が周期 p の同じ位相にそろって出ていれば、周期的な止まりとして記録する。
    p=3 で 1/3 だけ止まる（動・動・止）のが 11-26 の 2A/2B の丸めの型。p=2（動・止）は 2 コマ打ち、
    3 コマ打ち（動・止・止）は lo にならない（窓の中央値が低くなる）ので出ない。"""
    W0, H0, N = probe(a.src)
    w = a.work_width; h = int(round(H0 * w / W0 / 2) * 2)
    f0, f1 = (a.range or [0, N]); f1 = min(f1, N)
    ntx, nty = (w + TILE - 1) // TILE, (h + TILE - 1) // TILE
    C = np.zeros((f1 - f0, nty, ntx), np.float32)
    prev = None
    for i, im in frames(a.src, w, h, f0, f1):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.int16)
        if prev is not None:
            ch = (np.abs(g - prev) > 10).astype(np.float32)
            ch = np.pad(ch, ((0, nty * TILE - h), (0, ntx * TILE - w)))
            C[i - f0] = ch.reshape(nty, TILE, ntx, TILE).sum((1, 3))
        prev = g
    n = len(C)
    lo = np.zeros_like(C, bool)
    for t in range(3, n - 3):
        nb = np.concatenate([C[t - 3:t], C[t + 1:t + 4]])
        med = np.median(nb, axis=0)
        lo[t] = (med >= 15) & (C[t] < 0.3 * med)
    WIN, STEP = 36, 6
    hits = {}   # (f, p) -> タイル数
    rows = []
    for s0 in range(0, n - WIN, STEP):
        L = lo[s0:s0 + WIN]
        tot = L.sum(0)
        for p in (2, 3, 4, 5):
            best = None
            for ph in range(p):
                idx = [t for t in range(WIN) if (s0 + f0 + t) % p == ph]
                k = L[idx].sum(0)
                cov = k / max(len(idx), 1)
                share = k / np.maximum(tot, 1)
                ok = (cov >= 0.5) & (share >= 0.8)
                if best is None:
                    best = (ok, ph)
                else:
                    best = (best[0] | ok, np.where(ok, ph, best[1]) if np.ndim(best[1]) else np.where(ok, ph, best[1]))
                for ty, tx in zip(*np.nonzero(ok)):
                    rows.append((s0 + f0, p, ph, int(tx), int(ty), int(k[ty, tx]), len(idx)))
                    for t in range(WIN):
                        hits.setdefault((s0 + f0 + t, p), set()).add((int(tx), int(ty)))
    with open(os.path.join(a.out, 'cadence_tiles.csv'), 'w', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(['win_f0', 'period', 'phase_f_mod_p', 'tx', 'ty', 'lo_frames', 'slots'])
        wr.writerows(rows)
    # 2 つ以上のタイルでそろう所を区間にまとめる（p=2 は 2 コマ打ちなので別に書く）
    lyr = Lyr()
    spans = []
    for p in (2, 3, 4, 5):
        fs = sorted(f for (f, pp), v in hits.items() if pp == p and len(v) >= 2)
        cur = None
        for f in fs:
            if cur and f <= cur[1] + 1:
                cur[1] = f; cur[2] = max(cur[2], len(hits[(f, p)]))
            else:
                cur = [f, f, len(hits[(f, p)])]; spans.append((p, cur))
    phase_of = {}
    for r in rows:
        phase_of.setdefault((r[1]), []).append(r)
    with open(os.path.join(a.out, 'cadence_spans.csv'), 'w', newline='') as fh:
        wr = csv.writer(fh)
        wr.writerow(['period', 'f0', 'f1', 't0', 't1', 'line0', 'line1', 'max_tiles', 'phases_f_mod_p', 'kind'])
        for p, (x0, x1, mt) in sorted(spans, key=lambda z: z[1][0]):
            if x1 - x0 < 24:
                continue
            phs = sorted({r[2] for r in phase_of.get(p, []) if x0 <= r[0] + 18 <= x1 + 18 and x0 - 36 <= r[0] <= x1})
            kind = '2 コマ打ち（動・止）＝人物なら意図' if p == 2 else f'{p} コマに 1 回止まる（丸めの型の疑い）'
            wr.writerow([p, x0, x1, f'{x0 / FPS:.2f}', f'{x1 / FPS:.2f}', lyr.at(x0 / FPS)[0], lyr.at(x1 / FPS)[0], mt,
                         ' '.join(map(str, phs)), kind])
    print('cadence spans', sum(1 for _, c in spans if c[1] - c[0] >= 24), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--work-width', type=int, default=480, help='測る幅（1080 の出力も 480 に縮めて測ると通しと比べやすい）')
    ap.add_argument('--amp', type=float, default=28, help='ポップとみなす明るさの差（0..255）')
    ap.add_argument('--cut', type=float, default=30, help='カットとみなす平均の差')
    ap.add_argument('--range', type=int, nargs=2, help='測るコマ F0 F1（F1 は含まない）')
    ap.add_argument('--provisional', type=int, nargs='*', default=[], help='作り直し中の範囲 F0 F1 ...')
    ap.add_argument('--strips', type=int, default=30, help='帯を作る上位の数')
    ap.add_argument('--threads', type=int, default=4)
    ap.add_argument('--verify', type=int, default=1, help='帯を作る出来事を、別の crf で圧縮し直した画と PNG の元でも測る（0 で切る）')
    ap.add_argument('--ref', nargs='*', default=[], help='PNG の元 DIR:F0（並べた順の 0 番目が通しのコマ F0）。何本でも')
    ap.add_argument('--cadence', choices=['also', 'only', 'off'], default='also',
                    help='周期的な止まり（n コマに 1 回止まる）も調べる：also＝ポップと両方、only＝これだけ（速い）')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.cadence != 'only':
        run(a)
    if a.cadence != 'off':
        cadence(a)


if __name__ == '__main__':
    main()
