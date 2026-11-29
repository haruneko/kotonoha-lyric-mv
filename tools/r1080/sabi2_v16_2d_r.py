"""[r1080 11-26 T10] tools/sabi2_v16_2d.py の解像度の倍率つきの写し（元は変えない）。2S カット 7（tools/r1080/s2_c7_r.py）で使う。
W,H は tools/r1080/s2r_common.py（S2R_W／S2R_H、既定 960×540）、画素の値は K＝W/960 倍。K＝1 なら元と同じ画素。
倍率を掛けた所：星の字の大きさ draw_items の sc（2.0 → 2.0·K）・画の外の判定 12・2S の画から IL-1 の絵の座標（s2_to_pic の X/2 → X/(2K)）。
tools/gs_v39_gs_render2.py の patch_s16 と同じ差し替えは s2_c7_r.py がこの写しの文で当てる（colour_items〜draw_items の文はそのまま残す）。
--- 以下、元の説明 ---
[v16 11-24] 2S カット 7（219.6〜227.71）：剥がれる彩りをらららららに。tools/sabi2_v15b_2d.py の上に重ねる（元のファイルは触らない）。
作者 11-24（v15b）「方向は合ってるから星の出来方固まり方とかは数値で見ながら決めてね…暖色を使わない縛りしてたろうからそこも合わせて確認」。
数値の目標と測った値：out/conte/il2c/star_metrics.md。縛りの洗い出し：out/conte/il2c/warm_audit.md。
変えた所：
  1. 色の星の数：灯った字 1 字から 3 粒（先頭 1：十字の段 3 と段 2 を交互、続き 2：段 2 と段 1）。帯（天の川の字）からも 100 粒（段 1 が 70、段 2 が 30）。
     字の星は剥がれた時は声の色（寒色）のまま、0.25 秒後から 1.6 秒で自分の色へ回る（色相の幅が 3 升 → 終わりに 10 升前後）。帯の星は淡い白から 2.0 秒で色へ。
  2. 星は 227.72 に群れへ収まらず、昇り続けて間奏の空へ入る（tools/il2_v16.py が同じ星を受け継ぎ、IL-1 の絵の上の星座の置き場へ収める）。
     置き場：星座 11 個（1 つ 5〜9 粒の折れ線、歩幅 14〜26 px）＋散る星。どの星がどこへ行くかは、227.68 の位置と速さから割り当てる（交差を減らす）。
  3. 層のずれ：色の星は空のずれ（振り上げ＋パン）の FOLLOW 倍だけ一緒に流れる（v15b は 0 倍で、パンの山で空との差が 10 px／コマ）。
  4. 星の描き方は 1 種類（tools/il2c_v16_common.py：3 段・十字は段 3 だけ・薄い光輪）。960 で描くときは 2 倍の大きさで描いて 480 と同じに見せる。
     段 3・2 は剥がれた時に少し大きく（0.3 秒で 1.35 → 1）、さらに 226.0〜230.5 で 1.25 → 1（遠ざかる）。
  5. 帯の崩れの粒の色：淡い寒色 4 色 → 12 色相の淡い色（彩度 0.18）。
  uv run --with pillow --with numpy --with scipy python3 tools/sabi2_v16_2d.py OUT_DIR [F0 F1]   （2S の番号、既定 529〜723＝219.6〜227.68）"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
os.environ.setdefault('V4_SKY', 'C')
import numpy as np
from PIL import Image
sys.path.insert(0, ROOT + '/tools/r1080')
import sabi2_v15b_2d_r as B
sys.modules['sabi2_v15b_2d'] = B
from s2r_common import K
import il2c_v16_common as C
D = B.D; SK = B.SK
W, H = D.W, D.H
ss = D.ss
FOLLOW = float(os.environ.get('V16_FOLLOW', '0.3'))
T_J = D.tf(723)      # 2S の最後のコマ（227.683）
N_BAND = int(os.environ.get('V16_NBAND', '100'))
N_GROUP = int(os.environ.get('V16_NGROUP', '16'))
# 間奏 IL-1 の見え方（il2_2d_v15.il1 と同じ式）
def view_at(t):
    u = ss((t - 227.7) / (234.0 - 227.7)); return 1.5 - 1.0 * u, 1.12 - 0.12 * ss((t - 227.7) / 7.1)
def s2_to_pic(X, Y):
    """2S の 960 の画の位置（227.7 の見え方）→ IL-1 の絵の座標"""
    yc, z = view_at(227.7); return (X / (2 * K) - 240) / (480 * z) + 0.5, (Y / (2 * K) - 135) / (270 * z) + yc

ROWS = []
def plan16():
    _PLAN15B()      # v15 の字の剥がれる時刻（GREL）・歌詞の粒（「う」）
    rng = np.random.default_rng(1616)
    order = sorted(SK.GREL, key=lambda g: SK.GREL[g])
    rows = []
    for i, gid in enumerate(order):
        tr = SK.GREL[gid]; g = D.FIELD[7][gid]; s_ = g['s'] * D.FK[1]; col = D.LIT[7][gid][1]; h0, s0, _ = C.rgb_hue(col)
        for j, tier in enumerate(((3 if i % 2 == 0 else 2), 2, 1)):
            rows.append(dict(kind='g', gid=gid, tr=tr + (0 if j == 0 else rng.uniform(0.02, 0.2)), tier=tier, dx=rng.normal(0, s_ * 0.25), dy=rng.normal(0, s_ * 0.25),
                             v=(48 if j == 0 else 60) * rng.uniform(0.6, 1.4), sw=rng.uniform(6, 10) * (1 if rng.random() < 0.5 else -1), sf=rng.uniform(0.35, 0.8), sp=rng.uniform(0, 6.3),
                             h0=h0, s0=s0, br=(rng.uniform(0.85, 1.0) if tier >= 2 else rng.uniform(0.6, 0.8)), ph=rng.uniform(0, 6.3), tw=rng.uniform(2.0, 3.6), pk=(0.3, 3.5)))
    # 帯（天の川の字）から剥がれる星：崩れの前線（SK.front）の帯の上で生まれ、字の星と同じく昇る
    nz = SK.lowfreq(700, 9, 5, 30); nb = 0; tries = 0
    while nb < N_BAND and tries < 20000:
        tries += 1; tb = rng.uniform(222.0, 226.0); xl, xr = SK.front(tb); xl = max(xl, 15); xr = min(xr, W - 15)
        if xr - xl < 20: continue
        x0 = rng.uniform(xl, xr); yb = float(SK.arc_y(x0)) + (float(nz[int(min(H - 1, max(0, SK.arc_y(x0)))), int(min(W - 1, max(0, x0)))]) - 0.5) * 50
        y0 = yb + float(D.dyf(tb)) + rng.normal(0, 10)
        if not (10 < y0 < H - 30): continue
        tier = 2 if nb < int(N_BAND * 0.3) else 1
        rows.append(dict(kind='b', x0=x0, y0=y0, tr=tb, tier=tier, v=rng.uniform(30, 70), sw=rng.uniform(4, 9) * (1 if rng.random() < 0.5 else -1), sf=rng.uniform(0.35, 0.8), sp=rng.uniform(0, 6.3),
                         h0=215.0, s0=0.10, br=(rng.uniform(0.75, 0.95) if tier == 2 else rng.uniform(0.55, 0.8)), ph=rng.uniform(0, 6.3), tw=rng.uniform(2.0, 3.6), pk=(0.4, 4.0)))
        nb += 1
    # 227.68 の位置と速さ（IL-1 の絵の座標）
    for r in rows:
        x1, y1 = pos(r, T_J); x0, y0 = pos(r, T_J - 1 / 24)
        r['P0'] = np.array(s2_to_pic(x1, y1)); r['V0'] = (r['P0'] - np.array(s2_to_pic(x0, y0))) * 24
    # 置き場：星座 N_GROUP 個＋散る星
    sizes = [int(rng.integers(5, 9)) for _ in range(N_GROUP)]
    tg = C.constellations(rng, N_GROUP, sizes, dmin=float(os.environ.get('V16_DMIN', '0.13')), step=(9, 16))
    sizes = sizes[:len(set(g for _, _, g in tg))]
    tg += C.field_points(rng, len(rows) - len(tg), tg, dmin=12.0)
    tg = tg[:len(rows)]
    from scipy.optimize import linear_sum_assignment
    PP = np.array([r['P0'] + r['V0'] * 1.2 for r in rows]); TT = np.array([(a, b) for a, b, _ in tg])
    # 縦は順位をそろえる（予想の位置の縦の幅を置き場の縦の幅に写す）
    pz = (PP[:, 1] - PP[:, 1].min()) / max(1e-6, np.ptp(PP[:, 1])); tz = (TT[:, 1] - TT[:, 1].min()) / max(1e-6, np.ptp(TT[:, 1]))
    cost = ((PP[:, None, 0] - TT[None, :, 0]) * 480 / 270) ** 2 + (pz[:, None] - tz[None, :]) ** 2
    tier = np.array([r['tier'] for r in rows]); grp = np.array([g for _, _, g in tg])
    cost += np.where((tier[:, None] == 1) & (grp[None, :] >= 0), 0.6, 0.0)      # 星座は段 2・3 で作る
    cost += np.where((tier[:, None] == 3) & (grp[None, :] < 0), 0.3, 0.0)
    ri, ci = linear_sum_assignment(cost)
    ghue = [C.pick_hue(rng) for _ in range(N_GROUP)]
    for i, j in zip(ri, ci):
        r = rows[i]; r['T'] = TT[j]; r['grp'] = int(grp[j])
        if r['grp'] >= 0 and rng.random() < 0.8: r['ht'] = (ghue[r['grp']] + rng.normal(0, 14)) % 360
        else: r['ht'] = C.pick_hue(rng)
        r['st'] = {3: rng.uniform(0.50, 0.68), 2: rng.uniform(0.55, 0.78), 1: rng.uniform(0.32, 0.55)}[r['tier']]
        d = float(np.hypot((r['T'][0] - r['P0'][0]) * 480 / 270, r['T'][1] - r['P0'][1]))
        r['ta'] = float(min(234.4, max(231.4, T_J + 2.4 + 2.6 * d + rng.uniform(-0.4, 0.4))))
    ROWS[:] = rows
    SK.SPCOL = np.array([C.hsv(h, 0.18, 1.0) for h in range(0, 360, 30)]).astype(int)      # 崩れの粒：12 色相の淡い色
    SK.SPA['col'] = np.random.default_rng(1617).integers(0, 12, len(SK.SPA['tb']))
    nt = {k: int((tier == k).sum()) for k in (1, 2, 3)}
    print('LOG v16 rows', len(rows), 'tiers', nt, 'groups', sizes, 'band', nb, flush=True)

def pos(r, te):
    """色の星の 2S の画（960）の位置"""
    u = max(0.0, te - r['tr'])
    if r['kind'] == 'g':
        g = D.FIELD[7][r['gid']]; gx, gy = D.gpos(g, 7, r['tr']); x0 = gx + r['dx']; y0 = gy + D.dyf(r['tr']) + r['dy']
    else: x0, y0 = r['x0'], r['y0']
    x = x0 + r['sw'] * (math.sin(2 * math.pi * r['sf'] * u + r['sp']) - math.sin(r['sp']))
    y = y0 - r['v'] * u * (1 - 0.3 * min(1.0, u / 3.0)) + FOLLOW * (D.dyf(te) - D.dyf(r['tr']))
    return x, y
def colour(r, te):
    p = ss((te - r['tr'] - r['pk'][0]) / r['pk'][1])
    return C.hsv(C.hue_lerp(r['h0'], r['ht'], p), r['s0'] + (r['st'] - r['s0']) * p, 1.0)
def alpha(r, te):
    u = te - r['tr']
    if u <= 0: return 0.0
    a = ss(u / (0.083 if r['kind'] == 'g' else 0.35)) * r['br'] * (0.85 + 0.15 * math.sin(r['tw'] * te + r['ph']))
    return a * (0.85 + 0.15 * ss((te - 225.85) / 0.6))
def grow(r, te):
    if r['tier'] == 1: return 1.0
    u = te - r['tr']; return (1 + 0.35 * (1 - ss(u / 0.3))) * (1 + 0.25 * (1 - ss((te - 226.0) / 4.5)))

def colour_items(te):
    LM = SK.lyr_map(); its = []
    for r in ROWS:
        a = alpha(r, te)
        if a < 0.01: continue
        x, y = pos(r, te)
        if not (-12 * K < x < W + 12 * K and -12 * K < y < H + 12 * K): continue
        A = a * float(LM[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))])
        its.append((x, y, r['tier'], colour(r, te), A, grow(r, te)))
    return its
def draw_items(its, sc=2.0 * K, size=(H, W)):
    if not its: return Image.new('RGBA', (size[1], size[0]), (0, 0, 0, 0))
    x, y, tier, col, a, g = zip(*its)
    acc = C.stars_acc(size, x, y, tier, np.array(col), a, sc=sc, grow=g)
    return C.acc_rgba(C.halo(acc, sc))

_PLAN15B = B.plan
B.plan = plan16
B.colour_items = colour_items
B.draw_stars = lambda its, glow=None: draw_items(its)

def _init(src, out):
    B.OUT = out; D.init(src, out)
    if not B._P: plan16(); B._P.append(1)
if __name__ == '__main__':
    out = sys.argv[1]; f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (529, 723)
    assert not os.path.exists(out) or os.environ.get('V16_ADD'), out
    os.makedirs(out, exist_ok=True); os.makedirs(out + '_480', exist_ok=True)
    src = ROOT + '/out/work/sabi_conte/s2v9c/conte'
    import multiprocessing as mp
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=_init, initargs=(src, out)) as pool:
        n = sum(1 for _ in pool.imap(B.render, range(f0, f1 + 1), chunksize=2))
    print('LOG frames', n, flush=True)
