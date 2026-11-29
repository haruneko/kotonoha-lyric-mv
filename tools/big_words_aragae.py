"""[aragae 11-24] tools/big_words_lyr7.py の複製（元は変えない）。作者 §14「抗えが二文字で間抜け…「あらがえ！」に変えるかなあ」の比べる静止画用：
  置き場の表に 'あ' があれば、2S-1 の頭（抗／え！）を あ・ら・が・え・！ の 5 字に割り、字ごとの着地を歌う音（あ 198.53・ら 198.82・が 199.12・え 199.41）に合わせる。
  入る向きは顔と反対の左から（ENTRY_SIDE 抗＝−1）。ほかは lyr7 のまま。
[lyr7 11-24] tools/big_words.py の複製（元は変えない）。違いは ENTRY_SIDE・ENTRY_K だけ：抗え！の「！」の入りを半分の大きさに（点が頬の前を通らない）。らららら！の「足」は画の左（顔の側）から入って 2 コマ目を覆っていた（205.43〜205.47）→ 行の字はみな顔と反対の右から入る。乱数の並びは同じ（着地は変わらない）。
サビの「歌えよ！」「語れよ！」だけを大きく出して、歌い終えたら鮮やかに消す（scenes/rest_lyrics.py の cfg 'big_words' で有効）。
作者（11-14）：「「歌えよ！」「語れよ！」は他の文字と違って大きく出してほしいかな、こいつ積もらせるのやめよう、鮮やかに消させてください。」
- 行の 1 段目（最初の 3 単位）を place_line が作った普通の字から差し替える（零れた色の写し＝spill も出さない）。2 段目は今のまま。
- 字は 1 字ずつ（「よ！」も「よ」「！」に分ける）。歌われた音の頭で、大きく熱い色で打ち込まれて止まり、琥珀のまま待つ。
- 1 段目の最後の音が終わった直後に消える。消え方（mode）：
    burst  一瞬白く強く光り、字形から細かな光の粒に弾けて散る（約 0.5 秒）
    bloom  色が抜けて白くなり、字形のまま上・外へふくらんで一気に溶ける（約 0.45 秒）
    brush  筆の払いのように光の線が横に走り、字が上下に断ち切られて外側へ流れて切れる（約 0.55 秒）
- 乱数は自前（rest_lyrics の rng を食わない＝後の行の字の揺らぎは今と同じ）。消えるときの部品はすべて GHOST（ぼかしの層）。"""
import bpy, bmesh, math, os, random
from mathutils import Matrix, Euler, Vector
import bl_common as C, toon as T, motion as M, lyrics as LY

BIGK = 2.0                                   # 普通の字の何倍か（cfg 'big_k' で変えられる）
HOT = (1.0, 0.86, 0.62, 1); PALE = (1.0, 0.96, 0.90, 1)


def _gcol():
    col = bpy.data.collections.get('GHOST')
    if col is None:
        col = bpy.data.collections.new('GHOST'); bpy.context.scene.collection.children.link(col)
    return col


def _vis(ob, f_on, f_off):
    """f_on〜f_off（含む）だけ描く"""
    for fr, hid in ((1, True), (f_on, False), (f_off + 1, True)):
        ob.hide_render = hid; ob.keyframe_insert('hide_render', frame=max(1, fr))


def _ease(ob, interp, easing, paths=None):
    for fc in C.fcurves(ob):
        if paths and fc.data_path not in paths: continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp; kp.easing = easing


def _mat_keys(m, keys, interp='LINEAR', easing='AUTO'):
    """keys=[(frame, rgba, emit, reveal)]"""
    N = m.node_tree.nodes
    for fr, col, em, rv in keys:
        if col is not None:
            N['col'].outputs[0].default_value = col; N['col'].outputs[0].keyframe_insert('default_value', frame=fr)
        if em is not None:
            N['emit'].outputs[0].default_value = em; N['emit'].outputs[0].keyframe_insert('default_value', frame=fr)
        if rv is not None:
            N['reveal'].outputs[0].default_value = rv; N['reveal'].outputs[0].keyframe_insert('default_value', frame=fr)
    ad = m.node_tree.animation_data
    if ad and ad.action:
        for fc in C.fcurves(m.node_tree):
            for kp in fc.keyframe_points: kp.interpolation = interp; kp.easing = easing


def _copy(src, name, col, emit, half=None):
    """字と同じ形の、輪郭線なしの写し（GHOST）。half='top'/'bot' なら字の中心の高さで上下に断った片方"""
    me = src.data.copy(); me.materials.clear()
    if half:
        bm = bmesh.new(); bm.from_mesh(me)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        # 字のローカル座標：x＝横、y＝縦（立てた字の上）
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(0, 1, 0),
                               clear_inner=(half == 'top'), clear_outer=(half == 'bot'))
        bm.to_mesh(me); bm.free()
    g = bpy.data.objects.new(name, me); _gcol().objects.link(g)
    m = T.text_material('m_' + name, col, emit); me.materials.append(m)
    g.rotation_euler = src.rotation_euler; g.location = src.location
    return g, m


_SPARK = {}
def _spark_mesh(kind):
    if kind in _SPARK: return _SPARK[kind]
    me = bpy.data.meshes.new('spark_' + kind); bm = bmesh.new()
    vs = [bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)) for a, r in ((0.0, 1.0), (1.57, 0.55), (3.14, 1.0), (4.71, 0.55))]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('spark_m_' + kind); nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = {'amber': (1.0, 0.66, 0.32, 1), 'white': (1.0, 0.94, 0.82, 1)}[kind]
    e.inputs['Strength'].default_value = {'amber': 2.6, 'white': 3.2}[kind]
    nt.links.new(e.outputs[0], o.inputs['Surface']); me.materials.append(m)
    _SPARK[kind] = me
    return me


def _surface_points(ob, n, rng, scale=1.0):
    """字の面の上の点（ワールド）を面積に比例して n 個"""
    me = ob.data; me.calc_loop_triangles()
    mw = Matrix.LocRotScale(Vector(ob.location), Euler(ob.rotation_euler), (scale,) * 3)
    tris = [[mw @ me.vertices[i].co for i in t.vertices] for t in me.loop_triangles]
    areas = [((b - a).cross(c - a)).length / 2 for a, b, c in tris]
    tot = sum(areas) or 1.0
    pts = []
    for _ in range(n):
        x = rng.uniform(0, tot)
        for (a, b, c), ar in zip(tris, areas):
            x -= ar
            if x <= 0: break
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        pts.append(a + (b - a) * u + (c - a) * v)
    return pts


def apply(placed, mode, font, clk, size, hw, hh, big_k=None):
    """placed＝LY.place_line の戻り値（[(ob, m, u, home)]）。最初の 3 単位を大きな字に差し替える"""
    if mode.startswith('slam'):
        return apply_slam(placed, mode, clk, hw, hh, big_k)
    rng = random.Random(911 + int(placed[0][3][0] * 1000) % 97)
    F = clk.f
    big, rest = placed[:3], placed[3:]
    # 普通の字（とその spill の写し）を消す
    gcol = bpy.data.collections.get('GHOST')
    for ob, m, u, home in big:
        if gcol is not None:
            for g in list(gcol.objects):
                if g.name == 'g_' + m.name: bpy.data.objects.remove(g)
        bpy.data.objects.remove(ob)
    # 大きな字の組（2 段目の真上に、窓の外側へ寄せて揃える）
    xs = [h[0] for _, _, _, h in rest]; zs = [h[2] for _, _, _, h in rest]
    side = -1 if sum(xs) / len(xs) < 0 else 1
    r1_l, r1_r, r1_z = min(xs) - size * 0.5, max(xs) + size * 0.5, sum(zs) / len(zs)
    BS = size * (big_k or BIGK); kana = BS / LY.KANJI_K
    glyphs = []                                            # (字, 単位)
    for ob, m, u, home in big:
        for ch in u['text']: glyphs.append((ch, u))
    adv = [BS * 1.06 if LY.is_kanji(ch) else (kana * 0.6 if ch in '！!' else kana * 1.08) for ch, _ in glyphs]
    width = sum(adv)
    x0 = max(r1_l, -hw + 0.3) if side < 0 else min(r1_r, hw - 0.3) - width
    zc = min(r1_z + size * 0.55 + 0.26 + BS * 0.5, hh - 0.18 - BS * 0.5)
    t_end = max(u['end'] for _, _, u, _ in big)
    fv0 = F(t_end) + 1                                     # 消えはじめ
    objs = []
    x = x0
    for i, ((ch, u), a) in enumerate(zip(glyphs, adv)):
        sz = BS if LY.is_kanji(ch) else kana
        if ch in '！!': sz = kana * 1.05
        home = (x + a / 2, -0.4 + rng.uniform(-0.1, 0.1), zc + rng.uniform(-0.05, 0.05) * BS - (BS - sz) * 0.12)
        x += a
        ob = C.text_mesh(ch, font, size=sz, loc=home, extrude=sz * 0.08, bevel=0)
        rot = (math.radians(90), rng.uniform(-0.07, 0.07), 0.0)
        ob.rotation_euler = rot
        # 原点を字の真ん中へ（広がる・断つ・弾けるの中心）
        vs = [v.co for v in ob.data.vertices]
        cc = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, 0))
        ob.data.transform(Matrix.Translation(-cc))
        ob.location = Vector(home) + Euler(rot).to_matrix() @ cc; home = tuple(ob.location)
        m = T.text_material(f'big_{mode}_{u["start"]:.2f}_{i}', HOT, 0.0); ob.data.materials.append(m)
        T.glyph_hull(ob, 0.018)
        # 打ち込み：音の頭の 1 コマ前から、大きく熱い色で現れて 4 コマで止まる（「！」は 2 コマ遅れ）
        f_on = F(u['start']) - 1 + (2 if ch in '！!' else 0)
        ob.scale = (1.4,) * 3; ob.keyframe_insert('scale', frame=f_on)
        ob.scale = (1.0,) * 3; ob.keyframe_insert('scale', frame=f_on + 4)
        M.key_ease(ob, f_on, 'EXPO', 'EASE_OUT', paths=('scale',))
        _mat_keys(m, [(f_on, HOT, 3.0, 1.0), (f_on + 6, LY.LIT, 1.25, 1.0), (fv0, LY.LIT, 1.2, 1.0)])
        objs.append(dict(ob=ob, m=m, home=home, rot=rot, sz=sz, f_on=f_on, i=i, side=side))
    n = len(objs)
    if mode == 'burst': _burst(objs, fv0, rng)
    elif mode == 'bloom': _bloom(objs, fv0, rng)
    elif mode == 'brush': _brush(objs, fv0, rng, side, x0, width, zc, BS)
    else: raise ValueError('big_words: ' + mode)


def _burst(objs, fv0, rng):
    """一瞬白く強く光り、字形から細かな光の粒に弾けて散る"""
    for o in objs:
        ob, m, home, sz = o['ob'], o['m'], o['home'], o['sz']
        fv = fv0 + o['i'] // 2
        _mat_keys(m, [(fv, LY.LIT, 1.2, None), (fv + 2, PALE, 4.5, None)])
        ob.scale = (1.0,) * 3; ob.keyframe_insert('scale', frame=fv); ob.scale = (1.1,) * 3   # 先に 1.0 を入れ直す（後の字を作ると現在コマの値に戻るため）; ob.keyframe_insert('scale', frame=fv + 2); ob.scale = (1.0,) * 3
        _vis(ob, o['f_on'], fv + 2)
        # 字形の閃き（白い写しが少し膨らんで 3 コマで消える）
        g, gm = _copy(ob, f'bflash_{ob.name}', PALE, 3.5)
        g.scale = (1.1,) * 3; g.keyframe_insert('scale', frame=fv + 2); g.scale = (1.35,) * 3; g.keyframe_insert('scale', frame=fv + 6)
        _ease(g, 'EXPO', 'EASE_OUT')
        _mat_keys(gm, [(fv + 2, PALE, 3.5, 1.0), (fv + 6, HOT, 1.5, 0.0)])
        _vis(g, fv + 2, fv + 6)
        # 光の粒：字の面から、外へ速く飛んで止まりながら小さく消える
        c = Vector(home)
        npt = int(140 * (sz / 1.24) ** 2) + 20
        for p in _surface_points(ob, npt, rng, 1.1):
            sp = bpy.data.objects.new('sp', _spark_mesh('white' if rng.random() < 0.35 else 'amber')); _gcol().objects.link(sp)
            d = (p - c); d.y = 0
            d = (d.normalized() if d.length > 1e-4 else Vector((1, 0, 0))) * rng.uniform(0.5, 1.0) + Vector((rng.gauss(0, 0.35), 0, rng.gauss(0, 0.35)))
            dist = rng.uniform(0.35, 1.5) * sz
            f1 = fv + 2 + rng.randint(0, 1); life = rng.randint(5, 10)
            s0 = rng.uniform(0.03, 0.075) * (sz / 1.24) ** 0.5
            sp.rotation_euler = (0, rng.uniform(0, 6.28), 0)
            q = p + d * dist + Vector((0, rng.uniform(-0.6, 0.3), rng.uniform(-0.05, 0.25)))
            for fr, loc, s in ((f1, p, s0), (f1 + life, q, 0.0)):
                sp.location = loc; sp.scale = (s,) * 3
                sp.keyframe_insert('location', frame=fr); sp.keyframe_insert('scale', frame=fr)
            for fc in C.fcurves(sp):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'EXPO' if fc.data_path == 'location' else 'SINE'
                    kp.easing = 'EASE_OUT' if fc.data_path == 'location' else 'EASE_IN'
            _vis(sp, f1, f1 + life)


def _bloom(objs, fv0, rng):
    """色が抜けて白くなり、字形のまま外へ広がる輪を残して一気に溶ける"""
    for o in objs:
        ob, m, home, sz = o['ob'], o['m'], o['home'], o['sz']
        fv = fv0 + o['i'] // 2
        _mat_keys(m, [(fv, LY.LIT, 1.2, None), (fv + 2, PALE, 2.6, None)])
        _vis(ob, o['f_on'], fv + 1)
        # 芯：白い字形がわずかに膨らみ浮きながら、ある所で一気に溶ける
        g, gm = _copy(ob, f'bcore_{ob.name}', PALE, 1.8)
        g.keyframe_insert('location', frame=fv + 2); g.keyframe_insert('scale', frame=fv + 2)
        g.location = (home[0] + o['side'] * 0.06 * sz, home[1] - 0.25, home[2] + 0.15 * sz); g.scale = (1.25,) * 3   # 2 段目にかぶらないよう上・外へ
        g.keyframe_insert('location', frame=fv + 9); g.keyframe_insert('scale', frame=fv + 9)
        _ease(g, 'EXPO', 'EASE_OUT')
        _mat_keys(gm, [(fv + 2, PALE, 1.8, 1.0), (fv + 6, (0.95, 0.93, 1.0, 1), 1.5, 0.8), (fv + 9, (0.85, 0.87, 1.0, 1), 1.0, 0.0)], 'SINE', 'EASE_IN')
        _vis(g, fv + 2, fv + 9)
        # 輪：字形の写しが外へ広がりながら薄れる（琥珀→白）
        for j, (k1, dur, r0) in enumerate(()):   # 字形の輪は灰色の濁りになったので使わない
            g, gm = _copy(ob, f'bring{j}_{ob.name}', HOT, 2.2)
            g.scale = (1.0,) * 3; g.keyframe_insert('scale', frame=fv + 1)
            g.scale = (k1,) * 3; g.keyframe_insert('scale', frame=fv + 1 + dur)
            _ease(g, 'EXPO', 'EASE_OUT')
            _mat_keys(gm, [(fv + 1, HOT, 2.2, r0), (fv + 1 + dur, PALE, 1.2, 0.0)], 'SINE', 'EASE_OUT')
            _vis(g, fv + 1, fv + 1 + dur)
        # わずかな粉（溶けた名残。すぐ消える）
        c = Vector(home)
        for p in _surface_points(ob, int(16 * sz / 1.24) + 4, rng, 1.15):
            sp = bpy.data.objects.new('sp', _spark_mesh('white')); _gcol().objects.link(sp)
            d = (p - c); d.y = 0; d = d.normalized() if d.length > 1e-4 else Vector((0, 0, 1))
            f1 = fv + 4 + rng.randint(0, 3); life = rng.randint(4, 7)
            q = p + d * rng.uniform(0.3, 0.8) * sz + Vector((0, 0, 0.1))
            s0 = rng.uniform(0.018, 0.035)
            for fr, loc, s in ((f1, p, s0), (f1 + life, q, 0.0)):
                sp.location = loc; sp.scale = (s,) * 3; sp.keyframe_insert('location', frame=fr); sp.keyframe_insert('scale', frame=fr)
            _ease(sp, 'SINE', 'EASE_OUT')
            _vis(sp, f1, f1 + life)


def _brush(objs, fv0, rng, side, x0, width, zc, BS):
    """筆の払い：光の線が窓の内側から外側へ走り、通った字から上下に断ち切られて外側へ流れて切れる"""
    # 光の線（内側の端を支点に伸び、細って消える）
    me = bpy.data.meshes.new('blade'); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((0, -0.5, 0), (1, -0.5, 0), (1, 0.5, 0), (0, 0.5, 0))]   # 字と同じく XY に作って立てる
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    m = T.text_material('blade_m', PALE, 4.0); me.materials.append(m)
    bl = bpy.data.objects.new('blade', me); _gcol().objects.link(bl)
    pad = BS * 0.5; L = width + 2 * pad
    xin = (x0 + width + pad) if side < 0 else (x0 - pad)       # 内側の端
    tilt = 0.10 * side
    bl.location = (xin, -0.6, zc - 0.05 * BS); bl.rotation_euler = (math.radians(90), tilt, 0)
    for fr, sx, sz_ in ((fv0, 0.0, 0.05), (fv0 + 2, L * 0.75, 0.045), (fv0 + 3, L, 0.03), (fv0 + 6, L * 1.08, 0.0)):
        bl.scale = (sx * side, sz_, 1); bl.keyframe_insert('scale', frame=fr)
    _ease(bl, 'SINE', 'EASE_OUT')
    _mat_keys(m, [(fv0, PALE, 4.0, 1.0), (fv0 + 4, PALE, 3.0, 1.0), (fv0 + 6, HOT, 1.5, 0.0)])
    _vis(bl, fv0, fv0 + 6)
    # 字：線が通った順（内側から）に断たれて流れる
    for o in objs:
        ob, mm, home, sz = o['ob'], o['m'], o['home'], o['sz']
        frac = (xin - home[0]) / (L * -side)                    # 0＝内側の端、1＝外側の端
        fv = fv0 + int(round(frac * 3))
        _mat_keys(mm, [(fv, LY.LIT, 1.2, None)])
        _vis(ob, o['f_on'], fv)
        for half, dz in (('top', 1), ('bot', -1)):
            dur = 7 + (1 if half == 'bot' else 0)
            far = (home[0] + side * rng.uniform(2.6, 3.4) * sz, home[1] + rng.uniform(-0.2, 0.2), home[2] + dz * rng.uniform(0.12, 0.25) * sz)
            for j, (lag, a) in enumerate(((0, 1.0), (1, 0.55), (2, 0.28))):   # 本体と 2 つの尾
                g, gm = _copy(ob, f'br{half}{j}_{ob.name}', LY.LIT if j == 0 else HOT, 2.2 if j == 0 else 1.6, half=half)
                f1 = fv + 1 + lag
                g.location = home; g.scale = (1, 1, 1); g.keyframe_insert('location', frame=f1); g.keyframe_insert('scale', frame=f1)
                g.location = (home[0] + side * 0.06 * sz, home[1], home[2] + dz * 0.05 * sz); g.keyframe_insert('location', frame=f1 + 1)
                g.location = far; g.scale = (2.8, 0.25, 1); g.keyframe_insert('location', frame=f1 + dur); g.keyframe_insert('scale', frame=f1 + dur)
                _ease(g, 'CUBIC', 'EASE_IN')
                _mat_keys(gm, [(f1, PALE if j == 0 else HOT, 2.6, a), (f1 + 2, LY.LIT, 2.0, a * 0.9), (f1 + dur, HOT, 1.0, 0.0)], 'SINE', 'EASE_IN')
                _vis(g, f1, f1 + dur)


# ======================================================================================================
# 叩きつけ版（11-15 作者「もっと乱雑に！大きく！ぶれる感じで叩きつけるような歌えよ！語れよにしてください。まだ全然弱い」）
#   slam_burst    叩きつけ → 0.3 秒以内に白く閃いて光の粒に激しく弾ける
#   slam_shatter  叩きつけ → 0.3 秒以内に字が砕け、破片が回りながら画面の外（手前）へ飛ぶ
# - 1 字が画面の高さの 1/3〜1/2。字ごとに大きさ・角度・位置をばらばら（目の高さの帯だけ避ける表 SLAM_LAYOUT）。字は HG明朝E（太い明朝）。
# - 音の頭で約 3 倍の大きさから 3 コマで叩きつけ、潰れて戻る。着地で白い衝撃の写しと火花、歌詞の層ごと（カメラを）数コマ揺らす。
# - ぶれ：叩きつけの間は遅れた写し（残像）3 枚。着地後も消えるまで細かく震える。
# ======================================================================================================
SLAM_FONT = os.environ['LM_FONT_DIR_WIN'] + '/HGRME.TTC'
# 行の頭の字 → [(横＝画面半幅比, 縦＝画面半高比, 字の高さ（ワールド。画面の高さ≒4.8）, 傾き°)]（字の順）
SLAM_LAYOUT = {
    '歌': [(-0.60, 0.40, 2.3, 16), (-0.64, -0.52, 1.55, -24), (-0.12, -0.64, 1.8, 13), (0.40, -0.42, 2.1, -19)],   # 101 秒の寄り：目は右寄り
    '語': [(0.40, 0.46, 2.3, -17), (0.08, -0.56, 1.6, 22), (0.48, -0.50, 1.8, -11), (0.80, -0.02, 2.1, 18)],        # 108 秒の寄り：目は左寄り
}

SLAM_LAYOUT_R = dict(SLAM_LAYOUT)
SLAM_LAYOUT_R['語'] = [(0.40, 0.46, 2.3, -17), (0.08, -0.56, 1.6, 22), (0.42, -0.50, 1.8, -11), (0.70, -0.04, 2.1, 18)]   # 右端で切れないよう「よ」「！」を内へ

SLAM_LAYOUT_X = dict(SLAM_LAYOUT_R)
SLAM_LAYOUT_X['語'] = [(0.30, 0.50, 2.3, -17), (0.06, -0.60, 1.6, 22), (0.50, -0.54, 1.8, -11), (0.80, 0.24, 2.1, 18)]   # 「！」を上へ逃がして「語」「よ」と重ねない

# 11-22 2S（2 番サビ）：「抗え！」「らららら！」。作者「叩きつけで！！！！ここは外せない」。1 番の歌えよ！と同じ作り・置き方（頭より上の空き）、
#   口の前には置かない。抗え！＝顔は画の右・左向き → 左上の空き、らららら！＝顔は画の左・右向き → 右上の空き。
#   行の頭の単位の数は行で違う（抗／え！＝2 単位 3 字、足／掻／け／よ！＝4 単位 5 字）→ SLAM_NBIG
for _L in (SLAM_LAYOUT, SLAM_LAYOUT_R, SLAM_LAYOUT_X):
    _L['抗'] = [(-0.64, 0.40, 2.05, 12), (-0.24, 0.56, 1.45, -18), (0.0, 0.40, 1.6, 14)]
    _L['足'] = [(-0.16, 0.48, 1.7, -14), (0.28, 0.56, 1.6, 17), (0.66, 0.60, 1.2, -9), (0.42, -0.02, 1.25, 13), (0.70, 0.02, 1.4, -16)]   # 5 字は 2 段（下の段は口から画の 1/3 以上離れた右の空き）
SLAM_NBIG = {'抗': 2, '足': 4}          # 大きく出す単位の数（既定 3）
ENTRY_SIDE = {'足': 1, 'あ': -1}      # aragae：あらがえ！は左（顔と反対）から（割った後の頭の字＝あ で引く）
ARAGAE_NOTES = (198.5294, 198.8235, 199.1176, 199.4118)      # build/notes.json の 2S の a・ra・ga・e の頭
# (lyr7 の元) lyr7：行の頭の字 → 入る向き（+1＝右から、−1＝左から）。無い行は今のまま
ENTRY_K = {('抗', '！'): 0.5}      # lyr7：（行の頭の字, 字）→ 入りの大きさの倍率。抗え！の「！」は 3.9 倍の点が頬の前を 3 コマ通っていた（199.35〜199.43）
ENTRY_K.update({('足', 'け'): 0.6, ('足', 'よ'): 0.6})
ENTRY_K.update({('あ', 'ら'): 0.5, ('あ', 'が'): 0.5, ('あ', 'え'): 0.5, ('あ', '！'): 0.5})
ENTRY_K.update({('あ', 'ら'): 0.34, ('あ', 'が'): 0.36})      # v8：案 c の直し（d）で ら・が を大きくした分、入りで画が明るくなる跳ねが増えた（198.64 +10.8・198.93 +8.0、1 秒に 5 回）→ 入りを小さく      # aragae：5 字の入りが 1 秒に 4 回（198.64・198.93・199.22・199.47）明るくなる跳ねになった（r1）→ 頭の「あ」（顔が出る前）以外は入りを小さく（lyr7 の抗え！の「！」0.5 も ここで）
# ↑の上の行の続き：らららら！の「け」「よ」：画の枠で切らなくなった分、入りの大きな字で画が明るくなる跳ねが 1 秒 4 回になった（206.02・206.31）→ 小さめに
# 2S の色：1 番の琥珀より彩度と明るさを落とす（暖色は 3S まで取っておく。作者 11-22「推奨どおり」）
TONE_2S = dict(HOT=(0.80, 0.71, 0.58, 1), PALE=(0.90, 0.86, 0.80, 1), LIT=(0.70, 0.52, 0.385, 1))


def _impact_frames(frames, cam, dark=0.82, lite=0.28):
    """インパクトフレーム：着地のコマ（f）に紺黒の幕が歌詞の層の全面にかかり、字だけが白く抜ける。次のコマ（f+1）は薄い白の閃き。
    幕は字の後ろ（カメラから遠い側）に立てる板で、歌詞の層（text）に入る＝下の絵を一瞬沈める"""
    me = bpy.data.meshes.new('impact'); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0))]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    for k, f in enumerate(sorted(set(frames))):
        for kind, fr, col, em, a in (('dark', f, (0.02, 0.025, 0.06, 1) if dark < 0.9 else (0.004, 0.005, 0.014, 1), 1.0, dark), ('lite', f + 1, (1.0, 0.97, 0.92, 1), 1.0, lite)):
            mm = me.copy(); pl = bpy.data.objects.new(f'imp_{kind}{k}', mm); bpy.context.scene.collection.objects.link(pl)
            m = T.text_material(f'impm_{kind}{k}_{f}', col, em); mm.materials.append(m)
            m.surface_render_method = 'BLENDED'   # 薄い幕をディザのざらつきなしで
            pl.location = (0, 2.5, 0); pl.rotation_euler = (math.radians(90), 0, 0); pl.scale = (9, 6, 1)   # 字（y≈-0.6〜-1.2）より奥、画面全体を覆う
            m.node_tree.nodes['reveal'].outputs[0].default_value = a
            _vis(pl, fr, fr)


def _shake(cam, base, hits, rng):
    """hits=[(frame, 強さ)]：着地ごとに減衰しながら揺れる（重なれば足す）"""
    off = {}
    for f0, a in hits:
        ang = rng.uniform(0, 6.28)
        for j, k in enumerate((1.0, -0.7, 0.45, -0.22, 0.08)):
            v = off.setdefault(f0 + j, [0.0, 0.0])
            jitter = rng.uniform(-0.6, 0.6)
            v[0] += a * k * math.cos(ang + jitter); v[1] += a * k * math.sin(ang + jitter)
    fs = sorted(off)
    for fr in [fs[0] - 1] + fs + [fs[-1] + 1]:
        d = off.get(fr, (0.0, 0.0))
        cam.location = (base[0] + d[0], base[1], base[2] + d[1]); cam.keyframe_insert('location', frame=fr)
    cam.location = base
    for fc in C.fcurves(cam):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def _sparks(c, n, f0, rng, reach, life=(3, 6), s=(0.03, 0.08), toward=0.0):
    for _ in range(n):
        sp = bpy.data.objects.new('sp', _spark_mesh('white' if rng.random() < 0.45 else 'amber')); _gcol().objects.link(sp)
        a = rng.uniform(0, 6.28); r = rng.uniform(0.4, 1.0) * reach
        p = Vector(c) + Vector((math.cos(a), 0, math.sin(a))) * rng.uniform(0, 0.25) * reach
        q = Vector(c) + Vector((math.cos(a) * r, -rng.uniform(0, toward), math.sin(a) * r))
        f1 = f0 + rng.randint(0, 1); L = rng.randint(*life); s0 = rng.uniform(*s)
        sp.rotation_euler = (0, rng.uniform(0, 6.28), 0)
        for fr, loc, sc in ((f1, p, s0), (f1 + L, q, 0.0)):
            sp.location = loc; sp.scale = (sc,) * 3; sp.keyframe_insert('location', frame=fr); sp.keyframe_insert('scale', frame=fr)
        _ease(sp, 'EXPO', 'EASE_OUT')
        _vis(sp, f1, f1 + L)


def _keyed_copy(src_keys, name, lag, alpha, f_from, f_to, mesh, emit=2.4):
    """残像：src_keys=[(frame, loc, rot, scale)] を lag コマ遅らせてなぞる写し（GHOST）"""
    me = mesh.copy(); me.materials.clear()
    g = bpy.data.objects.new(name, me); _gcol().objects.link(g)
    m = T.text_material('m_' + name, HOT, emit); me.materials.append(m)
    for fr, loc, rot, sc in src_keys:
        g.location = loc; g.rotation_euler = rot; g.scale = (sc,) * 3
        for pth in ('location', 'rotation_euler', 'scale'): g.keyframe_insert(pth, frame=fr + lag)
    _ease(g, 'QUAD', 'EASE_IN')
    _mat_keys(m, [(f_from, HOT, emit, alpha), (f_to, HOT, emit * 0.83, alpha * 0.5)])
    _vis(g, f_from, f_to)


def _shards(ob, nx, ny, rng):
    """字のメッシュを、ゆがませた格子で切った破片（ローカル座標のメッシュと、その中心）のリスト"""
    vs = [v.co for v in ob.data.vertices]
    x0, x1 = min(v.x for v in vs), max(v.x for v in vs); y0, y1 = min(v.y for v in vs), max(v.y for v in vs)
    gx = [x0 - 0.01 + (x1 - x0 + 0.02) * i / nx for i in range(nx + 1)]; gy = [y0 - 0.01 + (y1 - y0 + 0.02) * j / ny for j in range(ny + 1)]
    P = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            jit = 0.0 if i in (0, nx) or j in (0, ny) else 0.32
            P[i, j] = Vector((gx[i] + rng.uniform(-jit, jit) * (gx[1] - gx[0]), gy[j] + rng.uniform(-jit, jit) * (gy[1] - gy[0]), 0))
    out = []
    for i in range(nx):
        for j in range(ny):
            poly = [P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]]       # 反時計回り
            bm = bmesh.new(); bm.from_mesh(ob.data)
            for a, b in zip(poly, poly[1:] + poly[:1]):
                e = b - a; nrm = Vector((e.y, -e.x, 0)).normalized()           # 外向き
                geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=a, plane_no=nrm, clear_outer=True)
                if not bm.verts: break
            if len(bm.faces) == 0: bm.free(); continue
            me = bpy.data.meshes.new('shard'); bm.to_mesh(me); bm.free()
            c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
            me.transform(Matrix.Translation(-c))
            out.append((me, c))
    return out


def apply_slam(placed, mode, clk, hw, hh, big_k=None):
    rng = random.Random(1213 + int(placed[0][3][0] * 1000) % 89)
    # 荒さ 2 割増し版（案名の末尾 _r。11-15 作者「もう２割くらい荒くてもいいくらい」）。元の slam_* は乱数の並びも含めて変えない
    # _x＝さらに一段（11-15 作者「もっとやってもいいくらい」）：荒さ 1.4 倍＋着地の白黒の閃き（インパクトフレーム）＋色ずれ、語れよ！の間隔を広げる
    # _x2＝_x をさらに約 1 割派手に（11-15 作者「もう 1 割位派手でいいよ」）：荒さ・大きさ・色ずれ・破片を 1.1 倍、閃きの黒を締める
    X2 = mode.endswith('_x2'); X = mode.endswith('_x') or X2; K = 1.1 if X2 else 1.0
    rough = mode.endswith('_r') or X; R = 1.4 * K if X else (1.2 if rough else 1.0); rng2 = random.Random(77 + int(placed[0][3][0] * 1000) % 89)
    if rough: mode = mode[:-3] if X2 else mode[:-2]
    F = clk.f; scn = bpy.context.scene; cam = scn.camera; cbase = tuple(cam.location)
    global HOT, PALE
    c0 = placed[0][2]['text'][0]
    big = placed[:SLAM_NBIG.get(c0, 3)]
    HOT0, PALE0 = HOT, PALE; LIT = LY.LIT
    if c0 in SLAM_NBIG:      # 2S の色（1 番の行では今のまま）
        HOT, PALE, LIT = TONE_2S['HOT'], TONE_2S['PALE'], TONE_2S['LIT']
    gcol = bpy.data.collections.get('GHOST')
    for ob, m, u, home in big:                                   # 普通の字と spill の写しを消す
        if gcol is not None:
            for g in list(gcol.objects):
                if g.name == 'g_' + m.name: bpy.data.objects.remove(g)
        bpy.data.objects.remove(ob)
    font = bpy.data.fonts.load(SLAM_FONT, check_existing=True)
    glyphs = [(ch, u) for _, _, u, _ in big for ch in u['text']]
    LT = (SLAM_LAYOUT_X if X else SLAM_LAYOUT_R if rough else SLAM_LAYOUT)
    lay = LT.get(glyphs[0][0])
    if c0 == '抗' and 'あ' in LT:      # aragae：抗え！ → あ・ら・が・え・！（音の頭は svp の あ ra ga e）
        ua, ue = big[0][2], big[1][2]
        NT = ARAGAE_NOTES
        glyphs = [('あ', dict(ua, text='あ', start=NT[0], end=NT[1])), ('ら', dict(ua, text='ら', start=NT[1], end=NT[2])),
                  ('が', dict(ua, text='が', start=NT[2], end=NT[3])), ('え', dict(ue, text='え')), ('！', ue)]
        lay = LT['あ']; print('LOG aragae', [(g[0], g[1]['start']) for g in glyphs], lay, flush=True)
    t_end = max(u['end'] for _, _, u, _ in big)
    fv0 = F(t_end) + 1
    hits = []; objs = []; flashes = []
    for i, ((ch, u), (fx, fz, sz, roll)) in enumerate(zip(glyphs, lay)):
        sz *= (big_k or 1.0)
        home = Vector((fx * hw, -0.6 - 0.15 * i + rng.uniform(-0.1, 0.1), fz * hh))
        if rough:   # 大きさ・位置・傾きをもう少し散らす
            sz *= rng2.uniform(0.94, 1.12) * (1.06 * (1.06 if X2 else 1.0) if X else 1.0); roll = roll * R + rng2.uniform(-4, 4)
            home += Vector((rng2.uniform(-0.04, 0.04) * hw, 0, rng2.uniform(-0.04, 0.04) * hh))
        ob = C.text_mesh(ch, font, size=sz, loc=tuple(home), extrude=sz * 0.06, bevel=0)
        vs = [v.co for v in ob.data.vertices]
        cc = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, 0))
        ob.data.transform(Matrix.Translation(-cc))
        rot = (math.radians(90), math.radians(roll), 0.0)
        m = T.text_material(f'slam_{u["start"]:.2f}_{i}', HOT, 0.0); ob.data.materials.append(m)
        T.glyph_hull(ob, 0.035)
        excl = ch in '！!'
        f_hit = F(u['start']) - 1 + ((3 if rough else 2) if excl else 0)         # 着地（音の頭の 1 コマ前）。荒版の「！」は「よ」と白が重ならないよう 3 コマ遅らせる
        # 叩きつけ：3 倍・大きく傾いた状態から 3 コマで着地、潰れて戻る
        r0 = (rot[0] + rng.uniform(-0.25, 0.25) * R, rot[1] + math.radians(rng.choice((-1, 1)) * rng.uniform(18, 30) * R), rng.uniform(-0.3, 0.3) * R)
        sgn = ENTRY_SIDE[glyphs[0][0]] if glyphs[0][0] in ENTRY_SIDE else (1 if fx > 0.15 else -1)      # lyr7：入ってくる向きを行ごとに固定（顔の側から来ない）
        p0 = home + Vector((sgn * rng.uniform(0.3, 0.8) * R, -1.2 * R, (1 if fz > 0 else -1) * rng.uniform(0.2, 0.6) * R))   # 目のほうからは来ない
        ek = ENTRY_K.get((glyphs[0][0], ch), 1.0)      # lyr7：入りの大きさの倍率（字ごと）
        keys = [(f_hit - 3, p0, r0, ek * (2.7 if not rough else (3.5 * K if X else 3.15))),
                (f_hit, home, (rot[0], rot[1] - math.radians(4 * R) * (1 if roll > 0 else -1), 0.0), 0.86 if not rough else 0.83),
                (f_hit + 2, home, rot, 1.07 if not rough else 1.085),
                (f_hit + 4, home, rot, 1.0)]
        for fr, loc, r, sc in keys:
            ob.location = loc; ob.rotation_euler = r; ob.scale = (sc,) * 3
            for pth in ('location', 'rotation_euler', 'scale'): ob.keyframe_insert(pth, frame=fr)
        for fc in C.fcurves(ob):
            for kp in fc.keyframe_points:
                kp.interpolation = 'QUAD' if abs(kp.co.x - (f_hit - 3)) < 0.5 else 'SINE'
                kp.easing = 'EASE_IN' if abs(kp.co.x - (f_hit - 3)) < 0.5 else 'EASE_OUT'
        ob.location = home; ob.rotation_euler = rot; ob.scale = (1, 1, 1)
        # 震え（着地後〜消えるまで）
        C.drift(ob, loc_amp=0.018 * sz * R, rot_amp=0.025 * R, period_frames=2.5, seed=rng.random(), frames=(f_hit + 4, fv0 + 2))
        _mat_keys(m, [(f_hit - 3, HOT, 3.0 if not rough else 1.7, 1.0), (f_hit, PALE, 5.0 if not rough else 3.6, 1.0),   # 荒版は叩きつけ中の白飛びを抑える（字形が読めるように）
                      (f_hit + 3, HOT, 2.4, 1.0), (f_hit + 8, LIT, 1.5, 1.0), (fv0 - 1, LIT, 1.4, 1.0)])
        # 残像 3 枚
        for j, (lag, a) in enumerate(((1, 0.55), (2, 0.35), (3, 0.2)) if not rough else ((1, 0.5), (2, 0.36), (3, 0.24), (4, 0.13)) + (((5, 0.08),) if X else ())):
            _keyed_copy(keys, f'ai{j}_{m.name}', lag, a, f_hit - 3 + lag, f_hit + 1, ob.data, 2.4 if not rough else (1.3 if X else 1.5))
        if X:   # 色ずれ：着地から 5 コマ、赤と青緑の写しが左右にずれて戻る
            for cn, ccol, sgn in (('r', (1.0, 0.12, 0.10, 1), 1), ('c', (0.10, 0.75, 1.0, 1), -1)):
                g, gm = _copy(ob, f'rgb{cn}_{m.name}', ccol, 2.2)
                g.location = home; g.rotation_euler = rot
                dx = Vector((math.cos(math.radians(roll)), 0, math.sin(math.radians(roll)))) * 0.075 * K * sz * sgn
                for fr, d, a in ((f_hit, 1.0, 0.75), (f_hit + 2, 0.6, 0.6), (f_hit + 5 + (1 if X2 else 0), 0.0, 0.0)):
                    g.location = home + dx * d + Vector((0, 0.05, 0)); g.keyframe_insert('location', frame=fr)
                _ease(g, 'SINE', 'EASE_OUT')
                fe = f_hit + 5 + (1 if X2 else 0)
                _mat_keys(gm, [(f_hit, ccol, 2.2, min(1.0, 0.75 * K)), (f_hit + 2, ccol, 1.8, min(1.0, 0.6 * K)), (fe, ccol, 1.2, 0.0)])
                _vis(g, f_hit, fe)
            if not LY.is_kanji(ch) and not excl: pass
            else: flashes.append(f_hit)   # 漢字と「！」の着地で画面が閃く
        # 衝撃：白い字形が膨らんで消える＋火花
        g, gm = _copy(ob, f'imp_{m.name}', PALE, 4.5)
        g.location = home; g.rotation_euler = rot
        g.scale = (1.0,) * 3; g.keyframe_insert('scale', frame=f_hit); g.scale = (1.3,) * 3; g.keyframe_insert('scale', frame=f_hit + 3)
        _ease(g, 'EXPO', 'EASE_OUT')
        _mat_keys(gm, [(f_hit, PALE, 4.5, 0.6 if not rough else 0.45), (f_hit + 3, HOT, 2.0, 0.0)])
        _vis(g, f_hit, f_hit + 3)
        _sparks(home, int(26 * sz * R), f_hit, rng, reach=sz * 1.1 * R, life=(3, 5), s=(0.03, 0.07))
        hits.append((f_hit, 0.10 * sz * R))
        objs.append(dict(ob=ob, m=m, home=home, rot=rot, sz=sz, f_hit=f_hit, i=i))
    # 消える
    for o in objs:
        ob, m, home, sz, rot = o['ob'], o['m'], o['home'], o['sz'], o['rot']
        fv = fv0 + (o['i'] % 2)
        _vis(ob, o['f_hit'] - 3, fv + 1)
        _mat_keys(m, [(fv, PALE, 6.0, None)])
        ob.scale = (1.0,) * 3; ob.keyframe_insert('scale', frame=fv); ob.scale = (1.15,) * 3; ob.keyframe_insert('scale', frame=fv + 1); ob.scale = (1, 1, 1)
        if mode == 'slam_burst':
            g, gm = _copy(ob, f'vfl_{m.name}', PALE, 5.0)
            g.location = home; g.rotation_euler = rot
            g.scale = (1.15,) * 3; g.keyframe_insert('scale', frame=fv + 1); g.scale = (1.4,) * 3; g.keyframe_insert('scale', frame=fv + 3)
            _ease(g, 'EXPO', 'EASE_OUT')
            _mat_keys(gm, [(fv + 1, PALE, 5.0, 0.5), (fv + 3, HOT, 2.0, 0.0)])
            _vis(g, fv + 1, fv + 3)
            mw = Matrix.LocRotScale(home, Euler(rot), (1.15,) * 3)
            ob.data.calc_loop_triangles()
            tris = [[mw @ ob.data.vertices[k].co for k in t.vertices] for t in ob.data.loop_triangles]
            areas = [((b - a).cross(c - a)).length / 2 for a, b, c in tris]; tot = sum(areas) or 1
            for _ in range(int(230 * sz * R)):
                x = rng.uniform(0, tot)
                for (a, b, c), ar in zip(tris, areas):
                    x -= ar
                    if x <= 0: break
                uu, vv = rng.random(), rng.random()
                if uu + vv > 1: uu, vv = 1 - uu, 1 - vv
                p = a + (b - a) * uu + (c - a) * vv
                d = p - home; d.y = 0; d = (d.normalized() if d.length > 1e-4 else Vector((1, 0, 0))) + Vector((rng.gauss(0, 0.4), 0, rng.gauss(0, 0.4)))
                sp = bpy.data.objects.new('sp', _spark_mesh('white' if rng.random() < 0.4 else 'amber')); _gcol().objects.link(sp)
                f1 = fv + 1; L = rng.randint(3, 6); s0 = rng.uniform(0.07, 0.18) * (sz / 2.0) ** 0.5
                q = p + d * rng.uniform(1.0, 3.2) * sz * R + Vector((0, -rng.uniform(0, 2.0), 0))
                sp.rotation_euler = (0, rng.uniform(0, 6.28), 0)
                for fr, loc, sc in ((f1, p, s0), (f1 + L, q, 0.0)):
                    sp.location = loc; sp.scale = (sc,) * 3; sp.keyframe_insert('location', frame=fr); sp.keyframe_insert('scale', frame=fr)
                _ease(sp, 'EXPO', 'EASE_OUT')
                _vis(sp, f1, f1 + L)
        else:   # slam_shatter
            col = bpy.context.scene.collection
            mw = Matrix.LocRotScale(home, Euler(rot), (1.15,) * 3)
            for me, c in _shards(ob, (5 if X2 else 4) if X else 3, 3, rng):
                sh = bpy.data.objects.new('shard', me); col.objects.link(sh)
                sm = T.text_material(f'sm_{m.name}', PALE, 4.0); me.materials.append(sm)
                T.glyph_hull(sh, 0.03)
                p = mw @ c; d = p - home; d.y = 0; d = d.normalized() if d.length > 1e-4 else Vector((0, 0, 1))
                d = d + Vector((rng.gauss(0, 0.3), 0, rng.gauss(0, 0.3)))
                q = p + d * rng.uniform(4.0, 8.0) + Vector((0, -rng.uniform(2.0, 5.0), 0))
                f1 = fv + 1; L = rng.randint(5, 7)
                r1 = (rot[0] + rng.uniform(-4, 4), rot[1] + rng.uniform(-5, 5), rng.uniform(-4, 4))
                if rough:   # 板の側面を見せないよう、面の外への回転は小さく・面内の回転を大きく・飛びながら縮む
                    r1 = (rot[0] + rng2.uniform(-0.9, 0.9), rot[1] + rng2.uniform(-7, 7), rng2.uniform(-0.9, 0.9))
                    q = p + (q - p) * R
                for fr, loc, r, sc in ((f1, p, rot, 1.15), (f1 + L, q, r1, 1.15 * (rng.uniform(0.6, 1.0) if not rough else rng2.uniform(0.35, 0.6)))):
                    sh.location = loc; sh.rotation_euler = r; sh.scale = (sc,) * 3
                    for pth in ('location', 'rotation_euler', 'scale'): sh.keyframe_insert(pth, frame=fr)
                _ease(sh, 'QUAD', 'EASE_OUT')
                _mat_keys(sm, [(f1, PALE, 3.0, 1.0), (f1 + 1, HOT, 2.2, 1.0), (f1 + 3, LIT, 1.6, 1.0), (f1 + L, LIT, 1.4, 1.0)])
                _vis(sh, f1, f1 + L)
            _sparks(home, int(40 * sz * R), fv + 1, rng, reach=sz * 1.8 * R, life=(3, 5), s=(0.04, 0.09), toward=1.5)
        hits.append((fv + 1, 0.06 * sz * R))
    if X:
        _impact_frames(flashes + [fv0 + 1], cam, dark=0.95 if X2 else 0.82, lite=0.14 if X2 else 0.28)   # x2：白の閃きは薄く（灰色の膜に見えないよう）
    _shake(cam, cbase, hits, rng)
    HOT, PALE = HOT0, PALE0
