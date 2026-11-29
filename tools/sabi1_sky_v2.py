"""[1S 空 v2 11-26] 入り（99.36〜102）の 2 案。tools/sabi1_sky_v1.py（空を 2S・3S にそろえた 1S）を読み込み、入りだけ変える（元は変えない）。計画 docs/sabi1_sky_unify_plan_v2.md
作者 11-26（v1 の試作を見て）：「なんか後ろで文字が落ちてて変。うえに登らせるならそこも整理したい。どちらにするか決められないからこれも見せて」
  後ろで落ちている字＝背景の句（前の曲の句、tools/sabi_2d.py の draw_bg_phrases ← sb_v7_panels.bg_phrases。画に固定の 25 句が 98.8 から 31/51/78px/秒で落ち続け、99.36 から見え始める）
  両案とも：背景の句は入りでは出さず、101.6〜102.4 で現れる（叩きつけの「歌えよ！」が消えて、空が落ち着いてから。昇る物と落ちる物を同時に出さない）
  S1K_ENTRY=A 昇って着く：Bメロで昇った彩り（立ち上る箔、〜99.70）の続きとして、台帳の星が 99.70〜100.5 に画の下から昇って自分の位置に着く。
     昇る間は灯った星と同じ描き方（琥珀＋藤）で、着く間際に冷めて白い星になる。全部「よ！」（100.58）までに着き、「よ！」で一部が琥珀に灯る。帯は 100.0〜100.6 で現れる（動かさない）。昇るのは 3S と同じ選びの星だけ
  S1K_ENTRY=B 地と一緒に現れる：v1 のまま（99.36〜99.70 で地と星と帯が一緒に現れる）
usage: v1 と同じ環境で S1K_ENTRY=A|B S1K_OUT=<dir> uv run --with pillow --with numpy --with scipy python3 tools/sabi1_sky_v2.py f,f,..|a:b"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
import sabi1_sky_v1 as K
S = K.S; PS = K.PS; V22 = K.V22; W, H, SC = K.W, K.H, K.SC
ENTRY = os.environ.get('S1K_ENTRY', 'A')
T_PH, D_PH = 101.6, 0.8          # 背景の句が現れる
def ph_k(t): return S._ss((t - T_PH) / D_PH)

# ---- 背景の句：入りでは出さない
_dbp0 = S.draw_bg_phrases
def draw_bg_phrases(img, t, recs, avoid=None, keep_out=(), alpha_k=1.0, peeled=None, fall=None):
    k = ph_k(t)
    if k <= 0.003: return
    return _dbp0(img, t, recs, avoid=avoid, keep_out=keep_out, alpha_k=alpha_k * k, peeled=peeled, fall=fall)
S.draw_bg_phrases = draw_bg_phrases

# ---- A：星が下から昇って着く
_rr = np.random.default_rng(9970)
T_LAND = 100.58                                                  # 全部「よ！」までに着く
TA = 99.70 + 0.55 * _rr.uniform(0, 1, PS.NST) ** 0.8          # 昇り始め（99.70〜100.25）
DU = np.minimum(_rr.uniform(0.40, 0.65, PS.NST), T_LAND - TA)   # 昇る長さ
RISE = _rr.uniform(70, 150, PS.NST) * SC / 2                    # 昇る高さ（960 で 70〜150px、真上へだけ）
_bw = np.exp(-((PS.STARV @ K.POLE2) / 0.07) ** 2 / 2)
KEEP = (_bw > 0.35) | (PS.TIER >= 3) | ((PS.PICK * 7.3) % 1.0 < 0.15)      # 3S と同じ選び（昇るのはこの星だけ）
def rise_state(t):
    u = np.clip((t - TA) / DU, 0, 1)
    e = 1 - (1 - u) ** 3                                       # 着く時に緩む
    return u, e
def band_in(t): return S._ss((t - 100.0) / 0.6)

_proj0 = PS.project
def sky_stars(cam, t, lit, gain=1.0):
    if ENTRY != 'A' or t >= T_LAND: return _sky0(cam, t, lit, gain)
    u, e = rise_state(t)
    def proj(V, cam_, W_, H_):
        x, y, ok = _proj0(V, cam_, W_, H_)
        if V is PS.STARV:
            y = y + RISE * (1 - e)
            ok = ok & (u > 0)
        return x, y, ok
    PS.project = proj
    bk0 = K.band_k; rank0 = PS.RANK; stbr0 = PS.STBR
    K.band_k = lambda t_: bk0(t_) * band_in(t_)
    try:
        # 昇る間は灯った星と同じ描き方（琥珀＋藤、にじみ）＝剥がれた彩り。着く間際に冷めて白い星になる
        Lr = np.where(KEEP & (u > 0), (1 - e) ** 0.5, 0.0)
        PS.RANK = np.where(Lr > 0, -0.06 * Lr, rank0)            # lit は 0（よ！の前）なので、灯る量 L ＝ Lr
        PS.STBR = stbr0 * np.clip(u / 0.2, 0, 1)
        return _sky0(cam, t, lit, gain)
    finally:
        PS.project = _proj0; K.band_k = bk0; PS.RANK = rank0; PS.STBR = stbr0
_sky0 = K.sky_stars
K.sky_stars = sky_stars

# A では 99.70 より前の溶かし（Bメロの地 → 新しい地）に星を入れない（星は 99.70 から昇る）
_sk0 = K.star_k
def star_k(t): return 0.0 if (ENTRY == 'A' and t < 99.70) else _sk0(t)
K.star_k = star_k

if __name__ == '__main__':
    outf = os.environ['S1K_OUT']; os.makedirs(outf, exist_ok=True)
    a = sys.argv[1]
    fs = list(range(*[int(v) for v in a.split(':')])) if ':' in a else [int(v) for v in a.split(',')]
    fs = [f for f in fs if not os.path.exists(f'{outf}/f_{f:04d}.png')]
    from multiprocessing import Pool
    with Pool(int(os.environ.get('NPROC', '8')), initializer=V22.init, initargs=(outf,)) as pool:
        for x in pool.imap_unordered(V22.render_one, fs): print('done', x, flush=True)
