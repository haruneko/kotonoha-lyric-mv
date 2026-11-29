"""3S v4（さらさら 268.6〜 すくう手のまま止める）の 3D の字の世界。tools/sabi_conte_s3v4.py の stills から呼ぶ（cfg world3d）。
時刻は 3S の秒（world_t）。字の位置・色は全部その時刻の関数（静止画でも 2 秒の動画でも同じ動き）。
  灰：地面に積もった灰の字（平らに寝る）と、まっすぐ下へ落ちる暗い灰の字。手のひらに灰の字 5 つ、指のあいだから 1 つずつ落ちる。
  色：地面の灰の字が、生まれる時刻にその場で色に変わり、浮いて昇る（字の形のまま、横に揺れて回り、昇るほど遅くなる。尾は引かない）。
      出どころは時刻とともに増える（270.0 に足もとの奥で 1 つ → 遠くに 3〜4 → まわり全部）。手からは出さない。
  274.41 に右手から灰の字が 1 つ落ち、275.29（零れ「ど」）で色に変わって昇る（3 カット目で追う字）。
  手前を通る大きい色の句（読める大きさ、句のまとまり）。283.16 から色が褪せて灰に戻り、ゆっくり落ちはじめる（1A' への渡し）。"""
import bpy, math, random, os
from mathutils import Vector, Matrix, Quaternion

READY = False
ST = {}
FONT = os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf'
PAL = [(1.0, 0.45, 0.10), (1.0, 0.74, 0.16), (1.0, 0.28, 0.24), (0.96, 0.26, 0.58), (0.68, 0.32, 1.0), (0.30, 0.48, 1.0), (0.10, 0.80, 0.85), (0.38, 0.90, 0.30)]
GREY_HEAP = (0.20, 0.21, 0.25); GREY_FALL = (0.16, 0.17, 0.20); GREY_HAND = (0.55, 0.56, 0.60)

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def lerp3(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))

def phrases(root):
    p = os.path.join(root, 'assets', 'past_lyric_phrases.txt'); out = []
    for ln in open(p, encoding='utf-8'):
        ln = ln.strip()
        if ln and not ln.startswith('#') and 4 <= len(ln) <= 7: out.append(ln)
    return out

def mat(name, strength):
    m = bpy.data.materials.new(name); m.surface_render_method = 'DITHERED'
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    o = N.new('ShaderNodeOutputMaterial'); oi = N.new('ShaderNodeObjectInfo')
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(oi.outputs['Color'], em.inputs['Color']); L.new(oi.outputs['Alpha'], mx.inputs['Fac'])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs['Surface'])
    return m

def glyph_mesh(ch, font):
    if ch in ST['meshes']: return ST['meshes'][ch]
    cu = bpy.data.curves.new('g_' + ch, 'FONT'); cu.body = ch; cu.font = font; cu.size = 1.0; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.resolution_u = 3; cu.offset = 0.022
    ob = bpy.data.objects.new('tmp_' + ch, cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    # 字の中心を原点に
    if len(me.vertices):
        c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices); me.transform(Matrix.Translation(-c))
    bpy.data.objects.remove(ob); ST['meshes'][ch] = me
    return me

def add(ch, kind, **kw):
    me = glyph_mesh(ch, ST['font'])
    ob = bpy.data.objects.new('w3_%s_%d' % (kind, len(ST['els'])), me); ST['coll'].objects.link(ob)
    ob.rotation_mode = 'QUATERNION'
    if len(me.materials) == 0: me.materials.append(ST['mg'])
    ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = ST['mg']
    e = dict(ob=ob, kind=kind, **kw); ST['els'].append(e); return e

def flat_q(yaw): return Quaternion((0, 0, 1), yaw)            # 字の面が上を向く（地面に寝る）
def bill_q(pos, cam, roll):
    """字の面（+Z）をカメラへ、字の上（+Y）を世界の上へ。roll は面の軸まわり"""
    if cam is None: d = Vector((0, -1, 0))
    else: d = (cam.matrix_world.translation - pos).normalized()
    up = Vector((0, 0, 1)); x = up.cross(d)
    if x.length < 1e-4: x = Vector((1, 0, 0))
    x.normalize(); y = d.cross(x).normalized()
    q = Matrix((x, y, d)).transposed().to_quaternion()
    return q @ Quaternion((0, 0, 1), roll)

def setup(scn, arm, MW, pb, CM, cfg):
    global READY
    rng = random.Random(24); ST.update(meshes={}, els=[])
    ST['font'] = bpy.data.fonts.load(FONT)
    co = bpy.data.collections.new('w3'); scn.collection.children.link(co); ST['coll'] = co
    ST['mg'] = mat('w3_grey', 1.0); ST['mc'] = mat('w3_col', 1.0); ST['mh'] = mat('w3_hand', 1.0)
    PH = phrases(cfg['root_posix'] if 'root_posix' in cfg else cfg['root'])
    chars = sorted(set(''.join(PH)))
    # --- 地面の灰の字（積もり）
    for i in range(1500):
        r = 0.45 + 13.0 * rng.random() ** 1.6; a = rng.uniform(0, 2 * math.pi)
        p = Vector((r * math.sin(a), r * math.cos(a), 0.004 + 0.03 * rng.random()))
        s = 0.07 + 0.012 * r + rng.uniform(-0.02, 0.02)
        add(rng.choice(chars), 'heap', p=p, s=s, yaw=rng.uniform(0, 6.28), tilt=rng.uniform(-0.25, 0.25), r=r)
    # --- まっすぐ落ちる暗い灰の字
    for i in range(320):
        r = 0.5 + 6.0 * rng.random() ** 1.3; a = rng.uniform(0, 2 * math.pi)
        add(rng.choice(chars), 'fall', p=Vector((r * math.sin(a), r * math.cos(a), 0)), s=rng.uniform(0.05, 0.09) * (1 + 0.15 * r),
            v=rng.uniform(0.40, 0.65), ph=rng.uniform(0, 4.5), roll=rng.uniform(-0.3, 0.3))
    # --- 手のひらの灰の字（掌の中心＝人差し指と小指の付け根の中点＋少し上）
    bpy.context.view_layer.update()
    pal = {}
    for s in ('.L', '.R'):
        if arm is None: pal[s] = Vector((0.093 if s == '.L' else -0.093, -0.419, 1.199)); continue      # 人物なし（色の向きの試し）
        wr = MW @ pb['手首' + s].head; m = (MW @ pb['人指１' + s].head + MW @ pb['小指１' + s].head) / 2
        pal[s] = (wr * 0.45 + m * 0.55) + Vector((0, 0, 0.022))
    ST['pal'] = pal
    hw = [('.L', (0.012, 0.006), 0.4), ('.L', (-0.018, -0.022), -0.6), ('.R', (-0.010, 0.004), -0.3), ('.R', (0.016, -0.024), 0.8), ('.R', (0.0, -0.040), 0.1)]
    for k, (s, (dx, dy), yaw) in enumerate(hw):
        add(rng.choice(chars), 'hand', p=pal[s] + Vector((dx, dy, 0.004 * k)), s=0.030, yaw=yaw)
    # 指のあいだから落ちる灰の字（周期的に）
    for k in range(10):
        s = '.L' if k % 2 else '.R'; edge = pal[s] + Vector(((0.05 if s == '.L' else -0.05) * rng.uniform(0.2, 1.0), rng.uniform(-0.06, 0.02), -0.03))
        add(rng.choice(chars), 'slip', p=edge, s=0.03, t0=268.0 + k * 1.55 + rng.uniform(0, 0.5), v=0.55, roll=rng.uniform(-0.4, 0.4))
    # --- 色の出どころ（地面の灰の字が色に変わって昇る）：(x, y, 生まれる最初の秒, 本数)
    SRC = [(0.75, 4.5, 269.7, 14)]                                                           # 1：足もとの奥（正面から見える）
    SRC += [(-2.5, -8.0, 270.9, 18), (3.2, -10.5, 271.3, 18), (-6.0, -12.0, 271.8, 16), (1.0, -6.0, 272.2, 16)]    # 2：前の原の遠く 3〜4 か所
    SRC += [(3.0, 1.0, 272.4, 24), (2.2, -2.0, 272.9, 22), (4.5, 3.5, 273.2, 22), (3.5, -0.6, 273.0, 20)]                # 3：横から見て奥（本人の左側）
    for i in range(16): a = rng.uniform(0, 6.28); r = rng.uniform(1.2, 9.0); SRC.append((r * math.sin(a), r * math.cos(a), rng.uniform(274.4, 275.6), 16))
    for i in range(52): a = rng.uniform(0, 6.28); r = rng.uniform(0.9, 11.0); SRC.append((r * math.sin(a), r * math.cos(a), rng.uniform(275.3, 277.3), 26))
    ST['src'] = SRC
    for sx, sy, tb, n in SRC:
        for k in range(n):
            p = Vector((sx + rng.gauss(0, 0.28), sy + rng.gauss(0, 0.28), 0.01))
            add(rng.choice(chars), 'rise', p=p, s=rng.uniform(0.13, 0.22) * (1 + 0.06 * math.hypot(sx, sy)), tb=tb + k * rng.uniform(0.10, 0.22),
                hm=rng.uniform(2.6, 6.5), tau=rng.uniform(2.2, 3.4), amp=rng.uniform(0.08, 0.22), om=rng.uniform(1.0, 1.8), ph=rng.uniform(0, 6.28),
                col=PAL[rng.randrange(len(PAL))], yaw=rng.uniform(0, 6.28))
    # --- 3 カット目で追う字：右手から 274.41 に落ち、275.29 で色に変わって昇る
    add(rng.choice(chars), 'key', p=pal['.R'] + Vector((-0.045, -0.03, -0.03)), s=0.09, col=PAL[0])
    # --- 手前を通る大きい色の句（読める大きさ）：(中心, 生まれる秒, 字の大きさ, 縦か)
    BIG = [((-2.85, -1.25, 0.10), 276.25, 0.16, False), ((-2.30, -1.75, 0.05), 276.7, 0.13, True), ((-1.55, -0.30, -0.10), 277.2, 0.12, False),
           ((-0.38, -0.42, 0.62), 281.0, 0.03, False), ((0.35, 0.45, 0.70), 280.8, 0.06, True), ((-0.55, -0.05, 0.60), 281.2, 0.04, True)]
    for c, tb, sz, vert in BIG:
        ph = rng.choice(PH); col = PAL[rng.randrange(len(PAL))]
        for j, ch in enumerate(ph):
            off = Vector((0, 0, -j * sz * 1.05)) if vert else Vector((j * sz * 1.0 - len(ph) * sz / 2, 0, rng.gauss(0, sz * 0.12)))
            add(ch, 'big', base=Vector(c), off=off, s=sz, tb=tb + j * 0.03, col=col, ph=rng.uniform(0, 6.28), rv=rng.uniform(0.18, 0.28))
    # --- 1A' への渡し：ひとつ（283.82）ふたつ（285.0）、灰の字が上から開いた手に落ち、指のあいだを抜ける
    for tl, side in ((284.25, '.R'), (285.55, '.L')):
        add(rng.choice(chars), 'drop', p=pal[side] + Vector((0, -0.01, 0.02)), s=0.035, tl=tl, roll=rng.uniform(-0.3, 0.3))
    READY = True
    print('LOG w3 setup', len(ST['els']), 'chars', len(chars), 'palms', {k: tuple(round(x, 3) for x in v) for k, v in pal.items()}, flush=True)

def fade_k(t):
    """283.16 から色が褪せる（0＝色、1＝灰）"""
    return sm((t - 283.16) / 1.8)

def update(t, cam):
    fk = fade_k(t)
    for e in ST['els']:
        ob = e['ob']; k = e['kind']; s = e['s']; vis = True; col = None; a = 1.0; m = ST['mg']
        if k == 'heap':
            p = e['p']; q = flat_q(e['yaw']) @ Quaternion((1, 0, 0), e['tilt'])
            # 地面も、近くの出どころが生まれた後で淡く色づく（遠くから順に）
            ck = 0.0
            for sx, sy, tb, n in ST['src']:
                d = math.hypot(p.x - sx, p.y - sy)
                if d < 2.6: ck = max(ck, sm((t - tb - d * 0.6) / 1.5) * (1 - d / 2.6))
            ck *= (1 - 0.7 * fk)
            pc = PAL[hash(ob.name) % len(PAL)]
            col = lerp3(GREY_HEAP, tuple(0.55 * x for x in pc), ck); m = ST['mc'] if ck > 0.3 else ST['mg']
        elif k == 'fall':
            H = 4.5; z = H - ((e['v'] * (t - 260.0) + e['ph'] * e['v']) % H)
            p = e['p'] + Vector((0, 0, z)); q = bill_q(p, cam, e['roll']); col = GREY_FALL
            a = sm(z / 0.4) * sm((H - z) / 0.4)
        elif k == 'hand':
            p = e['p']; q = flat_q(e['yaw']) @ Quaternion((1, 0, 0), -0.35); col = GREY_HAND; m = ST['mh']
        elif k == 'slip':
            per = 15.5; tt = (t - e['t0']) % per
            if t < e['t0'] or tt > 3.0: vis = False; p = e['p']; q = Quaternion()
            else:
                p = e['p'] + Vector((0, 0, -e['v'] * tt)); q = bill_q(p, cam, e['roll'] + 0.3 * tt); col = GREY_HAND
                a = sm(tt / 0.15) * sm((p.z - 0.05) / 0.2)
        elif k == 'rise':
            age = t - e['tb']
            if age < 0:
                p = e['p']; q = flat_q(e['yaw']); col = GREY_HEAP
            else:
                h = e['hm'] * (1 - math.exp(-age / e['tau']))
                if fk > 0: h = h - 0.25 * (t - 283.16) * fk       # 褪せて落ちはじめる
                sw = e['amp'] * (0.4 + h) * math.sin(e['om'] * age + e['ph'])
                p = e['p'] + Vector((sw, 0.6 * sw * math.cos(e['ph']), max(0.01, h)))
                qb = bill_q(p, cam, 0.45 * math.sin(e['om'] * 0.8 * age + e['ph'] * 2))
                q = flat_q(e['yaw']).slerp(qb, sm(age / 0.5))
                col = lerp3(e['col'], GREY_HEAP, fk); m = ST['mc'] if fk < 0.6 else ST['mg']
                s = s * (1 + 0.25 * sm(age / 2.0))
                a = 1.0 if age < 2.5 * e['tau'] else max(0.0, 1 - (age - 2.5 * e['tau']) / 3.0)
                a = max(a, 0.0)
        elif k == 'key':
            t0, t1 = 274.41, 275.29; base = e['p']
            if t < t0: p = base; q = flat_q(0.3); col = GREY_HAND
            elif t < t1:
                p = base + Vector((0, 0, -0.95 * (t - t0))); q = bill_q(p, cam, 0.2 * (t - t0)); col = GREY_HAND
            else:
                age = t - t1; z0 = base.z - 0.95 * (t1 - t0)
                h = 3.2 * (1 - math.exp(-age / 3.0)); sw = 0.12 * (0.4 + h) * math.sin(1.4 * age)
                p = Vector((base.x + sw, base.y, z0 + h)); q = bill_q(p, cam, 0.4 * math.sin(1.1 * age))
                col = lerp3(GREY_HAND, e['col'], sm(age / 0.15)); m = ST['mc']; s = s * (1 + 0.6 * sm(age / 1.0))
        elif k == 'drop':
            tl = e['tl']; dt = t - tl
            if dt < -2.2: vis = False; p = e['p']; q = Quaternion()
            elif dt < 0: p = e['p'] + Vector((0, 0, -0.8 * dt)); q = bill_q(p, cam, e['roll']); col = GREY_HAND
            elif dt < 0.35: p = e['p']; q = flat_q(0.2); col = GREY_HAND
            else: p = e['p'] + Vector((0.03, 0, -0.03 - 0.7 * (dt - 0.35))); q = bill_q(p, cam, e['roll'] + dt); col = GREY_HAND
            m = ST['mh']
        elif k == 'big':
            age = t - e['tb']
            if age < 0: vis = False; p = e['base']; q = Quaternion()
            else:
                h = 1.6 * (1 - math.exp(-age / 3.0)); sw = e['rv'] * math.sin(1.1 * age + e['ph']) * (0.3 + h)
                p = e['base'] + e['off'] + Vector((sw, 0, h)); q = bill_q(p, cam, 0.15 * math.sin(0.9 * age + e['ph']))
                col = lerp3(e['col'], GREY_HEAP, fk); m = ST['mc']; a = sm(age / 0.4)
        ob.hide_render = not vis or a <= 0.01
        ob.location = p; ob.rotation_quaternion = q; ob.scale = (s, s, s)
        if col is not None: ob.color = (col[0], col[1], col[2], a)
        ob.material_slots[0].material = m
    bpy.context.view_layer.update()
