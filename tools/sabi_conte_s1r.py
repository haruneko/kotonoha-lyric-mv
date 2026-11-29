"""（s1r 11-26：1 番サビの 1080 の描き直し用。tools/sabi_conte.py の複製＋cfg を 4 つ足しただけ。渡さなければ sabi_conte.py と同じ画）
  step＝{segs: [[f_a, f_b, n], …]}：体・顔・口をコマ打ち（f_a〜f_b−1 を n コマに 1 回、基準は f_a）。物理は phys_filter で滑らかな体のまま流して焼いた後なので毎コマ。カメラも毎コマ
        （tools/sabi_conte_s2v10.py の step と同じ作り。目は ctl_look と頭が打たれるので一緒に打たれる）
  cam_smooth＝[[カット番号, f_a, f_b], …]：そのカットのカメラの位置・向きを f_a〜f_b の間だけ 3 次の Hermite で置き直す（端の値と f_b の後の速さは今のまま、行き過ぎて戻る跳ねを消す）
  lip_mix＝{mbp_depth, mbp_pre, mbp_post}：口の母音の替わり目で二つの山を max で重ねず、重みの和が 1 を超えたら割って混ぜる（2S v9 の norm と同じ）。
        m・b・p の子音は 1 コマ 0 に落とす代わりに、音の頭の前後を滑らかに mbp_depth だけ細める
  render_frames＝[f, …]：検算用。このコマだけ描く（proj_anim.json は range の全コマ）
"""
"""サビ（98.8〜129.5 秒）の動くコンテ。一続きの芝居を 1 本作り、複数のカメラでつなぐ（つながりのカット割り）。Blender の Python で実行。
走らせ方は tools/sabi_conte.sh。

作り（作者 11-13「IK 使わないでボーン動かすのやめなさい」に沿う）：
  - 腕：Blender 標準の IK 拘束（ひじ に付け、chain 3＝ひじ・腕捩・腕。腕捩は IK でロック）。手首の目標と、ひじの向きの目標（pole）を空オブジェクトで置いて動かす。
  - 手の向き：手の目標の空オブジェクトの向きから、前腕まわりのねじりを 手捩 へ、残り（曲げ・反り）を 手首 へ配る（ベイクのとき）。
    手のひらの返しは「pole を回して上腕ごと回す」＋「手捩で前腕をねじる」で出す（手首だけで返さない）。
  - 胴・頭：空オブジェクト（胸・頭の向きの操作子）からの Copy Rotation（上半身 0.45／上半身2 1.0、首 0.35／頭 1.0）。足は PMX の足 IK のまま（床に固定）、重心は センター。
  - 指：同梱の握り具合のプリセット（tools/m2_rig.py の hand）を時刻で混ぜる。表情・口はモーフ。
  - 全部の目標は下の PERF（曲の秒のキー）から毎コマ値を出して空オブジェクトにキーを打つ。区間ごとに緩急（cubic-bezier）を変える：予備動作・行き過ぎ・遅れ（pole は手より 2 コマ、指は 3 コマ遅れる）。
  - 最後に骨へベイク（IK の解いた結果を回転キーにする）→ .vmd 書き出し。ベイク前の .blend（拘束が生きている）も保存する。
cfg: mode = 'stills'（stills=[秒…] を cams で描く） | 'anim'（conte と wide を連番で描く） | 'build'（.blend と .vmd だけ）
     phys（髪・リボンの物理、既定 True）, out（Windows のフォルダ）, samples"""
import sys, json, os, math
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy
from mathutils import Vector, Matrix, Quaternion
import bl_common as C, toon as T, mmd_pose as P, m2_rig as RG

FPS = 24
TS = 96.8                     # 1 コマ目の曲の秒（98.8 の前に 2 秒、物理を落ち着かせる）
TA, TB = 98.8, 129.5
def fr(t): return int(round((t - TS) * FPS)) + 1
def tf(f): return TS + (f - 1) / FPS
FA, FB = fr(TA), fr(TB) - 1
OUT = cfg.get('out', '.')

# ============================================================ 芝居（ここを直せば振りが変わる） ============================================================
# 座標は「胸の座標」：両肩の中点（素の姿勢）が原点、+X＝本人の左、−Y＝正面、+Z＝上（m）。目標はすべて上半身2 に付いて一緒に動く。
# 手：p＝手首の位置、f＝指の向き、n＝手のひらの向き、pole＝ひじを出す向き。h＝指のプリセット名。
# キー：(秒, 値, 緩急)。緩急はそのキーへ向かう区間の掛け方（EASE を参照）。
EASE = {'io': (0.42, 0.0, 0.58, 1.0),        # 対称の出入り（控えめに使う）
        'soft': (0.30, 0.05, 0.20, 1.0),     # 早めに動き出して長く収まる
        'out': (0.12, 0.55, 0.25, 1.0),      # 強く出て、ゆっくり止まる（押し出し）
        'in': (0.55, 0.0, 0.80, 0.55),       # ため → 加速（引き・予備動作）
        'over': (0.25, 0.0, 0.20, 1.10),     # 少し行き過ぎて戻る
        'lin': (0.33, 0.33, 0.67, 0.67),
        'slow': (0.50, 0.0, 0.40, 1.0)}

def H(p, f, n, pole, h=None): return dict(p=p, f=f, n=n, pole=pole, h=h)
# --- 左手：胸の前で拳（握る）→ 最後に開いて胸に当てる
_fl = tuple(Vector((-0.42, -0.22, 0.80)).normalized())
L_FIST = H(tuple(Vector((0.0, -0.172, -0.080)) - Vector(_fl) * 0.050), _fl, (-0.22, 0.92, -0.25), (1.0, 0.35, -0.75), 'FIST')
L_FIST2 = H((0.012, -0.150, -0.110), _fl, (-0.22, 0.92, -0.25), (1.0, 0.40, -0.70), 'FIST')
L_FLAT = H((0.040, -0.150, -0.150), (-0.70, -0.10, 0.70), (-0.20, 0.95, -0.20), (1.0, 0.45, -0.55), 'FLAT')
# --- 右手
_fr = tuple(Vector((0.42, -0.22, 0.80)).normalized())
R_WRAP = H(tuple(Vector((-0.004, -0.224, -0.076)) - Vector(_fr) * 0.046), _fr, (0.22, 0.92, -0.25), (-1.0, 0.35, -0.75), 'WRAP')
R_REL1 = H((-0.060, -0.230, -0.140), (0.30, -0.30, 0.90), (0.35, 0.90, -0.10), (-1.0, 0.40, -0.70), 'OPENREL')
R_REL2 = H((-0.140, -0.170, -0.300), (0.05, -0.35, -0.94), (0.85, 0.45, 0.0), (-0.6, 0.9, -0.4), 'RELAX')
R_DOWN = H((-0.200, -0.080, -0.420), (-0.12, -0.18, -0.97), (0.90, 0.40, 0.0), (-0.4, 1.0, -0.2), 'RELAX')
R_DIP = H((-0.205, -0.070, -0.432), (-0.12, -0.15, -0.97), (0.90, 0.40, 0.0), (-0.4, 1.0, -0.2), 'RELAX')
R_MIDR = H((-0.175, -0.210, -0.300), (0.05, -0.75, -0.65), (0.85, 0.10, 0.50), (-0.55, 0.60, -1.0), 'OPEN')
R_RISE = H((-0.140, -0.290, -0.175), (0.18, -0.90, 0.22), (0.72, 0.0, 0.68), (-0.55, 0.45, -1.0), 'OPEN')
R_FWD1 = H((-0.150, -0.325, -0.160), (0.15, -0.92, 0.25), (0.62, 0.0, 0.78), (-0.55, 0.45, -1.0), 'OPEN')
R_ANTI = H((-0.142, -0.292, -0.170), (0.15, -0.88, 0.40), (0.60, -0.05, 0.80), (-0.55, 0.45, -1.0), 'OPEN')
R_PUSH = H((-0.160, -0.395, -0.115), (0.08, -0.97, 0.18), (0.45, 0.0, 0.89), (-0.50, 0.35, -1.0), 'OPENW')
R_PUSH2 = H((-0.162, -0.402, -0.118), (0.08, -0.97, 0.18), (0.45, 0.0, 0.89), (-0.50, 0.35, -1.0), 'OPENW')
# さらさら：胸の高さのまま手のひらを返し（pole でひじを外へ＝上腕ごと内へ回す＋手捩）、前へ伸ばして追う（前傾とひねりで肩も出る）。画面では右（正面側）へ
R_SARA1 = H((-0.163, -0.415, -0.105), (-0.05, -0.98, -0.12), (0.10, -0.12, -0.99), (-1.0, 0.15, 0.25), 'SPREAD')
R_SARA1b = H((-0.165, -0.413, -0.115), (-0.05, -0.97, -0.20), (0.08, -0.20, -0.97), (-1.0, 0.15, 0.25), 'SPREAD')
R_SARA2 = H((-0.165, -0.425, -0.100), (-0.05, -0.97, -0.20), (0.05, -0.25, -0.96), (-1.0, 0.10, 0.30), 'SPREAD')
R_SARA3 = H((-0.165, -0.430, -0.105), (-0.05, -0.97, -0.22), (0.05, -0.28, -0.95), (-1.0, 0.10, 0.30), 'SPREAD')
R_DROP = H((-0.170, -0.395, -0.160), (-0.05, -0.88, -0.47), (0.10, -0.45, -0.89), (-1.0, 0.20, 0.10), 'LOST')
R_BACK = H((-0.130, -0.290, -0.170), (0.40, -0.60, 0.60), (0.55, 0.65, -0.30), (-0.9, 0.40, -0.6), 'RELAX')
R_CHEST = H((-0.050, -0.205, -0.175), (0.62, -0.05, 0.78), (0.20, 0.95, -0.20), (-1.0, 0.35, -0.65), 'FLAT')

PERF = dict(
    handR=[(TS, R_WRAP, 'io'), (99.00, R_WRAP, 'io'), (99.55, R_REL1, 'soft'), (100.20, R_REL2, 'lin'), (101.10, R_DOWN, 'soft'),
           (102.20, R_DOWN, 'io'), (102.45, R_DIP, 'in'), (103.20, R_MIDR, 'lin'), (104.05, R_RISE, 'soft'),
           (106.35, R_FWD1, 'slow'), (106.68, R_ANTI, 'in'), (107.35, R_PUSH, 'over'), (110.00, R_PUSH2, 'io'),
           (113.55, R_PUSH2, 'io'), (114.60, R_SARA1, 'soft'), (115.50, R_SARA1b, 'io'), (116.50, R_SARA2, 'soft'), (117.30, R_SARA3, 'out'),
           (117.40, R_SARA3, 'io'), (118.65, R_DROP, 'io'), (119.55, R_BACK, 'in'), (120.40, R_CHEST, 'soft'), (TB + 1, R_CHEST, 'io')],
    handL=[(TS, L_FIST, 'io'), (99.20, L_FIST, 'io'), (100.30, L_FIST2, 'soft'), (119.50, L_FIST2, 'io'), (120.30, L_FLAT, 'soft'), (TB + 1, L_FLAT, 'io')],
    # 頭の向き（胸に対して）：(うなずき＋で下, 左右＋で本人の左, 傾き)
    head=[(TS, (34, -2, 0), 'io'), (99.30, (35.5, -2, 0), 'io'), (100.25, (4.5, -4, 2), 'soft'), (100.75, (6, -4, 2), 'io'),
          (106.60, (6, -4, 2), 'io'), (107.20, (8.5, -5, 1.5), 'out'), (107.90, (6, -5, 2), 'io'),
          (113.75, (6, -5, 2), 'io'), (114.80, (12, -7, 1), 'soft'), (115.60, (12, -7, 1), 'io'), (116.70, (13, -10, 0), 'soft'), (117.45, (14, -10, 0), 'io'),
          (118.70, (17, -8, 0), 'io'), (120.35, (8, -5, 1.5), 'soft'), (120.85, (8, -5, 1.5), 'io'), (122.10, (27, -3, 1), 'soft'), (TB + 1, (30, -3, 1), 'lin')],
    # 胸の向き（腰に対して）：(前傾, 本人の左へ傾く, ひねり＋で正面が本人の左へ)
    chest=[(TS, (4, 0, 2), 'io'), (99.40, (5, 0, 2), 'io'), (100.30, (-1.5, -1, 4), 'soft'), (106.60, (-1.5, -1, 4), 'io'),
           (107.25, (2.5, -1.5, 8), 'out'), (110.0, (1.5, -1, 6), 'io'), (113.70, (1.5, -1, 6), 'io'), (114.70, (3, -1, 7), 'soft'), (115.55, (3, -1, 7), 'io'),
           (116.60, (6.5, -1.5, 11), 'soft'), (117.35, (7, -1.5, 11.5), 'out'), (118.60, (5, -1, 8), 'io'), (120.30, (1, -1, 2), 'soft'),
           (120.85, (1, -1, 2), 'io'), (122.10, (5, -0.5, 2), 'soft'), (TB + 1, (5.5, -0.5, 2), 'lin')],
    center=[(TS, (0, 0, -0.010), 'io'), (106.60, (0, 0, -0.010), 'io'), (107.25, (-0.005, -0.012, -0.013), 'out'), (110.0, (-0.004, -0.008, -0.011), 'io'),
            (113.70, (-0.004, -0.008, -0.011), 'io'), (115.55, (-0.004, -0.010, -0.011), 'io'), (116.60, (-0.004, -0.028, -0.015), 'soft'), (117.35, (-0.004, -0.030, -0.015), 'out'), (118.60, (-0.003, -0.015, -0.012), 'io'), (120.30, (0, 0, -0.010), 'soft'), (TB + 1, (0, 0, -0.011), 'lin')],
    face=[(TS, {'真面目': 0.2, 'まばたき': 0.75}, 'io'), (99.55, {'真面目': 0.2, 'まばたき': 0.75}, 'io'), (99.90, {'真面目': 0.3, 'まばたき': 0.0}, 'soft'),
          (103.12, {'まばたき': 0.0}, 'io'), (103.22, {'まばたき': 1.0}, 'in'), (103.38, {'まばたき': 0.0}, 'soft'),
          (110.55, {'まばたき': 0.0}, 'io'), (110.65, {'まばたき': 1.0}, 'in'), (110.82, {'まばたき': 0.0}, 'soft'),
          (121.15, {'まばたき': 0.0}, 'io'), (121.90, {'まばたき': 1.0}, 'slow'), (TB + 1, {'まばたき': 1.0}, 'io')],
)
BREATH = dict(period=3.4, chest=0.7, center=0.0015)     # 呼吸：胸の前傾（°）と センター の上下（m）
LAG = dict(pole=2, fingers=3)                            # 遅れ（コマ）
LIP = dict(a=0.50, i=0.38, u=0.40, e=0.45, o=0.50, hold=0.65)     # 口の開き（歌詞の母音）。長い音は hold 倍に落とす

# カメラ（カット）：az＝体の正面から本人の右へ（°）、el＝見下ろし（°、−であおり）、dist（m）、tgt（世界座標、素の姿勢の目安）。*_b は終わりの値（ゆっくり寄る等）
CUTS = [
    dict(n=1, a=98.80, b=99.71, tgt=(-0.01, -0.19, 1.25), az=35, el=8, dist=0.72, lens=50),
    dict(n=2, a=99.71, b=102.50, tgt=(-0.03, -0.09, 1.34), az=15, el=2, dist=1.24, dist_b=1.14, lens=50),
    dict(n=3, a=102.50, b=106.70, tgt=(-0.07, -0.15, 1.25), az=32, el=4, dist=2.10, lens=50),
    dict(n=4, a=106.70, b=110.00, pos=(-0.80, -0.70, 1.05), tgt=(-0.13, -0.30, 1.30), lens=35),
    dict(n=5, a=110.00, b=113.80, tgt=(-0.07, -0.15, 1.25), az=32, el=4, dist=2.10, lens=50),
    dict(n=6, a=113.80, b=117.40, pos=(-0.30, -0.92, 1.16), tgt=(-0.07, -0.22, 1.31), lens=28, fstop=1.8, focus=(0.0, -0.04, 1.42)),
    dict(n=7, a=117.40, b=120.88, tgt=(-0.07, -0.15, 1.25), az=32, el=4, dist=2.10, lens=50),
    dict(n=8, a=120.88, b=122.65, tgt=(-0.01, -0.07, 1.38), az=20, el=3, dist=1.25, dist_b=1.02, lens=50),
    dict(n=9, a=122.65, b=TB + 0.1, tgt=(0.0, -0.05, 1.12), az=35, el=20, dist=2.70, dist_b=2.50, lens=50),
]
WIDE = dict(tgt=(0.0, -0.05, 0.84), az=45, el=4, dist=3.5, lens=50)
LOOK_K, EYE_INF, EYE_AXIS = 0.8, 0.6, 'Y'
ALT = {'cut4side': dict(n=4, a=106.70, b=110.00, tgt=(-0.10, -0.25, 1.32), az=62, el=-8, dist=0.80, lens=35)}      # 比較用の別案（stills の cams に名前で指定）
for k_, v_ in cfg.get('over', {}).items(): globals()[k_] = v_

# ============================================================ 緩急 ============================================================
def bez(spec, u):
    x1, y1, x2, y2 = EASE[spec] if isinstance(spec, str) else spec
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(40):
        s = (lo + hi) / 2; x = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
        if x < u: lo = s
        else: hi = s
    s = (lo + hi) / 2
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3

def seg(keys, t):
    """(前の値, 次の値, 掛かり具合)"""
    if t <= keys[0][0]: return keys[0][1], keys[0][1], 0.0
    for i in range(1, len(keys)):
        if t < keys[i][0]:
            t0, v0, _ = keys[i - 1]; t1, v1, e = keys[i]
            return v0, v1, bez(e, (t - t0) / (t1 - t0))
    return keys[-1][1], keys[-1][1], 0.0

def lerpv(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))

def qslerp(a, b, k):
    """k が 0〜1 の外（行き過ぎ）でも使える slerp"""
    d = a.inverted() @ b
    if d.w < 0: d = -d
    if d.angle < 1e-7: return a.copy()
    return a @ Quaternion(d.axis, d.angle * k)

# ============================================================ 場 ============================================================
scn, clk = C.new_scene(dict(cfg, t0=TS, t1=TB + 0.5, w=cfg.get('w', 480), h=cfg.get('h', 270), fps=FPS, frames=OUT, bg=tuple(cfg.get('bg', (0.16, 0.16, 0.165))) + (1,)))
scn.eevee.taa_render_samples = cfg.get('samples', 8)
root, arm = P.load(0.08); bpy.context.view_layer.update()
MW = arm.matrix_world.copy(); MWi = MW.inverted()
pb = arm.pose.bones; bones = arm.data.bones
R = RG.Rig(arm, None)                  # 素の姿勢の寸法・指のプリセット作りに使う（ポーズはここでは付けない）
CM = (R.rh['腕.L'] + R.rh['腕.R']) / 2
print('LOG MW', [round(v, 3) for v in MW.to_translation()], MW.to_scale(), 'CM', tuple(round(v, 3) for v in CM), 'L1', round(R.L1, 3), 'L2', round(R.L2, 3), flush=True)

# --- 指のプリセット（素の姿勢で作り、局所の回転として持つ）
FINGER_SPEC = dict(
    FIST=dict(curl=(0.96, 1.0, 1.0, 1.0), spread=0, thumb=(40, 70, 16)),
    WRAP=dict(curl=(0.42, 0.50, 0.56, 0.62), spread=0, thumb=(30, 30, 4)),
    OPENREL=dict(curl=(0.22, 0.28, 0.33, 0.40), spread=3, thumb=(12, 14, -2)),
    RELAX=dict(curl=(0.20, 0.27, 0.33, 0.40), spread=2, thumb=(8, 18, 0)),
    OPEN=dict(curl=(0.14, 0.18, 0.24, 0.30), spread=4, thumb=(12, 10, -6)),
    OPENW=dict(curl=(0.08, 0.12, 0.16, 0.22), spread=6, thumb=(10, 6, -10)),
    SPREAD=dict(curl=(0.06, 0.10, 0.14, 0.20), spread=9, thumb=(6, 4, -14)),
    LOST=dict(curl=(0.30, 0.38, 0.45, 0.52), spread=3, thumb=(14, 22, 0)),
    FLAT=dict(curl=(0.06, 0.08, 0.10, 0.14), spread=1, thumb=(14, 6, 4)),
    SOFT=dict(curl=(0.14, 0.22, 0.30, 0.40), spread=3, thumb=(12, 14, -4)),     # 力の抜けた手（人差し指が一番伸び、小指ほど曲がる）
    REACH=dict(curl=(0.20, 0.26, 0.32, 0.38), spread=7, thumb=(10, 12, -10)),    # 取りにいく手（開いて少し曲げる）
    CLAW=dict(curl=(0.30, 0.36, 0.42, 0.48), spread=7, thumb=(14, 16, -8)),     # 取りにいく手（キーポーズ用）
)
FB_NAMES = {s: [b.name for b in pb if b.name.endswith(s) and any(k in b.name for k in ('親指', '人指', '中指', '薬指', '小指'))] for s in ('.L', '.R')}
PRESET = {}
for s in ('.L', '.R'):
    for nm, h in FINGER_SPEC.items():
        R.reset(); R.hand(s, h)
        PRESET[(s, nm)] = {b: pb[b].rotation_quaternion.copy() for b in FB_NAMES[s]}
R.reset()

# --- 素の手の向き（指の向き f0・手のひらの向き n0）と、手首の骨の素の向き
HF0 = {}
for s in ('.L', '.R'):
    f0, n0, _ = R.hand_frame(s)
    HF0[s] = (Matrix((f0, n0, f0.cross(n0))).transposed(), bones['手首' + s].matrix_local.to_3x3().normalized())

def hand_quat(s, f, n):
    """胸の座標で (f, n) を向いた手の、手首の骨の向き（アーマチュア空間、素の胸に対して）"""
    f = Vector(f).normalized(); n = Vector(n); n = (n - f * n.dot(f)).normalized()
    M1 = Matrix((f, n, f.cross(n))).transposed(); M0, Rb = HF0[s]
    return ((M1 @ M0.inverted()) @ Rb).to_quaternion()

# ============================================================ 操作子（空オブジェクト）と拘束 ============================================================
def empty(name, size=0.03, shape='PLAIN_AXES'):
    o = bpy.data.objects.new(name, None); o.empty_display_type = shape; o.empty_display_size = size
    scn.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; return o

def bone_parent(o, bname):
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bname
    bpy.context.view_layer.update()
    m = MW @ pb[bname].matrix @ Matrix.Translation((0, bones[bname].length, 0))
    o.matrix_parent_inverse = m.inverted()        # → 局所の値＝素の姿勢のときの世界座標

CTL = {}
for s in ('.L', '.R'):
    t = empty('ctl_hand' + s, 0.05, 'ARROWS'); bone_parent(t, '上半身2'); CTL['hand' + s] = t
    p = empty('ctl_pole' + s, 0.04, 'SPHERE'); bone_parent(p, '上半身2'); CTL['pole' + s] = p
    c = pb['ひじ' + s].constraints.new('IK'); c.name = 'arm_IK'
    c.target = t; c.pole_target = p; c.chain_count = 3; c.use_tail = True; c.use_stretch = False; c.iterations = 500
    pb['腕捩' + s].lock_ik_x = pb['腕捩' + s].lock_ik_y = pb['腕捩' + s].lock_ik_z = True      # 腕捩は IK では回さない（ねじりは pole と手捩で）
    pb['ひじ' + s].lock_ik_y = True
    for n_ in ('腕' + s, '腕捩' + s, 'ひじ' + s): pb[n_].ik_stretch = 0.0
    # 素の腕はまっすぐ（腕とひじが一直線）なので、標準 IK は曲げる向きを決められず伸びたままになる → ひじに少し曲げ（前へ）を入れておく（IK の初期値）
    Rb = bones['ひじ' + s].matrix_local.to_3x3().normalized(); yb = Rb.col[1].normalized()
    ax = Rb.inverted() @ yb.cross(Vector((0, -1, 0))).normalized()
    pb['ひじ' + s].rotation_quaternion = Quaternion(ax, math.radians(15))
chest = empty('ctl_chest', 0.08, 'CIRCLE'); bone_parent(chest, 'グルーブ'); CTL['chest'] = chest
head = empty('ctl_head', 0.06, 'CIRCLE'); bone_parent(head, '上半身2'); CTL['head'] = head
for bn, tgt, inf in (('上半身', chest, 0.45), ('上半身2', chest, 1.0), ('首', head, 0.35), ('頭', head, 1.0)):
    c = pb[bn].constraints.new('COPY_ROTATION'); c.name = 'ctl_rot'; c.target = tgt; c.influence = inf
    c.target_space = 'WORLD'; c.owner_space = 'WORLD'
# 視線：PERF に look（胸の座標の点）があれば、頭をその点へ向け（LOOK_K の割合、PERF['head'] は上乗せ）、目（目.L／目.R）は Damped Track で追う
look = empty('ctl_look', 0.04, 'SPHERE'); bone_parent(look, '上半身2'); CTL['look'] = look
if 'look' in PERF:
    for bn in ('目.L', '目.R'):
        c = pb[bn].constraints.new('DAMPED_TRACK'); c.name = 'eye_look'; c.target = look; c.track_axis = 'TRACK_NEGATIVE_Z' if EYE_AXIS == '-Z' else 'TRACK_Y'; c.influence = EYE_INF
    print('LOG eye rest dir', [tuple(round(x, 2) for x in (bones[b].tail_local - bones[b].head_local).normalized()) for b in ('目.L', '目.R')], flush=True)
HEAD_P = bones['頭'].head_local - CM
Q_CHEST0 = (MW.to_3x3() @ bones['上半身2'].matrix_local.to_3x3()).to_quaternion()
Q_HEAD0 = (MW.to_3x3() @ bones['頭'].matrix_local.to_3x3()).to_quaternion()
SH = {s: R.rh['腕' + s] - CM for s in ('.L', '.R')}

def rot_xyz(pitch, side, yaw):
    return (Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(pitch), 3, 'X') @ Matrix.Rotation(math.radians(-side), 3, 'Y')).to_quaternion()

# 11-23 2S 案D：股関節から倒す（下半身＝腰の傾きを操作子から。足は足 IK のまま床に固定）と、半歩（足ＩＫ の目標点を前へ）。cfg に無ければ今のまま
if cfg.get('hip_pitch'):
    hip = empty('ctl_hip', 0.08, 'CIRCLE'); hip.parent = arm
    hip.matrix_world = Matrix.Translation(MW @ bones['下半身'].head_local) @ (rot_xyz(cfg['hip_pitch'], 0, cfg.get('hip_yaw', 0)) @ (MW.to_3x3() @ bones['下半身'].matrix_local.to_3x3()).to_quaternion()).to_matrix().to_4x4()
    c = pb['下半身'].constraints.new('COPY_ROTATION'); c.name = 'ctl_hip'; c.target = hip; c.target_space = 'WORLD'; c.owner_space = 'WORLD'
for _s, _off in (cfg.get('foot_off') or {}).items():      # {'L': [x, y, z]}（世界の m、−Y＝前）
    _b = '足ＩＫ.' + _s
    pb[_b].location = Matrix(bones[_b].matrix_local.to_3x3()).inverted() @ Vector(_off)

# 11-23 lean2（前のめりで叫ぶ。作者「重心から姿勢逆計算するようなやり方」）：PERF に次の列があるときだけ働く（無ければ今のまま）
#   hip=(前傾, 本人の左へ傾く, ひねり)：下半身（腰）の向きを操作子から（時間で動く）
#   footL／footR=(x, y, z)：足ＩＫ（足の IK の目標）の位置のずれ（世界の m、−Y＝前）。半歩はここで z を上げて運ぶ
#   neck=(前傾, 傾き, ひねり)：首の向き（胸に対して）。顎を前へ出す（頭は look へ向いたまま）
#   shoulder=(前へ m, 上へ m)：肩の骨を Damped Track で、腕の付け根の素の位置からずらした点へ向ける（叫ぶ肩）
#   com=(重み 0〜1, 前の足への寄せ 0〜1)：重心の逆算。体の各部の重さ（Dempster の割合）で重心を出し、両足首の間（寄せの割合）＋ com_fwd の真上に
#       来るように センター を水平に動かす（3 回反復）。脚が伸び切る（足首まで届かない）ならその分 センター を下げる（ひざが曲がる）
#   cfg kimodo：Kimodo の BVH の動きを、区間ごとの秒の対応で胸・腰・頭・センター に「動いた分」として上乗せ（腕は IK のまま）
HIPK = 'hip' in PERF or bool(cfg.get('kimodo'))
if HIPK:
    hip2 = empty('ctl_hip2', 0.08, 'CIRCLE'); bone_parent(hip2, 'グルーブ')
    c = pb['下半身'].constraints.new('COPY_ROTATION'); c.name = 'ctl_hip2'; c.target = hip2; c.target_space = 'WORLD'; c.owner_space = 'WORLD'
    Q_HIP0 = (MW.to_3x3() @ bones['下半身'].matrix_local.to_3x3()).to_quaternion()
if 'neck' in PERF:
    neck = empty('ctl_neck', 0.05, 'CIRCLE'); bone_parent(neck, 'グルーブ')
    pb['首'].constraints['ctl_rot'].target = neck; pb['首'].constraints['ctl_rot'].influence = 1.0
    Q_NECK0 = (MW.to_3x3() @ bones['首'].matrix_local.to_3x3()).to_quaternion()
if 'shoulder' in PERF:
    for s in ('.L', '.R'):
        o = empty('ctl_sh' + s, 0.03, 'SPHERE'); bone_parent(o, '上半身2'); CTL['sh' + s] = o
        c = pb['肩' + s].constraints.new('DAMPED_TRACK'); c.name = 'sh_track'; c.target = o; c.track_axis = 'TRACK_Y'
FOOT0 = {s: Matrix(bones['足ＩＫ.' + s].matrix_local.to_3x3()).inverted() for s in ('L', 'R')}
COM_FWD = cfg.get('com_fwd', 0.045)
LEG = {s: (bones['ひざ' + s].head_local - bones['足' + s].head_local).length + (bones['足首' + s].head_local - bones['ひざ' + s].head_local).length for s in ('.L', '.R')}
def body_com():
    """体の重心（アーマチュア空間）。Dempster の体節の割合"""
    h = lambda n: pb[n].head; segs = []
    hy = pb['頭'].matrix.to_3x3().col[1].normalized()
    segs.append((0.081, h('頭') + hy * 0.09))
    segs.append((0.216, (h('上半身2') + h('首')) / 2)); segs.append((0.139, (h('上半身') + h('上半身2')) / 2))
    segs.append((0.142, (h('下半身') + (h('足.L') + h('足.R')) / 2) / 2))
    for s in ('.L', '.R'):
        segs += [(0.028, h('腕' + s).lerp(h('ひじ' + s), 0.436)), (0.016, h('ひじ' + s).lerp(h('手首' + s), 0.43)), (0.006, h('手首' + s)),
                 (0.100, h('足' + s).lerp(h('ひざ' + s), 0.433)), (0.0465, h('ひざ' + s).lerp(h('足首' + s), 0.433)), (0.0145, h('足首' + s) + Vector((0, -0.05, -0.04)))]
    m = sum(w for w, _ in segs); return sum((p * w for w, p in segs), Vector()) / m
def support_pt(bias):
    a, b = pb['足首.L'].head, pb['足首.R'].head
    fr_, rr_ = (a, b) if a.y < b.y else (b, a)
    p = rr_.lerp(fr_, bias); return Vector((p.x, p.y - COM_FWD, 0.0))
def leg_excess():
    return max((pb['足首' + s].head - pb['足' + s].head).length - 0.985 * LEG[s] for s in ('.L', '.R'))
COMLOG = []
KIMO = cfg.get('kimodo')
if KIMO:
    import m2_retarget as RTK
    rtk = RTK.Retarget(arm, KIMO['bvh'], kind='soma', ref_json=KIMO['ref_json'])
    MWq = MW.to_quaternion()
    def kq(name, ts):
        x = max(0.0, min(rtk.T - 1.0, ts * rtk.fps)); a = int(math.floor(x)); b = min(a + 1, rtk.T - 1)
        return rtk.D[name][a].to_quaternion().slerp(rtk.D[name][b].to_quaternion(), x - a)
    def kc(ts):
        x = max(0.0, min(rtk.T - 1.0, ts * rtk.fps)); a = int(math.floor(x)); b = min(a + 1, rtk.T - 1)
        return rtk.center[a].lerp(rtk.center[b], x - a)
    def pwl(pts, t):
        if t <= pts[0][0]: return pts[0][1]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if t < t1: return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
        return pts[-1][1]
    def kimo_at(t):
        """(重み, 区間) か None"""
        for sg in KIMO['segs']:
            w = pwl(sg['w'], t)
            if w > 0: return w, sg
        return None
    def kdelta(name, sg, t, w):
        ts = pwl(sg['map'], t); d = kq(name, ts) @ kq(name, sg['neutral']).inverted()
        d = MWq @ d @ MWq.inverted()
        return Quaternion().slerp(d, w)
    print('LOG kimodo', KIMO['bvh'], 'frames', rtk.T, 'k', round(rtk.k, 3), flush=True)

# ============================================================ 毎コマの値 → 空オブジェクトにキー ============================================================
NOTES = [n for n in json.load(open(os.path.join(cfg['root'], 'build', 'notes.json'), encoding='utf-8')) if n['track'] == 'Verse1' and TS - 1 < n['start'] < TB + 1]
if cfg.get('note_off'):     # 11-22 2S：1 番の時間軸のまま、口は別の区間の音を読む（2S＝1 番サビ +98.824 秒ちょうど）。渡さなければ今のまま
    _no = float(cfg['note_off'])
    NOTES = [dict(n, start=n['start'] - _no, end=n['end'] - _no) for n in json.load(open(os.path.join(cfg['root'], 'build', 'notes.json'), encoding='utf-8'))
             if n['track'] == 'Verse1' and TS - 1 < n['start'] - _no < TB + 1]
    print('LOG note_off', _no, len(NOTES), ''.join(n['lyric'] + ' ' for n in NOTES[:12]), flush=True)
VOW = {'a': 'あ', 'i': 'い', 'u': 'う', 'e': 'え', 'o': 'お'}
LIPMIX = cfg.get('lip_mix')
def lip(t):
    out = {k: 0.0 for k in VOW.values()}; _LK = []
    for n in NOTES:
        ly = n['lyric']
        if ly in ('br',) or not ly: continue
        v = ly[-1]; m = VOW.get(v)
        if m is None: continue
        a, b = n['start'] - 0.05, n['end'] - 0.03
        if not (a - 0.1 <= t <= b + 0.12): continue
        amp = LIP[v]
        if t < a: k = 0.0
        elif t < a + 0.07: k = (t - a) / 0.07
        elif t < b: k = 1.0 if (t - a) < 0.35 else max(LIP['hold'], 1.0 - (t - a - 0.35) * 0.6)
        else: k = max(0.0, 1.0 - (t - b) / 0.10) * (LIP['hold'] if (b - a) > 0.35 else 1.0)
        if LIPMIX is not None: _LK.append((k, m, amp, ly)); continue
        out[m] = max(out[m], amp * k)
        if ly[0] in 'mbp' and a <= t < a + 0.05: out[m] = 0.0          # 唇を閉じる子音
    if LIPMIX is not None and _LK:      # s1r：重ねずに混ぜる（重みの和が 1 を超えたら割る）。m・b・p は滑らかに細める
        _dv = max(1.0, sum(k for k, _, _, _ in _LK))
        for k, m, amp, ly in _LK: out[m] += amp * k / _dv
        for n in NOTES:
            ly = n['lyric']
            if not ly or ly == 'br' or ly[0] not in 'mbp': continue
            tc = n['start'] - 0.05; t0 = tc - LIPMIX.get('mbp_pre', 0.06); t1 = tc + LIPMIX.get('mbp_post', 0.08)
            if not (t0 < t < t1): continue
            u = (t - t0) / (tc - t0) if t < tc else 1.0 - (t - tc) / (t1 - tc); u = u * u * (3 - 2 * u)
            for m in out: out[m] *= 1.0 - LIPMIX.get('mbp_depth', 0.45) * u
    # 11-23 leanface：叫ぶ区間（cfg lip_boost＝[[秒a, 秒b, 強さ], …]）は口を大きく。母音の形を face_front の v3a の配合に置き換え、
    #   長い音でも閉じていかない（hold を 1 に）。外挿で下の歯が唇から出るのを 下歯無し で消す。区間の端 0.12 秒で混ぜる
    for a_, b_, g_ in cfg.get('lip_boost') or []:
        if a_ - 0.12 <= t <= b_ + 0.12:
            wb = min(1.0, (t - a_ + 0.12) / 0.12, (b_ + 0.12 - t) / 0.12)
            full = {k_: 0.0 for k_ in out}
            for n in NOTES:
                ly = n['lyric']; v = VOW.get(ly[-1]) if ly and ly != 'br' else None
                if v is None: continue
                a, b = n['start'] - 0.05, n['end'] - 0.03
                if not (a - 0.1 <= t <= b + 0.12): continue
                k = 0.0 if t < a else (t - a) / 0.07 if t < a + 0.07 else 1.0 if t < b else max(0.0, 1.0 - (t - b) / 0.10)
                k = min(1.0, k)
                for mm, vv in (cfg.get('lip_shape') or V3A)[ly[-1]].items(): full[mm] = max(full.get(mm, 0.0), vv * g_ * k)
                full['下歯無し'] = max(full.get('下歯無し', 0.0), k)
            out = {k_: out.get(k_, 0.0) * (1 - wb) + full.get(k_, 0.0) * wb for k_ in set(out) | set(full)}
    return out
V3A = {'a': {'あ': 1.4}, 'i': {'い': 1.0, 'あ': 0.3}, 'u': {'う': 1.0, 'お': 0.5}, 'e': {'え': 1.2, 'あ': 0.5}, 'o': {'お': 1.3, 'あ': 0.4}}

def hand_at(side, t):
    v0, v1, k = seg(PERF['hand' + side], t)
    p = Vector(lerpv(v0['p'], v1['p'], k))
    q = qslerp(hand_quat('.' + side, v0['f'], v0['n']), hand_quat('.' + side, v1['f'], v1['n']), k)
    return p, q

body = [o for o in root.children_recursive if o.type == 'MESH' and o.data.shape_keys][0]
KB = body.data.shape_keys.key_blocks
MORPHS = sorted({k for _, d, _ in PERF['face'] for k in d} | set(VOW.values()) | ({'下歯無し'} | {m for d in (cfg.get('lip_shape') or {}).values() for m in d} if cfg.get('lip_boost') else set()))

def face_at(t):
    out = {}
    for m in MORPHS:
        ks = [(tt, d[m], e) for tt, d, e in PERF['face'] if m in d]
        if ks: v0, v1, k = seg(ks, t); out[m] = v0 + (v1 - v0) * k
    for m, v in lip(t).items(): out[m] = out.get(m, 0.0) + v
    return out

# 手のキーは 2 種類：
#   H（胸の座標で手首の位置・向きを直接）… 胸に付いて動く（胸に当てた手など）
#   A（伸ばす先の点 aim から計算）… aim は世界に固定した点（素の姿勢の両肩の中点が原点、胸の座標と同じ軸）。
#      肩→aim の線の上に手首を置き（reach＝腕の長さに対する割合、aim が近ければ aim まで）、指は aim を指し、
#      手のひらは palm（'up'／'down'）を指の向きに直交させて決め、twist（°）だけ指の軸で回す。ひじは pole を肩→aim に直交させた向きへ出す。
#   頭は look（世界に固定した点）へ LOOK_K の割合で向く（PERF['head'] は上乗せ）。目は Damped Track で弱く追う。
INV0 = CTL['hand.L'].matrix_parent_inverse.copy()
L12 = R.L1 + R.L2
def chest_pm():
    return MW @ pb['上半身2'].matrix @ Matrix.Translation((0, bones['上半身2'].length, 0)) @ INV0

def spec_world(sd, s, PM):
    """手のキー 1 つを世界の (手首の位置, 手の向き, ひじを出す向き) に"""
    if 'aim' in sd:
        G = CM + Vector(sd['aim']); S = MW @ pb['腕' + s].head
        u = (G - S); dist = u.length; u = u.normalized()
        p = S + u * min(sd.get('reach', 0.92) * L12, max(dist - 0.10, 0.05))
        # 指の向き：前腕の延長（手首を折らない）と aim を指す向きを point の割合で混ぜる。ひじの位置は 2 本の骨の長さと pole から解析で出す
        pd = Vector(sd['pole']); pd = (pd - u * pd.dot(u)).normalized()
        dd = (p - S).length; aa = (R.L1 ** 2 - R.L2 ** 2 + dd ** 2) / (2 * dd); E = S + u * aa + pd * math.sqrt(max(R.L1 ** 2 - aa ** 2, 0.0))
        w = sd.get('point', 0.5); f = ((p - E).normalized() * (1 - w) + (G - p).normalized() * w).normalized()
        pm = sd.get('palm', 'up')      # 'up'／'down'、または向きのベクトル（世界）
        base = Vector((0, 0, 1)) if pm == 'up' else Vector((0, 0, -1)) if pm == 'down' else Vector(pm).normalized()
        n = (base - f * base.dot(f)).normalized()
        if sd.get('twist'): n = Quaternion(f, math.radians(sd['twist'])) @ n
        if sd.get('droop'):      # 手首を手のひら側へ落とす（脱力）。f×n まわりの回転で f が n の側へ倒れる
            qd = Quaternion(f.cross(n).normalized(), math.radians(sd['droop'])); f = qd @ f; n = qd @ n
        return p, hand_quat(s, f, n), pd
    p = PM @ (CM + Vector(sd['p'])); q = PM.to_quaternion() @ hand_quat(s, sd['f'], sd['n'])
    return p, q, (PM.to_3x3() @ Vector(sd['pole'])).normalized()

def hand_world(s, t, PM):
    v0, v1, k = seg(PERF['hand' + s[1]], t)
    p0, q0, d0 = spec_world(v0, s, PM); p1, q1, d1 = spec_world(v1, s, PM)
    return p0.lerp(p1, k), qslerp(q0, q1, k), d0.lerp(d1, k).normalized()

frames = list(range(1, FB + 2))
for f in frames:
    t = tf(f)
    ph = 2 * math.pi * (t - TA) / BREATH['period']
    v0, v1, k = seg(PERF['chest'], t); c3 = lerpv(v0, v1, k)
    kk = kimo_at(t) if KIMO else None
    chest.rotation_quaternion = rot_xyz(c3[0] + BREATH['chest'] * math.sin(ph), c3[1], c3[2]) @ Q_CHEST0
    if kk: chest.rotation_quaternion = kdelta('上半身2', kk[1], t, kk[0]) @ chest.rotation_quaternion
    chest.location = MW @ bones['上半身2'].head_local; chest.keyframe_insert('rotation_quaternion', frame=f); chest.keyframe_insert('location', frame=f)
    v0, v1, k = seg(PERF['center'], t); cc = Vector(lerpv(v0, v1, k)) + Vector((0, 0, BREATH['center'] * math.sin(ph)))
    if kk: cc = cc + (kc(pwl(kk[1]['map'], t)) - kc(kk[1]['neutral'])) * kk[0]
    pb['センター'].location = Matrix(bones['センター'].matrix_local.to_3x3()).inverted() @ cc; pb['センター'].keyframe_insert('location', frame=f)
    if HIPK:
        h3_ = lerpv(*seg(PERF['hip'], t)[:2], seg(PERF['hip'], t)[2]) if 'hip' in PERF else (0, 0, 0)
        hip2.rotation_quaternion = rot_xyz(*h3_) @ Q_HIP0
        if kk: hip2.rotation_quaternion = kdelta('下半身', kk[1], t, kk[0]) @ hip2.rotation_quaternion
        hip2.location = MW @ bones['下半身'].head_local; hip2.keyframe_insert('rotation_quaternion', frame=f); hip2.keyframe_insert('location', frame=f)
    for s_ in ('L', 'R'):
        if 'foot' + s_ in PERF:
            v0, v1, k = seg(PERF['foot' + s_], t)
            pb['足ＩＫ.' + s_].location = FOOT0[s_] @ Vector(lerpv(v0, v1, k)); pb['足ＩＫ.' + s_].keyframe_insert('location', frame=f)
    for m, v in face_at(t).items():
        if m in KB: KB[m].value = v; KB[m].keyframe_insert('value', frame=f)
    scn.frame_set(f)                     # 胸・重心を決めてから、手・頭を世界で置く
    if 'com' in PERF:
        v0, v1, k = seg(PERF['com'], t); cw, cb = lerpv(v0, v1, k)
        if cw > 0:
            Ci = Matrix(bones['センター'].matrix_local.to_3x3()).inverted(); dl = Vector()
            for it in range(4):
                g = body_com(); sp = support_pt(cb); e = sp - g; e.z = 0.0
                ex = leg_excess()
                if it == 3: break
                dl += e; dl.z -= max(0.0, ex)
                pb['センター'].location = Ci @ (cc + dl * cw); pb['センター'].keyframe_insert('location', frame=f); scn.frame_set(f)
            if f % 3 == 0: COMLOG.append((round(t, 2), round(cw, 2), round(cb, 2), [round(x, 3) for x in dl], round(e.length * 100, 1), round(ex * 100, 1)))
    PM = chest_pm()
    for s in ('.L', '.R'):
        if 'shoulder' in PERF:
            v0, v1, k = seg(PERF['shoulder'], t); sf, su = lerpv(v0, v1, k)
            CTL['sh' + s].matrix_world = Matrix.Translation(PM @ (R.rt['肩' + s] + Vector((0, -sf, su))))
            CTL['sh' + s].keyframe_insert('location', frame=f)
        p, q, _ = hand_world(s, t, PM)
        o = CTL['hand' + s]; o.matrix_world = Matrix.Translation(p) @ q.to_matrix().to_4x4()
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        pp, _, pd = hand_world(s, t - LAG['pole'] / FPS, PM)
        S = MW @ pb['腕' + s].head
        po = CTL['pole' + s]; po.matrix_world = Matrix.Translation((S + pp) / 2 + pd * 0.35); po.keyframe_insert('location', frame=f)
        tl = t - LAG['fingers'] / FPS; v0, v1, k = seg(PERF['hand' + s[1]], tl)
        A, B = PRESET[(s, v0['h'])], PRESET[(s, v1['h'])]
        for bn in FB_NAMES[s]:
            pb[bn].rotation_quaternion = qslerp(A[bn], B[bn], k); pb[bn].keyframe_insert('rotation_quaternion', frame=f)
    v0, v1, k = seg(PERF['head'], t); h3 = list(lerpv(v0, v1, k))
    Hw = MW @ pb['頭'].head
    if 'look' in PERF:
        v0, v1, k = seg(PERF['look'], t); G = CM + Vector(lerpv(v0, v1, k)); d = G - Hw
        pitch = h3[0] + LOOK_K * math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))
        yaw = h3[1] + LOOK_K * math.degrees(math.atan2(d.x, -d.y))
        qh = rot_xyz(pitch - 0.4 * BREATH['chest'] * math.sin(ph - 0.6), h3[2], yaw) @ Q_HEAD0
        if kk: qh = kdelta('頭', kk[1], t, kk[0] * KIMO.get('head_k', 1.0)) @ qh
        head.matrix_world = Matrix.Translation(Hw) @ qh.to_matrix().to_4x4()
        look.matrix_world = Matrix.Translation(G); look.keyframe_insert('location', frame=f)
    else:
        head.rotation_quaternion = rot_xyz(h3[0] - 0.4 * BREATH['chest'] * math.sin(ph - 0.6), h3[2], h3[1]) @ Q_HEAD0
        head.location = MW @ bones['頭'].head_local
    head.keyframe_insert('rotation_quaternion', frame=f); head.keyframe_insert('location', frame=f)
    if 'neck' in PERF:     # 首：(前傾, 傾き, ひねり[, 重み])。重み 1＝胸に対して決めた向き（前のめりの区間）、0＝頭の向きの 0.35 だけ付いていく（もとの作り）
        v0, v1, k = seg(PERF['neck'], t); n3 = lerpv(v0, v1, k); nw = n3[3] if len(n3) > 3 else 1.0
        qc = chest.rotation_quaternion @ Q_CHEST0.inverted()
        ql = qc @ rot_xyz(*n3[:3]) @ Q_NECK0
        qhd = (qh if 'look' in PERF else head.matrix_world.to_quaternion()) @ Q_HEAD0.inverted()
        qf = (qc @ Q_NECK0).slerp(qhd @ Q_NECK0, 0.35)
        neck.rotation_quaternion = qf.slerp(ql, nw)
        neck.location = MW @ bones['首'].head_local
        neck.keyframe_insert('rotation_quaternion', frame=f); neck.keyframe_insert('location', frame=f)

if COMLOG: print('LOG com (t, w, bias, center shift, residual cm, leg excess cm)', COMLOG[::4], flush=True)

# --- pole の角度合わせ：ひじが pole の向きに出る角度を探す（ボーンのロールしだいで決まるので数値で）
def calib(s):
    c = pb['ひじ' + s].constraints['arm_IK']; f = fr(104.5); scn.frame_set(f)
    best = None
    for deg in range(-180, 180, 5):
        c.pole_angle = math.radians(deg); bpy.context.view_layer.update()
        S, E, W_ = pb['腕' + s].head, pb['ひじ' + s].head, pb['ひじ' + s].tail
        ax = (W_ - S).normalized(); e = E - S; e = (e - ax * e.dot(ax)).normalized()
        pp = MWi @ CTL['pole' + s].matrix_world.to_translation() - S; pp = (pp - ax * pp.dot(ax)).normalized()
        d = e.dot(pp)
        if best is None or d > best[0]: best = (d, deg)
    for deg in [best[1] + x * 0.5 for x in range(-10, 11)]:
        c.pole_angle = math.radians(deg); bpy.context.view_layer.update()
        S, E, W_ = pb['腕' + s].head, pb['ひじ' + s].head, pb['ひじ' + s].tail
        ax = (W_ - S).normalized(); e = E - S; e = (e - ax * e.dot(ax)).normalized()
        pp = MWi @ CTL['pole' + s].matrix_world.to_translation() - S; pp = (pp - ax * pp.dot(ax)).normalized()
        if e.dot(pp) > best[0]: best = (e.dot(pp), deg)
    c.pole_angle = math.radians(best[1]); print('LOG pole_angle', s, best[1], 'cos', round(best[0], 4), flush=True)
for s in ('.L', '.R'): calib(s)

# --- ベイク前の .blend（拘束が生きている。振りの直しはここから）
if cfg.get('save_blend'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'sabi_conte_rig.blend'), copy=True)

# ============================================================ ベイク：IK の解を骨の回転キーへ、手の向きを 手捩／手首 へ ============================================================
BAKE = ['上半身', '上半身2', '首', '頭', '腕.L', 'ひじ.L', '腕.R', 'ひじ.R']
REC = {}; TW = {}; PREV_TH = {}; STAT = dict(tw=[0, 0], sw=[0, 0], err=[0, 0], ang=[0, 0])
Rl = {b.name: b.matrix_local.copy() for b in bones}
def basis_from(name, M, Mp):
    par = bones[name].parent.name
    return ((Mp @ Rl[par].inverted() @ Rl[name]).inverted() @ M)

for f in frames:
    scn.frame_set(f)
    rec = {n: pb[n].matrix.copy() for n in BAKE}
    for n in BAKE: rec[bones[n].parent.name] = pb[bones[n].parent.name].matrix.copy()
    REC[f] = rec
    for s in ('.L', '.R'):
        Me = pb['ひじ' + s].matrix.copy(); a = Me.to_3x3().normalized().col[1].normalized()
        Rd = (MWi @ CTL['hand' + s].matrix_world).to_3x3().normalized()
        P_tw0 = Me.to_3x3().normalized() @ (Rl['ひじ' + s].to_3x3().inverted() @ Rl['手捩' + s].to_3x3())
        Rrel = Rl['手捩' + s].to_3x3().inverted() @ Rl['手首' + s].to_3x3()
        Rc = P_tw0 @ Rrel
        q = (Rd @ Rc.inverted()).to_quaternion()
        v = Vector((q.x, q.y, q.z)); th = 2 * math.atan2(v.dot(a), q.w)
        while th > math.pi: th -= 2 * math.pi
        while th < -math.pi: th += 2 * math.pi
        # 11-21 作者「手首のぐねんぐねんやばい」：ねじりが ±180° をまたぐと 1 コマで反対側へ跳ぶ（116.34 で 159°）。前のコマの値に一番近い巻きを選んでから上限で止める
        if s in PREV_TH:
            while th - PREV_TH[s] > math.pi: th -= 2 * math.pi
            while th - PREV_TH[s] < -math.pi: th += 2 * math.pi
        TMX = math.radians(cfg.get('twist_max', 120))
        th = max(-TMX, min(TMX, th)); PREV_TH[s] = th
        qt = Quaternion((0, 1, 0), th)
        P_tw = P_tw0 @ qt.to_matrix()
        qw = ((P_tw @ Rrel).inverted() @ Rd).to_quaternion()
        if cfg.get('swing_max'):     # 11-15 作者「腕のひねりがねじれてる」：手首は曲げ（swing）だけ、ねじり（手の骨の軸まわり）は手首に回さない。曲げも上限で止める
            qtw = Quaternion((qw.w, 0.0, qw.y, 0.0)); qtw = qtw.normalized() if qtw.magnitude > 1e-6 else Quaternion()
            sw_ = qw @ qtw.inverted(); SMX = math.radians(cfg['swing_max'])
            if sw_.angle > SMX: sw_ = Quaternion().slerp(sw_, SMX / sw_.angle)
            qw = sw_
        TW[(f, s)] = (qt, qw)
        i = 0 if s == '.L' else 1
        STAT['tw'][i] = max(STAT['tw'][i], abs(math.degrees(th))); STAT['sw'][i] = max(STAT['sw'][i], math.degrees(qw.angle))
        tgt = MWi @ CTL['hand' + s].matrix_world.to_translation(); STAT['err'][i] = max(STAT['err'][i], (pb['ひじ' + s].tail - tgt).length)
        el = math.degrees((pb['腕' + s].tail - pb['腕' + s].head).angle(pb['ひじ' + s].tail - pb['ひじ' + s].head)); STAT['ang'][i] = max(STAT['ang'][i], el)
print('LOG bake stats: twist max', [round(x, 1) for x in STAT['tw']], 'wrist swing max', [round(x, 1) for x in STAT['sw']], 'IK err max (m)', [round(x, 4) for x in STAT['err']], 'elbow bend max', [round(x, 1) for x in STAT['ang']], flush=True)

# 手首の曲がりが大きいコマを書き出す（手首の破綻の検査）
bigw = sorted([(round(math.degrees(TW[(f, s)][1].angle), 1), round(tf(f), 2), s) for f in frames for s in ('.L', '.R') if f >= FA], reverse=True)[:8]
print('LOG wrist swing top', bigw, flush=True)

for bn in BAKE:
    for c in list(pb[bn].constraints):
        if c.name in ('arm_IK', 'ctl_rot'): pb[bn].constraints.remove(c)
for f in frames:
    rec = REC[f]
    for n in BAKE:
        par = bones[n].parent.name
        Mp = rec[par]
        if par in BAKE or par in ('腕捩.L', '腕捩.R'):
            pass
        B = basis_from(n, rec[n], Mp)
        pb[n].rotation_quaternion = B.to_quaternion(); pb[n].keyframe_insert('rotation_quaternion', frame=f)
    for s in ('.L', '.R'):
        qt, qw = TW[(f, s)]
        pb['手捩' + s].rotation_quaternion = qt; pb['手捩' + s].keyframe_insert('rotation_quaternion', frame=f)
        pb['手首' + s].rotation_quaternion = qw; pb['手首' + s].keyframe_insert('rotation_quaternion', frame=f)

# 11-23 3S：顔のボーン（眉）を決め顔 C3 の形に（face_front_lab の bones／moves と同じ値）。cfg face_bones=[[名, 軸, 度, [x,y,z]], …]。
#   眉は頭の子なので、素の姿勢で求めた basis を全コマに置く（頭と一緒に動く）。渡さなければ今のまま
if cfg.get('face_bones'):
    for bn, ax, deg, mv in cfg['face_bones']:
        if bn not in pb: print('LOG face_bones missing', bn, flush=True); continue
        Rl_ = bones[bn].matrix_local.copy(); h_ = Rl_.to_translation()
        M_ = Matrix.Translation(Vector(mv)) @ Matrix.Translation(h_) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h_) @ Rl_
        Bm = Rl_.inverted() @ M_
        pb[bn].rotation_mode = 'QUATERNION'; pb[bn].rotation_quaternion = Bm.to_quaternion(); pb[bn].location = Bm.to_translation()
        for f in (frames[0], frames[-1]): pb[bn].keyframe_insert('rotation_quaternion', frame=f); pb[bn].keyframe_insert('location', frame=f)
    print('LOG face_bones', cfg['face_bones'], flush=True)

# 検算：ベイク後の手首の位置が目標に合っているか
errs = []
for f in range(FA, FB + 1, 12):
    scn.frame_set(f)
    for s in ('.L', '.R'):
        tgt = MWi @ CTL['hand' + s].matrix_world.to_translation(); errs.append(((pb['手首' + s].head - tgt).length, round(tf(f), 2), s))
print('LOG baked wrist err max', max(errs), flush=True)

# 手の中の点が胸にめり込んでいないか（左右の手どうしも）
def mindist_hands(f):
    scn.frame_set(f)
    cl = R.hand_caps('.L'); cr = R.hand_caps('.R'); d = 9
    for p1, q1, r1 in cl:
        for p2, q2, r2 in cr: d = min(d, RG.seg_dist(p1, q1, p2, q2) - r1 - r2)
    return d
hd = [(round(mindist_hands(f), 4), round(tf(f), 2)) for f in range(FA, FB + 1, 6)]
print('LOG hands min gap (−＝重なり)', sorted(hd)[:6], flush=True)

# ============================================================ 書き出し（VMD） ============================================================
if cfg.get('save_vmd'):
    try:
        for o in bpy.context.selected_objects: o.select_set(False)
        bpy.context.view_layer.objects.active = root; root.select_set(True)
        bpy.ops.mmd_tools.export_vmd(filepath=os.path.join(OUT, 'sabi_conte.vmd'), scale=0.08)
        print('LOG vmd ok', flush=True)
    except Exception as e:
        print('LOG vmd fail', repr(e), flush=True)

# ============================================================ 物理（髪・リボン。静かめ） ============================================================
PHYS = cfg.get('phys', True)
if PHYS:
    for o in bpy.data.objects:
        if getattr(o, 'mmd_type', '') == 'RIGID_BODY' and 'skirt' in o.mmd_rigid.name_j: o.mmd_rigid.type = '0'
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = root; root.select_set(True)
    scn.frame_set(1); bpy.ops.mmd_tools.build_rig()        # 1 コマ目の姿勢で剛体を作る
    rbw = scn.rigidbody_world; rbw.substeps_per_frame = 10; rbw.solver_iterations = 20
    if cfg.get('gravity'): scn.gravity = tuple(cfg['gravity'])      # 11-23 2S 案B：向かい風（重力を後ろへ傾けて髪・服を押す）。渡さなければ今のまま
    rbw.point_cache.frame_start = 1; rbw.point_cache.frame_end = FB + 2
    for ob in bpy.data.objects:
        if ob.rigid_body is not None and getattr(ob, 'mmd_type', '') == 'RIGID_BODY' and ob.mmd_rigid.type != '0':
            ob.rigid_body.linear_damping = max(ob.rigid_body.linear_damping, cfg.get('ld', 0.5)); ob.rigid_body.angular_damping = max(ob.rigid_body.angular_damping, cfg.get('ad', 0.6))

# ============================================================ 見た目・カメラ ============================================================
bodym = T.toonify_model(root, arm)
_emod = bodym.modifiers.get('mmd_edge_preview')
if _emod:
    for _m in bodym.data.materials[_emod.material_offset:]:
        if not _m or not _m.node_tree: continue
        _cols = []
        for _n in _m.node_tree.nodes:
            for _i in _n.inputs:
                if _i.type == 'RGBA' and not _i.is_linked: _cols.append((_n.bl_idname, _i.name, [round(x, 2) for x in _i.default_value]))
        print('LOG edge mat', _m.name, _cols[:4], flush=True)
        if cfg.get('edge_fix'):   # 11-16 SB-8：明るい輪郭線（髪の材質の線の色が白）を、髪の陰の色まで落とす
            for _n in _m.node_tree.nodes:
                for _i in _n.inputs:
                    if _i.type == 'RGBA' and not _i.is_linked and sum(_i.default_value[:3]) / 3 > cfg['edge_fix'].get('thr', 0.45):
                        _i.default_value = tuple(cfg['edge_fix'].get('col', (0.20, 0.22, 0.34))) + (_i.default_value[3],); print('LOG edge fixed', _m.name, _n.bl_idname, _i.name, flush=True)
if cfg.get('no_edge'):          # 切り分け用：MMD の輪郭線（edge preview の solidify）を外す
    _em = bodym.modifiers.get('mmd_edge_preview')
    if _em: bodym.modifiers.remove(_em); print('LOG no_edge', flush=True)
key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN')); scn.collection.objects.link(key)
key.data.energy = T.KEY_E; key.data.angle = math.radians(6); key.data.use_shadow = False
key.rotation_euler = Vector(cfg.get('key', (-0.30, -0.90, 0.45))).normalized().to_track_quat('Z', 'Y').to_euler()
bpy.context.view_layer.update()          # キーの向きを matrix_world に反映してから（しないと顔の陰影が真上からの光で計算される）
T.finish(scn, key, rim_dir=tuple(cfg.get('rim_dir', (0.45, 0.8, 0.45))), rim_energy=cfg.get('rim_energy', 3.0), rim_amount=cfg.get('rim_amount', 0.6), bloom=False)
key.data.energy = cfg.get('key_e', T.KEY_E)
if cfg.get('hair_clamp'):   # 11-16 SB-8：髪のテクスチャの白いハイライトの筋（頬の前の束で線に見える）を髪の地の明るさまで抑える（色ごとに min）
    for _m in T.STATE['toon_mats']:
        if 'hair' not in _m.name: continue
        _nt = _m.node_tree
        for _tx in [n for n in _nt.nodes if n.bl_idname == 'ShaderNodeTexImage']:
            for _lk in list(_tx.outputs['Color'].links):
                _dk = _nt.nodes.new('ShaderNodeMix'); _dk.data_type = 'RGBA'; _dk.blend_type = 'DARKEN'; _dk.inputs['Factor'].default_value = 1.0
                _dk.inputs['B'].default_value = tuple(cfg['hair_clamp']) + (1,)
                _nt.links.new(_tx.outputs['Color'], _dk.inputs['A']); _to = _lk.to_socket; _nt.links.remove(_lk); _nt.links.new(_dk.outputs['Result'], _to)
            print('LOG hair_clamp', _m.name, _tx.image.name if _tx.image else None, flush=True)
if cfg.get('hair_rim') is not None:   # 11-16 SB-8：髪の材質だけ縁の明かり（shader の rim）を弱める（頬の前の髪の束の白い線）
    for _m in T.STATE['toon_mats']:
        if 'hair' in _m.name and 'rim_amount' in _m.node_tree.nodes: _m.node_tree.nodes['rim_amount'].outputs[0].default_value = cfg['hair_rim']; print('LOG hair_rim', _m.name, flush=True)
if cfg.get('transparent'): scn.render.film_transparent = True       # 背景を抜く（合成用）
if cfg.get('dim'):          # 顔（T.FACE_MATS）以外の明るさを落とす：顔は明るいまま、服・髪は暗い空間になじませる
    for m in T.STATE['toon_mats']:
        if m.name[:-5].split('.')[0] in T.FACE_MATS: continue
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION': n.inputs['Strength'].default_value = cfg['dim']

def cam_obj(name, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02
    o = bpy.data.objects.new(name, cd); scn.collection.objects.link(o); return o
def place(o, pos, tgt):
    o.location = pos; o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
def pos_of(c, d):
    az, el = math.radians(c['az']), math.radians(c['el'])
    return Vector(c['tgt']) + d * Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))

CAMS = {}
for c in CUTS:
    o = cam_obj('cut%d' % c['n'], c['lens']); CAMS[c['n']] = o
    if c.get('fstop'):
        o.data.dof.use_dof = True; o.data.dof.aperture_fstop = c['fstop']
        o.data.dof.focus_distance = (Vector(c['focus']) - (Vector(c['pos']) if 'pos' in c else pos_of(c, c['dist']))).length   # pos なし（az・el・dist）のカットも可（11-15）
    if 'pos' in c: place(o, c['pos'], c['tgt'])
    elif c.get('keys'):
        # カメラの動きをキーで（11-15 追加）：keys＝[(秒, {az, el, dist, tgt}（省いた値は前のキーのまま）| 'base', 緩急), …]。
        #   'base' は a→b の 2 キー（Blender の既定の補間＝smoothstep で位置と回転を混ぜる）のその時刻の値。最後のキーより後は base そのまま。
        #   毎コマにキーを打つ（区間ごとの緩急を EASE で効かせるため）
        fa, fb = fr(c['a']), fr(c['b'])
        cb = dict(c, az=c.get('az_b', c['az']), el=c.get('el_b', c['el']), tgt=c.get('tgt_b', c['tgt']))
        def _pe(cc, d):
            pp = pos_of(cc, d); return pp, (Vector(cc['tgt']) - pp).to_track_quat('-Z', 'Y').to_euler()
        P0, E0 = _pe(c, c['dist']); P1, E1 = _pe(cb, c.get('dist_b', c['dist']))
        def _ss(t):
            u = min(1.0, max(0.0, (t - c['a']) / (c['b'] - c['a']))); return u * u * (3 - 2 * u)
        def _bparam(t):
            k = _ss(t); return dict(az=c['az'] + (cb['az'] - c['az']) * k, el=c['el'] + (cb['el'] - c['el']) * k,
                                    dist=c['dist'] + (c.get('dist_b', c['dist']) - c['dist']) * k, tgt=lerpv(c['tgt'], cb['tgt'], k))
        ks, prev = [], None
        for kt, kv, ke in c['keys']:
            v = _bparam(kt) if kv == 'base' else dict(prev or _bparam(kt), **kv)
            ks.append((kt, v, ke)); prev = v
        for f_ in range(fa, fb + 1):
            t = tf(f_)
            if t >= ks[-1][0]:
                k = _ss(t); o.location = P0.lerp(P1, k); o.rotation_euler = tuple(a_ + (b_ - a_) * k for a_, b_ in zip(E0, E1))
            else:
                v0, v1, k = seg(ks, t)
                cc = dict(az=v0['az'] + (v1['az'] - v0['az']) * k, el=v0['el'] + (v1['el'] - v0['el']) * k, tgt=lerpv(v0['tgt'], v1['tgt'], k))
                place(o, pos_of(cc, v0['dist'] + (v1['dist'] - v0['dist']) * k), cc['tgt'])
                for nm_, tgt_ in (('lens', o.data), ('fstop', o.data.dof), ('fdist', o.data.dof), ('shift_x', o.data)):     # 11-15 追加：キーにレンズ・絞り・ピントの距離も（省けば変えない）
                    if nm_ in v0 or nm_ in v1:
                        a_, b_ = v0.get(nm_, v1.get(nm_)), v1.get(nm_, v0.get(nm_)); val = a_ + (b_ - a_) * k
                        if nm_ == 'lens': o.data.lens = val; o.data.keyframe_insert('lens', frame=f_)
                        elif nm_ == 'shift_x': o.data.shift_x = val; o.data.keyframe_insert('shift_x', frame=f_)
                        elif nm_ == 'fstop': o.data.dof.use_dof = True; o.data.dof.aperture_fstop = val; o.data.dof.keyframe_insert('aperture_fstop', frame=f_)
                        else: o.data.dof.use_dof = True; o.data.dof.focus_distance = val; o.data.dof.keyframe_insert('focus_distance', frame=f_)
            o.keyframe_insert('location', frame=f_); o.keyframe_insert('rotation_euler', frame=f_)
    else:
        fa, fb = fr(c['a']), fr(c['b'])
        cb = dict(c, az=c.get('az_b', c['az']), el=c.get('el_b', c['el']), tgt=c.get('tgt_b', c['tgt']))   # 終わりの位置（ゆっくり回り込む・寄る）
        for f_, d, cc in ((fa, c['dist'], c), (fb, c.get('dist_b', c['dist']), cb)):
            place(o, pos_of(cc, d), cc['tgt']); o.keyframe_insert('location', frame=f_); o.keyframe_insert('rotation_euler', frame=f_)
    scn.timeline_markers.new('cut%d' % c['n'], frame=fr(c['a']))
wide = cam_obj('wide', WIDE['lens']); place(wide, pos_of(WIDE, WIDE['dist']), WIDE['tgt'])
# s1r：cam_smooth（カメラの跳ねを均す）
CAMLOG = []
for _cn, _fa, _fb in cfg.get('cam_smooth') or []:
    _o = CAMS[_cn]; _a = _fa - 1; _N = _fb - _a
    for _fc in C.fcurves(_o):
        if _fc.data_path not in ('location', 'rotation_euler'): continue
        va, vb = _fc.evaluate(_a), _fc.evaluate(_fb); m1 = _fc.evaluate(_fb + 1) - vb; D = vb - va
        if D * m1 < 0: m1 = 0.0
        m0 = 2 * D / _N - m1
        if D * m0 < 0: m0 = 0.0; m1 = 2 * D / _N if abs(2 * D / _N) < abs(m1) or m1 == 0 else m1
        old_ = [round(_fc.evaluate(f_), 5) for f_ in range(_a, _fb + 1)]
        for kp in _fc.keyframe_points:
            f_ = int(round(kp.co[0]))
            if _a < f_ < _fb:
                u = (f_ - _a) / _N; h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
                v = h00 * va + h10 * _N * m0 + h01 * vb + h11 * _N * m1
                kp.co[1] = v; kp.handle_left[1] = v; kp.handle_right[1] = v
        _fc.update()
        CAMLOG.append((_cn, _fc.data_path, _fc.array_index, old_, [round(_fc.evaluate(f_), 5) for f_ in range(_a, _fb + 1)]))
for _x in CAMLOG: print('LOG cam_smooth', _x, flush=True)
ALTC = {}
for k_, c in ALT.items():
    o = cam_obj(k_, c['lens']); ALTC[k_] = o
    if 'pos' in c: place(o, c['pos'], c['tgt'])
    else: place(o, pos_of(c, c['dist']), c['tgt'])

def cut_at(t):
    return [c for c in CUTS if c['a'] <= t < c['b']][0]

# ============================================================ 描く ============================================================
def advance(f_to, f_from=1):
    for f in range(f_from, f_to + 1): scn.frame_set(f)

if PHYS and cfg.get('phys_filter'):
    # 11-21 物理の仕上げフィルタ（tools/phys_filter.py、Bメロ担当の作り）：物理を 1 コマずつ最後まで流して物理の骨の向きを取り、
    #   鎖の外の祖先（頭・上半身2）に対する変換で 跳びを消す → σ1 コマで均す → 1 コマの上限、を掛けてから親に対する変換へ戻し、
    #   rigid_track を止め・剛体の世界を切って、そのキーで動かす。既定は切（cfg phys_filter）
    import phys_filter as PF
    PHB = [b for b in arm.pose.bones if 'mmd_tools_rigid_track' in b.constraints and not b.constraints['mmd_tools_rigid_track'].mute]
    PHB.sort(key=lambda b: len(b.parent_recursive))
    cap = {}
    for f in range(1, FB + 2):
        scn.frame_set(f); cap[f] = PF.capture_rel(arm, PHB)
    PFO = PF.opts(cfg['phys_filter'])
    cap, rep_ = PF.apply(cap, PFO); cap = {f: PF.rel_to_basis(arm, d, PHB) for f, d in cap.items()}
    for b in PHB: b.constraints['mmd_tools_rigid_track'].mute = True
    scn.rigidbody_world.enabled = False
    for f, d in cap.items():
        for b in PHB:
            l_, q_, _ = d[b.name].decompose(); b.rotation_mode = 'QUATERNION'
            b.rotation_quaternion = q_; b.location = l_; b.keyframe_insert('rotation_quaternion', frame=f); b.keyframe_insert('location', frame=f)
    PHYS = False        # 以降は物理を進めなくてよい（キーで動く）
    print('LOG phys_filter', len(PHB), 'bones', len(cap), 'frames', 'fixed(spike, limit)', rep_, flush=True)

# ============================================================ s1r：コマ打ち（cfg step。tools/sabi_conte_s2v10.py の step と同じ作り）
ANCH = {}
for _a, _b, _n in (cfg.get('step') or {}).get('segs', []):
    for _f in range(_a, _b): ANCH[_f] = _a + ((_f - _a) // _n) * _n
ANCH = {f_: a_ for f_, a_ in ANCH.items() if 1 <= f_ <= FB + 1}
PHB_N = set()
try: PHB_N = {b_.name for b_ in PHB}
except NameError: pass
def _bone_of(dp):
    if dp.startswith('pose.bones["'): return dp[12:dp.index('"]')]
    return None
def step_fc(idb, keep, amap):
    nfc = 0
    if idb is None: return 0
    for fc in C.fcurves(idb):
        if not keep(fc.data_path): continue
        kps = fc.keyframe_points; new = {}
        for i, kp in enumerate(kps):
            f_ = int(round(kp.co[0])); a_ = amap.get(f_)
            if a_ is not None and a_ != f_: new[i] = fc.evaluate(a_)
        if not new: continue
        for i, v in new.items():
            kp = kps[i]; kp.co[1] = v; kp.handle_left[1] = v; kp.handle_right[1] = v
        for i in range(len(kps)):
            if int(round(kps[i].co[0])) in amap: kps[i].interpolation = 'CONSTANT'
        fc.update(); nfc += 1
    return nfc
if ANCH:
    n1 = step_fc(arm, lambda dp: _bone_of(dp) not in PHB_N, ANCH)
    n2 = step_fc(body.data.shape_keys, lambda dp: True, ANCH)
    n3 = 0
    for _o in [o_ for o_ in scn.objects if o_.type == 'EMPTY' and o_.name.startswith('ctl_')]: n3 += step_fc(_o, lambda dp: True, ANCH)
    print('LOG step body fcurves', n1, 'shape', n2, 'empties', n3, 'frames', len(ANCH), 'phys bones kept', len(PHB_N), flush=True)
    json.dump({str(k): v for k, v in ANCH.items()}, open(os.path.join(OUT, 'anchors.json'), 'w'))

# ============================================================ s1r 11-26：cam_step（作者「カメラワークによる変化は二コマになってなくない？」）
# 人物の層を描くカメラも体と同じコマで打つ（基準のコマのカメラで描く）。本当の毎コマのカメラは TRUEC に取っておき、proj に uvt（本当のカメラでの画の位置）を足す
#   → 2D で人物の層を、打ったカメラ→本当のカメラの画の上の動き（平行移動＋拡大＋小さな回転）でずらす（tools/r1080/s1_camstep_warp.py）。
# overscan＝m：画の外を各辺 m（幅・高さの割合）だけ広く描く（ずらした時に縁が欠けないように）。解像度は呼ぶ側が (1+2m) 倍で渡す。センサー幅を (1+2m) 倍、shift_x を 1/(1+2m)
OVS = float(cfg.get('overscan') or 0.0)
if OVS:
    for _c in CAMS.values():
        _c.data.sensor_fit = 'HORIZONTAL'; _c.data.sensor_width *= (1 + 2 * OVS); _c.data.shift_x /= (1 + 2 * OVS)
        for _fc in C.fcurves(_c.data):
            if _fc.data_path == 'shift_x':
                for kp in _fc.keyframe_points: kp.co[1] /= (1 + 2 * OVS); kp.handle_left[1] /= (1 + 2 * OVS); kp.handle_right[1] /= (1 + 2 * OVS)
                _fc.update()
    print('LOG overscan', OVS, flush=True)
TRUEC = {}; TCAM = None
def _marker_cam(f):
    ms = sorted((m_.frame, m_.name) for m_ in scn.timeline_markers if m_.frame <= f)
    return CAMS[int(ms[-1][1][3:])] if ms else CAMS[1]
if cfg.get('cam_step') and ANCH:
    _fs = sorted(ANCH)
    for _f in range(1, FB + 2):
        scn.frame_set(_f); _c = _marker_cam(_f)
        TRUEC[_f] = (_c.matrix_world.copy(), _c.data.lens, _c.data.shift_x, _c.name)
    def _bake_step(idb):
        n_ = 0
        for fc in C.fcurves(idb):
            vals = {f_: fc.evaluate(ANCH.get(f_, f_)) for f_ in range(1, FB + 2)}
            kps = fc.keyframe_points; kps.clear(); kps.add(len(vals))
            for kp, (f_, v) in zip(kps, sorted(vals.items())):
                kp.co = (f_, v); kp.interpolation = 'CONSTANT'
            fc.update(); n_ += 1
        return n_
    _nc = 0
    for _c in CAMS.values(): _nc += _bake_step(_c) + _bake_step(_c.data)
    _td = list(CAMS.values())[0].data.copy(); _td.animation_data_clear(); TCAM = bpy.data.objects.new('truecam', _td); scn.collection.objects.link(TCAM)
    print('LOG cam_step fcurves', _nc, 'frames', len(TRUEC), flush=True)

def proj_rec(t):
    """今のコマ（scn.frame_set 済み）・今のカメラでの画面上の位置（uv は左上原点、z は奥行き）。目・頭・手先・ひじ・肩・伸ばす先の 1 字"""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    pts = {'eyeL': MW @ pb['目.L'].head, 'eyeR': MW @ pb['目.R'].head, 'head': MW @ pb['頭'].head, 'headtail': MW @ pb['頭'].tail,
           'neck': MW @ pb['首'].head, 'tipR': MW @ pb['中指３.R'].tail, 'wristR': MW @ pb['手首.R'].head,
           'tipL': MW @ pb['中指３.L'].tail, 'wristL': MW @ pb['手首.L'].head,
           'elbowR': MW @ pb['ひじ.R'].head, 'shoulderR': MW @ pb['腕.R'].head, 'elbowL': MW @ pb['ひじ.L'].head, 'shoulderL': MW @ pb['腕.L'].head}
    hm = MW.to_3x3() @ pb['頭'].matrix.to_3x3() @ bones['頭'].matrix_local.to_3x3().inverted()     # 頭の向き（素の姿勢からの回転）
    fw = (hm @ Vector((0, -1, 0))).normalized(); upv = (hm @ Vector((0, 0, 1))).normalized(); em = (pts['eyeL'] + pts['eyeR']) / 2
    pts.update(nose=em + fw * 0.045 - upv * 0.025, mouth=em + fw * 0.035 - upv * 0.055, chin=em + fw * 0.02 - upv * 0.085,
               brow=em + fw * 0.02 + upv * 0.03, cheekL=pts['eyeL'] + fw * 0.0 - upv * 0.04 + (pts['eyeL'] - pts['eyeR']) * 0.5,
               cheekR=pts['eyeR'] - upv * 0.04 + (pts['eyeR'] - pts['eyeL']) * 0.5)
    gk = (cfg.get('proj') or {}).get('glyph')
    if gk and gk[0][0] - 0.5 <= t <= gk[-1][0] + 0.5:
        if t <= gk[0][0]: g = gk[0][1]
        elif t >= gk[-1][0]: g = gk[-1][1]
        else:
            i = next(i for i in range(1, len(gk)) if t < gk[i][0]); u = (t - gk[i - 1][0]) / (gk[i][0] - gk[i - 1][0])
            g = [a + (b - a) * u for a, b in zip(gk[i - 1][1], gk[i][1])]
        pts['glyph'] = CM + Vector(g)
    _ft = int(round((t - TS) * FPS)) + 1
    if TCAM is not None and _ft in TRUEC:
        pts['chest'] = MW @ pb['上半身2'].head; pts['hip'] = MW @ pb['下半身'].head
        _M, _ln, _sx, _cn = TRUEC[_ft]; _src = bpy.data.objects[_cn].data
        TCAM.data.sensor_width = _src.sensor_width; TCAM.data.sensor_fit = _src.sensor_fit; TCAM.data.lens = _ln; TCAM.data.shift_x = _sx; TCAM.matrix_world = _M
        bpy.context.view_layer.update()
    rec = {}
    for k, p in pts.items():
        v = w2c(scn, scn.camera, p); rec[k] = dict(uv=[round(v.x, 4), round(1 - v.y, 4), round(v.z, 3)], rel=[round(x, 4) for x in (p - CM)])
        if TCAM is not None and _ft in TRUEC:
            v2 = w2c(scn, TCAM, p); rec[k]['uvt'] = [round(v2.x, 5), round(1 - v2.y, 5), round(v2.z, 4)]; rec[k]['uv'] = [round(v.x, 5), round(1 - v.y, 5), round(v.z, 4)]
    if TCAM is not None and _ft in TRUEC:
        rec['camt'] = dict(lens=round(TRUEC[_ft][1], 3), cut=TRUEC[_ft][3], loc=[round(x, 4) for x in TRUEC[_ft][0].translation],
                           fwd=[round(x, 5) for x in (TRUEC[_ft][0].to_3x3() @ Vector((0, 0, -1))).normalized()], ovs=OVS)
    fwd_ = (scn.camera.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    rec['cam'] = dict(lens=round(scn.camera.data.lens, 3), fstop=round(scn.camera.data.dof.aperture_fstop, 3) if scn.camera.data.dof.use_dof else None, cut=scn.camera.name,
                      fwd=[round(x, 5) for x in fwd_], loc=[round(x, 4) for x in scn.camera.matrix_world.translation], shift_x=round(scn.camera.data.shift_x, 4))
    return rec

_BROW_CLEAR = None
_BROW_HOLD = None
def _brow_hold():
    global _BROW_HOLD
    if _BROW_HOLD is None:
        _BROW_HOLD = bpy.data.materials.new('brow_hold'); _BROW_HOLD.use_nodes = True; nt = _BROW_HOLD.node_tree; nt.nodes.clear()
        o_ = nt.nodes.new('ShaderNodeOutputMaterial'); ho = nt.nodes.new('ShaderNodeHoldout'); nt.links.new(ho.outputs[0], o_.inputs[0])
    return _BROW_HOLD
def brow_swap(on, saved=None):
    """眉の材質以外を透明に（on）／元へ戻す。体以外のメッシュは隠す"""
    global _BROW_CLEAR
    if _BROW_CLEAR is None:
        _BROW_CLEAR = bpy.data.materials.new('brow_clear'); _BROW_CLEAR.use_nodes = True; nt = _BROW_CLEAR.node_tree; nt.nodes.clear()
        o_ = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(tr.outputs[0], o_.inputs[0])
        try: _BROW_CLEAR.surface_render_method = 'BLENDED'
        except Exception: pass
    if on:
        saved = dict(mats=list(bodym.data.materials), hid=[o for o in scn.objects if o.type in ('MESH', 'CURVE', 'FONT') and o != bodym and not o.hide_render])
        for o in saved['hid']: o.hide_render = True
        for i, m in enumerate(saved['mats']):
            if m is None or m.name.split('.')[0].replace('_toon', '') in cfg.get('brow_mats', ['mayu']): continue
            if m.name.split('.')[0].replace('_toon', '') in cfg.get('brow_hold', []):      # 11-23 1S：顔の肌は抜き（holdout）で、横顔で奥の眉が頭越しに透けないように（前髪・帽子は透明のまま）
                bodym.data.materials[i] = _brow_hold(); continue
            bodym.data.materials[i] = _BROW_CLEAR
        return saved
    for i, m in enumerate(saved['mats']): bodym.data.materials[i] = m
    for o in saved['hid']: o.hide_render = False

mode = cfg.get('mode', 'stills')
if mode == 'stills':
    ts = sorted(cfg['stills']); cur = 1
    for t in ts:
        f = fr(t)
        if PHYS: advance(f, cur); cur = f + 1
        else: scn.frame_set(f)
        # 検算：指（手首→中指の先）と目線が、伸ばす先／見る点を向いているか（°）
        for s in ('.L', '.R'):
            v0, v1, k = seg(PERF['hand' + s[1]], t)
            if 'aim' in v1 and (k > 0.99 or v0 == v1):
                G = CM + Vector(v1['aim']); w = MW @ pb['手首' + s].head; tip = MW @ pb['中指３' + s].tail
                print('LOG aim', t, s, 'finger→aim %.1f°' % math.degrees((tip - w).angle(G - w)), 'wrist→aim %.2fm' % (G - w).length,
                      'twist %.1f° wrist %.1f°' % (math.degrees(2 * math.acos(min(1, abs(TW[(f, s)][0].w)))), math.degrees(TW[(f, s)][1].angle)), flush=True)
        if HIPK or 'neck' in PERF:     # 11-23 lean2 の検算：首・頭の胸に対する角度、重心と支え、足首の位置（滑りの確認）
            def _ang(a_, b_): return math.degrees(pb[a_].matrix.to_3x3().col[1].angle(pb[b_].matrix.to_3x3().col[1]))
            g_ = body_com(); fz_ = [tuple(round(x, 3) for x in pb['足首' + s].head) for s in ('.L', '.R')]
            print('LOG pose', t, 'neck/chest %.1f° head/chest %.1f° chest-tilt %.1f° hip-tilt %.1f°' % (_ang('首', '上半身2'), _ang('頭', '上半身2'),
                  math.degrees(pb['上半身2'].matrix.to_3x3().col[1].angle(Vector((0, 0, 1)))), math.degrees(pb['下半身'].matrix.to_3x3().col[1].angle(Vector((0, 0, -1))))),
                  'com', tuple(round(x, 3) for x in g_), 'ankles', fz_, 'center', tuple(round(x, 3) for x in pb['センター'].location), 'leg excess cm %.1f' % (leg_excess() * 100), flush=True)
        if 'look' in PERF:
            v0, v1, k = seg(PERF['look'], t); G = CM + Vector(lerpv(v0, v1, k))
            e = (MW @ pb['目.L'].head + MW @ pb['目.R'].head) / 2
            hf = (MW.to_3x3() @ pb['頭'].matrix.to_3x3() @ bones['頭'].matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))).normalized()
            print('LOG look', t, 'face→look %.1f°' % math.degrees(hf.angle(G - e)), flush=True)
        for cn in cfg.get('cams', ['conte', 'wide']):
            if cn in ALTC and not (ALT[cn]['a'] <= t < ALT[cn]['b']): continue
            scn.camera = CAMS[cut_at(t)['n']] if cn == 'conte' else (ALTC[cn] if cn in ALTC else wide)
            scn.render.filepath = os.path.join(OUT, '%s_%07.2f.png' % (cn, t)); bpy.ops.render.render(write_still=True)
            if cfg.get('brow_layer'):     # 11-23 leanface v4：眉（mayu）だけの層（透過）。2D で前髪の上に 0.5 で重ねる（face_front_lab の brow_pass と同じ作り）
                _sw = brow_swap(True)
                scn.render.filepath = os.path.join(OUT, '%s_brow_%07.2f.png' % (cn, t)); bpy.ops.render.render(write_still=True)
                brow_swap(False, _sw)
            if cfg.get('proj'):     # 11-15 追加（plan_v7 §5 さらさら）：画面上の位置を JSON に（伸ばす先の 1 字・目・頭・手先）。2D で字を描く・顔に重ならないかの検査用
                scn.frame_set(f); bpy.context.view_layer.update()
                rec = proj_rec(t)
                pj = os.path.join(OUT, 'proj.json'); allp = json.load(open(pj)) if os.path.exists(pj) else {}
                allp['%s_%07.2f' % (cn, t)] = rec; json.dump(allp, open(pj, 'w'), ensure_ascii=False, indent=0)
    print('LOG stills done', flush=True)
elif mode == 'anim':
    if PHYS: advance(FA - 1)
    for cn in cfg.get('cams', ['conte', 'wide']):
        if cn == 'wide':
            for m in scn.timeline_markers: m.camera = None
            scn.camera = wide
        else:
            for m in scn.timeline_markers: m.camera = CAMS[int(m.name[3:])]
            scn.camera = CAMS[1]
        d = os.path.join(OUT, cn); os.makedirs(d, exist_ok=True)
        ra = cfg.get('range'); fa_, fb_ = (fr(ra[0]), fr(ra[1])) if ra else (FA, FB)   # 区間だけ描く（曲の秒）
        if PHYS and fa_ > FA: advance(fa_ - 1, FA)
        if cfg.get('per_frame', True):
            # 11-16（conte_v6_fix3 §2-11）：1 コマずつのループで描き、そのコマ・そのカメラでの画面上の位置（目・手先・ひじ・伸ばす先の 1 字）を proj_anim.json に。
            #   物理は 1 コマずつ順に進む（advance と同じ）。カメラはカットの割り（CUTS）から毎コマ明示する
            PA_ = {}
            for f_ in range(fa_, fb_ + 1):
                scn.frame_set(f_); t_ = tf(f_)
                if cn != 'wide': scn.camera = CAMS[cut_at(t_)['n']]
                bpy.context.view_layer.update()
                _RF = cfg.get('render_frames')
                if _RF is not None and f_ not in _RF: pass
                elif not cfg.get('brow_only'):      # 11-23 brow_only：眉だけの層を描き足す回（体は描かない）
                    scn.render.filepath = os.path.join(d, 'f_%04d.png' % f_); bpy.ops.render.render(write_still=True)
                if (_RF is None or f_ in _RF) and cfg.get('brow_layer') and any(a_ <= t_ <= b_ for a_, b_ in cfg.get('brow_ranges', [[0, 1e9]])):     # 眉だけの層（叫ぶ区間だけ）
                    _sw = brow_swap(True); scn.render.filepath = os.path.join(d, 'b_%04d.png' % f_); bpy.ops.render.render(write_still=True); brow_swap(False, _sw)
                PA_[str(f_)] = dict(proj_rec(t_), t=round(t_, 4))
                if f_ % 48 == 0: print('LOG frame', f_, round(t_, 2), flush=True)
            json.dump(PA_, open(os.path.join(d, 'proj_anim.json'), 'w'), ensure_ascii=False)
        else:
            scn.frame_start, scn.frame_end = fa_, fb_; scn.render.filepath = d + '\\f_'
            bpy.ops.render.render(animation=True)
        print('LOG anim done', cn, flush=True)
if mode == 'build':     # 11-21：検査用。カットの割りでカメラを切り替える（tools/wrist_probe.py が scn.camera で画に入っているかを見る）
    for m in scn.timeline_markers: m.camera = CAMS[int(m.name[3:])]
    scn.camera = CAMS[1]; scn.frame_start, scn.frame_end = FA, FB
if cfg.get('save_blend'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'sabi_conte_baked.blend'), copy=True)
print('LOG end', flush=True)
