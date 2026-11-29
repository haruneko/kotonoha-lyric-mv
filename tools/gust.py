"""突風（言葉の吹雪）：GN で点に言葉を置き、時刻から位置を計算（ベイク不要）。
位置 = p0 + dir × (v0·τ + ½·a·τ²) + 横のうねり（sin の和。発散しない風の代用）、τ = t − ts（ts 前は消す）。
向きは速度方向に寝かせ（滑空）、語ごとにロールが回る。glow は全体の時刻で上がる（前縁が白く光る→白へ）。"""
import bpy, math, random
from mathutils import Vector


def build(lib, n, box_c, box_r, direction, t0, t1, v0=(6, 12), acc=(4, 10), rate_pow=2.2, seed=3, name='gust',
          glow=(31.0, 33.0, 2.5), extra_pts=None, swirl=1.2, fps=24, t_off=0.0):
    """box_c/box_r：出発点の範囲（中心・各軸の半径）。t0〜t1 の間に n 語が出発（後ほど密に：rate_pow）。
    extra_pts=[(p0, ts)]：山の表面から吹き上げる語など、出発点を指定するもの。"""
    rng = random.Random(seed)
    d = Vector(direction).normalized()
    pts = []
    for k in range(n):
        u = (k + rng.random()) / n
        ts = t0 + (t1 - t0) * (u ** (1 / rate_pow))
        p0 = Vector(box_c) + Vector(tuple(rng.uniform(-r, r) for r in box_r))
        pts.append((p0, ts))
    for p0, ts in (extra_pts or []): pts.append((Vector(p0), ts))
    me = bpy.data.meshes.new(name + '_pts'); me.vertices.add(len(pts))
    me.vertices.foreach_set('co', [c for p, _ in pts for c in p])
    def attr(nm, typ, key, vals):
        a = me.attributes.new(nm, typ, 'POINT'); a.data.foreach_set(key, vals)
    attr('ts', 'FLOAT', 'value', [ts for _, ts in pts])
    attr('v0', 'FLOAT', 'value', [rng.uniform(*v0) for _ in pts])
    attr('acc', 'FLOAT', 'value', [rng.uniform(*acc) for _ in pts])
    attr('wid', 'INT', 'value', [rng.randrange(len(lib.objects)) for _ in pts])
    attr('ph', 'FLOAT', 'value', [rng.uniform(0, 6.28) for _ in pts])
    host = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(host)

    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    Nn, L = ng.nodes, ng.links
    def nd(t, **kw):
        x = Nn.new(t)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def A(nm, dt='FLOAT'):
        x = nd('GeometryNodeInputNamedAttribute', data_type=dt); x.inputs['Name'].default_value = nm; return x.outputs[0]
    def Mth(op, a, b=None, c=None):
        x = nd('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L.new(v, x.inputs[i])
        return x.outputs[0]
    def V(op, a, b=None, scale=None):
        x = nd('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (tuple, list)): x.inputs[i].default_value = v
            else: L.new(v, x.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)): x.inputs['Scale'].default_value = scale
            else: L.new(scale, x.inputs['Scale'])
        return x.outputs[0]
    gi = nd('NodeGroupInput'); go = nd('NodeGroupOutput')
    st = nd('GeometryNodeInputSceneTime'); t = Mth('ADD', st.outputs['Seconds'], t_off)   # 曲の秒（t_off = クリップ頭の曲の秒 − 1 コマ）
    tau = Mth('SUBTRACT', t, A('ts')); tauc = Mth('MAXIMUM', tau, 0.0)
    dist = Mth('ADD', Mth('MULTIPLY', A('v0'), tauc), Mth('MULTIPLY', Mth('MULTIPLY', A('acc'), 0.5), Mth('MULTIPLY', tauc, tauc)))
    speed = Mth('ADD', A('v0'), Mth('MULTIPLY', A('acc'), tauc))
    main = V('SCALE', tuple(d), scale=dist)
    # うねり：進行方向に垂直な 2 軸へ、位相の違う sin（時間とともに強く）
    side1 = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < 0.95 else Vector((1, 0, 0)); side2 = d.cross(side1).normalized()
    w = Mth('MINIMUM', Mth('MULTIPLY', tauc, 0.8), 1.0)
    s1 = Mth('MULTIPLY', Mth('SINE', Mth('ADD', Mth('MULTIPLY', tauc, 2.1), A('ph'))), Mth('MULTIPLY', w, swirl))
    s2 = Mth('MULTIPLY', Mth('COSINE', Mth('ADD', Mth('MULTIPLY', tauc, 1.6), Mth('MULTIPLY', A('ph'), 1.7))), Mth('MULTIPLY', w, swirl * 0.7))
    off = V('ADD', V('ADD', main, V('SCALE', tuple(side1), scale=s1)), V('SCALE', tuple(side2), scale=s2))
    sp = nd('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(off, sp.inputs['Offset'])
    dl = nd('GeometryNodeDeleteGeometry', domain='POINT'); L.new(sp.outputs[0], dl.inputs['Geometry'])
    neg = nd('FunctionNodeCompare', data_type='FLOAT', operation='LESS_THAN'); L.new(tau, neg.inputs[0]); neg.inputs[1].default_value = 0.0
    L.new(neg.outputs[0], dl.inputs['Selection'])
    # 向き：進行方向へ（X 軸＝言葉の横方向を速度に）＋ロール
    al = nd('FunctionNodeAlignRotationToVector'); al.axis = 'X'; al.inputs['Vector'].default_value = tuple(d)
    roll = nd('FunctionNodeAxisAngleToRotation'); roll.inputs['Axis'].default_value = (1, 0, 0)
    L.new(Mth('ADD', Mth('MULTIPLY', tauc, Mth('MULTIPLY', speed, 0.35)), A('ph')), roll.inputs['Angle'])
    rr = nd('FunctionNodeRotateRotation'); rr.rotation_space = 'LOCAL'
    L.new(al.outputs[0], rr.inputs['Rotation']); L.new(roll.outputs[0], rr.inputs['Rotate By'])
    ci = nd('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = lib
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    iop = nd('GeometryNodeInstanceOnPoints'); L.new(dl.outputs[0], iop.inputs['Points']); L.new(ci.outputs[0], iop.inputs['Instance'])
    iop.inputs['Pick Instance'].default_value = True; L.new(A('wid', 'INT'), iop.inputs['Instance Index']); L.new(rr.outputs[0], iop.inputs['Rotation'])
    g0, g1, gpk = glow
    gl = Mth('MULTIPLY', Mth('POWER', Mth('MINIMUM', Mth('MAXIMUM', Mth('DIVIDE', Mth('SUBTRACT', t, g0), g1 - g0), 0.0), 1.0), 2.0), gpk)
    sg = nd('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='INSTANCE'); sg.inputs['Name'].default_value = 'glow'
    L.new(iop.outputs[0], sg.inputs['Geometry']); L.new(gl, sg.inputs['Value'])
    L.new(sg.outputs[0], go.inputs[0])
    host.modifiers.new(name, 'NODES').node_group = ng
    return host
