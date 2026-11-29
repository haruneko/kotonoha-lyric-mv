"""アニメ調（トゥーン）ルック。docs/research_toon.md の検証済みレシピをまとめたもの。
- toonify_model(root, arm): MMD の全材質をトゥーンに差し替え、顔は球ランバート、MMD 純正エッジで輪郭線
- text_material / color_material: 字の正面と側面を形で塗り分け（光に依存しない）、紺への距離フォグ
- finish(scn, key_obj): 色管理 Standard、キーの向きを材質へ反映、キャラだけに当てるリム、Glare(Bloom)
"""
import bpy, math
from mathutils import Vector

NAVY = (0.006, 0.007, 0.018, 1)
KEY_E = 2.5
SHADOW_SKIN = (0.80, 0.66, 0.78, 1)
SHADOW_COOL = (0.55, 0.58, 0.82, 1)
RIM_COL = (0.55, 0.7, 1.0, 1)
FACE_MATS = {'face', 'face_z', 'face_z2', 'cheek', 'cheek2', 'cheek3', 'mayu', 'mayu_shd', 'eye', 'kuro', 'ha', 'tan'}
UNLIT_MATS = {'e_light', 'e_star', 'namida', 'hair_w'}
SKIN_MATS = {'body', 'face', 'face_z', 'cheek', 'cheek2', 'cheek3', 'mayu_shd'}
STATE = {'char_col': None, 'face_c': None, 'toon_mats': [], 'texts': []}


def nn(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def math_n(nt, op, a, b=None, c=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def stepped_ramp(nt, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); cr = r.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position, cr.elements[0].color = stops[0]
    cr.elements[1].position, cr.elements[1].color = stops[1]
    for p, col in stops[2:]:
        cr.elements.new(p).color = col
    return r


# ---------------- キャラクター ----------------
def face_lambert(nt, face_c):
    L = nt.links
    geo = nn(nt, 'ShaderNodeNewGeometry')
    cpos = nn(nt, 'ShaderNodeCombineXYZ'); cpos.name = 'face_center_pos'
    for k, ax in enumerate('XYZ'):
        fc = cpos.inputs[k].driver_add('default_value'); dr = fc.driver; dr.type = 'AVERAGE'
        v = dr.variables.new(); v.type = 'TRANSFORMS'
        v.targets[0].id = face_c; v.targets[0].transform_type = 'LOC_' + ax
        v.targets[0].transform_space = 'WORLD_SPACE'
    sub = nn(nt, 'ShaderNodeVectorMath', operation='SUBTRACT')
    L.new(geo.outputs['Position'], sub.inputs[0]); L.new(cpos.outputs[0], sub.inputs[1])
    sn = nn(nt, 'ShaderNodeVectorMath', operation='NORMALIZE'); L.new(sub.outputs[0], sn.inputs[0])
    mixn = nn(nt, 'ShaderNodeMix', data_type='VECTOR'); mixn.inputs['Factor'].default_value = 0.75
    L.new(geo.outputs['Normal'], mixn.inputs['A']); L.new(sn.outputs[0], mixn.inputs['B'])
    ld = nn(nt, 'ShaderNodeCombineXYZ'); ld.name = 'key_dir'
    dot = nn(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT')
    L.new(mixn.outputs['Result'], dot.inputs[0]); L.new(ld.outputs[0], dot.inputs[1])
    lit = math_n(nt, 'MULTIPLY_ADD', dot.outputs['Value'], 0.5, 0.5)
    ramp = stepped_ramp(nt, [(0.0, SHADOW_SKIN), (0.42, (1, 1, 1, 1))])
    L.new(lit, ramp.inputs['Fac']); return ramp.outputs['Color']


def add_shader_rim(nt, col):
    L = nt.links
    lw = nn(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    geo = nn(nt, 'ShaderNodeNewGeometry')
    rd = nn(nt, 'ShaderNodeCombineXYZ'); rd.name = 'rim_dir'
    dot = nn(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT')
    L.new(geo.outputs['Normal'], dot.inputs[0]); L.new(rd.outputs[0], dot.inputs[1])
    edge = math_n(nt, 'GREATER_THAN', lw.outputs['Facing'], 0.62)
    side = math_n(nt, 'GREATER_THAN', dot.outputs['Value'], 0.05)
    rv = nn(nt, 'ShaderNodeValue'); rv.name = 'rim_amount'; rv.outputs[0].default_value = 0.0
    k_ = math_n(nt, 'MULTIPLY', math_n(nt, 'MULTIPLY', edge, side), rv.outputs[0])
    scr = nn(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='SCREEN'); scr.inputs['B'].default_value = RIM_COL
    L.new(k_, scr.inputs['Factor']); L.new(col, scr.inputs['A']); return scr.outputs['Result']


def toon_from_mmd(src, face_c):
    m = src.copy(); m.name = src.name + '_toon'
    nt = m.node_tree; N = nt.nodes; L = nt.links
    sh = N.get('mmd_shader'); tex = N.get('mmd_base_tex'); uvg = N.get('mmd_tex_uv')
    if sh is None: return m
    alpha_v = sh.inputs['Alpha'].default_value
    diff_c = tuple(sh.inputs['Diffuse Color'].default_value)
    out = N['Material Output']
    for n in list(N):
        if n not in (out, tex, uvg): N.remove(n)
    if tex is not None and tex.image is not None:
        col = tex.outputs['Color']; alpha = math_n(nt, 'MULTIPLY', tex.outputs['Alpha'], alpha_v)
    else:
        rgb = nn(nt, 'ShaderNodeRGB'); rgb.outputs[0].default_value = (*diff_c[:3], 1)
        col = rgb.outputs[0]; alpha = math_n(nt, 'MULTIPLY', 1.0, alpha_v)
    base = src.name.split('.')[0]
    lit = None
    if base in UNLIT_MATS:
        pass
    elif base in FACE_MATS:
        lit = face_lambert(nt, face_c)
    else:
        d = nn(nt, 'ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (1, 1, 1, 1)
        s2r = nn(nt, 'ShaderNodeShaderToRGB'); L.new(d.outputs[0], s2r.inputs[0])
        f = math_n(nt, 'DIVIDE', s2r.outputs['Color'], KEY_E)
        sc = SHADOW_SKIN if base in SKIN_MATS else SHADOW_COOL
        ramp = stepped_ramp(nt, [(0.0, sc), (0.12, (1, 1, 1, 1)), (1.4, (1.25, 1.3, 1.45, 1))])
        L.new(f, ramp.inputs['Fac']); lit = ramp.outputs['Color']
    if lit is not None:
        mul = nn(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs['Factor'].default_value = 1
        L.new(col, mul.inputs['A']); L.new(lit, mul.inputs['B']); col = mul.outputs['Result']
    if base not in UNLIT_MATS:
        col = add_shader_rim(nt, col)
    em = nn(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    L.new(col, em.inputs['Color'])
    tr = nn(nt, 'ShaderNodeBsdfTransparent'); mix = nn(nt, 'ShaderNodeMixShader')
    L.new(alpha, mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    STATE['toon_mats'].append(m)
    return m


def toonify_model(root, arm):
    scn = bpy.context.scene
    body = [o for o in root.children_recursive if o.type == 'MESH' and o.find_armature() == arm][0]
    cc = bpy.data.collections.new('char'); scn.collection.children.link(cc); cc.objects.link(body)
    face_c = bpy.data.objects.new('face_center', None); scn.collection.objects.link(face_c)
    face_c.parent = arm; face_c.parent_type = 'BONE'; face_c.parent_bone = '頭'
    bpy.context.view_layer.update()
    head = arm.matrix_world @ arm.pose.bones['頭'].head
    face_c.matrix_world.translation = head + Vector((0, -0.01, 0.075))
    for i, m in enumerate(list(body.data.materials)):
        body.data.materials[i] = toon_from_mmd(m, face_c)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = root
    bpy.ops.mmd_tools.edge_preview_setup(action='CREATE')
    mod = body.modifiers.get('mmd_edge_preview')
    if mod:
        for m in body.data.materials[mod.material_offset:]:
            m.use_backface_culling = True; m.use_backface_culling_shadow = True
    STATE['char_col'] = cc; STATE['face_c'] = face_c
    return body


# ---------------- 言葉 ----------------
def _face_side(nt, face_col_socket, side_k=0.38, side_tint=(0.10, 0.11, 0.22)):
    """正面（オブジェクト空間 ±Z）は素の色、側面は暗い紺寄り"""
    L = nt.links
    tc = nn(nt, 'ShaderNodeTexCoord'); sep = nn(nt, 'ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], sep.inputs[0])
    face = math_n(nt, 'GREATER_THAN', math_n(nt, 'ABSOLUTE', sep.outputs['Z']), 0.8)
    side = nn(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); side.inputs['Factor'].default_value = 1
    L.new(face_col_socket, side.inputs['A']); side.inputs['B'].default_value = (side_k, side_k, side_k * 1.1, 1)
    add = nn(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='ADD'); add.inputs['Factor'].default_value = 1
    L.new(side.outputs['Result'], add.inputs['A']); add.inputs['B'].default_value = (*side_tint, 1)
    mix = nn(nt, 'ShaderNodeMix', data_type='RGBA')
    L.new(add.outputs['Result'], mix.inputs['A']); L.new(face_col_socket, mix.inputs['B']); L.new(face, mix.inputs['Factor'])
    return mix.outputs['Result']


def _fog(nt, col_socket, fog):
    L = nt.links
    cam = nn(nt, 'ShaderNodeCameraData'); mr = nn(nt, 'ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = fog
    L.new(cam.outputs['View Z Depth'], mr.inputs['Value'])
    f = nn(nt, 'ShaderNodeMix', data_type='RGBA'); f.inputs['B'].default_value = NAVY
    L.new(mr.outputs[0], f.inputs['Factor']); L.new(col_socket, f.inputs['A'])
    return f.outputs['Result']


def text_material(name, color, emit=1.0, fog=(30.0, 160.0)):
    """歌詞などの字。nodes: 'col'(RGB) 'emit'(Value) 'reveal'(Value)。fade_color はこの版を使う"""
    m = bpy.data.materials.new(name); m.surface_render_method = 'DITHERED'
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = nn(nt, 'ShaderNodeOutputMaterial')
    rgb = nn(nt, 'ShaderNodeRGB'); rgb.name = 'col'; rgb.outputs[0].default_value = color
    es = nn(nt, 'ShaderNodeValue'); es.name = 'emit'; es.outputs[0].default_value = emit
    rv = nn(nt, 'ShaderNodeValue'); rv.name = 'reveal'; rv.outputs[0].default_value = 0
    col = _fog(nt, _face_side(nt, rgb.outputs[0]), fog)
    em = nn(nt, 'ShaderNodeEmission'); L.new(col, em.inputs['Color']); L.new(es.outputs[0], em.inputs['Strength'])
    tr = nn(nt, 'ShaderNodeBsdfTransparent'); mix = nn(nt, 'ShaderNodeMixShader')
    L.new(rv.outputs[0], mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    return m


def color_material(name, emit=0.3, fog=(30.0, 160.0)):
    """量産する字（obj.color で色分け）"""
    m = bpy.data.materials.new(name)
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = nn(nt, 'ShaderNodeOutputMaterial'); oi = nn(nt, 'ShaderNodeObjectInfo')
    col = _fog(nt, _face_side(nt, oi.outputs['Color']), fog)
    em = nn(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.9 + emit
    L.new(col, em.inputs['Color']); L.new(em.outputs[0], out.inputs['Surface'])
    return m


def fade_color(m, N, keys):
    for fr, col, st in keys:
        N['col'].outputs[0].default_value = col; N['col'].outputs[0].keyframe_insert('default_value', frame=fr)
        N['emit'].outputs[0].default_value = st; N['emit'].outputs[0].keyframe_insert('default_value', frame=fr)


def hull_material(name, rgba):
    m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = rgba; nt.links.new(e.outputs[0], out.inputs['Surface'])
    m.use_backface_culling = True; m.use_backface_culling_shadow = True
    return m


_HULL = {}
def glyph_hull(ob, thick, col=(0.02, 0.025, 0.06, 1)):
    if 'm' not in _HULL: _HULL['m'] = hull_material('ghull', col)
    if _HULL['m'].name not in [mm.name for mm in ob.data.materials if mm]:
        ob.data.materials.append(_HULL['m'])
    k = [mm.name if mm else '' for mm in ob.data.materials].index(_HULL['m'].name)
    s = ob.modifiers.new('outline', 'SOLIDIFY')
    s.thickness = -thick; s.offset = 1; s.use_flip_normals = True; s.use_rim = False; s.material_offset = k
    return s


# ---------------- 仕上げ ----------------
def glare(scn, strength=0.6, size=0.7, threshold=1.0):
    ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
    gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Quality'].default_value = 'Medium'
    gl.inputs['Threshold'].default_value = threshold; gl.inputs['Strength'].default_value = strength
    gl.inputs['Size'].default_value = size
    ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], go.inputs[0])
    scn.compositing_node_group = ng


def finish(scn, key_obj, rim_dir=(0.35, 0.85, 0.35), rim_energy=6.0, rim_amount=0.85, bloom=True):
    scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
    key_dir = key_obj.matrix_world.to_quaternion() @ Vector((0, 0, 1))   # 面→光の向き
    rd = Vector(rim_dir).normalized()
    for m in STATE['toon_mats']:
        N = m.node_tree.nodes
        if 'key_dir' in N:
            for k in range(3): N['key_dir'].inputs[k].default_value = key_dir[k]
        if 'rim_dir' in N:
            for k in range(3): N['rim_dir'].inputs[k].default_value = rd[k]
        if 'rim_amount' in N: N['rim_amount'].outputs[0].default_value = rim_amount
    if STATE['char_col'] is not None and rim_energy > 0:
        d = bpy.data.lights.new('rim', 'SUN'); d.energy = rim_energy; d.color = (0.75, 0.85, 1.0); d.angle = math.radians(3)
        o = bpy.data.objects.new('rim', d); scn.collection.objects.link(o)
        o.rotation_euler = (-rd).to_track_quat('-Z', 'Y').to_euler()
        o.light_linking.receiver_collection = STATE['char_col']
    if bloom: glare(scn)
