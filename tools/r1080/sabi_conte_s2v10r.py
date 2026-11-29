"""[r1080 11-26 T08] tools/sabi_conte_s2v10.py の写し。違い 1：top_ext の確かめ（908 行）：画の高さ＝540＋H を「幅の 16:9＋H」に（1920×1560・top_ext 480 で描けるように）。
shift_y＝(H/2)/W は 240/960 と 480/1920 で同じ 0.125 なので画の取り方は変わらない。
違い 2（11-26 作者「カメラも 2 コマ打ち」）：cfg cam_step・overscan（tools/sabi_conte_s1r.py と同じ）。cfg に無ければ元と同じ。
--- 以下、元の説明 ---
（s2v10 11-25：s2v9c の複製＋cfg top_ext（s2v9c7 と同じ、画の上に余白）・step（体・顔・口をコマ打ちに。物理は毎コマなめらかな体で流してから体だけ打つ）・eye_scr（目線の的を画の位置で：カメラの光線の上の点）。作者 11-25「りりせのコマってちゃんとコマ落としになってる？？ぬるぬる動いてね？」「目線の動きがキモい」）（s2v9c 11-24：s2v9 の複製＋lip_boost の opts cons（子音の形））（s2v9 11-24：s2v7anim の複製＋口の検査の cfg mat_flat・mouth_dump）（s2v7anim 11-24：s2v7face の複製＋cfg dbg_frames（目の解の検査の出力）・eye_fix（指定のコマの目を後のコマに合わせる）。tools/sabi2_v7anim.py から）（s2v7face 11-24：stills に cfg facevar=[{tag, face|None, mouth, lipk}] を足し、同じコマで顔の配合だけ替えて OUT/<tag>/ へ描く）（2S v6 用：tools/sabi_conte_s2v5.py の複製＋stills・anim の proj に黒目の向き（gaze_row）を足す。11-24）（2S v4 用：tools/sabi_conte_kime.py の複製＋目の追従の逆向きの直し（eye_mirror）・目だけの見る点（PERF eye／eye_inf）・材質ごとの明るさ（mat_dim）・材質ごとのリム（mat_rim）・カメラの傾き（CUTS roll）。11-23 夜）サビ（98.8〜129.5 秒）の動くコンテ。一続きの芝居を 1 本作り、複数のカメラでつなぐ（つながりのカット割り）。Blender の Python で実行。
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
_ca = sys.argv[sys.argv.index('--') + 1]
cfg = json.load(open(_ca[1:], encoding='utf-8')) if _ca.startswith('@') else json.loads(_ca); sys.path.insert(0, cfg['tools'])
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
# s2v4：目の追従が逆に効く（DAMPED_TRACK で黒目が見る点と反対へ流れる。kime.md）→ 見る点を目の素の向きのまわりに折り返した点を追わせる（cfg eye_mirror）。
#   PERF['eye']（世界に固定した点、look と同じ座標）があれば目はそこを見る（無ければ look）。PERF['eye_inf']＝[(秒, 重み, 緩急)…] で追従の重みを時間で
EYE_T = {}
if 'look' in PERF and cfg.get('eye_mirror'):
    for bn in ('目.L', '目.R'):
        o = empty('eye_tgt' + bn[-2:], 0.02, 'SPHERE'); EYE_T[bn] = o
        pb[bn].constraints['eye_look'].target = o
EYE_R = {bn: (MW.to_3x3() @ (bones[bn].tail_local - bones[bn].head_local)).normalized() for bn in ('目.L', '目.R')}
EYE_P = {bn: MW @ bones[bn].head_local for bn in ('目.L', '目.R')}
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
def lip(t):
    out = {k: 0.0 for k in VOW.values()}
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
        out[m] = max(out[m], amp * k)
        if ly[0] in 'mbp' and a <= t < a + 0.05: out[m] = 0.0          # 唇を閉じる子音
    # 11-23 leanface：叫ぶ区間（cfg lip_boost＝[[秒a, 秒b, 強さ], …]）は口を大きく。母音の形を face_front の v3a の配合に置き換え、
    #   長い音でも閉じていかない（hold を 1 に）。外挿で下の歯が唇から出るのを 下歯無し で消す。区間の端 0.12 秒で混ぜる
    for _lb in cfg.get('lip_boost') or []:
        a_, b_, g_ = _lb[:3]; _shp = _lb[3] if len(_lb) > 3 else (cfg.get('lip_shape') or V3A)
        if a_ - 0.12 <= t <= b_ + 0.12:
            wb = min(1.0, (t - a_ + 0.12) / 0.12, (b_ + 0.12 - t) / 0.12)
            full = {k_: 0.0 for k_ in out}
            _nrm = len(_lb) > 4 and (_lb[4] or {}).get('norm')      # s2v9：母音の替わり目で二つの形を max で重ねない（あ＋△＋え が同時に立って口が裂ける）。重みの和が 1 を超えたら割って混ぜる
            _ks = []
            for n in NOTES:
                ly = n['lyric']; v = VOW.get(ly[-1]) if ly and ly != 'br' else None
                if v is None: continue
                a, b = n['start'] - 0.05, n['end'] - 0.03
                if not (a - 0.1 <= t <= b + 0.12): continue
                k = 0.0 if t < a else (t - a) / 0.07 if t < a + 0.07 else 1.0 if t < b else max(0.0, 1.0 - (t - b) / 0.10)
                k = min(1.0, k)
                if _nrm: _ks.append((k, ly[-1])); continue
                for mm, vv in _shp[ly[-1]].items(): full[mm] = max(full.get(mm, 0.0), vv * g_ * k)
                full['下歯無し'] = max(full.get('下歯無し', 0.0), k)
            if _nrm and _ks:
                _sk = sum(k for k, _ in _ks); _mk = max(k for k, _ in _ks); _dv = max(1.0, _sk)
                for k, vw in _ks:
                    for mm, vv in _shp[vw].items(): full[mm] = full.get(mm, 0.0) + vv * g_ * k / _dv
                full['下歯無し'] = max(full.get('下歯無し', 0.0), _mk if _shp.get('_teeth', 1.0) else 0.0)
            _cs = len(_lb) > 4 and (_lb[4] or {}).get('cons')      # s2v9c：子音の形（作者「子音のところ少し工夫して、あああえーだしね」）。音の頭（svp の start）の前後だけ、母音の口を縮め・形を足す。母音の山は変えない
            if _cs:
                for n in NOTES:
                    ly = n['lyric']
                    if not ly or ly == 'br' or len(ly) < 2 or ly[0] not in _cs: continue
                    P_ = _cs[ly[0]]; tc = n['start']
                    t0 = tc - P_['pre']; t1 = t0 + P_.get('rise', 0.04); t2_ = t1 + P_.get('hold', 0.0); t3 = t2_ + P_['post']
                    if not (t0 < t < t3): continue
                    c = (t - t0) / (t1 - t0) if t < t1 else 1.0 if t < t2_ else 1.0 - (t - t2_) / (t3 - t2_)
                    c = c * c * (3 - 2 * c)
                    for mm in V3A_M + ['△']:
                        if mm in full: full[mm] *= 1.0 - P_['depth'] * c
                    for mm, vv in (P_.get('add') or {}).items(): full[mm] = full.get(mm, 0.0) + vv * c
            out = {k_: out.get(k_, 0.0) * (1 - wb) + full.get(k_, 0.0) * wb for k_ in set(out) | set(full)}
    return out
V3A_M = ['あ', 'い', 'う', 'え', 'お']
V3A = {'a': {'あ': 1.4}, 'i': {'い': 1.0, 'あ': 0.3}, 'u': {'う': 1.0, 'お': 0.5}, 'e': {'え': 1.2, 'あ': 0.5}, 'o': {'お': 1.3, 'あ': 0.4}}

def hand_at(side, t):
    v0, v1, k = seg(PERF['hand' + side], t)
    p = Vector(lerpv(v0['p'], v1['p'], k))
    q = qslerp(hand_quat('.' + side, v0['f'], v0['n']), hand_quat('.' + side, v1['f'], v1['n']), k)
    return p, q

body = [o for o in root.children_recursive if o.type == 'MESH' and o.data.shape_keys][0]
KB = body.data.shape_keys.key_blocks
MORPHS = sorted({k for _, d, _ in PERF['face'] for k in d} | set(VOW.values()) | ({'下歯無し'} | {m for d in (cfg.get('lip_shape') or {}).values() for m in d} | {m for _lb in cfg.get('lip_boost') for d in (_lb[3].values() if len(_lb) > 3 else []) if isinstance(d, dict) for m in d} | {m for _lb in cfg.get('lip_boost') if len(_lb) > 4 for P_ in ((_lb[4] or {}).get('cons') or {}).values() for m in (P_.get('add') or {})} | {'△'} | set(V3A_M) if cfg.get('lip_boost') else set()))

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
        if EYE_T:
            dq = qh @ Q_HEAD0.inverted(); Hr = MW @ bones['頭'].head_local
            Ge = CM + Vector(lerpv(*seg(PERF['eye'], t)[:2], seg(PERF['eye'], t)[2])) if 'eye' in PERF else G
            ei = (lambda v0_, v1_, k_: v0_ + (v1_ - v0_) * k_)(*seg(PERF['eye_inf'], t)) if 'eye_inf' in PERF else EYE_INF
            for bn, o in EYE_T.items():
                E = Hw + dq @ (EYE_P[bn] - Hr); r = (dq @ EYE_R[bn]).normalized()
                dv = Ge - E; dl = dv.length; dn = dv / dl
                EMX = math.radians(cfg.get('eye_max', 18.0)); ang_ = r.angle(dn)
                if ang_ > EMX:      # 目の回り過ぎ（黒目がまぶたの下へ）を止める：素の向きから eye_max° まで
                    ax_ = r.cross(dn).normalized(); dn = Quaternion(ax_, EMX) @ r
                dm = (2 * dn.dot(r) * r - dn).normalized()
                o.location = E + dm * dl; o.keyframe_insert('location', frame=f)
                c_ = pb[bn].constraints['eye_look']; c_.influence = ei; c_.keyframe_insert('influence', frame=f)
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
# s2v3：顔のボーン（眉）の形を時間の重みで（cfg face_bones_t=[[名, 軸, 度, [x,y,z]], …]、face_bones_w=[[秒, 重み], …]（線形））。
#   目をきつく閉じる間だけ眉を寄せる。重み 0＝素の眉
if cfg.get('face_bones_t'):
    _W = cfg['face_bones_w']
    def _fw(t):
        if t <= _W[0][0]: return _W[0][1]
        for (a_, wa), (b_, wb) in zip(_W, _W[1:]):
            if t < b_: return wa + (wb - wa) * (t - a_) / (b_ - a_)
        return _W[-1][1]
    _FB = []
    for bn, ax, deg, mv in cfg['face_bones_t']:
        if bn not in pb: continue
        Rl_ = bones[bn].matrix_local.copy(); h_ = Rl_.to_translation()
        M_ = Matrix.Translation(Vector(mv)) @ Matrix.Translation(h_) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h_) @ Rl_
        Bm = Rl_.inverted() @ M_; _FB.append((bn, Bm.to_quaternion(), Bm.to_translation()))
    for f in frames:
        w = _fw(tf(f))
        for bn, q_, l_ in _FB:
            pb[bn].rotation_mode = 'QUATERNION'; pb[bn].rotation_quaternion = Quaternion().slerp(q_, w); pb[bn].location = l_ * w
            pb[bn].keyframe_insert('rotation_quaternion', frame=f); pb[bn].keyframe_insert('location', frame=f)
    print('LOG face_bones_t', cfg['face_bones_t'], flush=True)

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
# s2v3：キーライトの向きをカットごとに（cfg key_cuts=[[秒 a, [x,y,z]], …]、その秒から次まで一定）。トゥーンの key_dir の入力にキーを打つ
if cfg.get('key_cuts'):
    _kc = sorted(cfg['key_cuts'], key=lambda x: x[0])
    for f in frames:
        t = tf(f); v = _kc[0][1]
        for a_, vv in _kc:
            if t >= a_ - 1e-6: v = vv
        kd = Vector(v).normalized()
        for m in T.STATE['toon_mats']:
            N = m.node_tree.nodes
            if 'key_dir' in N:
                for k in range(3):
                    N['key_dir'].inputs[k].default_value = kd[k]; N['key_dir'].inputs[k].keyframe_insert('default_value', frame=f)
    for m in T.STATE['toon_mats']:
        ad = m.node_tree.animation_data
        if ad and ad.action:
            try:
                for fc in ad.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
            except Exception as e: print('LOG key_cuts interp', repr(e), flush=True)
    print('LOG key_cuts', _kc, flush=True)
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

if cfg.get('mat_dim'):      # s2v4：材質ごとの明るさ（[[名前の頭, 倍], …]。服と帽子の白を沈める）
    for m in T.STATE['toon_mats']:
        bn_ = m.name.split('.')[0].replace('_toon', '')
        for pre, k_ in cfg['mat_dim']:
            if bn_.startswith(pre):
                for n in m.node_tree.nodes:
                    if n.type == 'EMISSION': n.inputs['Strength'].default_value = k_
                print('LOG mat_dim', bn_, k_, flush=True); break
if cfg.get('mat_rim'):      # s2v4：材質ごとのリムの量（{名前: 量}。口の中の青み）
    for m in T.STATE['toon_mats']:
        bn_ = m.name.split('.')[0].replace('_toon', '')
        if bn_ in cfg['mat_rim'] and 'rim_amount' in m.node_tree.nodes:
            m.node_tree.nodes['rim_amount'].outputs[0].default_value = cfg['mat_rim'][bn_]; print('LOG mat_rim', bn_, flush=True)

if cfg.get('mat_tint'):     # s2v4：材質の色に掛ける（{名前: [r, g, b]}。口の中の青み → 暖かい暗い色へ）
    for m in T.STATE['toon_mats']:
        bn_ = m.name.split('.')[0].replace('_toon', '')
        if bn_ in cfg['mat_tint']:
            nt_ = m.node_tree
            for n in [n for n in nt_.nodes if n.type == 'EMISSION']:
                lk = n.inputs['Color'].links
                if not lk: continue
                src_ = lk[0].from_socket; nt_.links.remove(lk[0])
                mu = nt_.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
                mu.inputs['B'].default_value = tuple(cfg['mat_tint'][bn_]) + (1,)
                nt_.links.new(src_, mu.inputs['A']); nt_.links.new(mu.outputs['Result'], n.inputs['Color'])
            print('LOG mat_tint', bn_, flush=True)

if cfg.get('mouth_rim0'):    # s2v9：口の中（face_z のうち口のモーフで動く面）だけリムを 0 に。face_z はまつ毛も含むので材質ごとには切れない → 口の面を複製した材質へ移す
    import numpy as _np
    me_ = body.data; nv_ = len(me_.vertices)
    B_ = _np.empty(nv_ * 3, dtype=_np.float32); KB[0].data.foreach_get('co', B_); B_ = B_.reshape(-1, 3)
    mv_ = _np.zeros(nv_, dtype=bool)
    for kn in cfg['mouth_rim0']:
        X_ = _np.empty(nv_ * 3, dtype=_np.float32); KB[kn].data.foreach_get('co', X_); mv_ |= _np.linalg.norm(X_.reshape(-1, 3) - B_, axis=1) > 1e-5
    si_ = [i for i, s_ in enumerate(body.material_slots) if s_.material and s_.material.name.split('.')[0] == 'face_z_toon'][0]
    mz_ = body.material_slots[si_].material.copy(); mz_.name = 'face_zm_toon'
    if 'rim_amount' in mz_.node_tree.nodes: mz_.node_tree.nodes['rim_amount'].outputs[0].default_value = 0.0
    me_.materials.append(mz_); ni_ = len(me_.materials) - 1; n_ = 0
    for poly in me_.polygons:
        if poly.material_index == si_ and all(mv_[v] for v in poly.vertices): poly.material_index = ni_; n_ += 1
    print('LOG mouth_rim0', 'faces', n_, 'verts', int(mv_.sum()), flush=True)
if cfg.get('mat_flat'):     # s2v9（口の検査）：材質を平らな色に（{名前: [r, g, b]}）。どの材質が画のどこかを見る
    for m in T.STATE['toon_mats']:
        bn_ = m.name.split('.')[0].replace('_toon', '')
        if bn_ in cfg['mat_flat']:
            nt_ = m.node_tree
            for n in [n for n in nt_.nodes if n.type == 'EMISSION']:
                for l_ in list(n.inputs['Color'].links): nt_.links.remove(l_)
                n.inputs['Color'].default_value = tuple(cfg['mat_flat'][bn_]) + (1,)
            print('LOG mat_flat', bn_, flush=True)
if cfg.get('mouth_dump'):   # s2v9（口の検査）：モーフの名前、口のモーフが動かす頂点の材質ごとの数と量、口の材質の設定
    import numpy as _np
    print('LOG morphs', [k.name for k in KB], flush=True)
    me_ = body.data; nv_ = len(me_.vertices)
    vm_ = _np.full(nv_, -1, dtype=_np.int32)
    for poly in me_.polygons:
        for vi in poly.vertices: vm_[vi] = poly.material_index
    mn_ = [s_.material.name if s_.material else None for s_ in body.material_slots]
    print('LOG mats', list(enumerate(mn_)), flush=True)
    B_ = _np.empty(nv_ * 3, dtype=_np.float32); KB[0].data.foreach_get('co', B_); B_ = B_.reshape(-1, 3)
    for kn in cfg['mouth_dump']:
        if kn not in KB: print('LOG morph missing', kn, flush=True); continue
        X_ = _np.empty(nv_ * 3, dtype=_np.float32); KB[kn].data.foreach_get('co', X_); X_ = X_.reshape(-1, 3)
        d_ = _np.linalg.norm(X_ - B_, axis=1); idx = _np.where(d_ > 1e-5)[0]
        per = {}
        for i in idx: per.setdefault(mn_[vm_[i]] if vm_[i] >= 0 else None, []).append(float(d_[i]))
        print('LOG morphmat', kn, {k: (len(v), round(max(v), 4), round(sum(v) / len(v), 4)) for k, v in per.items()},
              'mean_dir', [round(float(x), 4) for x in (X_[idx] - B_[idx]).mean(0)] if len(idx) else None, flush=True)
    for m in T.STATE['toon_mats']:
        bn_ = m.name.split('.')[0].replace('_toon', '')
        if bn_ in ('face_z', 'face_z2', 'ha', 'tan', 'face'):
            N_ = m.node_tree.nodes
            ra_ = N_['rim_amount'].outputs[0].default_value if 'rim_amount' in N_ else None
            tx_ = [n.image.name for n in N_ if n.type == 'TEX_IMAGE' and n.image]
            print('LOG matinfo', bn_, 'rim', ra_, 'tex', tx_, 'blend', m.blend_method if hasattr(m, 'blend_method') else None,
                  'backface', m.use_backface_culling, flush=True)

def cam_obj(name, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02
    o = bpy.data.objects.new(name, cd); scn.collection.objects.link(o); return o
_ROLL = [0.0]
def place(o, pos, tgt):
    o.location = pos; o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    if _ROLL[0]: o.rotation_euler = (o.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(_ROLL[0]), 3, 'Z')).to_euler()
def pos_of(c, d):
    az, el = math.radians(c['az']), math.radians(c['el'])
    return Vector(c['tgt']) + d * Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))

CAMS = {}
for c in CUTS:
    o = cam_obj('cut%d' % c['n'], c['lens']); CAMS[c['n']] = o; _ROLL[0] = c.get('roll', 0.0)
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
_ROLL[0] = 0.0
wide = cam_obj('wide', WIDE['lens']); place(wide, pos_of(WIDE, WIDE['dist']), WIDE['tgt'])
ALTC = {}
for k_, c in ALT.items():
    o = cam_obj(k_, c['lens']); ALTC[k_] = o
    if 'pos' in c: place(o, c['pos'], c['tgt'])
    else: place(o, pos_of(c, c['dist']), c['tgt'])

if cfg.get('top_ext'):      # s2v9c7 と同じ：画の上に H px 足す（解像度 h＝540＋H、横の画角は同じ＝センサーは横合わせ）。カメラの shift_y で中心を H/2 上へ → 下の 540 行が元の画と同じ
    _H = int(cfg['top_ext']); _OV = 1 + 2 * float(cfg.get('overscan') or 0.0); _W = scn.render.resolution_x / _OV      # [r1080] overscan のときは元の幅
    assert abs(scn.render.resolution_y - (round(_W * 9 / 16) + _H) * _OV) <= 1.01 and scn.render.resolution_x > scn.render.resolution_y, (scn.render.resolution_y, _H)      # [r1080] 540 固定 → 幅の 16:9（960→540、1920→1080）
    for _o in [o_ for o_ in scn.objects if o_.type == 'CAMERA']:
        _o.data.sensor_fit = 'HORIZONTAL'; _o.data.shift_y += (_H / 2) / _W
    print('LOG top_ext', _H, 'shift_y', round((_H / 2) / _W, 6), flush=True)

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

# ============================================================ s2v5：黒目の向き（測る・狙う） ============================================================
# 11-23 夜 作者「カメラ目線激キモ！」。v4 までの検査は頭の向きだけで、黒目の向きを測っていなかった。
# このモデルの黒目（材質 eye、目D.L／目D.R に重み 1）は、目D が 目.L／目.R の回転の 0.4 だけを受け（MMD の付与）、
#   目D の根元は黒目の 6.5cm 後ろ（頭の中）にある。黒目は目の穴の中を横へ滑る（球の目玉ではない）。
# 見た目の目線＝人の目に置きかえた向き：顔の正面（素の黒目の位置）から黒目がずれた量 s を、目玉の半径 GZ_R の球の上の動きとみて
#   φ＝asin(|s|/GZ_R) だけ、ずれた向きへ傾ける。GZ_R＝1.33cm（目の穴 4.7cm・黒目 2.7cm → 黒目が動ける幅 1.0cm を、人の目の 9mm／半径 12mm と同じ割合に）
GZ_R = cfg.get('gaze_R', 0.0133)
_BM = [o_ for o_ in root.children_recursive if o_.type == 'MESH' and len(o_.data.vertices) > 1000][0]
_mi = {(s_.name[:-5] if s_.name.endswith('_toon') else s_.name): i_ for i_, s_ in enumerate(_BM.material_slots)}; _gi = {g_.name: g_.index for g_ in _BM.vertex_groups}
IRIS_IDX, HOLE_IDX, C_REST = {}, {}, {}
for s in ('.L', '.R'):
    g_ = _gi['目D' + s]; sx_ = 1 if s == '.L' else -1
    vw = {}
    for v_ in _BM.data.vertices:
        for gg in v_.groups:
            if gg.group == g_ and gg.weight > 0.5: vw[v_.index] = 1
    ids = sorted({i_ for p_ in _BM.data.polygons if p_.material_index == _mi['eye'] and all(i_ in vw for i_ in p_.vertices) for i_ in p_.vertices})
    IRIS_IDX[s] = ids
    C_REST[s] = sum((_BM.matrix_world @ _BM.data.vertices[i_].co for i_ in ids), Vector()) / len(ids)
    # 目の穴（肌 face の縁）：その目の黒目から 3.5cm 以内の、面が 1 枚だけの辺の頂点
    ecount = {}
    for p_ in _BM.data.polygons:
        if p_.material_index != _mi['face']: continue
        for ek in p_.edge_keys: ecount[ek] = ecount.get(ek, 0) + 1
    hv = set()
    for ek, n_ in ecount.items():
        if n_ != 1: continue
        mid_ = _BM.matrix_world @ ((_BM.data.vertices[ek[0]].co + _BM.data.vertices[ek[1]].co) / 2)
        if (mid_ - C_REST[s]).length < 0.035: hv |= set(ek)
    HOLE_IDX[s] = sorted(hv)
    print('LOG gaze sets', s, 'iris', len(ids), 'hole', len(hv), 'iris rest', tuple(round(x, 4) for x in C_REST[s]), flush=True)
EYE_DIV = {s: pb['目D' + s].mmd_bone.additional_transform_influence for s in ('.L', '.R')}
print('LOG gaze eyeD ratio', EYE_DIV, 'R', GZ_R, flush=True)

def _head_A():
    return (MW @ pb['頭先'].matrix) @ (MW @ bones['頭先'].matrix_local).inverted()

def gaze_now(s, campos=None):
    """今のコマの、片目の見た目の目線。戻り値 dict：E（目の位置）、g（見た目の目線）、f（顔の正面）、phi（目の回り、人の目に置きかえて°）、
       yaw/pitch（頭に対する目線、°、＋＝本人の左／上）、cam（目線とカメラへの向きの角、°）、face_cam（顔の正面とカメラ）、flat（カメラから見た黒目のずれを角に）"""
    A = _head_A(); A3 = A.to_3x3()
    c0 = A @ C_REST[s]
    c = (MW @ pb['目D' + s].matrix) @ (MW @ bones['目D' + s].matrix_local).inverted() @ C_REST[s]
    f = (A3 @ Vector((0, -1, 0))).normalized(); hx = (A3 @ Vector((1, 0, 0))).normalized(); hz = (A3 @ Vector((0, 0, 1))).normalized()
    sv = c - c0; sp = sv - f * sv.dot(f)
    sn = min(0.999, sp.length / GZ_R)
    g = (f * math.sqrt(1 - sn * sn) + (sp.normalized() * sn if sp.length > 1e-9 else Vector())).normalized()
    r = dict(E=c0, g=g, f=f, phi=math.degrees(math.asin(sn)), yaw=math.degrees(math.atan2(g.dot(hx), g.dot(f))), pitch=math.degrees(math.asin(max(-1, min(1, g.dot(hz))))), c=c)
    if campos is not None:
        tc = campos - c0; vd = tc.normalized(); o_ = sv - vd * sv.dot(vd)
        eb = (MW @ pb['目' + s].tail - MW @ pb['目' + s].head).normalized()
        r.update(cam=math.degrees(g.angle(tc)), face_cam=math.degrees(f.angle(tc)), flat=math.degrees(math.asin(min(1.0, o_.length / GZ_R))), bone_cam=math.degrees(eb.angle(tc)))
    return r

# 目線を狙う（cfg eye_v5）：PERF['eye']（世界の点）を「見たい点」とし、見た目の目線（上の gaze_now の意味で）がそこを向くよう 目.L／目.R の Damped Track の点を毎コマ置く。
#   eye_inf＝顔の正面から見たい点までの回りのうち、目で受け持つ割合。max_rot＝目の回りの上限（人の目に置きかえて°）。
#   min_cam＝カメラへの向きから必ずこれだけ外す（°）。下回るコマは、カメラから離れる向きへ目線を回す（カメラ目線の禁止の歯止め）。
#   v4 の eye_mirror（見る点を素の向きのまわりに折り返す）は使わない：折り返しが黒目をカメラ側へ送っていた。
# ============================================================ s2v10：コマ打ち（cfg step）
# step＝{segs: [[f_a, f_b, n], …]（3D のコマ。f_a〜f_b−1 を n コマに 1 回、基準は f_a）, eye_free: [[f_a, f_b], …]（目だけ毎コマ）}。
# 物理（髪・リボン）は上の phys_filter で、なめらかな体のまま 1 コマずつ流して焼いてある（親に対する向き）→ ここで体・顔・口だけ打つ。カメラ・字・物理は毎コマ。
# 目は体を打った後で毎コマ解き（打った頭に対して）、そのあと eye_free の外だけ打つ。
ANCH = {}
for _a, _b, _n in (cfg.get('step') or {}).get('segs', []):
    for _f in range(_a, _b): ANCH[_f] = _a + ((_f - _a) // _n) * _n
ANCH = {f_: a_ for f_, a_ in ANCH.items() if 1 <= f_ <= FB + 1}
EYE_FREE = [tuple(x) for x in (cfg.get('step') or {}).get('eye_free', [])]
PHB_N = set()
try: PHB_N = {b_.name for b_ in PHB}
except NameError: pass
def _bone_of(dp):
    if dp.startswith('pose.bones["'): return dp[12:dp.index('"]')]
    return None
def step_fc(idb, keep, amap):
    nfc = 0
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
# s2v10：カット 7 の目線（cfg eye_world、out/conte/sabi2/gaze_review/design.md）。帯を見続け、「う」で昇る色に付いて上へ。
#   G0＝コマ g0f（223.62）の頭の姿勢（打つ前＝なめらかな体）で、頭に対して yaw・pitch の向きを世界の向きに直した定数。両目に同じ向き。
#   G(t)＝G0 を水平の向きのまま e(t)＝rise_deg×S((t2−rise_t0)/rise_dur) だけ上へ（S＝u²(3−2u)）。歯止め（max_rot・pitch・min_cam・near）は通さない。
EW = cfg.get('eye_world'); EWF = set(); G0W = None
if EW:
    scn.frame_set(int(EW['g0f'])); bpy.context.view_layer.update()
    _A = (MW @ pb['頭先'].matrix) @ (MW @ bones['頭先'].matrix_local).inverted(); _A3 = _A.to_3x3()
    _f = (_A3 @ Vector((0, -1, 0))).normalized(); _hx = (_A3 @ Vector((1, 0, 0))).normalized(); _hz = (_A3 @ Vector((0, 0, 1))).normalized()
    _y, _p = math.radians(EW['yaw']), math.radians(EW['pitch'])
    G0W = (_f * math.cos(_p) * math.cos(_y) + _hx * math.cos(_p) * math.sin(_y) + _hz * math.sin(_p)).normalized()
    EWF = set(range(int(EW['frames'][0]), int(EW['frames'][1]) + 1))
    print('LOG eye_world G0', tuple(round(x, 5) for x in G0W), 'elev', round(math.degrees(math.asin(G0W.z)), 2), 'frames', len(EWF), flush=True)
def G_world(t2):
    u = min(1.0, max(0.0, (t2 - EW['rise_t0']) / EW['rise_dur'])); e = math.radians(EW['rise_deg']) * u * u * (3 - 2 * u)
    h = Vector((G0W.x, G0W.y, 0.0)).normalized(); el = math.asin(max(-1.0, min(1.0, G0W.z))) + e
    return (h * math.cos(el) + Vector((0, 0, 1)) * math.sin(el)).normalized()

MOUTH_LOG = {}
if ANCH:
    _MM = [m for m in ('あ', 'い', 'う', 'え', 'お', '△') if m in KB]
    _sm = {}
    for _f in range(1, FB + 2):
        _sm[_f] = {m: 0.0 for m in _MM}
    for fc in C.fcurves(body.data.shape_keys):
        _m = fc.data_path.split('"')[1] if '"' in fc.data_path else None
        if _m in _MM:
            for _f in _sm: _sm[_f][_m] = fc.evaluate(_f)
    n1 = step_fc(arm, lambda dp: _bone_of(dp) not in PHB_N, ANCH)
    # 口（母音・△・下歯無し）は mouth_free の区間（キメのカット 1・3）だけ毎コマ（作者「子音のところ少し工夫して」の ら の 1 コマの細めを残す）
    _MF = [tuple(x) for x in (cfg.get('step') or {}).get('mouth_free', [])]
    _MOUTH = {'あ', 'い', 'う', 'え', 'お', '△', '下歯無し'}
    _AM = {f_: a_ for f_, a_ in ANCH.items() if not any(x_ <= f_ < y_ for x_, y_ in _MF)}
    _ism = lambda dp: '"' in dp and dp.split('"')[1] in _MOUTH
    n2 = step_fc(body.data.shape_keys, lambda dp: not _ism(dp), ANCH) + step_fc(body.data.shape_keys, _ism, _AM)
    print('LOG step mouth_free', _MF, 'mouth frames on 1s', len(ANCH) - len(_AM), flush=True)
    n3 = 0
    for _o in [o_ for o_ in scn.objects if o_.type == 'EMPTY' and o_.name.startswith('ctl_')]: n3 += step_fc(_o, lambda dp: True, ANCH)
    # 口の検査：なめらかな口と打った口の差（コマごとの最大）
    for _f in sorted(ANCH):
        a_ = _AM.get(_f, _f); MOUTH_LOG[_f] = round(max(abs(_sm[_f][m] - _sm[a_][m]) for m in _MM), 3) if _MM else 0
    print('LOG step body fcurves', n1, 'shape', n2, 'empties', n3, 'frames', len(ANCH), 'phys bones kept', len(PHB_N), flush=True)
    _big = sorted(((v, round(tf(f_) + 98.824, 3), f_) for f_, v in MOUTH_LOG.items()), reverse=True)[:12]
    print('LOG step mouth diff top', _big, flush=True)
    json.dump({str(k): v for k, v in MOUTH_LOG.items()}, open(os.path.join(OUT, 'step_mouth.json'), 'w'))
    json.dump({str(k): {m: round(v, 4) for m, v in d.items()} for k, d in _sm.items() if k in ANCH}, open(os.path.join(OUT, 'mouth_smooth.json'), 'w'))
    json.dump({str(k): v for k, v in ANCH.items()}, open(os.path.join(OUT, 'anchors.json'), 'w'))

# ============================================================ [r1080 11-26] cam_step・overscan（tools/sabi_conte_s1r.py の 840〜874 の写し。作者 11-26「カメラワークによる変化は二コマになってなくない？」→ りりせの出る所は全部）
# 人物の層を描くカメラも体と同じコマ（ANCH）で打つ。本当の毎コマのカメラは TRUEC に取っておき、proj に uvt（本当のカメラでの画の位置）と camt を足す
#   → 2D で人物の層を、打ったカメラ→本当のカメラの画の上の動きでずらす（tools/r1080/s2_camstep_warp.py）。
# overscan＝m：画の外を各辺 m だけ広く描く。解像度は呼ぶ側が (1+2m) 倍で渡す。センサー幅を (1+2m) 倍、shift_x・shift_y を 1/(1+2m)（top_ext の shift_y も同じ）
OVS = float(cfg.get('overscan') or 0.0)
if OVS:
    for _c in CAMS.values():
        _c.data.sensor_fit = 'HORIZONTAL'; _c.data.sensor_width *= (1 + 2 * OVS); _c.data.shift_x /= (1 + 2 * OVS); _c.data.shift_y /= (1 + 2 * OVS)
        for _fc in C.fcurves(_c.data):
            if _fc.data_path in ('shift_x', 'shift_y'):
                for kp in _fc.keyframe_points: kp.co[1] /= (1 + 2 * OVS); kp.handle_left[1] /= (1 + 2 * OVS); kp.handle_right[1] /= (1 + 2 * OVS)
                _fc.update()
    print('LOG overscan', OVS, flush=True)
TRUEC = {}; TCAM = None
def _marker_cam(f):
    ms = sorted((m_.frame, m_.name) for m_ in scn.timeline_markers if m_.frame <= f)
    return CAMS[int(ms[-1][1][3:])] if ms else CAMS[1]
if cfg.get('cam_step') and ANCH:
    for _f in range(1, FB + 2):
        scn.frame_set(_f); _c = _marker_cam(_f)
        TRUEC[_f] = (_c.matrix_world.copy(), _c.data.lens, _c.data.shift_x, _c.name, _c.data.shift_y)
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
    _td = list(CAMS.values())[0].data.copy(); _td.animation_data_clear()      # [11-27] 写した data がカット 1 のレンズ・shift のキーを持ち越さないように（commit 27fdbec と同じ）
    TCAM = bpy.data.objects.new('truecam', _td); scn.collection.objects.link(TCAM)
    print('LOG cam_step fcurves', _nc, 'frames', len(TRUEC), flush=True)

# ============================================================ s2v10：目線の的を画の位置で（cfg eye_scr＝{3D のコマ: [u, v]}、元の 960×540 の画、v は上から）
# 的の画の位置 T と目の画の位置を結ぶ線の上を見て見える向きは、「カメラ・目・T を通る光線」の平面の中の向き（どれも画の上では目から T へ向かう線になる）。
#   カット 7 はカメラが横から（az −65）なので、空の的は 3D では彼女の前に無い（画の左の遠くの点は彼女の右後ろ）→ 3D の点を見せるのではなく、画の上の向きで見せる。
#   平面の中で、カメラからの角＝顔の正面のカメラからの角＋eye_scr_push°（黒目を目の中で的の側へ寄せて見せる。カメラ目線から離れる側）。的の点は目から 2 m。
ESCR = {int(k): v for k, v in (cfg.get('eye_scr') or {}).items()}
GE_SCR = {}; GE_LOG = []
def scr_ray(cam_, u, v):
    Hx = int(cfg.get('top_ext') or 0); vn = (v * 540 + Hx) / (540 + Hx)
    TR_, BR_, BL_, TL_ = [cam_.matrix_world @ p_ for p_ in cam_.data.view_frame(scene=scn)]
    p_ = TL_ + (TR_ - TL_) * u + (BL_ - TL_) * vn; o_ = cam_.matrix_world.to_translation()
    return o_, (p_ - o_).normalized()
def ge_scr(f_, cam_, E_, fdir):
    o_, d_ = scr_ray(cam_, *ESCR[f_][:2])
    c_ = (o_ - E_).normalized(); n_ = c_.cross(d_).normalized()
    gf = (fdir - n_ * fdir.dot(n_)).normalized()
    p_ = (gf - c_ * gf.dot(c_)).normalized()
    w_ = (o_ + d_ * 5.0) - E_; w_ = w_ - c_ * w_.dot(c_)
    th_f = c_.angle(gf); flip = w_.dot(p_) < 0
    if flip: p_ = -p_; th = math.radians(cfg.get('eye_scr_flip_th', 60.0))
    else: th = min(math.radians(170.0), th_f + math.radians(cfg.get('eye_scr_push', 20.0)))
    g_ = (c_ * math.cos(th) + p_ * math.sin(th)).normalized()
    GE_LOG.append((f_, round(math.degrees(th_f), 1), round(math.degrees(th), 1), flip, round(math.degrees(fdir.angle(gf)), 1)))
    return E_ + g_ * 2.0

E5 = cfg.get('eye_v5')
if E5 and 'eye' in PERF:
    EYE5 = {}
    for bn in ('目.L', '目.R'):
        o_ = empty('eye5_tgt' + bn[-2:], 0.02, 'SPHERE'); EYE5[bn] = o_
        c_ = pb[bn].constraints['eye_look']; c_.target = o_
    E5LOG = []
    def _rot_toward(a_, b_, ang):
        """a_ を b_ の方へ ang（ラジアン）回す（負なら離れる向き）"""
        ax_ = a_.cross(b_)
        if ax_.length < 1e-9: ax_ = a_.orthogonal()
        return (Quaternion(ax_.normalized(), ang) @ a_).normalized()
    def g_want(f, A3, c0, Ge, ei, campos_, t_=None):
        """見た目の目線のねらい：顔の正面 f から見たい点へ ei の割合 → 回りの上限 max_rot → 上下の下限 pitch_min・上限 pitch_max（頭に対して°、伏せ過ぎると黒目が前髪とまぶたに隠れる）
           → カメラから min_cam° 外す。戻り値 (g_des, 歯止めで回した°)"""
        want = (Ge - c0).normalized()
        g = _rot_toward(f, want, f.angle(want) * ei) if f.angle(want) > 1e-6 else f.copy()
        MR = math.radians(E5.get('max_rot', 30.0))
        if f.angle(g) > MR: g = _rot_toward(f, g, MR)
        hz = (A3 @ Vector((0, 0, 1))).normalized()
        pit = math.degrees(math.asin(max(-1, min(1, g.dot(hz)))))
        lo, hi = E5.get('pitch_min', -90), E5.get('pitch_max', 90)
        if pit < lo or pit > hi:
            pc = min(hi, max(lo, pit)); hor = (g - hz * g.dot(hz)).normalized()
            g = (hor * math.cos(math.radians(pc)) + hz * math.sin(math.radians(pc))).normalized()
        guard = 0.0
        if campos_ is not None:
            tc = (campos_ - c0).normalized(); MC = math.radians(E5.get('min_cam', 32.0)); a_ = g.angle(tc)
            # s2v5b：顔が正面に近い（顔の正面とカメラの角が near_face° 未満）区間（near＝[[秒 a, 秒 b], …]、1 番の秒）では、
            #   黒目が目の真ん中にあるとカメラ目線に見える（アニメの平たい目）→ 目線を顔よりさらに near_push° カメラから離す（黒目を目の中で寄せて見せる）
            _nf = E5.get('near_fade', 0.0)      # s2v10：区間の終わりで押し出しを _nf 秒かけて 0 へ（区間の端で切り替えない）
            _wt = 0.0
            for a0, b0 in E5.get('near', []):
                if t_ is not None and a0 <= t_ < b0: _wt = 1.0
                elif t_ is not None and _nf > 0 and b0 <= t_ < b0 + _nf: _u = (t_ - b0) / _nf; _wt = max(_wt, 1 - _u * _u * (3 - 2 * _u))
            if E5.get('near_smooth') and _wt > 0:
                fc = f.angle(tc)
                _w = min(1.0, max(0.0, (math.radians(E5.get('near_face', 50.0) + E5['near_smooth']) - fc) / math.radians(2 * E5['near_smooth']))); _w = _w * _w * (3 - 2 * _w)      # face_cam が near_face±near_smooth° の間で 0〜1（しきい値で片目ずつ飛んでいた）
                MC = max(MC, fc + math.radians(E5.get('near_push', 20.0)) * _w * _wt)
            elif t_ is not None and any(a0 <= t_ < b0 for a0, b0 in E5.get('near', [])):
                fc = f.angle(tc)
                if E5.get('near_smooth'): pass
                elif fc < math.radians(E5.get('near_face', 50.0)): MC = max(MC, fc + math.radians(E5.get('near_push', 20.0)))
            if a_ < MC: g = _rot_toward(g, tc, -(MC - a_)); guard = math.degrees(MC - a_)
        return g, guard
    for f_ in frames:
        scn.frame_set(f_); t_ = tf(f_)
        try: cc_ = cut_at(tf(f_ + 1) if f_ in cfg.get('eye_fix', []) else t_); cam_ = CAMS[cc_['n']]      # s2v7anim eye_fix：マーカーで替わるコマ（カット 3 の頭 205.29）は描くカメラ（次のカット）で解く。cut_at は前のカットのカメラを返し、そこから 32° 外す歯止めが目を 16° 下へ回していた
        except IndexError: cam_ = None
        if f_ in ESCR: cam_ = CAMS[int(cfg.get('eye_scr_cam', 7))]      # s2v10：的のコマは描くカメラ（マーカーで替わる 576 もカット 7）
        campos_ = cam_.matrix_world.to_translation() if cam_ else None
        Ge = CM + Vector(lerpv(*seg(PERF['eye'], t_)[:2], seg(PERF['eye'], t_)[2]))
        ei = (lambda v0_, v1_, k_: v0_ + (v1_ - v0_) * k_)(*seg(PERF['eye_inf'], t_)) if 'eye_inf' in PERF else 1.0
        A = _head_A(); A3 = A.to_3x3()
        if f_ in ESCR and cam_ is not None:
            _cm = (A @ C_REST['.L'] + A @ C_REST['.R']) / 2; _fd = (A3 @ Vector((0, -1, 0))).normalized()
            Ge = ge_scr(f_, cam_, _cm, _fd); GE_SCR[f_] = Ge; ei = 1.0
        SAMEF = any(a_ <= t_ < b_ for a_, b_ in E5.get('same', []))      # s2v10：両目に同じ向き（両目の真ん中で一度だけ解く）
        if SAMEF:
            _f0 = (A3 @ Vector((0, -1, 0))).normalized(); g_s, guard_s = g_want(_f0, A3, (A @ C_REST['.L'] + A @ C_REST['.R']) / 2, Ge, ei, campos_, t_)
        for s in ('.L', '.R'):
            bn = '目' + s
            c0 = A @ C_REST[s]; f = (A3 @ Vector((0, -1, 0))).normalized()
            if f_ in EWF: g_des, guard = G_world(t_ + 98.824), 0.0      # s2v10：カット 7 は世界の向きをそのまま（歯止めを通さない）
            elif SAMEF: g_des, guard = g_s, guard_s
            else: g_des, guard = g_want(f, A3, c0, Ge, ei, campos_, t_)
            # 見た目の目線 g_des → 黒目の中心の置き場所 → 目D の回り → 目.L の回り（÷0.4）→ Damped Track の点
            sp = (g_des - f * g_des.dot(f)); sn = min(0.95, sp.length)
            p_ = MW @ pb['目D' + s].head
            c_des = c0 + (sp.normalized() * (sn * GZ_R) if sp.length > 1e-9 else Vector())
            u0 = (c0 - p_); u1 = (c_des - p_)
            beta = u0.angle(u1) if u1.length > 1e-9 else 0.0
            r0 = (A3 @ (MW.to_3x3() @ (bones[bn].tail_local - bones[bn].head_local))).normalized()
            dbone = (Quaternion(u0.cross(u1).normalized(), beta / max(1e-3, EYE_DIV[s])) @ r0) if beta > 1e-7 else r0
            EYE5[bn].location = MW @ pb[bn].head + dbone * 0.5; EYE5[bn].keyframe_insert('location', frame=f_)
            c_ = pb[bn].constraints['eye_look']; c_.influence = 1.0; c_.keyframe_insert('influence', frame=f_)
            if guard > 0: E5LOG.append((round(t_ + 98.824, 2), s, round(guard, 1)))
            if f_ in cfg.get('dbg_frames', []): print('LOG dbg solve', f_, s, 'cut', cc_['n'], 'guard', round(guard, 2), 'ei', round(ei, 3), 'f', tuple(round(x, 3) for x in f), 'gdes', tuple(round(x, 3) for x in g_des), 'tgt', tuple(round(x, 4) for x in EYE5[bn].location), 'headA', tuple(round(x, 4) for x in A.to_translation()), flush=True)
    # 2 回目：実際に解いた目線を測り、狙いとのずれを足して直す（付与の 0.4 はオイラー角ごとなので回りが大きいと少しずれる）
    for it_ in range(cfg.get('eye_v5_iter', 2)):
        errmax = 0.0
        for f_ in frames:
            if it_ >= 2 and f_ not in EWF: continue      # s2v10：3 回目からはカット 7 だけ（ほかのカットの解は前と同じ 2 回のまま）
            scn.frame_set(f_); t_ = tf(f_)
            try: cam_ = CAMS[cut_at(tf(f_ + 1) if f_ in cfg.get('eye_fix', []) else t_)['n']]
            except IndexError: cam_ = None
            if f_ in ESCR: cam_ = CAMS[int(cfg.get('eye_scr_cam', 7))]
            campos_ = cam_.matrix_world.to_translation() if cam_ else None
            Ge = CM + Vector(lerpv(*seg(PERF['eye'], t_)[:2], seg(PERF['eye'], t_)[2]))
            ei = (lambda v0_, v1_, k_: v0_ + (v1_ - v0_) * k_)(*seg(PERF['eye_inf'], t_)) if 'eye_inf' in PERF else 1.0
            if f_ in GE_SCR: Ge = GE_SCR[f_]; ei = 1.0
            SAMEF = any(a_ <= t_ < b_ for a_, b_ in E5.get('same', []))
            if SAMEF:
                _gl, _gr = gaze_now('.L', campos_), gaze_now('.R', campos_)
                g_s, _ = g_want(_gl['f'], _head_A().to_3x3(), (_gl['E'] + _gr['E']) / 2, Ge, ei, campos_, t_)
            for s in ('.L', '.R'):
                bn = '目' + s; gz = gaze_now(s, campos_)
                if f_ in EWF: g_des = G_world(t_ + 98.824)
                elif SAMEF: g_des = g_s
                else: g_des, _ = g_want(gz['f'], _head_A().to_3x3(), gz['E'], Ge, ei, campos_, t_)
                err = gz['g'].angle(g_des); errmax = max(errmax, math.degrees(err))
                if f_ in cfg.get('dbg_frames', []): print('LOG dbg iter', it_, f_, s, 'err', round(math.degrees(err), 2), 'phi', round(gz['phi'], 2), 'pitch', round(gz['pitch'], 2), 'headA', tuple(round(x, 4) for x in _head_A().to_translation()), flush=True)
                if err < math.radians(0.02 if f_ in EWF else 0.3): continue      # s2v10：カット 7 はしきい値の切り替えで 0.3° の段が出る → ほぼ毎回直す
                # 目線のずれ（g → g_des）と同じ回りを、Damped Track の向きに足す（目線は骨の回りのほぼ 2.2 倍で動くので、それで割って足す）
                hb = MW @ pb[bn].head; cur = (EYE5[bn].location - hb).normalized()
                gain = 0.5
                ax_ = gz['g'].cross(g_des)
                if ax_.length < 1e-9: continue
                newd = (Quaternion(ax_.normalized(), err * gain) @ cur).normalized()
                EYE5[bn].location = hb + newd * 0.5; EYE5[bn].keyframe_insert('location', frame=f_)
        print('LOG eye_v5 iter', it_, 'err max %.2f°' % errmax, flush=True)
    print('LOG eye_v5 guard frames', len(E5LOG), E5LOG[:40], flush=True)
    if GE_LOG: print('LOG eye_scr (f, face_from_cam, gaze_from_cam, flip, face_off_plane)', GE_LOG[::6], 'flips', sum(1 for x in GE_LOG if x[3]), flush=True)

# s2v10：目を打つ（eye_free の外だけ）。目は打った頭に対して毎コマ解いてあるので、基準のコマの値を写すだけで基準のコマと同じ画になる
if ANCH and E5 and 'eye' in PERF:
    _AE = {f_: a_ for f_, a_ in ANCH.items() if not any(x_ <= f_ < y_ for x_, y_ in EYE_FREE)}
    _ne = sum(step_fc(o_, lambda dp: True, _AE) for o_ in EYE5.values())
    _ni = step_fc(arm, lambda dp: 'eye_look' in dp, _AE)
    print('LOG step eyes', _ne, _ni, 'free frames', len(ANCH) - len(_AE), flush=True)

def scr_extra(s, gz, cam_):
    """s2v10：的のあるコマで、目線と的の角（°）・目線の先の画の位置（的と同じ奥行き）・的の画の位置（元の 960×540、上の余白を引く）・目線の向き"""
    from bpy_extras.object_utils import world_to_camera_view as _w2c
    f_ = scn.frame_current; k = s[1]; r = {'g' + k: [round(x, 5) for x in gz['g']]}
    if f_ in GE_SCR:
        E_ = gz['E']; W_, H_ = scn.render.resolution_x, scn.render.resolution_y; Hx = int(cfg.get('top_ext') or 0)
        px = lambda q_: Vector((q_.x * 960, (1 - q_.y) * (540 + Hx) - Hx))      # 960×540 の元の画の座標（gaze モードの 480 でも同じ）
        e2 = px(_w2c(scn, cam_, E_)); g2 = px(_w2c(scn, cam_, E_ + gz['g'] * 0.03)) - e2
        T2 = Vector((ESCR[f_][0] * 960, ESCR[f_][1] * 540)); t2 = T2 - e2
        err2 = math.degrees(math.atan2(g2.x * t2.y - g2.y * t2.x, g2.dot(t2))) if g2.length > 1e-6 else 180.0
        aim = e2 + (g2.normalized() * t2.length if g2.length > 1e-6 else Vector())
        r.update({'tgt_err' + k: round(math.degrees(gz['g'].angle(GE_SCR[f_] - E_)), 2), 'err2d' + k: round(err2, 2), 'eye_px' + k: [round(e2.x, 1), round(e2.y, 1)],
                  'aim_px' + k: [round(aim.x, 1), round(aim.y, 1)], 'tgt_px': [round(T2.x, 1), round(T2.y, 1)]})
    return r

def gaze_row(t_):
    """s2v6：今のコマ・今のカメラ（scn.camera）での黒目の向き（gaze モードと同じ値）。両目それぞれ cam（目線とカメラの角）、face_cam、pitch、yaw、ctr（目の穴の中の黒目のずれ、0＝真ん中）"""
    import numpy as _np
    from bpy_extras.object_utils import world_to_camera_view as _w2c
    bpy.context.view_layer.update()
    cam_ = scn.camera; cp_ = cam_.matrix_world.to_translation()
    dg_ = bpy.context.evaluated_depsgraph_get(); oe_ = _BM.evaluated_get(dg_); me_ = oe_.data
    A_ = _np.empty(len(me_.vertices) * 3, dtype=_np.float32); me_.vertices.foreach_get('co', A_); A_ = A_.reshape(-1, 3)
    M_ = _np.array(oe_.matrix_world); A_ = A_ @ M_[:3, :3].T + M_[:3, 3]
    row = {}
    W_, H_ = scn.render.resolution_x, scn.render.resolution_y
    for s in ('.L', '.R'):
        gz = gaze_now(s, cp_)
        ic = Vector(A_[IRIS_IDX[s]].mean(0)); hp = [Vector(x) for x in A_[HOLE_IDX[s]]]
        iu = _w2c(scn, cam_, ic); hu = [_w2c(scn, cam_, p_) for p_ in hp]
        hx_ = _np.array([(q.x * W_, (1 - q.y) * H_) for q in hu]); ix_ = _np.array([iu.x * W_, (1 - iu.y) * H_])
        hc = hx_.mean(0); cov = _np.cov((hx_ - hc).T); ev, evec = _np.linalg.eigh(cov); ax_ = evec[:, -1]
        proj_ = (hx_ - hc) @ ax_; hw = (proj_.max() - proj_.min()) / 2
        off = ix_ - hc; k = s[1]
        row.update({'cam' + k: round(gz['cam'], 2), 'face_cam' + k: round(gz['face_cam'], 2), 'phi' + k: round(gz['phi'], 2), 'yaw' + k: round(gz['yaw'], 2),
                    'pitch' + k: round(gz['pitch'], 2), 'ctr' + k: round(float(_np.linalg.norm(off) / max(hw, 1e-6)), 3)})
        row.update(scr_extra(s, gz, cam_))
    hm = MW.to_3x3() @ pb['頭'].matrix.to_3x3() @ bones['頭'].matrix_local.to_3x3().inverted()
    fw = (hm @ Vector((0, -1, 0))).normalized()
    cm3 = MW.to_3x3() @ pb['上半身2'].matrix.to_3x3() @ bones['上半身2'].matrix_local.to_3x3().inverted()
    cf = (cm3 @ Vector((0, -1, 0))).normalized()
    hf_ = Vector((fw.x, fw.y, 0)).normalized(); cf_ = Vector((cf.x, cf.y, 0)).normalized()
    row['head_pitch'] = round(math.degrees(math.asin(max(-1, min(1, fw.z)))), 1)
    row['neck_yaw_vs_chest'] = round(math.degrees(math.atan2(cf_.x * hf_.y - cf_.y * hf_.x, cf_.dot(hf_))), 1)
    em = (MW @ pb['目.L'].head + MW @ pb['目.R'].head) / 2
    row['head_cam'] = round(math.degrees(fw.angle(cp_ - em)), 1)
    cd = (cp_ - em).normalized(); row['cam_el_vs_eye'] = round(math.degrees(math.asin(max(-1, min(1, cd.z)))), 1)
    return row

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
    if TCAM is not None and _ft in TRUEC:      # [r1080] cam_step：本当のカメラでの位置 uvt
        pts['chest'] = MW @ pb['上半身2'].head; pts['hip'] = MW @ pb['下半身'].head
        _M, _ln, _sx, _cn, _sy = TRUEC[_ft]; _src = bpy.data.objects[_cn].data
        TCAM.data.sensor_width = _src.sensor_width; TCAM.data.sensor_fit = _src.sensor_fit; TCAM.data.lens = _ln; TCAM.data.shift_x = _sx; TCAM.data.shift_y = _sy; TCAM.matrix_world = _M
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

# ============================================================ kime 探し（11-23、2S のキメの顔の角度×表情。静止画のみ）
# cfg kime=[{t, tag, face:{モーフ:値}, brow:[[名, 軸, 度, [x,y,z]], …], cam:{off, el, fw, lens, u, v, roll, side}, gaze:[daz, del]?, key:[x,y,z]?}, …]
#   cam.off＝顔の向きからカメラまでの角度（°、side=+1 はカメラを顔の向きと反対の側＝本人の左へ。カット 1 は side +1、カット 3 は −1）。
#   fw＝被写体の位置での画の幅（m）。dist = fw×lens/36。モーフ・眉・キーライトはそのコマにキーを打ち直して上書きする
if cfg.get('mode') == 'kime':
    print('LOG morph names', [k.name for k in KB], flush=True)
    KC = cam_obj('kime_cam', 65); GZ = empty('kime_gaze', 0.03)
    ALLK = set(MORPHS) | {'あ', 'い', 'う', 'え', 'お', '下歯無し', '叫び'}
    for v in cfg['kime']: ALLK |= set(v['face'])
    miss = sorted(m for m in ALLK if m not in KB); ALLK = sorted(m for m in ALLK if m in KB)
    print('LOG kime missing morphs', miss, flush=True)
    EYEC = [pb[bn].constraints['eye_look'] for bn in ('目.L', '目.R') if 'eye_look' in pb[bn].constraints]
    def _brow_basis(bn, ax, deg, mv):
        Rl_ = bones[bn].matrix_local.copy(); h_ = Rl_.to_translation()
        M_ = Matrix.Translation(Vector(mv)) @ Matrix.Translation(h_) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h_) @ Rl_
        Bm = Rl_.inverted() @ M_; return Bm.to_quaternion(), Bm.to_translation()
    def _dir(az, el):
        a, e = math.radians(az), math.radians(el)
        return Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    KREC = {}
    for v in sorted(cfg['kime'], key=lambda x: x['t']):
        t = v['t']; f = fr(t); scn.frame_set(f)
        for m in ALLK:
            KB[m].value = float(v['face'].get(m, 0.0)); KB[m].keyframe_insert('value', frame=f)
        bd = {b[0]: b for b in v.get('brow', [])}
        for bn in ('眉.L', '眉.R'):
            if bn not in pb: continue
            q_, l_ = _brow_basis(*bd[bn]) if bn in bd else (Quaternion(), Vector())
            pb[bn].rotation_mode = 'QUATERNION'; pb[bn].rotation_quaternion = q_; pb[bn].location = l_
            pb[bn].keyframe_insert('rotation_quaternion', frame=f); pb[bn].keyframe_insert('location', frame=f)
        if v.get('key'):
            kd = Vector(v['key']).normalized()
            for m in T.STATE['toon_mats']:
                N = m.node_tree.nodes
                if 'key_dir' in N:
                    for k in range(3): N['key_dir'].inputs[k].default_value = kd[k]; N['key_dir'].inputs[k].keyframe_insert('default_value', frame=f)
        scn.frame_set(f); bpy.context.view_layer.update()
        em = (MW @ pb['目.L'].head + MW @ pb['目.R'].head) / 2
        hm = MW.to_3x3() @ pb['頭'].matrix.to_3x3() @ bones['頭'].matrix_local.to_3x3().inverted()
        fwv = (hm @ Vector((0, -1, 0))).normalized()
        faz = math.degrees(math.atan2(-fwv.x, -fwv.y)); fel = math.degrees(math.asin(max(-1, min(1, fwv.z))))
        if v.get('gaze'):
            GZ.location = em + _dir(faz + v['gaze'][0], fel + v['gaze'][1]) * 2.0
            for c in EYEC: c.target = GZ; c.influence = v.get('gaze_inf', 0.85)
        else:
            for c in EYEC: c.target = look; c.influence = EYE_INF
        c = v['cam']; side = c.get('side', 1)
        az = faz - side * c['off']; el = c['el']; lens = c['lens']; dist = c['fw'] * lens / 36.0
        KC.data.lens = lens
        azr, elr = math.radians(az), math.radians(el)
        fwd = Vector((math.sin(azr) * math.cos(elr), math.cos(azr) * math.cos(elr), -math.sin(elr)))
        right = Vector((fwd.y, -fwd.x, 0.0)).normalized(); up = right.cross(fwd).normalized()
        fwm = 2 * dist * 18.0 / lens; fhm = fwm * 540 / 960
        du, dv = (c.get('u', 0.5) - 0.5) * fwm, (0.5 - c.get('v', 0.42)) * fhm
        tgt = em - right * du - up * dv
        pos = tgt - fwd * dist
        KC.location = pos; KC.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
        if c.get('roll'):
            KC.rotation_euler = (KC.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(c['roll']), 3, 'Z')).to_euler()
        scn.camera = KC; bpy.context.view_layer.update()
        eg = (MW @ pb['目.L'].tail - MW @ pb['目.L'].head).normalized()
        stare = math.degrees(eg.angle(pos - em)) if eg.length > 0 else -1
        # 目の向き：素の目の骨の向きから
        scn.render.filepath = os.path.join(OUT, 'k_%s.png' % v['tag']); bpy.ops.render.render(write_still=True)
        _sw = brow_swap(True); scn.render.filepath = os.path.join(OUT, 'kb_%s.png' % v['tag']); bpy.ops.render.render(write_still=True); brow_swap(False, _sw)
        rec = proj_rec(t); rec['kime'] = dict(face_az=round(faz, 1), face_el=round(fel, 1), cam_az=round(az, 1), cam_el=el, dist=round(dist, 3), lens=lens,
                                              face_to_cam=round(math.degrees(fwv.angle(pos - em)), 1), eyebone_to_cam=round(stare, 1))
        KREC[v['tag']] = rec
        print('LOG kime', v['tag'], rec['kime'], flush=True)
    json.dump(KREC, open(os.path.join(OUT, 'kime_proj.json'), 'w'), ensure_ascii=False, indent=0)
    print('LOG kime done', len(KREC), flush=True)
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
        _FV = cfg.get('facevar') or [None]
        _base = face_at(t); _lp = lip(t)
        for _v in _FV:
          OUT_ = os.path.join(cfg['out'], _v['tag']) if _v else cfg['out']; os.makedirs(OUT_, exist_ok=True)
          if _v:      # s2v7face：カット 7 の顔の配合を差し替える（歌う口 lip(t) は残す×lipk、口の足し mouth）。姿勢・目線・カメラは同じコマのまま
              _fc = _v.get('face')
              _ms = set(_base) | {m for _w in _FV if _w for m in list((_w.get('face') or {})) + list(_w.get('mouth', {}))}      # 全案のモーフを毎回打つ（前の秒の案のキーが残らないように）
              _vals = {}
              for m in _ms:
                  if _fc is None: _vals[m] = _base.get(m, 0.0)
                  else: _vals[m] = float(_fc.get(m, 0.0)) + _lp.get(m, 0.0) * _v.get('lipk', 1.0) + float(_v.get('mouth', {}).get(m, 0.0))
              for m, val in _vals.items():
                  if m in KB: KB[m].value = val; KB[m].keyframe_insert('value', frame=f)
              scn.frame_set(f); bpy.context.view_layer.update()
              print('LOG facevar', t, _v['tag'], {m: round(x, 3) for m, x in _vals.items() if abs(x) > 1e-4}, flush=True)
          for cn in cfg.get('cams', ['conte', 'wide']):
            if cn in ALTC and not (ALT[cn]['a'] <= t < ALT[cn]['b']): continue
            scn.camera = CAMS[cut_at(t)['n']] if cn == 'conte' else (ALTC[cn] if cn in ALTC else wide)
            scn.render.filepath = os.path.join(OUT_, '%s_%07.2f.png' % (cn, t)); bpy.ops.render.render(write_still=True)
            if cfg.get('brow_layer'):     # 11-23 leanface v4：眉（mayu）だけの層（透過）。2D で前髪の上に 0.5 で重ねる（face_front_lab の brow_pass と同じ作り）
                _sw = brow_swap(True)
                scn.render.filepath = os.path.join(OUT_, '%s_brow_%07.2f.png' % (cn, t)); bpy.ops.render.render(write_still=True)
                brow_swap(False, _sw)
            if cfg.get('proj'):     # 11-15 追加（plan_v7 §5 さらさら）：画面上の位置を JSON に（伸ばす先の 1 字・目・頭・手先）。2D で字を描く・顔に重ならないかの検査用
                scn.frame_set(f); bpy.context.view_layer.update()
                rec = proj_rec(t)
                if cn == 'conte': rec['gaze'] = gaze_row(t)
                pj = os.path.join(OUT_, 'proj.json'); allp = json.load(open(pj)) if os.path.exists(pj) else {}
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
            _FL = [x for a__, b__ in cfg['frame_ranges'] for x in range(a__, b__ + 1)] if cfg.get('frame_ranges') else range(fa_, fb_ + 1)     # s2v7anim：描くコマを連番で
            for f_ in _FL:
                scn.frame_set(f_); t_ = tf(f_)
                if cn != 'wide': scn.camera = CAMS[cut_at(t_)['n']]
                bpy.context.view_layer.update()
                if not cfg.get('brow_only'):      # 11-23 brow_only：眉だけの層を描き足す回（体は描かない）
                    scn.render.filepath = os.path.join(d, 'f_%04d.png' % f_); bpy.ops.render.render(write_still=True)
                if cfg.get('brow_layer') and any(a_ <= t_ <= b_ for a_, b_ in cfg.get('brow_ranges', [[0, 1e9]])):     # 眉だけの層（叫ぶ区間だけ）
                    _sw = brow_swap(True); scn.render.filepath = os.path.join(d, 'b_%04d.png' % f_); bpy.ops.render.render(write_still=True); brow_swap(False, _sw)
                PA_[str(f_)] = dict(proj_rec(t_), t=round(t_, 4))
                if cfg.get('gaze_log') and cn == 'conte': PA_[str(f_)]['gaze'] = gaze_row(t_)
                if f_ % 48 == 0: print('LOG frame', f_, round(t_, 2), flush=True)
            json.dump(PA_, open(os.path.join(d, 'proj_anim.json'), 'w'), ensure_ascii=False)
        else:
            scn.frame_start, scn.frame_end = fa_, fb_; scn.render.filepath = d + '\\f_'
            bpy.ops.render.render(animation=True)
        print('LOG anim done', cn, flush=True)
if mode == 'gaze':      # s2v5：黒目の向きを毎コマ測る（描かない）。gaze.csv：秒・カット・片目ごとの値（gaze_now の説明）と、画の上で黒目が目の穴のどこにあるか
    import numpy as _np
    from bpy_extras.object_utils import world_to_camera_view as _w2c
    ra = cfg.get('range'); fa_, fb_ = (fr(ra[0]), fr(ra[1])) if ra else (FA, FB)
    rows = []
    _FL = [x for a__, b__ in cfg['frame_ranges'] for x in range(a__, b__ + 1)] if cfg.get('frame_ranges') else range(fa_, fb_ + 1)
    for f_ in _FL:
        scn.frame_set(f_); t_ = tf(f_); bpy.context.view_layer.update()
        cam_ = CAMS[int(cfg.get('eye_scr_cam', 7))] if f_ in ESCR else CAMS[cut_at(t_)['n']]
        if cfg.get('gaze_marker_cam'):      # v19b：描くカメラ（マーカーで替わる）で測る（カメラの替わるコマ 233・275・576…を前のカットのカメラで測っていた）
            _mk = [m_ for m_ in scn.timeline_markers if m_.frame <= f_]
            if _mk: cam_ = CAMS[int(max(_mk, key=lambda m_: m_.frame).name[3:])]
        scn.camera = cam_; cp_ = cam_.matrix_world.to_translation()
        dg_ = bpy.context.evaluated_depsgraph_get(); oe_ = _BM.evaluated_get(dg_); me_ = oe_.data
        A_ = _np.empty(len(me_.vertices) * 3, dtype=_np.float32); me_.vertices.foreach_get('co', A_); A_ = A_.reshape(-1, 3)
        M_ = _np.array(oe_.matrix_world); A_ = A_ @ M_[:3, :3].T + M_[:3, 3]
        row = dict(t2=round(t_ + 98.824, 4), f=f_, cut=cut_at(t_)['n'])
        for s in ('.L', '.R'):
            gz = gaze_now(s, cp_)
            ic = Vector(A_[IRIS_IDX[s]].mean(0)); hp = [Vector(x) for x in A_[HOLE_IDX[s]]]
            uv = lambda p_: _w2c(scn, cam_, p_)
            iu = uv(ic); hu = [uv(p_) for p_ in hp]
            W_, H_ = scn.render.resolution_x, scn.render.resolution_y
            hx_ = _np.array([(q.x * W_, (1 - q.y) * H_) for q in hu]); ix_ = _np.array([iu.x * W_, (1 - iu.y) * H_])
            hc = hx_.mean(0); cov = _np.cov((hx_ - hc).T); ev, evec = _np.linalg.eigh(cov); ax_ = evec[:, -1]
            proj_ = (hx_ - hc) @ ax_; hw = (proj_.max() - proj_.min()) / 2
            off = ix_ - hc
            k = s[1]
            row.update({'cam' + k: round(gz['cam'], 2), 'face_cam' + k: round(gz['face_cam'], 2), 'phi' + k: round(gz['phi'], 2), 'yaw' + k: round(gz['yaw'], 2),
                        'pitch' + k: round(gz['pitch'], 2), 'flat' + k: round(gz['flat'], 2), 'bone_cam' + k: round(gz['bone_cam'], 2),
                        'iris_px_x' + k: round(float(ix_[0]), 1), 'iris_px_y' + k: round(float(ix_[1]), 1), 'hole_cx' + k: round(float(hc[0]), 1), 'hole_cy' + k: round(float(hc[1]), 1),
                        'hole_hw' + k: round(float(hw), 2), 'ctr' + k: round(float(_np.linalg.norm(off) / max(hw, 1e-6)), 3),
                        'ctr_along' + k: round(float(off @ ax_ / max(hw, 1e-6)), 3)})
            row.update(scr_extra(s, gz, cam_))
        row.update(head_pitch=None)
        hm_ = MW.to_3x3() @ pb['頭'].matrix.to_3x3() @ bones['頭'].matrix_local.to_3x3().inverted(); fw_ = (hm_ @ Vector((0, -1, 0))).normalized()
        cm3_ = MW.to_3x3() @ pb['上半身2'].matrix.to_3x3() @ bones['上半身2'].matrix_local.to_3x3().inverted(); cf_ = (cm3_ @ Vector((0, -1, 0))).normalized()
        row.update(head_pitch=round(math.degrees(math.asin(max(-1, min(1, fw_.z)))), 2), head_fw=[round(x, 5) for x in fw_], neck_vs_chest=round(math.degrees(fw_.angle(cf_)), 2))
        rows.append(row)
        if f_ % 48 == 0: print('LOG gaze', f_, row['t2'], row['camL'], row['camR'], flush=True)
        if f_ in cfg.get('dbg_frames', []):
            for bn in ('目.L', '目.R'):
                c_ = pb[bn].constraints['eye_look']
                print('LOG dbg gaze', f_, bn, 'inf', round(c_.influence, 3), 'tgt', c_.target.name, tuple(round(x, 4) for x in c_.target.matrix_world.translation), 'bonehead', tuple(round(x, 4) for x in (MW @ pb[bn].head)), 'rot', tuple(round(x, 4) for x in pb[bn].matrix.to_quaternion()), 'headA', tuple(round(x, 4) for x in _head_A().to_translation()), 'phi', row['phiL'], row['phiR'], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'gaze.json'), 'w'), ensure_ascii=False)
    import csv as _csv
    with open(os.path.join(OUT, 'gaze.csv'), 'w', newline='') as fh_:
        w_ = _csv.DictWriter(fh_, fieldnames=list(rows[0].keys()), extrasaction='ignore'); w_.writeheader(); w_.writerows(rows)
    print('LOG gaze done', len(rows), flush=True)
if mode == 'build':     # 11-21：検査用。カットの割りでカメラを切り替える（tools/wrist_probe.py が scn.camera で画に入っているかを見る）
    for m in scn.timeline_markers: m.camera = CAMS[int(m.name[3:])]
    scn.camera = CAMS[1]; scn.frame_start, scn.frame_end = FA, FB
if cfg.get('save_blend'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'sabi_conte_baked.blend'), copy=True)
print('LOG end', flush=True)
