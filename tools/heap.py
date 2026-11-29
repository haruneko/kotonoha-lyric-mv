"""言葉の砂山：堆積モデル＋GN 再生（docs/quality_motiongraphics.md §2.3 を本番用にしたもの）。
1) deposit(): 高さマップに言葉を 1 語ずつ落とし、安息角より急なら低い方へ転がし、止まった斜面に沿って寝かせる。
   base=(高さ, 半径) を渡すと、最初から地肌の円錐があり、その表面を言葉が覆った状態から始める（中身は地肌でごまかす）。
2) build(): 点（着地位置・回転・着地時刻・語番号・広がり）に GN で言葉を置く。時刻から落下中の位置を計算するのでベイク不要。
   降る言葉は上空では広く散り、山の頂（砂時計の首）に向かって漏斗のように集まる。twos=True で降る言葉だけ 2 コマ打ち。
3) 字の陰影：上面だけ白（語ごとに明るさを少し変えて遠目に砂の粒立ち）、押し出しの側面は暗い紺、遠くは紺に溶ける。
"""
import bpy, math, random
from mathutils import Matrix, Vector

NAVY = (0.006, 0.007, 0.018, 1)


def word_lib(font, words, size, ext=0.05, res=2, name='heaplib', glow_col=(1.0, 0.86, 0.6, 1), top=(0.90, 0.88, 0.82, 1), air_tint=(0.48, 0.54, 0.74), light=None):
    """XY 平面に寝かせた（+Z 向き）横書きの言葉。size は漢字 1 字の高さ（bl_common.font_k で合わせる）"""
    import bl_common as C
    k = C.font_k(font)
    scn = bpy.context.scene
    lib = bpy.data.collections.new(name); scn.collection.children.link(lib)
    mat = glyph_material(name + '_m', glow_col=glow_col, top=top, air_tint=air_tint, light=light)
    sizes = []
    for w in words:
        cu = bpy.data.curves.new(w, 'FONT'); cu.body = w; cu.font = font; cu.size = size * k
        cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = size * ext; cu.resolution_u = res
        tmp = bpy.data.objects.new('tmp', cu); scn.collection.objects.link(tmp)
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        me.materials.append(mat); bpy.data.objects.remove(tmp)
        xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
        sizes.append((max(xs) - min(xs), max(ys) - min(ys)))
        ob = bpy.data.objects.new('hw_' + w, me); lib.objects.link(ob)
    lib.hide_render = True; lib.hide_viewport = True
    return lib, sizes, mat


def glyph_material(name, top=(0.90, 0.88, 0.82, 1), side=(0.035, 0.04, 0.085, 1), fog=(40.0, 260.0), vary=(0.62, 1.0),
                   glow_col=(1.0, 0.86, 0.6, 1), air_tint=(0.48, 0.54, 0.74), light=None, shade=(0.42, 0.47, 0.68)):
    """寝た言葉用（インスタンス前提）。上面＝法線 Z が大きい面だけ白。語ごとの Random で明るさを散らす。
    インスタンス属性 glow（Attribute: INSTANCER）で暖色に光る。"""
    m = bpy.data.materials.new(name)
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    def n(t, **kw):
        x = N.new(t)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    out = n('ShaderNodeOutputMaterial')
    tc = n('ShaderNodeTexCoord'); sep = n('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], sep.inputs[0])
    face = n('ShaderNodeMapRange'); face.inputs['From Min'].default_value = 0.6; face.inputs['From Max'].default_value = 0.85
    az = n('ShaderNodeMath', operation='ABSOLUTE'); L.new(sep.outputs['Z'], az.inputs[0])   # 裏返った言葉も字面は白
    L.new(az.outputs[0], face.inputs['Value'])
    oi = n('ShaderNodeObjectInfo'); vr = n('ShaderNodeMapRange'); vr.inputs['To Min'].default_value, vr.inputs['To Max'].default_value = vary
    L.new(oi.outputs['Random'], vr.inputs['Value'])
    topc = n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); topc.inputs['Factor'].default_value = 1
    topc.inputs['A'].default_value = top; L.new(vr.outputs['Result'], topc.inputs['B'])
    air = n('ShaderNodeAttribute'); air.attribute_type = 'INSTANCER'; air.attribute_name = 'air'
    if light is not None:   # 山の形の陰影：面の向きと光の向き（寝た言葉の面＝斜面）。2 段寄りのなめらかな明暗、影は青み
        gn = n('ShaderNodeNewGeometry'); dt = n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
        L.new(gn.outputs['Normal'], dt.inputs[0]); dt.inputs[1].default_value = tuple(light)
        lm = n('ShaderNodeMapRange'); lm.inputs['From Min'].default_value = 0.05; lm.inputs['From Max'].default_value = 0.45
        lm.interpolation_type = 'SMOOTHSTEP'; L.new(dt.outputs['Value'], lm.inputs['Value'])
        sh = n('ShaderNodeMix', data_type='RGBA'); sh.inputs['A'].default_value = (*shade, 1); sh.inputs['B'].default_value = (1, 1, 1, 1)
        L.new(lm.outputs['Result'], sh.inputs['Factor'])
        tl = n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); tl.inputs['Factor'].default_value = 1
        L.new(topc.outputs['Result'], tl.inputs['A']); L.new(sh.outputs['Result'], tl.inputs['B']); topc = tl
    # 降っている間は青灰色（読める字のまま、歌詞より一段沈める）
    topa = n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); topa.inputs['B'].default_value = (*air_tint, 1)
    L.new(air.outputs['Fac'], topa.inputs['Factor']); L.new(topc.outputs['Result'], topa.inputs['A']); topc = topa
    mx = n('ShaderNodeMix', data_type='RGBA'); mx.inputs['A'].default_value = side
    L.new(face.outputs['Result'], mx.inputs['Factor']); L.new(topc.outputs['Result'], mx.inputs['B'])
    # glow（歌われた言葉）
    at = n('ShaderNodeAttribute'); at.attribute_type = 'INSTANCER'; at.attribute_name = 'glow'
    gm = n('ShaderNodeMix', data_type='RGBA', blend_type='ADD'); gm.inputs['B'].default_value = glow_col
    L.new(at.outputs['Fac'], gm.inputs['Factor']); L.new(mx.outputs['Result'], gm.inputs['A'])
    # 距離で紺に溶ける
    cam = n('ShaderNodeCameraData'); fr = n('ShaderNodeMapRange')
    fr.inputs['From Min'].default_value, fr.inputs['From Max'].default_value = fog
    L.new(cam.outputs['View Z Depth'], fr.inputs['Value'])
    fm = n('ShaderNodeMix', data_type='RGBA'); fm.inputs['B'].default_value = NAVY
    L.new(fr.outputs['Result'], fm.inputs['Factor']); L.new(gm.outputs['Result'], fm.inputs['A'])
    em = n('ShaderNodeEmission'); L.new(fm.outputs['Result'], em.inputs['Color'])
    L.new(em.outputs[0], out.inputs['Surface'])
    return m


class Heap:
    def __init__(self, ws, grid=260, repose=30.0, th=0.1, seed=5):
        self.C = ws / 3; self.G = grid; self.ws = ws
        self.H = [[0.0] * grid for _ in range(grid)]
        self.drop = math.tan(math.radians(repose)) * self.C
        self.TH = ws * th; self.rng = random.Random(seed); self.pts = []
        self.repose = repose

    def cell(self, x, y): return int(x / self.C + self.G / 2), int(y / self.C + self.G / 2)
    def xy(self, i, j): return (i - self.G / 2 + 0.5) * self.C, (j - self.G / 2 + 0.5) * self.C
    def hget(self, i, j):
        G = self.G; return self.H[min(max(i, 0), G - 1)][min(max(j, 0), G - 1)]
    def hs(self, i, j):
        h = self.hget; return (h(i-1,j-1)+h(i,j-1)+h(i+1,j-1)+h(i-1,j)+h(i,j)+h(i+1,j)+h(i-1,j+1)+h(i,j+1)+h(i+1,j+1)) / 9

    def height(self, x, y):
        return self.hs(*self.cell(x, y))

    def bump(self, x, y, height, sigma):
        """局所的な盛り上がり（手前の言葉を画面に入れるための小山など）"""
        for i in range(self.G):
            for j in range(self.G):
                px, py = self.xy(i, j); d2 = (px - x) ** 2 + (py - y) ** 2
                if d2 < 9 * sigma * sigma: self.H[i][j] += height * math.exp(-d2 / (2 * sigma * sigma))

    def base_cone(self, height, radius, power=1.0, lumps=0, lump_h=0.6, ellipse=1.0, seed=3):
        """地肌：頂の丸い円錐（中身を言葉で埋めない）。power>1 で裾が広がる。lumps 個のこぶ（崩れ・盛り上がり）、ellipse で楕円"""
        rr = random.Random(seed)
        bumps = [(rr.uniform(-0.8, 0.8) * radius, rr.uniform(-0.8, 0.8) * radius, rr.uniform(-1, 1) * lump_h, rr.uniform(0.08, 0.2) * radius) for _ in range(lumps)]
        for i in range(self.G):
            for j in range(self.G):
                x, y = self.xy(i, j); r = math.hypot(x / ellipse, y) / radius
                h = max(0.0, height * (1 - r) ** power) if r < 1 else 0.0
                if h > 0:
                    for bx, by, bh, bs in bumps:
                        d2 = (x - bx) ** 2 + (y - by) ** 2
                        if d2 < 9 * bs * bs: h += bh * math.exp(-d2 / (2 * bs * bs)) * min(1.0, h / 1.5)
                self.H[i][j] = max(0.0, h)
        # 頂を丸める
        for _ in range(2):
            self.H = [[self.hs(i, j) for j in range(self.G)] for i in range(self.G)]

    def drop_word(self, x0, y0, sizes, t_land, wid=None, sxy=(0.0, 0.0), roll=True):
        rng = self.rng
        if wid is None: wid = rng.randrange(len(sizes))
        sw, sh = sizes[wid]
        i, j = self.cell(x0, y0)
        path = 0
        if roll:
            for _ in range(800):
                h = self.hs(i, j); best = None; bd = self.drop
                nb = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]; rng.shuffle(nb)
                for di, dj in nb:
                    d = (h - self.hs(i + di, j + dj)) / (1.414 if di and dj else 1.0)
                    if d > bd: bd, best = d, (di, dj)
                if not best: break
                i, j = i + best[0], j + best[1]; path += 1
        x, y = self.xy(i, j)
        yaw = rng.uniform(0, 2 * math.pi); ca, sa = math.cos(yaw), math.sin(yaw)
        C = self.C; cells = set()
        nu, nv = max(1, int(sw / C)), max(1, int(sh / C))
        for u in range(-nu // 2, nu // 2 + 1):
            for v in range(-nv // 2, nv // 2 + 1):
                ci, cj = self.cell(x + (u * C) * ca - (v * C) * sa, y + (u * C) * sa + (v * C) * ca)
                if 0 <= ci < self.G and 0 <= cj < self.G: cells.add((ci, cj))
        if not cells: return None
        avg = sum(self.H[a][b] for a, b in cells) / len(cells)
        gx = (self.hs(i + 2, j) - self.hs(i - 2, j)) / (4 * C); gy = (self.hs(i, j + 2) - self.hs(i, j - 2)) / (4 * C)
        nrm = Vector((-gx, -gy, 1)).normalized()
        z = avg + self.TH * 0.5
        for a, b in cells: self.H[a][b] += self.TH          # 積もる（足し算。斜面で段々畑にしない）
        q = Vector((0, 0, 1)).rotation_difference(nrm).to_matrix() @ Matrix.Rotation(yaw, 3, 'Z')
        # 少しだけ不揃い（均質に寝すぎない）。まれに大きく傾いて刺さる
        u = rng.random()
        if u < 0.05: tilt = math.pi + rng.gauss(0, 0.2)                      # 裏返し（裏も白く出る）
        elif u < 0.17: tilt = rng.uniform(0.6, 1.3) * rng.choice([1, -1])     # 立って刺さる
        else: tilt = rng.gauss(0, 0.30)
        if abs(math.sin(tilt)) > 0.3: z += rng.uniform(0, self.TH * 1.5)     # 傾いた分、下の語にめり込まない
        eul = (q @ Matrix.Rotation(tilt, 3, 'X') @ Matrix.Rotation(rng.uniform(-0.25, 0.25), 3, 'Y')).to_euler()
        p = (x, y, z, tuple(eul), t_land, wid, sxy)
        self.pts.append(p)
        return p

    def cover(self, sizes, n, radius, t_land=-1000.0):
        """地肌の表面を言葉で覆う（転がさずに置く。面積に比例して一様）"""
        rng = self.rng
        for _ in range(n):
            r = radius * math.sqrt(rng.random()); a = rng.uniform(0, 2 * math.pi)
            self.drop_word(r * math.cos(a), r * math.sin(a), sizes, t_land, roll=False)

    def scatter(self, sizes, n, r0, falloff, t_land=-1000.0):
        """裾の外の床に散らばった言葉（裾から離れるほどまばら）"""
        rng = self.rng
        for _ in range(n):
            r = r0 + rng.expovariate(1.0 / falloff); a = rng.uniform(0, 2 * math.pi)
            x, y = r * math.cos(a), r * math.sin(a)
            if abs(x) < self.G * self.C / 2 - 2 and abs(y) < self.G * self.C / 2 - 2:
                self.drop_word(x, y, sizes, t_land, roll=False)

    def mound_mesh(self, name='mound', sink=0.08, mat=None, step=2):
        """高さマップから地肌のメッシュ（言葉の隙間が影に見える暗い面）"""
        G = self.G; idx = list(range(0, G, step)); n = len(idx)
        verts = []
        for a in idx:
            for b in idx:
                x, y = self.xy(a, b); verts.append((x, y, max(0.0, self.hs(a, b) - sink)))
        faces = [(r * n + c, r * n + c + 1, (r + 1) * n + c + 1, (r + 1) * n + c) for r in range(n - 1) for c in range(n - 1)
                 if max(verts[r * n + c][2], verts[r * n + c + 1][2], verts[(r + 1) * n + c][2], verts[(r + 1) * n + c + 1][2]) > 0.01]
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        if mat: me.materials.append(mat)
        return ob


def build(heap, lib, name='heap', vfall=2.5, t_vis=60.0, spin=(1.1, 0.8, 0.45), sway=0.35, twos=True, fps=24,
          glow=None, t_off=0.0, funnel=(0.0, 20.0, 0.8), flutter=False, ts=None, fade_in=0.6, ride=None, fade_out=None):
    """点メッシュ＋GN。属性：rot, tl（着地時刻）, wid, sxy（上空での散らばりの向き×半径）。
    落下中の位置 = 着地点 + (0,0,残り秒×vfall) + sxy×漏斗(残り秒) + 横揺れ。
    glow=[(wid or -1, t_on, t_off, peak)] で語番号ごとの点灯（-1 は全語）。"""
    pts = heap.pts
    me = bpy.data.meshes.new(name + '_pts'); me.vertices.add(len(pts))
    me.vertices.foreach_set('co', [c for p in pts for c in p[:3]])
    def attr(nm, typ, key, vals):
        a = me.attributes.new(nm, typ, 'POINT'); a.data.foreach_set(key, vals)
    attr('rot', 'FLOAT_VECTOR', 'vector', [c for p in pts for c in p[3]])
    attr('tl', 'FLOAT', 'value', [p[4] for p in pts])
    attr('wid', 'INT', 'value', [p[5] for p in pts])
    attr('sxy', 'FLOAT_VECTOR', 'vector', [c for p in pts for c in (p[6][0], p[6][1], 0.0)])
    if ts is not None: attr('ts', 'FLOAT', 'value', list(ts))   # 現れる時刻（暗がりから溶け出す）
    host = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(host)

    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    Nn, L = ng.nodes, ng.links
    def nd(t, **kw):
        n = Nn.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def A(nm, dt='FLOAT'):
        n = nd('GeometryNodeInputNamedAttribute', data_type=dt); n.inputs['Name'].default_value = nm; return n.outputs[0]
    def M(op, a, b=None, c=None):
        n = nd('ShaderNodeMath', operation=op)
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        return n.outputs[0]
    def VS(v, s):
        n = nd('ShaderNodeVectorMath', operation='SCALE'); L.new(v, n.inputs[0])
        if isinstance(s, (int, float)): n.inputs['Scale'].default_value = s
        else: L.new(s, n.inputs['Scale'])
        return n.outputs[0]
    def VA(a, b):
        n = nd('ShaderNodeVectorMath', operation='ADD'); L.new(a, n.inputs[0]); L.new(b, n.inputs[1]); return n.outputs[0]
    gi = nd('NodeGroupInput'); go = nd('NodeGroupOutput')
    st = nd('GeometryNodeInputSceneTime')
    t = M('ADD', st.outputs['Seconds'], t_off)          # 曲の秒（t_off = クリップ頭の曲の秒 − 1 コマ）
    if twos:   # 降る言葉は 2 コマ打ち：時刻を 2 コマ単位に丸める
        t = M('ADD', M('DIVIDE', M('MULTIPLY', M('FLOOR', M('DIVIDE', st.outputs['Frame'], 2.0)), 2.0), float(fps)), t_off)
    t_song = M('ADD', st.outputs['Seconds'], t_off)
    rem = M('SUBTRACT', A('tl'), t); remc = M('MAXIMUM', rem, 0.0)
    fallz = M('MULTIPLY', remc, vfall)
    idx = nd('GeometryNodeInputIndex').outputs[0]
    # 漏斗：上空（残り秒が大きい）ほど sxy の方向に広がる。sqrt で頂付近で急に絞る＝砂時計の首
    fa, fb, fp = funnel   # 残り秒 fa 以下は首（散らばり 0）、fb 以上で最大
    fun = M('POWER', M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('SUBTRACT', remc, fa), fb - fa), 0.0), 1.0), fp)
    swx = M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', remc, 1.9), M('MULTIPLY', idx, 1.7))), M('MINIMUM', M('MULTIPLY', remc, 0.3), sway))
    swy = M('MULTIPLY', M('COSINE', M('ADD', M('MULTIPLY', remc, 1.3), M('MULTIPLY', idx, 2.3))), M('MINIMUM', M('MULTIPLY', remc, 0.3), sway))
    if flutter:
        # ひらひら：振り子のように左右へ滑り（傾いた側へ流れる）、傾きが揺れ戻る。着地の 1.2 秒前から寝た姿勢へ移る
        kf = M('MINIMUM', M('DIVIDE', remc, 1.2), 1.0)
        ph = M('MULTIPLY', idx, 2.39)
        rock = M('SINE', M('ADD', M('MULTIPLY', remc, 1.6), ph))
        swx = M('MULTIPLY', M('MULTIPLY', rock, 1.1), kf)
        swy = M('MULTIPLY', M('MULTIPLY', M('COSINE', M('ADD', M('MULTIPLY', remc, 0.7), ph)), 0.6), kf)
    off = nd('ShaderNodeCombineXYZ'); L.new(swx, off.inputs['X']); L.new(swy, off.inputs['Y']); L.new(fallz, off.inputs['Z'])
    offv = VA(off.outputs[0], VS(A('sxy', 'FLOAT_VECTOR'), fun))
    if ride is not None:   # カメラ（rig）の高さに乗る：カメラが下を向いて潜っても、言葉は画面の中で降って見える
        robj, rz0 = ride
        oi = nd('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = robj
        sz = nd('ShaderNodeSeparateXYZ'); L.new(oi.outputs['Location'], sz.inputs[0])
        rv = nd('ShaderNodeCombineXYZ'); L.new(M('SUBTRACT', sz.outputs['Z'], rz0), rv.inputs['Z'])
        offv = VA(offv, rv.outputs[0])
    sp = nd('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(offv, sp.inputs['Offset'])
    dl = nd('GeometryNodeDeleteGeometry', domain='POINT'); L.new(sp.outputs[0], dl.inputs['Geometry'])
    far = nd('FunctionNodeCompare', data_type='FLOAT', operation='GREATER_THAN'); L.new(rem, far.inputs[0]); far.inputs[1].default_value = t_vis
    if ts is not None:   # 現れる前は消す（高さの上限ではなく、点ごとの時刻で）
        early = nd('FunctionNodeCompare', data_type='FLOAT', operation='LESS_THAN'); L.new(t, early.inputs[0]); L.new(A('ts'), early.inputs[1])
        orn = nd('FunctionNodeBooleanMath', operation='OR'); L.new(far.outputs[0], orn.inputs[0]); L.new(early.outputs[0], orn.inputs[1])
        L.new(orn.outputs[0], dl.inputs['Selection'])
    else:
        L.new(far.outputs[0], dl.inputs['Selection'])
    if flutter:
        # 空中の姿勢：カメラ（-Y）に字面を向けて立ち、揺れに合わせて傾く（+X 回転 90° が正面）。着地前に寝た姿勢へ補間
        ax = nd('ShaderNodeCombineXYZ')
        L.new(M('ADD', 1.5708, M('MULTIPLY', M('COSINE', M('ADD', M('MULTIPLY', remc, 1.6), ph)), 0.42)), ax.inputs['X'])
        L.new(M('MULTIPLY', rock, 0.38), ax.inputs['Y'])
        L.new(M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', remc, 0.45), M('MULTIPLY', ph, 0.7))), 0.55), ax.inputs['Z'])
        mixr = nd('ShaderNodeMix', data_type='VECTOR'); L.new(kf, mixr.inputs['Factor'])
        L.new(A('rot', 'FLOAT_VECTOR'), mixr.inputs['A']); L.new(ax.outputs[0], mixr.inputs['B'])
        rsum = mixr.outputs['Result']
    else:
        spv = nd('ShaderNodeVectorMath', operation='SCALE'); spv.inputs[0].default_value = spin; L.new(remc, spv.inputs['Scale'])
        rsum = VA(A('rot', 'FLOAT_VECTOR'), spv.outputs[0])
    eul = nd('FunctionNodeEulerToRotation'); L.new(rsum, eul.inputs[0])
    ci = nd('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = lib
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    iop = nd('GeometryNodeInstanceOnPoints'); L.new(dl.outputs[0], iop.inputs['Points']); L.new(ci.outputs[0], iop.inputs['Instance'])
    iop.inputs['Pick Instance'].default_value = True; L.new(A('wid', 'INT'), iop.inputs['Instance Index']); L.new(eul.outputs[0], iop.inputs['Rotation'])
    sc = None
    if ts is not None:
        sc = M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('SUBTRACT', t, A('ts')), fade_in), 0.0), 1.0)
    if fade_out is not None:
        fo = M('SUBTRACT', 1.0, M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('SUBTRACT', t, fade_out[0]), fade_out[1] - fade_out[0]), 0.0), 1.0))
        sc = fo if sc is None else M('MULTIPLY', sc, fo)
    if sc is not None: L.new(sc, iop.inputs['Scale'])
    last = iop.outputs[0]
    # air：降っている間 1、着地の 0.3 秒前から 0 へ（花びらは灰色、積もると白）
    sa = nd('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='INSTANCE'); sa.inputs['Name'].default_value = 'air'
    L.new(last, sa.inputs['Geometry']); L.new(M('MINIMUM', M('MULTIPLY', remc, 3.3), 1.0), sa.inputs['Value']); last = sa.outputs[0]
    if glow:
        tot = None
        for wid, t_on, t_end, peak in glow:
            # 2 コマで立ち上がり、t_end から 0.6 秒で褪せる台形
            up = M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('SUBTRACT', t_song, t_on), 0.09), 0.0), 1.0)
            dn = M('MINIMUM', M('MAXIMUM', M('DIVIDE', M("SUBTRACT", t_song, t_end), 0.6), 0.0), 1.0)
            env = M('MULTIPLY', M('MULTIPLY', up, M('SUBTRACT', 1.0, dn)), peak)
            if wid >= 0:
                eq = nd('FunctionNodeCompare', data_type='INT', operation='EQUAL'); L.new(A("wid", "INT"), eq.inputs[0]); eq.inputs[1].default_value = wid
                env = M('MULTIPLY', env, eq.outputs[0])
            tot = env if tot is None else M('MAXIMUM', tot, env)
        sg = nd('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='INSTANCE'); sg.inputs['Name'].default_value = 'glow'
        L.new(last, sg.inputs['Geometry']); L.new(tot, sg.inputs['Value']); last = sg.outputs[0]
    L.new(last, go.inputs[0])
    host.modifiers.new(name, 'NODES').node_group = ng
    return host


def navy_floor(z=0.0, center=(0, 0), r0=60.0, r1=160.0, base=(0.0022, 0.0026, 0.0068, 1), size=1200):
    """影を受ける紺の床。中心から r0〜r1 で背景の紺（発光）に溶け、水平線を出さない"""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(center[0], center[1], z))
    fl = bpy.context.object
    m = bpy.data.materials.new('navyfloor'); nt = m.node_tree; N = nt.nodes; L = nt.links
    pb = N['Principled BSDF']; pb.inputs['Base Color'].default_value = base; pb.inputs['Roughness'].default_value = 1.0; pb.inputs['Specular IOR Level'].default_value = 0.0
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = NAVY
    geo = N.new('ShaderNodeNewGeometry'); sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (center[0], center[1], z)
    mul = N.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = (1, 1, 0)
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = r0; mr.inputs['From Max'].default_value = r1
    mx = N.new('ShaderNodeMixShader')
    L.new(geo.outputs['Position'], sub.inputs[0]); L.new(sub.outputs[0], mul.inputs[0]); L.new(mul.outputs[0], ln.inputs[0])
    L.new(ln.outputs['Value'], mr.inputs['Value']); L.new(mr.outputs[0], mx.inputs[0])
    L.new(pb.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    fl.data.materials.append(m)
    return fl


def mound_material(name, base=(0.30, 0.31, 0.40), light=(0, 0, 1), shade=(0.30, 0.34, 0.55)):
    """言葉の隙間に見える地肌：字と同じ光の向きで陰る（平らな灰色の斑にしない）"""
    m = bpy.data.materials.new(name); nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); gn = N.new('ShaderNodeNewGeometry')
    dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(gn.outputs['Normal'], dt.inputs[0]); dt.inputs[1].default_value = tuple(light)
    lm = N.new('ShaderNodeMapRange'); lm.interpolation_type = 'SMOOTHSTEP'
    lm.inputs['From Min'].default_value = 0.05; lm.inputs['From Max'].default_value = 0.45; L.new(dt.outputs['Value'], lm.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (*[a * b for a, b in zip(base, shade)], 1); mx.inputs['B'].default_value = (*base, 1)
    L.new(lm.outputs['Result'], mx.inputs['Factor'])
    cam = N.new('ShaderNodeCameraData'); fr = N.new('ShaderNodeMapRange'); fr.inputs['From Min'].default_value = 40.0; fr.inputs['From Max'].default_value = 260.0
    L.new(cam.outputs['View Z Depth'], fr.inputs['Value'])
    fm = N.new('ShaderNodeMix'); fm.data_type = 'RGBA'; fm.inputs['B'].default_value = NAVY
    L.new(fr.outputs['Result'], fm.inputs['Factor']); L.new(mx.outputs['Result'], fm.inputs['A'])
    em = N.new('ShaderNodeEmission'); L.new(fm.outputs['Result'], em.inputs['Color']); L.new(em.outputs[0], out.inputs['Surface'])
    return m


def chunks(words):
    """花びら役の言葉：長い言葉は「の」の後ろか半分で切って、2〜3 字くらいの塊に"""
    out = []
    for w in words:
        if len(w) <= 3: out.append(w); continue
        k = w.find('の')
        if 0 < k < len(w) - 1: parts = [w[:k + 1], w[k + 1:]]
        else: parts = [w[:len(w) // 2], w[len(w) // 2:]]
        out += [p for p in parts if p]
    seen = set(); res = []
    for c in out:
        if c not in seen: seen.add(c); res.append(c)
    return res


def glyph_chunks(words, seed=11, p=(0.55, 0.35, 0.10)):
    """積もる言葉：フレーズを 1〜3 字の塊にばらす（字そのものは砕かない）"""
    rng = random.Random(seed); out = []; seen = set()
    for w in words:
        i = 0
        while i < len(w):
            r = rng.random(); n = 1 if r < p[0] else (2 if r < p[0] + p[1] else 3)
            c = w[i:i + n]; i += n
            if c.strip() and c not in seen: seen.add(c); out.append(c)
    return out


def build_fall(pts, lib, name, t_off=0.0, clock=None, cam=None, funnel=None, env_d=6.0, kf_d=2.5, z_cut=None, freeze_t=None):
    """1 字ずつ落とす（言葉ごとにゆるい塊）。pts = [dict]：
      land(x,y,z) 着地点, rot 着地姿勢(euler), s0, spd, ts 現れる時刻, gof 塊の中での位置(vec), sepv 離れる速度(vec),
      sxy 漏斗の向き(vec), ph 位相, fq 揺れの速さ, turn(0/1) ゆっくり回る字, scl 大きさ, amp 横揺れ, wid 字番号
    高さ d = max(s0 − spd·S, 0)。S は clock（Empty の location.z＝カメラに乗る落下時計）か、なければ曲の秒。
    cam があればカメラへ字面を向ける（なければ −Y 正面固定）。funnel=(r0, r1)：漏斗の半径 R(d) = r0 + r1·clamp(d/40)^0.8。
    freeze_t（曲の秒）：その時刻で時間を止める（落下も揺れも空中で止まる。clock なしのとき）。"""
    me = bpy.data.meshes.new(name + '_pts'); me.vertices.add(len(pts))
    me.vertices.foreach_set('co', [c for p in pts for c in p['land']])
    def attr(nm, typ, key, vals):
        a = me.attributes.new(nm, typ, 'POINT'); a.data.foreach_set(key, vals)
    for nm in ('s0', 'spd', 'ts', 'ph', 'fq', 'turn', 'scl', 'amp'):
        attr(nm, 'FLOAT', 'value', [float(p[nm]) for p in pts])
    for nm in ('rot', 'gof', 'sepv', 'sxy'):
        attr(nm, 'FLOAT_VECTOR', 'vector', [float(c) for p in pts for c in p[nm]])
    attr('wid', 'INT', 'value', [int(p['wid']) for p in pts])
    host = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(host)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    Nn, L = ng.nodes, ng.links
    def nd(t, **kw):
        n = Nn.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def A(nm, dt='FLOAT'):
        n = nd('GeometryNodeInputNamedAttribute', data_type=dt); n.inputs['Name'].default_value = nm; return n.outputs[0]
    def M(op, a, b=None, c=None):
        n = nd('ShaderNodeMath', operation=op)
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        return n.outputs[0]
    def V(op, a, b=None, scale=None):
        n = nd('ShaderNodeVectorMath', operation=op)
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (tuple, list)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)): n.inputs['Scale'].default_value = scale
            else: L.new(scale, n.inputs['Scale'])
        return n.outputs[0]
    def XYZ(x, y, z):
        n = nd('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def smooth(v, lo, hi):
        n = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L.new(v, n.inputs['Value'])
        n.inputs['From Min'].default_value = lo; n.inputs['From Max'].default_value = hi; return n.outputs['Result']
    gi = nd('NodeGroupInput'); go = nd('NodeGroupOutput')
    st = nd('GeometryNodeInputSceneTime'); t = M('ADD', st.outputs['Seconds'], t_off)
    if freeze_t is not None: t = M('MINIMUM', t, freeze_t)
    if clock is not None:
        oi = nd('GeometryNodeObjectInfo', transform_space='RELATIVE'); oi.inputs['Object'].default_value = clock
        S = nd('ShaderNodeSeparateXYZ'); L.new(oi.outputs['Location'], S.inputs[0]); Sv = S.outputs['Z']
    else:
        Sv = t
    d = M('MAXIMUM', M('SUBTRACT', A('s0'), M('MULTIPLY', A('spd'), Sv)), 0.0)
    tau = M('MAXIMUM', M('SUBTRACT', t, A('ts')), 0.0)
    env = smooth(d, 0.0, env_d)
    # 塊：はじめは言葉の並び、だんだん間隔が開いて字がばらける
    grp = V('ADD', V('SCALE', A('gof', 'FLOAT_VECTOR'), scale=M('MINIMUM', M('ADD', 1.0, M('MULTIPLY', tau, 0.10)), 2.6)),
            V('SCALE', A('sepv', 'FLOAT_VECTOR'), scale=M('MINIMUM', tau, 12.0)))
    w1 = M('ADD', M('MULTIPLY', M('MULTIPLY', tau, A('fq')), 1.5), A('ph'))
    w2 = M('ADD', M('MULTIPLY', M('MULTIPLY', tau, A('fq')), 0.8), M('MULTIPLY', A('ph'), 1.3))
    sway = XYZ(M('MULTIPLY', M('SINE', w1), A('amp')), M('MULTIPLY', M('SINE', w2), 0.3), 0.0)
    lat = V('ADD', grp, sway)
    if funnel:
        r0, r1 = funnel
        R = M('ADD', r0, M('MULTIPLY', r1, M('POWER', M('MINIMUM', M('DIVIDE', d, 40.0), 1.0), 0.8)))
        lat = V('ADD', lat, V('SCALE', A('sxy', 'FLOAT_VECTOR'), scale=R))
    off = V('ADD', XYZ(0.0, 0.0, d), V('SCALE', lat, scale=env))
    sp = nd('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(off, sp.inputs['Offset'])
    dl = nd('GeometryNodeDeleteGeometry', domain='POINT'); L.new(sp.outputs[0], dl.inputs['Geometry'])
    early = nd('FunctionNodeCompare', data_type='FLOAT', operation='LESS_THAN'); L.new(t, early.inputs[0]); L.new(A('ts'), early.inputs[1])
    sel = early.outputs[0]
    if z_cut is not None:
        pz = nd('ShaderNodeSeparateXYZ'); L.new(nd('GeometryNodeInputPosition').outputs[0], pz.inputs[0])
        low = nd('FunctionNodeCompare', data_type='FLOAT', operation='LESS_THAN'); L.new(pz.outputs['Z'], low.inputs[0]); low.inputs[1].default_value = z_cut
        orn = nd('FunctionNodeBooleanMath', operation='OR'); L.new(sel, orn.inputs[0]); L.new(low.outputs[0], orn.inputs[1]); sel = orn.outputs[0]
    L.new(sel, dl.inputs['Selection'])
    # 空中の姿勢：字面をカメラへ（または −Y 正面）、うなずき・左右の振り・振り子の傾き（横揺れと同じ位相）。turn の字はゆっくり回る
    if cam is not None:
        oc = nd('GeometryNodeObjectInfo', transform_space='RELATIVE'); oc.inputs['Object'].default_value = cam   # 親（rig）込みのワールド位置
        toc = V('SUBTRACT', oc.outputs['Location'], nd('GeometryNodeInputPosition').outputs[0])
        al = nd('FunctionNodeAlignRotationToVector', axis='Z'); L.new(toc, al.inputs['Vector'])
        al2 = nd('FunctionNodeAlignRotationToVector', axis='Y', pivot_axis='Z'); L.new(al.outputs[0], al2.inputs['Rotation']); al2.inputs['Vector'].default_value = (0, 0, 1)
        base = al2.outputs[0]
    else:
        e0 = nd('FunctionNodeEulerToRotation'); e0.inputs[0].default_value = (1.5708, 0, 0); base = e0.outputs[0]
    yaw_w = M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', M('MULTIPLY', tau, A('fq')), 0.8), M('MULTIPLY', A('ph'), 0.7))), 0.45)
    yaw_t = M('MULTIPLY', tau, M('ADD', 0.9, M('MULTIPLY', M('FRACT', M('MULTIPLY', A('ph'), 7.13)), 0.5)))
    sw = nd('GeometryNodeSwitch', input_type='FLOAT'); L.new(M('GREATER_THAN', A('turn'), 0.5), sw.inputs['Switch'])
    L.new(yaw_w, sw.inputs['False']); L.new(yaw_t, sw.inputs['True'])
    wob = XYZ(M('MULTIPLY', M('SINE', M('ADD', w1, 1.57)), 0.30), sw.outputs[0], M('MULTIPLY', M('SINE', w1), 0.35))
    we = nd('FunctionNodeEulerToRotation'); L.new(wob, we.inputs[0])
    rr = nd('FunctionNodeRotateRotation', rotation_space='LOCAL'); L.new(base, rr.inputs['Rotation']); L.new(we.outputs[0], rr.inputs['Rotate By'])
    air_e = nd('FunctionNodeRotationToEuler'); L.new(rr.outputs[0], air_e.inputs[0])
    kf = smooth(d, 0.0, kf_d)
    mixr = nd('ShaderNodeMix', data_type='VECTOR'); L.new(kf, mixr.inputs['Factor'])
    L.new(A('rot', 'FLOAT_VECTOR'), mixr.inputs['A']); L.new(air_e.outputs[0], mixr.inputs['B'])
    fe = nd('FunctionNodeEulerToRotation'); L.new(mixr.outputs['Result'], fe.inputs[0])
    ci = nd('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = lib
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    iop = nd('GeometryNodeInstanceOnPoints'); L.new(dl.outputs[0], iop.inputs['Points']); L.new(ci.outputs[0], iop.inputs['Instance'])
    iop.inputs['Pick Instance'].default_value = True; L.new(A('wid', 'INT'), iop.inputs['Instance Index'])
    L.new(fe.outputs[0], iop.inputs['Rotation']); L.new(A('scl'), iop.inputs['Scale'])
    sa = nd('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='INSTANCE'); sa.inputs['Name'].default_value = 'air'
    L.new(iop.outputs[0], sa.inputs['Geometry']); L.new(M('MINIMUM', d, 1.0), sa.inputs['Value'])
    L.new(sa.outputs[0], go.inputs[0])
    host.modifiers.new(name, 'NODES').node_group = ng
    return host


def char_groups(words, rng, n_groups, max_len=5):
    """言葉を選んで（長いものは「の」の後ろか半分で切る）字のリストにする"""
    out = []
    for _ in range(n_groups):
        w = rng.choice(words)
        if len(w) > max_len:
            k = w.find('の'); w = w[:k + 1] if 0 < k < len(w) - 1 and rng.random() < 0.5 else (w[k + 1:] if 0 < k < len(w) - 1 else w[:len(w) // 2])
        out.append(w)
    return out


def char_params(w, rng, e_dir, adv=0.70):
    """字 k ごとの塊の中の位置・離れる速度・揺れ"""
    n = len(w); c = (n - 1) / 2; ph_g = rng.uniform(0, 6.28); res = []
    for k, ch in enumerate(w):
        gof = tuple(e_dir[i] * (k - c) * adv + rng.gauss(0, 0.06) for i in range(3))
        sepv = (rng.gauss(0, 0.10) + (k - c) * 0.04, rng.gauss(0, 0.06), rng.gauss(0, 0.04))
        res.append(dict(ch=ch, gof=gof, sepv=sepv, ph=ph_g + 0.55 * k + rng.gauss(0, 0.3),
                        fq=min(1.3, max(0.75, 1 + rng.gauss(0, 0.12))), turn=1.0 if rng.random() < 0.12 else 0.0,
                        scl=rng.uniform(0.92, 1.08), amp=rng.uniform(0.45, 0.8), dts=rng.gauss(0, 0.05), dh=gof[2] + rng.gauss(0, 0.08)))
    return res


def load_frags(root):
    """作者の前の曲の歌詞の断片（assets/past_lyric_phrases.txt、1 行 1 断片）。かな・漢字だけの行（記号・英字を含む行は外す）"""
    import os, re
    ok = re.compile(r'^[ぁ-ヿ一-鿿々ー]+$')
    p = os.path.join(root, 'assets', 'past_lyric_phrases.txt')
    return [x.strip() for x in open(p, encoding='utf-8') if x.strip() and not x.lstrip().startswith('#') and ok.match(x.strip())]


def frag_piece(rng, frags, lo=2, hi=4):
    """前の曲の歌詞の一続きの短いかけら（lo〜hi 字、読む順のまま）。11-15 作者「読めることよりは砂の動きが優先」：
    砂粒の大きさ・量・動きはそのまま、近くに落ちる粒がたまたま前の曲の歌詞のかけらになっている、という作り"""
    p = rng.choice(frags); n = rng.randint(lo, min(hi, len(p))); i = rng.randint(0, len(p) - n)
    return p[i:i + n]


def frag_same(rng, frags, n):
    """v8（11-16 直し 10）：元の 1 語（char_groups）と同じ字数の、前の曲の歌詞の一続きのかけら。
    元の乱数の並び（位置・時刻・揺れ・量）はそのままにして字だけを差し替えるので、砂の流れ・量感・絞りは作者 OK の A1 と同じになる"""
    c = [p for p in frags if len(p) >= n] or frags
    p = rng.choice(c); n = min(n, len(p)); i = rng.randint(0, len(p) - n)
    return p[i:i + n]
