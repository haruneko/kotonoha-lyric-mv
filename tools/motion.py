"""演出の文法（docs/quality_motiongraphics.md §4）を関数にしたもの。全ショット共通で使う。
- arrive(...)      : 画面外から来て「勢いよく来てぴたっと止まる」（EXPO ease-out。動きの9割を最初の1割で）
- light_up(...)    : 歌われる瞬間だけ光る。音の頭で 2〜3 コマで点き（スケール 108%）、音の終わりから 10〜20 コマで褪せる
- anticipate(...)  : 大きな変化の直前 1 コマの予兆（値を 1 コマだけ逆へ振る）
- on_twos(ob)      : 2 コマ打ち（背景の言葉に。歌詞とカメラは 1 コマ）
- camera_rig(...)  : 注視カメラ＋手持ちの揺れ（ゆっくりの揺れ＋細かい震え。注視の拘束と干渉しないよう子カメラに乗せる）
- key_ease(...)    : キーの補間をまとめて指定（BEZIER の S 字を使わない）
"""
import bpy, math
import bl_common as C


def key_ease(ob, frame, interp='EXPO', easing='EASE_OUT', paths=None):
    for fc in C.fcurves(ob):
        if paths and fc.data_path not in paths: continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.5:
                kp.interpolation = interp; kp.easing = easing


def _key_socket(sock, frame, value, interp='LINEAR', easing='AUTO'):
    sock.default_value = value; sock.keyframe_insert('default_value', frame=frame)
    return frame


def set_interp_socket(owner, data_path_part, frame, interp, easing='AUTO'):
    """マテリアル／ノードツリーの F カーブ（data_path に data_path_part を含む）の、frame のキーの補間を変える"""
    ad = owner.animation_data
    if not ad or not ad.action: return
    try:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    except AttributeError:
        fcs = list(ad.action.fcurves)
    for fc in fcs:
        if data_path_part not in fc.data_path: continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.5:
                kp.interpolation = interp; kp.easing = easing


def arrive(ob, clk, t0, t1, p_from, p_to, r_from=None, r_to=None, settle=None):
    """t0 に p_from（画面外）から動き始め、t1 に p_to で止まる。EXPO ease-out：ほとんどの距離を最初で進み、最後はぎりぎり動いている。
    settle=(dt, dp, dr) なら止まった後 dt 秒かけて dp/dr だけ「沈んで」落ち着く（ぴたりと定位置に収まらないため）"""
    f0, f1 = clk.f(t0), clk.f(t1)
    ob.location = p_from; ob.keyframe_insert('location', frame=f0)
    if r_from is not None: ob.rotation_euler = r_from; ob.keyframe_insert('rotation_euler', frame=f0)
    ob.location = p_to; ob.keyframe_insert('location', frame=f1)
    if r_to is not None: ob.rotation_euler = r_to; ob.keyframe_insert('rotation_euler', frame=f1)
    key_ease(ob, f0, 'EXPO', 'EASE_OUT')
    if settle:
        dt, dp, dr = settle; f2 = clk.f(t1 + dt)
        ob.location = tuple(a + b for a, b in zip(p_to, dp)); ob.keyframe_insert('location', frame=f2)
        if r_to is not None and dr is not None:
            ob.rotation_euler = tuple(a + b for a, b in zip(r_to, dr)); ob.keyframe_insert('rotation_euler', frame=f2)
        key_ease(ob, f1, 'SINE', 'EASE_OUT')


def light_up(ob, mat_nodes, mat, clk, t_on, t_off, dim, lit, emit_dim, emit_lit, rise_f=2, fade_f=16, pop=1.08,
             after=None, scale0=None):
    """歌われる瞬間だけ光る。t_on（音の頭）の 1 コマ前から rise_f コマで点灯＋pop 倍、t_off（音の終わり）から fade_f コマで褪せる。
    after=(color, emit) を渡すと褪せた先をそれにする（既定は dim）。色は toon.text_material の 'col'/'emit' ノード。"""
    fps = clk.fps
    f_on = clk.f(t_on) - 1; f_pk = f_on + rise_f; f_off = max(clk.f(t_off), f_pk + 1); f_end = f_off + fade_f
    col_n, em_n = mat_nodes['col'].outputs[0], mat_nodes['emit'].outputs[0]
    end_col, end_em = after if after else (dim, emit_dim)
    for fr, c, e in ((f_on, dim, emit_dim), (f_pk, lit, emit_lit), (f_off, lit, emit_lit * 0.8), (f_end, end_col, end_em)):
        col_n.default_value = c; col_n.keyframe_insert('default_value', frame=fr)
        em_n.default_value = e; em_n.keyframe_insert('default_value', frame=fr)
    # 立ち上がりは直線（2 コマなので）、褪せは EXPO ease-out（すっと抜けて尾を引く）
    for fr, ip, es in ((f_on, 'LINEAR', 'AUTO'), (f_pk, 'LINEAR', 'AUTO'), (f_off, 'EXPO', 'EASE_OUT')):
        set_interp_socket(mat.node_tree, 'nodes', fr, ip, es)
    if pop and ob is not None:
        s0 = tuple(scale0) if scale0 else tuple(ob.scale)
        for fr, k in ((f_on, 1.0), (f_pk, pop), (f_pk + 6, 1.0)):
            ob.scale = tuple(v * k for v in s0); ob.keyframe_insert('scale', frame=fr)
        key_ease(ob, f_pk, 'EXPO', 'EASE_OUT', paths=('scale',))
        ob.scale = s0


def anticipate(sock_or_ob, path_or_none, frame, value_before, value_kick):
    """frame の 1 コマ前に value_kick（逆向きの小さな振り）を入れる。ソケットなら default_value"""
    if path_or_none is None:
        sock_or_ob.default_value = value_before; sock_or_ob.keyframe_insert('default_value', frame=frame - 2)
        sock_or_ob.default_value = value_kick; sock_or_ob.keyframe_insert('default_value', frame=frame - 1)
    else:
        setattr(sock_or_ob, path_or_none, value_before); sock_or_ob.keyframe_insert(path_or_none, frame=frame - 2)
        setattr(sock_or_ob, path_or_none, value_kick); sock_or_ob.keyframe_insert(path_or_none, frame=frame - 1)


def on_twos(ob, step=2, offset=0):
    """2 コマ打ち：F カーブに Stepped モディファイア"""
    if not ob.animation_data or not ob.animation_data.action: return
    for fc in C.fcurves(ob):
        m = fc.modifiers.new('STEPPED'); m.frame_step = step; m.frame_offset = offset


def camera_rig(loc, target, lens=35, name='cam', shake=(0.22, 0.10, 0.06), slow=110, fast=9, pos_amp=0.0):
    """注視カメラ（rig が位置と注視を持つ）＋子カメラに手持ちの揺れ。
    shake=(ゆっくりの揺れの角度[deg], 細かい震えの角度[deg], ロール[deg])。揺れは常に少し動いて止まらない。
    返り値 (rig, cam, target)。位置は rig、注視先は target にキーを打つ。"""
    scn = bpy.context.scene
    rig = bpy.data.objects.new(name + '_rig', None); scn.collection.objects.link(rig); rig.location = loc
    tg = bpy.data.objects.new(name + '_target', None); scn.collection.objects.link(tg); tg.location = target
    c = rig.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 3000
    cam = bpy.data.objects.new(name, cd); scn.collection.objects.link(cam); cam.parent = rig
    cam.rotation_mode = 'XYZ'; cam.rotation_euler = (0, 0, 0); cam.location = (0, 0, 0)
    cam.keyframe_insert('rotation_euler', frame=1); cam.keyframe_insert('location', frame=1)
    a_slow, a_fast, a_roll = (math.radians(v) for v in shake)
    for fc in C.fcurves(cam):
        i = fc.array_index
        if fc.data_path == 'rotation_euler':
            amp_s = a_roll if i == 2 else a_slow; amp_f = a_roll * 0.4 if i == 2 else a_fast
            for amp, sc, ph in ((amp_s, slow, 3.1), (amp_f, fast, 7.7)):
                if amp <= 0: continue
                m = fc.modifiers.new('NOISE'); m.blend_type = 'ADD'; m.scale = sc * (0.85 + 0.3 * ((i * 0.37) % 1))
                m.strength = amp * 2; m.phase = ph * (i + 1) + len(name); m.depth = 1
        elif fc.data_path == 'location' and pos_amp > 0:
            m = fc.modifiers.new('NOISE'); m.blend_type = 'ADD'; m.scale = slow * 1.3; m.strength = pos_amp * 2; m.phase = 11.0 * (i + 1)
    scn.camera = cam
    return rig, cam, tg


def key_cam(rig, tg, frame, loc=None, target=None, interp=None, easing='AUTO'):
    if loc is not None: rig.location = loc; rig.keyframe_insert('location', frame=frame)
    if target is not None: tg.location = target; tg.keyframe_insert('location', frame=frame)
    if interp:
        key_ease(rig, frame, interp, easing); key_ease(tg, frame, interp, easing)
