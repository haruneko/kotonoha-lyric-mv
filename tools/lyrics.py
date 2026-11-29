"""歌詞の字（行単位の文法）。歌詞は世界とは別に描いて上から重ねる（scenes/a1v3_lyrics.py）＝全編で画面上の窓が固定、
背景の言葉に遮られず、ピントの外にも出ない。
- 入り：行の頭の音の約 0.3 秒前までに、行の全字が 1 字 1〜2 コマずらしで 1 行ぶんだけ降りて（2 行目は下から浮いて）止まる（EXPO）。
- 保持：まだ歌われていない字は DIM（暖かい白）。歌われる音の頭で 2 コマで LIT（琥珀）に点き、音の長さに比例したコマ数で AFTER（DIM より暗い）へ褪せる。
- 退場：次の行の頭の 0.3 秒前から 12 コマで、0.4 字ぶん沈みながら消える（exit='sink'）。exit='fall' は重力で落ちる、exit='gust' は右上へ吹き飛ぶ。
- 漢字はかなの 1.35 倍（字面をそろえる）。
- 環境変数 LY_FUWA=1（opt-in、既定は今のまま）。11-15 作者「ふわふわ浮いてる割に、止まるときに右回転して止まっているように見える。むしろふわふわさせろ」。
  原因：ふわふわ（C.drift の NOISE、blend 'ADD'）は 0〜2×振幅の片側のノイズで、平均が +振幅 ずれている。それが着地の直後 8 コマ（blend_in）で
  一気に乗るので、全部の字が同じ向き（回転 Y＋＝画面で時計回り）に 5〜10° ねじれてから、ゆっくりのノイズに移って止まって見えていた（行 B1-2 で計測）。
  LY_FUWA=1 では：ノイズを 'REPLACE'（0 を中心に両側）にし、降り始め（t_a）から乗せて、降りるあいだに blend_in（降りる時間＋0.5 秒）で
  なじませる＝着地で別の動きが始まらない。入りの減速は EXPO→CUBIC（ぴたりと止まらない）。ゆらぎは位置 2 倍・周期 70→48 コマ（浮いているのが見える大きさ）、回転は両向きに ±0.07。
  LY_FLOAT=<倍率>（位置のゆらぎ、既定 2.0）、LY_FLOAT_ROT=<rad>（回転のゆらぎ、既定 0.07）で調整。乱数の引き方は既定と同じ（字の位置・傾き・後の行は変わらない）。
  WSL から Windows の Blender に渡すには WSLENV=LY_FUWA:LY_FLOAT:LY_FLOAT_ROT:LY_CUSHION も要る。
- LY_CUSHION=1（LY_FUWA=1 と一緒に。11-15 作者「ふわふわはいい、ねじりはなくていい、着地の衝撃をクッションする動きは入れてほしい」）：
  着地の 3 コマ前から定位置を少し（字の高さの 0.16）越えて沈み、字が縦に少しつぶれ（縦 0.92・横 1.05）、SINE で浮き上がって戻る（約 0.5 秒）。
  delta_location／delta_scale に打つので、ふわふわのノイズ・点灯の pop とぶつからない。入りの回転（傾きの戻り）も無くす（ねじり無し）。
  LY_CUSHION=<数> で沈む深さの倍率（1 が既定の 0.16）。"""
import bpy, math, random, os
import bl_common as C, motion as M, toon as T

DIM = (0.80, 0.78, 0.74, 1)
LIT = (1.0, 0.62, 0.30, 1)
AFTER = (0.64, 0.62, 0.60, 1)
EMIT = (0.62, 1.5, 0.5)            # DIM / LIT / AFTER の発光
KANJI_K = 1.35
FUWA = os.environ.get('LY_FUWA', '') not in ('', '0')
FLOAT_K = float(os.environ.get('LY_FLOAT', '2.0') or 2.0)
FLOAT_ROT = float(os.environ.get('LY_FLOAT_ROT', '0.07') or 0.07)
CUSHION = float(os.environ.get('LY_CUSHION', '0') or 0) if FUWA else 0.0


def is_kanji(ch):
    return '一' <= ch <= '鿿' or ch in '々〆'


def layout(line, size):
    kana = size / KANJI_K                       # かなの字の高さ（漢字が size）
    sp = kana * 0.55; gap = size * 1.35
    rows, cur = [], []
    for u in line['units']:
        if u['text'] == '/': rows.append(cur); cur = []
        else: cur.append(u)
    rows.append(cur)
    out = []
    for r, row in enumerate(rows):
        adv = lambda u: (size if is_kanji(u['text']) else kana) * 1.04 if u['start'] else (sp if u['text'] == ' ' else 0)
        width = sum(adv(u) for u in row)
        x = -width / 2; y = (len(rows) - 1) * gap / 2 - r * gap
        for u in row:
            a = adv(u)
            if u['start']: out.append((u, x + a / 2, y, r, size if is_kanji(u['text']) else kana))
            x += a
    return out


def place_line(line, font, clk, rng, size, origin, t_exit, exit='sink', name='ly', hull=0.01, gust_dir=(1.0, 0.0, 0.6), not_before=-1e9, ghost=None):
    """origin＝窓の中心（ワールド、XZ 平面に立てる、-Y 向き＝カメラ側）。t_exit＝退場の始まり（曲の秒）
    ghost(k, u, home, f0) → [(frame, (dx,dy,dz), reveal)]：字が落ちるとき、光っていた色だけが字形のまま残る（剥がれた彩り）。
    残った色は GHOST コレクションに入る（別レイヤーで描いてぼかすため）"""
    lay = layout(line, size)
    n = len(lay); first = min(u['start'] for u, *_ in lay)
    step = (2 if n <= 6 else 1) / clk.fps
    out = []; exit0 = exit
    for k, (u, x, y, r, sz) in enumerate(lay):
        exit = exit0
        home = (origin[0] + x + rng.uniform(-0.06, 0.06) * sz, origin[1] + rng.uniform(-0.35, 0.35), origin[2] + y + rng.uniform(-0.14, 0.14) * sz)   # 不揃いに浮かぶ（v1 の値）
        ob = C.text_mesh(u['text'], font, size=sz, loc=home, extrude=sz * 0.08, bevel=0)
        rot = (math.radians(90) + rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(-0.12, 0.12))
        ob.rotation_euler = rot
        m = T.text_material(f'{name}{k}', DIM, EMIT[0]); ob.data.materials.append(m); N = m.node_tree.nodes
        T.glyph_hull(ob, hull)
        # 入り
        t_a = max(first - 0.3 - 0.45 - (n - 1) * step, not_before) + k * step; t_b = t_a + 0.45
        off = size * 1.35 if r == 0 else -size * 0.3
        C.key_value(N['reveal'], clk.f(t_a), 0.0); C.key_value(N['reveal'], clk.f(t_a) + 3, 1.0)
        r_from = (rot[0] + rng.uniform(-0.15, 0.15), rot[1], rot[2] + rng.uniform(-0.12, 0.12))
        M.arrive(ob, clk, t_a, t_b, (home[0], home[1], home[2] + off), home, rot if CUSHION else r_from, rot)
        if FUWA: M.key_ease(ob, clk.f(t_a), 'QUAD' if CUSHION else 'CUBIC', 'EASE_OUT')
        if CUSHION: cushion(ob, clk.f(t_b), sz * 0.16 * CUSHION)
        # 点灯（褪せは音の長さに比例：6〜16 コマ）
        fade = int(max(6, min(16, (u['end'] - u['start']) * clk.fps * 0.9)))
        M.light_up(ob, N, m, clk, u['start'], u['end'], DIM, LIT, EMIT[0], EMIT[1], fade_f=fade, after=(AFTER, EMIT[2]))
        seed = rng.random()
        if not FUWA:
            C.drift(ob, loc_amp=sz * 0.07, rot_amp=0.09, period_frames=70,   # ふわふわ（v1 の値に戻す）
                    seed=seed, frames=(clk.f(t_b), clk.f(t_exit)))
        else:   # 0 を中心にしたふわふわを、降り始めから乗せる
            float_c(ob, sz * 0.07 * FLOAT_K, FLOAT_ROT, 48, seed, clk.f(t_a), clk.f(t_exit), blend_in=clk.f(t_b) - clk.f(t_a) + 12)
        # 退場
        if exit == 'fall_each':   # 歌い終えた字から順に落ちる（最後の字はカットに間に合うように短く）
            exit_k = 'fall'; f0 = clk.f(min(u['end'] + 0.6 + rng.uniform(0, 0.25), t_exit))
        else:
            exit_k = exit; f0 = clk.f(t_exit + (k * 0.5 / clk.fps if exit != 'fall' else rng.uniform(0, 0.5)))
        exit = exit_k
        ob.keyframe_insert('location', frame=f0); ob.keyframe_insert('rotation_euler', frame=f0)
        if exit == 'sink':
            ob.location = (home[0], home[1], home[2] - sz * 0.4); ob.keyframe_insert('location', frame=f0 + 8)
            C.key_value(N['reveal'], f0, 1.0); C.key_value(N['reveal'], f0 + 8, 0.0)
            M.key_ease(ob, f0, 'SINE', 'EASE_IN')
        elif exit == 'fall':
            h = 6.0; dur = math.sqrt(2 * h / 8.0)
            ob.location = (home[0] + rng.uniform(-0.3, 0.3), home[1] + rng.uniform(-0.5, 0.5), home[2] - h)
            ob.rotation_euler = (rot[0] + rng.uniform(-1.5, 1.5), rot[1] + rng.uniform(-1.0, 1.0), rot[2] + rng.uniform(-1.2, 1.2))
            f1 = f0 + int(dur * clk.fps); ob.keyframe_insert('location', frame=f1); ob.keyframe_insert('rotation_euler', frame=f1)
            M.key_ease(ob, f0, 'QUAD', 'EASE_IN')
        elif exit == 'gust':
            d = gust_dir; dist = rng.uniform(9, 13)
            ob.location = (home[0] + d[0] * dist, home[1] + d[1] * dist + rng.uniform(-1, 1), home[2] + d[2] * dist + rng.uniform(-0.8, 0.8))
            ob.rotation_euler = (rot[0] + rng.uniform(-3, 3), rot[1] + rng.uniform(-3, 3), rot[2] + rng.uniform(-6, 6))
            f1 = f0 + int(rng.uniform(0.6, 0.9) * clk.fps); ob.keyframe_insert('location', frame=f1); ob.keyframe_insert('rotation_euler', frame=f1)
            M.key_ease(ob, f0, 'QUAD', 'EASE_IN')
        if ghost is not None:
            make_ghost(ob, rot, home, m.name, clk, ghost(k, u, home, f0))
        # 出ていない間は描かない（輪郭線は reveal で消えないため）
        f_end = {'sink': f0 + 9, 'fall': f0 + 40, 'gust': f0 + 24}[exit]
        for fr, hid in ((1, True), (clk.f(t_a), False), (f_end, True)):
            ob.hide_render = hid; ob.keyframe_insert('hide_render', frame=max(1, fr))
        out.append((ob, m, u, home))
    return out


def cushion(ob, fb, dip):
    """着地の衝撃を受け止める：fb（着地）の 3 コマ前から沈み、fb+2 でいちばん深く・縦につぶれ、fb+12 で戻る（delta_* に打つ）"""
    for fr, dz, sq in ((fb - 3, 0.0, (1, 1, 1)), (fb + 2, -dip, (1.05, 0.92, 1.0)), (fb + 12, 0.0, (1, 1, 1))):
        ob.delta_location = (0, 0, dz); ob.keyframe_insert('delta_location', frame=fr)
        ob.delta_scale = sq; ob.keyframe_insert('delta_scale', frame=fr)
    for fc in C.fcurves(ob):
        if fc.data_path in ('delta_location', 'delta_scale'):
            for kp in fc.keyframe_points:
                kp.interpolation = 'SINE'; kp.easing = 'EASE_OUT' if kp.co.x < fb else 'EASE_IN_OUT'


def float_c(ob, loc_amp, rot_amp, period_frames, seed, f0, f1, blend_in):
    """LY_FUWA 用のふわふわ：C.drift と同じ式のノイズだが 'REPLACE'（0 を中心に ±振幅）。f0 から乗せ、blend_in コマかけてなじませる"""
    for fc in C.fcurves(ob):
        if fc.data_path not in ('location', 'rotation_euler'): continue
        md = fc.modifiers.new('NOISE')
        md.scale = period_frames * (0.8 + 0.4 * ((seed * 7.3 + fc.array_index) % 1))
        md.strength = (loc_amp if fc.data_path == 'location' else rot_amp) * 2
        md.phase = seed * 13.7 + fc.array_index * 5.1
        md.blend_type = 'REPLACE'
        md.use_restricted_range = True; md.frame_start, md.frame_end = f0, f1
        md.blend_in = min(blend_in, (f1 - f0) / 2); md.blend_out = min(8, (f1 - f0) / 3)


GHOST_COL = (1.0, 0.50, 0.20, 1)
GHOST_EMIT = 0.85


def make_ghost(src, rot, home, name, clk, keys):
    """剥がれた彩り：字と同じ形の、色だけの薄い膜（輪郭線なし）。keys=[(frame, (dx,dy,dz), reveal[, rgba, emit[, scale]])]"""
    col = bpy.data.collections.get('GHOST')
    if col is None:
        col = bpy.data.collections.new('GHOST'); bpy.context.scene.collection.children.link(col)
    g = bpy.data.objects.new('g_' + name, src.data.copy()); col.objects.link(g)
    g.data.materials.clear()
    m = T.text_material('gm_' + name, GHOST_COL, GHOST_EMIT); g.data.materials.append(m)
    rv = m.node_tree.nodes['reveal'].outputs[0]
    g.rotation_euler = rot
    N = m.node_tree.nodes
    for k in keys:
        fr, d, r = k[:3]
        g.location = (home[0] + d[0], home[1] + d[1], home[2] + d[2]); g.keyframe_insert('location', frame=fr)
        rv.default_value = r; rv.keyframe_insert('default_value', frame=fr)
        if len(k) > 3: T.fade_color(m, N, [(fr, k[3], k[4])])   # (色, 発光) も変えるとき
        if len(k) > 5: g.scale = (k[5],) * 3; g.keyframe_insert('scale', frame=fr)   # 大きさも変えるとき
    for fc in C.fcurves(g):
        for kp in fc.keyframe_points: kp.interpolation = 'SINE'; kp.easing = 'EASE_IN_OUT'
    f_on, f_off = keys[0][0], keys[-1][0]
    for fr, hid in ((1, True), (f_on, False), (f_off + 1, True)):
        g.hide_render = hid; g.keyframe_insert('hide_render', frame=max(1, fr))
    return g
