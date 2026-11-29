# [11-27 bmcs_w] scenes/m2_stg_bmcs.py の写し。cfg words_v2（作者 11-27「ららららら会話、一番二番とも落ちてる言葉をもう少しランダムに配置して量を五割増やされたい」）だけ足した（既定は切＝bmcs と同じ画）。
# [11-27 bmcs] scenes/m2_stg.py（HEAD 5c0f45c）の写し。末尾の cfg cs_split（Bメロのカメラの見えも 2 コマ）だけ足した。
"""第 2 段階の実証（docs/research_m2/G_staging.md §4.3）：演出で動きとポーズの弱さを隠す。3 カットを短いショットに割って描く。
  seq='touch'  71.0〜78.5   t1 溜め（字だけ）→ t2 指先の超寄り（画面の外から入ってチョン、灯る）→ t2b 同軸の寄り → t3 肩越しの逆光 → t4 指が画面の外へ抜ける
  seq='nod'    89.1〜94.4   n1 顎から下の横の寄り → n2 同軸に寄って、うなずき（ポーズ送り）。var='sil'＝横顔の逆光シルエット版（別案）
  seq='clasp'  94.4〜98.8   c1 握る手の超寄り（手が画面の下から入る → 包む → 握り込む）→ 溜めで光を落とす
  seq='uta'    98.8〜105.5  u1 鼻から下：伏せた顔を上げる（3 コマ打ち）→ u2 歌の頭の 1 コマ前で顔の寄り、光が灯る → u3 胸から上、ごく遅い寄り
手口：コマ打ち（体は 2〜3 コマに 1 回だけ姿勢を変える。カメラ・字・髪の物理は毎コマ）、逆光とリム、明るさの変化、フレームの外への出入り、短いカット。
1 つの seq を 1 回の Blender で描き、カメラは切り替えの時刻に CONSTANT で跳ばす（物理がつながる）。時刻はすべて曲の 24fps のコマ番号 g（＝round(秒×24)）で持つ。
ポーズは scenes/m2_key.py の値（握る手・決意の顔・うなずき）を流用。tools/m2_rig.py・m2_motion.py を使う。
cfg：seq, var, t0（＝見せ始めの 3 秒前、1/24 の倍数）, t1, stills=[秒…]（静止画だけ）, phys, cams={ショット名: {上書き}}, over={…}"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view
import bl_common as C, toon as T, v3_world as W
import mmd_pose as P, mmd_phys as PH, idle as IDLE
import m2_rig as RG, m2_motion as MO

SEQ = cfg.get('seq', 'uta'); VAR = cfg.get('var', ''); OV = cfg.get('over', {})
FPS = 24
G0 = int(round(cfg['t0'] * FPS))                      # 1 コマ目の曲のコマ番号
def gf(g): return int(round(g)) - G0 + 1              # 曲のコマ番号 → このシーンのフレーム
def gt(g): return g / FPS
def tg(t): return int(round(t * FPS))
BGS = {'touch': (0.020, 0.023, 0.036), 'talk': (0.022, 0.025, 0.039), 'talk2': (0.024, 0.027, 0.042), 'talk3': (0.024, 0.027, 0.042),'nod': (0.024, 0.027, 0.042), 'clasp': (0.024, 0.027, 0.042), 'uta': (0.10, 0.115, 0.15), 'sabi': (0.10, 0.115, 0.15), 'b2': (0.024, 0.027, 0.042)}
if SEQ == 'sabi' and cfg.get('taste') == 'b': BGS['sabi'] = BGS['clasp']       # Bメロと同じ暗さ
cfg['bg'] = tuple(cfg.get('bg', BGS[SEQ])) + (1,)
scn, clk = C.new_scene(cfg)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
NOTES = json.load(open(os.path.join(cfg['root'], 'build', 'notes.json'), encoding='utf-8'))

root, arm = P.load(0.08)
VMDK = SEQ == 'sabi' and cfg.get('kver') == 'vmd'        # サビを配布 VMD の切り貼り（tools/m2_sabi_vmd.sh build の出力）で動かす
if VMDK:      # りりせに無い「腰」を足す（組んだ VMD は 腰 にキーがある。tools/m2_sabi_vmd.py と同じ足し方）
    bpy.context.view_layer.update(); bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    _eb = arm.data.edit_bones; _up, _lo = _eb['上半身'], _eb['下半身']; _nb = _eb.new('腰'); _nb.head = _lo.head.copy(); _nb.tail = _lo.head + Vector((0, 0, 0.08)); _nb.roll = 0.0; _nb.parent = _lo.parent; _nb.use_connect = False
    for _b in (_up, _lo): _b.use_connect = False; _b.parent = _nb
    bpy.ops.object.mode_set(mode='OBJECT'); arm.pose.bones['腰'].mmd_bone.name_j = '腰'
body = T.toonify_model(root, arm); root.scale = (W.RS,) * 3
bpy.context.view_layer.update()
pb = arm.pose.bones
for b in pb: b.rotation_mode = 'QUATERNION'
PHYS = cfg.get('phys', True)
if PHYS: PH.begin(arm)
R = RG.Rig(arm, body)
KB = body.data.shape_keys.key_blocks
MW = arm.matrix_world

# ---- 顎の先（素の姿勢）：頭の骨に付いた頂点のうち、顔の正面でいちばん低い点 ----
def _chin_rest():
    gi = {g.index: g.name for g in body.vertex_groups}; M = MW.inverted() @ body.matrix_world; best = None
    hy = R.rh['頭'].y
    for v in body.data.vertices:
        if not v.groups: continue
        g = max(v.groups, key=lambda e: e.weight)
        if gi.get(g.group) != '頭': continue
        p = M @ v.co
        if abs(p.x) > 0.012 or p.y > hy - 0.03: continue
        if best is None or p.z < best.z: best = p.copy()
    return best
CHIN0 = _chin_rest()
print('LOG chin0', tuple(round(v, 3) for v in CHIN0), 'head', tuple(round(v, 3) for v in R.rh['頭']), 'eye', tuple(round(v, 3) for v in R.rh['目.L']), flush=True)

# ================= 姿勢（scenes/m2_key.py と同じ値） =================
def mix(base, **kw):
    d = dict(base)
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(d.get(k), dict) and 'tgt' not in v and 'curl' not in v: d[k] = dict(d[k], **v)
        else: d[k] = v
    return d
H_RELAX = dict(curl=(0.20, 0.27, 0.33, 0.40), spread=2, thumb=(8, 18, 0))
H_TENSE = dict(curl=(0.10, 0.16, 0.24, 0.34), spread=7, thumb=(0, 8, -14))
H_OPEN = dict(curl=(0.14, 0.18, 0.24, 0.30), spread=4, thumb=(12, 10, -6))
H_CUP = dict(curl=(0.28, 0.34, 0.40, 0.46), spread=0, thumb=(18, 16, -4))
H_FIST = dict(curl=(0.90, 0.96, 1.0, 1.0), spread=0, thumb=(38, 62, 14))
H_FIST_T = dict(curl=(0.96, 1.0, 1.0, 1.0), spread=0, thumb=(40, 70, 16))
H_WRAP = dict(wrap=True, curl=(0.12, 0.12, 0.12, 0.12), curl_max=(0.95, 0.95, 0.95, 0.95), thumb=(30, 38, 4), gap=0.0)
H_LOOSEFIST = dict(curl=(0.55, 0.66, 0.74, 0.80), spread=0, thumb=(26, 36, 8))
H_TOUCH = dict(curl=OV.get('touch_curl', (0.30, 0.40, 0.48, 0.56)), spread=2, thumb=(10, 18, 0))      # そっと触れる手：人差し指は軽く曲げ、ほかは半開き
A_HANG_L = dict(tgt=(0.075, -0.035, -0.445), sp='sh', pole=(0.5, 1.0, 0.0), wrist=(6, 0, 0))
A_HANG_R = dict(tgt=(-0.060, -0.020, -0.450), sp='sh', pole=(-0.5, 1.0, 0.0), wrist=(10, 0, 0))
A_OUT_L = dict(tgt=(0.165, -0.040, -0.405), sp='sh', pole=(0.7, 1.0, 0.2), wrist=(-22, 0, -10))
A_OUT_R = dict(tgt=(-0.150, -0.040, -0.410), sp='sh', pole=(-0.7, 1.0, 0.2), wrist=(-16, 0, -8))

def stance(back='R', gap=0.10, y=0.10, w=0.78, sink=0.012, tilt=7.0, shift=0.065):
    sg = -1 if back == 'R' else 1
    d = dict(center=(sg * shift * (w - 0.5) * 2, y, -sink), hip=(0, sg * tilt * (w - 0.5) * 2, sg * 5))
    d['ik' + back] = (sg * 0.012, y + gap * 0.5 + 0.0, 0); d['foot_yaw' + back] = sg * 14
    o = 'L' if back == 'R' else 'R'; d['ik' + o] = (-sg * 0.005, y - gap * 0.5, 0); d['foot_yaw' + o] = -sg * 4
    return d

def clasp(h=-0.075, fwd=-0.200, ang=0.55, lift=0.80, off=0.052, rx=-0.004, tilt=0.30, head=(16, 0, 0), shrug=(3, 3), wrap=H_WRAP, lfist=H_FIST):
    fl = Vector((-ang, -0.22, lift)).normalized(); fr = Vector((ang, -0.22, lift)).normalized()
    wl = Vector((0.0, fwd, h)) - fl * 0.050; wr = Vector((rx, fwd - off, h + 0.004)) - fr * 0.046
    return mix(stance('R', 0.10, 0.0, 0.62), spine=(2, -1, 2), shrug=shrug, sh_fwd=(5, 5), head=head,
               armL=dict(tgt=tuple(wl), sp='chest', pole=(1.0, 0.35, -0.75), psp='chest', f=tuple(fl), n=(-tilt, 0.92, -0.25)),
               armR=dict(tgt=tuple(wr), sp='chest', pole=(-1.0, 0.35, -0.75), psp='chest', f=tuple(fr), n=(tilt, 0.92, -0.25)),
               handL=lfist, handR=wrap)

def resolve(pitch=10, yaw=-4, roll=2.5, eyes=(12, 5), brow=(10, 0.012), chest=-2.5, twist=4, shrug=(3.5, 0.5), fist_h=-0.080, fist_ang=0.42, side=-1.5, fist_fwd=-0.172):
    c = clasp(h=fist_h, fwd=fist_fwd, ang=fist_ang, tilt=0.22, lfist=H_FIST_T)
    return mix(stance('R', 0.08, 0.0, 0.66), spine=(chest, side, twist), shrug=shrug, sh_fwd=(3, 0), head=(pitch, yaw, roll), eyes=eyes, brow=brow,
               armL=c['armL'], handL=H_FIST_T, armR=A_HANG_R, handR=H_LOOSEFIST)
FACE_RESOLVE = {'怒り': 0.6, '真面目': 0.3, 'じと目': 0.25}        # docs/face_recipe_round3 ★A3
K6 = clasp(ang=0.45)                                                                    # m2_key の k6 a「立てて包む」
K7 = resolve(pitch=13, yaw=-3, roll=2.5, eyes=(14, 5), brow=(12, 0.012), twist=8)       # m2_key の k7 g

SPEC, LAY, FACE = {}, {}, []
# 11-21 作者「手首のぐねんぐねんやばい」：WLOCK＝[(姿勢, 手首を借りる姿勢, '.L'|'.R')]。手が画に入る前の姿勢の手捩・手首を、入った後の姿勢を IK で解いた向き（前腕に対する手の向き）にそろえる。
#   姿勢の間の補間は骨ごとの slerp なので、前腕に対する手の向きは入ってくる間変わらない（位置だけ動く）。cfg wrist_lock で使う（既定は前のまま）
WLOCK = []; WL_ON = cfg.get('wrist_lock', False)
def S(name, sp): SPEC[name] = sp; return name
STEPS = []          # コマ打ち：(g から, g まで, 何コマに 1 回, 基準の g)
DYN = True
PRE = cfg.get('pre', 72)                  # 見せ始めまでの空回し（コマ）。物理を落ち着かせる
SHOW0, SHOW1 = tg(cfg['t0']) + PRE, tg(cfg['t1'])

if SEQ == 'touch':
    # 体は止め。右手だけが、画面の外 → 触れる → 外へ。字は体からは出さない（触れた字の側が灯る）
    BASE = mix(stance('R', 0.08, 0.0, 0.60), spine=(5, -2, -5), shrug=(2, 3), sh_fwd=(0, 6), head=(15, -9, 1), armL=A_HANG_L, handL=H_RELAX)
    TW = OV.get('touch_tgt', (-0.045, -0.385, -0.115)); TF = OV.get('touch_f', (0.10, -1.0, 0.06)); TN = OV.get('touch_n', (0.70, 0.0, -0.70))
    def reach(k, hand=H_TOUCH, back=(0.0, 1.0, -0.35)):     # k＝触れる位置から手前（体の方）へ戻す長さ
        return dict(tgt=(TW[0] + back[0] * k, TW[1] + back[1] * k, TW[2] + back[2] * k), sp='sh', pole=(-0.7, 0.25, -1.0), f=TF, n=TN)
    S('OUT', mix(BASE, armR=reach(0.30), handR=H_RELAX)); S('MID', mix(BASE, armR=reach(0.08), handR=H_TOUCH)); S('NEAR', mix(BASE, armR=reach(0.022), handR=H_TOUCH))
    S('TOUCH', mix(BASE, armR=reach(0.0), handR=H_TOUCH))
    S('HOVER', mix(BASE, armR=reach(0.040, back=(0.0, 1.0, 0.30)), handR=H_TOUCH))          # かすかに触れて、すぐ離れた手（字のそばに浮いたまま）
    S('RECOIL', mix(BASE, shrug=(5, 7), armR=reach(0.095, back=(0.0, 1.0, 0.60)), handR=H_TENSE)); S('AWAY', mix(BASE, spine=(-3, -2, -3), shrug=(8, 9), armR=reach(0.30, back=(-0.1, 1.0, 0.1)), handR=H_TENSE))
    G_IN, G_TOUCH, G_OUT = 1742, 1758, tg(77.6) + 4          # 73.25：「触れ・た」の「た」の頭
    G_OFF = G_TOUCH + 5                                      # 触れているのは 5 コマ（0.2 秒）だけ
    LAY['body'] = [(cfg['t0'], 'TOUCH', 'hold'), (gt(G_OUT), 'TOUCH', 'hold'), (gt(G_OUT + 8), 'AWAY', 'key')]
    LAY['armR'] = [(cfg['t0'], 'OUT', 'hold'), (gt(G_IN), 'OUT', 'hold'), (gt(G_IN + 8), 'MID', 'pass'), (gt(G_IN + 12), 'NEAR', 'pass'), (gt(G_TOUCH), 'TOUCH', 'key'),
                   (gt(G_OFF), 'TOUCH', 'hold'), (gt(G_OFF + 9), 'HOVER', 'key'), (gt(G_OUT), 'HOVER', 'hold'), (gt(G_OUT + 2), 'RECOIL', 'pass'), (gt(G_OUT + 6), 'AWAY', 'key')]
    if OV.get('fall'):
        # 11-15 作者「待ち構えて触らせてるのすごく変…上から降ってきた言の葉に当たるようにしてほしい」：手は字を待たない（指さない・差し出さない）。
        # ゆるんだ手が体の前でわずかに下がっていく所へ、上から普通の速さで降ってきた「言」が指先に当たる。当たった瞬間に指がわずかにすくむ
        def relax(dz=0.0, dy=0.0, tense=False):
            t_ = (TW[0], TW[1] + 0.05 + dy, TW[2] - 0.0175 + dz)
            return dict(tgt=t_, sp='sh', pole=(-0.7, 0.25, -1.0), f=(0.22, -0.93, -0.22), n=(0.15, -0.20, -0.97))      # 指は前へ少し下がる向き、手のひらは下（指さない）
        S('DR0', mix(BASE, armR=relax(0.035), handR=H_RELAX)); S('TOUCH', mix(BASE, armR=relax(0.0), handR=H_RELAX))
        S('FLINCH', mix(BASE, armR=relax(-0.022, 0.018), handR=H_TENSE)); S('HOVER', mix(BASE, armR=relax(-0.012, 0.012), handR=H_RELAX))
        LAY['armR'] = [(cfg['t0'], 'DR0', 'hold'), (72.30, 'DR0', 'hold'), (gt(G_TOUCH), 'TOUCH', 'key'), (gt(G_TOUCH + 3), 'FLINCH', 'pass'), (gt(G_TOUCH + 10), 'HOVER', 'key'),
                       (gt(G_OUT), 'HOVER', 'hold'), (gt(G_OUT + 2), 'RECOIL', 'pass'), (gt(G_OUT + 6), 'AWAY', 'key')]
    if OV.get('flutter'):
        # 11-16 作者「どれも不自然。落ちてきてる言の葉がいまいち落ちてる感じがなくて予定調和的。言の葉は言ではなく彩に」：
        # 手は待たない。下ろした手（画の外）が、揺れて落ちてくる「彩」に気づいて遅れて上がり（0.6 秒）、通りすがりの字の角を指先でつつく。
        # 当たった瞬間に指がわずかにすくみ、そのまま字のそばに浮く（2 版目の手の運び＝作者が良いと言った「触れた指先」をもとに、出だしを遅らせて短く）
        S('FLINCH', mix(BASE, armR=reach(0.030, back=(0.0, 1.0, -0.10)), handR=H_TENSE))
        G_RE = G_TOUCH - 15
        WLOCK += [('OUT', 'TOUCH', '.R'), ('MID', 'TOUCH', '.R'), ('NEAR', 'TOUCH', '.R'), ('RECOIL', 'HOVER', '.R'), ('AWAY', 'HOVER', '.R')]      # 11-21：上がる間・引く間は手首を固める（つつく点・時刻は同じ）
        LAY['armR'] = [(cfg['t0'], 'OUT', 'hold'), (gt(G_RE), 'OUT', 'hold'), (gt(G_RE + 7), 'MID', 'pass'), (gt(G_TOUCH - 4), 'NEAR', 'pass'), (gt(G_TOUCH), 'TOUCH', 'key'),
                       (gt(G_TOUCH + 4), 'FLINCH', 'pass'), (gt(G_TOUCH + 12), 'HOVER', 'key'), (gt(G_OUT), 'HOVER', 'hold'), (gt(G_OUT + 2), 'RECOIL', 'pass'), (gt(G_OUT + 6), 'AWAY', 'key')]
    if OV.get('miss'):
        # 11-23 2番Bメロ（docs/plan_full_v4.md 2B、作者「良いです！」）：同じ落ち方の「彩」が指の前を素通りする。手は 1 番と同じ短い上げ方で届くが当たらず、伸ばしたまま止まる（引かない）
        LAY['armR'] = [(cfg['t0'], 'OUT', 'hold'), (gt(G_RE), 'OUT', 'hold'), (gt(G_RE + 7), 'MID', 'pass'), (gt(G_TOUCH - 4), 'NEAR', 'pass'), (gt(G_TOUCH), 'TOUCH', 'key'),
                       (gt(G_TOUCH + 14), 'HOVER', 'key'), (cfg['t1'] + 1, 'HOVER', 'hold')]
        LAY['body'] = [(cfg['t0'], 'TOUCH', 'hold'), (cfg['t1'] + 1, 'TOUCH', 'hold')]
    FACE = [(cfg['t0'], {'真面目': 0.3})]
    DYN = False
    STEPS = [(SHOW0, SHOW1 + 2, 2, G_TOUCH)]
elif SEQ == 'nod':
    # 戸惑い（後ろ足に乗って上体を引く）→ 気づく（上体が起きる）→ 一つうなずく。腕は両方下ろしたまま（手を胸に当てる芝居は入れない）
    UN = mix(stance('R', 0.10, 0.10, 0.80), spine=(-4, -3.5, 7), shrug=(5, 7), sh_fwd=(0, 4), head=(5, -10, 3), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)
    ND = OV.get('nod_deg', 13)                 # 小さく一度、こくり
    N0 = mix(UN, spine=(-1, -1, 2), shrug=(0, 1), sh_fwd=(0, 1), head=(4, 0, 0), armR=A_HANG_R, handR=H_RELAX, armL=A_HANG_L, handL=H_RELAX)
    N1 = mix(N0, spine=(1.5, -1.2, 2.3), head=(ND, -1, 0.5))
    N2 = mix(N0, spine=(0, -1, 2), head=(7, 0, 0))
    S('U0', UN); S('Ul', mix(UN, head=(1, 9, -2))); S('N0', N0); S('N1', N1); S('N2', N2)
    LAY['body'] = [(cfg['t0'], 'U0', 'hold'), (90.9, 'U0', 'hold'), (92.0, 'N0', 'key'), (92.86, 'N0', 'hold'), (93.30, 'N1', 'key', dict(a_in=0.5)), (93.95, 'N2', 'key'), (94.6, 'N2', 'hold')]
    LAY['head'] = [(cfg['t0'], 'U0', 'hold'), (90.95, 'U0', 'hold'), (91.65, 'N0', 'key'), (92.86, 'N0', 'hold'),
                   (93.21, 'N1', 'key', dict(anti=0.08, lead=0.12, a_in=0.7)), (93.85, 'N2', 'key'), (94.6, 'N2', 'hold')]
    FACE = [(cfg['t0'], {'困る': 0.3, 'あ': 0.12, '真面目': 0.0}), (91.3, {'困る': 0.3, 'あ': 0.12, '真面目': 0.0}), (91.8, {'困る': 0.0, 'あ': 0.0, '真面目': 0.3})]
    G_M = tg(90.8824) - 1                                   # 「奥」の 1 コマ前：斜め前の寄りへ（気づく）
    G_N = tg(92.9412)                                       # 「鳴・り」：うなずきの動き出しで切る（動きの途中で切って、次の画で下げきる）
    STEPS = [(SHOW0, G_M, 3, SHOW0), (G_M, G_N, 3, G_M), (G_N, tg(93.42), 2, G_N), (tg(93.42), SHOW1 + 2, 3, tg(93.42))]
elif SEQ == 'clasp':
    N2 = mix(clasp(ang=0.45), spine=(0.5, -1, 2), shrug=(0, 1), sh_fwd=(0, 1), head=(9, 0, 0), armR=A_HANG_R, handR=H_RELAX, armL=A_HANG_L, handL=H_RELAX)
    rh = K6['armR']
    G1 = mix(K6, shrug=(1, 1), head=(11, 0, 0), spine=(1, -1, 2),
             armL=dict(tgt=(0.150, -0.225, -0.250), sp='chest', pole=(1.0, 0.3, -0.5), psp='chest', f=(-0.35, -0.45, 0.82), n=(-0.5, 0.75, -0.4)), handL=H_OPEN,
             armR=dict(rh, tgt=(rh['tgt'][0] - 0.035, rh['tgt'][1] - 0.045, rh['tgt'][2] - 0.010)), handR=H_CUP)
    G2 = mix(K6, shrug=(2, 2), head=(13, 0, 0), handL=dict(H_FIST, curl=(0.70, 0.78, 0.84, 0.88), thumb=(30, 40, 8)),
             armR=dict(rh, tgt=(rh['tgt'][0] - 0.018, rh['tgt'][1] - 0.030, rh['tgt'][2])), handR=H_CUP)
    G3 = mix(K6, shrug=(5.5, 5.5), head=(K6['head'][0] + 3, 0, 0), spine=(3, -1, 2), handL=H_FIST_T)
    G5 = mix(K6, head=(K6['head'][0] + 6, 0, 0), shrug=(2, 2))
    S('N2', N2); S('G1', G1); S('G2', G2); S('G3', G3); S('G4', K6); S('G5', G5)
    WLOCK += [('N2', 'G2', '.L'), ('G1', 'G2', '.L'), ('N2', 'G1', '.R')]      # 11-21：画の左下から入ってくる間（〜95.5）は手首を固める。向きは画の外（94.4 のカットの頭）で決めておく
    LAY['body'] = [(cfg['t0'], 'N2', 'hold'), (94.20, 'N2', 'hold'), (94.85, 'G1', 'pass'), (95.50, 'G2', 'pass'), (96.10, 'G3', 'key', dict(a_in=0.4)), (96.85, 'G4', 'key'), (98.9, 'G5', 'key')]
    LAY['armL'] = [(cfg['t0'], 'N2', 'hold'), (94.25, 'N2', 'hold'), (94.90, 'G1', 'pass'), (95.53, 'G2', 'key', dict(a_in=0.5)), (96.10, 'G3', 'key'), (96.85, 'G4', 'key'), (98.9, 'G5', 'hold')]
    LAY['armR'] = [(cfg['t0'], 'N2', 'hold'), (94.20, 'N2', 'hold'), (94.80, 'G1', 'pass'), (95.60, 'G2', 'key'), (96.13, 'G3', 'key', dict(a_in=0.3)), (96.85, 'G4', 'key'), (98.9, 'G5', 'hold')]
    FACE = [(cfg['t0'], {'真面目': 0.35})]
    STEPS = [(SHOW0, tg(95.9), 3, SHOW0), (tg(95.9), tg(96.4), 2, tg(95.9)), (tg(96.4), SHOW1 + 2, 3, tg(96.4))]
elif SEQ == 'uta':
    G5 = mix(K6, head=(34, 0, 0), shrug=(2, 2), eyes=(0, 0), brow=(0, 0))                 # 握ったまま顔を伏せている
    L1 = mix(G5, armR=dict(tgt=(-0.105, -0.240, -0.150), sp='chest', pole=(-0.8, 0.5, -0.6), psp='chest', f=(0.35, -0.35, 0.65), n=(0.5, 0.7, -0.4)), handR=H_OPEN)
    L2 = mix(K7, armR=dict(tgt=(-0.095, -0.150, -0.365), sp='sh', pole=(-0.4, 1.0, -0.2), wrist=(16, 0, 0)), handR=H_RELAX)
    IN = mix(K7, spine=(K7['spine'][0] - 3.5, K7['spine'][1], K7['spine'][2]), shrug=(K7['shrug'][0] + 3, K7['shrug'][1] + 3.5), head=(K7['head'][0] - 3, K7['head'][1], K7['head'][2]))
    R2 = mix(K7, head=(K7['head'][0] + 2.5, K7['head'][1], K7['head'][2]), spine=(K7['spine'][0] + 1.5, K7['spine'][1], K7['spine'][2]))
    S('G5', G5); S('L1', L1); S('L2', L2); S('IN', IN); S('RS', K7); S('R2', R2)
    # 第 2 版：顔の超寄りと「パチッと灯る」をやめる。伏せた顔が静かに上がり、歌の頭（99.71）で目が開く。表情は静かな決意（怒りを弱める）
    KQP = dict(dict(pitch=5, yaw=-3, roll=2, eyes=(0, 0), brow=(0, 0), twist=8),      # 顔は作り込まない：目・眉の骨は動かさない、顎は軽く引くだけ。表情は同梱モーフ 1 個を弱く
                **{k_: (tuple(v_) if isinstance(v_, list) else v_) for k_, v_ in OV.get('kq', {}).items()})
    KQ = resolve(**KQP)
    print('LOG morphs', [k_.name for k_ in KB], flush=True)
    INQ = mix(KQ, spine=(KQ['spine'][0] - 2.5, KQ['spine'][1], KQ['spine'][2]), shrug=(KQ['shrug'][0] + 2, KQ['shrug'][1] + 2.5), head=(KQ['head'][0] - 2, KQ['head'][1], KQ['head'][2]))
    R2Q = mix(KQ, head=(KQ['head'][0] + 2, KQ['head'][1], KQ['head'][2]))
    L2 = mix(KQ, armR=dict(tgt=(-0.095, -0.150, -0.365), sp='sh', pole=(-0.4, 1.0, -0.2), wrist=(16, 0, 0)), handR=H_RELAX)
    SPEC.clear(); S('G5', G5); S('L1', L1); S('L2', L2); S('IN', INQ); S('RS', KQ); S('R2', R2Q)
    G_U3 = tg(101.1765) - 1
    LAY['body'] = [(cfg['t0'], 'G5', 'hold'), (99.05, 'G5', 'hold'), (100.00, 'IN', 'key'), (100.70, 'R2', 'key'), (101.8, 'RS', 'key'), (105.6, 'RS', 'hold')]
    LAY['armL'] = [(cfg['t0'], 'G5', 'hold'), (99.10, 'G5', 'hold'), (100.05, 'RS', 'key'), (105.6, 'RS', 'hold')]
    LAY['armR'] = [(cfg['t0'], 'G5', 'hold'), (98.90, 'G5', 'hold'), (99.40, 'L1', 'pass'), (99.95, 'L2', 'pass'), (100.55, 'RS', 'key', dict(a_in=0.4)), (105.6, 'RS', 'hold')]
    LAY['head'] = [(cfg['t0'], 'G5', 'hold'), (99.12, 'G5', 'hold'), (100.05, 'IN', 'key', dict(a_in=0.3)), (100.70, 'R2', 'key'), (101.7, 'RS', 'key'), (105.6, 'RS', 'hold')]
    FQ = dict(OV.get('fq', {'真面目': 0.3})); fr_ = lambda bl, k=1.0: dict({k_: v_ for k_, v_ in FQ.items()}, **{'まばたき': bl})
    FACE = [(cfg['t0'], dict({k_: 0.0 for k_ in FQ}, **{'真面目': 0.35, 'まばたき': 1.0})), (99.60, fr_(1.0, 0.6)), (99.76, fr_(0.45)), (99.92, fr_(0.0)),
            (103.10, fr_(0.0)), (103.18, fr_(1.0)), (103.23, fr_(1.0)), (103.38, fr_(0.0))]
    STEPS = [(SHOW0, SHOW1 + 2, 2, SHOW0)]
    if VAR in ('c', 'd'):
        # 第 3 版（作者 11-11）：遠景をやめ、腰から鼻の「歌う姿」。左手を胸に添え、右手を前へ差し出す。顔は一瞬だけ
        LOPEN = OV.get('l_open', True)          # 左手：開いて胸に当てる（False＝拳のまま）
        AL = dict(tgt=tuple(OV.get('al_tgt', (0.030, -0.170, -0.140))), sp='chest', pole=(1.0, 0.45, -0.55), psp='chest', f=(-0.72, -0.12, 0.62), n=(-0.2, 0.95, -0.2)) if LOPEN else KQ['armL']
        HL = dict(curl=(0.16, 0.20, 0.25, 0.30), spread=3, thumb=(10, 10, -4)) if LOPEN else H_FIST_T
        RF = tuple(OV.get('r_f', (0.18, -0.90, 0.22))); RN = tuple(OV.get('r_n', (0.72, 0.0, 0.68)))
        def armr(t): return dict(tgt=t, sp='chest', pole=(-0.55, 0.45, -1.0), psp='chest', f=RF, n=RN)
        HR = dict(curl=(0.16, 0.24, 0.30, 0.36), spread=3, thumb=(12, 12, -6))
        SA = mix(KQ, spine=(-1.5, -1.5, 5), shrug=(3, 1), sh_fwd=(2, 3), head=(6, -3, 2), armL=AL, handL=HL, armR=armr((-0.120, -0.235, -0.270)), handR=H_CUP)
        SB = mix(SA, spine=(1.0, -2.0, 7), shrug=(2.5, 1.5), sh_fwd=(2, 6), head=(5, -4, 2), armR=armr((-0.150, -0.325, -0.215)), handR=HR)
        SC = mix(SB, spine=(2.5, -2.5, 8), shrug=(3.5, 2.5), sh_fwd=(2, 8), head=(6, -4, 2.5), armR=armr((-0.160, -0.355, -0.195)))       # 「時」の頭で、わずかに体が入る
        SD = mix(SB, spine=(1.5, -2.0, 7.5), shrug=(2, 1.5), sh_fwd=(2, 7), head=(5, -3, 2), armR=armr((-0.158, -0.345, -0.205)))
        S('SA', SA); S('SB', SB); S('SC', SC); S('SD', SD)
        LAY['body'] = [(cfg['t0'], 'G5', 'hold'), (99.05, 'G5', 'hold'), (100.00, 'IN', 'key'), (100.60, 'SA', 'pass'), (101.50, 'SB', 'key'), (102.9, 'SB', 'hold'), (103.55, 'SC', 'key', dict(anti=0.05)), (105.7, 'SD', 'key')]
        LAY['head'] = [(cfg['t0'], 'G5', 'hold'), (99.12, 'G5', 'hold'), (100.05, 'IN', 'key', dict(a_in=0.3)), (100.70, 'SA', 'key'), (101.5, 'SB', 'key'), (102.9, 'SB', 'hold'), (103.5, 'SC', 'key'), (105.7, 'SD', 'key')]
        LAY['armL'] = [(cfg['t0'], 'G5', 'hold'), (99.20, 'G5', 'hold'), (100.30, 'SA', 'key'), (101.5, 'SB', 'key'), (103.55, 'SC', 'key'), (105.7, 'SD', 'key')]
        LAY['armR'] = [(cfg['t0'], 'G5', 'hold'), (98.90, 'G5', 'hold'), (99.45, 'L1', 'pass'), (100.35, 'SA', 'pass'), (101.60, 'SB', 'key', dict(a_in=0.3)), (102.9, 'SB', 'hold'), (103.65, 'SC', 'key'), (105.7, 'SD', 'key')]
        FACE = [(cfg['t0'], dict({k_: 0.0 for k_ in FQ}, **{'真面目': 0.35, 'まばたき': 1.0})), (99.60, fr_(1.0)), (99.76, fr_(0.45)), (99.92, fr_(0.0))]
        G_C1 = tg(100.2941) - 1; G_F0 = tg(103.2353) - 1; G_F1 = G_F0 + 24          # 案 d：「時」の頭で 1 秒だけ顔
elif SEQ == 'talk':
    # 78.5〜89.1：ららららららあと、うなずきの前。らららららららららら＝言の葉（1 字ずつ）が花びらのように彼女のそばを漂い過ぎる（体からは出さない）。
    # 今でも 今でも＝触れた右手を、繰り返しごとに寄って見せる。手は少しずつ閉じていく（うなずき・握るへの橋）。目は映さない（後ろ・横・鼻から下・手元）
    TB0 = mix(stance('R', 0.08, 0.0, 0.62), spine=(3, -1, 2), shrug=(2, 2), sh_fwd=(1, 2), head=(13, -3, 1), armL=A_HANG_L, handL=H_RELAX, armR=A_HANG_R, handR=H_RELAX)
    TB1 = mix(TB0, spine=(2, -1.5, 4), head=(10, OV.get('look_yaw', 9), -1))           # 漂う字を追うように、頭だけ本人の左へ
    TB2 = mix(TB0, spine=(4, -1, 1), shrug=(1, 1), head=(17, 2, 1))                     # 字が去って、少しうつむく
    TBH = mix(TB2, head=(OV.get('hand_head', (24, -10, 0))))                             # 手を見る（顔は画面の外）
    def arh(dz=0.0, dy=0.0): return dict(tgt=tuple(OV.get('hand_tgt', (-0.040, -0.185, -0.300))[k] + (0, dy, dz)[k] for k in range(3)), sp='sh', pole=(-0.6, 0.5, -1.0),
                                         f=tuple(OV.get('hand_f', (0.30, -0.93, 0.10))), n=tuple(OV.get('hand_n', (0.15, 0.10, 1.0))))    # 腰の高さで、手のひらを上に
    AR1 = arh(0.004, -0.006)
    HR0 = dict(curl=(0.16, 0.22, 0.28, 0.34), spread=3, thumb=(10, 12, -4))               # 開いた手
    HR1 = dict(curl=(0.38, 0.48, 0.56, 0.64), spread=1, thumb=(18, 26, 0))                 # 今でも（1）：少し閉じる
    HR3 = dict(curl=(0.74, 0.84, 0.90, 0.94), spread=0, thumb=(32, 52, 10))                # 今でも（2）：閉じきる手前
    S('T0', TB0); S('T1', TB1); S('T2', TB2)
    S('H0', mix(TBH, armR=arh(), handR=HR0)); S('H1', mix(TBH, armR=AR1, handR=HR1)); S('H2', mix(TBH, shrug=(1.5, 2.5), armR=AR1, handR=H_LOOSEFIST)); S('H3', mix(TBH, shrug=(1.5, 3), armR=arh(0.008, -0.010), handR=HR3))
    G_A2 = tg(81.1765) - 1; G_A3 = tg(82.6471) - 1; G_B1 = tg(85.5882) - 1; G_B2 = tg(87.3529) - 1
    LAY['body'] = [(cfg['t0'], 'T0', 'hold'), (82.9, 'T0', 'hold'), (84.3, 'T2', 'key'), (89.4, 'T2', 'hold')]
    LAY['head'] = [(cfg['t0'], 'T0', 'hold'), (79.45, 'T0', 'hold'), (80.75, 'T1', 'key'), (82.9, 'T1', 'hold'), (84.4, 'T2', 'key'), (89.4, 'T2', 'hold')]
    LAY['head'][-2:] = [(84.4, 'T2', 'key'), (85.0, 'T2', 'hold'), (85.9, 'H0', 'key'), (89.4, 'H0', 'hold')]
    LAY['armR'] = [(cfg['t0'], 'T0', 'hold'), (84.3, 'T0', 'hold'), (85.45, 'H0', 'key'), (86.45, 'H0', 'hold'), (87.25, 'H1', 'key'), (87.95, 'H1', 'hold'),
                   (88.30, 'H2', 'pass'), (88.85, 'H3', 'key'), (89.4, 'H3', 'hold')]
    FACE = [(cfg['t0'], {'真面目': 0.2})]
    STEPS = [(SHOW0, SHOW1 + 2, 2, SHOW0)]

if SEQ == 'talk2':
    # 78.5〜89.1 作者の筋（11-08、docs/author_checklist.md C5）：チョン → 温かい光（stg_2_touch）→ びっくりして少し後ずさる → まわりの昔の会話の文字から彩りが立ち上る
    # → 立ち上る光に囲まれて戸惑うように後ずさる → 少しして何かに気づく（→ 89.1 うなずき：stg_3_nod_clasp）。終わりの姿勢は nod の U0 と同じ値
    UN = mix(stance('R', 0.10, 0.10, 0.80), spine=(-4, -3.5, 7), shrug=(5, 7), sh_fwd=(0, 4), head=(5, -10, 3), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)
    P0 = mix(stance('R', 0.08, 0.0, 0.55), spine=(-3, -2, -3), shrug=(8, 9), sh_fwd=(0, 4), head=(9, -5, 2), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)     # びっくりして固まる
    P1 = mix(stance('R', 0.16, 0.04, 0.80), spine=(-4, -3, 6), shrug=(6, 8), sh_fwd=(0, 4), head=(4, -9, 3), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)    # 右足を引いた（左足はそのまま）
    LIFT_ = OV.get('step_lift', 0.022)
    S('P0', P0); S('P1', P1); S('UN', UN)
    S('P1L', mix(P1, ikR=(P1['ikR'][0], (P0['ikR'][1] + P1['ikR'][1]) / 2, LIFT_)))          # 引く足が床から少し浮く通過点
    S('UNL', mix(UN, ikL=(UN['ikL'][0], (P1['ikL'][1] + UN['ikL'][1]) / 2, LIFT_)))
    S('G1', mix(P1, head=(3, 13, -2))); S('G2', mix(P1, head=(2, -17, 4)))                   # 戸惑ってあたりを見る（顔は画面の外）
    S('HR', mix(UN, head=(0, -6, 2)))                                                       # 少し顔が上がる：気づきはじめ
    LAY['body'] = [(cfg['t0'], 'P0', 'hold'), (80.30, 'P0', 'hold'), (80.95, 'P1', 'key', dict(anti=0.06)), (83.65, 'P1', 'hold'), (84.45, 'UN', 'key'), (89.5, 'UN', 'hold')]
    LAY['feet'] = [(cfg['t0'], 'P0', 'hold'), (80.36, 'P0', 'hold'), (80.60, 'P1L', 'pass'), (80.86, 'P1', 'key'), (83.70, 'P1', 'hold'), (83.98, 'UNL', 'pass'), (84.30, 'UN', 'key'), (89.5, 'UN', 'hold')]
    LAY['head'] = [(cfg['t0'], 'P0', 'hold'), (80.40, 'P0', 'hold'), (81.00, 'P1', 'key'), (81.60, 'G1', 'key'), (82.30, 'G1', 'hold'), (82.85, 'G2', 'key'), (83.60, 'G2', 'hold'),
                   (84.50, 'UN', 'key'), (86.30, 'UN', 'hold'), (87.20, 'HR', 'key'), (88.00, 'HR', 'hold'), (88.75, 'UN', 'key'), (89.5, 'UN', 'hold')]
    FACE = [(cfg['t0'], {'困る': 0.3, 'あ': 0.12, '真面目': 0.0})]          # nod の頭と同じ
    STEPS = [(SHOW0, SHOW1 + 2, 2, SHOW0)]

if SEQ == 'talk3':
    # 78.5〜89.1 第 3 版（docs/plan_v7.md §4 の 6 カット、原因 → 反応）：灯った「言」の温かさが周りの昔の言葉へ移る → 驚いて一歩引く（足元ではもう彩りが昇る）
    # → 肩越しに、灰色の言葉から色の層が剥がれて昇る → 横で腰〜顎、もう一歩引く → 見上げ：昇った彩りが上で明かりになり、照り返しが指先に届く → 胸〜顎、指先が内へ丸まる
    # 体の値は talk2 と同じ（終わりの姿勢は nod の U0）。頭は左右に振らない。右手だけ、照り返しを受けてみぞおちの高さへ上がる（IK：胸の座標の点へ）
    Y0 = OV.get('y0', 0.0); YB = OV.get('yb', 0.29)   # bm04：驚いて引く 2 歩目を 35cm に。始めの立ち位置は touch と同じ（物理の始まりで体が跳ばない＝リボンが折れない）、UN を 29cm 後ろへ、UN（＝nod の U0）より前の立ち位置を 6cm 前へ（カメラは全部この場面の体から決めるので、つなぎの画は変わらない）
    TBASE = mix(stance('R', 0.08, Y0, 0.60), spine=(5, -2, -5), shrug=(2, 3), sh_fwd=(0, 6), head=(15, -9, 1), armL=A_HANG_L, handL=H_RELAX)    # touch の BASE
    TW = (-0.045, -0.385, -0.115); TF = (0.10, -1.0, 0.06); TN = (0.70, 0.0, -0.70)
    def reach(k, back=(0.0, 1.0, -0.35)):
        return dict(tgt=(TW[0] + back[0] * k, TW[1] + back[1] * k, TW[2] + back[2] * k), sp='sh', pole=(-0.7, 0.25, -1.0), f=TF, n=TN)
    S('TT', mix(TBASE, armR=reach(0.0), handR=H_TOUCH))                                                  # touch の TOUCH（「言」の位置を出すためだけ）
    S('T0', mix(TBASE, spine=(-3, -2, -3), shrug=(8, 9), armR=reach(0.30, back=(-0.1, 1.0, 0.1)), handR=H_TENSE))     # touch の終わり（AWAY）
    S('HOV3', mix(TBASE, armR=reach(0.040, back=(0.0, 1.0, 0.30)), handR=H_TOUCH)); WLOCK += [('T0', 'HOV3', '.R')]      # 11-21：touch の AWAY と同じ手首（touch の wrist_lock と合わせる）
    UN = mix(stance('R', 0.10, 0.10 + YB, 0.80), spine=(-4, -3.5, 7), shrug=(5, 7), sh_fwd=(0, 4), head=(5, -10, 3), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)
    P0 = mix(stance('R', 0.08, Y0, 0.55), spine=(-3, -2, -3), shrug=(8, 9), sh_fwd=(0, 4), head=(9, -5, 2), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)
    P1 = mix(stance('R', 0.16, 0.04 + Y0, 0.80), spine=(-4, -3, 6), shrug=(6, 8), sh_fwd=(0, 4), head=(4, -9, 3), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)
    LIFT_ = OV.get('step_lift', 0.022)
    S('P0', P0); S('P1', P1); S('UN', UN)
    S('P1L', mix(P1, ikR=(P1['ikR'][0], (P0['ikR'][1] + P1['ikR'][1]) / 2, LIFT_)))
    # 2 歩目（P1 → UN、12cm）：左足が浮いて引く → 着く（右足はまだ前）→ 右足が浮いて寄せる。重心は遅れて後ろへ
    UNa = mix(UN, center=tuple((P1['center'][k] + UN['center'][k]) / 2 for k in range(3)), ikR=P1['ikR'])
    S('UNL', mix(UNa, ikL=(UN['ikL'][0], (P1['ikL'][1] + UN['ikL'][1]) / 2, LIFT_ * 1.4), ikR=P1['ikR'])); S('UNa', UNa)
    S('UNR', mix(UN, ikR=(UN['ikR'][0], (P1['ikR'][1] + UN['ikR'][1]) / 2, LIFT_)))
    # 右手（conte_v6_fix §2 bm06）：前へ出さない・手のひらを上にしない。みぞおちの高さで体のすぐ前に下ろした手（指は下、手のひらは体の中心向き）。IK：胸の座標の点
    SOL = tuple(OV.get('sol_tgt', (-0.085, -0.180, -0.150)))
    AR_S = dict(tgt=SOL, sp='chest', pole=(-0.9, 0.4, -0.5), psp='chest', f=(0.25, -0.30, -0.92), n=(0.95, 0.20, 0.10))
    AR_M = dict(tgt=(SOL[0] - 0.02, SOL[1] + 0.02, SOL[2] - 0.08), sp='chest', pole=(-0.9, 0.4, -0.5), psp='chest', f=(0.15, -0.20, -0.97), n=(0.95, 0.15, 0.0))   # 上がる途中
    if OV.get('sol_wrist') is not None:      # 11-21 作者「今でも今でも、のときの手の向き変」：手の向きを前腕に対して決める（手首は前腕の線をほぼ延ばす。曲げ・ねじりは sol_wrist＝(flex, dev, pron)）
        SW_ = tuple(OV['sol_wrist'])
        AR_S = dict(tgt=SOL, sp='chest', pole=(-0.9, 0.4, -0.5), psp='chest', wrist=SW_)
        AR_M = dict(tgt=(SOL[0] - 0.02, SOL[1] + 0.02, SOL[2] - 0.08), sp='chest', pole=(-0.9, 0.4, -0.5), psp='chest', wrist=SW_)
    HR_O = dict(curl=(0.22, 0.28, 0.34, 0.40), spread=2, thumb=(8, 16, 0))          # ゆるく開いた手
    HR_C = dict(curl=(0.62, 0.72, 0.80, 0.86), spread=0, thumb=(26, 40, 6))         # 内へ丸まる（握り込まない）
    S('UHm', mix(UN, armR=AR_M, handR=HR_O)); S('UH1', mix(UN, armR=AR_S, handR=HR_O))
    S('UH2', mix(UN, shrug=(6.5, 9), armR=AR_S, handR=HR_C))                                             # 息を呑む：肩がわずかに上がって止まる
    LAY['body'] = [(cfg['t0'], 'T0', 'hold'), (80.30, 'T0', 'hold'), (80.95, 'P1', 'key', dict(anti=0.06)), (83.65, 'P1', 'hold'), (84.25, 'UNa', 'key', dict(anti=0.06)), (84.65, 'UN', 'key'),
                   (87.90, 'UN', 'hold'), (88.10, 'UH2', 'key'), (89.5, 'UH2', 'hold')]
    LAY['feet'] = [(cfg['t0'], 'T0', 'hold'), (80.36, 'T0', 'hold'), (80.60, 'P1L', 'pass'), (80.86, 'P1', 'key'), (83.70, 'P1', 'hold'), (83.98, 'UNL', 'pass'), (84.25, 'UNa', 'key'),
                   (84.45, 'UNR', 'pass'), (84.65, 'UN', 'key'), (89.5, 'UN', 'hold')]
    LAY['head'] = [(cfg['t0'], 'T0', 'hold'), (80.40, 'T0', 'hold'), (81.00, 'P1', 'key'), (84.50, 'P1', 'hold'), (85.2, 'UN', 'key'), (89.5, 'UN', 'hold')]
    LAY['armR'] = [(cfg['t0'], 'T0', 'hold'), (80.30, 'T0', 'hold'), (80.95, 'P1', 'key'), (86.25, 'P1', 'hold'), (86.75, 'UHm', 'pass'), (87.25, 'UH1', 'key', dict(a_in=0.4)),
                   (87.90, 'UH1', 'hold'), (88.50, 'UH2', 'key'), (89.5, 'UH2', 'hold')]
    FACE = [(cfg['t0'], {'困る': 0.3, 'あ': 0.12, '真面目': 0.0}), (87.70, {'困る': 0.3, 'あ': 0.12, '真面目': 0.0}), (87.95, {'困る': 0.2, 'あ': 0.22, '真面目': 0.0}),
            (88.9, {'困る': 0.3, 'あ': 0.12, '真面目': 0.0})]
    STEPS = [(SHOW0, SHOW1 + 2, 2, SHOW0)]

if SEQ == 'b2':
    # 11-23 2番Bメロの後半（184.4〜197.6。時刻は 2B の曲の時刻のまま）。体は talk3 の P1 の立ち位置で、腕を下ろして立ち尽くす（ST）。
    #   b3＝肩越し（1 番 talk3 の d4 ots と同じ式の画角）／b4＝後ろ上から昔の会話の字（d3 と同じ式）がにじんで消える／b5＝鼻から下の横の寄り（1 番 nod の n1 と同じ式）、カメラは止める。
    #   b5 の声の色は 2D で重ねる（tools/sec2b_2d.py）。ここでは喉の前の点と字の位置を書き出す（cfg pos_dump）
    Y0 = 0.0
    TBASE = mix(stance('R', 0.08, Y0, 0.60), spine=(5, -2, -5), shrug=(2, 3), sh_fwd=(0, 6), head=(15, -9, 1), armL=A_HANG_L, handL=H_RELAX)    # touch の BASE（ots の狙いの点を出すためだけ）
    TW = (-0.045, -0.385, -0.115); TF = (0.10, -1.0, 0.06); TN = (0.70, 0.0, -0.70)
    def reach(k, back=(0.0, 1.0, -0.35)):
        return dict(tgt=(TW[0] + back[0] * k, TW[1] + back[1] * k, TW[2] + back[2] * k), sp='sh', pole=(-0.7, 0.25, -1.0), f=TF, n=TN)
    S('TT', mix(TBASE, armR=reach(0.0), handR=H_TOUCH))
    P1 = mix(stance('R', 0.16, 0.04 + Y0, 0.80), spine=(-4, -3, 6), shrug=(6, 8), sh_fwd=(0, 4), head=(4, -9, 3), armR=A_OUT_R, handR=H_TENSE, armL=A_OUT_L, handL=H_TENSE)
    S('P1', P1)
    BH = tuple(OV.get('b2_head', (12, -6, 2)))
    ST = mix(P1, spine=(-2, -2, 4), shrug=(3, 4), sh_fwd=(0, 5), head=BH, armR=A_HANG_R, handR=H_RELAX, armL=A_HANG_L, handL=H_RELAX)
    S('ST', ST)
    S('STi', mix(ST, shrug=(5, 6), spine=(-3.5, -2, 4), head=(BH[0] - 2.5, BH[1], BH[2])))      # 歌い出しの前に小さく息を吸う（肩がわずかに上がり、顎が少し起きる）
    S('STs', mix(ST, shrug=(3.5, 4.5), head=(BH[0] - 1.5, BH[1], BH[2])))
    LAY['body'] = [(cfg['t0'], 'ST', 'hold'), (192.85, 'ST', 'hold'), (193.20, 'STi', 'key'), (194.0, 'STs', 'key'), (cfg['t1'] + 1, 'STs', 'hold')]
    FACE = [(cfg['t0'], {'真面目': 0.15, '困る': 0.12})]
    STEPS = [(SHOW0, SHOW1 + 2, 2, SHOW0)]

if SEQ == 'sabi':
    # サビ 98.8〜129.5：体の動きは Kimodo（tools/m2_retarget.py で流し込む）。ここでは指の形と、物理の空回し用の立ち姿だけ決める
    S_AL = dict(tgt=(0.030, -0.170, -0.140), sp='chest', pole=(1.0, 0.45, -0.55), psp='chest', f=(-0.72, -0.12, 0.62), n=(-0.2, 0.95, -0.2))       # 左手：開いて胸に当てる（第 3 版で確かめた形）
    S_AR = dict(tgt=tuple(OV.get('ar_tgt', (-0.040, -0.200, -0.185))), sp='chest', pole=(-1.0, 0.45, -0.55), psp='chest', f=(0.72, -0.12, 0.62), n=(0.2, 0.95, -0.2))   # 右手：左手の下・少し手前で胸に当てる
    S_HL = dict(curl=(0.16, 0.20, 0.25, 0.30), spread=3, thumb=(10, 10, -4)); S_HR = dict(curl=(0.16, 0.24, 0.30, 0.36), spread=3, thumb=(12, 12, -6))
    S('Z', mix(stance('R', 0.06, 0.0, 0.55), armL=A_HANG_L, handL=S_HL, armR=A_HANG_R, handR=S_HR))
    LAY['body'] = [(cfg['t0'], 'Z', 'hold'), (cfg['t1'] + 1, 'Z', 'hold')]
    FACE = [(cfg['t0'], {'真面目': 0.3, 'まばたき': 1.0}), (99.60, {'真面目': 0.3, 'まばたき': 1.0}), (99.76, {'真面目': 0.3, 'まばたき': 0.45}), (99.92, {'真面目': 0.3, 'まばたき': 0.0}),
            (121.6, {'真面目': 0.3, 'まばたき': 0.0}), (122.6, {'真面目': 0.3, 'まばたき': 0.75})]         # うつむくと目を伏せる
    if cfg.get('kver') == 'vmd': FACE[-2:] = [(120.9, {'真面目': 0.3, 'まばたき': 0.0}), (121.2, {'真面目': 0.3, 'まばたき': 0.85})]      # 第 2 版：彩どりが で目を伏せる（121.3 には目を見せない）
    DYN = False

BUILT = {k: R.build(v) for k, v in SPEC.items()}
for dst_, src_, s_ in (WLOCK if WL_ON else []):
    for b_ in ('手捩' + s_, '手首' + s_): BUILT[dst_][b_] = BUILT[src_][b_]
if WL_ON: print('LOG wrist_lock', WLOCK, flush=True)
def at_pose(pid, fn):
    R.apply(BUILT[pid]); v = fn(); return v
def wpt(p): return MW @ Vector(p)
def tip_w():
    b = pb['人指３.R']; return MW @ b.tail, (MW.to_3x3() @ (b.tail - b.head)).normalized()
def eyes_w(): return MW @ ((pb['目.L'].head + pb['目.R'].head) / 2 + R.delta('頭') @ Vector((0, -0.075, 0.0)))
def chin_w(): return MW @ (R.xform('頭') @ CHIN0)
def hands_w(): return MW @ ((pb['中指１.L'].head + pb['中指１.R'].head) / 2)

# ---- ポーズを毎コマ焼いて、コマ打ちで間引く ----
first_id = LAY['body'][0][1]
names = [n for n in BUILT[first_id] if any((p[n][0].rotation_difference(BUILT[first_id][n][0]).angle > 1e-4 or (p[n][1] - BUILT[first_id][n][1]).length > 1e-5) for p in BUILT.values())
         or BUILT[first_id][n][0].angle > 1e-4 or BUILT[first_id][n][1].length > 1e-5]
ALIVE_N = ('センター', '下半身', '上半身', '上半身2', '首', '頭', '肩.L', '肩.R', '腕.L', '腕.R', '両目')
track = sorted(set(names) | {n for n in ALIVE_N if n in pb})
TR = MO.make_tracks(LAY, track, BUILT)
F_POSE = 40; GA = G0 + F_POSE - 1; f_end = gf(SHOW1) + 2
BK = MO.bake(TR, gt(GA), gt(SHOW1 + 4), FPS, dyn=DYN)
PH_SMOOTH = [bool(cfg.get('phys_smooth')) and SEQ != 'sabi']      # 11-21：物理は毎コマなめらかな体で流し、結果（物理の骨の向き）を焼いてから、体だけコマ打ちに戻す
def qg(g):
    if PH_SMOOTH[0]: return g
    for ga, gb, n, anc in STEPS:
        if ga <= g < gb: return anc + ((g - anc) // n) * n
    return g
ALV = cfg.get('alive', {'touch': 0.3, 'talk': 0.6, 'talk2': 0.7, 'talk3': 0.7,'nod': 0.8, 'clasp': 0.6, 'uta': 0.9, 'sabi': 0.0, 'b2': 0.35}[SEQ])
rest3 = R.rest3i; X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
rng_e = random.Random(11); sacc = []; t_ = 100.4
while t_ < cfg['t1'] + 1: sacc.append((t_, rng_e.uniform(-0.7, 0.7), rng_e.uniform(-0.5, 0.5))); t_ += rng_e.uniform(0.7, 1.6)
def sacc_at(t):
    v = (0.0, 0.0)
    for ts, a_, b_ in sacc:
        if t >= ts: v = (a_, b_)
    return v
def pose_g(g):
    """コマ g の姿勢 {骨: (quat, loc)}（コマ打ち込み、呼吸・重心の揺れ込み）"""
    q_ = qg(g); t = gt(q_); i = max(0, min(q_ - GA, len(BK[track[0]]) - 1)); out = {}
    bb = IDLE.breath(t); b2 = IDLE.breath(t - 0.12); k = ALV
    s2 = math.sin(2 * math.pi * (t - 0.35) / (2 * IDLE.BAR) + 0.4)
    rot = {'下半身': [(Y_, 0.6 * s2 * k)], '上半身': [(X_, -0.5 * bb * k), (Y_, -0.5 * s2 * k)], '上半身2': [(X_, -0.45 * b2 * k)],
           '首': [(Z_, IDLE.noise(t - 0.3, 0.35 * k, 0.5)), (X_, IDLE.noise(t - 0.3, 0.2 * k, 2.1))],
           '頭': [(Z_, IDLE.noise(t - 0.5, 0.4 * k, 1.3)), (X_, -0.25 * b2 * k + IDLE.noise(t - 0.5, 0.2 * k, 3.3)), (Y_, IDLE.noise(t, 0.3 * k, 4.4))],
           '肩.L': [(Y_, -0.8 * bb * k)], '肩.R': [(Y_, 0.7 * IDLE.breath(t - 0.05) * k)]}
    if SEQ == 'uta':
        sa = sacc_at(gt(g)); rot['両目'] = [(Z_, sa[0])]          # 視線の小さな横の跳びだけ（上下には動かさない）
    for n in track:
        q, l = BK[n][i]
        for ax, deg in rot.get(n, []): q = q @ Quaternion((rest3[n] @ ax).normalized(), math.radians(deg))
        out[n] = (q, l)
    return out

# ================= ショット（カメラ） =================
# tgt＝狙う点（世界）、az＝0 が正面・負が本人の右、el＝仰角、dist（→ dist1 へごく遅く寄る）、sx／sy＝レンズシフト（＋で被写体が左／下へ）、focus＝ピントの点
SHOTS = []
def shot(name, ga, gb, tgt, az, el, dist, lens, fstop, focus=None, dist1=None, sx=0.0, sy=0.0, nfall=22, roll=0.0, tgt1=None):
    d = dict(name=name, ga=ga, gb=gb, tgt=Vector(tgt), az=az, el=el, dist=dist, lens=lens, fstop=fstop, focus=Vector(focus if focus is not None else tgt), dist1=dist1 or dist, sx=sx, sy=sy, nfall=nfall, roll=roll, tgt1=Vector(tgt1 if tgt1 is not None else tgt))
    o = cfg.get('cams', {}).get(name, {})
    for k, v in o.items(): d[k] = Vector(v) if k in ('tgt', 'focus', 'tgt1') else v
    if 'dist' in o and 'dist1' not in o: d['dist1'] = d['dist'] * (dist1 or dist) / dist
    if 'dtgt' in o: d['tgt'] = d['tgt'] + Vector(o['dtgt']); d['tgt1'] = d['tgt1'] + Vector(o['dtgt'])
    SHOTS.append(d); return d
def cam_pos(sh, u=0.0):
    a = math.radians(-90 + sh['az']); e = math.radians(sh['el']); d = sh['dist'] + (sh['dist1'] - sh['dist']) * u
    t = sh['tgt'].lerp(sh['tgt1'], u)
    return t + d * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))), t

GLYPH_SIZE = OV.get('glyph_size', 0.9)
def cresc_p(t, c):      # 11-22 v16 作者「もう少し早く始めてクレッシェンドするように」：c＝[始まり, 満ちる秒]。0→1 のなめらかな立ち上がり
    x = max(0.0, min(1.0, (t - c[0]) / (c[1] - c[0]))); return x * x * (3 - 2 * x) if c[2:3] == ['s'] else x * x
def cresc_sample(r_, c, a, b):      # [a,b] の時刻を、密度 ∝ cresc_p で引く（棄却法）
    while True:
        t = r_.uniform(a, b)
        if r_.random() < max(0.02 if c[0] <= t else 0.0, cresc_p(t, c)): return t
FL_PH = OV.get('fl_straight_ph', 0.6)      # 11-22 v14：「彩」の位相（横の流れと回りの向き・大きさを、まわりの字と同じ式で決める値）
def straight_k(vv, ph):       # 11-22 v14 まっすぐ降る字の、横の流れ（秒あたり、画面の右へ＋）と回る速さ（rad/秒）。まわりの字も「彩」も同じ式
    return OV.get('fl_drift_k', 0.10) * vv * math.sin(ph), OV.get('fl_spin', 0.12) * math.cos(ph)
if SEQ == 'touch':
    TIP, TIP_D = at_pose('TOUCH', tip_w)
    a_ = math.radians(-90 + OV.get('t2_az', -80)); CR = Vector((-math.cos(a_), -math.sin(a_), 0)).cross(Vector((0, 0, 1))).normalized()     # t2 のカメラから見た右
    GP = TIP + CR * OV.get('touch_gap', 0.47) * GLYPH_SIZE + Vector((0, 0, OV.get('touch_dz', -0.12)))      # 触れられる字の中心：指先が字の左の縁に当たる
    if OV.get('fall'): GP = TIP + CR * OV.get('fall_dx', 0.34) * GLYPH_SIZE + Vector((0, 0, OV.get('fall_dz', 0.46) * GLYPH_SIZE))      # 降ってきた字の左下の角が指先に当たる位置
    if OV.get('flutter'): GP = TIP + CR * OV.get('fl_dx', 0.47) * GLYPH_SIZE + Vector((0, 0, OV.get('fl_dz', 0.50) * GLYPH_SIZE))      # 揺れて落ちる「彩」の左下の角を、下から上がった指先がつつく
    if OV.get('miss'): GP = GP + CR * OV['miss'].get('dx', 0.40) * GLYPH_SIZE      # 2B：同じ落ち方のまま、字の左の縁と指先の間に指 1 本分以上の暗い隙間を残して素通りする
    SH_R = at_pose('TOUCH', lambda: MW @ pb['腕.R'].head); HEADW = at_pose('TOUCH', lambda: MW @ pb['頭'].head)
    print('LOG tip', tuple(round(v, 2) for v in TIP), 'dir', tuple(round(v, 2) for v in TIP_D), 'shR', tuple(round(v, 2) for v in SH_R), flush=True)
    c_ = TIP.lerp(GP, 0.5)
    shot('t1', SHOW0, tg(72.647) - 1, c_ + Vector((0, 0, 0.5)), OV.get('t2_az', -80), 6, 16.0, 85, 2.0, focus=GP, dist1=15.0, sx=0.20, nfall=30)
    shot('t2', tg(72.647) - 1, tg(74.1176), c_, OV.get('t2_az', -80), 8, 9.6, 85, 2.8, focus=TIP, dist1=9.3, sx=0.08, nfall=14)
    shot('t2b', tg(74.1176), tg(75.8824) - 1, c_.lerp(GP, 0.3) + Vector((0, 0, 0.22)), OV.get('t2_az', -80) + 12, 4, 7.8, 85, 2.8, focus=GP, dist1=7.5, sx=0.13, nfall=10)
    shot('t3', tg(75.8824) - 1, tg(77.6), Vector((SH_R.x, (SH_R.y + GP.y) / 2, 15.45)), -110, 3, 18.5, 40, 2.0, focus=GP, dist1=17.6, sx=0.20, nfall=24)
    shot('t4', tg(77.6), SHOW1 + 2, c_, OV.get('t2_az', -80), 8, 9.6, 85, 2.8, focus=GP, sx=0.08, nfall=14)
    if OV.get('miss'):      # 2B：t1・t2（固定の寄り）→ t5（同じ位置から「彩」を画の中心に置いたままティルトダウン、着いたら止める）。t2b・t3・t4 は使わない（描く範囲の外へ）
        G_C2 = int(OV['miss']['g_cut']); far_ = SHOW1 + 40
        for s_ in SHOTS:
            if s_['name'] == 't2': s_['gb'] = G_C2
            elif s_['name'] in ('t2b', 't3', 't4'): s_['ga'], s_['gb'] = far_, far_ + 1; far_ += 2
        shot('t5', G_C2, SHOW1 + 2, c_, OV.get('t2_az', -80), 8, 9.3, 85, OV['miss'].get('t5_f', 2.8), focus=GP, sx=0.0, nfall=0)
elif SEQ == 'nod':
    CH = at_pose('N0', chin_w); NK = at_pose('N0', lambda: MW @ pb['首'].head)
    print('LOG chin', tuple(round(v, 2) for v in CH), 'neck', tuple(round(v, 2) for v in NK), flush=True)
    if VAR == 'sil':
        EY = at_pose('N0', eyes_w)
        G_M = tg(92.647) - 1
        shot('n1', SHOW0, G_M, EY + Vector((0, -0.3, -0.5)), -90, 0, 20.0, 85, 0.3, dist1=19.4, sx=0.16, nfall=16)
        shot('n2', G_M, SHOW1 + 2, EY + Vector((0, -0.3, -0.5)), -90, 0, 15.5, 85, 0.3, sx=0.16, nfall=16)
    else:
        zz = OV.get('nod_z', (-0.80, -0.40, -0.73))
        shot('n1', SHOW0, G_M, CH + Vector((0, 0.9, zz[0])), -84, -3, 14.5, 85, 0.32, focus=CH, dist1=14.0, sx=0.17, nfall=16)
        shot('n2', G_M, G_N, CH + Vector((0, 0.4, zz[1])), -58, -8, 11.5, 85, 0.32, focus=CH, dist1=11.2, sx=0.19, nfall=16)
        shot('n3', G_N, SHOW1 + 2, CH + Vector((0, 0.7, zz[2])), -84, -3, 10.2, 85, 0.32, focus=CH, sx=0.17, nfall=16)
elif SEQ == 'clasp':
    HD = at_pose('G4', hands_w); WL = at_pose('G4', lambda: MW @ pb['手首.L'].head)
    print('LOG hands', tuple(round(v, 2) for v in HD), flush=True)
    shot('c1', SHOW0, tg(96.8), HD + Vector((0, 0, 0.1)), 38, -12, 10.4, 85, 0.36, dist1=10.0, sx=-0.13, nfall=14)
    G88 = tg(98.8) if cfg.get('pillar') else SHOW1      # 柱の版は t1=99.0 で描くが、98.8 までのカメラ・光は 2 版目（t1=98.8）と同じ値にする
    if True:
        shot('c2', tg(96.8), G88 + 2, HD + Vector((0, 0, 0.1)), 38, -12, 10.0, 85, 0.36, dist1=9.4, sx=-0.13, nfall=14)
        if SHOW1 > G88: shot('c2h', G88 + 2, SHOW1 + 2, HD + Vector((0, 0, 0.1)), 38, -12, 9.4, 85, 0.36, sx=-0.13, nfall=0)      # 98.8 より後（サビの頭のつなぎ）は同じ画角のまま
elif SEQ == 'uta':
    EY = at_pose('RS', eyes_w); CHN = at_pose('RS', chin_w); FI = at_pose('RS', lambda: MW @ pb['手首.L'].head); HEADW = at_pose('RS', lambda: MW @ pb['頭'].head)
    print('LOG eyes', tuple(round(v, 2) for v in EY), 'chin', tuple(round(v, 2) for v in CHN), 'fist', tuple(round(v, 2) for v in FI), flush=True)
    # 顔が映るのは目が開く前後の 1〜2 秒だけ。歌の 2 行目（101.18）で引きの立ち姿へ切る（歌う口元を長く見せない）
    WN = dict(az=OV.get('wn_az', -32), el=0, dist=OV.get('wn_dist', 17.4), lens=50, fstop=2.8, sx=OV.get('wn_sx', -0.19))     # 腰から鼻：目は画面の上に切れる。カメラは本人の右前（差し出す右手が手前）。りりせは右寄り、歌詞は左上（背中側）
    WT = Vector((0, -1.2, EY.z - 3.75 + OV.get('wn_dz', 0.0)))
    def wn(name, ga, gb, d0, d1): shot(name, ga, gb, WT, WN['az'], WN['el'], d0, WN['lens'], WN['fstop'], focus=FI, dist1=d1, sx=WN['sx'], nfall=60)
    if VAR == 'c':      # 案 c：頭で顔を見せる（伏せ → 上がって目が開く）→ 101.18 で腰から鼻へ
        shot('u1', SHOW0, G_U3, Vector((0, 0, EY.z - 3.3)), -16, 5, 30.0, 50, 2.8, focus=EY, dist1=28.5, sx=-0.18, nfall=70)
        wn('u3', G_U3, SHOW1 + 2, WN['dist'], WN['dist'] - 1.1)
    elif VAR == 'd':    # 案 d：胸元（目は入れない）→ 99.67 で腰から鼻、歌い出し → 「時」の頭で 1 秒だけ顔 → 腰から鼻へ戻る
        shot('u0', SHOW0, G_C1, Vector((0, FI.y, FI.z - 0.3)), -26, 0, 13.5, 50, 2.8, focus=FI, sx=-0.17, nfall=40)
        wn('u1', G_C1, G_F0, WN['dist'], WN['dist'] - 0.9)
        shot('u2', G_F0, G_F1, Vector((0, 0, EY.z - 1.9)), -22, 3, 22.5, 50, 2.8, focus=EY, dist1=22.0, sx=-0.19, nfall=70)
        wn('u3', G_F1, SHOW1 + 2, WN['dist'] - 0.9, WN['dist'] - 1.4)
    elif VAR == 'b':      # 案 b：横から。目元は髪の間から見える程度 → 斜め後ろの引き
        shot('u1', SHOW0, G_U3, Vector((0, 0, EY.z - 4.6)), OV.get('b_az', 78), 2, 40.0, 50, 2.8, focus=EY, dist1=38.0, sx=-0.17, nfall=70)
        shot('u3', G_U3, SHOW1 + 2, Vector((0, 0, EY.z - 7.5)), OV.get('b_az2', 152), 4, 60.0, 40, 4.0, focus=EY, dist1=55.0, sx=-0.16, nfall=110)
    else:               # 案 a：腰から上（目線よりやや上から）→ 横からの全身の引き
        shot('u1', SHOW0, G_U3, Vector((0, 0, EY.z - 3.3)), 16, 5, 30.0, 50, 2.8, focus=EY, dist1=28.5, sx=-0.17, nfall=70)
        shot('u3', G_U3, SHOW1 + 2, Vector((0, 0, EY.z - 9.0)), OV.get('a_az2', 100), 1, 66.0, 40, 4.0, focus=EY, dist1=61.0, sx=-0.16, nfall=110)
elif SEQ == 'talk':
    SHL = at_pose('T0', lambda: MW @ pb['腕.L'].head); HDW = at_pose('T0', lambda: MW @ pb['頭'].head); CHW = at_pose('T1', chin_w)
    HRW = at_pose('H2', lambda: MW @ ((pb['手首.R'].head + pb['中指１.R'].head) / 2))
    print('LOG talk shL', tuple(round(v, 2) for v in SHL), 'head', tuple(round(v, 2) for v in HDW), 'chin', tuple(round(v, 2) for v in CHW), 'handR', tuple(round(v, 2) for v in HRW), flush=True)
    # a1 ららららら：左肩越し（後ろ）。肩と髪はぼけた手前の影、その向こうを言の葉が漂い過ぎる。りりせは右、歌詞（B1-2）は左上
    A1 = OV.get('a1', dict(tgt=(2.0, -9.0, 0.4), az=-172.9, el=-2.5, dist=11.3, lens=35, sx=-0.06))
    LF = SHL + Vector(A1['tgt'])
    shot('a1', SHOW0, G_A2, LF, A1['az'], A1['el'], A1['dist'], A1['lens'], 1.6, dist1=A1['dist'] - 0.5, sx=A1['sx'], nfall=16)
    # a2 会話の：左の横顔、鼻から下（目は画面の上に切れる）。顔は画面の左（歌詞の側）を向く
    shot('a2', G_A2, G_A3, CHW + Vector((0, 0.35, OV.get('a2_dz', -0.62))), 84, -2, 12.5, 85, 0.4, focus=CHW, dist1=12.1, sx=-0.17, nfall=14)
    # a3 場面：斜め後ろの腰から上。言の葉は遠くへ去り、光が冷える。終わりぎわに右手が上がりはじめる
    shot('a3', G_A3, G_B1, HDW + Vector((0, 0, -4.2)), OV.get('a3_az', 148), 8, 27.0, 50, 2.0, focus=HDW, dist1=29.0, sx=OV.get('a3_sx', -0.26), nfall=24)
    # b1 今でも／b2 今でも：触れた右手。同じ軸で、繰り返しごとに寄る。手は画面の左、歌詞（B2-1）は右上
    B_ = OV.get('b', dict(az=-118, el=8, d1=14.0, d2=9.0, sx=0.14))
    shot('b1', G_B1, G_B2, HRW, B_['az'], B_['el'], B_['d1'], 85, 0.45, focus=HRW, dist1=B_['d1'] * 0.95, sx=B_['sx'], nfall=14)
    shot('b2', G_B2, SHOW1 + 2, HRW, B_['az'], B_['el'] + 2, B_['d2'], 85, 0.40, focus=HRW, dist1=B_['d2'] * 0.93, sx=B_['sx'] - 0.02, nfall=12)

if SEQ == 'talk2':
    HDW = at_pose('UN', lambda: MW @ pb['頭'].head); CHW = at_pose('P1', chin_w); FTW = at_pose('P0', lambda: MW @ ((pb['足ＩＫ.L'].head + pb['足ＩＫ.R'].head) / 2))
    print('LOG talk2 head', tuple(round(v, 2) for v in HDW), 'chin', tuple(round(v, 2) for v in CHW), 'feet', tuple(round(v, 2) for v in FTW), flush=True)
    G_C2 = tg(80.2941) - 1; G_C3 = tg(81.1765) - 1; G_C4 = tg(83.0) - 1; G_C5 = tg(85.5882) - 1; G_C6 = tg(87.3529) - 1
    CS = OV.get('cs', {})
    def cs(k, d): v = dict(d); v.update(CS.get(k, {})); return v
    c1 = cs('c1', dict(az=-152, el=4, dist=42.0, lens=50, sx=-0.14, dz=-5.2))      # 斜め後ろ、頭から膝：光の中で固まる。まわりに昔の言葉
    c2 = cs('c2', dict(az=-75, el=3, dist=13.0, lens=50, sx=0.0, dz=2.2))          # 足元：右足を一歩引く
    c3 = cs('c3', dict(az=32, el=-4, dist=23.0, lens=50, sx=-0.17, dz=-4.1))      # 斜め前、鼻から下：まわりで彩りが立ち上る、あたりを見る
    c4 = cs('c4', dict(az=150, el=14, dist=46.0, lens=40, sx=-0.10, dz=-7.0))      # 斜め後ろの高め、引き：光に囲まれ、もう一歩引く
    c5 = cs('c5', dict(az=-162, el=6, dist=30.0, lens=50, sx=0.18, dz=-3.0))       # 右後ろ、肩越し：立ち上る光を見ている
    c6 = cs('c6', dict(az=-80, el=-2, dist=17.5, lens=85, sx=0.16, dz=-1.1))       # 右の横、胸から顎：気づきはじめ（→ 89.1 の横顔の寄りへ）
    shot('c1', SHOW0, G_C2, HDW + Vector((0, 0, c1['dz'])), c1['az'], c1['el'], c1['dist'], c1['lens'], 2.8, focus=HDW, dist1=c1['dist'] - 1.0, sx=c1['sx'], nfall=0)
    shot('c2', G_C2, G_C3, FTW + Vector((0, 0, c2['dz'])), c2['az'], c2['el'], c2['dist'], c2['lens'], 1.4, focus=FTW, dist1=c2['dist'] - 0.3, sx=c2['sx'], nfall=0)
    shot('c3', G_C3, G_C4, CHW + Vector((0, 0, c3['dz'])), c3['az'], c3['el'], c3['dist'], c3['lens'], 0.45, focus=CHW, dist1=c3['dist'] - 0.4, sx=c3['sx'], nfall=0)
    shot('c4', G_C4, G_C5, HDW + Vector((0, 0, c4['dz'])), c4['az'], c4['el'], c4['dist'], c4['lens'], 4.0, focus=HDW, dist1=c4['dist'] + 2.5, sx=c4['sx'], nfall=0)
    shot('c5', G_C5, G_C6, HDW + Vector((0, -5.0, c5['dz'])), c5['az'], c5['el'], c5['dist'], c5['lens'], 2.0, focus=HDW + Vector((0, -9.0, 0)), dist1=c5['dist'] - 0.6, sx=c5['sx'], nfall=0)
    shot('c6', G_C6, SHOW1 + 2, CHW + Vector((0, 0.6, c6['dz'])), c6['az'], c6['el'], c6['dist'], c6['lens'], 0.4, focus=CHW, dist1=c6['dist'] - 0.8, sx=c6['sx'], nfall=0)

if SEQ == 'talk3':
    TIP, TIP_D = at_pose('TT', tip_w); TIP0, _ = at_pose('T0', tip_w)
    a_ = math.radians(-90 - 80); CR = Vector((-math.cos(a_), -math.sin(a_), 0)).cross(Vector((0, 0, 1))).normalized()       # touch の t2 のカメラから見た右
    # fix3-3：触れた字は「彩」、位置は touch の over flutter と同じ式（GP＝TIP＋fl_dx·CR＋fl_dz·z）。t4 の狙い C_T も同じ。78.5 の字は flutter の終わり（SHOW1+2 のキー：CR·0.22＋z·LIFT·1.35）
    GP0 = TIP + CR * OV.get('fl_dx', 0.47) * GLYPH_SIZE + Vector((0, 0, OV.get('fl_dz', 0.50) * GLYPH_SIZE)); C_T = TIP.lerp(GP0, 0.5)
    GPL = GP0 + CR * 0.22 + Vector((0, 0, 0.24 * 1.35))
    TCH = OV.get('touch_char', '彩')
    HDW = at_pose('UN', lambda: MW @ pb['頭'].head); CH1 = at_pose('P1', chin_w); CHU = at_pose('UN', chin_w)
    FTW = at_pose('P0', lambda: MW @ ((pb['足ＩＫ.L'].head + pb['足ＩＫ.R'].head) / 2))
    HN6 = at_pose('UH2', lambda: MW @ ((pb['手首.R'].head + pb['中指１.R'].head) / 2)); HN5 = at_pose('UH1', lambda: MW @ ((pb['手首.R'].head + pb['中指１.R'].head) / 2))
    print('LOG talk3 tip', tuple(round(v, 2) for v in TIP), 'tip0', tuple(round(v, 2) for v in TIP0), 'GP', tuple(round(v, 2) for v in GPL), 'head', tuple(round(v, 2) for v in HDW),
          'chin1', tuple(round(v, 2) for v in CH1), 'feet', tuple(round(v, 2) for v in FTW), 'hand6', tuple(round(v, 2) for v in HN6), flush=True)
    G_D2 = tg(80.2941) - 1; G_D3 = tg(81.1765) - 1; G_D4 = tg(83.0) - 1; G_D5 = tg(85.5882) - 1; G_D6 = tg(87.3529) - 1
    LIGHT_UP = HDW + Vector(OV.get('light_ofs', (-11.06, -10.52, 6.6)))       # 昇った彩りが集まる明かり（彼女の右前の上。見上げの画で頭の後ろに重ならない位置）
    HD1 = at_pose('P1', lambda: MW @ pb['頭'].head)
    # d1 ららららら：頭の 6〜8 コマは touch の t4 と同じ画（同じ軸・同じ大きさ、周りの小さな灰の字・「言」の色）。78.8 から T.B（9.6→14）
    # fix3-2：頭は fr_touch_fl の t4 と同じ画（狙い C_T・距離 9.6・F2.8・ピントは GP0）。78.75 から字を画の中心へ寄せながら T.B（9.6→15）。終わりの狙いは字が中心（指先が左の端に入るなら少し右）に来る点
    _a1, _e1 = math.radians(-90 - 80), math.radians(8); DIR1 = Vector((math.cos(_e1) * math.cos(_a1), math.cos(_e1) * math.sin(_a1), math.sin(_e1)))
    F1_ = -DIR1; R1_ = F1_.cross(Vector((0, 0, 1))).normalized(); U1_ = R1_.cross(F1_).normalized()
    GLD = GPL + Vector((0, 0, 0.10))      # 80.3 の字（ゆっくり浮く）
    def d1_tgt(gl, d, u, v, sx=0.08):      # 字 gl を画面 (u, v) に、奥行き d で置く狙い
        wd = d * 36 / 85; hh = wd * 9 / 16
        return gl + R1_ * ((0.5 - sx - u) * wd) + U1_ * ((0.5 - v) * hh)
    D1E = OV.get('d1_d1', 15.0); wdE = D1E * 36 / 85
    utip = 0.5 + (TIP0 - GLD).dot(R1_) / wdE      # 字を真ん中に置いたときの指先の横位置
    UGE = OV.get('d1_uend', 0.42); VGE = OV.get('d1_vend', 0.45)      # 右上の歌詞（ららららら / ららららら）から離れる向き（左下）へ寄せる
    T1E = d1_tgt(GLD, D1E, UGE, VGE)
    print('LOG d1 fix3 tip-u(if centered)', round(utip, 3), 'glyph end uv', round(UGE, 3), VGE, flush=True)
    shot('d1', SHOW0, G_D2, C_T, -80, 8, 9.6, 85, OV.get('d1_f', 2.8), focus=GP0, dist1=D1E, sx=0.08, tgt1=T1E, nfall=0)
    # d2 足元：右足が一歩引く（FIX）
    shot('d2', G_D2, G_D3, FTW + Vector((0, 0, 2.2)), -75, 3, 13.0, 50, 1.4, focus=FTW, dist1=12.8, sx=0.0, nfall=0)
    # d3 肩越しを後ろ上へ（conte_v6_fix §2）：32mm・F0.8。頭と肩は左下の隅の影（帽子は画面の縁で切る）、前の宙の句を見下ろす。FIX
    D3 = OV.get('d3', dict(p=(-1.06, 11.5, 9.6), t=(-10.06, -13.5, -12.4), lens=32, sx=0.12, sy=0.15))
    p3 = HD1 + Vector(D3['p']); T3 = HD1 + Vector(D3['t']); v3 = p3 - T3
    shot('d3', G_D3, G_D4, T3, math.degrees(math.atan2(v3.y, v3.x)) + 90.0, math.degrees(math.asin(v3.z / v3.length)), v3.length, D3['lens'], OV.get('d3_f', 0.04), focus=T3 + (p3 - T3) * 0.25, sx=D3['sx'], sy=D3['sy'], nfall=0)
    # d4 膝上〜鼻下（conte_v6_fix §2）：本人の右・やや低め（el −4）・50mm の FIX。2 歩目（12cm）で体が画面の中で左へ下がる。空いた右へ彩りが押し寄せる
    D4 = OV.get('d4', dict(az=-90, el=-4, dist=37.0, dz=-6.95))
    shot('d4', G_D4, G_D5, Vector((CH1.x, CH1.y, CH1.z + D4['dz'])), D4['az'], D4['el'], D4['dist'], 50, OV.get('d4_f', 0.07), focus=Vector((CH1.x, CH1.y, 15.0)), sx=0.0, nfall=0)
    # d5（conte_v6_fix §2、推奨案）：昇る 1 字の寄り。bm00 の「言」と同じ構図・同じ光の輪（カメラは字に対して d1 の頭と同じ置き方で、字と一緒に上がる）
    G5 = HDW + Vector(OV.get('g5_ofs', (-3.0, -9.0, 13.0))); G5r = OV.get('g5_rise', 0.5)
    if cfg.get('d5_var', 'c') == 'c':
        # fix3 §0・§1-6（c 案）：FIX。人物は入らない暗い宙。字形の箔「彩」1 枚が bm00 と同じ木の葉の揺れで (0.50, 0.12) → (0.64, 0.60) へ降り、bm06 の手の位置へ渡る。
        # ぼけは F1.4 相当（この場面の縮尺では F0.07。焦点は奥へ外す。字は 4% の高さでぼけて読めない）
        D5 = OV.get('d5_dist', 15.0); _a5, _e5 = math.radians(-90 - 80), math.radians(8)
        _p5 = G5 + D5 * Vector((math.cos(_e5) * math.cos(_a5), math.cos(_e5) * math.sin(_a5), math.sin(_e5)))
        shot('d5', G_D5, G_D6, G5, -80, 8, D5, 85, OV.get('d5_f', 0.6), focus=G5 + (G5 - _p5).normalized() * D5 * OV.get('d5_fo_k', 0.0), sx=0.0, nfall=OV.get('d5_nfall', 0))      # 11-22 v17b：d5_nfall＝箔「彩」を抜いた後に、ほかのショットと同じ降る字（まっすぐ一定）を置く数。2 周目：ピントは箔（480 では半透明の箔のぼけが黒く濁ったため。字は読めてよい）
    else:
        _a5, _e5 = math.radians(-90 - 80), math.radians(8); _p5 = G5 + (C_T - GPL) + 9.6 * Vector((math.cos(_e5) * math.cos(_a5), math.cos(_e5) * math.sin(_a5), math.sin(_e5)))
        F5 = G5 + (G5 - _p5).normalized() * (OV.get('d5_fo', 30.0) if cfg.get('d5_var', 'a') == 'a' else 0.0)       # 案a：ピントを奥へ外して字を読めないぼけに
        shot('d5', G_D5, G_D6, G5 + (C_T - GPL), -80, 8, 9.6, 85, OV.get('d5_f', 0.12), focus=F5, tgt1=G5 + (C_T - GPL) + Vector((0, 0, G5r)), sx=0.08, nfall=0)
    # d6 右前（az −60）から胸〜顎：みぞおちの高さに下ろした右手を右下の 3 分の 1 の交点（横 0.66・縦 0.62）に、顎の先は上の縁（目の余裕を広げる）
    D6 = OV.get('d6', dict(az=-60, el=-3, hand_uv=(0.66, 0.38), chin_v=0.97))
    hh6 = (CHU.z - HN6.z) / (D6['chin_v'] - D6['hand_uv'][1]); d6 = hh6 * 16 / 9 * 85 / 36
    shot('d6', G_D6, SHOW1 + 2, HN6, D6['az'], D6['el'], d6, 85, 0.45, focus=HN6, dist1=d6 * 0.97, sx=0.5 - D6['hand_uv'][0], sy=(0.5 - D6['hand_uv'][1]) * 9 / 16, nfall=0)
    print('LOG talk3 d6 dist', round(d6, 2), flush=True)
    # 11-22 作者「後ずさるのBメロのとこ、カメラはりりせの肩越しに彩を見せるほうがいいかも？」（試し）：cfg ots＝肩越しに替えるショット（'d2'＝1 歩目、'd4'＝2 歩目）。
    #   右肩の後ろ上から、前に灯る「彩」を見る。頭は画の外（目を出さない）、肩・髪・右腕は左の影。カメラは下がる体に follow 割ついて下がる（「彩」が遠のく）
    OTS = cfg.get('ots', [])
    if OTS:
        OO = OV.get('ots', {}); SHRf = lambda: MW @ pb['腕.R'].head
        SHR_ = {'T0': at_pose('T0', SHRf), 'P1': at_pose('P1', SHRf), 'UN': at_pose('UN', SHRf)}
        G_RISE = OO.get('rise', 0.12)       # 「彩」が浮く速さ（秒あたり。80.3 から）
        def gl_at(g2): return GLD + Vector((0, 0, G_RISE * max(0.0, gt(g2 - G_D2))))
        def ots_shot(name, ga, gb, pa, pb_):
            gl = gl_at((ga + gb) // 2); p_ = SHR_[pa] + Vector(OO.get('ofs', (-2.0, 5.5, 1.6))); T_ = gl + Vector(OO.get('aim', (0.0, 0.0, -0.1))); v_ = p_ - T_
            mv = (SHR_[pb_] - SHR_[pa]) * OO.get('follow', 0.6)
            d_ = shot(name, ga, gb, T_, math.degrees(math.atan2(v_.y, v_.x)) + 90.0, math.degrees(math.asin(v_.z / v_.length)), v_.length, OO.get('lens', 40), OO.get('f', 1.2),
                      focus=gl, sx=OO.get('sx', -0.12), sy=OO.get('sy', 0.0), tgt1=T_ + mv, nfall=0)
            SHOTS.pop(); i_ = [k_ for k_, s_ in enumerate(SHOTS) if s_['name'] == name][0]; SHOTS[i_] = d_
            print('LOG ots', name, 'cam', tuple(round(x, 2) for x in p_), 'aim', tuple(round(x, 2) for x in T_), 'move', tuple(round(x, 2) for x in mv), flush=True)
        if 'd2' in OTS: ots_shot('d2', G_D2, G_D3, 'T0', 'P1')
        if 'd4' in OTS: ots_shot('d4', G_D4, G_D5, 'P1', 'UN')
if SEQ == 'b2':
    TIP, TIP_D = at_pose('TT', tip_w)
    a_ = math.radians(-90 - 80); CR = Vector((-math.cos(a_), -math.sin(a_), 0)).cross(Vector((0, 0, 1))).normalized()
    GP0 = TIP + CR * 0.47 * GLYPH_SIZE + Vector((0, 0, 0.50 * GLYPH_SIZE)); GPL = GP0 + CR * 0.22 + Vector((0, 0, 0.24 * 1.35)); GLD = GPL + Vector((0, 0, 0.10))     # talk3 と同じ式
    HDS = at_pose('ST', lambda: MW @ pb['頭'].head); CHS = at_pose('ST', chin_w); SHS = at_pose('ST', lambda: MW @ pb['腕.R'].head)
    G_B4 = tg(OV.get('b4_t', 188.8235)) - 1; G_B5 = tg(OV.get('b5_t', 192.9))
    # b3：1 番 talk3 の d4 ots（v17b の T3O：ofs (−2.6, 8.0, 2.0)・55mm・F1.4・sx −0.10・sy 0.02）。狙いは 1 番で「彩」が浮いていた点（d4 の中ほど）。立ち尽くすのでカメラは動かさない
    OO = dict(ofs=(-2.6, 8.0, 2.0), lens=55, f=1.4, sx=-0.10, sy=0.02); OO.update(OV.get('ots', {}))
    glb3 = GLD + Vector((0, 0, 0.12 * ((83.0 + 85.59) / 2 - 80.25)))
    p_ = SHS + Vector(OO['ofs']); T_ = glb3 + Vector(OO.get('aim', (0.0, 0.0, -0.1))); v_ = p_ - T_
    shot('b3', SHOW0, G_B4, T_, math.degrees(math.atan2(v_.y, v_.x)) + 90.0, math.degrees(math.asin(v_.z / v_.length)), v_.length, OO['lens'], OO['f'], focus=glb3, sx=OO['sx'], sy=OO['sy'], nfall=OV.get('b3_nfall', 16))
    # b4：1 番 talk3 の d3（後ろ上から。頭と肩は左下の隅の影、前の宙の句を見下ろす。32mm・F0.04）
    D3 = OV.get('d3', dict(p=(-1.06, 11.5, 9.6), t=(-10.06, -13.5, -12.4), lens=32, sx=0.12, sy=0.15))
    p3 = HDS + Vector(D3['p']); T3 = HDS + Vector(D3['t']); v3 = p3 - T3
    shot('b4', G_B4, G_B5, T3, math.degrees(math.atan2(v3.y, v3.x)) + 90.0, math.degrees(math.asin(v3.z / v3.length)), v3.length, D3['lens'], OV.get('d3_f', 0.04), focus=T3 + (p3 - T3) * 0.25, sx=D3['sx'], sy=D3['sy'], nfall=0)
    # b5：1 番 nod の n1（顎から下の横の寄り、85mm）。カメラは止める（寄らない）
    zz = OV.get('nod_z', (-0.80, -0.40, -0.73))
    shot('b5', G_B5, SHOW1 + 2, CHS + Vector((0, 0.9, zz[0])), -84, -3, 14.5, 85, OV.get('b5_f', 0.32), focus=CHS, sx=0.17, nfall=0)
    print('LOG b2 head', tuple(round(v, 2) for v in HDS), 'chin', tuple(round(v, 2) for v in CHS), 'b3 cam', tuple(round(v, 2) for v in p_), flush=True)

# ================= キーを打つ（体） =================
def key_body():
    for f in range(F_POSE, f_end + 1):
        ps = pose_g(G0 + f - 1)
        for n in track:
            b = pb[n]; b.rotation_quaternion = ps[n][0]; b.keyframe_insert('rotation_quaternion', frame=f)
            b.location = ps[n][1]; b.keyframe_insert('location', frame=f)
key_body()
for t, fc in FACE:
    for kname in set(k for _, d in FACE for k in d):
        if kname in KB: KB[kname].value = fc.get(kname, 0.0); KB[kname].keyframe_insert('value', frame=max(1, clk.f(t)))
if SEQ == 'b2':      # 2B-5「ららららららら」：鼻から下の画なので口元は見える。音符ごとに母音の形（控えめ）
    VOW = {'a': ('あ', 0.36), 'i': ('い', 0.30), 'u': ('う', 0.34), 'e': ('え', 0.32), 'o': ('お', 0.34)}
    T_M0 = OV.get('mouth_t0', 193.05)
    for kn in VOW.values(): KB[kn[0]].value = 0; KB[kn[0]].keyframe_insert('value', frame=clk.f(T_M0))
    for n in NOTES:
        if n['track'] != 'B melo1 後半' or not (T_M0 < n['start'] < cfg['t1']) or n['lyric'] in ('br', '-', 'R'): continue
        kn, amp = VOW.get(n['lyric'][-1], ('あ', 0.3)); amp *= OV.get('mouth', 0.8)
        for k2 in ('あ', 'い', 'う', 'え', 'お'):
            KB[k2].value = amp if k2 == kn else (0.10 if k2 == 'あ' else 0.0); KB[k2].keyframe_insert('value', frame=clk.f(n['start'] + 0.03))
            KB[k2].value = amp * 0.6 if k2 == kn else (0.06 if k2 == 'あ' else 0.0); KB[k2].keyframe_insert('value', frame=clk.f(max(n['start'] + 0.1, n['end'] - 0.04)))
if SEQ in ('uta', 'sabi'):      # 口：音符ごとに母音の形（控えめ。口パクを前に出さない）
    VOW = {'a': ('あ', 0.36), 'i': ('い', 0.30), 'u': ('う', 0.34), 'e': ('え', 0.32), 'o': ('お', 0.34)}
    for kn in ('あ', 'い', 'う', 'え', 'お'): KB[kn].value = 0; KB[kn].keyframe_insert('value', frame=clk.f(99.55))
    for n in NOTES:
        if n['lyric'] in ('br', '-', 'R') or not (99.6 < n['start'] < cfg['t1']) or n['track'] != 'Verse1': continue
        kn, amp = VOW.get(n['lyric'][-1], ('あ', 0.3)); amp *= cfg.get('mouth', 0.85)
        for k2 in ('あ', 'い', 'う', 'え', 'お'):
            KB[k2].value = amp if k2 == kn else (0.10 if k2 == 'あ' else 0.0); KB[k2].keyframe_insert('value', frame=clk.f(n['start'] + 0.03))
            KB[k2].value = amp * 0.6 if k2 == kn else (0.06 if k2 == 'あ' else 0.0); KB[k2].keyframe_insert('value', frame=clk.f(max(n['start'] + 0.1, n['end'] - 0.04)))

if SEQ == 'sabi':
    import m2_retarget as RTG
    # k2：素材を区間ごとに替える（つなぎ目はカットの切り替わり）。体は 98.8〜113.6＝sabi_s23、113.6〜119.08＝sabi2_p2_s3（右腕を伸ばす）、119.08〜＝sabi2_p3_s3（両手を前に寄せてうつむく）。
    #      98.8〜113.6 の右腕（肩〜手首）だけは sabi2_p1_s3（右手を前へ差し出す）から取る。向き（ヨー）はつなぎ目で前の素材に合わせる
    KD = os.path.join(cfg['root'], 'out', 'work', 'm2', 'dl', 'kimodo'); RJ = os.path.join(cfg['root'], 'out', 'work', 'm2', 'soma_ref.json')
    def load_k(tag, yaw=0.0):
        r_ = RTG.Retarget(arm, os.path.join(KD, tag, 'kimodo_motion.bvh'), kind='soma', ref_json=RJ, yaw_deg=yaw); q_, l_ = r_.local_tracks(); return (r_, q_, l_)
    YAW = cfg.get('yaw_k', (-24.0, -22.0))
    SRC = {'A': load_k('sabi_s23'), 'P1': load_k('sabi2_p1_s3'), 'P2': load_k('sabi2_p2_s3', YAW[0]), 'P3': load_k('sabi2_p3_s3', YAW[1])} if not VMDK else None
    T_S1, T_S2 = gt(tg(113.6)), gt(tg(119.1176) - 1)                 # つなぎ目（カットの頭）
    WARPS = {'A': [(98.8, 3.6), (99.71, 4.7), (105.5, 8.2), (113.7, 17.7)],
             'P1': [(98.8, 0.45), (99.71, 0.55), (100.75, 1.15), (113.7, 1.75)],          # 伸ばしきった姿勢を保つ（ごくゆっくり進める）
             'P2': [(113.5, 0.30), (113.82, 0.55), (114.75, 1.15), (117.35, 3.6), (119.2, 4.65)],
             'P3': [(119.0, 0.62), (120.88, 1.5), (122.4, 2.6), (129.6, 6.4)]}
    def warp(k, t):
        W_ = WARPS[k]; t = max(W_[0][0], min(W_[-1][0], t))
        for (a, x), (b, y) in zip(W_, W_[1:]):
            if a <= t <= b: return x + (y - x) * (t - a) / (b - a)
    def samp(k, name, t, loc=False):
        r_, q_, l_ = SRC[k]; x = warp(k, t) * r_.fps; a = min(int(math.floor(x)), r_.T - 1); b = min(a + 1, r_.T - 1); u = x - a
        return l_[name][a].lerp(l_[name][b], u) if loc else q_[name][a].slerp(q_[name][b], u)
    RARM = ('肩.R', '腕.R', '腕捩.R', 'ひじ.R', '手捩.R', '手首.R')
    KVER = cfg.get('kver', 2); ON2 = cfg.get('on2', False)          # kver=1：sabi_k1 の動き（sabi_s23 だけ＋腕は胸・差し出す形へ寄せる）。on2：体だけ 2 コマ打ち
    if KVER == 1: WARPS['A'] = [(98.8, 3.6), (99.71, 4.7), (105.5, 8.2), (113.6, 17.6), (113.82, 18.0), (115.59, 19.6), (117.35, 21.0), (119.1, 22.9), (120.6, 24.0), (122.0, 25.3), (129.6, 31.0)]
    def tq_(g):       # コマ g の体の時刻（秒）。on2 なら 2 コマに 1 回だけ進める
        g = max(SHOW0, g)
        return gt(SHOW0 + ((g - SHOW0) // 2) * 2) if ON2 else gt(g)
    if VMDK:      # 組んだ VMD（30fps、コマ＝曲の秒×30）を、このシーンの 24fps のコマへ写す
        from bl_ext.blender_org.mmd_tools.core.vmd.importer import VMDImporter
        from bl_ext.blender_org.mmd_tools.utils import makePmxBoneMap
        a0 = arm.animation_data.action; arm.animation_data.action = None
        VMDImporter(filepath=cfg['vmd'], scale=0.08, bone_mapper=makePmxBoneMap, frame_margin=0).assign(arm)
        av = arm.animation_data.action; av.use_fake_user = True; arm.animation_data.action = a0
        try: fcv = [fc for layer in av.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
        except AttributeError: fcv = list(av.fcurves)
        VC = {}
        for fc in fcv:
            if fc.data_path.startswith('pose.bones["') and fc.data_path.endswith(('rotation_quaternion', 'location')):
                VC.setdefault((fc.data_path.split('"')[1], fc.data_path.rsplit('.', 1)[1]), [None] * 4)[fc.array_index] = fc
        LOCV = ('全ての親', 'センター', 'グルーブ', '腰', '足ＩＫ.L', '足ＩＫ.R', 'つま先ＩＫ.L', 'つま先ＩＫ.R')
        HOLD = [sp for sp in (cfg.get('shotlist') or []) if sp.get('hold') is not None]       # 第 3 版（作者 11-13「手がミョンミョン」）：ショットごとに 1 つの姿勢で止める。変わるのはカットだけ
        def vq(fl, x): return Quaternion([(c.evaluate(x) if c else (1.0 if i == 0 else 0.0)) for i, c in enumerate(fl)]).normalized()
        def hold_sp(t):
            for sp in HOLD:
                if sp['a'] <= t < sp['b']: return sp
            return HOLD[0] if t < HOLD[0]['a'] else HOLD[-1]
        HEADB = ('首', '頭')
        for f in range(F_POSE, f_end + 1):
            t = tq_(G0 + f - 1); x = t * 30.0; sp = hold_sp(t) if HOLD else None
            if sp: x = sp['hold'] * 30.0
            for (bn, prop), fl in VC.items():
                if bn not in pb or (prop == 'location' and bn not in LOCV): continue
                b = pb[bn]
                if prop == 'rotation_quaternion':
                    q = vq(fl, x)
                    if sp and sp.get('head_from') is not None and bn in HEADB:        # うつむき：首と頭だけ、前のショットの角度から 1 秒で
                        u = max(0.0, min(1.0, (t - sp['a']) / sp.get('head_dur', 1.0))); u = u * u * (3 - 2 * u); q0 = vq(fl, sp['head_from'] * 30.0)
                        if q0.dot(q) < 0: q0 = -q0
                        q = q0.slerp(q, u)
                    if sp and bn == '上半身2': q = q @ Quaternion((1, 0, 0), math.radians(sp.get('breath', 0.5) * math.sin(2 * math.pi * (t - sp['a']) / 4.0)))     # 呼吸
                    if sp and bn == '頭' and sp.get('nod'): q = q @ Quaternion((1, 0, 0), math.radians(sp['nod'] * math.sin(2 * math.pi * (t - sp['a']) / 2.6)))
                    b.rotation_quaternion = q
                else: b.location = Vector([(c.evaluate(x) if c else 0.0) for c in fl[:3]])
                b.keyframe_insert(prop, frame=f)
        print('LOG vmd baked', len(VC), 'channels', 'hold' if HOLD else '', flush=True)
        if HOLD:      # 手が体に対して止まっているかを骨で確かめる（上半身2 の座標での手首・指先の動き、ショットごとの最大 mm）
            body.hide_viewport = True; ref = {}; mx = {}
            PTS = [('手首.R', 'h'), ('手首.L', 'h'), ('人指３.R', 't'), ('人指３.L', 't'), ('小指３.R', 't'), ('小指３.L', 't')]
            for f in range(gf(SHOW0), gf(SHOW1)):
                scn.frame_set(f); t = gt(G0 + f - 1); sp = hold_sp(t); Mi = R.xform('上半身2').inverted()
                v = [Mi @ (pb[n].head if k == 'h' else pb[n].tail) for n, k in PTS]
                if sp['name'] not in ref: ref[sp['name']] = v; mx[sp['name']] = 0.0
                mx[sp['name']] = max(mx[sp['name']], max((a_ - b_).length for a_, b_ in zip(v, ref[sp['name']])))
            body.hide_viewport = False
            print('LOG hand drift mm (in 上半身2, armature m→mm)', {k: round(v * 1000, 3) for k, v in mx.items()}, flush=True)
    for f in (range(F_POSE, f_end + 1) if not VMDK else []):
        t = tq_(G0 + f - 1); kb = 'A' if (KVER == 1 or t < T_S1) else ('P2' if t < T_S2 else 'P3')
        for n in SRC['A'][1]:
            k = 'P1' if (KVER != 1 and kb == 'A' and n in RARM) else kb
            b = pb[n]; b.rotation_quaternion = samp(k, n, t); b.keyframe_insert('rotation_quaternion', frame=f)
        for n in SRC['A'][2]:
            b = pb[n]; b.location = samp(kb, n, t, True); b.keyframe_insert('location', frame=f)
    print('LOG kimodo baked k2', flush=True)
    # ---- 上から足すもの（毎コマ、評価した姿勢の上で）----
    def ramp(t, a, b): return 0.0 if t <= a else (1.0 if t >= b else (lambda u: u * u * (3 - 2 * u))((t - a) / (b - a)))
    def w_ext(t): return 0.0
    def w_up(t): return 0.0 if KVER == 1 else cfg.get('palm_up', 1.0) * ramp(t, 99.9, 100.8) * (1 - ramp(t, 113.2, 113.6))        # 手のひら上（捩りへ配分して回す）
    HIT = cfg.get('hit', False); T_HIT = gt(tg(99.7059) - 1)       # hit：歌えよ！の頭の一拍で画面を変える試し（右手は 0.3 秒で出して決める）
    def w_hit(t): return ramp(t, T_HIT, T_HIT + 0.25) * (1 - 0.6 * ramp(t, T_HIT + 0.4, T_HIT + 1.4))      # 出す瞬間に胸が開き、上体がわずかに起きる（そのあと 4 割に戻る）
    def w_c0(t): return (1 - ramp(t, T_HIT, T_HIT + 0.30)) if HIT else (1 - ramp(t, 99.71, 100.5)) if KVER == 1 else 1 - ramp(t, 99.60, 100.3)                                            # 歌い出すまで、右手も胸に（そこから Kimodo の差し出す動きへ）
    def w_of(t): return (cfg.get('offer_hit', 0.92) * ramp(t, T_HIT, T_HIT + 0.30)) if HIT else (0.92 * ramp(t, 99.71, 100.9) * (1 - ramp(t, 113.3, 114.0))) if KVER == 1 else 0.0     # k2 では使わない：     # 歌えよ〜語れよ：右手を前へ差し出す形へ寄せる（Kimodo の腕は 2 割残す）
    def w_dn(t): return ramp(t, 113.70, 114.25) * (1 - ramp(t, 117.6, 119.0))                # 返して手のひら下（さらさらへ伸ばす出だしと重ねて 0.55 秒）
    def w_L(t): return 1.0                                                                   # 左手は胸に当てたまま（胸の座標に固定）
    def w_R4(t): return ramp(t, 118.9, 120.3) if KVER == 1 else cfg.get('r4', 0.3) * ramp(t, 119.6, 120.9)                           # 右手の当たり位置を胸の方へ少し寄せる（3 割まで）
    EXT = cfg.get('ext', (16.0, 20.0)); SG = cfg.get('flip_sign', 1.0); SPLIT = cfg.get('twist_split', (0.30, 0.55, 0.15))     # 腕捩／手捩／手首
    alog = []; PREV_A = [None]; PREV_U = [None]
    # 手を胸に当てる固定：肩〜手首の回転を「胸（上半身2）に対して決めた形」に置き換える。胸の骨の子として動くので、体が揺れても手は胸から離れない
    # （毎コマ IK を解く形は、途中のコマから解が壊れたのでやめた。形は見せ始めのコマで一度だけ解く）
    LCH = ['肩.L', '腕.L', '腕捩.L', 'ひじ.L', '手捩.L', '手首.L']; RCH = ['肩.R', '腕.R', '腕捩.R', 'ひじ.R', '手捩.R', '手首.R']
    scn.frame_set(gf(SHOW0))
    def solve_pin(chain, s_, spec):
        keep = {n: pb[n].rotation_quaternion.copy() for n in chain}
        for n in chain[1:]: pb[n].rotation_quaternion = Quaternion()
        R.upd(); R.arm_pose(s_, spec)
        pq = {n: pb[n].rotation_quaternion.copy() for n in chain}
        assert not any(v != v for q_ in pq.values() for v in q_), 'pin NaN'
        for n in chain: pb[n].rotation_quaternion = keep[n]
        R.upd(); return pq
    PIN_L = solve_pin(LCH, '.L', S_AL); PIN_R = solve_pin(RCH, '.R', S_AR)
    S_AO = dict(tgt=tuple(OV.get('ao_tgt', (-0.175, -0.335, -0.200))), sp='chest', pole=(-0.55, 0.45, -1.0), psp='chest', f=(0.18, -0.90, 0.22), n=(0.72, 0.0, 0.68))     # 右手を前へ差し出す形（手のひら斜め上。第 3 版で確かめた形）
    PIN_O = solve_pin(RCH, '.R', S_AO)
    body.hide_viewport = True          # 上書きの計算中はメッシュを評価させない（速くする）
    for f in (range(F_POSE, f_end + 1) if not VMDK else []):        # VMD 版は直しを tools/m2_sabi_vmd.py で済ませてある
        t = tq_(G0 + f - 1); scn.frame_set(f)
        if HIT and w_hit(t) > 1e-3:
            Cm = R.delta('上半身2'); R.rot('上半身2', Cm @ X_, -cfg.get('hit_chest', 5.0) * w_hit(t)); R.rot('上半身', R.delta('上半身') @ X_, -0.4 * cfg.get('hit_chest', 5.0) * w_hit(t))
            for n in ('上半身', '上半身2'): pb[n].scale = Vector((1, 1, 1)); pb[n].location = Vector(); pb[n].keyframe_insert('rotation_quaternion', frame=f)
            R.upd()
        # 左手：胸に当てた形に固定（Kimodo の腕と重みで混ぜる）
        for n in LCH: pb[n].rotation_quaternion = pb[n].rotation_quaternion.slerp(PIN_L[n], w_L(t)); pb[n].keyframe_insert('rotation_quaternion', frame=f)
        R.upd()
        for n in RCH: pb[n].rotation_quaternion = pb[n].rotation_quaternion.slerp(PIN_R[n], w_c0(t)).slerp(PIN_O[n], w_of(t))
        R.upd()
        # 右腕：前へ出す量を足す（肩から上げ、ひじを伸ばす）
        we = w_ext(t)
        if we > 1e-3:
            Cm = R.delta('上半身2'); R.rot('腕.R', Cm @ X_, -EXT[0] * we)
            u_ = (pb['ひじ.R'].head - pb['腕.R'].head).normalized(); v_ = (pb['手首.R'].head - pb['ひじ.R'].head).normalized(); h_ = u_.cross(v_)
            if h_.length > 1e-3:
                bend = math.degrees(u_.angle(v_)); R.rot('ひじ.R', h_.normalized(), -min(EXT[1] * we, max(0.0, bend - 12.0)))
        # 手のひらの向き：前腕の軸まわりの差を、腕捩・手捩・手首に分けて回す（手首だけで返さない）
        wu, wd = w_up(t), w_dn(t)
        if wu + wd > 1e-3:
            ax = (pb['手首.R'].head - pb['ひじ.R'].head).normalized(); fh, nh, rh = R.hand_frame('.R')
            def ang_to(d):
                d = Vector(d); d = d - ax * d.dot(ax); n0 = nh - ax * nh.dot(ax)
                if d.length < 1e-4 or n0.length < 1e-4: return 0.0
                d.normalize(); n0.normalize(); return math.degrees(math.atan2(ax.dot(n0.cross(d)), n0.dot(d)))
            a_up = ang_to((0.25, 0, 1))
            if PREV_U[0] is not None: a_up = min((a_up - 360, a_up, a_up + 360), key=lambda v: abs(v - PREV_U[0]))
            PREV_U[0] = a_up; a_dn = a_up + 180.0 * SG
            while a_dn > 200: a_dn -= 360
            while a_dn < -200: a_dn += 360
            if PREV_A[0] is not None: a_dn = min((a_dn - 360, a_dn, a_dn + 360), key=lambda v: abs(v - PREV_A[0]))     # 前のコマと連続に（±180° の折り返しで腕が跳ねないように）
            PREV_A[0] = a_dn
            a = wu * max(-130.0, min(130.0, a_up)) + wd * a_dn
            if f % 12 == 0: alog.append((round(t, 1), round(a_up), round(a)))
            axu = (pb['ひじ.R'].head - pb['腕.R'].head).normalized()
            R.rot('腕捩.R', axu, a * SPLIT[0])
            ax = (pb['手首.R'].head - pb['ひじ.R'].head).normalized()
            R.rot('手捩.R', ax, a * SPLIT[1]); R.rot('手首.R', ax, a * SPLIT[2])
        # 右手を胸へ戻して当てる
        w4 = w_R4(t)
        if w4 > 1e-3:
            for n in RCH: pb[n].rotation_quaternion = pb[n].rotation_quaternion.slerp(PIN_R[n], w4)
        for n in LCH + RCH: pb[n].scale = Vector((1, 1, 1)); pb[n].location = Vector()     # 骨の行列を書き戻すたびに拡縮へ誤差が溜まる（毎コマ IK が壊れた原因）ので、毎コマ戻す
        for n in RCH: pb[n].keyframe_insert('rotation_quaternion', frame=f)
    print('LOG palm (t, 上向きまでの角度, 足した角度)', alog, flush=True)
    body.hide_viewport = False
    # ---- ショット：体の位置と向きは動きで変わるので、その時刻の首の付け根と体の向きから決める ----
    def body_at(g):
        scn.frame_set(gf(g)); B = MW @ pb['首'].head; fw = (R.delta('上半身') @ Vector((0, -1, 0))); fw.z = 0; fw.normalize()
        return B.copy(), fw
    PARTS = {'wn': (-1.9, 0.6, 17.4), 'chest': (-2.6, 0.9, 13.5), 'bust': (0.0, 0.0, 22.5), 'low': (-0.9, 0.5, 12.5)}       # 部位：(首の付け根からの高さ, 前へ, 既定の距離)
    H2LOCK = [False]
    SXL_ALL = cfg.get('sx_left_all')
    TASTE = cfg.get('taste')           # 'b'＝Bメロの画づくりに寄せる（暗い背景、逆光と縁の光、浅い被写界深度、字を大きく近く）
    def bshot(name, ga, gb, part, az, el=0, dist=None, sx=-0.19, dz=0.0, push=0.94, nfall=60, flow=False, fstop=2.8, lens=50):
        if H2LOCK[0] or ga >= SHOW1 + 2 or gb <= SHOW0: return None           # 区間だけ描くとき、範囲の外のショットは作らない
        ga = max(ga, SHOW0)
        gb = min(gb, SHOW1 + 2)
        dzp, fwd_k, d0 = PARTS[part]; d0 = dist or d0
        if TASTE == 'b':       # Bメロと同じ 85mm・浅い被写界深度（同じ画角になるよう距離を 1.7 倍）。奥の字はぼける
            lens = 85; fstop = cfg.get('fstop_b', 0.18); d0 = d0 * 1.7 * (cfg.get('wn_k', 0.92) if part == 'wn' else 1.0); sx = sx + cfg.get('sx_b', -0.09)      # 距離が長いぶん絞りをさらに開けないと奥の字がぼけない
        B0, f0_ = body_at(ga); B1, f1_ = body_at(gb - 1)
        t0_ = Vector((B0.x, B0.y, B0.z + dzp + dz)) + f0_ * fwd_k; t1_ = Vector((B1.x, B1.y, B1.z + dzp + dz)) + f1_ * fwd_k
        azw = az + math.degrees(math.atan2(f0_.y, f0_.x)) + 90.0
        if SXL_ALL is not None and -100 < az < 0: sx = cfg['sx_left_late'] if (cfg.get('sx_left_late') is not None and ga >= tg(120.8)) else SXL_ALL           # 体を画面の左に（開いた向き＝画面の右に空き。作者 11-12）。右手を横へ開く区間は寄せすぎない
        sh = shot(name, ga, gb, t0_, azw, el, d0, lens, fstop, focus=B0, dist1=d0 * push, sx=sx + cfg.get('sx_add', -0.08), nfall=nfall, tgt1=t1_)      # りりせをさらに右へ（サビの歌詞は行が長く、左の窓が広い）
        sh['flow'] = f0_.copy() if flow else None
        return sh
    c_ = lambda t: tg(t) - 1                # 歌の頭の 1 コマ前で切る
    CUTS_K = [SHOW0, c_(100.2941), c_(103.2353), tg(105.5), c_(106.7647), c_(107.9412), c_(110.0), c_(111.1765), tg(113.6), c_(115.5882), c_(117.3529), c_(119.1176), c_(120.8824), c_(122.6471), c_(125.0), SHOW1 + 2]
    G_H = tg(99.7059) - 1
    if HIT == 2:   # 第 2 版（作者 11-12）：体は画面の左、開いた向き（画面右）に空き。歌えよ！は顔を映して口パク。らららららら は顔と腰から鼻を歌の頭で切り替える
        SXL = cfg.get('sx_left', 0.37)
        bshot('k1', CUTS_K[0], G_H, 'chest', -26, 0, nfall=40, push=1.0, sx=SXL)
        bshot('k2a', G_H, G_H + 8, 'bust', -30, 2, dist=22.5 * 1.10, push=1 / 1.10, nfall=0, sx=SXL, dz=0.3)
        bshot('k2', G_H + 8, c_(101.1765), 'bust', -30, 2, push=0.985, nfall=0, sx=SXL, dz=0.3)
        bshot('k3', c_(101.1765), c_(102.3529), 'wn', -34, nfall=50, sx=SXL)
        bshot('k4', c_(102.3529), c_(103.2353), 'bust', -18, 2, dist=20.5, nfall=50, sx=SXL, dz=0.3)
        bshot('k5', c_(103.2353), c_(104.1176), 'wn', -46, nfall=50, sx=SXL)
        bshot('k6', c_(104.1176), SHOW1 + 2, 'bust', -26, 2, push=0.95, nfall=50, sx=SXL, dz=0.3)
        H2LOCK[0] = True
    elif HIT:      # 溜めは胸元の寄り → 歌の頭の 1 コマ前で腰から鼻へ切り、0.3 秒だけ寄って止める
        bshot('k1', CUTS_K[0], G_H, 'chest', -26, 0, nfall=40, push=1.0)
        bshot('k2a', G_H, G_H + 8, 'wn', -32, dist=17.4 * 1.10, push=1 / 1.10, nfall=0)
        bshot('k2', G_H + 8, CUTS_K[2], 'wn', -32, push=0.985, nfall=0)
    elif VMDK and (cfg.get('shotlist') or cfg.get('cand')):
        # 第 2 版（作者 11-12「ショットの写真が良くなければ良くない」）：1 拍 1 ショット、ショットの中はほぼ止め（ゆっくり寄る・流れる程度）。
        # 仕様 sp：name, a, b（曲の秒。cand では見せる区間全体）, az（体の正面から。−＝本人の右）, el, lens（mm）, d50（50mm 換算の距離。実距離＝d50×lens/50）,
        #          dz（首の付け根から狙う高さ）, fwd（体の前へずらす）, sx, sy（レンズシフト。＋sx で体が左）, push（終わりの距離の比）, fdz（ピントの高さ）, nfall, flow, iro, n_iro
        def cshot(sp, ga, gb):
            L = sp.get('lens', 85); d0 = sp.get('d50', 17.4) * L / 50.0
            B0, f0_ = body_at(ga); B1, f1_ = body_at(max(ga, gb - 1))
            off = lambda B, f_: Vector((B.x, B.y, B.z + sp.get('dz', -1.9))) + f_ * sp.get('fwd', 0.6)
            t0_ = off(B0, f0_); t1_ = off(B1, f1_) if sp.get('follow', True) else t0_
            azw = sp['az'] + math.degrees(math.atan2(f0_.y, f0_.x)) + 90.0
            sh = shot(sp['name'], ga, gb, t0_, azw, sp.get('el', 0), d0, L, sp.get('fstop', cfg.get('fstop_b', 0.18)), focus=B0 + Vector((0, 0, sp.get('fdz', 0.9))),
                      dist1=d0 * sp.get('push', 0.97), sx=sp.get('sx', 0.18), sy=sp.get('sy', 0.0), nfall=sp.get('nfall', 50), tgt1=t1_, roll=sp.get('roll', 0.0))
            sh['flow'] = f0_.copy() if sp.get('flow') else None; sh['iro'] = sp.get('iro', False); sh['spec'] = sp
            return sh
        if cfg.get('cand'):
            for sp in cfg['cand']: cshot(sp, SHOW0, SHOW1 + 2)
        else:
            for sp in cfg['shotlist']:
                ga = max(SHOW0, tg(sp['a'])); gb = min(SHOW1 + 2, tg(sp['b']))
                if gb > ga: cshot(sp, ga, gb)
        H2LOCK[0] = True
    elif VMDK:     # VMD 版：溜めは胸元（目は入れない）→ 歌えよ！の頭で顔（口パク）＝目を初めて見せる → 101.18 から腰から鼻。106.6 は右腕のつなぎ目なのでそこで切る
        CUTS_K[2] = c_(101.1765); CUTS_K[4] = tg(106.6)
        bshot('k1', CUTS_K[0], G_H, 'chest', -26, 0, nfall=40, push=1.0)
        bshot('k2a', G_H, G_H + 8, 'bust', -30, 2, dist=22.5 * 1.10, push=1 / 1.10, nfall=0, dz=0.3)
        bshot('k2', G_H + 8, CUTS_K[2], 'bust', -30, 2, push=0.985, nfall=40, dz=0.3)
    else:
        bshot('k1', CUTS_K[0], CUTS_K[1], 'chest', -26, 0, nfall=40, push=1.0)                    # 胸元（目は入れない）。手がほどける
        bshot('k2', CUTS_K[1], CUTS_K[2], 'wn', -32)                                              # 腰から鼻：歌えよ！
    bshot('k3', CUTS_K[2], CUTS_K[3], 'wn', -12, dist=15.0)                                   # 少し正面へ回って寄る：時を
    bshot('k4', CUTS_K[3], CUTS_K[4], 'wn', -30, dist=18.5)
    bshot('k5', CUTS_K[4], CUTS_K[5], 'bust', -22, 3, push=0.98, nfall=70)                    # 顔を一瞬：語れよ！
    bshot('k6', CUTS_K[5], CUTS_K[6], 'wn', -18)
    bshot('k7', CUTS_K[6], CUTS_K[7], 'bust', -142, 6, dist=20.0, sx=-0.10, nfall=90)         # 斜め後ろ（顔は見えない）：記憶を
    bshot('k8', CUTS_K[7], CUTS_K[8], 'wn', -48)
    bshot('k9', CUTS_K[8], CUTS_K[9], 'wn', -74, dist=19.5, sx=-0.24 if TASTE != 'b' else -0.02, flow=True, nfall=90)    # さらさら：横から。伸ばした手は画面の端
    bshot('k10', CUTS_K[9], CUTS_K[10], 'bust', -150, 4, dist=19.0, sx=-0.12, flow=True, nfall=110)   # 斜め後ろ：腕の先を字が流れ去る
    bshot('k11', CUTS_K[10], CUTS_K[11], 'wn', -66, dist=19.0, sx=-0.24 if TASTE != 'b' else -0.04, flow=True, nfall=90)                      # 止めて、引く
    bshot('k12', CUTS_K[11], CUTS_K[12], 'wn', -26)                                           # 両手を胸に
    bshot('k13', CUTS_K[12], CUTS_K[13], 'wn', -30, dz=0.5, nfall=40)                         # 彩りが：うつむきはじめ
    bshot('k14', CUTS_K[13], CUTS_K[14], 'bust', -82, 2, dist=21.0, sx=-0.25 if TASTE != 'b' else -0.08, nfall=30)       # 横：うつむいた姿に彩りの明かり
    bshot('k15', CUTS_K[14], CUTS_K[15], 'wn', -14, dz=0.9, dist=20.5, push=1.08, nfall=30)   # 正面寄り：包まれていく（ゆっくり引く）
    scn.frame_set(1)

scn.frame_set(F_POSE)
if PHYS:
    for o in bpy.data.objects:       # スカートは骨追従（物理だと黒い穴が出る）。胸のリボンは物理のまま（骨追従だと棒状に突き出る）
        if getattr(o, 'mmd_type', '') == 'RIGID_BODY' and any(k in o.mmd_rigid.name_j for k in cfg.get('rb_bone', ['skirt'])): o.mmd_rigid.type = '0'
    PH.settle(root, arm, f_pose=F_POSE, f_end=F_POSE + 30); bpy.context.view_layer.update()
    for ob in bpy.data.objects:
        if ob.rigid_body is not None and getattr(ob, 'mmd_type', '') == 'RIGID_BODY' and ob.mmd_rigid.type != '0':      # 髪・リボンの揺れを抑える（減衰を上げる）
            ob.rigid_body.linear_damping = max(ob.rigid_body.linear_damping, cfg.get('ld', 0.86)); ob.rigid_body.angular_damping = max(ob.rigid_body.angular_damping, cfg.get('ad', 0.93))
    # 11-16 fix3 2 周目：胸のリボンの垂れが棒のように伸びる（bm04 84.3）→ リボンの剛体だけ減衰・重さ・関節の曲がりを cfg rib で変えられるように（既定は変えない）
    RIBK = tuple(cfg.get('rib_keys', ('Left_rib', 'Right_rib')))      # 11-21：胸のリボンの垂れだけ（帽子のリボン H_rib・髪には効かせない）
    RIB_RB = [ob for ob in bpy.data.objects if ob.rigid_body is not None and getattr(ob, 'mmd_type', '') == 'RIGID_BODY' and ob.mmd_rigid.type != '0'
              and any(k.lower() in (ob.mmd_rigid.name_j + ' ' + ob.name).lower() for k in RIBK)]
    RIB_J = [ob for ob in bpy.data.objects if ob.rigid_body_constraint is not None and any(k.lower() in ob.name.lower() for k in RIBK)]      # 関節は名前で（前は相手側の剛体の関節まで拾って 62 本になっていた）
    if cfg.get('rib_log'):
        print('LOG rib rigid', [(ob.mmd_rigid.name_j, round(ob.rigid_body.mass, 3), round(ob.rigid_body.linear_damping, 2), round(ob.rigid_body.angular_damping, 2)) for ob in RIB_RB], flush=True)
        for j in RIB_J[:12]:
            c = j.rigid_body_constraint
            print('LOG rib joint', j.name, c.type, [round(math.degrees(getattr(c, 'limit_ang_%s_%s' % (a, s))), 1) for a in 'xyz' for s in ('lower', 'upper')],
                  [round(getattr(c, 'spring_stiffness_ang_%s' % a, 0), 2) for a in 'xyz'] if c.type == 'GENERIC_SPRING' else '', flush=True)
    # 11-21：鎖ごとの物理の上書き cfg rb_over＝[{keys:[名前の一部], ld, ad, ang_k, nocollide:bool, kin_tips:n}]（うなずきで前髪 F_hair_04b が顎・首・胸と干渉して弾ける対策。nod だけに渡す）
    for ov_ in cfg.get('rb_over', []):
        K_ = tuple(ov_['keys'])
        R_ = [ob for ob in bpy.data.objects if ob.rigid_body is not None and getattr(ob, 'mmd_type', '') == 'RIGID_BODY' and any(k in ob.mmd_rigid.name_j or k in ob.name for k in K_)]
        J_ = [ob for ob in bpy.data.objects if ob.rigid_body_constraint is not None and any(k in ob.name for k in K_)]
        for ob in R_:
            if 'ld' in ov_: ob.rigid_body.linear_damping = ov_['ld']
            if 'ad' in ov_: ob.rigid_body.angular_damping = ov_['ad']
            if ov_.get('nocollide'): ob.rigid_body.collision_collections = [i == 19 for i in range(20)]      # 使っていない層だけ＝何とも当たらない
        for j in J_:
            c = j.rigid_body_constraint
            for a in 'xyz':
                for s_ in ('lower', 'upper'):
                    nm_ = 'limit_ang_%s_%s' % (a, s_); setattr(c, nm_, getattr(c, nm_) * ov_.get('ang_k', 1.0))
        print('LOG rb_over', ov_, [(ob.mmd_rigid.name_j, ob.mmd_rigid.type) for ob in R_], [j.name for j in J_], flush=True)
    RB_ = cfg.get('rib')
    if RB_:
        for ob in RIB_RB:
            ob.rigid_body.linear_damping = RB_.get('ld', ob.rigid_body.linear_damping); ob.rigid_body.angular_damping = RB_.get('ad', ob.rigid_body.angular_damping)
            ob.rigid_body.mass = ob.rigid_body.mass * RB_.get('mass_k', 1.0)
        for j in RIB_J:
            c = j.rigid_body_constraint
            for a in 'xyz':
                for s_ in ('lower', 'upper'):
                    nm_ = 'limit_ang_%s_%s' % (a, s_); setattr(c, nm_, getattr(c, nm_) * RB_.get('ang_k', 1.0))
                if c.type == 'GENERIC_SPRING': setattr(c, 'spring_stiffness_ang_%s' % a, getattr(c, 'spring_stiffness_ang_%s' % a) * RB_.get('stiff_k', 1.0))
        print('LOG rib override', RB_, [o.mmd_rigid.name_j for o in RIB_RB], [j.name for j in RIB_J], flush=True)
    if cfg.get('wind', 28): IDLE.wind(scn, clk, cfg['t0'], cfg['t1'], strength=cfg.get('wind', 28))
    if PH_SMOOTH[0]:
        # 物理をなめらかな体で最後まで流し、物理の骨（mmd_tools_rigid_track）の親に対する向きを毎コマ取る → 体をコマ打ちに戻し、物理の骨はその向きのキーで動かす（剛体は止める）
        PHB = [b_ for b_ in pb if 'mmd_tools_rigid_track' in b_.constraints and not b_.constraints['mmd_tools_rigid_track'].mute]
        PHB.sort(key=lambda b_: len(b_.parent_recursive))
        cap = {}
        f_ph = gf(SHOW1) + 3
        for fr in range(1, f_ph + 1):
            scn.frame_set(fr)
            if fr >= F_POSE:
                if cfg.get('phys_filter'): import phys_filter as PF; cap[fr] = PF.capture_rel(arm, PHB)      # フィルタは鎖の外の祖先に対する変換で（後で親に対する変換へ戻す）
                else: cap[fr] = {b_.name: arm.convert_space(pose_bone=b_, matrix=b_.matrix, from_space='POSE', to_space='LOCAL') for b_ in PHB}
        PFO = None
        if cfg.get('phys_probe') and cfg.get('phys_filter'):      # 11-27 T06：物理の骨の鎖の座標の向き（フィルタ前）を書き出す（既定は切）
            PROBE_RAW = {fr: {k_: [round(x_, 6) for x_ in m_.to_quaternion()] for k_, m_ in d_.items()} for fr, d_ in cap.items()}
        if cfg.get('phys_filter'):      # 11-21 物理の仕上げフィルタ（tools/phys_filter.py：跳びを消す → σ1 コマで均す → 1 コマの上限）。既定は切
            import phys_filter as PF; PFO = PF.opts(cfg['phys_filter'])
            cap, rep_ = PF.apply(cap, PFO); cap = {fr: PF.rel_to_basis(arm, d_, PHB) for fr, d_ in cap.items()}; print('LOG phys_filter', {k: v for k, v in PFO.items()}, 'fixed(spike, limit)', rep_, flush=True)
        for b_ in PHB: b_.constraints['mmd_tools_rigid_track'].mute = True
        scn.rigidbody_world.enabled = False
        PH_SMOOTH[0] = False; key_body()
        for fr, d_ in cap.items():
            for b_ in PHB:
                l_, q_, _ = d_[b_.name].decompose(); b_.rotation_mode = 'QUATERNION'
                b_.rotation_quaternion = q_; b_.location = l_; b_.keyframe_insert('rotation_quaternion', frame=fr); b_.keyframe_insert('location', frame=fr)
        print('LOG phys_smooth baked', len(PHB), 'bones', len(cap), 'frames', flush=True)
        if cfg.get('phys_probe'):
            PROBE_PHB = [b_.name for b_ in PHB]; PROBE_PAR = {b_.name: (b_.parent.name if b_.parent else None) for b_ in PHB}
    if SEQ == 'sabi' and cfg.get('hit'):       # 歌えよ！の頭で一度だけ突風（奥から手前へ）。1 秒ほどで収まる
        sk = [s_ for s_ in SHOTS if s_['name'] == 'k2a'][0]; pk, tk = cam_pos(sk, 0.0); gd_ = (pk - tk); gd_.z = 0; gd_.normalize(); gd_ = (gd_ + Vector((0, 0, 0.25))).normalized()
        bpy.ops.object.effector_add(type='WIND', location=tuple(tk - gd_ * 30)); gw = bpy.context.object; gw.name = 'gust'
        gw.rotation_euler = gd_.to_track_quat('Z', 'Y').to_euler(); gw.field.flow = 0.0; gw.field.shape = 'PLANE'
        GS = cfg.get('gust', 1400.0)
        for g_, v_ in ((G_H - 2, 0.0), (G_H + 1, GS), (G_H + 6, GS * 0.55), (G_H + 14, GS * 0.15), (G_H + 26, 0.0)):
            gw.field.strength = v_; gw.field.keyframe_insert('strength', frame=gf(g_))

# ================= カメラのキー =================
cam = C.camera((0, -30, 15), (90, 0, 0), lens=50); cam.data.dof.use_dof = True
for sh in SHOTS:
    for g, u in ((sh['ga'], 0.0), (sh['gb'] - 1, 1.0)):
        p, t = cam_pos(sh, u); fr = gf(g)
        cam.location = p; q = (t - p).to_track_quat('-Z', 'Y')
        if sh['roll']: q = q @ Quaternion((0, 0, 1), math.radians(sh['roll']))
        cam.rotation_euler = q.to_euler(); cam.keyframe_insert('location', frame=fr); cam.keyframe_insert('rotation_euler', frame=fr)
        cd = cam.data; cd.lens = sh['lens']; cd.shift_x = sh['sx']; cd.shift_y = sh['sy']; cd.dof.aperture_fstop = sh['fstop']; cd.dof.focus_distance = (sh['focus'] - p).length
        for path in ('lens', 'shift_x', 'shift_y'): cd.keyframe_insert(path, frame=fr)
        cd.dof.keyframe_insert('aperture_fstop', frame=fr); cd.dof.keyframe_insert('focus_distance', frame=fr)
    p0, t0_ = cam_pos(sh, 0.0); sh['p'] = p0; sh['fwd'] = (t0_ - p0).normalized(); sh['right'] = sh['fwd'].cross(Vector((0, 0, 1))).normalized()
def lin(idb, interp='LINEAR'):
    for fc in C.fcurves(idb):
        for kp in fc.keyframe_points: kp.interpolation = interp
lin(cam); lin(cam.data)

# ================= 字 =================
def glyph(ch, size, loc, color, emit, reveal=1.0, name='g', face=None):
    m = T.text_material(name, color, emit); m.node_tree.nodes['reveal'].outputs[0].default_value = reveal
    o = C.text_mesh(ch, font, size=size, loc=tuple(loc), extrude=0.0); o.data.materials.append(m)
    o.rotation_euler = (Vector(face) - Vector(loc)).normalized().to_track_quat('Z', 'Y').to_euler()
    return o, m
def show_only(o, ga, gb):
    for fr, hid in ((1, True), (gf(ga), False), (gf(gb), True)):
        o.hide_render = hid; o.keyframe_insert('hide_render', frame=max(1, fr))
CHARS = 'あのはでもにとがてなをたるかまこえいよねさ時言知思声日今胸'
rng = random.Random(cfg.get('seed', 4))
fm_col = (0.82, 0.84, 0.88, 1)
def LY_KANJI(ch): return any('\u4e00' <= c <= '\u9fff' for c in ch)
for sh in SHOTS:     # 降る白い字（雪のように、1 字ずつ）。ショットごとに、そのカメラの視野の中に置く
    L = gt(sh['gb'] - sh['ga']) + 0.5
    for i in range(sh['nfall']):
        d = rng.uniform(sh['dist'] * 1.2, sh['dist'] * 1.2 + 34) if sh['lens'] < 70 else rng.uniform(sh['dist'] * 1.6, sh['dist'] * 1.6 + 36)
        TB = SEQ == 'sabi' and cfg.get('taste') == 'b'
        if TB: d = rng.uniform(sh['dist'] * 1.18, sh['dist'] * 1.18 + 16)          # 被写体の少し奥（ぼけるが字と分かる距離）に、大きめの字
        c0 = sh['p'] + sh['fwd'] * d
        off = sh['right'] * rng.uniform(-0.62, 0.62) * d * (36 / sh['lens']) * 0.9 + Vector((0, 0, rng.uniform(-0.45, 0.6) * d * (36 / sh['lens']) * 0.6))
        o, _ = glyph(rng.choice(CHARS), rng.uniform(0.3, 0.55) * (1.9 if TB else 1.0), c0 + off, fm_col, 0.95 if TB else 0.5, name='fall', face=sh['p'])
        sp = rng.uniform(0.5, 0.9) * (d / 20) * (0.6 if sh['lens'] >= 70 else 1.0); x0 = o.location.copy()
        if SEQ == 'sabi' and cfg.get('hit'): sp = sp * 0.12 if sh['gb'] <= tg(99.7059) else -sp * 0.55          # 溜め：字はほぼ止まる／歌い出したあと：ゆっくり昇り続ける
        o.location = x0 + Vector((0, 0, sp * L * 0.5)); o.keyframe_insert('location', frame=gf(sh['ga']))
        o.location = x0 - Vector((0, 0, sp * L * 0.5)) + sh['right'] * rng.uniform(-0.3, 0.3) * sp * L * 0.3
        if sh.get('flow') is not None:       # さらさら：字が彼女の前へ流れ去る（降りながら横へ）
            o.location = o.location + sh['flow'] * (L * rng.uniform(1.6, 2.6)); o.keyframe_insert('location', frame=gf(sh['gb']))
            o.location = x0 + Vector((0, 0, sp * L * 0.5)) - sh['flow'] * (L * rng.uniform(0.6, 1.2)); o.keyframe_insert('location', frame=gf(sh['ga']))
        else: o.keyframe_insert('location', frame=gf(sh['gb']))
        lin(o)
        o['shot'] = sh['name']
        if len(SHOTS) > 1 and not cfg.get('cand'): show_only(o, sh['ga'], sh['gb'])

if SEQ == 'sabi' and cfg.get('hit'):
    def scr(sh, u, v, d):
        """画面の上の位置 (u, v)（0〜1、v は下が 0）と奥行き d の点（世界）"""
        wd = d * 36 / sh['lens']; hh = wd * 9 / 16; upv = sh['right'].cross(sh['fwd']).normalized()
        return sh['p'] + sh['fwd'] * d + sh['right'] * ((u - 0.5 + sh['sx']) * wd) + upv * ((v - 0.5) * hh)
    GH = tg(99.7059) - 1; HS = [s_ for s_ in SHOTS if s_['name'] in ('k2a', 'k2')]; H2 = cfg.get('hit') == 2
    def mu(u): return 1.0 - u if H2 else u          # 第 2 版は左右を入れ替える（体が左、字は右）
    # 一斉に吹き上がる灰白の字（1 字ずつ。体や手からは出さない：体は画面の右、字は左と上下の端。奥と手前の両方）
    for sh in HS:
        rb = random.Random(77)          # 2 つのショットで同じ字・同じ動きにする（寄りの前後でつながるように）
        for i in range(cfg.get('n_burst', 64)):
            fore = rb.random() < 0.3
            d = sh['dist'] * (rb.uniform(0.35, 0.7) if fore else rb.uniform(1.1, 1.9))
            if fore: u0 = rb.uniform(-0.05, 0.55); v0 = rb.uniform(-0.15, 0.10)             # 手前の字は画面の下端から（大きな歌詞の前を横切らせない）
            else:
                u0 = rb.uniform(0.0, 0.62); v0 = rb.uniform(0.0, 0.75)
                if 0.04 < u0 < 0.58 and 0.50 < v0 < 0.84: v0 = rb.uniform(0.0, 0.45)          # 出はじめは大きな歌詞の場所を避ける
            ang = math.atan2(v0 - 0.30 + rb.uniform(0.25, 0.6), u0 - 0.62 + rb.uniform(-0.1, 0.1)); k1_ = rb.uniform(0.35, 0.8); k2_ = rb.uniform(0.25, 0.5)
            u1 = u0 + math.cos(ang) * k1_ * 0.6; v1 = v0 + abs(math.sin(ang)) * k1_ + 0.12; u2 = u1 + math.cos(ang) * 0.05; v2 = v1 + k2_
            if fore: v1 = min(v1, rb.uniform(0.22, 0.40)); v2 = v1 + 0.04
            elif H2 and mu(u1) > 0.50: v1 = min(v1, rb.uniform(0.40, 0.56)); v2 = v1 + 0.03          # 大きな歌詞の下で止める
            ch = rb.choice(CHARS); sz = rb.uniform(0.35, 0.7) * (1.0 if fore else 1.6)
            o, m = glyph(ch, sz, scr(sh, mu(u0), v0, d), fm_col, 0.9, reveal=0.0, name='burst', face=sh['p'])
            rv = m.node_tree.nodes['reveal'].outputs[0]; em_b = m.node_tree.nodes['emit'].outputs[0]; dl = rb.randint(0, 3)
            for g_, v_ in (((GH + dl - 1, 0.0), (GH + dl + 1, 1.0), (GH + dl + 14, 1.0), (GH + dl + 26, 0.0)) if fore else ((GH + dl - 1, 0.0), (GH + dl + 1, 1.0))): rv.default_value = v_; rv.keyframe_insert('default_value', frame=gf(g_))
            for g_, v_ in ((GH + dl, 1.6), (GH + dl + 14, 0.9)): em_b.default_value = v_; em_b.keyframe_insert('default_value', frame=gf(g_))
            r0 = o.rotation_euler.copy()
            for g_, (uu, vv), rz, itp in ((GH + dl, (u0, v0), 0.0, 'EXPO'), (GH + dl + 16, (u1, v1), rb.uniform(-0.6, 0.6), 'LINEAR'), (tg(103.3), (u2, v2), rb.uniform(-0.9, 0.9), 'LINEAR')):
                o.location = scr(sh, mu(uu), vv, d); o.rotation_euler = r0; o.rotation_euler.rotate_axis('Z', rz)
                o.keyframe_insert('location', frame=gf(g_)); o.keyframe_insert('rotation_euler', frame=gf(g_))
            for fc in C.fcurves(o):
                for kp in fc.keyframe_points:
                    if int(round(kp.co[0])) == gf(GH + dl): kp.interpolation = 'EXPO'; kp.easing = 'EASE_OUT'
                    else: kp.interpolation = 'LINEAR'
            show_only(o, sh['ga'], sh['gb'])
    # 歌詞：「歌えよ！」を大きく暖色で、1 字ずつ歌の頭で打つ。「らららららら」は歌に合わせて灯る（歌詞の層の S1-1 は出さない）
    LNS = {l['id']: l for l in json.load(open(os.path.join(cfg['root'], 'build', 'lines.json'), encoding='utf-8'))}; UN = [u for u in LNS['S1-1']['units'] if u.get('start')]
    BIG = UN[:3]; ROW2 = UN[3:]; WARM_L = (1.0, 0.55, 0.22, 1); PALE = (0.80, 0.78, 0.74, 1)
    upv_ = lambda sh: sh['right'].cross(sh['fwd']).normalized()
    for sh in [s_ for s_ in SHOTS if s_['name'] in ('k2a', 'k2', 'k3', 'k4', 'k5', 'k6')]:
        d = (sh['focus'] - sh['p']).dot(sh['fwd']); hh = d * 36 / sh['lens'] * 9 / 16          # ピントの合う奥行きに置く
        if sh['name'] in ('k2a', 'k2'):
            ux = 0.56 if H2 else 0.07; KS_ = (0.21, 0.165) if H2 else (0.24, 0.19); WS_ = (0.118, 0.093, 0.186) if H2 else (0.140, 0.110, 0.220); vy = 0.72 if H2 else 0.66
            for k_, u in enumerate(BIG):
                tx = u['text']; wch = WS_[k_]; g0 = tg(u['start']); sz_ = hh * (KS_[0] if k_ == 0 else KS_[1]); c0_ = scr(sh, ux + wch / 2, vy + (0.0, -0.02, 0.01)[k_], d); ux += wch
                # 太く見せる：同じ字を少しずつずらして重ねる（可変フォントの太さは Blender から選べないため）
                offs = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, -0.7)] if cfg.get('bold', H2) else [(0, 0)]
                for ox, oy in offs:
                    o, m = glyph(tx, sz_, c0_ + sh['right'] * (ox * sz_ * 0.022) + upv_(sh) * (oy * sz_ * 0.022), WARM_L, 1.5, reveal=0.0, name='big', face=sh['p'])
                    rv = m.node_tree.nodes['reveal'].outputs[0]; emn = m.node_tree.nodes['emit'].outputs[0]; cn = m.node_tree.nodes['col'].outputs[0]
                    for g_, v_ in ((g0 - 1, 0.0), (g0, 1.0), (tg(101.0), 1.0), (tg(101.5), 0.0)): rv.default_value = v_; rv.keyframe_insert('default_value', frame=gf(g_))
                    for g_, v_ in ((g0, 3.2), (g0 + 4, 2.3), (tg(u['end']), 2.1), (tg(u['end']) + 10, 1.5)): emn.default_value = v_; emn.keyframe_insert('default_value', frame=gf(g_))
                    for g_, v_ in ((g0, WARM_L), (tg(u['end']), WARM_L), (tg(u['end']) + 10, (1.0, 0.70, 0.42, 1))): cn.default_value = v_; cn.keyframe_insert('default_value', frame=gf(g_))
                    for g_, sc in ((g0, 1.28), (g0 + 3, 1.0)): o.scale = (sc,) * 3; o.keyframe_insert('scale', frame=gf(g_))       # 打つように出る
                    show_only(o, sh['ga'], sh['gb'])
        if sh['name'] in ('k2', 'k3', 'k4', 'k5', 'k6'):
            for k_, u in enumerate(ROW2):
                g0 = tg(u['start']); pu = (0.615 + 0.060 * k_, 0.13) if H2 else (0.085 + 0.072 * k_, 0.36)
                o, m = glyph(u['text'], hh * (0.13 if LY_KANJI(u['text']) else 0.10), scr(sh, pu[0], pu[1] + (0.012 if k_ % 2 else -0.008), d), PALE, 0.62, reveal=0.0, name='row2', face=sh['p'])
                rv = m.node_tree.nodes['reveal'].outputs[0]; emn = m.node_tree.nodes['emit'].outputs[0]; cn = m.node_tree.nodes['col'].outputs[0]
                ta_ = tg(101.0) + k_ * 2
                for g_, v_ in ((ta_ - 1, 0.0), (ta_ + 3, 1.0)): rv.default_value = v_; rv.keyframe_insert('default_value', frame=gf(g_))
                for g_, c_v, e_v in ((ta_, PALE, 0.8), (g0 - 1, PALE, 0.8), (g0 + 1, WARM_L, 2.2), (tg(u['end']), WARM_L, 2.0), (tg(u['end']) + 12, (0.70, 0.66, 0.62, 1), 0.7)):
                    cn.default_value = c_v; cn.keyframe_insert('default_value', frame=gf(g_)); emn.default_value = e_v; emn.keyframe_insert('default_value', frame=gf(g_))
                show_only(o, sh['ga'], sh['gb'])

RISE_COLS = [(1.0, 0.62, 0.30, 1), (1.0, 0.78, 0.40, 1), (1.0, 0.62, 0.66, 1), (0.78, 0.66, 1.0, 1), (0.55, 0.85, 1.0, 1)]
AMBER_OF = [(1.0, 0.60, 0.24, 1), (1.0, 0.84, 0.52, 1), (1.0, 0.42, 0.20, 1), (1.0, 0.60, 0.24, 1), (1.0, 0.84, 0.52, 1)]     # 柱の版：琥珀を主に朱・淡い金（plan_v7 §1）
RISE_OBJS = []
if SEQ in ('nod', 'clasp'):     # まわりの字から彩りが 1 字ずつ立ち上る（bs_prose の k5 と同じ式。体からは出さない）
    fl = C.plain_floor(0.0, (0.026, 0.030, 0.044, 1), size=4000)
    flm = T.text_material('floorch', (0.62, 0.64, 0.70, 1), 0.35); flm.node_tree.nodes['reveal'].outputs[0].default_value = 1
    spots = []
    for i in range(160):
        r = rng.uniform(4.5, 26); th = rng.uniform(0, 2 * math.pi); xy = Vector((r * math.cos(th), r * math.sin(th), 0.03))
        o = C.text_mesh(rng.choice(CHARS), font, size=rng.uniform(0.7, 1.2), loc=tuple(xy), extrude=0.0); o.data.materials.append(flm)
        o.rotation_euler = (0, 0, rng.uniform(0, 2 * math.pi)); spots.append(xy)
    # 寄りの画なので、カメラの向こう側（背景になる側）に多めに立てる
    sh0 = SHOTS[0]; fwd_h = Vector((sh0['fwd'].x, sh0['fwd'].y, 0)).normalized(); base = Vector((sh0['tgt'].x, sh0['tgt'].y, 0.03))
    def back_spot():      # 被写体のずっと奥、カメラの視野の中の床の点（近いと字が大きくはっきり写って、歌詞と紛れる）
        d = rng.uniform(11, 44); return base + fwd_h * d + sh0['right'] * (rng.uniform(-1, 1) * 0.30 * (sh0['dist'] + d))
    t_from = gt(SHOW0) - 5.0; t_to = {'nod': cfg['t1'] - 1.0, 'clasp': 96.3}[SEQ]
    for i in range(cfg.get('n_rise', {'nod': 320, 'clasp': 110}[SEQ])):
        xy = back_spot(); ts = rng.uniform(t_from, t_to); dur = rng.uniform(4.0, 6.5); h = rng.uniform(14, 30); c_ = rng.choice(RISE_COLS)
        # 柱の版でも 97.05 までは 2 版目の色のまま（柱へ寄せるときに琥珀系へ変える）
        o, m = glyph(rng.choice(CHARS), rng.uniform(0.45, 0.8) * 1.7, xy, c_, 1.6, reveal=0.0, name='rise', face=sh0['p'])
        rv = m.node_tree.nodes['reveal'].outputs[0]; emn = m.node_tree.nodes['emit'].outputs[0]
        rkeys = ((ts - 0.01, 0.0), (ts, 1.0), (ts + dur * 0.55, 1.0), (ts + dur, 0.0))
        RISE_OBJS.append((o, m, ts, dur))
        for t_, v_ in rkeys:
            rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
        for t_, v_ in ((ts, 0.6), (ts + 0.8, 2.0), (ts + dur * 0.6, 1.4), (ts + dur, 0.8)):
            emn.default_value = v_; emn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
        o.location = xy + Vector((0, 0, 0.3)); o.keyframe_insert('location', frame=max(1, clk.f(ts)))
        o.location = xy + Vector((rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), h)); o.keyframe_insert('location', frame=max(1, clk.f(ts + dur)))
        C.ease(o, 'out')

if SEQ == 'nod' and cfg.get('rise_nod'):
    # 11-22 v16：想いたちをの立ち上りの出だし（うなずきの前から、まばらに）。ショットごとのカメラの奥から、下の縁の外より琥珀の箔が昇る（体からは出さない・体の後ろを通る）。
    #   毎コマ、密度 k·p(t)（p＝cresc_p）で出す。clasp の rise_all と同じ式・同じ k なので 94.4 のカットで量が跳ばない
    RN = cfg['rise_nod']; CRN = RN.get('cresc', [92.2, 98.5]); KN = RN.get('k', 300); rn = random.Random(RN.get('seed', 55))
    srcs_n = ''.join(''.join(c_ for c_ in l_.strip() if c_.strip() and not c_.isascii() and c_ not in '、。,.・…「」『』!?！？/／') for l_ in open(os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'), encoding='utf-8') if l_.strip() and not l_.startswith('#'))
    PCOL_N = [(1.0, 0.60, 0.24, 1)] * 7 + [(1.0, 0.42, 0.20, 1)] * 2 + [(1.0, 0.84, 0.52, 1)]
    nn_ = 0
    for g2 in range(max(SHOW0, tg(CRN[0])), SHOW1 + 1):
        t_ = gt(g2); p_ = cresc_p(t_, CRN); lam = KN * p_ / FPS; n_ = int(lam) + (1 if rn.random() < lam - int(lam) else 0)
        sh = [s_ for s_ in SHOTS if s_['ga'] <= g2 < s_['gb']]
        if not sh: continue
        sh = sh[0]; upv = sh['right'].cross(sh['fwd']).normalized(); dF = (sh['focus'] - sh['p']).dot(sh['fwd'])
        for _ in range(n_):
            d = dF * rn.uniform(*RN.get('depth', (1.8, 3.2))); wd = d * 36 / sh['lens']; hh = wd * 9 / 16
            u = rn.uniform(-0.02, 1.02); v = rn.uniform(-0.16, -0.06)
            P0_ = sh['p'] + sh['fwd'] * d + sh['right'] * ((u - 0.5 + sh['sx']) * wd) + upv * ((v - 0.5) * hh + sh['sy'] * wd)
            P1_ = P0_ + upv * (rn.uniform(0.7, 1.35) * hh) + sh['right'] * (rn.uniform(-0.04, 0.04) * wd)
            dur = rn.uniform(1.5, 2.3) * (1.6 - 0.6 * p_)
            o, m = glyph(rn.choice(srcs_n), wd * RN.get('size', 0.019) * rn.uniform(1.0, 1.25), P0_, rn.choice(PCOL_N), 2.4 * (0.6 + 0.4 * p_), reveal=0.0, name='pillar', face=sh['p']); o['pl'] = 1
            rv = m.node_tree.nodes['reveal'].outputs[0]; pk = 0.6 * (0.55 + 0.45 * p_)
            for tt_, vv_ in ((t_ - 0.02, 0.0), (t_ + 0.15, pk), (t_ + dur - 0.2, pk * 0.8), (t_ + dur, 0.0)): rv.default_value = vv_; rv.keyframe_insert('default_value', frame=max(1, clk.f(tt_)))
            for q in (0.0, 0.25, 0.5, 0.75, 1.0): o.location = P0_.lerp(P1_, 0.3 * q + 0.7 * q * q); o.keyframe_insert('location', frame=max(1, clk.f(t_ + dur * q)))
            o['plf'] = 1; lin(o); show_only(o, sh['ga'], sh['gb']); nn_ += 1      # 手前の層（2D で人物の上に重ねる。ぼけで丸い玉にしない）
    print('LOG rise_nod', nn_, 'from', CRN, 'k', KN, flush=True)

if SEQ == 'clasp' and cfg.get('pillar'):
    # 中央の柱（plan_v7 §4、作者 11-07「A の形」・11-08「りりせと関係なく真ん中から」、docs/conte_v6_fix.md §0・§1）
    # 体の後ろの層・画面の横 0.40〜0.45（PAN の後）。根元は画面の中（上から 0.8）に灰の昔の句。そこから琥珀の箔（字の形の薄い層）が 1 字ずつ昇る。
    # 太さは根元で画面の 19%、上で 8%。奥行き 3 層・大小、上へ行くほど速い。散っていた 2 版目の彩りは消さずに柱へ寄せ集める。手の前からは湧かせない
    rp = random.Random(cfg.get('pillar_seed', 97)); sh = [s_ for s_ in SHOTS if s_['name'] == 'c2'][0]
    upv = sh['right'].cross(sh['fwd']).normalized(); DH = (HD - sh['p']).dot(sh['fwd']); DP = DH + OV.get('pillar_back', 28.0)
    PAN = OV.get('pan', 0.10); PU = OV.get('pillar_u', 0.44) - PAN      # fix2-2：歌詞「ららららららら」（左上）の枠にかけない        # 置き場は PAN の前の画面の座標（PAN で右へ PAN ぶん動く）
    gq = tg(97.05)
    def scp(u, v, d):
        wd = d * 36 / sh['lens']; hh = wd * 9 / 16
        return sh['p'] + sh['fwd'] * d + sh['right'] * ((u - 0.5 + sh['sx']) * wd) + upv * ((v - 0.5) * hh)
    WDp = DP * 36 / sh['lens']
    def wid(v): return 0.19 + (0.08 - 0.19) * max(0.0, min(1.0, (v - 0.2) / 0.9))      # v＝下からの高さ（画面）
    PCOL = [(1.0, 0.60, 0.24, 1)] * 7 + [(1.0, 0.42, 0.20, 1)] * 2 + [(1.0, 0.84, 0.52, 1)]
    srcs = [''.join(c_ for c_ in l_.strip() if c_.strip() and c_ not in '、。,.・…「」『』!?！？/／' and not c_.isascii()) for l_ in open(os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'), encoding='utf-8') if l_.strip() and not l_.startswith('#')]
    srcs = [x for x in srcs if len(x) >= 4]; pch = ''.join(srcs)
    HIRA = [c_ for c_ in pch if '\u3041' <= c_ <= '\u309f']; OTHER = [c_ for c_ in pch if not ('\u3041' <= c_ <= '\u309f')]
    def pchar(): return rp.choice(HIRA) if rp.random() < 0.8 else rp.choice(OTHER)       # fix2-1：前の曲の歌詞の字、ひらがな中心
    WARMG = (0.70, 0.64, 0.56, 1); DIMG = (0.44, 0.45, 0.49, 1)
    for k_ in range(cfg.get('n_pillar_src', 4)):      # 根元の灰の昔の句（剥がれる前は少し暖色、剥がれはじめると 3 割暗い灰）
        txt = rp.choice(srcs); txt = txt[:rp.randint(4, 6)]
        sz = WDp * 0.024; d = DP * rp.uniform(0.97, 1.05); n_ = len(txt)
        u0 = PU - 0.075 + (k_ % 2) * 0.06 + rp.uniform(-0.01, 0.01); v0 = 0.24 - 0.035 * k_
        for j, ch in enumerate(txt):
            o, m = glyph(ch, sz * rp.uniform(0.92, 1.08), scp(u0 + j * sz * 1.1 / (d * 36 / sh['lens']), v0 + rp.uniform(-0.008, 0.008), d), WARMG, 0.55, name='psrc', face=sh['p']); o['pl'] = 1
            o.rotation_euler.rotate_axis('Z', rp.uniform(-0.15, 0.15)); o.rotation_euler.rotate_axis('X', rp.uniform(-0.3, 0.3))
            cn = m.node_tree.nodes['col'].outputs[0]; tpk = 96.6 + 0.25 * k_ + 0.06 * j
            for t_, c_v in ((tpk, WARMG), (tpk + 0.15, DIMG)): cn.default_value = c_v; cn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            show_only(o, tg(96.8), SHOW1 + 2)
    # fix3-8：柱を 1 本の流れとして組み直す（98.5 で塊にしない）。レーン 6 本（画面の上で横に並べ、奥行き 3 層を交互に割り当て）、各レーンは縦の字間 1.1 字ぶん以上（根元の速さから決めた間隔）。
    #   太さは根元 0.19 → 上 0.08（外のレーンほど低い所で薄れて消え、上まで行くのは内の 2 本＝上で細る）。98.0 までに柱の先が上の縁から外へ出る。
    #   2 版目の散って昇る彩り（RISE_OBJS）は、空いているレーンの枠に入れて根元へ寄せ集める（枠が無ければ 0.3 秒で薄れる＝2 版目と同じ消え方）。歌詞「ららららららら」の枠（左上）には入れない
    VPL = cfg.get('pillar_v8', True)
    if cfg.get('rise_all'):
        # 11-21 作者「思いたちをの時の立ち上り方はも一気にまとめず画面全部にやってほしい」（試し）：柱にまとめない。体・手の後ろに見えている背景の全面に灰の昔の句を散らし、
        #   その場から 1 字ずつ箔が剥がれて昇る。量は時間とともに増え（96.2 → 98.6）、98.3 以降の箔は上の縁から抜けて、サビの頭の振り上げへ渡す。
        #   体・手の上（画の右、手の横 0.50 より右の下側）からは出さない。歌詞「ららららららら」の枠（左上）に入る箔はその手前で薄れる。2 版目の散る彩りはそのまま（寄せ集めない）
        RA = cfg.get('rise_all') if isinstance(cfg.get('rise_all'), dict) else {}
        nsrc = RA.get('n_src', 12); nfo = RA.get('n_foil', 130); npl = 0; ngat = 0
        def pan_at(t_): return PAN * max(0.0, min(1.0, (t_ - 97.05) / (gt(G88) - 97.05)))
        def body_zone(ua, v): return ua > RA.get('body_u', 0.50) and v < RA.get('body_v', 0.97) and not (ua < 0.70 and v > 0.84)        # PAN 後の画面で体・手が見えている所（ここからは出さない）。顔の左上の空き（横 0.50〜0.70・上 16%）は使う
        LYZ = (0.0, 0.42, 0.58, 1.0)
        srcs_pts = []
        GRID = RA.get('grid')        # 11-22 v14 作者「全画面に対してやってよい」：画面を升に分けて升ごとに 1 句（偏らせない）
        if GRID:
            for gy in range(GRID[1]):
                for gx in range(GRID[0]):
                    for _t in range(40):
                        ua = (gx + rp.uniform(0.15, 0.85)) / GRID[0]; v = (gy + rp.uniform(0.15, 0.85)) / GRID[1]
                        if not (body_zone(ua, v) or (LYZ[0] <= ua <= LYZ[1] and LYZ[2] <= v <= LYZ[3])): srcs_pts.append((ua, v, DP * rp.uniform(0.9, 1.7))); break
            nsrc = len(srcs_pts)
        for k_ in range(400):
            if len(srcs_pts) >= nsrc: break
            ua = rp.uniform(0.02, 0.98); v = rp.uniform(0.04, 0.96)
            if body_zone(ua, v) or (LYZ[0] <= ua <= LYZ[1] and LYZ[2] <= v <= LYZ[3]): continue
            if any(abs(ua - a_) < 0.10 and abs(v - b_) < 0.06 for a_, b_, _ in srcs_pts): continue
            srcs_pts.append((ua, v, DP * rp.uniform(0.9, 1.7)))      # 奥行きを散らして砂寄りに
        SRCG = []
        for (ua, v, d) in srcs_pts:      # 灰の昔の句（剥がれる前は少し暖色、剥がれると 3 割暗い灰）
            txt = rp.choice(srcs); txt = txt[:rp.randint(3, 5)]; sz = WDp * RA.get('src_size', 0.014) * (d / DP); wd_ = d * 36 / sh['lens']
            u0 = ua - PAN       # PAN 後の位置 ua に来るように（置き場は PAN 前の座標）
            for j, ch in enumerate(txt):
                P_ = scp(u0 + j * sz * 1.1 / wd_, v + rp.uniform(-0.006, 0.006) - j * 0.004, d)
                o, m = glyph(ch, sz * rp.uniform(0.92, 1.08), P_, tuple(c * 0.75 for c in WARMG[:3]) + (1,), 0.28, name='psrc', face=sh['p']); o['pl'] = 1      # 暗く
                o.rotation_euler.rotate_axis('Z', rp.uniform(-0.15, 0.15)); o.rotation_euler.rotate_axis('X', rp.uniform(-0.3, 0.3))
                show_only(o, tg(RA.get('src_t', 96.0)), SHOW1 + 2); SRCG.append((o, m, ch, P_, d, ua + j * sz * 1.1 / wd_, v, len(srcs_pts) and [x_[:2] for x_ in srcs_pts].index((ua, v))))
        def foil(o, m, keys_pos, t0_, t1_, peak=0.6):      # 箔：不透明度 0→peak→0、昇るにつれ 1.15 倍に広がり ±15° めくれる
            rv = m.node_tree.nodes['reveal'].outputs[0]
            for t_, v_ in ((t0_ - 0.02, 0.0), (t0_ + 0.15, peak), (t1_ - 0.2, peak * 0.8), (t1_, 0.0)): rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            r0 = o.rotation_euler.copy()
            for t_, pos in keys_pos: o.location = pos; o.keyframe_insert('location', frame=max(1, clk.f(t_)))
            o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=max(1, clk.f(t0_))); o.scale = (1.15,) * 3; o.keyframe_insert('scale', frame=max(1, clk.f(t1_)))
            o.rotation_euler = r0; o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t0_)))
            o.rotation_euler.rotate_axis('X', math.radians(rp.uniform(-15, 15))); o.rotation_euler.rotate_axis('Y', math.radians(rp.uniform(-15, 15))); o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t1_)))
            lin(o)
        CR_ = RA.get('cresc')       # v16：[始まり, 満ちる秒]。あれば出る時刻をクレッシェンドの密度で引き、量・明るさ・昇る速さも進み具合 p で上げる
        def t_of(x):       # 0〜1 → 出る時刻（後ほど多い）
            if CR_: return cresc_sample(rp, CR_, gt(SHOW0), RA.get('t_end', 99.6))
            return 96.2 + (98.6 - 96.2) * (x ** 0.55)
        def pk_(t_): return cresc_p(t_, CR_) if CR_ else 1.0
        SHOW_R = tg(min(RA.get('src_t', 96.2), 96.2)) if CR_ else tg(96.2)
        BYSRC = {}
        for x_ in SRCG: BYSRC.setdefault(x_[7], []).append(x_)
        SK = sorted(BYSRC); FB = RA.get('from_below', 0.0); TOPF = RA.get('to_top', 0.0)
        for k_ in range(nfo):
            if GRID: o0, m0, ch, P_, d, ua, v, _s = rp.choice(BYSRC[SK[k_ % len(SK)]])        # 升を順に回す（偏らない）
            else: o0, m0, ch, P_, d, ua, v, _s = rp.choice(SRCG)
            t0_ = t_of(rp.random())
            late = t0_ > RA.get('late_t', 98.3); dur = (rp.uniform(1.1, 1.9) if not late else rp.uniform(0.9, 1.3)) * (1.6 - 0.6 * pk_(t0_))
            wd_ = d * 36 / sh['lens']; hh_ = wd_ * 9 / 16
            below = rp.random() < FB
            if below:       # 下の縁の外から昇ってくる箔（出どころは画の外。体の下＝画の右下からは出さない）
                o0 = None; d = DP * rp.uniform(0.9, 1.7); wd_ = d * 36 / sh['lens']; hh_ = wd_ * 9 / 16
                ua = rp.uniform(0.0, RA.get('below_u', 0.48)); v = rp.uniform(-0.12, -0.04); P_ = scp(ua - PAN, v, d); ch = pchar()
            v1 = 1.15 if (late or ua > LYZ[1]) else min(LYZ[2] - 0.03, v + rp.uniform(0.15, 0.4))      # 歌詞の枠の下で薄れる
            if v1 <= v + 0.05: v1 = v + 0.08
            P1_ = P_ + upv * ((v1 - v) * hh_) + sh['right'] * ((rp.uniform(0.08, 0.22) if (v1 > 1.0 and rp.random() < 0.3) else rp.uniform(-0.03, 0.03)) * wd_)      # 3 割は右へ流れて体の上の空きへ
            o, m = glyph(ch, WDp * RA.get('foil_size', RA.get('src_size', 0.014)) * (d / DP) * rp.uniform(1.0, 1.25), P_, rp.choice(PCOL), cfg.get('pillar_emit', 2.4) * (0.6 + 0.4 * pk_(t0_)), reveal=0.0, name='pillar', face=sh['p']); o['pl'] = 1
            ks = [(t0_ + dur * q, P_.lerp(P1_, 0.3 * q + 0.7 * q * q)) for q in (0.0, 0.25, 0.5, 0.75, 1.0)]       # 上ほど速い
            foil(o, m, ks, t0_, ks[-1][0], peak=(0.75 if late else 0.6) * (0.55 + 0.45 * pk_(t0_))); show_only(o, SHOW_R, SHOW1 + 2); npl += 1
            if m0 is None or below: continue
            cn = m0.node_tree.nodes['col'].outputs[0]
            for t_, c_v in ((t0_, WARMG), (t0_ + 0.15, DIMG)): cn.default_value = c_v; cn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
        NFR = RA.get('front', 0)      # 11-22 v14b：画の右 1/3（体・手のぼけ）の上も埋める。下の縁の外から、体より手前の奥行きで昇って体のぼけの前を通る（体の輪郭からは出さない）
        nfr = 0
        for k_ in range(NFR):
            t0_ = t_of(rp.random()); dur = rp.uniform(*RA.get('front_dur', (1.5, 2.3))) * (1.5 - 0.5 * pk_(t0_))
            d = DH * rp.uniform(*RA.get('front_depth', (0.78, 0.92))); wd_ = d * 36 / sh['lens']; hh_ = wd_ * 9 / 16
            ua = rp.uniform(*RA.get('front_u', (0.50, 1.02))); v = rp.uniform(-0.16, -0.06); P_ = scp(ua - PAN, v, d)
            P1_ = P_ + upv * ((1.22 - v) * hh_) + sh['right'] * (rp.uniform(-0.05, 0.03) * wd_)
            o, m = glyph(pchar(), wd_ * RA.get('front_size', RA.get('foil_size', 0.014)) * rp.uniform(1.0, 1.25), P_, rp.choice(PCOL), RA.get('front_emit', cfg.get('pillar_emit', 2.4)) * (0.6 + 0.4 * pk_(t0_)), reveal=0.0, name='pillar', face=sh['p']); o['pl'] = 1; o['plf'] = 1
            ks = [(t0_ + dur * q, P_.lerp(P1_, 0.3 * q + 0.7 * q * q)) for q in (0.0, 0.25, 0.5, 0.75, 1.0)]
            foil(o, m, ks, t0_, ks[-1][0], peak=RA.get('front_peak', 0.6) * (0.55 + 0.45 * pk_(t0_))); show_only(o, SHOW_R, SHOW1 + 2); nfr += 1
        if NFR: print('LOG rise_all front', nfr, 'depth/DH', RA.get('front_depth', (0.78, 0.92)), flush=True)
        # 2 版目の散って昇る彩り（大きく読める あ・を・ね など）：手前の大きいものは 2 枚だけ残し（ピント送りで奥へ外れてぼける）、ほかは 97.05〜97.5 に薄れる
        def scr_size(o):
            vv_ = o.matrix_world.translation - sh['p']; dd_ = vv_.dot(sh['fwd']); return (o.dimensions.y / max(1e-3, dd_ * 36 / sh['lens'] * 9 / 16)) if dd_ > 0 else 0
        keep_ = set(id(x[0]) for x in sorted(RISE_OBJS, key=lambda x: -scr_size(x[0]))[:RA.get('keep_big', 2)])
        for (o, m, ts, dur) in RISE_OBJS:
            if ts + dur <= 97.05: continue
            rv = m.node_tree.nodes['reveal'].outputs[0]; ta_ = max(97.05, ts + 0.05)
            if id(o) in keep_: continue
            v97 = None
            for fc in C.fcurves(m.node_tree):
                if fc.data_path.startswith('nodes["reveal"]'): v97 = fc.evaluate(clk.f(ta_))
            for kp_t, kp_v in ((ta_, v97 if v97 is not None else 1.0), (ta_ + 0.45, 0.0)): rv.default_value = kp_v; rv.keyframe_insert('default_value', frame=max(1, clk.f(kp_t)))
            for fc in C.fcurves(m.node_tree):
                if fc.data_path.startswith('nodes["reveal"]'):
                    for kp in reversed(list(fc.keyframe_points)):
                        if kp.co[0] > clk.f(ta_ + 0.45) + 0.5: fc.keyframe_points.remove(kp)
        print('LOG rise_all sources', len(srcs_pts), 'glyphs', len(SRCG), 'foils', npl, 'kept big', len(keep_), flush=True)
    elif VPL:
        LAYERS = [(0.86, 0.85), (1.0, 1.0), (1.16, 1.2)]; NL8 = cfg.get('pillar_lanes8', 8); TRISE = 1.5; npl = 0; ngat = 0
        GW = cfg.get('pillar_gw', 0.025)      # 字の幅（画面の横の割合、中の層）
        GH = GW * 16 / 9    # 字の高さ（画面の縦の割合）
        V0R, VSPD = 0.20, 0.95 * 0.5 / TRISE       # 根元の高さと根元の昇る速さ（画面の縦／秒）
        DT_MIN = (2.1 * GH) / VSPD                 # 字の中心どうしの間を 2.1 字（＝字間 1.1 字）以上
        def pan_at(t_): return PAN * max(0.0, min(1.0, (t_ - 97.05) / (gt(G88) - 97.05)))
        LYCB = tuple(cfg.get('pillar_lycb', (0.0, 0.405, 0.60, 0.98)))      # 歌詞「ららららららら」（層 lyfuwa3c：B2-3 を左上へ寄せた版）の枠（PAN 後の画面、下からの高さ）＋字の半分の余白
        def clampu(u_, v_, t_):                    # PAN 前の座標 u_ を、その時刻の画面で歌詞の枠に入らないよう右へ寄せる
            ua = u_ + pan_at(t_)
            if LYCB[2] <= v_ <= LYCB[3] and ua < LYCB[1]: u_ = LYCB[1] - pan_at(t_)
            return u_
        def path8(fr_, d, t0_, v0=V0R, v1=1.15, spd=1.0):
            ks = []; T_ = TRISE * (v1 - v0) / 0.95 / spd
            for k_ in range(9):
                q = k_ / 8; v = v0 + (v1 - v0) * (0.5 * q + 0.5 * q * q)       # 上へ行くほど速い（根元の速さは VSPD）
                tq_ = t0_ + T_ * q; ks.append((tq_, scp(clampu(PU + fr_ * wid(v) / 2, v, tq_), v, d)))
            return ks
        def foil8(o, m, ks, t0_, peak=0.6):
            rv = m.node_tree.nodes['reveal'].outputs[0]; t1_ = ks[-1][0]
            for t_, v_ in ((t0_ - 0.02, 0.0), (t0_ + 0.15, peak), (t1_ - 0.25, peak * 0.85), (t1_, 0.0)): rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            r0 = o.rotation_euler.copy()
            for t_, pos in ks: o.location = pos; o.keyframe_insert('location', frame=max(1, clk.f(t_)))
            o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=max(1, clk.f(t0_))); o.scale = (1.15,) * 3; o.keyframe_insert('scale', frame=max(1, clk.f(t1_)))
            o.rotation_euler = r0; o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t0_)))
            o.rotation_euler.rotate_axis('X', math.radians(rp.uniform(-15, 15))); o.rotation_euler.rotate_axis('Y', math.radians(rp.uniform(-15, 15))); o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t1_)))
            lin(o)
        LANES = []
        for ln in range(NL8):
            fr_ = ((ln + 0.5) / NL8) * 2 - 1; inner = abs(fr_) < 0.45
            LANES.append(dict(fr=fr_, layer=(ln * 2) % 3, ve=(1.15 if inner else (0.85 if abs(fr_) < 0.75 else 0.60)), slots=[]))
        # 枠：各レーンで DT_MIN 以上あけた出発時刻。始めはまばら、97.05 からは詰める（最小の間隔）
        BASE_T = []; t = 96.25      # 全レーン共通の刻み。隣のレーンは半刻みずらす（横に近づいても縦で 1 字ぶん以上離れる）
        while t < OV.get('pillar_last', 98.70):
            dt_ = DT_MIN * (1.0 + 0.5 * max(0.0, 1.0 - (t - 96.25) / 1.0)); BASE_T.append((t, dt_)); t += dt_
        for li, L_ in enumerate(LANES):
            ph_ = (0.0, 0.5, 0.25, 0.75)[li % 4]      # 隣どうし・一つおきとも刻みをずらす（上で細っても同じ高さに並ばない）
            L_['slots'] = [b_ + ph_ * dt_ for b_, dt_ in BASE_T if b_ + ph_ * dt_ < OV.get('pillar_last', 98.70)]
        # 2 版目の彩りを寄せ集める：画面に写っているものから、近い順に、間に合う枠（寄る時間 0.5 秒以上）に入れる
        GAT = []
        for (o, m, ts, dur) in RISE_OBJS:
            if ts + dur <= 97.05: continue
            ta_ = max(97.05, ts + 0.05); lf = sorted([fc for fc in C.fcurves(o) if fc.data_path == 'location'], key=lambda fc: fc.array_index)
            P0_ = Vector([fc.evaluate(clk.f(ta_)) for fc in lf]); cv = world_to_camera_view(scn, cam, P0_) if False else None
            vv_ = P0_ - sh['p']; dd_ = vv_.dot(sh['fwd']); wd_ = dd_ * 36 / sh['lens']; hh_ = wd_ * 9 / 16
            u0_ = vv_.dot(sh['right']) / wd_ + 0.5 - sh['sx'] if dd_ > 0 else 9; v0_ = vv_.dot(upv) / hh_ + 0.5 if dd_ > 0 else 9
            GAT.append((abs(u0_ - PU) + abs(v0_ - 0.3), o, m, ts, dur, ta_, P0_, u0_, v0_))
        GAT.sort(key=lambda x: x[0]); used = set()
        for (key_, o, m, ts, dur, ta_, P0_, u0_, v0_) in GAT:
            onscr = -0.1 < u0_ < 1.1 and -0.1 < v0_ < 1.1
            best = None
            if onscr:
                for li, L_ in enumerate(LANES):
                    for t_s in L_['slots']:
                        if (li, t_s) in used or t_s < ta_ + 0.5 or t_s > 99.0: continue
                        if best is None or t_s < best[1]: best = (li, t_s)
            # 2 版目の字の動きは 97.05 まで毎コマ焼いて同じに保ち、そこから 0.3 秒で薄れる
            f_s = max(1, clk.f(ts) - 1); fa = clk.f(ta_); lf = sorted([fc for fc in C.fcurves(o) if fc.data_path == 'location'], key=lambda fc: fc.array_index)
            rfc = [fc for fc in C.fcurves(m.node_tree) if fc.data_path.startswith('nodes["reveal"]')]
            BAKE = [(f_, [fc.evaluate(f_) for fc in lf], [fc.evaluate(f_) for fc in rfc]) for f_ in range(f_s, fa + 1)]
            for fc in lf + rfc:
                for kp in reversed(list(fc.keyframe_points)):
                    if kp.co[0] >= f_s - 0.5: fc.keyframe_points.remove(kp)
            for f_, lv, rvv in BAKE:
                for fc, v_ in zip(lf, lv): fc.keyframe_points.insert(f_, v_).interpolation = 'LINEAR'
                for fc, v_ in zip(rfc, rvv): fc.keyframe_points.insert(f_, v_).interpolation = 'LINEAR'
            rv = m.node_tree.nodes['reveal'].outputs[0]; rv.default_value = 0.0; rv.keyframe_insert('default_value', frame=max(1, clk.f(ta_ + 0.3)))
            if best is None: continue
            li, t_s = best; used.add(best); L_ = LANES[li]; dk, sk = LAYERS[L_['layer']]; d = DP * dk
            ks = path8(L_['fr'], d, t_s, v1=L_['ve'])
            st_ = P0_
            if LYCB[2] <= v0_ <= LYCB[3] and u0_ + pan_at(ta_) < LYCB[1]: st_ = scp(LYCB[1] - pan_at(ta_), v0_, dd_)       # 歌詞の枠の中から始まる字は枠の外から
            o2, m2 = glyph(pchar(), WDp * GW * (d / DP) * sk, st_, rp.choice(PCOL), cfg.get('pillar_emit', 2.4), reveal=0.0, name='pillar_g', face=sh['p']); o2['pl'] = 1
            rv2 = m2.node_tree.nodes['reveal'].outputs[0]
            for t_, v_ in ((ta_ - 0.02, 0.0), (ta_ + 0.3, 0.6), (ks[-1][0] - 0.25, 0.5), (ks[-1][0], 0.0)): rv2.default_value = v_; rv2.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            for t_, pos in [(ta_, st_)] + ks: o2.location = pos; o2.keyframe_insert('location', frame=max(1, clk.f(t_)))
            o2.scale = (1, 1, 1); o2.keyframe_insert('scale', frame=max(1, clk.f(t_s))); o2.scale = (1.15,) * 3; o2.keyframe_insert('scale', frame=max(1, clk.f(ks[-1][0])))
            lin(o2); show_only(o2, tg(96.8), SHOW1 + 2); ngat += 1
        # 残りの枠に柱の箔（前の曲の歌詞の字、ひらがな中心）
        for li, L_ in enumerate(LANES):
            dk, sk = LAYERS[L_['layer']]; d = DP * dk
            for t_s in L_['slots']:
                if (li, t_s) in used: continue
                late = t_s > 98.2
                ks = path8(L_['fr'] + rp.uniform(-0.04, 0.04), d, t_s, v1=max(L_['ve'], 0.80) if late else L_['ve'], spd=1.4 if late else 1.0)      # 98.2 以降は速く（柱の尻、99.1〜99.6 に抜ける）
                o, m = glyph(pchar(), WDp * GW * sk * rp.uniform(0.9, 1.1), ks[0][1], rp.choice(PCOL), cfg.get('pillar_emit', 2.4), reveal=0.0, name='pillar', face=sh['p']); o['pl'] = 1
                foil8(o, m, ks, t_s, peak=0.75 if late else 0.6); show_only(o, tg(96.2), SHOW1 + 2); npl += 1
        print('LOG pillar v8 lanes', NL8, 'dt_min', round(DT_MIN, 3), 'slots', sum(len(L_['slots']) for L_ in LANES), 'gathered', ngat, 'of', len(GAT), 'new', npl, flush=True)
    else:
        LAYERS = [(0.86, 0.85), (1.0, 1.0), (1.16, 1.2)]; NLANE = cfg.get('pillar_lanes', 3); TRISE = 1.5; npl = 0
        def foil(o, m, keys_pos, t0_, t1_, peak=0.6):
            """箔：不透明度 0→peak→0、昇るにつれ 1.15 倍に広がり ±15° めくれる"""
            rv = m.node_tree.nodes['reveal'].outputs[0]
            for t_, v_ in ((t0_ - 0.02, 0.0), (t0_ + 0.15, peak), (t1_, 0.0)): rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            r0 = o.rotation_euler.copy()
            for t_, pos in keys_pos: o.location = pos; o.keyframe_insert('location', frame=max(1, clk.f(t_)))
            o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=max(1, clk.f(t0_))); o.scale = (1.15,) * 3; o.keyframe_insert('scale', frame=max(1, clk.f(t1_)))
            o.rotation_euler = r0; o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t0_)))
            o.rotation_euler.rotate_axis('X', math.radians(rp.uniform(-15, 15))); o.rotation_euler.rotate_axis('Y', math.radians(rp.uniform(-15, 15))); o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t1_)))
            lin(o)
        def path(fr_, d, t0_, v0=0.2, v1=1.15, spd=1.0):
            ks = []; T_ = TRISE * (v1 - v0) / 0.95 / spd
            for q in (0.0, 0.25, 0.5, 0.75, 1.0):
                v = v0 + (v1 - v0) * (0.35 * q + 0.65 * q * q)       # 上へ行くほど速い
                ks.append((t0_ + T_ * q, scp(PU + fr_ * wid(v) / 2, v, d)))
            return ks
        def vend(): r_ = rp.random(); return 0.50 if r_ < 0.40 else (0.70 if r_ < 0.70 else (0.90 if r_ < 0.88 else 1.15))      # fix2-2：上ほど間引く（途中で薄れて消える字を増やす）
        for li, (dk, sk) in enumerate(LAYERS):
            for ln in range(NLANE):
                fr_ = ((ln + (li + 0.5) / len(LAYERS)) / NLANE) * 2 - 1
                t = 96.25 + rp.uniform(0, 0.6)
                while t < OV.get('pillar_last', 98.70):      # 柱の尻：最後の字は 98.7 に出て 99.6 までに上へ抜ける
                    d = DP * dk
                    o, m = glyph(pchar(), WDp * 0.030 * sk * rp.uniform(0.8, 1.25), scp(PU, 0.2, d), rp.choice(PCOL), cfg.get('pillar_emit', 2.4), reveal=0.0, name='pillar', face=sh['p']); o['pl'] = 1
                    late = t > 98.2; ve = 1.15 if late else vend(); pk_ = path(fr_ + rp.uniform(-0.08, 0.08), d, t, v1=ve, spd=1.65 if late else 1.0); foil(o, m, pk_, t, pk_[-1][0], peak=0.75 if late else 0.6)      # 98.2 以降の字は間引かず速く上へ抜ける（柱の尻、99.1〜99.6）
                    show_only(o, tg(96.2), SHOW1 + 2); npl += 1
                    u_ = (t - 96.25) / 2.6; t += (0.95 + (0.30 - 0.95) * max(0.0, min(1.0, u_))) * rp.uniform(0.85, 1.15)
        # 2 版目の散って昇る彩り：97.05 から柱へ寄せ集める（消さない）
        ngat = 0
        for (o, m, ts, dur) in RISE_OBJS:
            if ts + dur <= 97.05: continue
            ta_ = max(97.05, ts + 0.05); fa = clk.f(ta_)
            lf = sorted([fc for fc in C.fcurves(o) if fc.data_path == 'location'], key=lambda fc: fc.array_index)
            P0_ = Vector([fc.evaluate(fa) for fc in lf])
            rfc = [fc for fc in C.fcurves(m.node_tree) if fc.data_path.startswith('nodes["reveal"]')]
            f_s = max(1, clk.f(ts) - 1); BAKE = [(f_, [fc.evaluate(f_) for fc in lf], [fc.evaluate(f_) for fc in rfc]) for f_ in range(f_s, fa + 1)]     # 97.05 までの動きを毎コマ焼いて、2 版目と同じに保つ
            for fc in lf + [fc for fc in C.fcurves(m.node_tree) if 'reveal' in fc.data_path or 'default_value' in fc.data_path and fc.data_path.startswith('nodes["reveal"]')]:
                for kp in reversed(list(fc.keyframe_points)):
                    if kp.co[0] > fa + 0.5: fc.keyframe_points.remove(kp)
            for fc in lf + rfc:
                for kp in reversed(list(fc.keyframe_points)):
                    if kp.co[0] >= f_s - 0.5: fc.keyframe_points.remove(kp)
            for f_, lv, rvv in BAKE:
                for fc, v_ in zip(lf, lv): fc.keyframe_points.insert(f_, v_).interpolation = 'LINEAR'
                for fc, v_ in zip(rfc, rvv): fc.keyframe_points.insert(f_, v_).interpolation = 'LINEAR'
            rv = m.node_tree.nodes['reveal'].outputs[0]
            r_at = rv.default_value if False else None
            for t_, v_ in ((ta_ + 0.3, 0.0),): rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))      # 2 版目の字は 0.3 秒で薄れ、同じ所から柱の箔（前の曲の歌詞の字）が立つ
            tj = ta_ + rp.uniform(0.5, 1.5); d = DP * rp.choice((0.86, 1.0, 1.16)); fr_ = rp.uniform(-1, 1); vj = rp.uniform(0.22, 0.5); ve = max(vj + 0.15, vend())
            o2, m2 = glyph(pchar(), WDp * 0.030 * (d / DP), P0_, rp.choice(PCOL), cfg.get('pillar_emit', 2.4), reveal=0.0, name='pillar_g', face=sh['p']); o2['pl'] = 1
            pk_ = path(fr_, d, tj, v0=vj, v1=ve)
            rv2 = m2.node_tree.nodes['reveal'].outputs[0]
            for t_, v_ in ((ta_ - 0.02, 0.0), (ta_ + 0.3, 0.6), (tj, 0.6), (pk_[-1][0], 0.0)): rv2.default_value = v_; rv2.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            for t_, pos in [(ta_, P0_)] + pk_: o2.location = pos; o2.keyframe_insert('location', frame=max(1, clk.f(t_)))
            o2.scale = (1, 1, 1); o2.keyframe_insert('scale', frame=max(1, clk.f(tj))); o2.scale = (1.15,) * 3; o2.keyframe_insert('scale', frame=max(1, clk.f(pk_[-1][0])))
            lin(o2); show_only(o2, tg(96.8), SHOW1 + 2)
            ngat += 1
    # 2 版目の降る字（c2）：97.05〜97.6 に薄くする（消し切らない）
    for o in [o for o in bpy.data.objects if o.get('shot') == 'c2']:
        mm = o.data.materials[0]; rv = mm.node_tree.nodes['reveal'].outputs[0]
        for t_, v_ in ((97.05, 1.0), (97.6, 0.35)): rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
    # カメラ：97.05 からごく遅く左へ PAN（レンズシフト −0.13 → −0.23、98.8 で止まる）。ピント送り：手 → 柱（0.6 秒）、98.8〜98.9 に手へ戻す
    cd = cam.data
    for g_, v_ in ((gq, sh['sx']), (G88, sh['sx'] - PAN), (G88 + 1, sh['sx'] - PAN), (G88 + 2, sh['sx'] - PAN), (SHOW1 + 1, sh['sx'] - PAN)):
        cd.shift_x = v_; cd.keyframe_insert('shift_x', frame=gf(g_))
    fh = lambda g_: (HD - cam_pos(sh, max(0.0, min(1.0, (g_ - sh['ga']) / max(1, sh['gb'] - 1 - sh['ga']))))[0]).length
    for g_, fd in ((gq, fh(gq)), (gq + 14, DP), (G88, DP), (G88 + 1, (DP + fh(G88 + 1)) / 2), (G88 + 2, fh(G88 + 1)), (SHOW1 + 1, fh(G88 + 1))):      # G88+1 は c2 の終わりのキー（手・F0.36）を上書きする（1 コマだけ柱が消えていた不具合）
        cd.dof.focus_distance = fd; cd.dof.keyframe_insert('focus_distance', frame=gf(g_))
    for g_, fs_ in ((G88, sh['fstop']), (G88 + 1, 1.3), (G88 + 2, OV.get('fstop_join', 2.2)), (SHOW1 + 1, OV.get('fstop_join', 2.2))):      # 手へ戻すとき、柱が丸いぼけにならないよう少し絞る
        cd.dof.aperture_fstop = fs_; cd.dof.keyframe_insert('aperture_fstop', frame=gf(g_))
    lin(cam.data)
    PILLAR_INFO = dict(u_after_pan=PU + PAN, depth=DP, hands_depth=DH, n_layers=npl, gathered=ngat)
    print('LOG pillar depth', round(DH, 1), '→', round(DP, 1), 'layers', npl, 'gathered', ngat, flush=True)

if SEQ == 'sabi':     # 彩りが：まわりの字から彩りが 1 字ずつ立ち上り、うつむいた姿を包んでいく（奥と左右。体からは出さない）
    for sh in (SHOTS if cfg.get('taste') == 'b' else []):
        # taste='b'：彩りの字を、画面の上での位置で置く。体の左右の帯（縁にかかる所）は下から上まで昇らせ、歌詞の窓の列は窓より下で消えるまでしか昇らせない
        if sh['name'] not in ('k13', 'k14', 'k15') and not sh.get('iro'): continue
        n_ = sh['spec'].get('n_iro', 150) if sh.get('spec') else cfg.get('n_iro', {'k13': 50, 'k14': 90, 'k15': 180})[sh['name']]; ta_, tb_ = gt(sh['ga']), gt(sh['gb']); LANE = cfg.get('lane_x', 0.50); BODY = cfg.get('body_x', (0.54, 0.68))        # 歌詞の右端（0.45 付近）と帯の間をあける
        for i in range(n_):
            d = sh['dist'] * rng.uniform(1.06 if sh.get('spec') else 0.85, 2.3); wd = d * 36 / sh['lens']; Hh = wd * 9 / 16 / 2      # 奥行きを散らす（重なって団子にならないように）。第 2 版は体より奥だけ（顔に字を重ねない）
            zone = rng.random()
            if zone < 0.32: u_ = rng.uniform(BODY[0], BODY[1]); z1 = sh['tgt'].z + Hh * rng.uniform(0.9, 1.4)             # 体の左の帯：上まで
            elif zone < 0.42: u_ = rng.uniform(0.94, 1.03); z1 = sh['tgt'].z + Hh * rng.uniform(0.9, 1.4)               # 体の右の端
            else: u_ = rng.uniform(0.02, LANE); z1 = sh['tgt'].z + Hh * rng.uniform(-0.75, -0.08)                       # 歌詞の窓の列：窓より下まで
            if cfg.get('sx_left_all') is not None: u_ = 1.12 - u_          # 体が左のときは帯を体の中心のまわりで左右反転（体の中心：既定 0.86 → 0.30）
            if sh.get('spec'):        # 第 2 版：体の中心 c（画面）から決める。体の開いた側（歌詞の側）に帯、反対の縁にも少し、開いた側の奥は窓より下まで
                c = 0.5 - sh['sx']; sg2 = 1.0 if c < 0.5 else -1.0
                if zone < 0.32: u_ = c + sg2 * rng.uniform(0.18, 0.32)
                elif zone < 0.42: u_ = c - sg2 * rng.uniform(0.17, 0.30)
                else: u_ = min(0.99, max(0.01, c + sg2 * rng.uniform(0.36, 0.90)))
            xy = sh['p'] + sh['fwd'] * d + sh['right'] * ((u_ - 0.5 + sh['sx']) * wd); z0 = sh['tgt'].z - Hh * rng.uniform(1.15, 1.6)
            dur = rng.uniform(3.2, 5.5); ts = ta_ - 3.0 + (tb_ - ta_ + 2.6) * math.sqrt(rng.random()); c_c = rng.choice(RISE_COLS[:3] if rng.random() < 0.8 else RISE_COLS)
            o, m = glyph(rng.choice(CHARS), rng.uniform(0.4, 1.0) * cfg.get('iro_size', 1.1), Vector((xy.x, xy.y, z0)), c_c, 1.2, reveal=0.0, name='rise', face=sh['p'])
            rv = m.node_tree.nodes['reveal'].outputs[0]; emn = m.node_tree.nodes['emit'].outputs[0]
            for t_, v_ in ((ts - 0.01, 0.0), (ts, 1.0), (ts + dur * 0.7, 1.0), (ts + dur, 0.0)):
                rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            for t_, v_ in ((ts, 0.8), (ts + 0.8, cfg.get('iro_emit', 1.55)), (ts + dur * 0.7, 1.2), (ts + dur, 0.8)):
                emn.default_value = v_; emn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            o.location = Vector((xy.x, xy.y, z0)); o.keyframe_insert('location', frame=max(1, clk.f(ts)))
            o.location = Vector((xy.x, xy.y, z1)) + sh['right'] * rng.uniform(-0.4, 0.4); o.keyframe_insert('location', frame=max(1, clk.f(ts + dur)))
            o['shot'] = sh['name']
            C.ease(o, 'out')
            if not cfg.get('cand'): show_only(o, sh['ga'], sh['gb'])
    for sh in (SHOTS if cfg.get('taste') != 'b' else []):
        if sh['name'] not in ('k13', 'k14', 'k15'): continue
        n_ = {'k13': 70, 'k14': 170, 'k15': 300}[sh['name']]; fwd_h = Vector((sh['fwd'].x, sh['fwd'].y, 0)).normalized(); base = Vector((sh['tgt'].x, sh['tgt'].y, 0.03))
        ta_, tb_ = gt(sh['ga']), gt(sh['gb'])
        for i in range(n_):
            d = rng.uniform(5, 40); lat = rng.uniform(-1, 1) * 0.34 * (sh['dist'] + d)
            lat = rng.uniform(-0.05, 0.36) * (sh['dist'] + d)                                    # 歌詞の窓（画面の左）には立てない
            if d < 12 and abs(lat) < 5.5: lat = rng.uniform(5.5, 9.0)                            # 近い字は体の右へ逃がす
            xy = base + fwd_h * d + sh['right'] * lat
            ts = rng.uniform(ta_ - 4.5, tb_ - 0.6); dur = rng.uniform(4.5, 7.0); h = rng.uniform(16, 32); c_c = rng.choice(RISE_COLS)
            o, m = glyph(rng.choice(CHARS), rng.uniform(0.5, 0.9) * 1.6, xy, c_c, 1.6, reveal=0.0, name='rise', face=sh['p'])
            rv = m.node_tree.nodes['reveal'].outputs[0]; emn = m.node_tree.nodes['emit'].outputs[0]
            for t_, v_ in ((ts - 0.01, 0.0), (ts, 1.0), (ts + dur * 0.6, 1.0), (ts + dur, 0.0)):
                rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            for t_, v_ in ((ts, 0.6), (ts + 0.8, 2.0), (ts + dur * 0.6, 1.5), (ts + dur, 0.8)):
                emn.default_value = v_; emn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            o.location = xy + Vector((0, 0, 0.3)); o.keyframe_insert('location', frame=max(1, clk.f(ts)))
            o.location = xy + Vector((rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), h)); o.keyframe_insert('location', frame=max(1, clk.f(ts + dur)))
            C.ease(o, 'out'); show_only(o, sh['ga'], sh['gb'])

if SEQ == 'talk':     # 会話の言の葉：歌詞のかけら（読む順にゆるく連なった 2〜5 字）が、花びらのように 1 字ずつ揺れながら横へ漂い、少しずつ降る（体からは出さない。地面には積もらせない）
    LEAF_COLS = [(1.0, 0.80, 0.58, 1), (0.94, 0.90, 0.84, 1), (1.0, 0.72, 0.64, 1), (1.0, 0.86, 0.66, 1)]
    # かけらは作者の過去の曲の歌詞から（assets/past_lyric_phrases.txt：1 行 1 句）
    def _past_phrases():
        fp = os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'); out = []
        if os.path.exists(fp):
            for ln in open(fp, encoding='utf-8'):
                ln = ln.strip()
                if ln and not ln.startswith('#'): out.append(ln.split('\t')[-1].strip())
        out = [w for w in out if 2 <= len(w) <= 9 and any('\u3040' <= c <= '\u9fff' for c in w)]
        print('LOG past phrases', len(out), out[:6], flush=True)
        return out
    SRC_T = _past_phrases() or ['ひとつふたつ']
    def frag(r_):
        return r_.choice(SRC_T)        # 句をそのまま（読む順）
    def scrp(sh, u, v, d):
        wd = d * 36 / sh['lens']; hh = wd * 9 / 16; upv = sh['right'].cross(sh['fwd']).normalized()
        return sh['p'] + sh['fwd'] * d + sh['right'] * ((u - 0.5 + sh['sx']) * wd) + upv * ((v - 0.5) * hh + sh['sy'] * wd)
    LSPEC = OV.get('leaves', {'a1': 6, 'a2': 4, 'a3': 4})       # かけらの数
    rl = random.Random(cfg.get('leaf_seed', 21))
    for sh in SHOTS:
        n_ = LSPEC.get(sh['name'], 0)
        if not n_: continue
        dsub = (sh['focus'] - sh['p']).dot(sh['fwd']); ta_, tb_ = sh['ga'], sh['gb']; L_ = gt(tb_ - ta_)
        away = sh['name'] == 'a3'
        for i in range(n_):
            r_ = rl.random()
            if sh['name'] == 'a1': d = dsub * (rl.uniform(0.75, 1.25) if r_ < 0.6 else rl.uniform(1.4, 2.6))        # ピントの面のあたりが主、奥にも
            elif sh['name'] == 'a2': d = dsub * (rl.uniform(1.4, 2.8) if r_ < 0.8 else rl.uniform(0.5, 0.65))       # 横顔の向こう。手前のぼけは少し
            else: d = dsub * rl.uniform(1.25, 2.1)
            near = d < dsub * 0.7
            T_ = rl.uniform(7.0, 11.0)                      # 画面を 1.3 幅ぶん渡る秒数（ゆっくり）
            du = -1.3 / T_ * L_                             # 右から左へ
            u0 = rl.uniform(0.05, 1.25) if not near else rl.uniform(0.45, 0.95)
            VB = OV.get('leaf_v', {'a1': (0.10, 0.52), 'a2': (0.15, 0.75), 'a3': (0.10, 0.48)})[sh['name']]       # 歌詞（画面の上）にかぶせない。かけらどうしが重ならないよう、高さを段に分ける
            v0 = VB[0] + (VB[1] - VB[0]) * (i + rl.uniform(0.15, 0.85)) / n_ if not near else rl.uniform(0.02, 0.25)      # 手前のぼけは画面の下だけ（顔にかけない）
            dv = -rl.uniform(0.03, 0.09) * L_
            d1 = d
            if away:                                        # 遠くへ去る：奥へ、左上へ。だんだん消える
                u0 = rl.uniform(0.05, 0.55); du = -rl.uniform(0.15, 0.30); dv = rl.uniform(0.0, 0.10); d1 = d * rl.uniform(1.8, 2.5)
            wd = d * 36 / sh['lens']
            sz = wd * rl.uniform(0.034, 0.050) * (1.0 if not near else 1.5)
            txt = frag(rl); c_ = rl.choice(LEAF_COLS); e0 = rl.uniform(0.95, 1.35)
            fin = ta_ + rl.randint(0, 8); fo = tg(84.2) + rl.randint(-10, 18)
            ph0 = rl.uniform(0, 2 * math.pi); w_ = rl.uniform(0.25, 0.40); sw = rl.uniform(0.015, 0.035)
            for j, ch in enumerate(txt):
                if ch.strip() == '' or ch in '！!、。,.・…「」『』?？/／': continue
                ju = j * sz * 1.12 / wd + rl.uniform(-0.15, 0.15) * sz / wd; jv = rl.uniform(-0.25, 0.25) * sz / (wd * 9 / 16) - j * 0.10 * sz / (wd * 9 / 16)      # 読む順に、少し下がりながら並ぶ
                o, m = glyph(ch, sz * rl.uniform(0.92, 1.08), scrp(sh, u0 + ju, v0 + jv, d), c_, 1.0, reveal=0.0, name='leaf', face=sh['p'])
                rv = m.node_tree.nodes['reveal'].outputs[0]; emn = m.node_tree.nodes['emit'].outputs[0]
                keys = [(ta_ - 1, 0.0), (fin, 1.0)] + ([(fo + j * 2, 1.0), (fo + j * 2 + 18, 0.0)] if away else [])
                for g_, v_ in keys: rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, gf(g_)))
                for g_, v_ in ((ta_, e0), (tb_, e0 * (0.55 if away else 1.0))): emn.default_value = v_; emn.keyframe_insert('default_value', frame=max(1, gf(g_)))
                r0 = o.rotation_euler.copy(); ph = ph0 + j * 0.9 + rl.uniform(-0.3, 0.3); ax_ = rl.uniform(0.25, 0.45); ay_ = rl.uniform(0.25, 0.45)
                nk = max(3, int(L_ / 0.5) + 1)
                for k in range(nk):           # 花びらのゆれ：1 字ずつ位相をずらして、ゆっくり傾きを変える（塊で固めない）
                    u = k / (nk - 1); g_ = ta_ + (tb_ - ta_) * u; tt = gt(g_)
                    dd = d + (d1 - d) * u; fl_ = math.sin(2 * math.pi * w_ * tt + ph)
                    o.location = scrp(sh, u0 + ju + du * u + sw * fl_, v0 + jv + dv * u + 0.012 * math.sin(2 * math.pi * w_ * 1.3 * tt + ph), dd)
                    o.rotation_euler = r0; o.rotation_euler.rotate_axis('X', ax_ * fl_); o.rotation_euler.rotate_axis('Y', ay_ * math.sin(2 * math.pi * w_ * 0.7 * tt + ph * 1.3))
                    o.rotation_euler.rotate_axis('Z', 0.18 * math.sin(2 * math.pi * w_ * 0.5 * tt + ph))
                    o.keyframe_insert('location', frame=gf(g_)); o.keyframe_insert('rotation_euler', frame=gf(g_))
                o['shot'] = sh['name']; show_only(o, ta_, tb_)

if SEQ == 'talk2':     # 昔の会話の文字（作者の前の曲の歌詞の句）が、りりせのまわりの宙に漂う。そこから彩りが 1 字ずつ立ち上る（字は体・手からは出さない。床には置かない）
    PH_FILE = os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt')
    PHR = [l_.strip() for l_ in open(PH_FILE, encoding='utf-8') if l_.strip() and not l_.startswith('#')]
    print('LOG phrases', len(PHR), flush=True)
    rt = random.Random(cfg.get('frag_seed', 31))
    def track_empty(name, loc):
        e = bpy.data.objects.new(name, None); scn.collection.objects.link(e); e.location = loc
        c = e.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
        return e
    def gl_child(par, ch, size, col, emit, lx):
        m = T.text_material('frag', col, emit); o = C.text_mesh(ch, font, size=size, loc=(0, 0, 0), extrude=0.0); o.data.materials.append(m)
        o.parent = par; o.location = Vector((lx, 0, 0)); o.rotation_euler = (0, 0, 0)
        return o, m
    GRAY = (0.60, 0.62, 0.68, 1); GRAY_D = (0.40, 0.41, 0.47, 1)
    BODY_C = Vector((HDW.x, HDW.y, 0)); FRONT = Vector((0, -1, 0))
    NF = cfg.get('n_frag', 22); FS = cfg.get('frag_size', 0.85)
    T_R0, T_R1 = 79.2, 88.6            # 彩りが立ち上る時間：はじめはまばら、だんだん増えて囲む
    nfr = 0
    for i in range(NF):
        for _try in range(40):
            th = rt.uniform(0, 2 * math.pi); r = rt.uniform(8.5, 30.0); z = rt.uniform(5.0, 25.0)
            dxy = Vector((math.cos(th), math.sin(th), 0))
            if dxy.dot(FRONT) > 0.75 and r < 17: continue          # 正面の近く（顔とカメラの間）は空ける
            Pc = BODY_C + dxy * r + Vector((0, 0, z))
            def _infront(sh):
                v_ = Pc - sh['p']; dz_ = v_.dot(sh['fwd'])
                if not (0 < dz_ < 1.0 * (sh['focus'] - sh['p']).dot(sh['fwd'])): return False
                return abs(v_.dot(sh['right'])) < dz_ * (18 / sh['lens'] + 0.25 + abs(sh['sx']) * 36 / sh['lens'])      # 画角の中（少し広め）
            if any(_infront(sh) for sh in SHOTS): continue      # カメラと被写体の間（手前の大きなぼけ）には置かない
            break
        P = BODY_C + dxy * r + Vector((0, 0, z))
        txt = rt.choice(PHR); txt = ''.join(c_ for c_ in txt if c_.strip() and c_ not in '、。,.・…「」『』!?！？/／')
        if len(txt) > 7: k_ = rt.randint(0, len(txt) - 5); txt = txt[k_:k_ + rt.randint(4, 7)]      # 句の一部の長さ
        sz = FS * rt.uniform(0.85, 1.15)
        G = track_empty('fragG', P)
        ph = rt.uniform(0, 2 * math.pi); wb = rt.uniform(0.12, 0.22)
        for k in range(0, int((SHOW1 + 4 - G0) / 12) + 2):          # 句ごとのゆっくりした浮き沈み
            g_ = G0 + k * 12; tt = gt(g_)
            G.location = P + Vector((0.25 * math.sin(2 * math.pi * wb * 0.7 * tt + ph), 0.25 * math.cos(2 * math.pi * wb * 0.5 * tt + ph), 0.35 * math.sin(2 * math.pi * wb * tt + ph)))
            G.keyframe_insert('location', frame=max(1, gf(g_)))
        n_c = len(txt); xs = [(j - (n_c - 1) / 2) * sz * 1.08 + rt.uniform(-0.12, 0.12) * sz for j in range(n_c)]
        for j, ch in enumerate(txt):
            o, m = gl_child(G, ch, sz * rt.uniform(0.92, 1.08), GRAY, cfg.get('frag_emit', 0.55), xs[j]); yb = rt.uniform(-0.35, 0.35)        # 句ごと・字ごとに少し向きを振る（壁の字に見せない）
            o.location.y = rt.uniform(-0.18, 0.18) * sz - j * 0.06 * sz
            rv = m.node_tree.nodes['reveal'].outputs[0]; rv.default_value = 1.0
            pj = ph + j * 0.8 + rt.uniform(-0.3, 0.3); ax_ = rt.uniform(0.18, 0.32); ay_ = rt.uniform(0.18, 0.32); wj = rt.uniform(0.22, 0.38)
            for k in range(0, int((SHOW1 + 4 - G0) / 8) + 2):         # 1 字ずつ、ひらひら（句全体を一つの動きにしない）
                g_ = G0 + k * 8; tt = gt(g_)
                o.rotation_euler = (ax_ * math.sin(2 * math.pi * wj * tt + pj), yb + ay_ * math.sin(2 * math.pi * wj * 0.7 * tt + pj * 1.3), 0.12 * math.sin(2 * math.pi * wj * 0.5 * tt + pj))
                o.location.z = 0.10 * sz * math.sin(2 * math.pi * wj * 1.2 * tt + pj)
                o.keyframe_insert('rotation_euler', frame=max(1, gf(g_))); o.keyframe_insert('location', frame=max(1, gf(g_)))
            # 彩りが立ち上る：この字の色のついた写しが、1 字ずつ上へ。元の字は色が抜けて沈む
            near_front = (dxy.dot(FRONT) > 0.3) and r < 20
            ts = T_R0 + (T_R1 - T_R0) * (rt.random() ** (0.55 if near_front else 0.85))
            for w_ in range(1 + (rt.random() < cfg.get('rise2_p', 0.5))):
              if w_: ts = min(T_R1 + 0.4, ts + rt.uniform(1.5, 4.0))         # 2 度目の彩り（だんだん光に囲まれていく）
              if True:
                cc = rt.choice(RISE_COLS); dur = rt.uniform(3.6, 5.6); h = rt.uniform(7.0, 16.0)
                wpos = P + Vector((0, 0, 0)); E = track_empty('riseE', wpos)
                o2, m2 = gl_child(E, ch, sz * cfg.get('rise_k', 1.3), cc, 1.8, 0.0)
                rv2 = m2.node_tree.nodes['reveal'].outputs[0]; em2 = m2.node_tree.nodes['emit'].outputs[0]
                for t_, v_ in ((ts - 0.05, 0.0), (ts + 0.15, 1.0), (ts + dur * 0.6, 1.0), (ts + dur, 0.0)): rv2.default_value = v_; rv2.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
                for t_, v_ in ((ts, 1.2), (ts + 0.6, 2.6), (ts + dur * 0.6, 1.9), (ts + dur, 0.9)): em2.default_value = v_; em2.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
                E['ofs_x'] = xs[j]
                # 写しの出発点：句の中のこの字のあたり（カメラにより左右が変わるので、句の中心から少し上へ散らす）
                d0 = Vector((rt.uniform(-0.6, 0.6) * sz * n_c * 0.5, rt.uniform(-0.6, 0.6) * sz * n_c * 0.5, 0))
                E.location = P + d0; E.keyframe_insert('location', frame=max(1, clk.f(ts)))
                E.location = P + d0 + Vector((rt.uniform(-1.2, 1.2), rt.uniform(-1.2, 1.2), h)); E.keyframe_insert('location', frame=max(1, clk.f(ts + dur)))
                C.ease(E, 'out'); nfr += 1
                cn = m.node_tree.nodes['col'].outputs[0]; en = m.node_tree.nodes['emit'].outputs[0]
                for t_, c_v, e_v in (((ts, GRAY, cfg.get('frag_emit', 0.55)), (ts + 0.8, GRAY_D, 0.30)) if not w_ else ()): cn.default_value = c_v; cn.keyframe_insert('default_value', frame=max(1, clk.f(t_))); en.default_value = e_v; en.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
    print('LOG talk2 rising', nfr, flush=True)

def halo_plane(name, loc, col, face):
    hm = bpy.data.materials.new(name); hm.surface_render_method = 'BLENDED'; nt = hm.node_tree; N = nt.nodes; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); em_ = N.new('ShaderNodeEmission'); em_.inputs['Color'].default_value = col
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); grad = N.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'
    tc = N.new('ShaderNodeTexCoord'); pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2
    amt = N.new('ShaderNodeMath'); amt.operation = 'MULTIPLY'; amt.name = 'amt'; amt.inputs[1].default_value = 0.0
    nt.links.new(tc.outputs['Object'], grad.inputs[0]); nt.links.new(grad.outputs['Fac'], pw.inputs[0])
    nt.links.new(pw.outputs[0], amt.inputs[0]); nt.links.new(amt.outputs[0], mx.inputs['Fac'])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em_.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=tuple(loc)); hal = bpy.context.object; hal.data.materials.append(hm)
    hal.rotation_euler = (Vector(face) - Vector(loc)).normalized().to_track_quat('Z', 'Y').to_euler()
    return hal, amt, em_

# ================= 11-27 words_v4（作者 11-27「これでよい」＝docs/design_words_bm2b_1127.md 設計 v4＋v3 の材質）：宙に浮かぶ句の置き方 =================
# 見本（tools/r1080/words_mock_v4_part_1127.py の loose_v4・compose_v4）と同じ決まりを、画面の座標（1920x1080、左上原点、y 下向き、角度は見た目の反時計回り）で決めてから 3D へ置く。
#   句は前の曲の歌詞の行を丸ごと（行の頭が助詞・活用の続きの行は使わない）。読める句（mid）は曲げ・波を控えめ、離れる字なし。
#   句の向きは mid ±35°、ほかは ±50°（4 分の 1 は 50〜72°）、ほかの句と 6° 以上違える。行・列に揃えない。半分は置いた句の横に寄り添う。字が守る枠・ほかの句の字に重なれば置き直す。
#   材質（v3）：字ごとに発光 ±12% と向きによる明るさ、Facing で斜めの字を少し暗く、不透明度 0.9〜0.98。透過の方式は cfg words_v4.method（'DITHERED'＝今と同じ／'BLENDED'）。
WV4 = cfg.get('words_v4')
def _v4_phrases():
    rows = [l_.strip() for l_ in open(os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'), encoding='utf-8') if l_.strip() and not l_.startswith('#')]
    return [p_ for p_ in rows if all(('ぁ' <= c_ <= 'ヿ') or ('一' <= c_ <= '鿿') or c_ in '々ー' for c_ in p_) and p_[0] not in 'でがにをはとものてたらずしんっゃゅょぁぃぅぇぉーるれりくけ']
V4_PART = set('はがをにのでともへやて')
V4_LAYER = dict(lit=((50, 60), (1.0, 1.1)),      # b5 の灯る句はピントの面の近く（1080b は 1.15〜1.5 倍の奥でぼけて読めなかった）
                near=((110, 150), (0.45, 0.6)), mid=((48, 64), (0.95, 1.08)), far=((28, 38), (1.8, 2.4)))      # (字の大きさ px, 奥行きの比)
def v4_phrase_geom(txt, size, ang0, rr, readable):
    n = len(txt); k1 = rr.choice([-1, 1]) * rr.uniform(0.25, 0.7); k2 = rr.uniform(-0.35, 0.35); ph = rr.uniform(0, 6.28); WV = 1.0
    if readable: k1 = rr.choice([-1, 1]) * rr.uniform(0.12, 0.35); k2 = rr.uniform(-0.15, 0.15); WV = 0.6
    adv = [size * ((rr.uniform(1.25, 1.45) if readable else rr.uniform(1.38, 1.7)) if ch in V4_PART else (rr.uniform(1.05, 1.15) if readable else rr.uniform(1.08, 1.28))) * (0.95 if 'ぁ' <= ch <= 'ゖ' else 1.03) for ch in txt]
    L = sum(adv[:-1]) or 1.0; pos = []; px = py = s_ = 0.0
    for j in range(n):
        t = s_ / L; th = math.radians(ang0) + k1 * (t - 0.5) + k2 * math.sin(2 * math.pi * t + ph); pos.append((px, py, th))
        if j < n - 1: px += math.cos(th) * adv[j]; py -= math.sin(th) * adv[j]; s_ += adv[j]
    cx = sum(p_[0] for p_ in pos) / n; cy = sum(p_[1] for p_ in pos) / n
    w1, w2 = rr.uniform(0, 6.28), rr.uniform(0, 6.28); rp = 0.0; yp = 0.0; drift = set()
    if n >= 4 and not readable and rr.random() < 0.5:
        k = rr.choice([1, 2]); drift = set(range(k)) if rr.random() < 0.5 else set(range(n - k, n))
    out = []
    for j, ch in enumerate(txt):
        x, y, th = pos[j]; u = j / max(1, n - 1)
        off = WV * size * (0.28 * math.sin(2.4 * u * math.pi + w1) + 0.12 * math.sin(5.1 * u * math.pi + w2)) + rr.gauss(0, 0.12) * size
        if j in drift: off += rr.choice([-1, 1]) * rr.uniform(0.5, 1.1) * size; x += math.cos(th) * rr.uniform(0.2, 0.6) * size * (1 if j > n / 2 else -1)
        x += math.sin(th) * off; y += math.cos(th) * off
        dz = rr.uniform(-0.6, 0.6)
        rot = math.degrees(th) + max(-14, min(14, 0.5 * rp + rr.gauss(0, 8))) + (rr.uniform(-20, 20) if j in drift else 0); rp = rot - math.degrees(th)
        yaw = 0.5 * yp + rr.gauss(0, 12); yp = yaw; pit = rr.gauss(0, 10)
        out.append(dict(ch=ch, x=x - cx, y=y - cy, s=size * (1 + 0.15 * dz), dz=dz, rot=rot, yaw=yaw, pit=pit,
                        shade=max(0.8, min(1.15, 1 + 0.004 * (yaw * 0.8 - pit * 0.6) + rr.gauss(0, 0.04))), alpha=rr.uniform(0.9, 0.98)))
    return out
def v4_layout(plan, keep, seed, PH_):
    rr = random.Random(seed); placed = []; allg = []; used = set(); res = []
    def ang_of(layer):
        if layer in ('mid', 'lit'): return rr.uniform(-35, 35)
        return rr.uniform(-50, 50) if rr.random() < 0.75 else rr.choice([-1, 1]) * rr.uniform(50, 72)
    for layer, (cx, cy), (sx, sy) in sorted(plan, key=lambda p_: ['far', 'lit', 'mid', 'near'].index(p_[0])):
        (s0, s1), _dk = V4_LAYER[layer]; best = None
        for it in range(700):
            txt = rr.choice([p_ for p_ in PH_ if (4 <= len(p_) <= 8 if layer != 'far' else 5 <= len(p_) <= 10) and p_ not in used])
            size = rr.uniform(s0, s1); ang = ang_of(layer); gs = v4_phrase_geom(txt, size, ang, rr, layer in ('mid', 'lit'))
            if placed and rr.random() < 0.45:
                q = rr.choice(placed); a_ = rr.uniform(0, 6.28); dd = rr.uniform(120, 260); px, py = q[0] + math.cos(a_) * dd, q[1] + math.sin(a_) * dd * 0.6
            else:
                sp_ = rr.choice([0.6, 1.0, 2.0]); px, py = cx + rr.gauss(0, sx * 1.5 * sp_), cy + rr.gauss(0, sy * 1.5 * sp_)
            gl = [(px + g_['x'], py + g_['y'], g_['s']) for g_ in gs]
            if layer != 'near' and any(not (sz * 0.5 < x < 1920 - sz * 0.5 and sz * 0.5 < y < 1080 - sz * 0.5) for x, y, sz in gl): continue      # 設計 v4：画の端で句を切らない（手前の大ぼけは切れてよい）
            if any(k[0] - sz * 0.4 < x < k[2] + sz * 0.4 and k[1] - sz * 0.4 < y < k[3] + sz * 0.4 for x, y, sz in gl for k in keep): continue
            gap = rr.uniform(0.05, 0.4) if rr.random() < 0.5 else rr.uniform(1.0, 2.5)
            if layer != 'near' and any(math.hypot(x - a, y - b) < (sz + sb) * 0.55 + gap * size for x, y, sz in gl for a, b, sb in allg): continue
            if it < 500 and any(abs(ang - q[2]) < 6 for q in placed): continue
            if it < 450 and (any(abs(py - q[1]) < 30 and abs(px - q[0]) < 800 for q in placed) or any(abs(px - q[0]) < 30 and abs(py - q[1]) < 500 for q in placed)): continue
            best = (txt, gs, px, py, ang, gl); break
        if best is None: continue
        txt, gs, px, py, ang, gl = best; used.add(txt); placed.append((px, py, ang)); allg += gl
        res.append(dict(layer=layer, txt=txt, cx=px, cy=py, g=gs, dk=rr.uniform(*_dk)))
    return res
def v4_mat(m, g_, method):
    """v3 の材質：字ごとの発光（向きによる明るさ×乱数）、Facing で斜めの字を少し暗く、不透明度を reveal に掛ける"""
    nt = m.node_tree; N = nt.nodes; Ln = nt.links; es = N['emit']; es.outputs[0].default_value *= g_['shade'] * random.Random(ord(g_['ch'][0]) * 31 + int(abs(g_['x']) * 7)).uniform(0.88, 1.12)
    em = [n_ for n_ in N if n_.type == 'EMISSION'][0]; mix = [n_ for n_ in N if n_.type == 'MIX_SHADER'][0]
    lw = N.new('ShaderNodeLayerWeight'); mf = N.new('ShaderNodeMath'); mf.operation = 'MULTIPLY_ADD'; mf.inputs[1].default_value = -0.35; mf.inputs[2].default_value = 1.0
    Ln.new(lw.outputs['Facing'], mf.inputs[0]); ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; Ln.new(es.outputs[0], ms.inputs[0]); Ln.new(mf.outputs[0], ms.inputs[1]); Ln.new(ms.outputs[0], em.inputs['Strength'])
    ma = N.new('ShaderNodeMath'); ma.operation = 'MULTIPLY'; ma.inputs[1].default_value = g_['alpha']; Ln.new(N['reveal'].outputs[0], ma.inputs[0]); Ln.new(ma.outputs[0], mix.inputs['Fac'])
    m.surface_render_method = method
def v4_place(c, ph, ds, scrf, make, layer_dk=None):
    """ph の字を 3D へ：画面 (x,y)→(u,v)、奥行き d＝ds×dk（字ごとに ±dz×字の大きさ×2 だけ前後）、大きさ＝px/1920×画の幅。face はカメラ、面内の向き・横縦の向きを付ける。make(ch, size, P, g)→(o, m)"""
    d = ds * ph['dk']; wd = d * 36 / c['lens']; objs = []
    for g_ in ph['g']:
        u = (ph['cx'] + g_['x']) / 1920; v = 1 - (ph['cy'] + g_['y']) / 1080; szw = g_['s'] / 1920 * wd
        P = scrf(c, u, v, d) + c['fwd'] * (g_['dz'] * szw * 2)
        o, m = make(g_['ch'], szw, P, g_)
        o.rotation_euler.rotate_axis('Z', math.radians(g_['rot'])); o.rotation_euler.rotate_axis('Y', math.radians(g_['yaw'])); o.rotation_euler.rotate_axis('X', math.radians(g_['pit']))
        objs.append((o, m, P, szw))
    return objs

if SEQ == 'talk3':
    # 彩り（docs/plan_v7.md §1）：字の形をした琥珀の色の層。字（前の曲の歌詞の句）は灰色のままその場に残り、色の層だけが剥がれて昇る。体・手からは出さない
    PHR3 = [''.join(c_ for c_ in l_.strip() if c_.strip() and c_ not in '、。,.・…「」『』!?！？/／') for l_ in open(os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'), encoding='utf-8')
            if l_.strip() and not l_.startswith('#')]
    PHR3 = [p_ for p_ in PHR3 if len(p_) >= 4]
    r3 = random.Random(cfg.get('frag_seed', 33))
    GRAY3 = (0.58, 0.60, 0.66, 1)
    def amb():
        x = r3.random(); return (1.0, 0.60, 0.24, 1) if x < 0.70 else ((1.0, 0.40, 0.20, 1) if x < 0.85 else (1.0, 0.84, 0.52, 1))     # 琥珀を主に、朱と淡い金を少し
    def cam_of(sh, u=0.0):
        p, t = cam_pos(sh, u); f_ = (t - p).normalized(); r_ = f_.cross(Vector((0, 0, 1))).normalized(); return dict(p=p, fwd=f_, right=r_, up=r_.cross(f_).normalized(), sx=sh['sx'], sy=sh['sy'], lens=sh['lens'])
    def scr3(c, u, v, d):
        wd = d * 36 / c['lens']; hh = wd * 9 / 16
        return c['p'] + c['fwd'] * d + c['right'] * ((u - 0.5 + c['sx']) * wd) + c['up'] * ((v - 0.5) * hh + c['sy'] * wd)
    def uv3(c, P):
        v_ = P - c['p']; d = v_.dot(c['fwd']); wd = d * 36 / c['lens']; hh = wd * 9 / 16
        return v_.dot(c['right']) / wd + 0.5 - c['sx'], (v_.dot(c['up']) - c['sy'] * wd) / hh + 0.5, d
    def frag3():
        t_ = r3.choice(PHR3)
        if len(t_) > 7: k_ = r3.randint(0, len(t_) - 5); t_ = t_[k_:k_ + r3.randint(4, 7)]
        return t_
    def keyv(sock, keys, frame_of):
        for t_, v_ in keys: sock.default_value = v_; sock.keyframe_insert('default_value', frame=max(1, frame_of(t_)))
    n_layer = [0]
    WARMG = (0.68, 0.63, 0.56, 1)            # 剥がれる前の字：少し暖色の灰
    def dimg(c_): return (c_[0] * 0.62, c_[1] * 0.66, c_[2] * 0.76, 1)       # 剥がれた瞬間：3 割暗い灰へ
    def in_boxes(u, v, boxes): return any(a <= u <= b and c_ <= v <= d_ for a, b, c_, d_ in boxes)
    def foil_keys(o2, m2, ts, dur, P0_, P1_, peak=0.6):
        """箔（conte_v6_fix §1）：不透明度 peak→0、昇るにつれ 1.15 倍に広がり ±15° めくれる"""
        keyv(m2.node_tree.nodes['reveal'].outputs[0], [(ts - 0.04, peak if o2.get('lit') else 0.0), (ts + 0.12, peak), (ts + dur, 0.0)], clk.f)
        o2.location = P0_; o2.keyframe_insert('location', frame=max(1, clk.f(ts))); o2.location = P1_; o2.keyframe_insert('location', frame=max(1, clk.f(ts + dur)))
        o2.scale = (1, 1, 1); o2.keyframe_insert('scale', frame=max(1, clk.f(ts))); o2.scale = (1.15,) * 3; o2.keyframe_insert('scale', frame=max(1, clk.f(ts + dur)))
        o2.keyframe_insert('rotation_euler', frame=max(1, clk.f(ts)))
        o2.rotation_euler.rotate_axis('X', math.radians(r3.uniform(-15, 15))); o2.rotation_euler.rotate_axis('Y', math.radians(r3.uniform(-15, 15))); o2.keyframe_insert('rotation_euler', frame=max(1, clk.f(ts + dur)))
        C.ease(o2, 'in')       # 上へ行くほど速い
    def phrase3(sh, c, u, v, d, size, t_lit, peel, show=True, gemit=0.5, lemit=1.5, gcol=None, avoid=(), txt=None, t_in=None):
        """句を 1 字ずつ（読む順にゆるく寄せ、字ごとに少し向きを振る）。t_lit＝色の層（箔）が字の上に灯る秒（None なら層なし）。
        peel(j)→(剥がれる秒, 昇る高さ, かかる秒) か None。剥がれた後の字は 3 割暗い灰で残る。avoid：昇った先がこの画面の枠（歌詞・人物）に入らないよう高さを詰める"""
        size = size * OV.get('sand_k', 0.6)      # 11-15 作者「読めることよりは砂の動きが優先」：句は小さく砂のように（ゆるい寄りは残す）
        txt = txt or frag3(); wd = d * 36 / c['lens']; hh = wd * 9 / 16; up = Vector((0, 0, 1))
        gc = gcol or (WARMG if t_lit is not None else GRAY3)
        for j, ch in enumerate(txt):
            uj = u + j * size * 1.10 / wd + r3.uniform(-0.12, 0.12) * size / wd; vj = v - j * 0.08 * size / hh + r3.uniform(-0.2, 0.2) * size / hh
            P = scr3(c, uj, vj, d); szj = size * r3.uniform(0.92, 1.08)
            o, m = glyph(ch, szj, P, gc, gemit, name='frag3', face=c['p'])
            o.rotation_euler.rotate_axis('X', r3.uniform(-0.3, 0.3)); o.rotation_euler.rotate_axis('Y', r3.uniform(-0.35, 0.35)); o.rotation_euler.rotate_axis('Z', r3.uniform(-0.15, 0.15))
            if show: show_only(o, sh['ga'], sh['gb'])
            if t_in is not None: keyv(m.node_tree.nodes['reveal'].outputs[0], [(t_in, 0.0), (t_in + 0.35, 1.0)], clk.f)
            if t_lit is None: continue
            P2 = P - c['fwd'] * (0.04 * size)
            o2, m2 = glyph(ch, szj, P2, amb(), lemit, reveal=0.0, name='iro3', face=c['p']); o2.rotation_euler = o.rotation_euler.copy()
            keyv(m2.node_tree.nodes['reveal'].outputs[0], [(t_lit - 0.05, 0.0), (t_lit + 0.30, 0.6)], clk.f)
            pk = peel(j) if peel else None
            if pk:
                ts, h, dur = pk
                P1_ = P2 + up * h + c['right'] * r3.uniform(-0.2, 0.2) * h
                for _k in range(6):
                    uu, vv, _ = uv3(c, P1_)
                    if not in_boxes(uu, vv, avoid): break
                    h *= 0.6; P1_ = P2 + up * h
                o2['lit'] = True; foil_keys(o2, m2, ts, dur, P2, P1_)
                cn = m.node_tree.nodes['col'].outputs[0]
                for t_, c_v in ((ts, gc), (ts + 0.12, dimg(gc))): cn.default_value = c_v; cn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            if show: show_only(o2, sh['ga'], sh['gb'])
            n_layer[0] += 1
    def rising3(sh, c, P0_, P1_, ts, dur, size, emit=1.6, show=True, peak=0.6):
        """剥がれた箔だけ（出どころの字は画の外）。P0_ → P1_ へ昇って消える"""
        o2, m2 = glyph(r3.choice(''.join(PHR3[:200])), size, P0_, amb(), emit, reveal=0.0, name='iro3r', face=c['p'])
        foil_keys(o2, m2, ts, dur, P0_, P1_, peak)
        if show: show_only(o2, sh['ga'], sh['gb'])
    SH3 = {s_['name']: s_ for s_ in SHOTS}
    LYB1 = (0.60, 1.02, 0.78, 1.02)           # B1-2 の歌詞（右上）
    LYB2 = (0.64, 1.02, 0.54, 0.94)           # B2-1 の歌詞（右の中段＝2 版目の位置）
    def free(u, v, boxes): return not in_boxes(u, v, boxes)
    # ---- d1：灯った「言」。頭の 6〜8 コマは touch の終わりの画（周りの小さな灰の字）。78.8 から T.B しつつ、周りの句（3〜4、暗く小さく、読めるのは 1〜2）に箔が灯る
    # fix3-1〜3：78.5 は fr_touch_fl の最後のコマと同じ画（「彩」の位置・大きさ・向き・色・光の輪、t4 のカメラ、周りの降る灰の字＝touch と同じ乱数で作り直す）。
    # 78.83〜79.23 の 0.4 秒で、周りの字・光の色・背景・露出を talk3 へ混ぜ、字を画の中心へ寄せながら T.B
    sh = SH3['d1']; c0 = cam_of(sh, 0.0); c1 = cam_of(sh, 1.0)
    TB0_, TB1_ = 78.83, 79.23
    def sstep(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
    PM = c0['p']                                 # = touch t2・t4 のカメラ（p_main）
    ROT_T = (PM - GP0).normalized().to_track_quat('Z', 'Y').to_euler()        # touch の rot0（字の向き）
    WARM_T = (1.0, 0.62, 0.30, 1)
    g_, wm_ = glyph(TCH, GLYPH_SIZE, GPL, WARM_T, 2.3, name='touched', face=PM)
    g_.rotation_euler = ROT_T; g_.rotation_euler.rotate_axis('X', 0.0); g_.rotation_euler.rotate_axis('Y', -0.04); g_.rotation_euler.rotate_axis('Z', -0.08)     # touch の SHOW1+2 のキー
    g_.location = GPL; g_.keyframe_insert('location', frame=gf(SHOW0)); g_.location = GLD; g_.keyframe_insert('location', frame=gf(G_D2)); lin(g_)
    bpy.context.view_layer.update()
    hal, amt, _ = halo_plane('halo3', GPL - (PM - GPL).normalized() * 0.06, WARM_T, PM)
    hal.parent = g_; hal.matrix_parent_inverse = g_.matrix_world.inverted(); hal.scale = (1.2,) * 3; amt.inputs[1].default_value = 0.27      # touch の終わり（scale 1.2・0.27）
    if OTS:       # 肩越しの試し：「彩」は灯ったまま浮き続け、肩越しのショットでも見せる（そのカメラへ向け直す。裏から写さない）
        for g2 in range(G_D2, G_D5 + 1, 6): g_.location = gl_at(g2); g_.keyframe_insert('location', frame=gf(g2))
        lin(g_)
        R0_ = g_.rotation_euler.copy(); vis = [(SHOW0, G_D2)]
        g_.keyframe_insert('rotation_euler', frame=gf(SHOW0))
        for s_ in SHOTS:
            if s_['name'] not in OTS: continue
            gm = (s_['ga'] + s_['gb']) // 2; cp_ = cam_pos(s_, 0.5)[0]
            g_.rotation_euler = (cp_ - gl_at(gm)).normalized().to_track_quat('Z', 'Y').to_euler(); g_.rotation_euler.rotate_axis('Y', -0.04); g_.rotation_euler.rotate_axis('Z', -0.08)
            g_.keyframe_insert('rotation_euler', frame=gf(s_['ga'])); g_.rotation_euler = R0_; g_.keyframe_insert('rotation_euler', frame=gf(s_['gb']))
            vis.append((s_['ga'], s_['gb']))
        for fc in C.fcurves(g_):
            if fc.data_path == 'rotation_euler':
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
        for o_ in (g_, hal):
            o_.hide_render = True; o_.keyframe_insert('hide_render', frame=1)
            for a_, b_ in vis:
                o_.hide_render = False; o_.keyframe_insert('hide_render', frame=gf(a_)); o_.hide_render = True; o_.keyframe_insert('hide_render', frame=gf(b_))
    else:
        show_only(g_, SHOW0, G_D2); show_only(hal, SHOW0, G_D2)
    # 周りの灰の字：touch（over flutter）の t4 の降る字 14 と、木の葉の揺れで落ちる近くの字を、touch と同じ乱数の並びで作り直して続きを動かす
    def touch_ghosts():
        rq = random.Random(cfg.get('seed', 4)); SH_Rt = at_pose('TT', lambda: MW @ pb['腕.R'].head)
        def tsh(name, ga, gb, tgt, az, el, dist, lens, nfall):
            d_ = dict(tgt=Vector(tgt), tgt1=Vector(tgt), az=az, el=el, dist=dist, dist1=dist); p0, t0_ = cam_pos(d_, 0.0); fw = (t0_ - p0).normalized()
            return dict(name=name, ga=ga, gb=gb, dist=dist, lens=lens, nfall=nfall, p=p0, fwd=fw, right=fw.cross(Vector((0, 0, 1))).normalized())
        S0t, S1t = tg(71.0), tg(78.5)
        TS = [tsh('t1', S0t, tg(72.647) - 1, C_T + Vector((0, 0, 0.5)), -80, 6, 16.0, 85, 30), tsh('t2', tg(72.647) - 1, tg(74.1176), C_T, -80, 8, 9.6, 85, 14),
              tsh('t2b', tg(74.1176), tg(75.8824) - 1, C_T.lerp(GP0, 0.3) + Vector((0, 0, 0.22)), -68, 4, 7.8, 85, 10),
              tsh('t3', tg(75.8824) - 1, tg(77.6), Vector((SH_Rt.x, (SH_Rt.y + GP0.y) / 2, 15.45)), -110, 3, 18.5, 40, 24), tsh('t4', tg(77.6), S1t + 2, C_T, -80, 8, 9.6, 85, 14)]
        objs = []
        for s_ in TS:
            L_ = gt(s_['gb'] - s_['ga']) + 0.5
            for i in range(s_['nfall']):
                d = rq.uniform(s_['dist'] * 1.2, s_['dist'] * 1.2 + 34) if s_['lens'] < 70 else rq.uniform(s_['dist'] * 1.6, s_['dist'] * 1.6 + 36)
                c0_ = s_['p'] + s_['fwd'] * d
                off = s_['right'] * rq.uniform(-0.62, 0.62) * d * (36 / s_['lens']) * 0.9 + Vector((0, 0, rq.uniform(-0.45, 0.6) * d * (36 / s_['lens']) * 0.6))
                ch = rq.choice(CHARS); sz = rq.uniform(0.3, 0.55); sp = rq.uniform(0.5, 0.9) * (d / 20) * (0.6 if s_['lens'] >= 70 else 1.0); x0 = c0_ + off
                xa = x0 + Vector((0, 0, sp * L_ * 0.5)); xb = x0 - Vector((0, 0, sp * L_ * 0.5)) + s_['right'] * rq.uniform(-0.3, 0.3) * sp * L_ * 0.3
                if s_['name'] != 't4': continue
                o_, m_ = glyph(ch, sz, x0, fm_col, 0.5, name='near3', face=s_['p'])
                for g2 in (SHOW0, tg(79.4)):
                    u_ = (g2 - s_['ga']) / (s_['gb'] - s_['ga']); o_.location = xa.lerp(xb, u_); o_.keyframe_insert('location', frame=gf(g2))
                lin(o_); objs.append(m_); show_only(o_, SHOW0, G_D2)
        PMt = TS[1]['p']; ax_d = (PMt - GP0).normalized(); A_ = OV.get('fl_amp', 0.85) * GLYPH_SIZE; V_ = OV.get('fl_v', 1.8); G_T = 1758
        rf = random.Random(71); NEAR_ = tuple((rf.uniform(-3.8, 3.8), rf.uniform(-2.5, 11.5), rf.uniform(0.6, 3.2), rf.uniform(0.6, 0.9)) for _ in range(16))
        NEAR_ = tuple(n for n in NEAR_ if not (abs(n[0]) < 1.0 and -1.5 < n[1] < 3.0))
        for (dx, dz, dd, sz) in NEAR_:
            b_ = GP0 + CR * dx + Vector((0, 0, dz)) - (PMt - GP0).normalized() * dd
            o_, m_ = glyph(rq.choice(CHARS), sz, b_, fm_col, 0.5, name='near3', face=PMt); rq.uniform(0.85, 1.15); r_ = o_.rotation_euler.copy()
            vv = V_ * rq.uniform(0.75, 1.2); ww = 2 * math.pi / rq.uniform(0.85, 1.25); aa = A_ * rq.uniform(0.75, 1.15); ph = rq.uniform(0, 6.28)
            for g2 in range(SHOW0, tg(79.4) + 1):
                tt = (g2 - G_T) / FPS; th = ww * tt + ph
                if OV.get('fl_straight'):
                    dr_, sp_ = straight_k(vv, ph); o_.location = b_ + Vector((0, 0, -vv * tt)) + CR * (dr_ * tt); o_.rotation_euler = r_; o_.rotation_euler.rotate_axis('Z', sp_ * tt)
                    o_.keyframe_insert('location', frame=gf(g2)); o_.keyframe_insert('rotation_euler', frame=gf(g2)); continue
                o_.location = b_ + Vector((0, 0, -vv * tt - 0.16 * GLYPH_SIZE * math.cos(2 * th))) - CR * aa * math.sin(th) + ax_d * 0.25 * GLYPH_SIZE * math.sin(0.8 * ww * tt + ph); o_.rotation_euler = r_
                o_.rotation_euler.rotate_axis('Y', 0.30 * math.sin(th + 0.4)); o_.rotation_euler.rotate_axis('X', 0.27 * math.cos(th)); o_.rotation_euler.rotate_axis('Z', 0.28 * math.cos(th) + 0.15 * tt)
                o_.keyframe_insert('location', frame=gf(g2)); o_.keyframe_insert('rotation_euler', frame=gf(g2))
            objs.append(m_); show_only(o_, SHOW0, G_D2)
        for m_ in objs: keyv(m_.node_tree.nodes['reveal'].outputs[0], [(TB0_, 1.0), (TB1_, 0.0)], clk.f)
        print('LOG d1 touch ghosts', len(objs), 'cam diff', round((TS[4]['p'] - PM).length, 4), flush=True)
    touch_ghosts()
    # カメラ：毎コマ。78.75 まで t4 のまま → 字を画面の中心へ寄せながら T.B（距離 9.6→15）。ピントは字、F2.8 → 79.1 から F0.3（周りの句をピントの外へ）
    ug0, vg0, _ = uv3(c0, GPL)
    cdd = cam.data
    for g2 in range(SHOW0, G_D2):
        t_ = gt(g2); MV_ = OV.get('d1_move', (78.55, 79.15)); a_ = sstep((t_ - MV_[0]) / (MV_[1] - MV_[0])); b_ = sstep((t_ - MV_[0]) / (80.30 - MV_[0]))      # 2 周目：寄せを早めて 79.0 に降りてくる歌詞「ららららら」から外す
        gl = GPL.lerp(GLD, (g2 - SHOW0) / (G_D2 - SHOW0)); d_ = 9.6 + (D1E - 9.6) * b_
        tq = d1_tgt(gl, d_, ug0 + (UGE - ug0) * a_, vg0 + (VGE - vg0) * a_) if a_ > 0 else C_T
        p_ = tq + DIR1 * d_; cam.location = p_; cam.rotation_euler = (tq - p_).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert('location', frame=gf(g2)); cam.keyframe_insert('rotation_euler', frame=gf(g2))
        cdd.dof.focus_distance = (GP0 - p_).length * (1 - a_) + (gl - p_).dot(F1_) * a_; cdd.dof.keyframe_insert('focus_distance', frame=gf(g2))
        cdd.dof.aperture_fstop = 2.8 + (OV.get('d1_f2', 0.3) - 2.8) * sstep((t_ - 78.8) / 0.3); cdd.dof.keyframe_insert('aperture_fstop', frame=gf(g2))
    lin(cam); lin(cam.data)
    ug, vg, dg = uv3(c1, GLD); fu, fv, _ = uv3(c1, TIP0)
    print('LOG d1 彩 uv(head)', round(ug0, 3), round(vg0, 3), 'uv(tail)', round(ug, 2), round(vg, 2), 'tip uv(tail)', round(fu, 2), round(fv, 2), flush=True)
    wd1 = dg * 36 / c1['lens']; S60 = 0.034 * wd1          # 歌詞の 6 割（960 幅で 33px）
    WV2 = cfg.get('words_v2')
    if WV2 or WV4: _W0 = set(o_.name for o_ in bpy.data.objects)      # words_v2：d1〜d3 の句を今の並びで一度作り（乱数 r3 の進みを同じにして d4 以降を変えない）、消して作り直す
    D1P = OV.get('d1_phr', [(0.16, 0.74, 1.05, True), (0.30, 0.20, 1.1, True), (0.06, 0.40, 0.55, False), (0.44, 0.86, 1.9, False)])     # (u, v, 奥行きの比, ピントの面か)
    for k_, (u, v, dk, focal) in enumerate(D1P):
        d = dg * dk; tl = 78.85 + 0.35 * k_
        phrase3(sh, c1, u, v, d, S60 * dk * (1.0 if focal else 0.9), tl, (lambda j, k_=k_: (79.75 + 0.15 * k_ + 0.08 * j, 0.45, 2.2)) if k_ < 2 else None,
                gemit=0.32, lemit=1.1, avoid=(LYB1,), t_in=78.80 + 0.1 * k_)
    # ---- d2：足元。字は膝より上の奥（足首の高さには置かない）。奥の句から箔がもう剥がれて昇っている
    sh = SH3['d2']; c = cam_of(sh); ds = (sh['focus'] - c['p']).dot(c['fwd']); n2 = 0
    for _try in range(300):
        if n2 >= cfg.get('n_d2', 5): break
        u = r3.uniform(0.0, 0.80); v = r3.uniform(0.35, 0.92); d = ds * r3.uniform(1.8, 3.0)
        if not free(u, v, [LYB1]) or scr3(c, u, v, d).z < 6.5: continue
        phrase3(sh, c, u, v, d, r3.uniform(0.022, 0.028) * d * 36 / c['lens'], 79.0, lambda j: (r3.uniform(79.5, 81.0), r3.uniform(2.5, 5.0), r3.uniform(2.4, 3.4)), gemit=0.4, avoid=(LYB1,)); n2 += 1
    # ---- d3：後ろ上から。句は 3 層：手前の大ぼけ／中（ピント、読めるのは 2 句まで）／奥の小。箔が 1 字ずつ剥がれて昇る（歌詞の帯と人物には入れない）
    sh = SH3['d3']; c = cam_of(sh); ds = (sh['focus'] - c['p']).dot(c['fwd']); wd3 = ds * 36 / c['lens']
    BODY3 = (-0.05, 0.30, -0.05, 0.50)
    for (u, v, dk, sk, lit) in OV.get('d3_phr', [(0.40, 0.55, 1.0, 0.040, True), (0.62, 0.28, 1.0, 0.040, True),          # 中：読める 2 句
                                                (0.84, 0.12, 0.40, 0.060, False), (0.30, 0.90, 0.45, 0.055, False),         # 手前：大ぼけ
                                                (0.35, 0.30, 1.9, 0.018, True), (0.75, 0.62, 2.1, 0.017, True), (0.55, 0.80, 2.3, 0.017, True)]):   # 奥：小
        d = ds * dk
        phrase3(sh, c, u, v, d, sk * d * 36 / c['lens'], 79.6 if lit else None, (lambda j: (r3.uniform(80.9, 82.9), r3.uniform(2.0, 4.5), r3.uniform(2.4, 3.4))) if lit else None,
                gemit=0.45 if dk <= 1.0 else 0.22, avoid=(LYB1, BODY3))
    if WV4:
        # ---- words_v4（作者 11-27「これでよい」）：d1〜d3 の句を設計 v4 で置き直す。今の句は一度作ってから消す（乱数 r3 の進みを今と同じにして d4 以降を変えない）
        def _mname(o_): return (o_.material_slots[0].material.name.split('.')[0] if o_.material_slots and o_.material_slots[0].material else '')
        _rm = [o_ for o_ in bpy.data.objects if o_.name not in _W0 and _mname(o_) in ('frag3', 'iro3')]      # 字の名前は材質の名前（物の名前は text_mesh が決める）
        for o_ in _rm: bpy.data.objects.remove(o_, do_unlink=True)
        _r3st = r3.getstate()      # foil_keys が r3 を使うので、後で戻す（d4 以降の乱数を今と同じに）
        PH4 = _v4_phrases(); MTH = WV4.get('method', 'DITHERED'); rp4 = random.Random(WV4.get('seed', 1127) + 3); NV4 = {}
        PLAN4 = {
            'd1': ([(1150, 0, 1920, 470), (560, 380, 1010, 780)],
                   [('mid', (330, 240), (90, 30)), ('mid', (420, 880), (100, 30)), ('far', (180, 340), (80, 50)), ('far', (580, 990), (120, 30)), ('far', (1450, 820), (150, 60)), ('near', (-20, 640), (20, 40))]),
            'd2': ([(0, 0, 780, 1080), (780, 760, 1000, 1080), (1500, 120, 1800, 240), (1170, 260, 1860, 450), (1320, 460, 1500, 620), (990, 440, 1215, 680)],
                   [('mid', (1500, 820), (80, 30)), ('far', (1640, 700), (120, 30)), ('far', (1820, 960), (40, 60)), ('far', (1250, 1000), (80, 30)), ('far', (1150, 60), (100, 20)),
                    ('far', (880, 300), (30, 80)), ('far', (1700, 1060), (80, 10)), ('near', (1900, 560), (20, 60))]),
            'd3': ([(1150, 230, 1920, 620), (0, 420, 380, 1080), (1460, 790, 1700, 920)],
                   [('mid', (720, 560), (80, 30)), ('mid', (1150, 880), (100, 30)), ('near', (520, 200), (60, 30)), ('near', (1840, 1010), (30, 20)),
                    ('far', (900, 330), (140, 40)), ('far', (1050, 140), (120, 30)), ('far', (620, 760), (90, 40)), ('far', (1500, 640), (60, 20)), ('far', (1650, 760), (60, 60)),
                    ('far', (430, 900), (60, 30)), ('far', (980, 1040), (80, 20))])}
        for shn, ts_lit, seed_ in (('d1', 78.85, 401), ('d2', 79.0, 402), ('d3', 79.6, 403)):
            sh = SH3[shn]; c = cam_of(sh, 1.0 if shn == 'd1' else 0.0); ds = (sh['focus'] - c['p']).dot(c['fwd']) if shn != 'd1' else uv3(c, GLD)[2]
            keep, plan = PLAN4[shn]; L4 = v4_layout(plan, keep, seed_ + WV4.get('seed', 1127), PH4); NV4[shn] = [(p_['layer'], p_['txt']) for p_ in L4]
            for k_, ph in enumerate(L4):
                lit = not (shn == 'd3' and ph['layer'] == 'near')            # 今どおり：d3 の手前の大ぼけは灯らない、ほかは灯る
                t_lit = (78.85 + 0.35 * (k_ % 4)) if shn == 'd1' else ts_lit
                gc = WARMG if lit else GRAY3; gemit = (0.32 if shn == 'd1' else (0.4 if shn == 'd2' else (0.45 if ph['layer'] != 'far' else 0.22))) * (0.5 if ph['layer'] == 'near' else 1.0)      # 手前の大ぼけは淡く
                def mk(ch, szw, P, g_, gc=gc, gemit=gemit):
                    o, m = glyph(ch, szw, P, gc, gemit, name='frag3', face=c['p']); v4_mat(m, g_, MTH); return o, m
                for j, (o, m, P, szw) in enumerate(v4_place(c, ph, ds, scr3, mk)):
                    show_only(o, sh['ga'], sh['gb'])
                    if shn == 'd1': keyv(m.node_tree.nodes['reveal'].outputs[0], [(78.80 + 0.1 * k_, 0.0), (78.80 + 0.1 * k_ + 0.35, 1.0)], clk.f)
                    if not lit: continue
                    P2 = P - c['fwd'] * (0.04 * szw)
                    o2, m2 = glyph(ph['g'][j]['ch'], szw, P2, amb(), 1.1 if shn == 'd1' else 1.5, reveal=0.0, name='iro3', face=c['p']); o2.rotation_euler = o.rotation_euler.copy()
                    keyv(m2.node_tree.nodes['reveal'].outputs[0], [(t_lit - 0.05, 0.0), (t_lit + 0.30, 0.6)], clk.f)
                    if shn == 'd1': pk = (79.75 + 0.15 * k_ + 0.08 * j, 0.45, 2.2) if k_ < 3 else None
                    elif shn == 'd2': pk = (rp4.uniform(79.5, 81.0), rp4.uniform(2.5, 5.0), rp4.uniform(2.4, 3.4))
                    else: pk = (rp4.uniform(80.9, 82.9), rp4.uniform(2.0, 4.5), rp4.uniform(2.4, 3.4))
                    if pk:
                        ts, h, dur = pk; up = Vector((0, 0, 1)); P1_ = P2 + up * h + c['right'] * rp4.uniform(-0.2, 0.2) * h
                        for _k in range(6):
                            uu, vv, _ = uv3(c, P1_)
                            if not in_boxes(uu, vv, (LYB1,)): break
                            h *= 0.6; P1_ = P2 + up * h
                        o2['lit'] = True; foil_keys(o2, m2, ts, dur, P2, P1_)
                        cn = m.node_tree.nodes['col'].outputs[0]
                        for t_, c_v in ((ts, gc), (ts + 0.12, dimg(gc))): cn.default_value = c_v; cn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
                    show_only(o2, sh['ga'], sh['gb']); n_layer[0] += 1
        r3.setstate(_r3st)
        print('LOG words_v4 talk3', json.dumps(NV4, ensure_ascii=False), 'removed', len(_rm), 'method', MTH, flush=True)
    # ---- d4：膝上〜鼻下。句は 2 段（手前の大ぼけ・奥の小ぼけ、読めるのは 1 句まで）。2 歩目（83.98〜）で空いた右へ箔が押し寄せる（左へ流れながら昇る）
    sh = SH3['d4']; c = cam_of(sh); ds = (sh['focus'] - c['p']).dot(c['fwd'])
    FACE4 = (0.30, 0.62, 0.72, 1.02)
    for (u, v, dk, sk) in OV.get('d4_phr', [(0.66, 0.45, 1.05, 0.028), (0.82, 0.16, 0.50, 0.045), (0.03, 0.30, 0.50, 0.045), (0.74, 0.66, 2.4, 0.016), (0.10, 0.62, 2.2, 0.016)]):
        d = ds * dk
        phrase3(sh, c, u, v, d, sk * d * 36 / c['lens'], 80.5, lambda j: (r3.uniform(82.6, 85.4), r3.uniform(3, 7), r3.uniform(2.6, 3.6)), gemit=0.35, avoid=(LYB1, FACE4))
    for k_ in range(cfg.get('n_d4r', 26)):      # fix3-5：押し寄せる箔は奥（1.9〜2.8 倍）でぼかして読ませない（読めるのはピントの面の 1 句だけ）
        ts = r3.uniform(83.9, 85.5); u = r3.uniform(0.62, 1.05); d = ds * r3.uniform(*OV.get('d4r_depth', (1.9, 2.8))); v0 = r3.uniform(-0.1, 0.35)
        P0_ = scr3(c, u, v0, d); P1_ = scr3(c, u - r3.uniform(0.18, 0.30), min(0.70, v0 + r3.uniform(0.35, 0.6)), d)
        rising3(sh, c, P0_, P1_, ts, r3.uniform(2.2, 3.0), 0.030 * d * 36 / c['lens'])
    # ---- d5（fix3 §0・§1-6 c 案）：字形の箔「彩」1 枚が、bm00 と同じ木の葉の揺れで (0.50, 0.12) → (0.64, 0.60)（上から）へ降りる。F1.4 相当でぼけて読めない。
    #      高さは画面の 4% 以下。暖色は右上からの薄い照り返しだけ。丸いぼけ（光の輪）は使わない。歌詞の枠（横 0.67〜）は通らない。尻は bm06 の手 (0.66, 0.62) へ渡る
    sh = SH3['d5']; c = cam_of(sh, 0.0); ds5 = (G5 - c['p']).dot(c['fwd'])
    if cfg.get('d5_var', 'c') == 'c':
        hh5 = ds5 * 36 / c['lens'] * 9 / 16
        g5, m5 = glyph(TCH, OV.get('d5_h', 0.09) * hh5, G5, (1.0, 0.60, 0.24, 1), OV.get('d5_emit', 0.9), reveal=0.0, name='foil5', face=c['p']); r05 = g5.rotation_euler.copy()
        keyv(m5.node_tree.nodes['reveal'].outputs[0], [(gt(G_D5) - 0.01, 0.6), (gt(G_D6), 0.6)], clk.f)
        PA5, PB5 = (0.50, 1 - 0.12), (0.64, 1 - 0.60); T5 = gt(G_D6 - G_D5); W5 = 2 * math.pi / OV.get('d5_period', 1.15); A5 = OV.get('d5_amp', 0.030); PH5 = -0.5
        th0, th1 = PH5, W5 * T5 + PH5
        def p5(tau):
            s_ = tau / T5; th = W5 * tau + PH5
            sway = A5 * (math.sin(th) - (1 - s_) * math.sin(th0) - s_ * math.sin(th1))
            lift = 0.016 * (-math.cos(2 * th) - ((1 - s_) * -math.cos(2 * th0) + s_ * -math.cos(2 * th1)))      # 振れの端で浮く
            u_ = PA5[0] + (PB5[0] - PA5[0]) * s_ * s_ + sway; v_ = PA5[1] + (PB5[1] - PA5[1]) * s_ + lift
            if v_ > 0.46: u_ = min(u_, 0.63)
            return u_, v_, th
        for g2 in range(G_D5, G_D6 + 1):
            tau = gt(g2 - G_D5); u_, v_, th = p5(tau)
            g5.location = scr3(c, u_, v_, ds5); g5.rotation_euler = r05
            g5.rotation_euler.rotate_axis('X', 0.30 * math.cos(th)); g5.rotation_euler.rotate_axis('Y', 0.35 * math.sin(th + 0.4)); g5.rotation_euler.rotate_axis('Z', 0.30 * math.cos(th) + 0.15 * tau)
            g5.keyframe_insert('location', frame=gf(g2)); g5.keyframe_insert('rotation_euler', frame=gf(g2))
        show_only(g5, G_D5, G_D6)
        if cfg.get('d5_nofoil'): bpy.data.objects.remove(g5, do_unlink=True)      # 11-22 作者「彩 2 回目の登場はいらないかも、変な落ち方」：d5 の箔「彩」を出さない（乱数の並びは変えない）
        dH = ds5 * 1.6; wdH = dH * 36 / c['lens']       # 右上の外からの薄い照り返し（画面の角にかかる大きな淡い明かり。玉にはしない）
        hal5, amt5, em5 = halo_plane('wash5', scr3(c, 1.18, 1.22, dH), (1.0, 0.62, 0.30, 1), c['p']); hal5.scale = (OV.get('d5_wash_r', 0.85) * wdH,) * 3; amt5.inputs[1].default_value = OV.get('d5_wash', 0.10)
        show_only(hal5, G_D5, G_D6)
        print('LOG d5 c foil start/end uv', [tuple(round(x, 3) for x in p5(t_)[:2]) for t_ in (0.0, T5 / 2, T5)], 'max u above 0.46', round(max(p5(gt(k_))[0] for k_ in range(G_D6 - G_D5 + 1) if p5(gt(k_))[1] > 0.46), 3), flush=True)
    else:
        D5V = cfg.get('d5_var', 'a')        # fix2-3：a＝読めない小さくぼけた字＋「言」と同じ光の輪／b＝字なし、光の輪だけが昇る
        ch5 = OV.get('d5_char', '葉')
        D5OFF = OV.get('d5_off', -0.35)       # 案a：光の輪のすぐ奥（輪の光に溶けて字としては読めない）
        g5, m5 = glyph(ch5, GLYPH_SIZE * 0.26, G5 - c['fwd'] * D5OFF, (1.0, 0.62, 0.30, 1), 1.4, reveal=0.30 if D5V == 'a' else 0.0, name='touched5', face=c['p'])
        g5.location = G5 - c['fwd'] * D5OFF; g5.keyframe_insert('location', frame=gf(G_D5)); g5.location = G5 - c['fwd'] * D5OFF + Vector((0, 0, G5r)); g5.keyframe_insert('location', frame=gf(G_D6)); lin(g5)
        hal5, amt5, _ = halo_plane('halo5', G5 - c['fwd'] * -0.06, (1.0, 0.62, 0.30, 1), c['p']); hal5.scale = (1.25,) * 3; amt5.inputs[1].default_value = 0.30
        hal5.location = G5 + c['fwd'] * 0.06; hal5.keyframe_insert('location', frame=gf(G_D5)); hal5.location = G5 + c['fwd'] * 0.06 + Vector((0, 0, G5r)); hal5.keyframe_insert('location', frame=gf(G_D6)); lin(hal5)
        show_only(g5, G_D5, G_D6); show_only(hal5, G_D5, G_D6)
        ds5 = (G5 - c['p']).dot(c['fwd'])
        for (u, v, dk) in ((0.12, 0.20, 2.4), (0.30, 0.82, 2.8), (0.86, 0.22, 2.2), (0.08, 0.62, 3.0)):          # 遠くの暗い箔（字の形のまま、読めない大きさ・暗さ）
            d = ds5 * dk; P0_ = scr3(c, u, v - 0.25, d)
            rising3(sh, c, P0_, P0_ + Vector((0, 0, 0.35 * d * 36 / c['lens'] * 9 / 16)), G_D5 / 24 - 0.6, 2.6, 0.022 * d * 36 / c['lens'], emit=0.5, peak=0.35)

    # ---- d6：胸〜顎。fix3-7：奥の箔は 89.1 のうなずきの背景（大きくぼけた暗い色の光）と手触りをそろえる：奥へ下げてぼかし、ばらばらの向きへゆっくり漂わせる（縦の列にしない）。明るさは歌詞の 4 割以下
    sh = SH3['d6']; c = cam_of(sh); ds = (sh['focus'] - c['p']).dot(c['fwd'])
    for k_ in range(cfg.get('n_d6', 24)):
        u = r3.uniform(-0.05, 1.05); v = r3.uniform(-0.2, 0.9)
        if in_boxes(u, v, (LYB2, (0.55, 0.80, 0.25, 0.55))): continue       # 歌詞と手のまわりは空ける
        d = ds * r3.uniform(*OV.get('d6_depth', (2.0, 2.8))); P0_ = scr3(c, u, v, d); ts = r3.uniform(85.0, 88.6); wd_ = d * 36 / c['lens']
        P1_ = scr3(c, u + r3.uniform(-0.08, 0.08), v + r3.uniform(0.05, 0.16), d)
        rising3(sh, c, P0_, P1_, ts, r3.uniform(3.4, 4.6), OV.get('d6_size', 0.060) * wd_, emit=OV.get('d6_emit', 0.8), peak=0.45)
    # bm05 の箔の続き：手の上へ降りて、87.5〜87.85 に手が琥珀の光を受けるのと入れ替わりに薄れる（手からは出さない・手に落ちて消える）
    if cfg.get('d5_var', 'c') == 'c':
        dF = ds * OV.get('d6_foil_k', 0.5); hhF = dF * 36 / c['lens'] * 9 / 16
        gF, mF = glyph(TCH, OV.get('d5_h', 0.09) * hhF, scr3(c, 0.64, 0.40, dF), (1.0, 0.60, 0.24, 1), OV.get('d5_emit', 0.9), reveal=0.0, name='foil6', face=c['p']); rF = gF.rotation_euler.copy()
        keyv(mF.node_tree.nodes['reveal'].outputs[0], [(gt(G_D6) - 0.01, 0.6), (87.5, 0.55), (87.85, 0.0)], clk.f)
        for g2 in range(G_D6, tg(87.9) + 1):
            tau = gt(g2 - G_D6); s_ = min(1.0, tau / 0.5); th = 2 * math.pi / 1.15 * (tau + T5 if cfg.get('d5_var', 'c') == 'c' else tau) - 0.5
            gF.location = scr3(c, 0.64 + 0.02 * s_ * s_, 0.40 - 0.035 * s_, dF); gF.rotation_euler = rF
            gF.rotation_euler.rotate_axis('X', 0.30 * math.cos(th)); gF.rotation_euler.rotate_axis('Y', 0.35 * math.sin(th + 0.4)); gF.rotation_euler.rotate_axis('Z', 0.30 * math.cos(th) * (1 - s_))
            gF.keyframe_insert('location', frame=gf(g2)); gF.keyframe_insert('rotation_euler', frame=gf(g2))
        show_only(gF, G_D6, tg(87.95))
        if cfg.get('d5_nofoil'): bpy.data.objects.remove(gF, do_unlink=True)      # d5 の箔の続き（手へ降りる）も出さない
    print('LOG talk3 layers', n_layer[0], flush=True)

if SEQ == 'b2':     # 2B 後半の字：前の曲の歌詞の句（灰色、色の層なし）。b3 は 1 番 d4、b4 は 1 番 d3 と同じ置き方。b5 は奥の右上に句を置き、2D の声の色が移る先にする
    PHRB = [''.join(c_ for c_ in l_.strip() if c_.strip() and c_ not in '、。,.・…「」『』!?！？/／' and not c_.isascii()) for l_ in open(os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'), encoding='utf-8')
            if l_.strip() and not l_.startswith('#')]
    PHRB = [p_ for p_ in PHRB if len(p_) >= 4]; rb2 = random.Random(cfg.get('frag_seed', 33))
    GRAYB = (0.58, 0.60, 0.66, 1)
    def camb(sh):
        p, t = cam_pos(sh, 0.0); f_ = (t - p).normalized(); r_ = f_.cross(Vector((0, 0, 1))).normalized(); return dict(p=p, fwd=f_, right=r_, up=r_.cross(f_).normalized(), sx=sh['sx'], sy=sh['sy'], lens=sh['lens'])
    def scrb(c, u, v, d):
        wd = d * 36 / c['lens']; hh = wd * 9 / 16
        return c['p'] + c['fwd'] * d + c['right'] * ((u - 0.5 + c['sx']) * wd) + c['up'] * ((v - 0.5) * hh + c['sy'] * wd)
    def fragb():
        t_ = rb2.choice(PHRB)
        if len(t_) > 7: k_ = rb2.randint(0, len(t_) - 5); t_ = t_[k_:k_ + rb2.randint(4, 7)]
        return t_
    MATB4 = []; NW = [0]; PB_LOG = []
    def phraseb(sh, c, u, v, d, size, txt=None, emit=0.45, sink=0.04, grp=None, mats=None):
        """句を 1 字ずつ（読む順にゆるく寄せ、字ごとに少し向きを振る。talk3 の phrase3 と同じ置き方、色の層なし）。ショットの間、ゆっくり沈む"""
        size = size * 0.6; txt = txt or fragb(); wd = d * 36 / c['lens']; hh = wd * 9 / 16; L_ = gt(sh['gb'] - sh['ga'])
        for j, ch in enumerate(txt):
            uj = u + j * size * 1.10 / wd + rb2.uniform(-0.12, 0.12) * size / wd; vj = v - j * 0.08 * size / hh + rb2.uniform(-0.2, 0.2) * size / hh
            P = scrb(c, uj, vj, d); o, m = glyph(ch, size * rb2.uniform(0.92, 1.08), P, GRAYB, emit, name='fragb', face=c['p'])
            o.rotation_euler.rotate_axis('X', rb2.uniform(-0.3, 0.3)); o.rotation_euler.rotate_axis('Y', rb2.uniform(-0.35, 0.35)); o.rotation_euler.rotate_axis('Z', rb2.uniform(-0.15, 0.15))
            sk_ = sink * rb2.uniform(0.8, 1.2) * d / 20
            o.location = P + Vector((0, 0, sk_ * L_ * 0.5)); o.keyframe_insert('location', frame=gf(sh['ga'])); o.location = P - Vector((0, 0, sk_ * L_ * 0.5)); o.keyframe_insert('location', frame=gf(sh['gb'])); lin(o)
            show_only(o, sh['ga'], sh['gb']); PB_LOG.append((sh['name'], txt, o))
            if grp is not None: o['b2w'] = grp; o['b2i'] = NW[0]; NW[0] += 1
            if mats is not None: mats.append(m)
    SHB = {s_['name']: s_ for s_ in SHOTS}
    # b3（d4 の句の置き方：手前の大ぼけ・奥の小、読めるのは 1 句まで）。何も灯らない
    sh = SHB['b3']; c = camb(sh); ds = (sh['focus'] - c['p']).dot(c['fwd'])
    for (u, v, dk, sk) in OV.get('b3_phr', [(0.66, 0.45, 1.05, 0.028), (0.82, 0.16, 0.50, 0.045), (0.03, 0.30, 0.50, 0.045), (0.74, 0.66, 2.4, 0.016), (0.10, 0.62, 2.2, 0.016), (0.48, 0.80, 1.6, 0.020)]):
        d = ds * dk; phraseb(sh, c, u, v, d, sk * d * 36 / c['lens'], emit=0.35 if dk >= 1.0 else 0.45)
    # b4（d3 の置き方）：まず「らららららら」が大きく読め、189.8 からピントが外れ、字ごと薄れて読めなくなる（砕かない）
    sh = SHB['b4']; c = camb(sh); ds = (sh['focus'] - c['p']).dot(c['fwd'])
    for (u, v, dk, sk, tx) in OV.get('b4_phr', [(0.24, 0.74, 1.0, 0.075, 'らららららら'), (0.60, 0.26, 1.0, 0.040, None), (0.86, 0.10, 0.40, 0.060, None),
                                              (0.36, 0.30, 1.9, 0.018, None), (0.78, 0.60, 2.1, 0.017, None), (0.58, 0.84, 2.3, 0.017, None), (0.08, 0.95, 1.6, 0.022, None)]):
        d = ds * dk; phraseb(sh, c, u, v, d, sk * d * 36 / c['lens'], txt=tx, emit=0.55 if tx else (0.45 if dk <= 1.0 else 0.25), sink=0.02, mats=MATB4)
    BF = OV.get('b4_fade', (189.8, 193.0, 0.30))
    for m_ in MATB4:
        rv_ = m_.node_tree.nodes['reveal'].outputs[0]
        for t_, v_ in ((BF[0], 1.0), (BF[1], BF[2])): rv_.default_value = v_; rv_.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
    cdb = cam.data; pB = cam_pos(sh, 0.0)[0]; fd0 = (sh['focus'] - pB).length; BP = OV.get('b4_pull', (189.6, 191.6, 0.30))
    for g2 in range(sh['ga'], sh['gb']):
        x = max(0.0, min(1.0, (gt(g2) - BP[0]) / (BP[1] - BP[0]))); x = x * x * (3 - 2 * x)
        cdb.dof.focus_distance = fd0 * (1 + (BP[2] - 1) * x); cdb.dof.keyframe_insert('focus_distance', frame=gf(g2))
    lin(cam.data)
    # b5：奥の右上の宙に句（ピントの外でにじむが、字と分かる）。2D の声の色が移る先。歌詞（右の中段）には置かない
    sh = SHB['b5']; c = camb(sh); ds = (sh['focus'] - c['p']).dot(c['fwd']); k5 = 0
    for (u, v, dk, sk) in OV.get('b5_phr', [(0.50, 0.86, 1.45, 0.030), (0.74, 0.92, 1.70, 0.026), (0.62, 0.72, 1.30, 0.032), (0.86, 0.76, 1.55, 0.028), (0.44, 0.62, 1.80, 0.024),
                                          (0.70, 0.30, 1.60, 0.026), (0.90, 0.95, 2.10, 0.022), (0.55, 0.40, 2.0, 0.022), (0.80, 0.18, 1.5, 0.028), (0.97, 0.36, 1.9, 0.022)]):
        d = ds * dk; phraseb(sh, c, u, v, d, sk * d * 36 / c['lens'], emit=OV.get('b5_emit', 0.40), sink=0.03, grp=k5); k5 += 1
    if WV4:
        # ---- words_v4（作者 11-27「これでよい」）：b3・b4 の句を設計 v4 で置き直す（b4 の「らららららら」は今のまま）。今の句は作ってから消す（乱数 rb2 の進み＝b5 の句の位置を今と同じに）
        _rm = [o_ for shn_, tx_, o_ in PB_LOG if shn_ in ('b3', 'b4') and tx_ != 'らららららら']
        for o_ in _rm: bpy.data.objects.remove(o_, do_unlink=True)
        PH4 = _v4_phrases(); MTH = WV4.get('method', 'DITHERED'); NV4 = {}
        PLAN4 = {
            'b3': ([(1000, 40, 1800, 182), (1220, 180, 1560, 360), (0, 0, 930, 1080)],
                   [('mid', (1350, 700), (80, 30)), ('near', (1880, 420), (20, 60)), ('near', (1000, 1050), (40, 20)), ('far', (1200, 450), (60, 20)), ('far', (1700, 600), (80, 40)),
                    ('far', (1550, 950), (90, 30)), ('far', (1820, 820), (40, 60)), ('far', (1100, 820), (40, 40)), ('far', (1400, 1060), (80, 10))]),
            'b4': ([(1160, 240, 1780, 580), (400, 220, 990, 380), (0, 400, 560, 1080)],
                   [('mid', (1300, 820), (80, 30)), ('near', (1880, 150), (20, 40)), ('near', (700, 1060), (60, 20)), ('far', (250, 150), (80, 30)), ('far', (800, 560), (80, 30)),
                    ('far', (1550, 700), (80, 30)), ('far', (1750, 980), (60, 30)), ('far', (1050, 1000), (80, 30)), ('far', (320, 420), (60, 30)), ('far', (1300, 90), (120, 20))])}
        rs4 = random.Random(WV4.get('seed', 1127) + 7)
        for shn, seed_, sink in (('b3', 404, 0.04), ('b4', 405, 0.02)):
            sh = SHB[shn]; c = camb(sh); ds = (sh['focus'] - c['p']).dot(c['fwd']); L_ = gt(sh['gb'] - sh['ga'])
            keep, plan = PLAN4[shn]; L4 = v4_layout(plan, keep, seed_ + WV4.get('seed', 1127), PH4); NV4[shn] = [(p_['layer'], p_['txt']) for p_ in L4]
            for ph in L4:
                emit = ((0.35 if ph['dk'] >= 1.0 else 0.45) if shn == 'b3' else (0.45 if ph['dk'] <= 1.0 else 0.25)) * (0.5 if ph['layer'] == 'near' else 1.0)
                def mk(ch, szw, P, g_, emit=emit):
                    o, m = glyph(ch, szw, P, GRAYB, emit, name='fragb', face=c['p']); v4_mat(m, g_, MTH); return o, m
                sk_ = sink * rs4.uniform(0.8, 1.2) * ds * ph['dk'] / 20          # 句ごとに 1 つの沈む速さ（まとまって沈む＝設計 v3 の A）
                for (o, m, P, szw) in v4_place(c, ph, ds, scrb, mk):
                    o.location = P + Vector((0, 0, sk_ * L_ * 0.5)); o.keyframe_insert('location', frame=gf(sh['ga'])); o.location = P - Vector((0, 0, sk_ * L_ * 0.5)); o.keyframe_insert('location', frame=gf(sh['gb'])); lin(o)
                    show_only(o, sh['ga'], sh['gb'])
                    if shn == 'b4':
                        rv_ = m.node_tree.nodes['reveal'].outputs[0]
                        for t_, v_ in ((BF[0], 1.0), (BF[1], BF[2])): rv_.default_value = v_; rv_.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
        if WV4.get('b5'):
            # ---- b5「ららららららら」（作者 11-27「v4 のようにほどく」）：声の色が灯す句を、前の曲の歌詞の行を丸ごと・画の中・人物と歌詞から離して置き直す。
            #      句の番号（b2w）は声の色の道筋 routes [[4,10,0],[5,2,1],[7,9,6]] に合わせて、歌詞の「ららららららら」の所から近い順に付ける（灯らない 3 句は 3・8・11）
            _rm5 = [o_ for shn_, tx_, o_ in PB_LOG if shn_ == 'b5']
            for o_ in _rm5: bpy.data.objects.remove(o_, do_unlink=True)
            sh = SHB['b5']; c = camb(sh); ds = (sh['focus'] - c['p']).dot(c['fwd']); L_ = gt(sh['gb'] - sh['ga'])
            KEEP5 = [(0, 0, 760, 1080), (0, 300, 1100, 1080), (1250, 480, 1920, 960)]          # 人物（左）・歌詞「ららららららら」（右の中段、落ちる所まで）
            PLAN5 = [('lit', (1000, 120), (80, 30)), ('lit', (1250, 260), (80, 30)), ('lit', (1500, 90), (80, 30)), ('lit', (1750, 250), (80, 30)), ('lit', (1100, 400), (60, 25)),
                     ('lit', (1450, 400), (80, 25)), ('lit', (1750, 420), (60, 20)), ('lit', (1550, 1010), (80, 15)), ('lit', (1250, 1020), (60, 15)),
                     ('far', (900, 250), (40, 40)), ('far', (1860, 120), (30, 40)), ('far', (1850, 1030), (30, 10))]
            if WV4.get('lit_dk'): V4_LAYER['lit'] = (V4_LAYER['lit'][0], tuple(WV4['lit_dk']))
            L5 = v4_layout(PLAN5, KEEP5, 406 + WV4.get('seed', 1127), PH4)
            lit5 = [p_ for p_ in L5 if p_['layer'] == 'lit']; oth5 = [p_ for p_ in L5 if p_['layer'] != 'lit']
            gid = {}; start = (1600, 600)
            for rt in ([4, 10, 0], [5, 2, 1], [7, 9, 6]):
                cur = start
                for g_id in rt:
                    cand = [p_ for p_ in lit5 if id(p_) not in gid]
                    if not cand: break
                    b_ = min(cand, key=lambda p_: math.hypot(p_['cx'] - cur[0], p_['cy'] - cur[1])); gid[id(b_)] = g_id; cur = (b_['cx'], b_['cy'])
            for p_, g_id in zip(oth5, (3, 8, 11)): gid[id(p_)] = g_id
            FO = WV4.get('fade_out', (196.9, 197.5)); NV4['b5'] = []
            for ph in L5:
                if id(ph) not in gid: continue
                g_id = gid[id(ph)]; NV4['b5'].append((g_id, ph['layer'], ph['txt']))
                def mk(ch, szw, P, g_):
                    o, m = glyph(ch, szw, P, GRAYB, OV.get('b5_emit', 0.40), name='fragb', face=c['p']); v4_mat(m, g_, WV4.get('method_b5', 'DITHERED')); return o, m      # b5 は DITHERED：BLENDED は奥行きを書かないので被写界深度で奥の背景と同じにぼけ、灯る句が読めなかった（1080c）
                sk_ = 0.03 * rs4.uniform(0.8, 1.2) * ds * ph['dk'] / 20
                for (o, m, P, szw) in v4_place(c, ph, ds, scrb, mk):
                    o.location = P + Vector((0, 0, sk_ * L_ * 0.5)); o.keyframe_insert('location', frame=gf(sh['ga'])); o.location = P - Vector((0, 0, sk_ * L_ * 0.5)); o.keyframe_insert('location', frame=gf(sh['gb'])); lin(o)
                    show_only(o, sh['ga'], sh['gb']); o['b2w'] = g_id; o['b2i'] = NW[0]; NW[0] += 1
                    if FO:      # 作者 11-27「A 字は 2 番 B で消える」：2B の中でその場に薄れて消える（2S の頭に残さない）
                        rv_ = m.node_tree.nodes['reveal'].outputs[0]
                        for t_, v_ in ((FO[0], 1.0), (FO[1], 0.0)): rv_.default_value = v_; rv_.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
        print('LOG words_v4 b2', json.dumps(NV4, ensure_ascii=False), 'removed', len(_rm), 'method', MTH, flush=True)
    if (cfg.get('words_v4') or {}).get('rise'):
        # ---- 2B→2S のつなぎを 1 番の B→1S と同じ作りに（作者 11-27「一番のサビ前と同じでいいよ」「字は良い」）：clasp の rise_all を b4・b5 へ写す。
        #      画面を升（9×6）に分け、人物と歌詞の所を外した升ごとに灰の昔の句を置き、そこから字の形の琥珀の箔が 1 字ずつ剥がれて昇る（量・明るさ・速さはクレッシェンド）。
        #      後の方の箔は上の縁から抜ける。1 番と同じ色（PCOL）・同じ箔の動き（上ほど速い、1.15 倍に広がり ±15° めくれる）。手前を通る箔（plf）は 1 番と同じく別の層（pillar_only front）で描く
        RB = cfg['words_v4']['rise'] if isinstance(cfg['words_v4']['rise'], dict) else {}
        rpb = random.Random(RB.get('seed', 197)); CRB = tuple(RB.get('cresc', (190.2, 197.3))); TEND = RB.get('t_end', 198.6)
        PCOL = [(1.0, 0.60, 0.24, 1)] * 7 + [(1.0, 0.42, 0.20, 1)] * 2 + [(1.0, 0.84, 0.52, 1)]
        WARMG2 = (0.70, 0.64, 0.56, 1); DIMG2 = (0.44, 0.45, 0.49, 1)
        srcsb = [''.join(c_ for c_ in l_.strip() if c_.strip() and c_ not in '、。,.・…「」『』!?！？/／' and not c_.isascii()) for l_ in open(os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'), encoding='utf-8') if l_.strip() and not l_.startswith('#')]
        srcsb = [x for x in srcsb if len(x) >= 4]; pchb = ''.join(srcsb)
        HIRAb = [c_ for c_ in pchb if 'ぁ' <= c_ <= 'ゟ']; OTHb = [c_ for c_ in pchb if not ('ぁ' <= c_ <= 'ゟ')]
        def pcharb(): return rpb.choice(HIRAb) if rpb.random() < 0.8 else rpb.choice(OTHb)
        def foilb(o, m, keys_pos, t0_, t1_, peak=0.6):
            rv = m.node_tree.nodes['reveal'].outputs[0]
            for t_, v_ in ((t0_ - 0.02, 0.0), (t0_ + 0.15, peak), (t1_ - 0.2, peak * 0.8), (t1_, 0.0)): rv.default_value = v_; rv.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            r0 = o.rotation_euler.copy()
            for t_, pos in keys_pos: o.location = pos; o.keyframe_insert('location', frame=max(1, clk.f(t_)))
            o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=max(1, clk.f(t0_))); o.scale = (1.15,) * 3; o.keyframe_insert('scale', frame=max(1, clk.f(t1_)))
            o.rotation_euler = r0; o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t0_)))
            o.rotation_euler.rotate_axis('X', math.radians(rpb.uniform(-15, 15))); o.rotation_euler.rotate_axis('Y', math.radians(rpb.uniform(-15, 15))); o.keyframe_insert('rotation_euler', frame=max(1, clk.f(t1_)))
            lin(o)
        NRB = {}
        for shn, body, lyz, nfo_, nfr_ in (('b4', [(0.0, 0.29, 0.0, 0.37)], [(0.6, 0.93, 0.47, 0.78), (0.2, 0.52, 0.62, 0.82)], RB.get('n_foil_b4', 260), 0),
                                          ('b5', [(0.0, 0.40, 0.0, 1.0), (0.0, 0.57, 0.0, 0.72)], [(0.64, 1.0, 0.12, 0.56)], RB.get('n_foil_b5', 520), RB.get('front', 260))):
            sh = SHB[shn]; c = camb(sh); upv = c['up']; DH_ = (sh['focus'] - c['p']).dot(c['fwd']); DP_ = DH_ * RB.get('back_k', 1.6)
            WDp_ = DP_ * 36 / c['lens']; ga_t, gb_t = gt(sh['ga']), (TEND if shn == 'b5' else gt(sh['gb']))
            def inz(u, v, Z): return any(a <= u <= b and c0 <= v <= d0 for a, b, c0, d0 in Z)
            pts = []
            for gy in range(6):
                for gx in range(9):
                    for _t in range(40):
                        ua = (gx + rpb.uniform(0.15, 0.85)) / 9; v = (gy + rpb.uniform(0.15, 0.85)) / 6
                        if not (inz(ua, v, body) or inz(ua, v, lyz)): pts.append((ua, v, DP_ * rpb.uniform(0.9, 1.7))); break
            SRC = {}
            for k_, (ua, v, d) in enumerate(pts):
                txt = rpb.choice(srcsb); txt = txt[:rpb.randint(3, 5)]; sz = WDp_ * RB.get('src_size', 0.014) * (d / DP_); wd_ = d * 36 / c['lens']
                for j, ch in enumerate(txt):
                    P_ = scrb(c, ua + j * sz * 1.1 / wd_, v + rpb.uniform(-0.006, 0.006) - j * 0.004, d)
                    o, m = glyph(ch, sz * rpb.uniform(0.92, 1.08), P_, tuple(x * 0.75 for x in WARMG2[:3]) + (1,), 0.28, name='psrc', face=c['p'])      # 灰の句は世界の画に残す（2B の色抜きを通る）。箔だけ pl
                    o.rotation_euler.rotate_axis('Z', rpb.uniform(-0.15, 0.15)); o.rotation_euler.rotate_axis('X', rpb.uniform(-0.3, 0.3))
                    show_only(o, sh['ga'], tg(gb_t) + 2); SRC.setdefault(k_, []).append((o, m, ch, P_, d, v))
            SK = sorted(SRC); npl = 0
            for k_ in range(nfo_):
                o0, m0, ch, P_, d, v = rpb.choice(SRC[SK[k_ % len(SK)]])
                t0_ = cresc_sample(rpb, CRB, ga_t, gb_t - 0.3); pk = cresc_p(t0_, CRB)
                late = t0_ > RB.get('late_t', 196.9); dur = (rpb.uniform(1.1, 1.9) if not late else rpb.uniform(0.9, 1.3)) * (1.6 - 0.6 * pk)
                wd_ = d * 36 / c['lens']; hh_ = wd_ * 9 / 16
                ua_ = None
                if rpb.random() < RB.get('from_below', 0.4):
                    o0 = None; d = DP_ * rpb.uniform(0.9, 1.7); wd_ = d * 36 / c['lens']; hh_ = wd_ * 9 / 16
                    ua_ = rpb.uniform(0.0, 1.0); v = rpb.uniform(-0.12, -0.04); P_ = scrb(c, ua_, v, d); ch = pcharb()
                v1 = 1.15 if late else v + rpb.uniform(0.25, 0.6)
                P1_ = P_ + upv * ((v1 - v) * hh_) + c['right'] * (rpb.uniform(-0.04, 0.04) * wd_)
                o, m = glyph(ch, WDp_ * RB.get('foil_size', 0.019) * (d / DP_) * rpb.uniform(1.0, 1.25), P_, rpb.choice(PCOL), RB.get('emit', 2.4) * (0.6 + 0.4 * pk), reveal=0.0, name='pillar', face=c['p']); o['pl'] = 1
                ks = [(t0_ + dur * q, P_.lerp(P1_, 0.3 * q + 0.7 * q * q)) for q in (0.0, 0.25, 0.5, 0.75, 1.0)]
                foilb(o, m, ks, t0_, ks[-1][0], peak=(0.75 if late else 0.6) * (0.55 + 0.45 * pk)); show_only(o, sh['ga'], tg(gb_t) + 2); npl += 1
                if m0 is not None:
                    cn = m0.node_tree.nodes['col'].outputs[0]
                    for t_, c_v in ((t0_, WARMG2), (t0_ + 0.15, DIMG2)): cn.default_value = c_v; cn.keyframe_insert('default_value', frame=max(1, clk.f(t_)))
            nfr = 0
            for k_ in range(nfr_):      # 手前を通る箔（体のぼけの前）：下の縁の外から、体より手前の奥行きで昇る。1 番と同じく別の層で描いて 2D で重ねる（plf）
                t0_ = cresc_sample(rpb, CRB, ga_t, gb_t - 0.3); pk = cresc_p(t0_, CRB); dur = rpb.uniform(1.5, 2.3) * (1.5 - 0.5 * pk)
                d = DH_ * rpb.uniform(*RB.get('front_depth', (0.6, 0.8))); wd_ = d * 36 / c['lens']; hh_ = wd_ * 9 / 16
                ua_ = rpb.uniform(-0.02, 1.02); v = rpb.uniform(-0.16, -0.06); P_ = scrb(c, ua_, v, d)
                P1_ = P_ + upv * ((1.22 - v) * hh_) + c['right'] * (rpb.uniform(-0.05, 0.03) * wd_)
                o, m = glyph(pcharb(), wd_ * RB.get('front_size', 0.021) * rpb.uniform(1.0, 1.25), P_, rpb.choice(PCOL), RB.get('front_emit', 1.3) * (0.6 + 0.4 * pk), reveal=0.0, name='pillar', face=c['p']); o['pl'] = 1; o['plf'] = 1
                ks = [(t0_ + dur * q, P_.lerp(P1_, 0.3 * q + 0.7 * q * q)) for q in (0.0, 0.25, 0.5, 0.75, 1.0)]
                foilb(o, m, ks, t0_, ks[-1][0], peak=RB.get('front_peak', 0.95) * (0.55 + 0.45 * pk)); show_only(o, sh['ga'], tg(gb_t) + 2); nfr += 1
            NRB[shn] = dict(src=len(pts), foils=npl, front=nfr)
        print('LOG rise_b2', NRB, 'cresc', CRB, 't_end', TEND, flush=True)
    print('LOG b2 words', NW[0], 'b4 focus', round(fd0, 2), flush=True)
if SEQ == 'touch':      # 触れられる言の葉。触れた瞬間に字の側が灯り、「温かさに」であふれる。指が抜けると一度揺らぐ
    p_main = SHOTS[1]['p']
    g, wm = glyph(OV.get('touch_char', '言'), GLYPH_SIZE, GP, fm_col, 0.55, name='touched', face=p_main)
    rot0 = g.rotation_euler.copy()
    LIFT = OV.get('lift', 0.24)
    VS = OV.get('sink', 0.30)                 # まわりの字と同じ速さでゆっくり沈む（止まらない）。触れられたあとは、灯ってさらにゆっくり
    def gkey(o, base, r0, keys):
        for gg, off, rz in keys:
            o.location = base + off; o.rotation_euler = r0; o.rotation_euler.rotate_axis('Z', rz)
            o.keyframe_insert('location', frame=gf(gg)); o.keyframe_insert('rotation_euler', frame=gf(gg))
        lin(o)
    t_pre = gt(G_TOUCH - (SHOW0 - 8))
    PK = OV.get('poke', 0.0)        # 11-15 作者「指でつついてあげて」：触れた瞬間に字が指の向き（画面の右）へ少し押されて揺れる（0＝2 版目どおり）
    gkey(g, GP, rot0, ((SHOW0 - 8, Vector((0, 0, VS * t_pre)) - CR * 0.10, 0.05), (G_TOUCH, Vector((0, 0, 0)), 0.0)) + (((G_TOUCH + 3, CR * PK + Vector((0, 0, LIFT * 0.15)), -0.06),) if PK else ()) +
                      ((G_TOUCH + 22, Vector((0, 0, LIFT)) + CR * (0.03 + PK * 0.6), -0.035), (SHOW1 + 2, Vector((0, 0, LIFT * 1.35)) + CR * (0.05 + PK * 0.6), -0.02)))
    if OV.get('fall'):      # 普通の速さでまっすぐ降り（減速しない）、指先に当たって小さく跳ね・傾き、ふわっと浮いて灯る
        g.animation_data_clear()
        gkey(g, GP, rot0, ((SHOW0 - 8, Vector((0, 0, VS * t_pre)), 0.0), (G_TOUCH, Vector((0, 0, 0)), 0.0), (G_TOUCH + 3, Vector((0, 0, 0.08)) + CR * 0.05, -0.14),
                           (G_TOUCH + 9, Vector((0, 0, 0.05)) + CR * 0.07, -0.06), (G_TOUCH + 24, Vector((0, 0, LIFT)) + CR * 0.09, -0.03), (SHOW1 + 2, Vector((0, 0, LIFT * 1.35)) + CR * 0.11, -0.02)))
    if OV.get('flutter'):
        # 木の葉の落ち方：横へ振れ（周期 1.1〜1.3 秒）、振れの端で減速して少し浮き、中ほどで速く落ちる。振れの向きへ傾き、ゆっくり回る。
        # 当たるのは振れの途中（右へ動いている最中）＝狙って降りてきたのではなく、通りすがりにつつかれる。当たった後は指に押されて上へ跳ね、回り、ふわっと浮いて灯る
        g.animation_data_clear()
        ax_d = (p_main - GP).normalized()
        W_ = 2 * math.pi / OV.get('fl_period', 1.0); A_ = OV.get('fl_amp', 0.85) * GLYPH_SIZE; PH = OV.get('fl_phase', -0.35); V_ = OV.get('fl_v', 1.8)      # 1 単位≈10cm：秒 18cm で落ち、左右に 15cm 振れる
        def fl_off(s):          # s＝当たるまでの残り秒（≥0）。当たる瞬間に 0
            th = W_ * s + PH; th0 = PH
            # 11-21 作者「左右にフラフラしてて変」：fl_sub（横の副振動）・fl_arc（端で浮く弧）・fl_tilt（傾き）を振れと別に絞れる。fl_acc＝落ちながら速くなる（重さ）、fl_drift＝空気で横へ流される（右へ）
            x = A_ * (math.sin(th) - math.sin(th0)) + OV.get('fl_sub', 0.06) * GLYPH_SIZE * (math.sin(2.7 * s + 1.0) - math.sin(1.0)) + OV.get('fl_drift', 0.0) * s
            z = V_ * s - 0.5 * OV.get('fl_acc', 0.0) * s * s - OV.get('fl_arc', 0.16) * GLYPH_SIZE * (math.cos(2 * th) - math.cos(2 * th0))      # 振れの中ほどが低く、端で浮く（∪ の弧）
            dd = 0.25 * GLYPH_SIZE * (math.sin(0.8 * W_ * s + 0.6) - math.sin(0.6))
            tk = OV.get('fl_tilt', 1.0)
            if OV.get('fl_straight'):      # 11-22 v14：まわりの字と同じ落ち方（一定の速さでまっすぐ・横へ一定にわずか流れる・一定にゆっくり回る）。当たる時刻に GP に来るよう出る位置を逆算（途中で舵を切らない）
                dr_, sp_ = straight_k(V_, FL_PH)
                return CR * (-dr_ * s) + Vector((0, 0, V_ * s)), 0.0, 0.0, -sp_ * s
            return -CR * x + Vector((0, 0, z)) + ax_d * dd, tk * (0.45 * math.cos(th) + 0.05 * math.sin(3.1 * s)), tk * 0.30 * math.sin(th + 0.4), tk * 0.28 * math.cos(th) + 0.35 * s - 0.20      # 画面内の傾き（Z）は振れの向きへ ±16°、当たる瞬間も 0 に戻さない
        f0, f1 = gf(SHOW0 - 8), gf(G_TOUCH)
        def kset(fr, off, rx, ry, rz):
            g.location = GP + off; g.rotation_euler = rot0
            g.rotation_euler.rotate_axis('X', rx); g.rotation_euler.rotate_axis('Y', ry); g.rotation_euler.rotate_axis('Z', rz)
            g.keyframe_insert('location', frame=fr); g.keyframe_insert('rotation_euler', frame=fr)
        for fr in range(f0, f1 + 1):
            s = (f1 - fr) / FPS; o_, rx, ry, rz = fl_off(s); kset(fr, o_, ry * 0.6, rx, rz)
        if OV.get('miss'):
            # 2B：当たらないので、同じ速さ・同じ流れ・同じ回りのまま降り続け、下の灰の字の上で（最後の TAU 秒だけ一様に減速して）止まる。当たった後はカメラの点へ向きを保つ（ティルトで裏を見せない）
            MS = OV['miss']; G_LAND = int(MS['g_land']); TAU = MS.get('tau', 0.7); T_L = (G_LAND - G_TOUCH) / FPS
            dr_m, sp_m = straight_k(V_, FL_PH)
            def miss_eff(t, tl=T_L, tau=TAU):
                if t <= tl - tau: return t
                u = min(t, tl) - (tl - tau); return (tl - tau) + u - u * u / (2 * tau)
            def miss_loc(g2):
                t = (g2 - G_TOUCH) / FPS; te = miss_eff(t) if t > 0 else t
                return GP + CR * (dr_m * te) + Vector((0, 0, -V_ * te)), te
            for fr in range(f1 + 1, gf(SHOW1 + 2) + 1):
                loc, te = miss_loc(G0 + fr - 1); g.location = loc
                g.rotation_euler = (p_main - loc).normalized().to_track_quat('Z', 'Y').to_euler(); g.rotation_euler.rotate_axis('Z', sp_m * te)
                g.keyframe_insert('location', frame=fr); g.keyframe_insert('rotation_euler', frame=fr)
            LP, _ = miss_loc(G_LAND)
            print('LOG miss gap(u) tip→glyph', round((GP - TIP).dot(CR), 3), 'land', tuple(round(v, 2) for v in LP), 'fall', round(GP.z - LP.z, 2), flush=True)
            for fc in C.fcurves(g):
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        else:
            o_, rx, ry, rz = fl_off(0.0)
            post = ((3, CR * 0.10 + Vector((0, 0, 0.10)), ry * 0.6 + 0.10, rx - 0.35, rz - 0.30), (7, CR * 0.17 + Vector((0, 0, 0.13)), 0.06, rx - 0.50, rz - 0.42),
                    (12, CR * 0.20 + Vector((0, 0, 0.14)), -0.03, rx - 0.38, rz - 0.36), (24, CR * 0.20 + Vector((0, 0, LIFT)), 0.0, -0.10, -0.16))
            for df, off, a1, a2, a3 in post: kset(f1 + df, off, a1, a2, a3)
            kset(gf(SHOW1 + 2), CR * 0.22 + Vector((0, 0, LIFT * 1.35)), 0.0, -0.04, -0.08)
            for fc in C.fcurves(g):
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER' if kp.co[0] > f1 + 0.5 else 'LINEAR'
    for fc in ([] if OV.get('flutter') else C.fcurves(g)):       # 指に触れたら、ふわっと少し持ち上がる（ゆっくり減速する小さな上昇。跳ねない）
        for kp in fc.keyframe_points:
            if kp.co[0] >= gf(G_TOUCH) - 0.5: kp.interpolation = 'SINE'; kp.easing = 'EASE_OUT'
    if OV.get('miss'):
        # 2B：下に積もった灰の字（前の曲の歌詞のかけらを、読む順にゆるく並べたまま寝かせる）。「彩」はこの上で止まる。t5（ティルトダウン）でだけ写す
        def heap_z(P):
            r2 = (P.x - LP.x) ** 2 + (P.y - LP.y) ** 2; return LP.z - 0.30 * GLYPH_SIZE - 0.035 * r2
        PHRH = [''.join(c_ for c_ in l_.strip() if c_.strip() and c_ not in '、。,.・…「」『』!?！？/／' and not c_.isascii()) for l_ in open(os.path.join(cfg['root'], 'assets', 'past_lyric_phrases.txt'), encoding='utf-8') if l_.strip() and not l_.startswith('#')]
        PHRH = [p_ for p_ in PHRH if len(p_) >= 3]; rh = random.Random(OV['miss'].get('heap_seed', 52)); n_h = 0
        s5_ = [s_ for s_ in SHOTS if s_['name'] == 't5'][0]; P5_ = cam_pos(SHOTS[1], 1.0)[0]
        HV2 = (cfg.get('words_v2') or {}).get('heap')       # words_v2：数は heap_n×k、置き場は塊（いくつかの中心のまわり）と散らばりを混ぜ、句の向き・字の間をばらばらに
        if HV2: rh = random.Random(HV2.get('seed', 1127)); HCN = [(OV['miss'].get('heap_r', 6.0) * math.sqrt(rh.random()), rh.uniform(0, 2 * math.pi)) for _ in range(HV2.get('n_clump', 7))]
        HN = int(round(OV['miss'].get('heap_n', 150) * (HV2.get('k', 1.5) if HV2 else 1.0)))
        while n_h < HN:
            r_ = OV['miss'].get('heap_r', 6.0) * math.sqrt(rh.random()); a_h = rh.uniform(0, 2 * math.pi)
            c0 = LP + Vector((r_ * math.cos(a_h), r_ * math.sin(a_h), 0)); t_ = rh.choice(PHRH)
            if HV2 and rh.random() < HV2.get('p_clump', 0.55):
                rc_, ac_ = rh.choice(HCN); c0 = LP + Vector((rc_ * math.cos(ac_), rc_ * math.sin(ac_), 0)) + Vector((rh.gauss(0, 1.0), rh.gauss(0, 1.0), 0)) * HV2.get('clump_s', 0.9)
            if len(t_) > 5: k_ = rh.randint(0, len(t_) - 3); t_ = t_[k_:k_ + rh.randint(2, 5)]
            szh = rh.uniform(0.30, 0.62) * GLYPH_SIZE; dirh = Vector((math.cos(a_h + 1.6), math.sin(a_h + 1.6), 0)) * (1 if rh.random() < 0.5 else -1); dirh = dirh.lerp(CR, 0.6 if not HV2 else HV2.get('align', 0.2)).normalized()
            for j, ch in enumerate(t_):
                P = c0 + dirh * (j * szh * (1.08 if not HV2 else rh.uniform(1.0, 1.35))) + Vector((rh.uniform(-0.08, 0.08), rh.uniform(-0.08, 0.08), 0)) * szh * (1 if not HV2 else 2.0); P.z = heap_z(P) - rh.uniform(0.0, 0.35) * GLYPH_SIZE
                o_, m_ = glyph(ch, szh * rh.uniform(0.92, 1.08), P, fm_col, rh.uniform(*OV['miss'].get('heap_emit', (0.12, 0.24))), name='heap', face=P5_)
                o_.rotation_euler.rotate_axis('X', rh.uniform(-0.45, 0.25)); o_.rotation_euler.rotate_axis('Y', rh.uniform(-0.35, 0.35)); o_.rotation_euler.rotate_axis('Z', rh.uniform(-0.5, 0.5))
                show_only(o_, s5_['ga'], s5_['gb']); n_h += 1
        print('LOG miss heap', n_h, flush=True)
    NEAR_ = ((2.7, -0.9, 1.5, 0.75), (1.0, -1.9, 0.8, 0.85), (-1.7, -2.0, 2.2, 0.7), (-2.3, 1.8, 1.2, 0.8), (3.6, -2.3, 2.8, 0.9), (-3.6, -0.5, 3.0, 0.8), (0.3, 2.9, 2.0, 0.7))
    if OV.get('flutter'):     # 同じ奥行きを落ちる字を上下に広く散らし、絶えず通るように（7.5 秒で 13 単位落ちるので縦に 14 単位ぶん）。指先と「彩」の通り道は空ける
        rf = random.Random(71); NEAR_ = tuple((rf.uniform(-3.8, 3.8), rf.uniform(-2.5, 11.5), rf.uniform(0.6, 3.2), rf.uniform(0.6, 0.9)) for _ in range(16))
        NEAR_ = tuple(n for n in NEAR_ if not (abs(n[0]) < 1.0 and -1.5 < n[1] < 3.0))
    for k_, (dx, dz, dd, sz) in enumerate(NEAR_):
        # 同じ奥行きのあたりを一緒に沈む字（「言」だけが降ってくるように見せない）
        b_ = GP + CR * dx + Vector((0, 0, dz)) - (p_main - GP).normalized() * dd
        o_, _ = glyph(rng.choice(CHARS), sz, b_, fm_col, 0.5, name='near', face=p_main); v_ = VS * rng.uniform(0.85, 1.15); r_ = o_.rotation_euler.copy()
        if OV.get('flutter'):      # まわりの字も同じ落ち方（速さ・振れ・周期はそれぞれ）。「彩」だけが特別に運ばれてくるように見せない
            vv = V_ * rng.uniform(0.75, 1.2); ww = 2 * math.pi / rng.uniform(0.85, 1.25); aa = A_ * rng.uniform(0.75, 1.15); ph = rng.uniform(0, 6.28)
            for fr in range(gf(SHOW0 - 8), gf(SHOW1 + 2) + 1, 2):
                tt = (fr - gf(G_TOUCH)) / FPS; th = ww * tt + ph
                if OV.get('fl_straight'):
                    if OV.get('miss'):      # 2B：まわりの字も下の灰の字の上に着いて止まる（積もる）
                        zl_ = heap_z(b_) + 0.25 * sz; tl_ = max(0.05, (b_.z - zl_) / vv + 0.35); tt = miss_eff(tt, tl_, 0.35) if tt > 0 else tt
                    dr_, sp_ = straight_k(vv, ph); o_.location = b_ + Vector((0, 0, -vv * tt)) + CR * (dr_ * tt); o_.rotation_euler = r_; o_.rotation_euler.rotate_axis('Z', sp_ * tt)
                    o_.keyframe_insert('location', frame=fr); o_.keyframe_insert('rotation_euler', frame=fr); continue
                o_.location = b_ + Vector((0, 0, -vv * tt - 0.16 * GLYPH_SIZE * math.cos(2 * th))) - CR * aa * math.sin(th) + ax_d * 0.25 * GLYPH_SIZE * math.sin(0.8 * ww * tt + ph); o_.rotation_euler = r_
                o_.rotation_euler.rotate_axis('Y', 0.30 * math.sin(th + 0.4)); o_.rotation_euler.rotate_axis('X', 0.27 * math.cos(th)); o_.rotation_euler.rotate_axis('Z', 0.28 * math.cos(th) + 0.15 * tt)      # 本体と同じ揺れの大きさ
                o_.keyframe_insert('location', frame=fr); o_.keyframe_insert('rotation_euler', frame=fr)
        else:
            gkey(o_, b_, r_, ((SHOW0 - 8, Vector((0, 0, v_ * t_pre)), rng.uniform(-0.1, 0.1)), (SHOW1 + 2, Vector((0, 0, -v_ * gt(SHOW1 + 2 - G_TOUCH))) + CR * rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1))))
        s3_ = [s_ for s_ in SHOTS if s_['name'] == 't3'][0]
        for fr_h, hid in ((1, False), (gf(s3_['ga']), True), (gf(s3_['gb']), False)): o_.hide_render = hid; o_.keyframe_insert('hide_render', frame=fr_h)
    col = wm.node_tree.nodes['col'].outputs[0]; em = wm.node_tree.nodes['emit'].outputs[0]
    WARM = (1.0, 0.62, 0.30, 1); G_W = tg(75.8824)
    if OV.get('miss'):      # 2B：灯らない。色は 2D で付ける（ここでは見分けるための緑一色。tools/sec2b_2d.py がこの緑を拾って「彩」の色／灰に置き換える）
        col.default_value = tuple(OV['miss'].get('key_col', (0.0, 1.0, 0.0))) + (1,); em.default_value = OV['miss'].get('key_emit', 0.62)
    for gg, c_, e_ in (() if OV.get('miss') else  ((G_TOUCH, fm_col, 0.55),) + (((G_TOUCH + 2, (1.0, 0.86, 0.70, 1), 1.25), (G_TOUCH + 7, (0.95, 0.80, 0.68, 1), 0.85)) if OV.get('poke') else ()) + ((G_TOUCH + 14, (1.0, 0.76, 0.50, 1), 1.35), (G_W - 2, (1.0, 0.72, 0.44, 1), 1.45),
                       (G_W + 16, WARM, 2.3), (G_OUT + 1, WARM, 2.4), (G_OUT + 3, WARM, 1.7), (G_OUT + 7, WARM, 2.2), (SHOW1 + 2, WARM, 2.3))):      # じわっと灯る（強く光らせない）
        col.default_value = c_; col.keyframe_insert('default_value', frame=gf(gg)); em.default_value = e_; em.keyframe_insert('default_value', frame=gf(gg))
    g.location = GP; g.rotation_euler = rot0; bpy.context.view_layer.update()
    hal, amt, _ = halo_plane('halo', GP - (p_main - GP).normalized() * 0.06, (1.0, 0.62, 0.30, 1), p_main)
    hal.parent = g; hal.matrix_parent_inverse = (Matrix.Translation(GP) @ rot0.to_matrix().to_4x4()).inverted()      # g にはキーがあるので、行列は式で作る
    if OV.get('miss'): hal.hide_render = True
    HS = OV.get('halo_k', 1.0)
    for gg, s_, a_ in ((G_TOUCH, 0.3, 0.0), (G_TOUCH + 16, 1.0, 0.26), (G_W - 2, 1.15, 0.26), (G_W + 18, 2.3, 0.40), (tg(77.6) - 1, 2.4, 0.40), (tg(77.6), 1.15, 0.28), (G_OUT + 1, 1.15, 0.28),
                       (G_OUT + 3, 0.9, 0.2), (G_OUT + 7, 1.15, 0.27), (SHOW1 + 2, 1.2, 0.27)):
        hal.scale = (s_ * HS,) * 3; hal.keyframe_insert('scale', frame=gf(gg))
        amt.inputs[1].default_value = a_; amt.inputs[1].keyframe_insert('default_value', frame=gf(gg))
    # 肩越しのショットでは、字をそのカメラへ向け直す（1 コマで跳ぶ。切り替えと同じコマ）
    s3 = [s for s in SHOTS if s['name'] == 't3'][0]
    rot3 = (s3['p'] - GP).normalized().to_track_quat('Z', 'Y').to_euler()
    # → 回転のキーは上で打ってあるので、別の親（空）で向きだけ切り替える
    g.location = GP; g.rotation_euler = rot0
    piv = bpy.data.objects.new('gpiv', None); scn.collection.objects.link(piv); piv.location = GP; bpy.context.view_layer.update()
    g.parent = piv; g.matrix_parent_inverse = Matrix.Translation(GP).inverted()
    dq = rot3.to_quaternion() @ rot0.to_quaternion().inverted()
    piv.rotation_mode = 'QUATERNION'
    for gg, q in ((SHOW0, Quaternion()), (s3['ga'] - 1, Quaternion()), (s3['ga'], dq), (s3['gb'] - 1, dq), (s3['gb'], Quaternion())):
        piv.rotation_quaternion = q; piv.keyframe_insert('rotation_quaternion', frame=gf(gg))
    lin(piv, 'CONSTANT')
    if OV.get('miss'):      # t5：t2 の終わりのカメラの位置のまま、首だけ振って「彩」を画の中心に置き続ける（着いたら止まる）。ピントも字に
        s5 = [s_ for s_ in SHOTS if s_['name'] == 't5'][0]; P5 = cam_pos(SHOTS[1], 1.0)[0]; cd5 = cam.data
        AO = Vector(OV['miss'].get('aim_off', (0, 0, 0)))
        for gg in range(s5['ga'], s5['gb']):
            loc, _ = miss_loc(min(gg, G_LAND)); tq = loc + AO
            cam.location = P5; cam.rotation_euler = (tq - P5).to_track_quat('-Z', 'Y').to_euler()
            cam.keyframe_insert('location', frame=gf(gg)); cam.keyframe_insert('rotation_euler', frame=gf(gg))
            cd5.dof.focus_distance = (loc - P5).length; cd5.dof.keyframe_insert('focus_distance', frame=gf(gg))
        lin(cam); lin(cam.data)
        print('LOG miss t5 tilt deg', round(math.degrees((miss_loc(s5['ga'])[0] - P5).angle(miss_loc(G_LAND)[0] - P5)), 1), flush=True)
if SEQ == 'nod' and VAR == 'sil':     # 横顔の向こうに、彩りの光の面（輪郭を黒く抜くための明かり）
    sh0 = SHOTS[0]; loc = sh0['tgt'] + sh0['fwd'] * 14 - sh0['right'] * 2.2
    hal, amt, em_ = halo_plane('backglow', loc, (1.0, 0.74, 0.50, 1), sh0['p']); hal.scale = (8.5,) * 3; amt.inputs[1].default_value = 0.9; em_.inputs['Strength'].default_value = 1.3

# ================= 光と明るさ =================
# トゥーン材質に 2 つ足す：stg_tint（リムの手前で掛ける色＝体の明るさ・色味）と、リムの色・幅。キーで時間変化させる
MATS = T.STATE['toon_mats']
def _prep(m):
    nt = m.node_tree; N = nt.nodes; L = nt.links
    em = [n for n in N if n.type == 'EMISSION'][0]
    scr = [n for n in N if n.type == 'MIX' and n.blend_type == 'SCREEN']
    lk = None
    if scr: lk = [l for l in L if l.to_node == scr[0] and l.to_socket.name == 'A' and l.to_socket.enabled][0]
    else: lk = [l for l in L if l.to_node == em and l.to_socket.name == 'Color'][0]
    src, dst = lk.from_socket, lk.to_socket; L.remove(lk)
    mul = T.nn(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs['Factor'].default_value = 1
    tint = T.nn(nt, 'ShaderNodeRGB'); tint.name = 'stg_tint'; tint.outputs[0].default_value = (1, 1, 1, 1)
    L.new(src, [s for s in mul.inputs if s.name == 'A' and s.enabled][0]); L.new(tint.outputs[0], [s for s in mul.inputs if s.name == 'B' and s.enabled][0])
    L.new([s for s in mul.outputs if s.enabled][0], dst)
    if scr:
        rc = T.nn(nt, 'ShaderNodeRGB'); rc.name = 'stg_rimcol'; rc.outputs[0].default_value = T.RIM_COL
        L.new(rc.outputs[0], [s for s in scr[0].inputs if s.name == 'B' and s.enabled][0])
        for n in N:
            if n.type == 'MATH' and n.operation == 'GREATER_THAN' and any(l.from_node.type == 'LAYER_WEIGHT' for l in L if l.to_node == n): n.name = 'stg_rimw'
for m in MATS: _prep(m)
def key_node(node_name, keys, interp='LINEAR', rgb=False, inp=None):
    """keys＝[(g, 値)]。全部のトゥーン材質の同じ名前のノードへ打つ"""
    for m in MATS:
        N = m.node_tree.nodes
        if node_name not in N: continue
        s = N[node_name].inputs[inp] if inp is not None else N[node_name].outputs[0]
        for gg, v in keys:
            s.default_value = (tuple(v) + (1,)) if rgb else v; s.keyframe_insert('default_value', frame=max(1, gf(gg)))
        lin(m.node_tree, interp)
def key_exposure(keys, interp='LINEAR'):
    for gg, v in keys:
        scn.view_settings.exposure = v; scn.view_settings.keyframe_insert('exposure', frame=max(1, gf(gg)))
    lin(scn, interp)

key = W.key_light(scn); key.data.use_shadow = False
def aim_key(d):       # d＝被写体から光への向き（世界）
    key.rotation_euler = Vector(d).normalized().to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update()
RIMW = 0.62; RIM_DIR = (0.5, 0.8, 0.5); RIM_E = 4
if SEQ == 'touch':
    aim_key((-0.5, 0.2, 0.8)); RIM_DIR = tuple(TIP_D * 0.5 + Vector((-0.45, 0, 0.75))); RIMW = 0.50; RIM_E = 0
    COOL = (0.40, 0.44, 0.62); WARMT = (0.86, 0.66, 0.52); SIL = (0.085, 0.075, 0.095)
    s3 = [s for s in SHOTS if s['name'] == 't3'][0]
    if OV.get('miss'):      # 2B：触れないので灯らない。体は冷たい影の色のまま、縁の光はごく弱い白
        key_node('stg_rimcol', [(SHOW0, (0.80, 0.82, 0.88))], rgb=True)
        key_node('stg_tint', [(SHOW0, COOL)], rgb=True)
        key_node('rim_amount', [(SHOW0, OV['miss'].get('rim', 0.0))])
    else:
        key_node('stg_rimcol', [(SHOW0, (1.0, 0.70, 0.42))], rgb=True)
        key_node('stg_tint', [(SHOW0, COOL), (G_TOUCH, COOL), (G_TOUCH + 14, (0.58, 0.52, 0.56)), (s3['ga'] - 1, WARMT), (s3['ga'], SIL), (s3['gb'] - 1, SIL), (s3['gb'], WARMT), (SHOW1 + 2, WARMT)], rgb=True)
        key_node('rim_amount', [(SHOW0, 0.0), (G_TOUCH, 0.0), (G_TOUCH + 14, 0.6), (G_TOUCH + 20, 0.6), (s3['ga'] - 1, 0.85), (s3['ga'], 0.6), (s3['ga'] + 16, 1.0), (s3['gb'], 1.0), (G_OUT + 2, 1.0), (G_OUT + 4, 0.5), (G_OUT + 7, 0.9)])
    # 切り替えのコマは補間させない
    for m in MATS:
        for fc in C.fcurves(m.node_tree):
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) in (gf(s3['ga'] - 1), gf(s3['gb'] - 1)): kp.interpolation = 'CONSTANT'
elif SEQ == 'nod':
    sh0 = SHOTS[0]
    if VAR == 'sil':
        aim_key(sh0['fwd'] + Vector((0, 0, 0.3))); RIM_DIR = tuple(sh0['fwd'] * 0.9 + Vector((0, -0.3, 0.3))); RIMW = 0.72; RIM_E = 0
        key_node('stg_tint', [(SHOW0, (0.0, 0.0, 0.0))], rgb=True); key_node('stg_rimcol', [(SHOW0, (1.0, 0.80, 0.60))], rgb=True)
        key_node('rim_amount', [(SHOW0, 0.3)])
    else:
        aim_key(sh0['fwd'] * 0.8 + sh0['right'] * 0.5 + Vector((0, 0, 0.5))); RIM_DIR = tuple(sh0['fwd'] * 0.75 + sh0['right'] * 0.55 + Vector((0, 0, 0.35))); RIMW = 0.50; RIM_E = 3
        TN_ = (0.46, 0.47, 0.60); gb_ = tg(93.2353)
        key_node('stg_tint', [(SHOW0, TN_), (gb_ - 2, TN_), (gb_ + 1, (0.66, 0.64, 0.72)), (gb_ + 10, (0.52, 0.52, 0.64))], rgb=True)
        key_node('stg_rimcol', [(SHOW0, (1.0, 0.86, 0.70))], rgb=True)
        key_node('rim_amount', [(SHOW0, 0.75), (gb_ - 2, 0.75), (gb_ + 1, 1.0), (gb_ + 10, 0.85)])
        key_exposure([(SHOW0, 0.0), (gb_ - 2, 0.0), (gb_ + 2, 0.32), (gb_ + 14, 0.08)])       # うなずきの底で、まわりの光が一度だけ脈打つ
elif SEQ == 'clasp':
    sh0 = SHOTS[0]
    aim_key(sh0['fwd'] * 0.7 - sh0['right'] * 0.6 + Vector((0, 0, 0.5))); RIM_DIR = tuple(sh0['fwd'] * 0.7 - sh0['right'] * 0.6 + Vector((0, 0, 0.4))); RIMW = 0.50; RIM_E = 3
    TN_ = (0.52, 0.52, 0.64); gd = tg(96.8)
    if not cfg.get('pillar'):
        key_node('stg_tint', [(SHOW0, TN_), (tg(96.1), TN_), (tg(96.1) + 3, (0.70, 0.66, 0.70)), (gd, (0.56, 0.55, 0.64)), (SHOW1, (0.46, 0.48, 0.62))], rgb=True)
        key_node('stg_rimcol', [(SHOW0, (1.0, 0.86, 0.70)), (gd, (1.0, 0.86, 0.70)), (SHOW1, (0.62, 0.74, 1.0))], rgb=True)
        key_node('rim_amount', [(SHOW0, 0.8), (tg(96.1), 0.8), (tg(96.1) + 3, 1.0), (gd, 0.9), (SHOW1, 0.55)])
        key_exposure([(SHOW0, 0.0), (gd, 0.0), (SHOW1, -1.7)])                                 # 溜めで光を落とす
    else:
        # 柱の版（conte_v6_fix §0）：2 版目の露出 −1.7（96.8→98.8）を人物の色（tint・縁の光）にだけ掛け、柱・背景には掛けない（98.8 で柱がいちばん明るい）
        def ek(g_): return 2.0 ** (-1.7 * max(0.0, min(1.0, (g_ - gd) / (G88 - gd))))
        def lerp3(a_, b_, u_): return tuple(x + (y - x) * u_ for x, y in zip(a_, b_))
        TK = [(SHOW0, TN_), (tg(96.1), TN_), (tg(96.1) + 3, (0.70, 0.66, 0.70)), (gd, (0.56, 0.55, 0.64))]
        TK += [(gd + k_, lerp3((0.56, 0.55, 0.64), (0.46, 0.48, 0.62), k_ / (G88 - gd))) for k_ in range(6, G88 - gd + 1, 6)] + [(G88, (0.46, 0.48, 0.62))]
        key_node('stg_tint', [(g_, tuple(c * ek(g_) for c in v_)) for g_, v_ in TK], rgb=True)
        RC = [(SHOW0, (1.0, 0.86, 0.70)), (gd, (1.0, 0.86, 0.70))] + [(gd + k_, lerp3((1.0, 0.86, 0.70), (0.62, 0.74, 1.0), k_ / (G88 - gd))) for k_ in range(6, G88 - gd + 1, 6)] + [(G88, (0.62, 0.74, 1.0))]
        key_node('stg_rimcol', [(g_, tuple(c * ek(g_) for c in v_)) for g_, v_ in RC], rgb=True)
        key_node('rim_amount', [(SHOW0, 0.8), (tg(96.1), 0.8), (tg(96.1) + 3, 1.0), (gd, 0.9), (G88, 0.55)])
        key_exposure([(SHOW0, 0.0), (G88, 0.0)])
elif SEQ == 'sabi':
    aim_key((0.6, -0.6, 0.5)); RIM_DIR = (-0.75, 0.55, 0.35); RIMW = 0.55; RIM_E = 4
    ga_, gb2 = tg(99.2), tg(100.9); gc, gd = tg(120.9), tg(126.5); DK = (0.46, 0.48, 0.62); NM = (0.74, 0.74, 0.80)
    key_node('stg_tint', [(SHOW0, DK), (ga_, DK), (gb2, NM), (gc, NM), (gd, (0.92, 0.80, 0.70))], rgb=True)             # 光はゆっくり差す。彩りが：暖かい明かりに包まれていく
    key_node('stg_rimcol', [(SHOW0, T.RIM_COL[:3]), (gc, T.RIM_COL[:3]), (gd, (1.0, 0.82, 0.60))], rgb=True)
    key_node('rim_amount', [(SHOW0, 0.45), (ga_, 0.45), (gb2, 0.8), (gc, 0.8), (gd, 1.0)])
    key_exposure([(SHOW0, -1.3), (ga_, -1.3), (gb2, 0.0), (gc, 0.0), (gd, 0.22)])
    if cfg.get('taste') == 'b':
        # Bメロの画づくり：光は被写体の向こう・歌詞の側（画面の左奥）から。体の大半は影の色、縁だけ光る。「光が差す」は縁の光で表し、全体は明るくしない
        RIM_E = 0; RIMW = cfg.get('rimw_b', 0.50); kd, rd = [], []
        for sh in SHOTS:
            sg_ = 1.0 if (cfg.get('hit') == 2 or cfg.get('sx_left_all') is not None) else -1.0          # 光は字のある側（第 2 版は画面の右奥）から
            if sh.get('spec'): sg_ = 1.0 if sh['sx'] > 0 else -1.0
            sh['kv'] = (sh['fwd'] * 0.8 + sh['right'] * (0.5 * sg_) + Vector((0, 0, 0.5))).normalized(); sh['rv'] = (sh['fwd'] * 0.75 + sh['right'] * (0.55 * sg_) + Vector((0, 0, 0.35))).normalized()
            kv = (sh['fwd'] * 0.8 + sh['right'] * (0.5 * sg_) + Vector((0, 0, 0.5))).normalized(); rv = (sh['fwd'] * 0.75 + sh['right'] * (0.55 * sg_) + Vector((0, 0, 0.35))).normalized()
            for g_ in (sh['ga'], sh['gb'] - 1):
                aim_key(kv); key.keyframe_insert('rotation_euler', frame=gf(g_)); kd.append((g_, kv)); rd.append((g_, rv))
        lin(key)
        for c_i in range(3):
            key_node('key_dir', [(g_, v_[c_i]) for g_, v_ in kd], inp=c_i); key_node('rim_dir', [(g_, v_[c_i]) for g_, v_ in rd], inp=c_i)
        DKb = tuple(cfg.get('dk_b', (0.26, 0.27, 0.38))); NMb = tuple(cfg.get('nm_b', (0.42, 0.42, 0.55))); WMb = tuple(cfg.get('wm_b', (0.58, 0.51, 0.50)))
        key_node('stg_tint', [(SHOW0, DKb), (ga_, DKb), (gb2, NMb), (gc, NMb), (gd, WMb)], rgb=True)
        key_node('stg_rimcol', [(SHOW0, (1.0, 0.86, 0.70)), (gc, (1.0, 0.86, 0.70)), (gd, (1.0, 0.78, 0.55))], rgb=True)
        key_node('rim_amount', [(SHOW0, 0.35), (ga_, 0.35), (gb2, 0.9), (gc, 0.9), (gd, 1.0)])
        key_exposure([(SHOW0, -0.8), (ga_, -0.8), (gb2, 0.0), (gc, 0.0), (gd, 0.25)])
        if cfg.get('hit'):       # 歌えよ！の頭：1〜2 コマで逆光が入り、縁が白く立つ。体の面は影のまま、背景も暗いまま
            gh = tg(99.7059) - 1; DKh = (0.17, 0.18, 0.27)
            key_node('stg_tint', [(SHOW0, DKh), (ga_, DKh), (gh, DKh), (gh + 2, NMb)], rgb=True)
            key_node('stg_rimcol', [(SHOW0, (1.0, 0.86, 0.70)), (gh, (1.0, 0.86, 0.70)), (gh + 2, (1.0, 0.97, 0.90)), (gh + 20, (1.0, 0.88, 0.74))], rgb=True)
            key_node('rim_amount', [(SHOW0, 0.25), (ga_, 0.25), (gh, 0.25), (gh + 2, 1.0)])
            key_node('stg_rimw', [(SHOW0, RIMW), (gh, RIMW), (gh + 2, 0.26), (gh + 20, 0.38)], inp=1)
            key_exposure([(SHOW0, -1.25), (ga_, -1.25), (gh, -1.25), (gh + 2, 0.22), (gh + 12, 0.0)])
            if cfg.get('hit') == 2:      # 顔だけ面を起こす（口元と目が読めるように）。体の面は影のまま
                FT = tuple(cfg.get('face_tint', (0.70, 0.67, 0.76)))
                for m in MATS:
                    if m.name.split('.')[0].replace('_toon', '') not in T.FACE_MATS: continue
                    n_ = m.node_tree.nodes['stg_tint'].outputs[0]
                    for g_, v_ in ((SHOW0, DKh), (ga_, DKh), (gh, DKh), (gh + 2, FT), (gb2, FT)): n_.default_value = tuple(v_) + (1,); n_.keyframe_insert('default_value', frame=max(1, gf(g_)))
                    lin(m.node_tree)
        else: key_node('stg_rimw', [(SHOW0, RIMW), (gc, RIMW), (gd, cfg.get('rimw_iro', 0.34))], inp=1)        # 彩りが：字の灯りを受けて、縁の光が広がる（全体は明るくしない）
elif SEQ == 'uta':
    ga_, gb2 = tg(99.2), tg(100.9)          # 光は「灯る」ではなく、顔が上がるのに合わせてゆっくり差す
    if VAR == 'b':
        aim_key((-0.25, -0.9, 0.45)); RIM_DIR = (-0.2, -0.85, 0.45); RIMW = 0.55; RIM_E = 2
        key_node('stg_rimcol', [(SHOW0, (0.72, 0.78, 0.95))], rgb=True)
        key_node('stg_tint', [(SHOW0, (0.34, 0.36, 0.48)), (ga_, (0.34, 0.36, 0.48)), (gb2, (0.64, 0.65, 0.74))], rgb=True)
        key_node('rim_amount', [(SHOW0, 0.25), (ga_, 0.25), (gb2, 0.55)])
        key_exposure([(SHOW0, -1.2), (ga_, -1.2), (gb2, 0.0)])
    else:
        mir = -1 if VAR in ('c', 'd') else 1          # c・d はカメラが本人の右前なので、光も左右を入れ替える
        aim_key(OV.get('key_dir', (-0.6 * mir, -0.6, 0.5))); RIM_DIR = tuple(OV.get('rim_dir', (0.75 * mir, 0.55, 0.35))); RIMW = 0.55; RIM_E = 5
        DK = (0.46, 0.48, 0.62)
        key_node('stg_tint', [(SHOW0, DK), (ga_, DK), (gb2, (0.74, 0.74, 0.80) if VAR in ('c', 'd') else (0.84, 0.84, 0.88))], rgb=True)        # 1.0 だと撮影処理のあと顔が白く飛ぶ
        key_node('rim_amount', [(SHOW0, 0.45), (ga_, 0.45), (gb2, 0.85)])
        key_exposure([(SHOW0, -1.3), (ga_, -1.3), (gb2, 0.0)])
elif SEQ == 'talk':
    # ショットごとに光の向きを替える（サビ taste b と同じやり方）。光は被写体の向こう（言の葉の側）から：体の面は影の色、縁だけ暖かく光る
    RIM_E = 0; RIMW = 0.50; kd, rd = [], []
    SG = {'a1': -1.0, 'a2': -1.0, 'a3': 1.0, 'b1': -1.0, 'b2': -1.0}
    for sh in SHOTS:
        sg_ = SG[sh['name']]
        kv = (sh['fwd'] * 0.6 + sh['right'] * (0.6 * sg_) + Vector((0, 0, 0.55))).normalized(); rv = (sh['fwd'] * 0.8 + sh['right'] * (0.45 * sg_) + Vector((0, 0, 0.35))).normalized()
        for g_ in (sh['ga'], sh['gb'] - 1):
            aim_key(kv); key.keyframe_insert('rotation_euler', frame=gf(g_)); kd.append((g_, kv)); rd.append((g_, rv))
    lin(key)
    for c_i in range(3):
        key_node('key_dir', [(g_, v_[c_i]) for g_, v_ in kd], inp=c_i); key_node('rim_dir', [(g_, v_[c_i]) for g_, v_ in rd], inp=c_i)
    g85, g87, g88 = tg(85.5882), tg(87.3529), tg(88.2353); gfade0, gfade1 = tg(83.6), tg(85.3)
    WRT = tuple(OV.get('wrt', (0.38, 0.36, 0.44))); CLD = (0.36, 0.39, 0.52); HND = (0.40, 0.42, 0.55); END = (0.46, 0.47, 0.60)
    SIL_ = tuple(OV.get('a1_tint', (0.13, 0.12, 0.16)))
    key_node('stg_tint', [(SHOW0, SIL_), (G_A2 - 1, SIL_), (G_A2, WRT), (gfade0, WRT), (gfade1, CLD), (G_B1 - 1, CLD), (G_B1, HND), (g88, HND), (SHOW1 + 2, END)], rgb=True)
    key_node('stg_rimcol', [(SHOW0, (1.0, 0.80, 0.58)), (gfade0, (1.0, 0.80, 0.58)), (gfade1, (0.66, 0.74, 0.95)), (G_B1 - 1, (0.66, 0.74, 0.95)), (G_B1, (1.0, 0.84, 0.66)), (SHOW1 + 2, (1.0, 0.86, 0.70))], rgb=True)
    # 今でも：繰り返しのたびに、手の縁の光が一度ふくらむ（少しずつ強く）
    RA1 = OV.get('a1_rim', 0.35)
    key_node('rim_amount', [(SHOW0, RA1), (G_A2 - 1, RA1), (G_A2, 0.75), (gfade0, 0.75), (gfade1, 0.5), (G_B1 - 1, 0.5), (G_B1, 0.45), (g85 + 3, 0.80), (g85 + 22, 0.58), (G_B2 - 1, 0.58), (g87 + 3, 0.92), (g87 + 18, 0.74), (g88, 0.74), (g88 + 4, 1.0), (SHOW1 + 2, 0.85)])
    key_exposure([(SHOW0, 0.0), (gfade0, 0.0), (gfade1, -0.45), (G_B1 - 1, -0.45), (G_B1, -0.30), (g87, -0.15), (SHOW1 + 2, 0.0)])
if SEQ == 'talk2':
    RIM_E = 0; RIMW = 0.50; kd, rd = [], []
    for sh in SHOTS:
        sg_ = 1.0 if sh['sx'] < 0 else -1.0          # 光は画面の空いている側（歌詞の側）の奥から
        kv = (sh['fwd'] * 0.6 + sh['right'] * (0.6 * sg_) + Vector((0, 0, 0.55))).normalized(); rv = (sh['fwd'] * 0.8 + sh['right'] * (0.45 * sg_) + Vector((0, 0, 0.35))).normalized()
        for g_ in (sh['ga'], sh['gb'] - 1):
            aim_key(kv); key.keyframe_insert('rotation_euler', frame=gf(g_)); kd.append((g_, kv)); rd.append((g_, rv))
    lin(key)
    for c_i in range(3):
        key_node('key_dir', [(g_, v_[c_i]) for g_, v_ in kd], inp=c_i); key_node('rim_dir', [(g_, v_[c_i]) for g_, v_ in rd], inp=c_i)
    DK0 = (0.30, 0.31, 0.42); MID = (0.40, 0.40, 0.52); END = (0.46, 0.47, 0.60)
    key_node('stg_tint', [(SHOW0, DK0), (tg(80.3), DK0), (tg(84.5), MID), (tg(88.4), END), (SHOW1 + 2, END)], rgb=True)
    key_node('stg_rimcol', [(SHOW0, (1.0, 0.80, 0.58)), (tg(83.0), (1.0, 0.78, 0.66)), (tg(88.4), (1.0, 0.86, 0.70))], rgb=True)
    key_node('rim_amount', [(SHOW0, 0.55), (tg(80.3), 0.55), (tg(85.0), 0.95), (tg(88.0), 0.85), (SHOW1 + 2, 0.75)])
    key_exposure([(SHOW0, -0.35), (tg(80.3), -0.35), (tg(85.5), 0.0), (SHOW1 + 2, 0.0)])
if SEQ == 'talk3':
    # 光は昇る彩りの側から：d1〜d4 は画面の空いている側の奥、d5・d6 は前上の明かり（LIGHT_UP）から。体の面は影の色、縁だけ暖かく光る
    RIM_E = 0; RIMW = 0.50; kd, rd = [], []
    KV_T = Vector((-0.5, 0.2, 0.8)).normalized(); RV_T = (TIP_D * 0.5 + Vector((-0.45, 0, 0.75))).normalized()       # touch の光の向き（fix3-2：78.83〜79.23 に talk3 へ混ぜる）
    for sh in SHOTS:
        if sh['name'] == 'd1':
            sg_ = 1.0 if sh['sx'] < 0 else -1.0
            kv = (sh['fwd'] * 0.6 + sh['right'] * (0.6 * sg_) + Vector((0, 0, 0.55))).normalized(); rv = (sh['fwd'] * 0.8 + sh['right'] * (0.45 * sg_) + Vector((0, 0, 0.35))).normalized()
            for g_, a_, b_ in ((sh['ga'], KV_T, RV_T), (tg(78.83), KV_T, RV_T), (tg(79.23), kv, rv), (sh['gb'] - 1, kv, rv)):
                aim_key(a_); key.keyframe_insert('rotation_euler', frame=gf(g_)); kd.append((g_, a_)); rd.append((g_, b_))
            continue
        if sh['name'] == 'd6':      # 右上（画面）から手のひらへ琥珀の光（87.5〜87.9 に入る）
            upv_ = sh['right'].cross(sh['fwd']).normalized(); kv = (sh['right'] * 0.55 + upv_ * 0.7 - sh['fwd'] * 0.35).normalized(); rv = (sh['right'] * 0.6 + upv_ * 0.5 + sh['fwd'] * 0.6).normalized()
        elif sh['name'] == 'd5':
            kv = Vector((0, 0, 1)); rv = Vector((0, 0, 1))
        else:
            sg_ = 1.0 if sh['sx'] < 0 else -1.0
            kv = (sh['fwd'] * 0.6 + sh['right'] * (0.6 * sg_) + Vector((0, 0, 0.55))).normalized(); rv = (sh['fwd'] * 0.8 + sh['right'] * (0.45 * sg_) + Vector((0, 0, 0.35))).normalized()
        for g_ in (sh['ga'], sh['gb'] - 1):
            aim_key(kv); key.keyframe_insert('rotation_euler', frame=gf(g_)); kd.append((g_, kv)); rd.append((g_, rv))
    lin(key)
    for c_i in range(3):
        key_node('key_dir', [(g_, v_[c_i]) for g_, v_ in kd], inp=c_i); key_node('rim_dir', [(g_, v_[c_i]) for g_, v_ in rd], inp=c_i)
    DK0 = (0.30, 0.31, 0.42); MID = (0.40, 0.40, 0.52); END = (0.46, 0.47, 0.60)
    COLD = (0.36, 0.40, 0.56); WARM6 = (0.62, 0.52, 0.46)
    WARMT_T = (0.86, 0.66, 0.52); RIMC_T = (1.0, 0.70, 0.42)          # touch の終わりの体の色・縁の光（fix3-2：78.83〜79.23 に混ぜる）
    DARK3 = tuple(OV.get('d3_tint', (0.010, 0.010, 0.014)))            # fix3-4：d3 の頭は背景の 0.6 倍以下の影。縁の光だけ細く
    # d6：87.4 は冷たい色 → 87.5〜87.9 に琥珀の光 → 88.7 から nod の頭の色（END＝TN_）へ戻す
    key_node('stg_tint', [(SHOW0, WARMT_T), (tg(78.83), WARMT_T), (tg(79.23), DK0), (tg(80.3), DK0), (G_D3 - 1, DK0), (G_D3, DARK3), (G_D4 - 1, DARK3), (G_D4, (0.36, 0.36, 0.48)), (tg(84.5), MID), (G_D6 - 1, MID),
                          (G_D6, COLD), (tg(87.9), COLD), (tg(88.9), END), (SHOW1 + 2, END)], rgb=True)
    key_node('stg_rimcol', [(SHOW0, RIMC_T), (tg(78.83), RIMC_T), (tg(79.23), (1.0, 0.76, 0.50)), (tg(83.0), (1.0, 0.72, 0.46)), (tg(85.6), (1.0, 0.66, 0.36)), (G_D6, (0.70, 0.76, 0.95)), (tg(87.9), (0.70, 0.76, 0.95)),
                            (tg(88.9), (1.0, 0.86, 0.70)), (SHOW1 + 2, (1.0, 0.86, 0.70))], rgb=True)
    key_node('rim_amount', [(SHOW0, 0.9), (tg(78.83), 0.9), (tg(79.23), 0.55), (tg(80.3), 0.6), (G_D3 - 1, 0.6), (G_D3, OV.get('d3_rim', 0.55)), (G_D4 - 1, OV.get('d3_rim', 0.55)), (G_D4, 0.8), (tg(85.0), 0.95), (G_D6, 0.5), (tg(88.9), 0.75), (SHOW1 + 2, 0.75)])
    key_node('stg_rimw', [(SHOW0, RIMW), (G_D3 - 1, RIMW), (G_D3, OV.get('d3_rimw', 0.82)), (G_D4 - 1, OV.get('d3_rimw', 0.82)), (G_D4, RIMW), (SHOW1 + 2, RIMW)], inp=1)
    # fix3-7：手と袖口だけに琥珀の光（87.5〜87.9 に入る）。手の中心からの距離で効きを落とす（胸・顎には届かない）。材質は肌と、手首に付く材質（袖口）
    gi_ = {g.index: g.name for g in body.vertex_groups}; cnt_ = {}
    for poly in body.data.polygons:
        v0_ = body.data.vertices[poly.vertices[0]]
        if not v0_.groups: continue
        gn_ = gi_.get(max(v0_.groups, key=lambda e: e.weight).group, '')
        if gn_ in ('手首.R', '手捩.R', '手捩1.R', '手捩2.R', '手捩3.R'): cnt_[poly.material_index] = cnt_.get(poly.material_index, 0) + 1
    WRM = {body.data.materials[k].name for k, n in cnt_.items() if n >= 8} | {m.name for m in MATS if m.name.split('.')[0].replace('_toon', '') in OV.get('hand_mats', ('body',))}
    print('LOG talk3 warm mats (wrist polys)', {body.data.materials[k].name: n for k, n in cnt_.items()}, '->', sorted(WRM), flush=True)
    WC = HN6.copy(); WR0, WR1 = OV.get('warm_r', (0.8, 1.7))
    for m in MATS:
        if m.name not in WRM: continue
        nt = m.node_tree; N = nt.nodes; L = nt.links
        geo = N.new('ShaderNodeNewGeometry'); dv = N.new('ShaderNodeVectorMath'); dv.operation = 'DISTANCE'; dv.inputs[1].default_value = tuple(WC)
        L.new(geo.outputs['Position'], dv.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.clamp = True; mr.inputs['From Min'].default_value = WR0; mr.inputs['From Max'].default_value = WR1; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
        L.new(dv.outputs['Value'], mr.inputs['Value'])
        wv = N.new('ShaderNodeValue'); wv.name = 'stg_warm'; wv.outputs[0].default_value = 0.0
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(mr.outputs['Result'], mu.inputs[0]); L.new(wv.outputs[0], mu.inputs[1])
        for nn, wcol in (('stg_tint', WARM6), ('stg_rimcol', (1.0, 0.66, 0.34))):
            src = N.get(nn)
            if src is None: continue
            outs = [l_.to_socket for l_ in L if l_.from_node == src]
            mx_ = N.new('ShaderNodeMix'); mx_.data_type = 'RGBA'; mx_.blend_type = 'MIX'
            rgbw = N.new('ShaderNodeRGB'); rgbw.outputs[0].default_value = tuple(wcol) + (1,)
            L.new(mu.outputs[0], mx_.inputs['Factor']); L.new(src.outputs[0], [s_ for s_ in mx_.inputs if s_.name == 'A' and s_.enabled][0]); L.new(rgbw.outputs[0], [s_ for s_ in mx_.inputs if s_.name == 'B' and s_.enabled][0])
            for to_ in outs:
                for l_ in [l_ for l_ in L if l_.from_node == src and l_.to_socket == to_]: L.remove(l_)
                L.new([s_ for s_ in mx_.outputs if s_.enabled][0], to_)
        for g_, v_ in ((G_D6, 0.0), (tg(87.5), 0.0), (tg(87.9), 1.0), (tg(88.6), 1.0), (tg(89.0), 0.0)): wv.outputs[0].default_value = v_; wv.outputs[0].keyframe_insert('default_value', frame=max(1, gf(g_)))
        nr = N.get('rim_amount')
        lin(nt)
    for m in MATS:
        for fc in C.fcurves(m.node_tree):
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) in (gf(G_D3 - 1), gf(G_D4 - 1), gf(G_D6 - 1)): kp.interpolation = 'CONSTANT'
    key_exposure([(SHOW0, 0.0), (tg(78.83), 0.0), (tg(79.23), -0.35), (tg(80.3), -0.35), (tg(85.5), 0.0), (SHOW1 + 2, 0.0)])
    BGW = scn.world.node_tree.nodes['Background'].inputs[0]       # 背景も touch の暗さから混ぜる
    for g_, v_ in ((SHOW0, BGS['touch'] + (1,)), (tg(78.83), BGS['touch'] + (1,)), (tg(79.23), tuple(cfg['bg']))): BGW.default_value = v_; BGW.keyframe_insert('default_value', frame=gf(g_))
    lin(scn.world.node_tree)
if SEQ == 'b2':      # 光は画面の空いている側の奥から（talk3 と同じ式）。色は冷たい灰（2B はほぼ無彩色。仕上げで彩度をさらに落とす）
    RIM_E = 0; RIMW = 0.50; kd, rd = [], []
    for sh in SHOTS:
        sg_ = 1.0 if sh['sx'] < 0 else -1.0
        kv = (sh['fwd'] * 0.6 + sh['right'] * (0.6 * sg_) + Vector((0, 0, 0.55))).normalized(); rv = (sh['fwd'] * 0.8 + sh['right'] * (0.45 * sg_) + Vector((0, 0, 0.35))).normalized()
        for g_ in (sh['ga'], sh['gb'] - 1):
            aim_key(kv); key.keyframe_insert('rotation_euler', frame=gf(g_)); kd.append((g_, kv)); rd.append((g_, rv))
    lin(key)
    for c_i in range(3):
        key_node('key_dir', [(g_, v_[c_i]) for g_, v_ in kd], inp=c_i); key_node('rim_dir', [(g_, v_[c_i]) for g_, v_ in rd], inp=c_i)
    SB = {s_['name']: s_ for s_ in SHOTS}; g4, g5 = SB['b4']['ga'], SB['b5']['ga']
    T3B = tuple(OV.get('b3_tint', (0.36, 0.36, 0.46))); T4B = tuple(OV.get('d3_tint', (0.010, 0.010, 0.014))); T5B = tuple(OV.get('b5_tint', (0.44, 0.45, 0.56)))
    key_node('stg_tint', [(SHOW0, T3B), (g4 - 1, T3B), (g4, T4B), (g5 - 1, T4B), (g5, T5B), (SHOW1 + 2, T5B)], rgb=True)
    key_node('stg_rimcol', [(SHOW0, (0.80, 0.82, 0.88))], rgb=True)
    key_node('rim_amount', [(SHOW0, 0.6), (g4 - 1, 0.6), (g4, 0.55), (g5 - 1, 0.55), (g5, 0.7), (SHOW1 + 2, 0.7)])
    key_node('stg_rimw', [(SHOW0, RIMW), (g4 - 1, RIMW), (g4, 0.82), (g5 - 1, 0.82), (g5, RIMW), (SHOW1 + 2, RIMW)], inp=1)
    for m in MATS:
        for fc in C.fcurves(m.node_tree):
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) in (gf(g4 - 1), gf(g5 - 1)): kp.interpolation = 'CONSTANT'
T.finish(scn, key, rim_dir=RIM_DIR, rim_energy=RIM_E, rim_amount=0.85)
for m in MATS:
    N = m.node_tree.nodes
    if 'stg_rimw' in N: N['stg_rimw'].inputs[1].default_value = RIMW
    if 'rim_amount' in N and not (m.node_tree.animation_data and m.node_tree.animation_data.action and any('rim_amount' in fc.data_path for fc in C.fcurves(m.node_tree))): N['rim_amount'].outputs[0].default_value = 0.85

# ================= 目が画面に入らないかを全コマで確かめる =================
G_EYES = {'uta': tg(99.7059) - 1, 'sabi': tg(99.7059) - 1}.get(SEQ, SHOW1 + 2)       # このコマより前は目を見せない
def eye_check(g):
    """目（下まぶたのあたり）が画面に入っていて、顔がカメラの方を向いているなら (True, 高さ, 角度)"""
    H = R.delta('頭'); camv = (MW.inverted() @ cam.matrix_world.translation) - pb['頭'].head
    ang = math.degrees((H @ Vector((0, -1, 0))).angle(camv)); hit = False; ymin = 9.0
    for s_ in 'LR':
        c = world_to_camera_view(scn, cam, MW @ (pb['目.' + s_].head + H @ Vector((0, -0.07, -0.022))))
        if 0 <= c.x <= 1: ymin = min(ymin, c.y)
        if 0 <= c.x <= 1 and 0 <= c.y <= 1 and c.z > 0 and ang < 110: hit = True
    return hit, ymin, ang

def advance(f_to, f_from=1):
    for fr in range(f_from, f_to + 1): scn.frame_set(fr)

def _drop_fc(idb, pred):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action: return
    try: bags = [bag for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags]
    except AttributeError: bags = [ad.action]
    for bag in bags:
        for fc in [fc for fc in bag.fcurves if pred(fc.data_path)]: bag.fcurves.remove(fc)
if cfg.get('cand'):       # 候補の静止画：同じ時刻を、候補ごとのカメラ・字・光で描く
    g_ = tg(cfg['stills'][0]); fr = gf(g_)
    if PHYS: advance(fr, 1)
    else: scn.frame_set(fr)
    cam.animation_data_clear(); cam.data.animation_data_clear(); key.animation_data_clear()
    for m in MATS: _drop_fc(m.node_tree, lambda dp: 'key_dir' in dp or 'rim_dir' in dp)
    GL = [o for o in bpy.data.objects if 'shot' in o.keys()]
    for sh in SHOTS:
        p, t = cam_pos(sh, 0.0); cam.location = p; cam.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler()
        cd = cam.data; cd.lens = sh['lens']; cd.shift_x = sh['sx']; cd.shift_y = sh['sy']; cd.dof.aperture_fstop = sh['fstop']; cd.dof.focus_distance = (sh['focus'] - p).length
        for o in GL: o.hide_render = (o['shot'] != sh['name'])
        if 'kv' in sh:
            aim_key(sh['kv'])
            for m in MATS:
                N = m.node_tree.nodes
                for nn, v in (('key_dir', sh['kv']), ('rim_dir', sh['rv'])):
                    if nn in N:
                        for c_i in range(3): N[nn].inputs[c_i].default_value = v[c_i]
        scn.frame_set(fr)
        he = eye_check(g_); print('LOG cand', sh['name'], 'eyes', he, flush=True)
        scn.render.filepath = cfg['frames'] + f'\\c_{sh["name"]}.png'; bpy.ops.render.render(write_still=True)
    sys.exit(0)
if cfg.get('stills'):
    gs = sorted(tg(t) for t in cfg['stills']); cur = 1
    for g_ in gs:
        fr = gf(g_)
        if PHYS: advance(fr, cur); cur = fr + 1
        else: scn.frame_set(fr)
        if g_ < G_EYES: print('LOG eye', g_, round(gt(g_), 2), eye_check(g_), flush=True)
        if cfg.get('dbg'): print('LOG dbg', g_, [(b_.name, tuple(round(v, 2) for v in b_.head)) for b_ in pb if any(v != v or abs(v) > 5 for v in b_.head)][:12], 'wristL', tuple(round(v, 2) for v in pb['手首.L'].head), 'tipL', tuple(round(v, 2) for v in pb['人指３.L'].tail), 'scaleL', tuple(round(v, 2) for v in pb['人指１.L'].scale), flush=True)
        if cfg.get('join_dump') and abs(g_ - tg(cfg['join_dump'])) < 0.5:      # 98.8 のつなぎの値（docs/conte_v6_fix.md §0 → out/conte/v6/join_988.json）
            M_ = cam.matrix_world; fwd_ = -(M_.to_3x3() @ Vector((0, 0, 1))); cp = M_.translation; sh2 = [s_ for s_ in SHOTS if s_['ga'] <= g_ < s_['gb']][0]
            def hf(s_):
                f_, n_, r_ = R.hand_frame(s_); MW3 = MW.to_3x3()
                return dict(wrist_world=[round(x, 4) for x in (MW @ pb['手首' + s_].head)], wrist_cam_uv=[round(x, 4) for x in world_to_camera_view(scn, cam, MW @ pb['手首' + s_].head)[:2]],
                            finger_dir_world=[round(x, 4) for x in (MW3 @ f_).normalized()], palm_normal_world=[round(x, 4) for x in (MW3 @ n_).normalized()])
            ji = dict(t=round(gt(g_), 4), frame_g=g_, shot=sh2['name'], cam=dict(location=[round(x, 4) for x in cp], forward=[round(x, 4) for x in fwd_], az_deg_rel_body=38, el_deg=-12,
                      dist=round((cp - sh2['tgt']).length, 4), target=[round(x, 4) for x in sh2['tgt']], lens_mm=cam.data.lens, shift_x=round(cam.data.shift_x, 4), shift_y=round(cam.data.shift_y, 4),
                      fstop=cam.data.dof.aperture_fstop, focus_distance=round(cam.data.dof.focus_distance, 4), sensor_mm=cam.data.sensor_width),
                      exposure=round(scn.view_settings.exposure, 4), person_tint=[round(x, 4) for x in [m_ for m_ in MATS if 'stg_tint' in m_.node_tree.nodes][0].node_tree.nodes['stg_tint'].outputs[0].default_value[:3]],
                      person_darkening_stops=-1.7, hands={'L': hf('.L'), 'R': hf('.R')}, pillar=globals().get('PILLAR_INFO'), head_world=[round(x, 4) for x in (MW @ pb['頭'].head)])
            print('JOIN ' + json.dumps(ji, ensure_ascii=False), flush=True)
        scn.render.filepath = cfg['frames'] + f'\\s_{g_:05d}.png'; bpy.ops.render.render(write_still=True)
    sys.exit(0)
if cfg.get('front_hide') and not cfg.get('pillar_only'):      # 11-22 v14b：体の手前を通る箔（plf）は本編では描かず、別の層（pillar_layer front）で人物の上に 2D で重ねる（奥行きのぼけで丸い玉にしないため）
    for o in bpy.data.objects:
        if o.get('plf'): _drop_fc(o, lambda dp: dp == 'hide_render'); o.hide_render = True
if (cfg.get('words_v4') or {}).get('rise') and not cfg.get('rise_layer'):      # 2B の箔（琥珀）は 2B の色抜き（sec2b_2d の desat）の後に重ねるので、世界の画には描かない
    for o in bpy.data.objects:
        if o.get('pl'): _drop_fc(o, lambda dp: dp == 'hide_render'); o.hide_render = True
if cfg.get('rise_layer'):        # 2B の箔だけの層（透過、人物は holdout で箔を隠す。被写界深度はそのまま）。2B の 2D の色抜きの後と 2S の頭に重ねる
    _PER = set(o_.name for o_ in root.children_recursive if o_.type == 'MESH')
    for o in bpy.data.objects:
        if o.type in ('MESH', 'FONT', 'CURVE') and not o.get('pl'):
            if o.name in _PER and not o.hide_render: o.is_holdout = True
            else: _drop_fc(o, lambda dp: dp == 'hide_render'); o.hide_render = True
    scn.render.film_transparent = True; scn.render.image_settings.color_mode = 'RGBA'
    print('LOG rise_layer foils', sum(1 for o in bpy.data.objects if o.get('pl')), flush=True)
if cfg.get('pillar_only'):       # fix2-1：柱の層だけを透過の連番に（サビ側がそのまま重ねる）。人物・床・2 版目の字は描かない
    if cfg.get('layer_nodof'): bpy.data.objects[cam.name].data.dof.use_dof = False      # v16：手前の層はピントのぼけなし（字の形を保つ。94.4〜97 は手にピントがあり、奥の箔は消えてしまうため）
    PLY = cfg.get('pillar_layer')       # 11-22 v14b：'back'＝体の後ろの層だけ／'front'＝体の手前を通る箔だけ（サビ側で人物の上に重ねる）
    for o in bpy.data.objects:
        if o.type in ('MESH', 'FONT', 'CURVE') and (not o.get('pl') or (PLY == 'back' and o.get('plf')) or (PLY == 'front' and not o.get('plf'))):
            _drop_fc(o, lambda dp: dp == 'hide_render'); o.hide_render = True
    if not cfg.get('pillar_black'): scn.render.film_transparent = True; scn.render.image_settings.color_mode = 'RGBA'      # pillar_black：黒地（スクリーン／加算で重ねる版。色が静止画と同じになる）
    print('LOG pillar_only', sum(1 for o in bpy.data.objects if o.get('pl')), flush=True)
bad = []; lo = (9.0, 0); los = {}
f0, f1 = gf(SHOW0), gf(SHOW1) - 1
WD = None
if cfg.get('wrist_dump'):     # 11-21 手首の速い動きの検査（tools/wrist_probe.py → tools/wrist_report.py）
    import wrist_probe; WD = open(cfg['wrist_dump'], 'w', encoding='utf-8')
    ARM_ = [o for o in bpy.data.objects if o.type == 'ARMATURE' and '手首.L' in o.pose.bones][0]
PRF = open(cfg['phys_probe'], 'w', encoding='utf-8') if cfg.get('phys_probe') and 'PROBE_PHB' in globals() else None      # 11-27 T06：物理の骨の頭・尾の画面の位置（uv）を毎コマ
if PRF: PRF.write(json.dumps(dict(bones=PROBE_PHB, parent=PROBE_PAR, raw={str(k_): v_ for k_, v_ in PROBE_RAW.items()} if 'PROBE_RAW' in globals() else None, g0=G0), ensure_ascii=False) + '\n')
PDF = open(cfg['pos_dump'], 'w', encoding='utf-8') if cfg.get('pos_dump') else None; PDW = [o_ for o_ in bpy.data.objects if 'b2w' in o_.keys()]
for fr in range(1, f1 + 1):
    scn.frame_set(fr); g_ = G0 + fr - 1
    if WD and fr >= f0: WD.write(json.dumps(dict(f=g_, t=round(gt(g_), 4), cam=[s_['name'] for s_ in SHOTS if s_['ga'] <= g_ < s_['gb']][0], **wrist_probe.sample(scn, cam, ARM_))) + '\n')
    if PDF and fr >= f0:      # 11-23 2B：2D の重ね（tools/sec2b_2d.py）のための位置の書き出し。uv は画面の左下が 0、右上が 1
        def uvw(P): v_ = world_to_camera_view(scn, cam, P); return [round(v_.x, 4), round(v_.y, 4), round(v_.z, 3)]
        HB_ = pb['頭'].head; NB_ = pb['首'].head; mid_ = (HB_ + NB_) / 2
        rec = dict(g=g_, t=round(gt(g_), 4), shot=[s_['name'] for s_ in SHOTS if s_['ga'] <= g_ < s_['gb']][0], neck=uvw(MW @ NB_), throat=uvw(MW @ (mid_ + Vector((0, -0.05, 0)))),
                   air=uvw(MW @ (mid_ + Vector((0, -0.15, -0.01)))), chin=uvw(MW @ (R.xform('頭') @ CHIN0)), words=[])
        for o_ in PDW:
            if o_.hide_render: continue
            cs_ = [world_to_camera_view(scn, cam, o_.matrix_world @ Vector(c_)) for c_ in o_.bound_box]
            rec['words'].append([o_['b2w'], o_['b2i'], round(min(c_.x for c_ in cs_), 4), round(min(c_.y for c_ in cs_), 4), round(max(c_.x for c_ in cs_), 4), round(max(c_.y for c_ in cs_), 4), round(cs_[0].z, 2)])
        PDF.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if PRF and fr >= F_POSE:
        rec_ = dict(fr=fr, g=g_, b={})
        for n_ in PROBE_PHB:
            b_ = pb[n_]; h_ = world_to_camera_view(scn, cam, MW @ b_.head); t_ = world_to_camera_view(scn, cam, MW @ b_.tail)
            rec_['b'][n_] = [round(h_.x, 5), round(h_.y, 5), round(t_.x, 5), round(t_.y, 5), round(t_.z, 3)] + [round(x_, 5) for x_ in (MW @ b_.tail)]
        PRF.write(json.dumps(rec_, ensure_ascii=False) + '\n')
    if fr >= f0 and g_ < G_EYES:
        hit, y, ang = eye_check(g_)
        if hit: bad.append(g_)
        if ang < 110 and y < lo[0]: lo = (round(y, 3), g_)
        nm = [s_['name'] for s_ in SHOTS if s_['ga'] <= g_ < s_['gb']][0]
        if ang < 110 and y < los.get(nm, (9.0, 0))[0]: los[nm] = (round(y, 3), g_)
print('LOG 目が画面に入ったコマ（歌えよ！より前）', bad[:20], len(bad), '／下まぶたの高さの最小（1 より上＝画面の外）', lo, 'ショットごと', los, flush=True)
if WD: WD.close()
if PDF: PDF.close()
if PRF: PRF.close()
if cfg.get('norender'): sys.exit(0)
# ================= 11-27 bmcs：カメラの見えも 2 コマ（作者 11-26「りりせが出る場所全部」。1S の tools/sabi_conte_s1r.py cam_step と同じ考え） =================
# Bメロの世界は人物と背景を 1 枚で描くので、人物だけ打ったカメラで描き直して「差し替え」る。1 回の Blender で、コマごとに
#   w_####.png：今と同じ画（本当のカメラ、全部）            … 全コマ
#   b_####.png：背景（人物はカメラに映さない。影は落とす）    … カメラが打った値と違うコマだけ
#   t_####.png：人物だけ・本当のカメラ（ほかは holdout、透過） … 同上
#   s_####.png：人物だけ・打ったカメラ（overscan、透過）       … 同上
#   cs_proj.jsonl：体の点の打ったカメラでの位置 uvs（overscan の画の割合、左上原点）と本当のカメラでの uvt、ずれ（1080 の px）
# 2D（tools/r1080/bm_camstep_warp.py）で s を uvs→uvt の相似変換でずらし、W + S' − T + (aT − aS')·B で人物だけ差し替える（人物以外・手前の字はそのまま W）。
# カメラの基準のコマ＝体のコマ打ち（STEPS）の基準。ただしカットはまたがない（カットの頭から打ち直す）。1 コマで 20 px（1080）を超えてずれるコマは W のまま。
if cfg.get('cs_split'):
    OVS = float(cfg.get('overscan', 0.05)); KO = 1 + 2 * OVS
    W0, H0 = scn.render.resolution_x, scn.render.resolution_y; WO, HO = int(round(W0 * KO)), int(round(H0 * KO))
    FBPX = float(cfg.get('cs_fb_px', 20.0))
    def _shot_of(g):
        for s_ in SHOTS:
            if s_['ga'] <= g < s_['gb']: return s_
        return None
    def _anc(g):
        a = g
        for ga, gb, n, an in STEPS:
            if ga <= g < gb: a = an + ((g - an) // n) * n; break
        s_ = _shot_of(g)
        if s_ is not None and a < s_['ga']: a = s_['ga']
        return a
    camS = bpy.data.objects.new('camS', cam.data.copy()); scn.collection.objects.link(camS)
    if camS.data.animation_data: camS.data.animation_data_clear()
    cdS = camS.data; cdS.sensor_fit = 'HORIZONTAL'; cdS.sensor_width = cam.data.sensor_width * KO
    ANC = {}; NDIFF = 0
    for fr in range(f0, f1 + 1):
        g_ = G0 + fr - 1; a_ = _anc(g_); ANC[fr] = gf(a_)
        scn.frame_set(gf(a_))
        M_ = cam.matrix_world.copy(); v = dict(lens=cam.data.lens, sx=cam.data.shift_x / KO, sy=cam.data.shift_y / KO)
        scn.frame_set(fr); v.update(fs=cam.data.dof.aperture_fstop, fd=cam.data.dof.focus_distance)      # 960a の直し：ピント（距離・絞り）は毎コマの本当の値（打つとピント送りの間に人物だけぼけが跳ぶ。clasp 97.05〜 で W とずれた）
        camS.matrix_world = M_; camS.keyframe_insert('location', frame=fr); camS.keyframe_insert('rotation_euler', frame=fr)
        cdS.lens = v['lens']; cdS.shift_x = v['sx']; cdS.shift_y = v['sy']; cdS.dof.aperture_fstop = v['fs']; cdS.dof.focus_distance = v['fd']
        for p_ in ('lens', 'shift_x', 'shift_y'): cdS.keyframe_insert(p_, frame=fr)
        cdS.dof.keyframe_insert('aperture_fstop', frame=fr); cdS.dof.keyframe_insert('focus_distance', frame=fr)
    lin(camS, 'CONSTANT'); lin(camS.data, 'CONSTANT')
    PERSON = [o for o in root.children_recursive if o.type == 'MESH' and not o.hide_render and getattr(o, 'mmd_type', 'NONE') in ('NONE', '')]
    PSET = set(o.name for o in PERSON)
    OTHER = [o for o in bpy.data.objects if o.type in ('MESH', 'FONT', 'CURVE', 'SURFACE', 'META') and o.name not in PSET]
    def _blended(o):
        return any(ms.material and getattr(ms.material, 'surface_render_method', '') == 'BLENDED' for ms in o.material_slots)
    OTH_BL = [o for o in OTHER if _blended(o)]; OTH_OP = [o for o in OTHER if not _blended(o)]
    print('LOG bmcs person', [o.name for o in PERSON], 'other opaque', len(OTH_OP), 'blended', len(OTH_BL), 'ovs', OVS, (W0, H0), (WO, HO), flush=True)
    IS = scn.render.image_settings; COMP0 = getattr(scn.render, 'use_compositing', True); NG0 = getattr(scn, 'compositing_node_group', None); FT0 = scn.render.film_transparent; CM0 = IS.color_mode
    VC0 = {o.name: o.visible_camera for o in PERSON + OTH_BL}; HO0 = {o.name: o.is_holdout for o in OTH_OP}
    print('LOG bmcs orig film_transparent', FT0, 'color', CM0, 'compositing', COMP0, 'holdout already', sum(HO0.values()), flush=True)
    def mode(m):
        P_ = m in ('t', 's')
        for o in PERSON: o.visible_camera = False if m == 'b' else VC0[o.name]
        for o in OTH_OP: o.is_holdout = True if P_ else HO0[o.name]
        for o in OTH_BL: o.visible_camera = False if P_ else VC0[o.name]
        scn.render.film_transparent = True if P_ else FT0; IS.color_mode = 'RGBA' if P_ else CM0
        if hasattr(scn.render, 'use_compositing'): scn.render.use_compositing = COMP0 if m in ('w', 'b') else False
        else: scn.compositing_node_group = NG0 if m in ('w', 'b') else None
        scn.camera = camS if m == 's' else cam
        scn.render.resolution_x, scn.render.resolution_y = (WO, HO) if m == 's' else (W0, H0)
    def rend(m, fr):
        mode(m); scn.render.filepath = cfg['frames'] + f'\\{m}_{fr:04d}.png'; bpy.ops.render.render(write_still=True)
    def ptsw():
        H_ = R.xform('頭'); P = {'eyeL': pb['目.L'].head, 'eyeR': pb['目.R'].head, 'head': pb['頭'].head, 'neck': pb['首'].head, 'chin': H_ @ CHIN0,
                               'chest': pb['上半身2'].head, 'hip': pb['下半身'].head, 'shoulderL': pb['腕.L'].head, 'shoulderR': pb['腕.R'].head,
                               'elbowL': pb['ひじ.L'].head, 'elbowR': pb['ひじ.R'].head, 'wristL': pb['手首.L'].head, 'wristR': pb['手首.R'].head,
                               'tipL': pb['中指３.L'].tail, 'tipR': pb['中指３.R'].tail, 'idxR': pb['人指３.R'].tail, 'idxL': pb['人指３.L'].tail}
        return {k: MW @ v for k, v in P.items()}
    PJ = open(cfg['frames'] + '\\cs_proj.jsonl', 'w', encoding='utf-8')
    PJ.write(json.dumps(dict(ovs=OVS, w=W0, h=H0, wo=WO, ho=HO, g0=G0, f0=f0, f1=f1, fb_px=FBPX, seq=SEQ), ensure_ascii=False) + '\n')
    NR = dict(w=0, s=0, fb=0)
    CR0, CR1 = cfg.get('cs_range', [f0, f1])       # 試し：描くコマを絞る（Blender のフレーム）
    for fr in range(max(f0, CR0), min(f1, CR1) + 1):
        scn.frame_set(fr); g_ = G0 + fr - 1
        same = (max(abs(a - b) for ra, rb in zip(camS.matrix_world, cam.matrix_world) for a, b in zip(ra, rb)) < 1e-6
                and abs(cdS.lens - cam.data.lens) < 1e-6 and abs(cdS.shift_x * KO - cam.data.shift_x) < 1e-7 and abs(cdS.shift_y * KO - cam.data.shift_y) < 1e-7)
        rec = dict(fr=fr, g=g_, anc=ANC[fr] + G0 - 1, shot=(_shot_of(g_) or {}).get('name'), same=same, p={})
        mv = 0.0
        for k, P_ in ptsw().items():
            a = world_to_camera_view(scn, camS, P_); b = world_to_camera_view(scn, cam, P_)
            us, vs = a.x, 1 - a.y; ut, vt = b.x, 1 - b.y
            rec['p'][k] = [round(us, 6), round(vs, 6), round(a.z, 4), round(ut, 6), round(vt, 6), round(b.z, 4)]
            if b.z > 0 and -0.05 <= ut <= 1.05 and -0.05 <= vt <= 1.05:
                mv = max(mv, abs((us * KO - OVS) - ut) * 1920, abs((vs * KO - OVS) - vt) * 1080)
        rec['moved1080'] = round(mv, 3)
        rend('w', fr); NR['w'] += 1
        if not same and mv <= FBPX:
            rend('b', fr); rend('t', fr); rend('s', fr); NR['s'] += 1; rec['split'] = True
        else:
            rec['split'] = False; NR['fb'] += (not same)
        PJ.write(json.dumps(rec, ensure_ascii=False) + '\n'); PJ.flush()
    PJ.close(); mode('w')
    print('LOG bmcs done', NR, flush=True)
    sys.exit(0)
scn.frame_start, scn.frame_end = f0, f1
bpy.ops.render.render(animation=True)
print('LOG done', flush=True)
