"""[r1080 11-26 T10] tools/sabi2_v17_2d.py の解像度の倍率つきの写し（元は変えない）。2S カット 7（tools/r1080/s2_c7_r.py）で使う。
W,H は tools/r1080/s2r_common.py（S2R_W／S2R_H、既定 960×540）、画素の値は K＝W/960 倍。K＝1 なら元と同じ画素。
倍率を掛けた所：崩れの粒・歌詞の粒の点の σ（0.45＋0.18·sz、1.1）・光輪 C.halo の sc（2.0）・画の外の判定 5。
--- 以下、元の説明 ---
[v17 11-24] 2S カット 7（219.6〜227.71）。tools/sabi2_v16_2d.py の上に重ねる（元は触らない）。
作者 11-24（v16）：「色はつかないならむしろ星空とわかる感じでいいよ、なんか今の絵はわざとらしい。それと、文字がうえに昇る時なんで左右に揺らすの？？
  気泡ではないんだから不必要に横に揺らさない。理由ないでしょあれ」
変えた所：
  1. 昇る物の横の揺れを全部やめる：色の星（sw＝0）、崩れの粒（横の流れ vx・揺れ sw_a＝0）、歌詞の粒（「う」などの白い粒、sin の揺れ）。まっすぐ昇る。
     並びがそろわないのは昇る速さの差（±40%）だけで崩す。昇りながら遅くなるのはそのまま。
  2. 色の星の行き先：星座の置き場をやめ、同じ x のまま上へ、でたらめな高さで止まる（間奏 tools/il2_v17.py が受け継ぐ）。
  3. 星の色：剥がれた時の声の色から、星の色味（青白・白・黄白・淡い橙。彩度 0.2 以下）へ 3.5 秒で抜ける。
  4. 明るさ：本物の星の数え方（明るさが 2.512 倍で数は約 1/3、N(>F) ∝ F^-1.25）で 1 粒ずつ決める。暗い星が多く、明るい星は少ない。
  5. 点は丸く（ガウスの点）。崩れの粒・歌詞の粒の四角をやめる。
  uv run --with pillow --with numpy --with scipy python3 tools/sabi2_v17_2d.py OUT_DIR [F0 F1]"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image
sys.path.insert(0, ROOT + '/tools/r1080')
import sabi2_v16_2d_r as S16
sys.modules['sabi2_v16_2d'] = S16
from s2r_common import K
import il2c_v16_common as C
D = S16.D; SK = S16.SK; B = S16.B
W, H = D.W, D.H
ss = D.ss
T_J = S16.T_J
# 星の色味（480 で色が残らない前提の、ごく淡い色）と割合
TINTS = [((205, 220, 255), 0.30), ((240, 244, 255), 0.35), ((255, 244, 222), 0.25), ((255, 228, 198), 0.10)]
def pick_tint(rng):
    w = np.array([p for _, p in TINTS]); return np.array(TINTS[int(rng.choice(len(TINTS), p=w / w.sum()))][0], float)
# 明るさ：N(>F) ∝ F^-SLOPE（輝星表で 4 等まで約 500、5 等まで 1600、6 等まで 5000＝1 等で約 3.1 倍 → 0.5 等級あたり、F で 1.25）
SLOPE, FMIN = 1.25, 0.08
def pick_flux(rng, n=None): return FMIN * rng.random(n) ** (-1 / SLOPE)
def flux_tier(F): return np.where(F >= 2.0, 3, np.where(F >= 0.6, 2, 1))
def flux_amp(F): return np.minimum(1.0, F ** 0.6)      # 画の明るさは F^0.6（写真・目の圧縮。sRGB のガンマ 1/2.2 より穏やか）

def plan17():
    _PLAN16()
    rng = np.random.default_rng(1717)
    for r in S16.ROWS:
        r['sw'] = 0.0
        F = float(pick_flux(rng)); r['F'] = F; r['tier'] = int(flux_tier(np.array([F]))[0]); r['br'] = float(flux_amp(F)) * rng.uniform(0.9, 1.0)
        tint = pick_tint(rng); h, s, _ = C.rgb_hue(tint); r['ht'] = h; r['st'] = s; r['tint'] = tint
        x1, y1 = S16.pos(r, T_J); x0, y0 = S16.pos(r, T_J - 1 / 24)
        r['P0'] = np.array(S16.s2_to_pic(x1, y1)); r['V0'] = (r['P0'] - np.array(S16.s2_to_pic(x0, y0))) * 24
        # 行き先：同じ x、今より上のでたらめな高さ（昇る向きのまま止まる）
        top = max(0.04, r['P0'][1] - 0.05); ty = rng.uniform(0.04, min(0.96, top)) if top > 0.06 else r['P0'][1]
        r['T'] = np.array([r['P0'][0], ty]); r['grp'] = -1
        dist = r['P0'][1] - ty; vup = max(1e-3, -r['V0'][1])
        Dt = min(3.0 * dist / vup, 234.4 - T_J) if dist > 1e-3 else 1.0      # エルミートが行き過ぎない長さ（初めの速さ ≤ 平均の 3 倍）
        r['ta'] = float(T_J + max(1.0, Dt))
    # 崩れの粒：横の流れ・揺れをやめる。色は星の色味
    SK.SPA['vx'] = SK.SPA['vx'] * 0; SK.SPA['sw_a'] = SK.SPA['sw_a'] * 0
    SK.SPCOL = np.array([t for t, _ in TINTS]).astype(int); SK.SPA['col'] = np.random.default_rng(1718).choice(4, len(SK.SPA['tb']), p=[0.3, 0.35, 0.25, 0.1])
    nt = {k: sum(1 for r in S16.ROWS if r['tier'] == k) for k in (1, 2, 3)}
    print('LOG v17 rows', len(S16.ROWS), 'tiers', nt, flush=True)
_PLAN16 = S16.plan16
S16.plan16 = plan17

def spill_points(t, te, cn, dy):
    """崩れの粒を丸い点で（位置・濃さは v15 と同じ。横の揺れなし）"""
    if cn != 7 or SK.SPA is None or te < 220.8: return None
    x, y, a = SK.frag_screen(te, dy); u = te - SK.SPA['tb']
    ok = (a > 0.02) & (x > -5 * K) & (x < W + 5 * K) & (y > -5 * K) & (y < H + 5 * K) & (u > 0) & ((np.arange(len(x)) % 5) < 3)
    if not ok.any(): return None
    LM = SK.lyr_map(); X, Y = x[ok], y[ok]
    A = a[ok] * 0.55 * (1 - 0.45 * ss((te - 226.6) / 1.1)) * LM[np.clip(Y.astype(int), 0, H - 1), np.clip(X.astype(int), 0, W - 1)]
    col = SK.SPCOL[SK.SPA['col'][ok]].astype(float)
    acc = np.zeros((H, W, 3)); C.splat(acc, X, Y, col * (A * 0.9)[:, None], (0.45 + 0.18 * SK.SPA['sz'][ok]) * K)
    return C.acc_rgba(C.halo(acc, 2.0 * K))
SK.spill_points = spill_points
def lyric_motes(te):
    """歌詞の白い粒：まっすぐ昇る丸い点"""
    X = []; Y = []; A = []
    for r in D.LMOTE:
        u = te - r['tb']
        if u <= 0 or u > r['life']: continue
        X.append(r['x']); Y.append(r['y'] - r['v'] * u * (1 - 0.25 * min(1.0, u / r['life'])))
        A.append(0.92 * ss(u / 0.2) * (1 - ss((u - 0.6 * r['life']) / (0.4 * r['life']))))
    if not X: return None
    acc = np.zeros((H, W, 3)); C.splat(acc, np.array(X), np.array(Y), np.array([(240, 246, 255)] * len(X), float) * np.array(A)[:, None] * 1.4, np.full(len(X), 1.1 * K))
    return C.acc_rgba(C.halo(acc, 2.0 * K))
D.lyric_motes = lyric_motes

def colour(r, te): return S16.colour(r, te)
_init = S16._init
if __name__ == '__main__':
    out = sys.argv[1]; f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (529, 723)
    assert not os.path.exists(out) or os.environ.get('V17_ADD'), out
    os.makedirs(out, exist_ok=True); os.makedirs(out + '_480', exist_ok=True)
    src = ROOT + '/out/work/sabi_conte/s2v9c/conte'
    import multiprocessing as mp
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=_init, initargs=(src, out)) as pool:
        n = sum(1 for _ in pool.imap(B.render, range(f0, f1 + 1), chunksize=2))
    print('LOG frames', n, flush=True)
