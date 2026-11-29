"""[r1080 11-27] 間奏2 の空に小さな字の星をたくさん足す包み。元は変えない（tools/r1080/il2_gs_r_s2gc.py をそのまま走らせ、読み込みの途中で差し替える）。
作者 11-27：「間奏の文字の空、星の文字が少なくない？もっと小さいやつちりばめられたい。」
足す物：
  - 今の星（IL.STARS・天球の SV・受け継いだ 2S の色の星・近くの字の星）は 1 つも変えない（乱数も今の init の後で別の種から引く）。
  - 足す星は同じ天球の向き（IL.SD と同じ座標）に置く＝カメラと一緒に正しく流れる。上半球（v[1]≥−0.05）に一様。
    234.8 の見え方の枠の中の物は IL-1 の絵の座標（xs, ys）も持ち、IL-1 では今の上の夜空の星と同じく 228.6〜233.6 に灯る（ta）。
    枠の外の物は今の天球の星と同じく ta＝0（天球に入った所から見えている）。
  - 消え方：天球の式そのまま（247.06 から外→中へ 0.9 秒ずらし、彩度 0.3 秒、暗く 1.18 秒）。またたきも同じ式（SF・SPH）。
  - 色：今の天球の星と同じ（il2_v17 の星の色味 sabi2_v17_2d.pick_tint：青白・白・黄白・淡い橙）。彩度の掛け sat_k・desat もそのまま。
  - 大きさ：字の星 S の段に小さい段を足す。段 0＝2.5px、段 4＝3.25px（480 幅。stars_acc の下限 3px があるので 480 ではどちらも 3px、1080 は 10/13px）。
    ほかに今の段 1（4px）・段 2（6px）を少し混ぜる。明るさは暗め（段 1 と同じ幅の明るさ F^0.6 を小さい段ほど下げる）。
  - 混み：今の星（帯の星を除く）から IL2X_DEX rad 以内、足す星どうし IL2X_DIN rad 以内は捨てる（字が重なって読めない塊にしない）。帯の中は IL2X_BANDK の割合だけ残す。
  - 後ろ頭は her3 で星の上に重なる（今と同じ）ので、星は頭の後ろ。
env：IL2X_PRESET（p1 既定／p0／p2）、IL2X_N（上半球に置く候補の数。0 で足さない＝差し替えの道は通る：今と同じ画素になること）、IL2X_SEED（既定 2711）、
     IL2X_MIX（段 0,4,1,2 の割合）、IL2X_AMP（明るさの掛け）、IL2X_GSEP（同じ字を避ける角）、IL2X_DEX（0.010）、IL2X_DIN（0.007）、IL2X_BANDK（0.5）
     IL2X=0 で差し替えそのものをしない。
usage: il2_gs_r.py と同じ（IL2R_W／IL2R_H／IL2_BACK／NPROC／IL2R_LIST、引数 OUT N0 N1）"""
import os, sys, math, runpy, importlib.abc, importlib.util
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/r1080')
import numpy as np

ON = os.environ.get('IL2X', '1') == '1'
# 設計の版（out/conte/il2_stars_more/design/design.md）。p0＝最初の 480 の通しの試し（out/work/r1080/il2stars_v1、IL2X_N=10000 IL2X_AMP=1.4 で描いた物）。
#   p1（既定）＝設計案：1080 の見本で段 2（24px）の足し星が今の目立つ字と張り合ったので段 2 をやめ、小さい段を少し明るく。字は近くで同じ字が並ばないように選ぶ
PRESET = os.environ.get('IL2X_PRESET', 'p1')
_P = dict(p0=dict(N='6000', MIX='0.55,0.25,0.15,0.05', AMP='1.0', RNG={0: (0.22, 0.50), 4: (0.28, 0.60), 1: (0.30, 0.70), 2: (0.55, 0.85)}, GSEP=0.0),
          p1=dict(N='10000', MIX='0.6,0.3,0.1,0', AMP='1.0', RNG={0: (0.40, 0.75), 4: (0.45, 0.80), 1: (0.40, 0.70), 2: (0.55, 0.85)}, GSEP=0.04),
          # p2（レビューを受けて）：数を約 2/3、段 4（13px）を主に、段 0 を 3.0px（12px）へ上げて減らす、天の川の帯の上は 1/4 に
          p2=dict(N='7000', MIX='0.35,0.55,0.10,0', AMP='1.0', RNG={0: (0.40, 0.75), 4: (0.45, 0.80), 1: (0.40, 0.70), 2: (0.55, 0.85)}, GSEP=0.04, S0=3.0, BANDK='0.25'))[PRESET]
NX = int(os.environ.get('IL2X_N', _P['N']))
SEED = int(os.environ.get('IL2X_SEED', '2711'))
MIX = [float(v) for v in os.environ.get('IL2X_MIX', _P['MIX']).split(',')]
AMPK = float(os.environ.get('IL2X_AMP', _P['AMP']))
GSEP = float(os.environ.get('IL2X_GSEP', _P['GSEP']))      # この角（rad）の中に同じ字を置かない（0 で字は番号の hash＝p0）
DEX = float(os.environ.get('IL2X_DEX', '0.010')); DIN = float(os.environ.get('IL2X_DIN', '0.007')); BANDK = float(os.environ.get('IL2X_BANDK', _P.get('BANDK', '0.5')))
TIERS = (0, 4, 1, 2)
NEW_SIZES = {0: _P.get('S0', 2.5), 4: 3.25}      # 480 幅の px（字の星 S の 4/6/8 の下）
NEW_GAIN = {0: 0.71, 4: 0.71}
AMP_RANGE = _P['RNG']

X = {}          # 足す星の台帳
IL_POOL = [None]; IL_GIDX = [None]
CTX = ['']      # 'il1'／'sph'：('s', j) の j が STARS の番号か SV の番号か

def build(IL, V, S17):
    """足す星を決める（今の星の乱数には触らない）"""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(SEED)
    v = rng.standard_normal((NX * 2 + 10, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); v = v[v[:, 1] >= -0.05][:NX]
    # 帯（v15 の天の川 BN）の中は間引く
    bk = v @ IL.BN; keep = ~((np.abs(bk) < 0.12) & (rng.random(len(v)) > BANDK)); v = v[keep]
    # 今の星（帯を除く）・受け継いだ星の近くは捨てる
    R = V._R; ex = np.concatenate([IL.SD[R['use'] & ~R['band']], R['dI']])
    if len(v):
        d, _ = cKDTree(ex).query(v); v = v[d > DEX]
    # 足す星どうし：近い対の片方を捨てる
    if len(v):
        drop = set(j for i, j in cKDTree(v).query_pairs(DIN)); v = v[[i for i in range(len(v)) if i not in drop]]
    n = len(v)
    p = np.array(MIX) / sum(MIX); tier = np.array(TIERS)[rng.choice(len(TIERS), n, p=p)]
    amp = np.array([rng.uniform(*AMP_RANGE[int(t)]) for t in tier]) * AMPK; amp = np.minimum(amp, 1.0)
    rgb = np.array([S17.pick_tint(rng) for _ in range(n)]).reshape(-1, 3)
    f = rng.uniform(0.2, 0.8, n); ph = rng.uniform(0, 6.3, n)
    # 234.8 の枠の中か（IL-1 の絵の座標）
    c = v @ IL.R0; inf = c[:, 2] > 0.05
    xs = np.where(inf, (IL.W / 2 + IL.FOC * c[:, 0] / np.maximum(c[:, 2], 1e-3)) / IL.W, -9)
    ys = np.where(inf, (IL.H / 2 - IL.FOC * c[:, 1] / np.maximum(c[:, 2], 1e-3)) / IL.H, -9)
    inf &= (xs > -8 * IL.K / IL.W) & (xs < 1 + 8 * IL.K / IL.W) & (ys > -8 * IL.K / IL.H) & (ys < 1 + 8 * IL.K / IL.H)
    ta = np.where(inf, 228.6 + 5.0 * rng.random(n), 0.0)
    X.update(v=v, tier=tier, amp=amp, rgb=rgb, f=f, ph=ph, inf=inf, xs=xs, ys=ys, ta=ta, n=n, gi=None)
    if GSEP > 0 and n:      # 字：近く（GSEP の中）の足し星・今の星と同じ字にしない（「不不不」のような並びを避ける）
        npool = len(IL_POOL[0]); gi = np.full(n, -1); tv = cKDTree(v); te = cKDTree(ex)
        exg = np.array([IL_GIDX[0](('s', int(i))) for i in np.where(R['use'] & ~R['band'])[0]] + [IL_GIDX[0](('r', j)) for j in range(len(R['dI']))])
        for e in range(n):
            bad = set(int(gi[j]) for j in tv.query_ball_point(v[e], GSEP) if gi[j] >= 0) | set(int(exg[j]) for j in te.query_ball_point(v[e], GSEP))
            cand = [k for k in range(npool) if k not in bad] or list(range(npool))
            gi[e] = cand[int(rng.integers(0, len(cand)))]
        X['gi'] = gi

def apply(IL, V, C, G):
    """init18 の後で：天球の配列と IL-1 の星の表の後ろに足す"""
    import sabi2_v17_2d as S17
    build(IL, V, S17); R = V._R; n = X['n']
    X['nsv0'] = len(IL.SD); X['nst0'] = len(IL.STARS)
    IL.SD = np.concatenate([IL.SD, X['v'].reshape(-1, 3)]); IL.SB = np.concatenate([IL.SB, X['amp']])
    IL.SF = np.concatenate([IL.SF, X['f']]); IL.SPH = np.concatenate([IL.SPH, X['ph']])
    IL.STA = np.concatenate([IL.STA, X['ta']]); IL.SGL = np.concatenate([IL.SGL, np.zeros(n, bool)])
    R['use'] = np.concatenate([R['use'], np.ones(n, bool)]); R['band'] = np.concatenate([R['band'], np.zeros(n, bool)])
    R['gly'] = np.concatenate([R['gly'], np.zeros(n, bool)]); R['chs'] = list(R['chs']) + [None] * n
    R['tier'] = np.concatenate([R['tier'], X['tier']]).astype(R['tier'].dtype); R['rgb'] = np.concatenate([R['rgb'], X['rgb']])
    R['bmul'] = np.concatenate([R['bmul'], np.ones(n)])
    X['il1'] = {}
    for e in np.where(X['inf'])[0]:
        X['il1'][len(IL.STARS)] = int(e); R['keep'].append(len(IL.STARS))
        IL.STARS.append(dict(x=float(X['xs'][e]), y=float(X['ys'][e]), ta=float(X['ta'][e]), gly=False, b=float(X['amp'][e]), f=float(X['f'][e]),
                             ph=float(X['ph'][e]), tier=int(X['tier'][e]), rgb=X['rgb'][e], s=1.0, ch='', rot=0.0, extra=True))
    # 段 0・4 の大きさ・明るさ
    for k_, v_ in NEW_SIZES.items(): G['SIZES'][k_] = v_
    for k_, v_ in NEW_GAIN.items(): C.GAIN[k_] = v_
    print('LOG il2x extra stars', n, 'in IL-1 frame', int(X['inf'].sum()), 'tiers', {int(t): int((X['tier'] == t).sum()) for t in TIERS}, flush=True)

def patch(V18):
    V = V18.V; IL = V.IL; C = sys.modules['il2c_v16_common']; G = C.stars_acc.__globals__
    assert 'gidx' in G and 'SIZES' in G, 'stars_acc が字の星（il2_gs_r.stars_acc_glyph）でない'
    _gidx = G['gidx']; POOL = G['POOL']
    def gidx(key):
        kind, j = key; j = int(j)
        if kind == 's' and X.get('n'):
            e = X['il1'].get(j) if CTX[0] == 'il1' else (j - X['nsv0'] if j >= X['nsv0'] else None)
            if e is not None: return int(X['gi'][e]) if X.get('gi') is not None else ((e * 2654435761 + 53 * 97531) & 0xffffffff) % len(POOL)
        return _gidx(key)
    IL_POOL[0] = POOL; IL_GIDX[0] = _gidx
    G['gidx'] = gidx
    _init18 = V18.init18; _done = []
    def init18():
        _init18()
        if not _done: apply(IL, V, C, G); _done.append(1)
    V18.init18 = init18
    _il1, _sph = V.il1_16, V.sky3d16
    def il1_16(t):
        CTX[0] = 'il1'
        try: return _il1(t)
        finally: CTX[0] = ''
    def sky3d16(t):
        CTX[0] = 'sph'
        try: return _sph(t)
        finally: CTX[0] = ''
    V.il1_16 = il1_16; V.sky3d16 = sky3d16
    print('LOG il2x patched', 'N', NX, 'seed', SEED, 'mix', MIX, flush=True)

class _Hook(importlib.abc.MetaPathFinder):
    """il2_gs_r.py が il2_v18 を読んだ直後に差し替える（C.stars_acc の字への差し替えより後でなければならないので、先に読まない）"""
    def find_spec(self, name, path, target=None):
        if name != 'il2_v18': return None
        sys.meta_path.remove(self)
        spec = importlib.util.find_spec(name); ld = spec.loader; _ex = ld.exec_module
        def exec_module(mod):
            _ex(mod); patch(mod)
        ld.exec_module = exec_module
        return spec
if ON: sys.meta_path.insert(0, _Hook())

if __name__ == '__main__':
    sys.argv = [ROOT + '/tools/r1080/il2_gs_r_s2gc.py'] + sys.argv[1:]
    runpy.run_path(sys.argv[0], run_name='__main__')
