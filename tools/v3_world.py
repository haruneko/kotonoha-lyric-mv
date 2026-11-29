"""Aメロ1 v3 の共通の世界：言葉の山（堆積モデル）・紺の床・山の裾に膝をつくりりせ・キーライト。
a1v3_a.py（0〜22.06、上空の歌詞と花びら→引くと砂時計の山）と a1v3_b.py（22.06〜、山のそば）で同じ世界を使う。"""
import bpy, math, random
from mathutils import Vector, Euler
import bl_common as C, mmd_pose as P, toon as T, heap as HP

SIZE = 0.62
HH, HR = 8.0, 17.0                 # 山の高さ（膝をついたりりせの胸の下）・裾の半径
KX, KY = 0.0, -(HR + 2.0)          # りりせが膝をつく位置（山の裾の外：言葉を踏まない）
RS = 14.4                          # りりせの大きさ（言葉が指先ほど）
KEY_ROT = (math.radians(52), 0, math.radians(-28))     # カメラ側（-Y、やや +X）から当てる
LIGHT = tuple(Euler(KEY_ROT).to_matrix() @ Vector((0, 0, 1)))   # 面→光の向き


def build_heap(font, n_cover=22000, streams=(), seed=7, t_off=0.0, vfall=3.2, t_vis=40, before_stream=None, funnel=(0.0, 20.0, 0.8), lib_words=None):
    """streams=[(n, fn)]：fn(k, n, rng) → (tl, sxy)。地肌は流れの前に作る（未来に積もるぶんを地肌に含めない）
    lib_words（11-26 間奏1 v61i）：山の肌に寝る言葉の一覧（そのまま使う）。None なら今まで通り HEAP_WORDS を 1〜3 字にばらす（A1 は変わらない）"""
    lib, sizes, gmat = HP.word_lib(font, lib_words if lib_words else HP.glyph_chunks(C.HEAP_WORDS), SIZE, ext=0.05, res=2, light=LIGHT)   # 1〜3 字にばらした言葉
    hp = HP.Heap(SIZE, grid=int(2 * (HR + 14) / (SIZE / 3)), repose=31, seed=seed)
    hp.base_cone(HH, HR * 1.12, power=1.55, lumps=22, lump_h=0.7, ellipse=1.1, seed=seed)
    if before_stream: before_stream(hp)
    hp.cover(sizes, n_cover, HR * 1.08)
    hp.scatter(sizes, 3000, HR * 1.0, 3.5)
    mound = hp.mound_mesh(sink=0.06, mat=HP.mound_material('moundm', base=(0.15, 0.16, 0.23), light=LIGHT))
    rng = random.Random(seed + 100)
    for n, fn in streams:
        for k in range(n):
            tl, sxy = fn(k, n, rng)
            hp.drop_word(rng.gauss(0, 0.8), rng.gauss(0, 0.8), sizes, tl, sxy=sxy)
    heap = HP.build(hp, lib, vfall=vfall, t_vis=t_vis, twos=True, t_off=t_off, funnel=funnel)
    print('LOG HEAP pts', len(hp.pts), 'top', round(hp.height(0, 0), 2), flush=True)
    return hp, lib, sizes, heap


def floor():
    return HP.navy_floor(0.0, center=(0, 0), r0=34, r1=120, base=(0.014, 0.016, 0.034, 1))   # 影が落ちる床（山を接地させる）


def ririse_kneel():
    root, arm = P.load(0.08); T.toonify_model(root, arm)
    root.scale = (RS,) * 3
    h = 1.7
    P.move(arm, 'センター', (0, 0.10 * h, -0.36 * h))       # 腰を落とす
    P.move(arm, '足ＩＫ.L', (0, 0.30 * h, 0.04 * h)); P.move(arm, '足ＩＫ.R', (0, 0.26 * h, 0.04 * h))
    P.rot_world(arm, '足ＩＫ.L', 'X', 70); P.rot_world(arm, '足ＩＫ.R', 'X', 70)
    P.rot_world(arm, '下半身', 'X', -6)
    P.rot_world(arm, '上半身', 'X', 24)
    P.rot_world(arm, '首', 'X', 14); P.rot_world(arm, '頭', 'X', 12); P.rot_world(arm, '頭', 'Z', 6)
    for s, sg in (('.L', 1), ('.R', -1)):                    # 腕は下ろして腿の上へ（手の演技はしない）
        P.rot_world(arm, '腕' + s, 'Y', 62 * sg); P.rot_world(arm, '腕' + s, 'X', -30)
        P.rot_world(arm, 'ひじ' + s, 'X', -35)
    root.rotation_euler.z = math.radians(180); root.location = (KX, KY, 0)
    bpy.context.view_layer.update()
    head = arm.matrix_world @ arm.pose.bones['頭'].head
    return root, arm, head


def key_light(scn):
    sun = bpy.data.lights.new('key', 'SUN'); sun.energy = T.KEY_E; sun.angle = math.radians(6)
    key = bpy.data.objects.new('key', sun); scn.collection.objects.link(key)
    key.rotation_euler = KEY_ROT
    return key


def exposure_keys(scn, keys, interps=()):
    """合成の露出（EV）にキー。keys=[(frame, ev)]。T.finish の後に呼ぶ"""
    import motion as M
    ng = scn.compositing_node_group
    ex = ng.nodes.new('CompositorNodeExposure'); go = [n for n in ng.nodes if n.bl_idname == 'NodeGroupOutput'][0]
    src = go.inputs[0].links[0].from_socket; ng.links.new(src, ex.inputs['Image']); ng.links.new(ex.outputs['Image'], go.inputs[0])
    EXI = ex.inputs['Exposure']
    for fr, v in keys:
        EXI.default_value = v; EXI.keyframe_insert('default_value', frame=fr)
    for fr, ip, es in interps:
        M.set_interp_socket(ng, 'Exposure', fr, ip, es)
    return ex


def front_layer(scn, front_objs, keep=(), bloom=(1.0, 0.6, 0.7), world_ev=None):
    """front_objs（言葉の濁流など）を奥行きに関係なく常に手前に描く：ビューレイヤーを 2 つに分けて合成で重ねる。
    keep＝両方のレイヤーに残すもの（カメラまわり）。T.finish の後、exposure_keys の前に呼ぶ（合成を作り直す）"""
    world = bpy.data.collections.new('WORLD'); scn.collection.children.link(world)
    front = bpy.data.collections.new('FRONT'); scn.collection.children.link(front)
    keep = set(keep)
    for ob in list(scn.collection.objects):
        if ob in keep: continue
        scn.collection.objects.unlink(ob)
        (front if ob in front_objs else world).objects.link(ob)
    vl0 = scn.view_layers[0]
    vl1 = scn.view_layers.new('front')
    vl0.layer_collection.children['FRONT'].exclude = True
    vl1.layer_collection.children['WORLD'].exclude = True
    scn.render.film_transparent = True
    ng = bpy.data.node_groups.new('comp_front', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, L = ng.nodes, ng.links
    bg = N.new('CompositorNodeRGB'); bg.outputs[0].default_value = T.NAVY
    r0 = N.new('CompositorNodeRLayers'); r0.layer = vl0.name
    r1 = N.new('CompositorNodeRLayers'); r1.layer = vl1.name
    w_img = r0.outputs['Image']
    if world_ev:   # 奥（山）のレイヤーだけ露出を下げる：手前の濁流を浮かせる
        ex = N.new('CompositorNodeExposure'); L.new(w_img, ex.inputs['Image']); w_img = ex.outputs['Image']
        for fr, v in world_ev:
            ex.inputs['Exposure'].default_value = v; ex.inputs['Exposure'].keyframe_insert('default_value', frame=fr)
    a0 = N.new('CompositorNodeAlphaOver'); L.new(bg.outputs[0], a0.inputs['Background']); L.new(w_img, a0.inputs['Foreground'])
    a1 = N.new('CompositorNodeAlphaOver'); L.new(a0.outputs[0], a1.inputs['Background']); L.new(r1.outputs['Image'], a1.inputs['Foreground'])
    gl = N.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Quality'].default_value = 'Medium'
    gl.inputs['Threshold'].default_value, gl.inputs['Strength'].default_value, gl.inputs['Size'].default_value = bloom
    go = N.new('NodeGroupOutput')
    L.new(a1.outputs[0], gl.inputs['Image']); L.new(gl.outputs['Image'], go.inputs[0])
    scn.compositing_node_group = ng
