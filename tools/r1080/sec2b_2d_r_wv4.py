"""[11-27 wv4] tools/r1080/sec2b_2d_r.py の写し。声の色が灯す句（b5）を、句の箱でなく字ごとの箱で灯す（設計 v4 で字がほどけて句の箱が大きくなり、ほかの句の字まで灯るのを防ぐ。句の全部の字を灯す）。
[元の説明]
[r1080 11-26] tools/sec2b_2d.py（480×270 固定）の解像度の倍率つきの写し。元のファイルは変えない。
S2B_W／S2B_H（既定 480×270）で描き、画素で直に書いた値（字の覆いのにじみ σ6、箱の余白 3、声の色の点の芯・光条・曲がり・にじみ σ1.6、
生まれる点のずれ BOFF、「色褪せ」の借りの切り抜き [:102, 228:]、見えている字の画素数 min_vis）を K＝H/270 倍（画素数は K²）。K＝1 なら元と同じ画素。
入力の層（touch・b2 の人物、歌詞 a・p1〜p3、色褪せの LYR_OLD）は大きさが違えば (W,H) へ伸ばして読む（1080 の層が無い間の試し用）。
声の色の連鎖の道筋（routes）は 480 の画で選んだ物を使う：K≠1 で cfg に routes が無ければ止まる（480 の実行が print する routes を cfg に書く）。
S2B_RANGE＝"a:b"（2B のコマ g2、b を含まない）で一部のコマだけ描く（並列に割る用）。出力の dir は既にあってよい（同じコマは上書きしないよう、あれば飛ばす）。
cfg の lyr_old で LYR_OLD（既定 out/work/pa_full_v23/lyr2_before_2b/、141.6 が f_0001）を替える。
--- 以下、元の説明 ---
2番Bメロ（2B 170.3〜197.6）の 2D の仕上げ。絵コンテ out/conte/v7full_b の 2B-1〜5、計画 docs/plan_full_v4.md の 2B。
usage: uv run --with pillow --with numpy python3 tools/sec2b_2d.py <touch 連番の dir> <b2 連番の dir> <b2 の位置 jsonl> <出力 dir> [cfg.json]

入力（scenes/m2_stg.py、tools/sec2b.sh で描く）：
  touch 連番（seq touch・over miss）は 1 番 Bメロの時刻で描いてある。2B の各コマ → 1 番のコマは、1 番 B1-1 と 2B1-1 で同じ字の音符（触れた指）の頭を
  対応点にした区分線形の写像（tmap）で引く（区間の外は端の対応点のずれで延ばす）。「触れ・た」の「た」（73.235 ↔ 175.294）で指先と「彩」がすれ違う。
  b2 連番（seq b2）は 2B の時刻のまま。
仕上げ：
  1. 全体をほぼ無彩色に（彩度 SAT）。
  2. touch の「彩」は緑一色で描いてあるので、緑を拾って淡い色の「彩」に置き換える。179.0〜181.8 に色が抜けて灰になる（着いたときには灰）。
  3. b5（ららららららら）：句の歌い出し（こ・想・た）ごとに、喉の前の空気に柔らかい色の点（細い光条つき）が生まれ、近くの灰の句へ移って句が淡く色づき、
     そこから次の句へ、次の句へと連鎖する。手・体からは出さない。196.6 から引いて、197.55 には灰に戻る（2S の頭は灰の世界）。
出力：<出力 dir>/f_%04d.png（1＝2B のコマ 4087＝170.3）。cfg lyr_out があれば 2B の歌詞層（灰、2B2-3 は声の色）も書く（pa_compose の LYR_FULL2 の 2B 部分の差し替え）
"""
import sys, os, json, math
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

ROOT = os.environ['LM_ROOT']
FPS = 24
TD, RD, PDJ, OUT = sys.argv[1:5]
CFG = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else {}
os.makedirs(OUT, exist_ok=True)
def tg(t): return int(round(t * FPS))
G_A, G_END = tg(170.3), CFG.get('g_end', tg(197.6))            # 4087〜4741（cfg g_end：2S の入りの白まで延ばす）
G_REST = CFG.get('g_rest', 4425)              # ここから b2 連番（2B-3 の頭）
PRE = CFG.get('pre', 144)
W0, H0 = 480, 270
W, H = int(os.environ.get('S2B_W', W0)), int(os.environ.get('S2B_H', H0)); K = H / H0; assert abs(W / W0 - K) < 1e-9
def ki(v): return int(round(v * K))
def fit(im):
    """[r1080] 入力の画を (W,H) へ（同じ大きさならそのまま）"""
    return im if im.size == (W, H) else im.resize((W, H), Image.BICUBIC)
SAT = CFG.get('sat', 0.10)                    # 残す彩度

# ---------------- 時刻の写像（音符から） ----------------
LN = {l['id']: l for l in json.load(open(os.path.join(ROOT, 'build', 'lines.json'), encoding='utf-8'))}
def anchors(src_id, dst_id):
    a = [u for u in LN[src_id]['units'] if u.get('start') is not None and u['text'].strip()]
    b = [u for u in LN[dst_id]['units'] if u.get('start') is not None and u['text'].strip()]
    # dst の字の並びの中に src の頭からの共通の並び（触れた指…）を探し、同じ字の音符の頭同士を対応点にする
    best = []
    for i in range(len(b)):
        k = 0
        while i + k < len(b) and k < len(a) and b[i + k]['text'] == a[k]['text']: k += 1
        if k > len(best): best = [(a[j]['start'], b[i + j]['start']) for j in range(k)]
    return best
AN = anchors('B1-1', '2B1-1')          # [(1 番の秒, 2B の秒)]
def tmap(t2):
    """2B の秒 → 1 番の秒（区分線形。外は端の対応点のずれ）"""
    if t2 <= AN[0][1]: return t2 - (AN[0][1] - AN[0][0])
    if t2 >= AN[-1][1]: return t2 - (AN[-1][1] - AN[-1][0])
    for (s0, d0), (s1, d1) in zip(AN, AN[1:]):
        if d0 <= t2 <= d1: return s0 + (s1 - s0) * (t2 - d0) / (d1 - d0)
TA_SRC = CFG.get('touch_ta', 68.25)            # touch 連番の見せ始め（1 番の秒）。番号 PRE+1
def touch_file(g2):
    gs = int(round(tmap(g2 / FPS) * FPS)); return os.path.join(TD, f'f_{gs - tg(TA_SRC) + PRE + 1:04d}.png'), gs
def rest_file(g2): return os.path.join(RD, f'f_{g2 - G_REST + PRE + 1:04d}.png')

# ---------------- 位置（b2） ----------------
POS = {}
for l_ in open(PDJ, encoding='utf-8'):
    r = json.loads(l_); POS[r['g']] = r

def sstep(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lum(a): return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722
def desat(a, s=SAT):
    l = lum(a)[..., None]; return l + (a - l) * s

# ---------------- 2. 「彩」の色 ----------------
SAI = np.array(CFG.get('sai_col', (1.0, 0.70, 0.52)))          # 淡い暖色（1 番の「彩」の灯る前の色に近い、ばら寄りの肌色）
SAI = SAI / (SAI @ np.array([0.2126, 0.7152, 0.0722]))           # 明るさは 1 に正規化
SAI_K = CFG.get('sai_k', 0.80)                                    # 色の強さ（0〜1）
SAI_FADE = CFG.get('sai_fade', (179.0, 181.8))
SAI_GRAY = CFG.get('sai_gray', (0.86, 0.66))                      # 灰の明るさ（色のあるとき → 灰になりきったとき。まわりの字と同じくらい→少し暗い灰）
def sai(a, t):
    g = a[..., 1]; m = np.clip((g - np.maximum(a[..., 0], a[..., 2]) - 0.02) / 0.30, 0, 1)        # 緑の強さ＝「彩」の覆い（ぼけた縁も半分）
    if m.max() <= 0: return desat(a)
    k = 1.0 - sstep((t - SAI_FADE[0]) / (SAI_FADE[1] - SAI_FADE[0]))
    gl = SAI_GRAY[1] + (SAI_GRAY[0] - SAI_GRAY[1]) * k
    v = (g * gl)[..., None]                                                                           # 字の明るさ（緑の量）
    bg = a.copy(); bg[..., 1] = np.minimum(a[..., 1], np.maximum(a[..., 0], a[..., 2]))               # 緑を抜いた下地（縁のにじみの下）
    base = desat(bg)
    col = v * (1 - SAI_K * k) + v * SAI[None, None, :] * (SAI_K * k)
    mm = m[..., None]
    return base * (1 - mm) + np.maximum(base, col) * mm

# ---------------- 3. 声の色（b5） ----------------
BIRTHS = CFG.get('births', [[193.2353, [0.52, 0.92, 0.96]], [194.1176, [0.60, 0.76, 1.0]], [195.0, [0.80, 0.68, 1.0]]])
ROUT = CFG.get('routes', None)            # [[句, 句, …], …]（生まれた色ごと。None なら近い順に自動で選ぶ）
HOLD, MOVE, HOP, HOPT = CFG.get('hold', 0.18), CFG.get('move', 0.38), CFG.get('hop_delay', 0.26), CFG.get('hop_move', 0.34)
FADE_ALL = CFG.get('fade_all', (196.6, 197.55))
# v2（11-23 調整役）：歌っている歌詞の字（この／想い／たちと）を最初に灯し、そこから奥の句へ連鎖。句は字の形のまま灯す（ぼかさない）。体に一部隠れた句も、見えている字だけ灯す
LYR = CFG.get('lyr')                      # out/work/sec2b/lyr/<TAG>（a・p1〜p3、f_0001＝4087）
LYR_OLD = CFG.get('lyr_old', 'out/work/pa_full_v23/lyr2_before_2b/')     # 2A の「色褪せ」の落下（170.3〜171.6）はこちらから
LYR_OUT = CFG.get('lyr_out')
def ltext(k, g2):
    f = os.path.join(ROOT, LYR, k, 'text', f'f_{g2 - G_A + 1:04d}.png')
    return np.asarray(fit(Image.open(f).convert('RGBA'))).astype(np.float32) / 255 if os.path.exists(f) else None
def lcen(k, g2):
    a = ltext('p%d' % (k + 1), g2)
    if a is None: return None
    ys, xs = np.nonzero(a[..., 3] > 0.3)
    return (float(xs.mean()), float(ys.mean())) if len(xs) else None
def wbox(rec, gid):
    bs = [w for w in rec['words'] if w[0] == gid]
    if not bs: return None
    return min(b[2] for b in bs), min(b[3] for b in bs), max(b[4] for b in bs), max(b[5] for b in bs)
def px(u, v): return u * W, (1 - v) * H
def blur(x, r): return np.asarray(Image.fromarray(np.clip(x * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
def textmask(L, box):
    """箱の中の字の画（背景より明るい細い線）。体（大きく明るい面・暗い徽章）は外す"""
    X0, Y0, X1, Y1 = box; lbg = np.median(L[:, W // 2:])
    B6 = blur(L, 6 * K)[Y0:Y1, X0:X1]; sub = L[Y0:Y1, X0:X1]
    return np.clip((sub - lbg - 0.035) / 0.10, 0, 1) * (B6 < lbg + 0.16) * (sub < lbg + 0.45)
def ibox(rec, gid, pad=3 * K):
    b = wbox(rec, gid)
    if b is None: return None
    x0, y1 = px(b[0], b[1]); x1, y0 = px(b[2], b[3])
    X0, X1, Y0, Y1 = max(0, int(x0 - pad)), min(W, int(x1 + pad) + 1), max(0, int(y0 - pad)), min(H, int(y1 + pad) + 1)
    return (X0, Y0, X1, Y1) if X1 > X0 + 2 * K and Y1 > Y0 + 2 * K else None
BOFF = [[v * K for v in o] for o in CFG.get('birth_off', [[-10, 22], [0, 15], [8, 26]])]
def plan_routes():
    """生まれた色ごとに：歌詞の句 → 奥の句（近い順、重ならない）。奥の句は b5 の間ずっと字が 25 画素以上見えているものだけ"""
    CHK = [g_ for g_ in sorted(POS) if POS[g_]['shot'] == 'b5'][::4]
    assert K == 1, '[r1080] K≠1 では routes を cfg で渡す（480 で選んだ道筋）'
    LS = {g_: lum(np.asarray(Image.open(rest_file(g_)).convert('RGB')).astype(np.float32) / 255) for g_ in CHK}
    gids = sorted(set(w[0] for w in POS[CHK[0]]['words'])); ok = []
    for gid in gids:
        vis = []
        for g_ in CHK:
            bx = ibox(POS[g_], gid)
            vis.append(0 if bx is None else float((textmask(LS[g_], bx) > 0.5).sum()))
        if min(vis) >= CFG.get('min_vis', 25) * K * K: ok.append(gid)
        else: print('skip (hidden)', gid, int(min(vis)))
    used = set(); routes = []
    for k, (tb, _) in enumerate(BIRTHS):
        g_ = tg(tb) + 10; rec = POS[g_]; p = lcen(k, g_) or px(*rec['air'][:2]); rt = []
        for h in range(CFG.get('hops', [3, 3, 3])[k]):
            cen = {g: px((wbox(rec, g)[0] + wbox(rec, g)[2]) / 2, (wbox(rec, g)[1] + wbox(rec, g)[3]) / 2) for g in ok if g not in used and wbox(rec, g)}
            if not cen: break
            gbest = min(cen, key=lambda g: math.hypot(cen[g][0] - p[0], cen[g][1] - p[1]) - 0.2 * (cen[g][0] - p[0]))
            rt.append(gbest); used.add(gbest); p = cen[gbest]
        routes.append(rt)
    return routes
ROUTES = ROUT or (plan_routes() if POS else [])
print('routes', ROUTES, 'anchors', AN, flush=True)

def ease(x): x = max(0.0, min(1.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def events():
    """lit：[(('l',k)|('w',句), 灯る秒, 色)]、sparks：[(t0, t1, 始点, 終点, 色, 生まれた点か, k)]。始点・終点は ('b',k)＝喉の前 ／('l',k)＝歌詞の句 ／('w',句)"""
    lit, sparks = [], []
    for k, ((tb, col), rt) in enumerate(zip(BIRTHS, ROUTES)):
        col = np.array(col); t = tb + HOLD
        sparks.append((t, t + MOVE, ('b', k), ('l', k), col, True, k)); lit.append((('l', k), t + MOVE, col)); t += MOVE + HOP; prev = ('l', k)
        for gid in rt:
            sparks.append((t, t + HOPT, prev, ('w', gid), col, False, k)); lit.append((('w', gid), t + HOPT, col)); prev = ('w', gid); t += HOPT + HOP
    return lit, sparks
LIT, SPARKS = events()
def lit_w(t, tl): return sstep((t - tl) / 0.30) * (1.0 - 0.2 * sstep((t - tl - 0.5) / 1.2)) * (1.0 - sstep((t - FADE_ALL[0]) / (FADE_ALL[1] - FADE_ALL[0])))

def star(img_add, x, y, a, col, r_core, ray, ang):
    """光の点（芯＋ぼけ）と細い光条 4 本（星の形。丸い玉にしない：芯は小さく、光条で形を持たせる）"""
    if a <= 0.003: return
    yy, xx = np.mgrid[0:H, 0:W]; dx = xx - x; dy = yy - y; d2 = dx * dx + dy * dy
    core = np.exp(-d2 / (2 * r_core ** 2)) * 1.0 + np.exp(-d2 / (2 * (r_core * 3.2) ** 2)) * 0.22
    rays = np.zeros_like(core)
    for k in range(4 if ray > 0 else 0):
        th = ang + k * math.pi / 2; c, s = math.cos(th), math.sin(th)
        along = dx * c + dy * s; across = -dx * s + dy * c
        L = ray * (1.0 if k % 2 == 0 else 0.62)
        rays += np.where(along > 0, np.exp(-(across ** 2) / (2 * (0.55 * K) ** 2)) * np.exp(-along / (L * 0.45)), 0)
    img_add += (a * (core + 0.55 * rays))[..., None] * col[None, None, :]

def endpoint(e, rec, g2):
    if e[0] == 'b': p = px(*rec['air'][:2]); o = BOFF[e[1]]; return (p[0] + o[0], p[1] + o[1])
    if e[0] == 'l': return lcen(e[1], g2)
    b = wbox(rec, e[1]); return None if b is None else px((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)

def voice(a, g2, t):
    rec = POS.get(g2)
    if rec is None or not ROUTES: return a
    out = a.copy(); add = np.zeros_like(a); fall = 1.0 - sstep((t - FADE_ALL[0]) / (FADE_ALL[1] - FADE_ALL[0]))
    L = lum(a); glow = np.zeros((H, W, 3), np.float32)
    # 奥の句：字の画だけに色（字の形のまま明るく）＋字の形に沿った細いにじみ
    for e, tl, col in LIT:
        if e[0] != 'w': continue
        w = lit_w(t, tl)
        if w <= 0: continue
        c_ = col / (col @ np.array([0.2126, 0.7152, 0.0722]))
        for wg in [w_ for w_ in rec['words'] if w_[0] == e[1]]:          # 字ごとの箱
            x0, y1 = px(wg[2], wg[3]); x1, y0 = px(wg[4], wg[5]); pad = 3 * K
            X0, X1, Y0, Y1 = max(0, int(x0 - pad)), min(W, int(x1 + pad) + 1), max(0, int(y0 - pad)), min(H, int(y1 + pad) + 1)
            if X1 <= X0 + 1 or Y1 <= Y0 + 1: continue
            bx = (X0, Y0, X1, Y1); m = textmask(L, bx) * w * CFG.get('word_k', 0.95); sub = L[Y0:Y1, X0:X1]
            tgt = np.minimum(1.0, (sub[..., None] * CFG.get('word_gain', 1.55) + 0.06) * c_[None, None, :])
            out[Y0:Y1, X0:X1] = out[Y0:Y1, X0:X1] * (1 - m[..., None]) + tgt * m[..., None]
            glow[Y0:Y1, X0:X1] = np.maximum(glow[Y0:Y1, X0:X1], m[..., None] * col[None, None, :])
    if glow.max() > 0: out += np.stack([blur(glow[..., c] / 1.5, 1.6 * K) for c in range(3)], -1) * 1.5 * CFG.get('glow_k', 0.40)
    # 光の点：喉の前で生まれ → 歌詞の句へ → 奥の句へ渡る
    for (t0, t1, src, dst, col, born, k) in SPARKS:
        tb = BIRTHS[k][0]
        if born and (t < tb or t > t1 + 0.25): continue
        if not born and (t < t0 or t > t1 + 0.2): continue
        p0 = endpoint(src, rec, g2); p1 = endpoint(dst, rec, g2)
        if p0 is None or p1 is None: continue
        def pos(tt):
            u = ease((tt - t0) / (t1 - t0)); bend = math.sin(math.pi * u) * (-10 if born else -6) * K
            return p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u + bend
        if born:
            ai = sstep((t - tb) / 0.20) * (1.0 - sstep((t - t1 + 0.05) / 0.22))
            r_core = (1.6 + 0.8 * sstep((t - tb) / 0.25)) * K; ray = (9 + 7 * sstep((t - tb) / 0.3)) * (1 - 0.5 * sstep((t - t0) / (t1 - t0))) * K
        else:
            ai = 0.75 * sstep((t - t0) / 0.08) * (1.0 - sstep((t - t1 + 0.04) / 0.2)); r_core = 1.2 * K; ray = 5.0 * K
        ai *= fall
        x, y = pos(min(max(t, t0), t1))
        star(add, x, y, ai * CFG.get('spark_k', 0.9), col, r_core, ray, 0.35)
        for j in range(1, 6):
            tt = t - j * 0.035
            if t0 < tt < t1: xx_, yy_ = pos(tt); star(add, xx_, yy_, ai * 0.35 * (1 - j / 6), col, r_core * 0.9, 0.0, 0.0)
    return out + add

def lyric_frame(g2, t):
    """2B の歌詞の字（text 層）：全部灰。2B2-3 の句は、声の色が届いたら字がその色に灯る。170.3〜171.6 は lyr2 の「色褪せ」の落下を下半分から借りる"""
    base = ltext('a', g2); out = np.zeros((H, W, 4), np.float32)
    def over(dst, src):
        a_ = src[..., 3:4]; dst[..., :3] = src[..., :3] * a_ + dst[..., :3] * (1 - a_); dst[..., 3:4] = a_ + dst[..., 3:4] * (1 - a_)
    def grey(x): y = x.copy(); l = lum(x)[..., None]; y[..., :3] = l * CFG.get('lyr_grey', 1.0); return y
    if g2 < tg(171.7):
        f = os.path.join(ROOT, LYR_OLD, 'text', f'f_{g2 - tg(141.6) + 1:04d}.png')
        old = np.asarray(fit(Image.open(f).convert('RGBA'))).astype(np.float32) / 255
        if g2 >= tg(170.96): old[:ki(102), ki(228):] = 0      # 旧い位置の 2B1-1（右上の段、171.0 から入ってくる）は使わない
        over(out, grey(old))
    if base is not None: over(out, grey(base))
    for k in range(3):
        p = ltext('p%d' % (k + 1), g2)
        if p is None: continue
        q = grey(p); w = max([lit_w(t, tl) for e, tl, col in LIT if e == ('l', k)] + [0.0])
        if w > 0:
            col = np.array(BIRTHS[k][1]); c_ = col / (col @ np.array([0.2126, 0.7152, 0.0722]))
            q[..., :3] = q[..., :3] * (1 - w) + np.minimum(1.0, q[..., :3] * c_ * 1.15) * w
        over(out, q)
    return out

# ---------------- 本体 ----------------
if LYR_OUT:
    for L_ in ('text', 'ghost'): os.makedirs(os.path.join(LYR_OUT, L_), exist_ok=True)
_RG = [int(v) for v in os.environ['S2B_RANGE'].split(':')] if os.environ.get('S2B_RANGE') else [G_A, G_END]
for g2 in range(max(G_A, _RG[0]), min(G_END, _RG[1])):
    t = g2 / FPS
    if os.path.exists(os.path.join(OUT, f'f_{g2 - G_A + 1:04d}.png')) and (not LYR_OUT or os.path.exists(os.path.join(LYR_OUT, 'ghost', f'f_{g2 - G_A + 1:04d}.png'))): continue
    if g2 < G_REST:
        fp, gs = touch_file(g2); a = np.asarray(fit(Image.open(fp).convert('RGB'))).astype(np.float32) / 255
        a = sai(a, t)
    else:
        a = np.asarray(fit(Image.open(rest_file(g2)).convert('RGB'))).astype(np.float32) / 255
        a = desat(a); a = voice(a, g2, t)
        if CFG.get('rise_dir'):      # 2B→2S の琥珀の箔（1 番の B→1S と同じ作り、scenes/m2_stg_bmcs_w.py rise_layer）：色抜きの後に重ねる
            rp_ = os.path.join(ROOT, CFG['rise_dir'], f'f_{g2 - G_REST + PRE + 1:04d}.png')
            if os.path.exists(rp_):
                rl = np.asarray(fit(Image.open(rp_).convert('RGBA'))).astype(np.float32) / 255; al_ = rl[..., 3:] * CFG.get('rise_k', 1.0)
                a = a * (1 - al_) + rl[..., :3] * al_
    Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(OUT, f'f_{g2 - G_A + 1:04d}.png'))
    if LYR_OUT:
        Image.fromarray(np.clip(lyric_frame(g2, t) * 255 + 0.5, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(LYR_OUT, 'text', f'f_{g2 - G_A + 1:04d}.png'))
        gsrc = os.path.join(ROOT, LYR, 'a', 'ghost', f'f_{g2 - G_A + 1:04d}.png') if g2 >= tg(171.7) else os.path.join(ROOT, LYR_OLD, 'ghost', f'f_{g2 - tg(141.6) + 1:04d}.png')
        gi = fit(Image.open(gsrc).convert('RGBA')) if os.path.exists(gsrc) else Image.new('RGBA', (W, H), (0, 0, 0, 0))      # 延ばした所（2B の歌詞の層の外）は透明
        if g2 < tg(171.7) and g2 >= tg(170.96): ga_ = np.asarray(gi).copy(); ga_[:ki(102), ki(228):] = 0; gi = Image.fromarray(ga_, 'RGBA')
        gi.save(os.path.join(LYR_OUT, 'ghost', f'f_{g2 - G_A + 1:04d}.png'))
    if (g2 - G_A) % 60 == 0: print('frame', g2 - G_A + 1, round(t, 2), flush=True)
print('done', G_END - G_A, 'frames', flush=True)
