"""サブリミナル用の 1 カット（仮）：ららららなって降る言の葉の向こうに、りりせの鼻から下・上半身。
両手を前に出してすくうような形（両手はやや離す）、手のあいだから言葉が取りこぼれて落ちる。
題字か Aメロのあたりに数コマ差し込む想定。時刻は 0〜T_LEN（このカット単体）。
cfg pose: 姿勢の角度を上書き（試作用）、cam_y / cam_z / lens
  phys / alive / wind：髪・リボンの物理と呼吸・重心・風（作者採用の idle）。物理は 3 秒前から描いて捨てる
  transparent：背景を透過（イントロの題字に重ねる）、shift_x：カメラの横シフト（彼女を画面の右へ）"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
from mathutils import Vector
import bl_common as C, toon as T, heap as HP, v3_world as W
import mmd_pose as P, mmd_phys as PH, idle as IDLE

scn, clk = C.new_scene(cfg)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
T_OFF = cfg['t0'] - 1 / cfg['fps']
PZ = dict(up=39, fwd=-38, elb=-62, twist=-100, wrist=10, chest=4, curl=12, spread=1.6, inz=-11, elz=22)
PZ.update(cfg.get('pose', {}))

# ---- りりせ ----
root, arm = P.load(0.08); T.toonify_model(root, arm); root.scale = (W.RS,) * 3
bpy.context.view_layer.update()
PHYS = cfg.get('phys', False)
if PHYS: PH.begin(arm)
if cfg.get('transparent'):
    scn.render.film_transparent = True; scn.render.image_settings.color_mode = 'RGBA'
P.rot_world(arm, '上半身', 'X', PZ['chest'])
P.rot_world(arm, '首', 'X', 4)
for s_, sg in (('.L', 1), ('.R', -1)):
    P.rot_world(arm, '腕' + s_, 'Y', PZ['up'] * sg)          # 腕を下ろす
    P.rot_world(arm, '腕' + s_, 'X', PZ['fwd'])              # 前へ
    P.rot_world(arm, '腕' + s_, 'Z', PZ['inz'] * sg)          # 手をやや内へ（両手はやや離す）
    P.rot_world(arm, 'ひじ' + s_, 'X', PZ['elb'])            # ひじを曲げて手を前に
    P.rot_world(arm, 'ひじ' + s_, 'Z', -PZ['elz'] * sg)       # ひじから先を内へ（脇を開いたぶん手が離れすぎないように）
    # 前腕をひねって手のひらを上へ
    pb = arm.pose.bones['ひじ' + s_]
    ax = (pb.tail - pb.head).normalized()
    from mathutils import Matrix
    for nm in ('手捩' + s_, '手首' + s_):
        if nm in arm.pose.bones:
            b = arm.pose.bones[nm]; h = b.matrix.to_translation()
            b.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(PZ['twist'] * sg), 4, ax) @ Matrix.Translation(-h) @ b.matrix
            bpy.context.view_layer.update()
            break
    P.rot_world(arm, '手首' + s_, 'X', PZ['wrist'])
    # 指：器の形に軽く曲げる。そろえると硬いので、指ごとに曲げと開きを少しずつ変える（人差し指は伸び気味、小指ほど曲げて外へ）
    FING = {'人指': (0.65, -7), '中指': (1.0, -1), '薬指': (1.2, 5), '小指': (1.45, 11)}
    for f, (kc, spread) in FING.items():
        for j, k in enumerate(('１', '２', '３')):
            nm = f + k + s_
            if nm not in arm.pose.bones: continue
            b = arm.pose.bones[nm]; d = (b.tail - b.head).normalized()
            pax = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < 0.95 else Vector((1, 0, 0))
            h = b.matrix.to_translation()
            R = Matrix.Rotation(math.radians(PZ['curl'] * kc * (0.8 + 0.2 * j)), 4, pax)
            if j == 0: R = Matrix.Rotation(math.radians(spread * PZ['spread'] * sg), 4, d.cross(pax).normalized()) @ R
            b.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ b.matrix
            bpy.context.view_layer.update()
bpy.context.view_layer.update()
if cfg.get('alive', 0): IDLE.alive(arm, clk, cfg['t0'], cfg['t1'], f_from=11, k=cfg['alive'])
if PHYS: PH.settle(root, arm, f_pose=10, f_end=60); bpy.context.view_layer.update()
if cfg.get('wind', 0): IDLE.wind(scn, clk, cfg['t0'], cfg['t1'], strength=cfg['wind'])
if PHYS and cfg.get('rb_damp'):   # 剛体の名前（部分一致）ごとに減衰：{"リボン": [線, 回転]}。正面だと長いリボンが風で暴れるため
    for ob in bpy.data.objects:
        if ob.rigid_body is None: continue
        for key, (dl, da) in cfg['rb_damp'].items():
            if key in ob.name: ob.rigid_body.linear_damping = dl; ob.rigid_body.angular_damping = da
    print('LOG rb', sorted({o.name.split('.')[0] for o in bpy.data.objects if o.rigid_body is not None})[:80], flush=True)
head = arm.matrix_world @ arm.pose.bones['頭'].head
hl = arm.matrix_world @ arm.pose.bones['手首.L'].tail; hr = arm.matrix_world @ arm.pose.bones['手首.R'].tail
el = arm.matrix_world @ arm.pose.bones['ひじ.L'].head
print('LOG elbowL', tuple(round(v, 2) for v in el), 'head', tuple(round(v, 2) for v in head), 'hands', tuple(round(v, 2) for v in hl), tuple(round(v, 2) for v in hr), flush=True)

# ---- カメラ：正面、鼻から下〜腰 ----
mid = (hl + hr) / 2
cz = cfg.get('cam_z', 18.5); cy = cfg.get('cam_y', -34.0)
cam = C.camera(tuple(cfg.get('cam_pos', (0, cy, 23.5))), (90, 0, 0), lens=cfg.get('lens', 110))
look = Vector((cfg.get('cam_x', 0), -2.5, cz - 0.4)) - cam.location
cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
cam.data.shift_x = cfg.get('shift_x', 0.0)
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = cfg.get('fstop', 0.6)
cam.data.dof.focus_distance = (mid - cam.location).length

# ---- 手前に降る花びら（言の葉、1 字ずつ）----
chars = sorted(set(''.join(C.HEAP_WORDS)) - {' '})
clib, csizes, _ = HP.word_lib(font, chars, W.SIZE, ext=0.05, res=2, name='charlib', light=W.LIGHT, air_tint=(0.36, 0.40, 0.56))
rng = random.Random(3)
T_LEN = cfg['t1']
pts = []
for i in range(cfg.get('n_petal', 120)):
    y = rng.uniform(cy + 14, mid.y - 2)
    x = rng.uniform(-1, 1) * (mid.y + 10 - y) * 0.33
    ztop = cz + (mid.y + 10 - y) * 0.2 + 2
    spd = rng.uniform(1.0, 1.8); ts = rng.uniform(-14, T_LEN)
    pts.append(dict(land=(x, y, -90.0), rot=(1.5708, 0, 0), s0=ztop + 90 + spd * ts, spd=spd, ts=ts - 30, gof=(0, 0, 0), sepv=(0, 0, 0), sxy=(0, 0, 0),
                    ph=rng.uniform(0, 6.28), fq=rng.uniform(0.5, 1.1), turn=1 if rng.random() < 0.4 else 0, scl=rng.uniform(0.8, 1.3), amp=0.5, wid=rng.randrange(len(chars))))
# ---- 手のあいだから取りこぼれる言葉 ----
for i in range(cfg.get('n_spill', 70)):
    if rng.random() < 0.75:   # 手のひらの縁・指のすき間からこぼれる
        src = (hl if rng.random() < 0.5 else hr) + Vector((rng.gauss(0, 0.35), rng.gauss(-0.15, 0.3), -0.35))
    else:                      # 両手のあいだから
        src = mid + Vector((rng.gauss(0, 0.45), rng.gauss(0, 0.3), -0.3))
    spd = rng.uniform(1.2, 2.4); ts = rng.uniform(-8, T_LEN)
    pts.append(dict(land=(src.x, src.y, -90.0), rot=(1.5708, 0, 0), s0=src.z + 90 + spd * ts, spd=spd, ts=ts, gof=(0, 0, 0), sepv=(0, 0, 0), sxy=(0, 0, 0),
                    ph=rng.uniform(0, 6.28), fq=rng.uniform(0.7, 1.3), turn=1 if rng.random() < 0.5 else 0, scl=rng.uniform(0.5, 0.8), amp=0.2, wid=rng.randrange(len(chars))))
HP.build_fall(pts, clib, 'petals', t_off=T_OFF, cam=cam, env_d=0.001, kf_d=0.001, z_cut=-30)

# ---- v3：掌に白い字が 5 つ乗っていて、3.52 s（117.94）から 1 字ずつ指のあいだから落ちる。4.4 s（118.82「と」）で最後の 1 字、5.6 s から空の手 ----
if cfg.get('palm'):
    import motion as M
    pm = T.text_material('palm', (0.96, 0.95, 0.92, 1), 1.05); pm.node_tree.nodes['reveal'].outputs[0].default_value = 1
    pr = random.Random(11); pc = pr.sample(chars, 5)
    spots = [(hl, -0.5), (hl, 0.45), (hr, -0.3), (hr, 0.5), (mid, 0.0)]
    t_fall = [3.52, 3.80, 4.05, 4.25, 4.40]
    for (h, dx), ch, tf in zip(spots, pc, t_fall):
        p0 = h + Vector((dx, -0.3, 0.55)) if h is not mid else mid + Vector((0, -0.2, 0.35))
        ob = C.text_mesh(ch, font, size=0.75, loc=tuple(p0), extrude=0.04); ob.data.materials.append(pm)
        ob.rotation_euler = (math.radians(60), 0, math.radians(pr.uniform(-15, 15)))
        ob.keyframe_insert('location', frame=clk.f(tf)); ob.keyframe_insert('rotation_euler', frame=clk.f(tf))
        ob.location = p0 + Vector((pr.uniform(-0.6, 0.6), -0.4, -11)); ob.rotation_euler.y += pr.uniform(-0.8, 0.8)
        ob.keyframe_insert('location', frame=clk.f(tf + 1.3)); ob.keyframe_insert('rotation_euler', frame=clk.f(tf + 1.3))
        M.key_ease(ob, clk.f(tf), 'QUAD', 'EASE_IN')
key = W.key_light(scn)
T.finish(scn, key, rim_dir=(0.2, 0.9, 0.5), rim_energy=6, rim_amount=0.9)
if cfg.get('ev') is not None:
    W.exposure_keys(scn, [(1, cfg['ev'])])
C.render(cfg, clk)
