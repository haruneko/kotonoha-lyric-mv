"""[r1080 11-26] tools/sabi1_v22_2d.py の倍率つきの写し（tools/r1080/sabi_2d_r.py を読む）。元は変えない。
画素の値（尻の箔の大きさ、彩りの +30・±60・±20、落ちる字の写しの位置・落ちる量 A）を K 倍。
落ちる字の写し（_plan.pkl の spr、960 の画素）：S1R_SPR_SRC（大きい text の層＝落ちる字を消す前の FA_WORDS の層）があれば、fs のコマから
  960 の字の型（spr の α>0 を K 倍に広げた物）で写す（tools/lyric_fall_up.py と同じ考え方）。無ければ 960 の写しを K 倍に伸ばす（試し用）。
S1R_PLAN：_plan.pkl（既定 S22_LYD/s1_main_text/_plan.pkl）。
--- 以下、元の説明 ---
[1S v22 11-25] 1 番サビ v20（v20_sabi_brow、作者 OK）の 2D を、作者 11-25 の決定どおりに描き直す。ほかは v20 のまま（tools/sabi_2d.py を読み込んで差し替えるだけ）。
作者 11-25（docs/rules_global.md の終わり）：
  「1 つめ 前半は残すでいいんじゃないか？？推しでいきましょう。」→ 入り（98.8〜99.65）の立ち上る箔は字の形のまま（Bメロの立ち上りの続き）、横揺れだけ消す（v21 の B）
  「これ彩りのピカピカ、むしろ粒にしないで文字のが好きだな。…夜空の星も文字ってことにしたからこれ粒じゃないんじゃない？」→ 舞う彩り（120.9〜128.9）も粒にせず字の形の箔のまま、横揺れだけ消す
  「これ言葉として落ちてきた文字は登らなくて、剥がれた彩りとしての文字は登っていいんだよ、すぐ褪せるし」→ 箔は剥がれた彩り：昇ってよい、すぐ褪せる（寿命・褪せ方は v20 のまま）
  「歌詞の落ち方、全編下に落ちるで、ただし二行目で消さなくていいよ下まで落として」→ 歌詞の字は回らずに真下へ、同じ速さで、画の下まで（行・帯・置き場の枠で消さない）
替える所：
  1. 尻の箔 11 枚（tail_foils）：字の形のまま、横の揺れ 8·sin を外す（v21 B と同じ）。入りの立ち上りの層 rise_v16 はそのまま（測って横 ±1px 以内）
  2. 舞う彩り（petals）：v20 と同じ予定・生まれ・昇る速さ・寿命（3.0〜3.6 秒）・色・手前と奥の決まり・箔の形（sb_v7_panels.foil：0.6→0 で褪せる）で、横の揺れ sw·sin だけ外す（真上へ）
  3. 歌詞：tools/sabi1_v22_lyr.py の下ごしらえ（落ちる字を消した層＋字の写し）を使う。
     - 層（FA_WORDS の text、叩きつけの間の行だけの層 FA_ROWS_B）は落ちる字を消した版を読む。浮いている字・入りは元のまま（浮遊は残す）
     - 落ちる字は、落ち始めのコマ（fs）に見えていた置き場のずらし（区間・段の持ち主から決める）のまま、真下へ元と同じ速さ（6 単位を 29 コマ、QUAD）で、
       帯・置き場の枠・区間の切り替えに関係なく画の下の縁まで描く（画の縁 24px の薄れ＝v17b の edge_mask だけ）。影は歌詞と同じ（draw_lyrics）
usage（環境は v20／v21 と同じ）:
  source out/work/sabi_conte/kpenv_v17.sh; NO_GLYPH=1 SRC_TAG=v20b uv run --with pillow --with numpy --with scipy python3 tools/sabi1_v22_2d.py [frames]   → out/conte/sabi_face/_fr_v22_2d
  S22_OUT で出力先、S22_LYR=0 で歌詞を v20 のまま（確かめ用）"""
import math, os, random, sys, pickle
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/r1080')
import numpy as np
from PIL import Image, ImageFilter, ImageChops
import sabi_2d_r as S
from sabi_2d_r import W, H, K, k, mixc, GREY, face_poly
import lyric_fall_v35 as LF

LYD = os.environ.get('S22_LYD', 'out/work/lyfall_v35')
LYR = os.environ.get('S22_LYR', '1') != '0'
G0 = int(round(43.82 * 24)) - 1          # 層のコマ g ↔ 曲の秒：g = round(t·24) − G0
def gidx(t): return int(round(t * 24)) - G0
def gsec(g): return (g + G0) / 24.0

# ---- 1. 尻の箔：字の形のまま、横の揺れなし（v21 B と同じ）
TAIL = None
def tail_foils(img, t):
    global TAIL
    if TAIL is None:
        rng = random.Random(99); TAIL = []
        pu = S.CTX.J['pillar']['screen_u_after_pan']
        for i in range(11):
            TAIL.append(dict(x=(pu + rng.uniform(-0.06, 0.06)) * W, y0=rng.uniform(0.38, 0.82) * H, ch=S.POOL[int(rng.random() * len(S.POOL))], s=rng.uniform(26, 40) * K,
                             c=rng.choice((S.AMBER, S.AMBER, S.VERM, S.PGOLD)), rot=rng.uniform(-25, 25), te=99.50 + 0.10 * i / 10, ph=rng.uniform(0, 6)))
    for f_ in TAIL:
        if t < 98.95 or t > f_['te'] + 0.05: continue
        u = (t - 98.95) / (f_['te'] - 98.95); y = f_['y0'] + (-0.06 * H - f_['y0']) * (0.35 * u + 0.65 * u * u)
        S.foil(img, f_['ch'], f_['x'], y, f_['s'], 0.15 + 0.35 * u, f_['c'], rot0=f_['rot'])
S.tail_foils = tail_foils

# ---- 2. 舞う彩り：v20 の petals から横の揺れだけ外す
def petals(img_back, img_front, t, r, masks, boxes):
    if S.PET is None: S.PET = S.petal_schedule()
    _, (cx, cy) = face_poly(r); col = S.col_at(t); n = 0
    g_rew = 0.0
    if S.V15:
        col = max(S.world(t), 0.0) if t >= S.W_OUT[0] else 1.0
        if t > S.T_REW: g_rew = min(1.0, (t - S.T_REW) / 1.7); t = S.T_REW - (t - S.T_REW) * 1.6
    for p in S.PET:
        u = (t - p['t0']) / p['life']
        if not (0 <= u <= 1): continue
        th = math.radians(-178 + 176 * p['ang'])
        x0 = cx + math.cos(th) * p['rad'] * W; y0 = cy + math.sin(th) * p['rad'] * W * 0.40 + k(30)
        el = t - p['t0']
        x = x0; y = y0 - p['rise'] * el                     # v22：横の揺れなし（真上へだけ）
        if not (-k(60) < x < W + k(60) and -k(60) < y < H + k(60)): continue
        xi, yi = int(x), int(y)
        inside = 0 <= xi < W and 0 <= yi < H
        if p['front'] and inside and any(m.getpixel((xi, yi)) > 0 for m in masks): continue
        if not p['front'] and inside and masks[1].getpixel((xi, yi)) > 0: continue
        hid = (not p['front']) and inside and masks[0].getpixel((xi, yi)) > 0
        if p['front'] and any(b[0] - k(20) < x < b[2] + k(20) and b[1] - k(20) < y < b[3] + k(20) for b in boxes): continue
        if n >= 18: break
        c = mixc(p['c'], GREY, col)
        lu = 1 - (1 - u) * (1 - g_rew) if g_rew > 0 else u
        if p['front']: S.foil(img_front, p['ch'], x, y, p['h'], lu, c, rot0=p['rot'], far=True)
        else: S.foil(img_back, p['ch'], x, y, p['h'], lu, c, rot0=p['rot'], far=False)
        if not hid: n += 1
    return n
S.petals = petals

# ---- 3. 歌詞
_lyr0 = S.lyr_layers; _wl0 = S.words_layer; _lp0 = S.lyric_parts
def lyr_layers(t):
    out = []
    g = gidx(t)
    for kind in ('ghost', 'text'):
        p = (f'{LYD}/s1_main_text/f_{g:04d}.png' if kind == 'text' else f'{S.WORDS}/{S.CTX.words}/ghost/f_{g:04d}.png')
        out.append(Image.open(p).convert('RGBA').resize((W, H)) if os.path.exists(p) else None)
    return out
def words_layer(name, kind, t):
    if name and name == os.environ.get('FA_ROWS_B') and kind == 'text':
        p = f'{LYD}/s1_rowsB/text/f_{gidx(t):04d}.png'
        return Image.open(p).convert('RGBA').resize((W, H)) if os.path.exists(p) else None
    return _wl0(name, kind, t)

SPR = None
def sprites_plan():
    """字の写しと、落ち始めに見えていた置き場のずらし（lyric_parts と同じ決め方：区間・段の持ち主・置き場の枠）"""
    global SPR
    if SPR is not None: return SPR
    import __main__; __main__.Layer = LF.Layer
    L, Gs, arr = pickle.load(open(os.environ.get('S1R_PLAN') or f'{LYD}/s1_main_text/_plan.pkl', 'rb'))
    spr_src = os.environ.get('S1R_SPR_SRC')
    rowsB = os.environ.get('FA_ROWS_B'); lyp = S.CTX.lyp or {}
    SPR = []
    for G in Gs:
        a = G['spr']; m = a[..., 3] > 6
        if not m.any(): continue
        ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        crop = Image.fromarray(np.clip(a[y0:y1 + 1, x0:x1 + 1], 0, 255).astype(np.uint8), 'RGBA')
        if K != 1: crop = spr_up(crop, m[y0:y1 + 1, x0:x1 + 1], G['fs'], y0, x0, spr_src)
        cy, cx = int((y0 + y1) / 2), int((x0 + x1) / 2)
        Y0, Y1, X0, X1 = int(round(y0 * K)), int(round((y1 + 1) * K)), int(round(x0 * K)), int(round((x1 + 1) * K))      # 大きい画での字の箱
        CY, CX = int(round(cy * K)), int(round(cx * K))
        t = gsec(G['fs']); off = None; how = None
        for name, bd, ta, tb in S.SEGS:
            if not (ta - 0.001 <= t < tb + 0.001): continue
            if S.V17B and name in S.SLAM_ROW:
                rb = _wl0(rowsB, 'text', t)
                if rb is not None and rb.split()[3].getbbox() is not None:
                    if rb.getpixel((CX, CY))[3] > 0 or np.asarray(rb)[Y0:Y1, X0:X1, 3].max() > 40:
                        off = tuple(lyp.get(S.SLAM_ROW[name], (0, 0))); how = name + '>' + S.SLAM_ROW[name]; break
                    continue
            if bd in ('A', 'B'):
                om = S.own_mask(t, bd, 'text')
                if om is None or np.asarray(om)[Y0:Y1, X0:X1].mean() < 30: continue
            sb = S.seg_box(name) if S.V17B else None
            if sb is not None and sb.getpixel((min(W - 1, CX + int(lyp.get(name, (0, 0))[0])), min(H - 1, max(0, CY + int(lyp.get(name, (0, 0))[1]))))) < 100: continue
            off = tuple(lyp.get(name, (0, 0))); how = name; break
        if off is None:
            print('LOG v22 sprite not shown at fs', G['lid'], G['ch'], G['fs'], flush=True); continue
        SPR.append(dict(lid=G['lid'], ch=G['ch'], img=crop, x=X0 + off[0], y=Y0 + off[1], fs=G['fs'], f0=G['f0'], A=L.A * K, N=L.N, how=how))
    return SPR
def spr_up(crop, m, fs, y0, x0, src):
    """[r1080] 960 の字の写しを大きい画へ。src（大きい text の層）があれば fs のコマから字の型（m を K 倍）で写す。無ければ伸ばす"""
    w, h = int(round((x0 + crop.width) * K)) - int(round(x0 * K)), int(round((y0 + crop.height) * K)) - int(round(y0 * K))
    if src:
        p = f'{src}/f_{fs:04d}.png'
        if os.path.exists(p):
            from scipy import ndimage as ndi
            big = Image.open(p).convert('RGBA'); assert big.size == (W, H), (p, big.size)
            X0, Y0 = int(round(x0 * K)), int(round(y0 * K))
            mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.NEAREST)) > 0
            mm = ndi.binary_dilation(mm, iterations=max(1, int(round(K / 2))))
            a = np.asarray(big.crop((X0, Y0, X0 + w, Y0 + h))).astype(np.float32) * mm[..., None]
            return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
        print('WARN spr src missing', p, flush=True)
    return crop.resize((w, h), Image.BICUBIC)
def sprite_layer(t):
    g = t * 24 - G0      # 層のコマ（小数）
    lay = None
    for s in sprites_plan():
        if g <= s['fs']: continue
        d = s['A'] * (max(0.0, g - s['f0']) / s['N']) ** 2
        y = s['y'] + d
        if y >= H: continue
        if lay is None: lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        xi, yi = int(round(s['x'])), int(round(y)); im = s['img']
        cx0, cy0 = max(0, -xi), max(0, -yi)
        if cx0 >= im.width or cy0 >= im.height or xi >= W: continue
        lay.alpha_composite(im, (xi + cx0, yi + cy0), (cx0, cy0))
    return lay
def lyric_parts(t):
    parts = _lp0(t)
    sl = sprite_layer(t)
    if sl is not None:
        if S.V17B: sl = S._mul_a(sl, S.edge_mask())      # 画の縁 24px の薄れ（ほかの歌詞と同じ）。下の縁から出ていく
        parts += [None, sl]
    return parts
if LYR:
    S.lyr_layers = lyr_layers; S.words_layer = words_layer; S.lyric_parts = lyric_parts

OUTF = None
def render_one(f):
    t = S.tf(f)
    if not (98.8 - 1e-6 <= t < 128.9 + 1e-6): return None
    o = S.frame(t)
    if o is None: return None
    img, info = o
    img.convert('RGB').save(f'{OUTF}/f_{f:04d}.png')
    return (f, info['n_petal'])
def init(outf):
    global OUTF
    S.CTX = S.Ctx('v22'); OUTF = outf
    if LYR: sprites_plan()

if __name__ == '__main__':
    outf = os.environ.get('S22_OUT', 'out/conte/sabi_face/_fr_v22_2d')
    fs = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else list(range(S.fr(98.8), S.fr(128.9) + 1))
    if len(sys.argv) <= 1: assert not os.path.exists(outf), outf
    os.makedirs(outf, exist_ok=True)
    init(outf)
    if LYR:
        for s in SPR: print('LOG v22 sprite', s['lid'], s['ch'], 'fs', s['fs'], 'via', s['how'], flush=True)
    from multiprocessing import Pool
    with Pool(int(os.environ.get('NPROC', '8')), initializer=init, initargs=(outf,)) as pool:
        res = [x for x in pool.imap(render_one, fs, chunksize=4) if x]
    print('LOG frames', len(res), 'petals max', max([n for _, n in res] or [0]), flush=True)
