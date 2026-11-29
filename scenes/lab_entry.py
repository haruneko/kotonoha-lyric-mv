"""試作 C：Aメロ2 の終わり（71.47「静かに」、ほぼ止まった紺の世界）から Bメロ「らららららら」（72.06）へのやわらかい入り。
降る字は rest_a2.py plan 1 と同じ組み方（同じ乱数・同じカメラの止まった位置）で作り直す。
cfg mode
  torrent：71.3〜71.72 に出発する 2300 字の 1 字ずつの吹雪（GU.build、1 字の glyph lib＝単語で固めない）が左から右へ画面を渡る。
           前縁は暖色に光る。吹雪が渡る 71.75〜72.05 に、紺の降る字を沈め、背景を Bメロの暖かい暗がりに替える
           （吹雪が通り過ぎると暖かい暗がりが残る。後ろは「らららららら」の歌詞だけ）。
  slow   ：降る字の落下時計（build_fall の clock）を 71.0 から緩めて 72.0 でほぼ止め、字の色を青灰→暖色へ、背景を紺→暖かい暗がりへ。
           72.0〜72.4 で字が暗がりに沈んで消える（後ろは歌詞だけ）。"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
from mathutils import Vector
import bl_common as C, toon as T, motion as M, heap as HP, gust as GU, v3_world as W

MODE = cfg.get('mode', 'torrent')
scn, clk = C.new_scene(cfg)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
SIZE = W.SIZE; F = clk.f
T_OFF = cfg['t0'] - 1 / cfg['fps']
T_IN, T_END = 43.82, 72.1
NAVY = (0.006, 0.007, 0.018, 1); WARMBG = (0.016, 0.011, 0.018, 1)
key = W.key_light(scn)

# ---- カメラ（rest_a2 plan 1 の止まった位置）----
c0 = Vector((0, -18, 0.45)); t0 = Vector((0, 12, -1.05))
rig, cam, tg = M.camera_rig(c0, t0, lens=32, shake=(0.12, 0.04, 0.04))
M.key_cam(rig, tg, 1, loc=c0, target=t0, interp='LINEAR')

# ---- 降る字（rest_a2 plan 1 と同じ）----
chars = sorted(set(''.join(C.HEAP_WORDS)) - {' '})
clib, csizes, cmat = HP.word_lib(font, chars, SIZE, ext=0.05, res=2, name='charlib', light=W.LIGHT)
rng = random.Random(8)
RATE, SPD, YR, XR, AMP = 7.0, 1.8, (8, 55), 22, 0.6
clock = None
if MODE == 'slow':     # 落下時計：71.0 までは曲の秒、そこから緩めて 72.0 でほぼ止まる
    clock = bpy.data.objects.new('fallclock', None); scn.collection.objects.link(clock)
    t_a, t_b = 71.0, 72.1
    for tt in [t_a + (t_b - t_a) * i / 12 for i in range(13)]:
        u = (tt - t_a) / (t_b - t_a); S = t_a + (t_b - t_a) * (u - 0.45 * u * u)   # 速さ 1 → 0.1
        clock.location.z = S; clock.keyframe_insert('location', index=2, frame=F(tt))
    clock.location.z = t_a - 30; clock.keyframe_insert('location', index=2, frame=F(t_a - 30))
    for fc in C.fcurves(clock):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
pts = []; t = T_IN - 30.0 / SPD
while t < T_END:
    t += rng.expovariate(RATE)
    y = rng.uniform(*YR) - 16 * rng.random()
    x = rng.uniform(-XR, XR) * (0.5 + y / YR[1])
    top = 9 + y * 0.32
    ch = rng.choice(chars)
    pts.append(dict(land=(x, y, -90.0), rot=(0, 0, 0), s0=top + 90.0 + SPD * t, spd=SPD, ts=t, gof=(0, 0, 0), sepv=(0, 0, 0), sxy=(0, 0, 0),
                    ph=rng.uniform(0, 6.28), fq=rng.uniform(0.6, 1.2), turn=1 if rng.random() < 0.3 else 0,
                    scl=rng.uniform(0.85, 1.15), amp=AMP, wid=chars.index(ch)))
fall = HP.build_fall(pts, clib, 'fall', t_off=T_OFF, cam=cam, env_d=0.001, kf_d=0.001, z_cut=-30, clock=clock)

def tint_material(m):
    """放射の手前に色の掛け算（キー可能）を差し込む"""
    nt = m.node_tree; em = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeEmission'][0]
    src = em.inputs['Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    nt.links.new(src, mx.inputs['A']); nt.links.new(mx.outputs['Result'], em.inputs['Color'])
    return mx.inputs['B']

def key_bg(keys):
    bg = scn.world.node_tree.nodes['Background'].inputs[0]
    for fr, col in keys: bg.default_value = col; bg.keyframe_insert('default_value', frame=fr)
    return bg

if MODE == 'slow':
    tb = tint_material(cmat)
    for tt, col in ((71.1, (1, 1, 1, 1)), (71.9, (2.0, 1.15, 0.55, 1)), (72.0, (2.0, 1.1, 0.5, 1)), (72.4, (0.03, 0.02, 0.015, 1))):
        tb.default_value = col; tb.keyframe_insert('default_value', frame=F(tt))
    key_bg([(F(71.2), NAVY), (F(72.0), WARMBG)])
else:
    # 1 字ずつの吹雪（単語で固めない）
    glib, _, gmat = HP.word_lib(font, chars, SIZE * 0.7, ext=0.05, res=2, name='gustlib', glow_col=(1.0, 0.55, 0.25, 1), top=(0.95, 0.85, 0.74, 1))
    scn.frame_set(F(71.5)); bpy.context.view_layer.update()
    mw = cam.matrix_world; cpos = mw.translation.copy()
    fwd = -(mw.to_3x3() @ Vector((0, 0, 1))).normalized(); rt = (mw.to_3x3() @ Vector((1, 0, 0))).normalized(); up = rt.cross(fwd)
    GU.build(glib, 1300, box_c=tuple(cpos + fwd * 16.0 - rt * 13.5), box_r=(2.5, 6.0, 6.0), direction=tuple((rt + up * 0.12).normalized()),
             t0=71.3, t1=71.72, v0=(24, 34), acc=(4, 10), rate_pow=1.0, glow=(71.3, 71.9, 0.9), swirl=1.1, t_off=T_OFF, name='torrent')
    # 吹雪が覆うコマで入れ替える
    tb = tint_material(cmat)      # 吹雪が通るあいだに紺の降る字を沈め、背景を暖かい暗がりへ
    for tt, col in ((71.75, (1, 1, 1, 1)), (72.05, (0.02, 0.015, 0.012, 1))):
        tb.default_value = col; tb.keyframe_insert('default_value', frame=F(tt))
    key_bg([(F(71.7), NAVY), (F(72.05), WARMBG)])
T.finish(scn, key, rim_dir=(0.2, 0.9, 0.5), rim_energy=6, rim_amount=0.9)
C.render(cfg, clk)
