"""[r1080 11-26] tools/il2_back3.py の写し。cfg overscan だけ足した（カメラも 2 コマ打ちの見えを 2D で作る時に、ずらした縁が欠けないよう画の外を広く描く。tools/r1080/il2_back3_camstep.py）。
--- 以下、元の説明 ---
間奏 v3（11-23 作者「りりせの後ろ姿頭だけ入れるか？？見上げる姿、その周りをくるくる？」）の 3D：見上げるりりせの頭（後ろ）を、カメラが後ろ側で回り込みながら写す。
背景は透明（星空は tools/il2_2d.py の天球。カメラの向きを cams.json に書き出して、2D の天球も同じ向きで写す）。
ポーズは m2_rig の build（腕は 2 本骨の IK で手首の目標点へ、頭は向きの目標、上体は後ろへ少し反る）。骨に回転を直に打たない。物理なし（止まった姿勢）。
カメラ（Blender の座標、本人は −Y を向く）：頭のまわりを後ろ側だけで回る（顔・目は写さない：方位は真後ろから ±60° まで）。
  234.8 は v2 と同じ向き（北＝−Y、見上げ 25°、ロールなし）で、頭は画面の下の外。下がって（頭の中心の 0.50m 下・1.15m）頭と肩・背中の上が下から入る（v3b）。そこから下がって頭が下から入り、方位 +22° → −52° へ回り込み（v3b：頬の線・耳は少し見えてよい、目・顔は見せない）（それ以上は頬・耳が見える）、ロール 0 → −16°。
cfg: out（Windows のフォルダ）, mode='anim'|'stills', stills=[秒…], w, h, samples
走らせ方は tools/il2.sh back3"""
import sys, json, os, math
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy
from mathutils import Vector, Matrix
import bl_common as C, toon as T, mmd_pose as P, m2_rig as RG

FPS = 24
F0 = 5635                         # 曲のコマ（234.79）＝ Blender の 1 コマ目
F1 = 5998                         # 249.92
def tf(f): return (F0 + f - 1) / FPS
OUT = cfg['out']
scn, clk = C.new_scene(dict(t0=F0 / FPS, t1=(F1 + 1) / FPS, w=cfg.get('w', 480), h=cfg.get('h', 270), fps=FPS, frames=OUT, bg=(0, 0, 0, 1)))
scn.frame_end = F1 - F0 + 1
scn.eevee.taa_render_samples = cfg.get('samples', 8)
scn.render.film_transparent = True
root, arm = P.load(0.08); bpy.context.view_layer.update()
MW = arm.matrix_world.copy(); pb = arm.pose.bones
R = RG.Rig(arm, None)
# v3c（11-23 作者「もう少し肩の当たりが自然だと嬉しい、力んで見えるのよ」）：肩はすくめず少し下げ、腕は IK で自然に垂らす（手首は肩の真下より少し前・外、ひじはわずかに曲がる）。
#   見上げは上体を反らさず、首と頭で（首 5 割）。胸はわずかに起こすだけ
SPEC = dict(spine=(-3, 0, 0), spine_split=(0.4, 0.6), hip=(0, 0, 0), shrug=(-3.5, -3.5),
            armL=dict(tgt=(0.045, -0.040, -0.425), sp='sh', pole=(0.35, 1.0, 0.0), wrist=(4, 0, 0)),
            armR=dict(tgt=(-0.045, -0.040, -0.425), sp='sh', pole=(-0.35, 1.0, 0.0), wrist=(4, 0, 0)),
            handL=dict(curl=(0.20, 0.27, 0.33, 0.40), spread=2, thumb=(8, 18, 0)), handR=dict(curl=(0.20, 0.27, 0.33, 0.40), spread=2, thumb=(8, 18, 0)),
            head=tuple(cfg.get('head', (-24, 3, -2))), neck_share=0.5)
SPEC.update({k: (tuple(v) if isinstance(v, list) else v) for k, v in cfg.get('spec', {}).items()})
REFSPEC = dict(SPEC, spine=(0, 0, 0), shrug=(0, 0), head=(6, 0, 0))       # 力の抜けた立ち姿（見比べ用）
if cfg.get('mode') == 'probe':
    # 横・斜め後ろ・後ろから、今の姿勢と立ち姿を描いて肩の線を見比べる（背景は灰）
    scn.render.film_transparent = False
    bodym = T.toonify_model(root, arm)
    key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN')); scn.collection.objects.link(key); key.data.energy = 2.0
    key.rotation_euler = Vector((0.3, -0.8, 0.6)).normalized().to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update()
    T.finish(scn, key, bloom=False)
    cd0 = bpy.data.cameras.new('pc'); cd0.lens = 50; pc = bpy.data.objects.new('pc', cd0); scn.collection.objects.link(pc); scn.camera = pc
    for nm, sp in (('pose', SPEC), ('ref', REFSPEC)):
        R.build(sp); bpy.context.view_layer.update()
        for vn, az in (('side', 90), ('q34', 135), ('back', 180)):
            a_ = math.radians(az); ctr = Vector((0, 0, 1.30)); pos = ctr + 1.6 * Vector((math.sin(a_), -math.cos(a_), 0.05))
            pc.location = pos; pc.rotation_euler = (ctr - pos).to_track_quat('-Z', 'Y').to_euler()
            scn.render.filepath = os.path.join(cfg['out'], 'probe_%s_%s.png' % (nm, vn)); bpy.ops.render.render(write_still=True)
    print('LOG probe done', flush=True); sys.exit(0)
R.build(SPEC); bpy.context.view_layer.update()
HEADW = MW @ pb['頭'].head
TOPW = MW @ (pb['頭'].head + (pb['頭'].matrix.to_3x3() @ Vector((0, 0.12, 0))))
print('LOG head', tuple(round(v, 3) for v in HEADW), 'top', tuple(round(v, 3) for v in TOPW), flush=True)
HC = HEADW.lerp(TOPW, 0.45)       # 頭の真ん中あたり（回る中心）

bodym = T.toonify_model(root, arm)
key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN')); scn.collection.objects.link(key)
key.data.energy = cfg.get('key_e', 1.2); key.data.angle = math.radians(6); key.data.use_shadow = False
key.rotation_euler = Vector(cfg.get('key', (0.2, -0.9, 0.5))).normalized().to_track_quat('Z', 'Y').to_euler()     # 前上（空の側）から：後ろから見ると逆光
bpy.context.view_layer.update()
T.finish(scn, key, rim_dir=tuple(cfg.get('rim_dir', (0.0, -0.8, 0.6))), rim_energy=cfg.get('rim_energy', 4.0), rim_amount=cfg.get('rim_amount', 0.8), bloom=False)

def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
# カメラの進み：速さの山形を積分（v2 と同じ考え）
TT = [234.79 + i / 240 for i in range(int((249.92 - 234.79) * 240) + 2)]
V = [ss((t - 234.8) / 1.8) * (1 - ss((t - 246.8) / 2.6)) for t in TT]
S_ = []; acc = 0.0
for v in V: acc += v; S_.append(acc)
S_ = [x / S_[-1] for x in S_]
def sprog(t):
    if t <= TT[0]: return 0.0
    i = min(len(TT) - 2, int((t - TT[0]) * 240)); k = (t - TT[i]) * 240; return S_[i] + (S_[i + 1] - S_[i]) * k
AZ0, AZ1, ROLL1 = cfg.get('az0', 22.0), cfg.get('az1', -52.0), cfg.get('roll1', -14.0)     # v3b：+22°→−52°（計 74°。−55° より先は鼻先・口の線が出る）
def cam_at(t):
    s = sprog(t); e = ss((t - 234.8) / 2.4)                     # e：下がって頭を画に入れる（2.4 秒）
    az = math.radians(AZ0 + (AZ1 - AZ0) * s)                                   # 0＝真後ろ（+Y の側）から北（−Y）を見る
    dist = 0.90 + 0.25 * e + 0.05 * s
    h = 0.16 - 0.66 * e                                          # 頭の中心に対する高さ（m）
    pitch = math.radians(25 + 5 * e + 2 * s)                    # 見上げ
    roll = math.radians(ROLL1 * s)
    back = Vector((-math.sin(az), math.cos(az), 0))              # 頭からカメラへ（水平）
    pos = HC + back * dist + Vector((0, 0, h))
    a0 = -math.radians(AZ0) * (1 - e); fb = -back                 # 水平の前：234.8 は北（v2 と同じ向き）、頭が入るまでに頭の方へ向き直る
    fh = Vector((fb.x * math.cos(a0) - fb.y * math.sin(a0), fb.x * math.sin(a0) + fb.y * math.cos(a0), 0))
    fwd = (fh * math.cos(pitch) + Vector((0, 0, 1)) * math.sin(pitch)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd)
    r2 = right * math.cos(roll) + up * math.sin(roll); u2 = up * math.cos(roll) - right * math.sin(roll)
    M = Matrix((r2, u2, -fwd)).transposed()                        # カメラの X＝右、Y＝上、−Z＝前
    return pos, M
cd = bpy.data.cameras.new('cam'); cd.lens = 18 / math.tan(math.radians(35)); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.clip_start = 0.02
OVS = float(cfg.get('overscan') or 0.0)      # [r1080] 画の外を各辺 OVS 広く描く（解像度は呼ぶ側が (1+2·OVS) 倍で渡す）。cams.json は元のカメラのまま
if OVS: cd.sensor_width = 36 * (1 + 2 * OVS); print('LOG overscan', OVS, flush=True)
cam = bpy.data.objects.new('cam', cd); scn.collection.objects.link(cam); scn.camera = cam
cams = {}
for f in range(1, scn.frame_end + 1):
    p, M = cam_at(tf(f)); cam.matrix_world = Matrix.Translation(p) @ M.to_4x4()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    cams[F0 + f - 1] = dict(pos=list(p), R=[list(M.row[i]) for i in range(3)])
json.dump(dict(F0=F0, cams=cams, head=list(HC)), open(os.path.join(OUT, 'cams.json'), 'w'))
mode = cfg.get('mode', 'anim')
if mode == 'stills':
    for t in cfg['stills']:
        f = int(round(t * FPS)) - F0 + 1; scn.frame_set(f); scn.render.filepath = os.path.join(OUT, 's_%d.png' % (F0 + f - 1)); bpy.ops.render.render(write_still=True)
else:
    scn.render.filepath = OUT + '\\f_'
    bpy.ops.render.render(animation=True)
print('LOG done', flush=True)
