"""Blender 側の共通処理（Blender の Python で import される）"""
import bpy, json, math, sys

def args():
    a = sys.argv[sys.argv.index('--') + 1:]
    return json.loads(a[0])

class Clock:
    def __init__(self, t0, fps):
        self.t0, self.fps = t0, fps
    def f(self, t):  # 曲の秒 -> フレーム番号
        return int(round((t - self.t0) * self.fps)) + 1

def new_scene(cfg):
    bpy.ops.wm.read_homefile(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE'
    scn.render.resolution_x, scn.render.resolution_y = cfg['w'], cfg['h']
    scn.render.fps = cfg['fps']
    scn.frame_start = 1
    scn.frame_end = int(round((cfg['t1'] - cfg['t0']) * cfg['fps']))
    scn.render.image_settings.file_format = 'PNG'
    scn.render.filepath = cfg['frames'] + '\\f_'
    w = bpy.data.worlds.new('world'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = cfg.get('bg', (0.006, 0.007, 0.018, 1))
    scn.world = w
    return scn, Clock(cfg['t0'], cfg['fps'])

def fit_distance(width, lens=50, margin=1.15):
    """横幅 width がちょうど収まるカメラ距離（センサー幅 36mm）"""
    return width * margin / 2 / math.tan(math.atan(18 / lens))

def camera(loc, rot_deg, lens=50):
    bpy.ops.object.camera_add(location=loc, rotation=[math.radians(r) for r in rot_deg])
    cam = bpy.context.object; cam.data.lens = lens
    bpy.context.scene.camera = cam
    return cam

def key_value(node, frame, value, interp='BEZIER'):
    node.outputs[0].default_value = value
    node.outputs[0].keyframe_insert('default_value', frame=frame)

def emission_dissolve_material(name, color, strength=2.0, noise_scale=6.0):
    """reveal(0→1) で出現、dissolve(0→1.05) でノイズ状に欠ける発光マテリアル"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.surface_render_method = 'DITHERED'
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    mix = N.new('ShaderNodeMixShader')
    tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = color; em.inputs['Strength'].default_value = strength
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 4
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    reveal = N.new('ShaderNodeValue'); reveal.name = 'reveal'; reveal.outputs[0].default_value = 0
    dis = N.new('ShaderNodeValue'); dis.name = 'dissolve'; dis.outputs[0].default_value = 0
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    L.new(nz.outputs['Fac'], gt.inputs[0]); L.new(dis.outputs[0], gt.inputs[1])
    L.new(gt.outputs[0], mul.inputs[0]); L.new(reveal.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], mix.inputs['Fac'])
    L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    return m

def emission_material(name, color, strength=2.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = color; em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m

_FONT_K = {}
def font_k(font):
    """Noto の可変フォントは字面が小さく出るので、「零」の高さが size になる倍率を測る"""
    if font.name not in _FONT_K:
        bpy.ops.object.text_add(); t = bpy.context.object
        t.data.body = '零'; t.data.font = font; t.data.size = 1.0
        bpy.ops.object.convert(target='MESH'); o = bpy.context.object
        _FONT_K[font.name] = 1.0 / max(o.dimensions.y, 1e-6)
        bpy.data.objects.remove(o)
    return _FONT_K[font.name]

def text_mesh(body, font, size=1.0, loc=(0, 0, 0), extrude=0.0, bevel=0.0, res=None):
    """縦に立てた（XZ 平面、-Y 向き）文字メッシュを作る。size は漢字1字の高さ"""
    k = font_k(font)
    bpy.ops.object.text_add(location=loc, rotation=(math.radians(90), 0, 0))
    t = bpy.context.object
    t.data.body = body; t.data.font = font; t.data.size = size * k
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.extrude = extrude
    if bevel: t.data.bevel_depth = bevel; t.data.bevel_resolution = 1
    if res: t.data.resolution_u = res
    bpy.ops.object.convert(target='MESH')
    return bpy.context.object

HEAP_WORDS = ['ららら', 'ららら', 'ららら', 'らららら', 'ららら', 'らら', 'ら', 'らららら', 'ららららら', 'らら', 'ららら',
              'らら', 'らら', 'らら', 'ららら', 'らら', 'ららら', 'ららら', 'らら', 'らら', 'らら', 'ららら', 'ららら', 'ら']
import os as _os
_HW = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'assets', 'heap_words.txt')
if _os.path.exists(_HW):   # 作者の過去の歌詞から抜いた言葉（assets/heap_words.txt）があればそれを使う
    HEAP_WORDS = [l.split('#')[0].strip() for l in open(_HW, encoding='utf-8') if l.split('#')[0].strip()]
WORD_COLORS = [(0.82, 0.78, 0.70, 1), (0.70, 0.67, 0.62, 1), (0.92, 0.89, 0.82, 1), (0.6, 0.58, 0.55, 1)]

def word_collection(font, name='words', words=HEAP_WORDS, strength=1.4):
    """パーティクルで撒く「言葉の型」。カメラ外に置く（hide_render するとインスタンスも消える）"""
    lib = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(lib)
    mats = [emission_material(f'{name}{i}', c, strength) for i, c in enumerate(WORD_COLORS)]
    for i, w in enumerate(words):
        ob = text_mesh(w, font, size=1.0, loc=(0, 0, -500 - i * 3))
        ob.rotation_euler = (0, 0, 0); ob.location = (0, 0, 0)
        ob.data.materials.append(mats[i % len(mats)])
        for c in list(ob.users_collection): c.objects.unlink(ob)
        lib.objects.link(ob)
        ob.location = (1000 + i * 5, 1000, -1000)
    return lib

def heap_height(x, y, H=2.2, S=6.0):
    return H * math.exp(-(x * x + (y * 1.3) ** 2) / S)

def word_heap(lib, size=12, sub=80, count=60000, word_size=0.045, H=2.2, S=6.0, base_color=(0.012, 0.012, 0.02, 1), sand_base=False, density_r=6.0, size_random=0.5):
    """言葉を撒いた塚。sand_base=True なら地の色を砂っぽいノイズにして、遠景で言葉の無い部分も砂に見せる"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=sub, y_subdivisions=sub, size=size)
    heap = bpy.context.object
    for v in heap.data.vertices:
        v.co.z = heap_height(v.co.x, v.co.y, H, S)
    heap.data.update()
    if sand_base:
        m = bpy.data.materials.new('sandbase'); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; N.clear()
        o = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); nz = N.new('ShaderNodeTexWhiteNoise')
        tc = N.new('ShaderNodeTexCoord'); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 60
        fl = N.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'
        ramp = N.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.035, 1); ramp.color_ramp.elements[1].color = (0.62, 0.59, 0.53, 1)
        ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.75
        # 中心ほど暗く（言葉が密に乗っている所は地を見せない）
        ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 3.0; mr.inputs['From Max'].default_value = 8.0
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['B'].default_value = (0, 0, 0, 1)
        Lk.new(tc.outputs['Object'], sc.inputs[0]); Lk.new(sc.outputs[0], fl.inputs[0]); Lk.new(fl.outputs[0], nz.inputs['Vector'])
        Lk.new(nz.outputs['Value'], ramp.inputs[0])
        Lk.new(tc.outputs['Object'], ln.inputs[0]); Lk.new(ln.outputs['Value'], mr.inputs['Value'])
        Lk.new(mr.outputs[0], mix.inputs['Factor'])
        mix.inputs['A'].default_value = (0.012, 0.012, 0.02, 1)
        Lk.new(ramp.outputs[0], mix.inputs['B'])
        Lk.new(mix.outputs['Result'], em.inputs['Color']); Lk.new(em.outputs[0], o.inputs['Surface'])
        heap.data.materials.append(m)
    else:
        heap.data.materials.append(emission_material('heapbase', base_color, 1.0))
    vg = heap.vertex_groups.new(name='density')
    for v in heap.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        vg.add([v.index], max(0.0, min(1.0, 1.2 - r / density_r)), 'REPLACE')
    psys = heap.modifiers.new('words', 'PARTICLE_SYSTEM').particle_system
    psys.vertex_group_density = 'density'
    ps = psys.settings
    ps.count = count; ps.frame_start = 1; ps.frame_end = 1; ps.lifetime = 100000
    ps.emit_from = 'FACE'; ps.physics_type = 'NO'
    ps.render_type = 'COLLECTION'; ps.instance_collection = lib; ps.use_collection_pick_random = True
    ps.particle_size = word_size; ps.size_random = size_random
    ps.use_rotations = True; ps.rotation_mode = 'GLOB_X'; ps.phase_factor_random = 2.0; ps.rotation_factor_random = 0.12
    heap.show_instancer_for_render = True
    return heap

def smooth_keys(obj, path, frames_values, interp='BEZIER'):
    for fr, val in frames_values:
        setattr(obj, path, val); obj.keyframe_insert(path, frame=fr)

def solid_text_material(name, color, emit=1.2):
    """厚みのある文字用：光で側面に陰影が出る＋自発光。reveal(0→1) で出現"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.surface_render_method = 'DITHERED'
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    pb = N.new('ShaderNodeBsdfPrincipled'); pb.name = 'pb'
    pb.inputs['Base Color'].default_value = color; pb.inputs['Roughness'].default_value = 0.55
    pb.inputs['Emission Color'].default_value = color; pb.inputs['Emission Strength'].default_value = emit
    reveal = N.new('ShaderNodeValue'); reveal.name = 'reveal'; reveal.outputs[0].default_value = 0
    # 側面（視線に対して斜めの面）ほど発光を弱め、厚みを見せる
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = N.new('ShaderNodeMath'); inv.operation = 'MULTIPLY_ADD'; inv.inputs[1].default_value = -0.85; inv.inputs[2].default_value = 1.0
    es = N.new('ShaderNodeValue'); es.name = 'emit'; es.outputs[0].default_value = emit
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    L.new(lw.outputs['Facing'], inv.inputs[0]); L.new(inv.outputs[0], mul.inputs[0]); L.new(es.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], pb.inputs['Emission Strength'])
    L.new(reveal.outputs[0], mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(pb.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    return m

def fcurves(obj):
    if not obj.animation_data or not obj.animation_data.action: return []
    ad = obj.animation_data.action
    try:
        return [fc for layer in ad.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    except AttributeError:
        return list(ad.fcurves)

def ease(obj, mode):
    """mode='in'（ゆっくり始まる）/'out'（ゆっくり止まる）を各区間に"""
    for fc in fcurves(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = 'SINE'; kp.easing = 'EASE_IN' if mode == 'in' else 'EASE_OUT'

def render(cfg, clk):
    """cfg['stills'] があればその時刻の静止画だけ、なければ連番を書き出す"""
    scn = bpy.context.scene
    if cfg.get('stills'):
        for t in cfg['stills']:
            for fr in range(1, clk.f(t) + 1): scn.frame_set(fr)   # パーティクル等を順に進める
            scn.render.filepath = cfg['frames'] + f'\\s_{t:05.1f}.png'
            bpy.ops.render.render(write_still=True)
    else:
        if scn.rigidbody_world is not None:     # 物理は描画の前に全コマを順に進めてキャッシュを埋める（しないと途中で止まる）
            for fr in range(scn.frame_start, scn.frame_end + 1): scn.frame_set(fr)
        bpy.ops.render.render(animation=True)

def drift(obj, loc_amp=0.03, rot_amp=0.04, period_frames=60, seed=0.0, frames=None):
    """ゆらぎ：位置と回転の F カーブにノイズを足し、止まって見えないようにする。frames=(start,end) でその間だけ"""
    for fc in fcurves(obj):
        if fc.data_path not in ('location', 'rotation_euler'):
            continue
        md = fc.modifiers.new('NOISE')
        md.scale = period_frames * (0.8 + 0.4 * ((seed * 7.3 + fc.array_index) % 1))
        md.strength = (loc_amp if fc.data_path == 'location' else rot_amp) * 2
        md.phase = seed * 13.7 + fc.array_index * 5.1
        md.blend_type = 'ADD'
        if frames:
            md.use_restricted_range = True; md.frame_start, md.frame_end = frames
            md.blend_in = md.blend_out = min(8, (frames[1] - frames[0]) / 3)

def object_color_material(name, emit=0.35):
    """オブジェクトごとの色（obj.color）で塗る厚み付き文字用。床の大量の言葉に1つのマテリアルで済ませる"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); pb = N.new('ShaderNodeBsdfPrincipled'); oi = N.new('ShaderNodeObjectInfo')
    pb.inputs['Roughness'].default_value = 0.6; pb.inputs['Emission Strength'].default_value = emit
    L.new(oi.outputs['Color'], pb.inputs['Base Color']); L.new(oi.outputs['Color'], pb.inputs['Emission Color'])
    L.new(pb.outputs[0], out.inputs['Surface'])
    return m

TAU = 2 * math.pi

def camera_look(loc, target, lens=50):
    """target を注視するカメラ"""
    cam = camera(loc, (0, 0, 0), lens)
    tg = bpy.data.objects.new('cam_target', None); bpy.context.scene.collection.objects.link(tg); tg.location = target
    c = cam.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return cam

def plain_floor(z=0.0, color=(0.035, 0.035, 0.038, 1), size=80):
    """何もない無機質な床"""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    fl = bpy.context.object
    m = bpy.data.materials.new('plainfloor'); m.use_nodes = True
    pb = m.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = color; pb.inputs['Roughness'].default_value = 0.85
    fl.data.materials.append(m)
    return fl

def _set_ease(ob, frame, interp, easing):
    for fc in fcurves(ob):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.5:
                kp.interpolation = interp; kp.easing = easing

def tumble_land(ob, clk, rng, t_start, t_hit, p_land, yaw, size, spin_p=(0.6, 0.45), tilt_k=1.0, back_first=False):
    """現在の位置・回転から落ち始め、t_hit で床に斜めに当たり、小さく跳ねて転がり、平らに寝そべる。
    回転は整数回転を足すので、最後は必ず文字面が上を向く。"""
    spin = lambda p: rng.choice([1, -1]) if rng.random() < p else 0
    sx, sy = spin(spin_p[0]), spin(spin_p[1])
    tilt = (rng.uniform(0.25, 0.45) * rng.choice([1, -1]) * tilt_k, rng.uniform(0.15, 0.35) * rng.choice([1, -1]) * tilt_k)
    slide = (rng.uniform(-0.12, 0.12) * size / 0.6, rng.uniform(0.0, 0.18) * size / 0.6)
    fs, fh = clk.f(t_start), clk.f(t_hit)
    fb, fe = clk.f(t_hit + 0.16), clk.f(t_hit + 0.45)
    ob.keyframe_insert('location', frame=fs); ob.keyframe_insert('rotation_euler', frame=fs)
    # 当たる：少し傾いた状態で
    ob.location = (p_land[0], p_land[1], p_land[2] + size * 0.12)
    ob.rotation_euler = (TAU * sx + tilt[0], TAU * sy + tilt[1], yaw)
    ob.keyframe_insert('location', frame=fh); ob.keyframe_insert('rotation_euler', frame=fh)
    # 小さく跳ねる
    ob.location = (p_land[0] + slide[0] * 0.5, p_land[1] + slide[1] * 0.5, p_land[2] + size * 0.22)
    ob.rotation_euler = (TAU * sx - tilt[0] * 0.5, TAU * sy - tilt[1] * 0.4, yaw + rng.uniform(-0.15, 0.15))
    ob.keyframe_insert('location', frame=fb); ob.keyframe_insert('rotation_euler', frame=fb)
    # 寝そべる
    ob.location = (p_land[0] + slide[0], p_land[1] + slide[1], p_land[2])
    ob.rotation_euler = (TAU * sx, TAU * sy, yaw + rng.uniform(-0.1, 0.1))
    ob.keyframe_insert('location', frame=fe); ob.keyframe_insert('rotation_euler', frame=fe)
    _set_ease(ob, fs, 'SINE', 'EASE_IN')     # 落下はゆっくり始まり加速
    _set_ease(ob, fh, 'SINE', 'EASE_OUT')    # 跳ね上がり
    _set_ease(ob, fb, 'SINE', 'EASE_IN_OUT') # 落ち着く
    if back_first:   # 奥行き方向だけ先に動かす → 一度奥へ下がってから落ちる軌道
        for fc in fcurves(ob):
            if fc.data_path == 'location' and fc.array_index == 1:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - fs) < 0.5: kp.interpolation = 'CIRC'; kp.easing = 'EASE_OUT'

def drop_land(ob, clk, rng, t_start, dur, p_land, size, face_down_p=0.2):
    """重力で真下へ落とす。止まった状態から加速（QUAD）、回転は向きも量も1文字ずつランダム。
    床には角から斜めに当たり、跳ねずにそのまま平らに倒れ込む。たまに伏せて落ちる。"""
    fs, fh = clk.f(t_start), clk.f(t_start + dur)
    fe = clk.f(t_start + dur + rng.uniform(0.12, 0.22))
    ob.keyframe_insert('location', frame=fs); ob.keyframe_insert('rotation_euler', frame=fs)
    r0 = ob.rotation_euler.copy()
    rx = math.pi if rng.random() < face_down_p else 0.0
    rz = r0.z + rng.uniform(-1.3, 1.3)
    tilt = (rng.uniform(0.12, 0.35) * rng.choice([1, -1]), rng.uniform(0.0, 0.3) * rng.choice([1, -1]))
    ob.location = (p_land[0], p_land[1], p_land[2] + size * 0.1)
    ob.rotation_euler = (rx + tilt[0], tilt[1], rz - rng.uniform(-0.2, 0.2))
    ob.keyframe_insert('location', frame=fh); ob.keyframe_insert('rotation_euler', frame=fh)
    ob.location = (p_land[0] + rng.uniform(-0.05, 0.05) * size, p_land[1] + rng.uniform(-0.05, 0.05) * size, p_land[2])
    ob.rotation_euler = (rx, 0.0, rz)
    ob.keyframe_insert('location', frame=fe); ob.keyframe_insert('rotation_euler', frame=fe)
    for fc in fcurves(ob):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - fs) < 0.5:
                if fc.data_path == 'location':   # z は等加速度、水平は等速
                    kp.interpolation = 'QUAD' if fc.array_index == 2 else 'LINEAR'; kp.easing = 'EASE_IN'
                else:
                    kp.interpolation = 'SINE'; kp.easing = 'EASE_IN'
            elif abs(kp.co.x - fh) < 0.5:
                kp.interpolation = 'SINE'; kp.easing = 'EASE_OUT'

def fade_color(m, N, keys):
    """keys: [(frame, color, emit)]  solid_text_material の色と発光を時間で変える"""
    pb = N['pb']
    for fr, col, st in keys:
        for inp in ('Base Color', 'Emission Color'):
            pb.inputs[inp].default_value = col; pb.inputs[inp].keyframe_insert('default_value', frame=fr)
        key_value(N['emit'], fr, st)
