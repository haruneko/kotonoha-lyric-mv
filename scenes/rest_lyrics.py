"""Aメロ2〜サビ（43.82〜129.5）の歌詞だけを透明背景で描く（三案の試作、docs/rest_plans_v1.md）。
cfg: plan 1|2|3, layer 'text'|'ghost', win_shift {行id: 画面半幅に対する横ずらし}
     big_words 'burst'|'bloom'|'brush'：サビの「歌えよ！」「語れよ！」を大きく出して消す（tools/big_words.py、無ければ今のまま）
- 歌詞の窓は中央。歌われる字だけ光り、歌い終えた字から落ちる（Aメロ1 と同じ）。案3 は字を大きく組む。
- Aメロ2 の「剥がれた彩り」（A2-2 から）：
    案1 広がって大きくなりながら急速に色褪せ、灰のように散る／案2 少し上・奥へ退いて留まり「静かに」ごとに古いものから消える／案3 字のそばで褪せる
  どの案も「静かに」のあいだに消えきる（色は時を越えない）。
- サビ：歌われた字から新しく零れた色が、窓のまわりへ舞って消える。「らららららららららら」でいちばん多い。"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
BIGSET = set()
import bpy, math, random
import bl_common as C, toon as T, lyrics as LY

PLAN = int(cfg.get('plan', 1)); LAYER = cfg.get('layer', 'text')
scn, clk = C.new_scene(cfg)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
scn.render.film_transparent = True
scn.render.image_settings.color_mode = 'RGBA'
scn.view_settings.view_transform = 'Standard'
lines = {l['id']: l for l in json.load(open(cfg['root'] + r'\build\lines.json', encoding='utf-8'))}
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
LENS, D = 32, 7.6
cam = C.camera((0, -D, 0), (90, 0, 0), lens=LENS)
HW = D * 18 / LENS; HH = HW * 9 / 16
SIZE = 0.62 if PLAN != 3 else 0.95
WIN = (0.0, 0.0, 0.22 * HH if PLAN != 3 else 0.0)
rng = random.Random(43 + PLAN)
F = clk.f
T_STOP1, T_STOP2, T_STOP3, T_A2END = 64.41, 66.18, 67.94, 71.47
def last_end(l): return max(u['end'] for u in l['units'] if u.get('start'))

def peel(u):
    fp = F(u['start']) + 2; fade = int(max(6, min(16, (u['end'] - u['start']) * clk.fps * 0.9)))
    return fp, fade

ASH_ME = None
def ash(c, f0, span, n=34):
    """色の膜が灰になって散る：小さな灰色の欠片が外へ広がり、ゆっくり漂って小さく消える（GHOST 層）"""
    global ASH_ME
    import bmesh
    col = bpy.data.collections.get('GHOST')
    if col is None:
        col = bpy.data.collections.new('GHOST'); scn.collection.children.link(col)
    if ASH_ME is None:
        ASH_ME = bpy.data.meshes.new('ash'); bm = bmesh.new()
        vs = [bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)) for a, r in ((0.2, 1.0), (1.9, 0.8), (3.3, 1.1), (4.6, 0.7))]
        bm.faces.new(vs); bm.to_mesh(ASH_ME); bm.free()
        m = bpy.data.materials.new('ash_m'); nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = (0.50, 0.49, 0.48, 1); e.inputs['Strength'].default_value = 0.55
        nt.links.new(e.outputs[0], o.inputs['Surface']); ASH_ME.materials.append(m)
    for i in range(n):
        ob = bpy.data.objects.new('ash', ASH_ME); col.objects.link(ob)
        p0 = (c[0] + rng.uniform(-0.5, 0.5) * span, c[1] + rng.uniform(-0.05, 0.05), c[2] + rng.uniform(-0.5, 0.5) * span * 0.55)
        a = math.atan2(p0[2] - c[2], p0[0] - c[0]) + rng.gauss(0, 0.5); v = rng.uniform(0.5, 1.4)
        life = rng.randint(30, 60); f1 = f0 + rng.randint(0, 6)
        p1 = (p0[0] + math.cos(a) * v, p0[1] + rng.uniform(0.2, 1.2), p0[2] + math.sin(a) * v * 0.6 + rng.uniform(-0.15, 0.35))
        s0 = rng.uniform(0.018, 0.045)
        ob.rotation_euler = (0, rng.uniform(0, 6.28), 0)
        for fr, p, sc, ry in ((f1, p0, s0, 0), (f1 + life, p1, 0.0, rng.uniform(-3, 3))):
            ob.location = p; ob.scale = (sc,) * 3; ob.rotation_euler[1] += ry
            ob.keyframe_insert('location', frame=fr); ob.keyframe_insert('scale', frame=fr); ob.keyframe_insert('rotation_euler', frame=fr)
        for fc in C.fcurves(ob):
            for kp in fc.keyframe_points: kp.interpolation = 'SINE'; kp.easing = 'EASE_OUT'
        for fr, hid in ((1, True), (f1, False), (f1 + life + 1, True)):
            ob.hide_render = hid; ob.keyframe_insert('hide_render', frame=max(1, fr))

def ghost_a2(li):
    """Aメロ2 の剥がれた彩り。li＝行（A2-2 が 0）"""
    def g(k, u, home, f0):
        fp, fade = peel(u)
        keys = [(fp, (0, 0.05, 0), 0.0), (fp + fade, (0, 0.15, 0.03), 0.6)]
        def ap(fr, d, r): keys.append((max(fr, keys[-1][0] + 1), d, r))
        if PLAN == 1:   # 広がって大きくなりながら急速に色褪せ、灰のように散る（色の膜だけが散る。字そのものは砕かない）
            c0 = LY.GHOST_COL; e0 = LY.GHOST_EMIT
            keys[0] = keys[0] + (c0, e0, 1.0); keys[1] = keys[1] + (c0, e0, 1.0)
            dx = home[0] * 0.08 + rng.uniform(-0.08, 0.08); dz = rng.uniform(0.0, 0.12)
            fa = fp + fade + rng.randint(4, 10)                       # 膨らみはじめ
            fb = fa + rng.randint(10, 16)                             # 灰になる
            ap(fa, (dx * 0.4, 0.25, dz * 0.4), 0.6); keys[-1] = keys[-1] + ((0.85, 0.55, 0.38, 1), 0.7, 1.15)
            ap(fb, (dx, 0.45, dz), 0.42); keys[-1] = keys[-1] + ((0.46, 0.45, 0.44, 1), 0.38, 1.9)
            ap(fb + 5, (dx * 1.1, 0.5, dz), 0.0); keys[-1] = keys[-1] + ((0.40, 0.40, 0.40, 1), 0.3, 2.05)
            ash((home[0] + dx, home[1] + 0.45, home[2] + dz), fb - 2, SIZE * 1.9)
        elif PLAN == 2:  # 少し上・奥へ退いて留まり、「静かに」ごとに古いものから消える
            back = (rng.uniform(-0.3, 0.3), 3.0 + 1.6 * li, 1.25 + 0.4 * li + rng.uniform(-0.1, 0.1))
            t_out = (T_STOP1, T_STOP2, T_STOP3)[li]
            ap(fp + fade + 30, back, 0.5); ap(F(t_out), back, 0.5); ap(F(t_out) + 22, (back[0], back[1] + 0.6, back[2] + 0.2), 0.0)
        else:            # 字のそばで、その場で褪せる
            side = (0.0, 0.25, -SIZE * 0.55)
            ap(fp + fade + 20, side, 0.5); ap(fp + fade + 70, side, 0.0)
        return keys
    return g

def spill(amount):
    """サビ：歌われた字から新しく零れた色が、窓のまわりへ舞って消える"""
    def g(k, u, home, f0):
        fp, fade = peel(u)
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.8, 1.6) * amount
        d1 = (math.cos(a) * r * 0.6, rng.uniform(0.5, 2.0), math.sin(a) * r * 0.35 + 0.3)
        d2 = (math.cos(a) * r * 1.3, rng.uniform(2.0, 4.0), math.sin(a) * r * 0.7 + 0.9)
        return [(fp, (0, 0.05, 0), 0.0), (fp + fade, (d1[0] * 0.3, 0.3, d1[2] * 0.3), 0.7),
                (fp + fade + 24, d1, 0.55), (fp + fade + 60, d2, 0.0)]
    return g

# 11-23 2番Aメロ（fade2a）：1 番の「剥がれた彩り」（膜が膨らんで灰に散る）とは変えて、色は字にとどまったまま褪せる。
#   2A-1 あわく ひかる ららららら：歌われた字が淡い色（字ごとに違う）で光り、色の暈が字に添ったまま残る（落ちる前に静かに引く）
#   2A-2・2A-3：歌われた字の色の暈が、その場で灰に褪せて消える（膨らまない・灰の欠片なし）
#   2A-4 色褪せ×3：歌われる字そのものが語の淡い色に点き、歌ううちに灰へ褪せる。灰の字は浮いたまま残り、2B の手前で一緒に落ちる
#   乱数は 1 番の設定で描いたときと同じだけ使う（後の行＝2B 以降の字の並びを変えない）
FADE_PAL = [(1.0, 0.60, 0.72, 1), (0.55, 0.78, 1.0, 1), (0.76, 0.64, 1.0, 1), (0.55, 0.95, 0.76, 1), (1.0, 0.78, 0.45, 1)]
GREY = (0.46, 0.46, 0.48, 1)
def mixc(a, b, t): return tuple(a[i] * (1 - t) + b[i] * t for i in range(3)) + (1,)
def _arr_f(l, k, nb):
    """LY.place_line と同じ式で、k 番目の字が降りきるコマ"""
    us = [u for u in l['units'] if u.get('start')]; n = len(us); step = (2 if n <= 6 else 1) / clk.fps
    return F(max(min(u['start'] for u in us) - 0.3 - 0.45 - (n - 1) * step, nb) + k * step + 0.45)
def _word_drain(l, k):
    """語（3 字）の色が抜けるコマ (始め, 終わり)：語の最後の字を歌い出して 0.5 秒後から、最後の字の残りの 8 割（16 コマ以上）で灰へ"""
    us = [u for u in l['units'] if u.get('start')]; lu = us[min(len(us) - 1, 3 * (k // 3) + 2)]
    ds = F(lu['start'] + 0.5); return ds, ds + max(16, F((lu['end'] - lu['start'] - 0.5) * 0.8))
def fade2a(mode, li, l, nb):
    def g(k, u, home, f0):
        if mode == 'words': c = FADE_PAL[(k // 3) % 3]
        else: c = FADE_PAL[(k + 2 * li) % len(FADE_PAL)]
        fp = max(F(u['start']) - 1, _arr_f(l, k, nb) + 2); d0 = (0, 0.06, 0)
        r0 = 0.72 if mode != 'drain' else 0.65
        keys = [(fp, d0, 0.0, c, 0.9), (fp + 3, d0, r0, c, 0.9)]
        def ap(fr, d, r, col, e): keys.append((max(fr, keys[-1][0] + 1), d, r, col, e))
        if mode == 'glow':      # 残る：字が落ちる前に引く
            ap(f0 - 14, (0, 0.10, 0.02), 0.55, c, 0.8); ap(f0 - 2, (0, 0.12, 0.02), 0.0, mixc(c, GREY, 0.5), 0.4)
        elif mode == 'drain':   # その場で灰へ褪せて消える
            fe = min(f0 - 2, fp + 3 + 40)
            ap(fp + 3 + 8, d0, 0.6, c, 0.85); ap(fe - 10, (0, 0.10, 0.02), 0.32, GREY, 0.35); ap(fe, (0, 0.12, 0.02), 0.0, GREY, 0.3)
        else:                   # words：語を歌い終えるまで色を保ち、そこから灰へ抜ける（字そのものの褪せと一緒に）
            ds, de = _word_drain(l, k); dm = (ds + de) // 2
            ap(ds, d0, r0 * 0.9, c, 0.85); ap(dm, d0, 0.3, mixc(c, GREY, 0.6), 0.45); ap(de, (0, 0.08, 0.01), 0.0, GREY, 0.3)
        return keys
    return g
def recolor_2a(placed, mode, li, l):
    """字そのものの点灯の色を 2A 用に：LIT（琥珀）を字（語）の淡い色に。words は語を歌い終えると灰へ"""
    for k, (ob, m, u, home) in enumerate(placed):
        N = m.node_tree.nodes; cs, es = N['col'].outputs[0], N['emit'].outputs[0]
        c = FADE_PAL[(k // 3) % 3] if mode == 'words' else FADE_PAL[(k + 2 * li) % len(FADE_PAL)]
        lit = mixc(c, (1, 1, 1), 0.12)
        f_on = F(u['start']) - 1; f_pk = f_on + 2; f_off = max(F(u['end']), f_pk + 1)
        if mode == 'words':
            fade_ = int(max(6, min(16, (u['end'] - u['start']) * clk.fps * 0.9)))
            for so_ in (cs, es):
                for fr_ in (f_off, f_off + fade_):
                    try: so_.keyframe_delete('default_value', frame=fr_)
                    except RuntimeError: pass
            ds, de = _word_drain(l, k); ds = max(ds, f_pk + 1); de = max(de, ds + 8); dm = (ds + de) // 2
            for fr, col, e in ((f_pk, lit, 1.3), (ds, mixc(c, (1, 1, 1), 0.05), 1.0), (dm, mixc(c, GREY, 0.7), 0.6), (de, (0.38, 0.38, 0.40, 1), 0.45)):
                cs.default_value = col; cs.keyframe_insert('default_value', frame=fr); es.default_value = e; es.keyframe_insert('default_value', frame=fr)
        else:
            for fr in (f_pk, f_off):
                cs.default_value = lit; cs.keyframe_insert('default_value', frame=fr)
FADE2A = {'2A-1': ('glow', 0), '2A-2': ('drain', 1), '2A-3': ('drain', 2), '2A-4': ('words', 3)} if cfg.get('fade2a') else {}

ORDER = ['A2-1', 'A2-2', 'A2-3', 'A2-4', 'B1-1', 'B1-2', 'B2-1', 'B2-2', 'B2-3', 'S1-1', 'S1-2', 'S1-3', 'S1-4']
GH = {'A2-2': ghost_a2(0), 'A2-3': ghost_a2(1), 'A2-4': ghost_a2(2),
      'S1-1': spill(1.0), 'S1-2': spill(1.0), 'S1-3': spill(1.2), 'S1-4': spill(2.0)}
if PLAN == 1: GH.pop('A2-4')     # 案1 は「静かに」の字からは剥がさない（消えていく区間）
# 11-22 rng_keep：旧の lines.json（root からの相対）。字を直した行（「彩どり」→「彩り」）で乱数の消費が変わり、後の行の並びがずれるのを防ぐ
RNG_KEEP = {l['id']: l for l in json.load(open(cfg['root'] + '\\' + cfg['rng_keep'].replace('/', '\\'), encoding='utf-8'))} if cfg.get('rng_keep') else {}
# 11-22 全曲：cfg 'order'（1 番の行 id の並び。A1-x も可）と 'sub'（{1番の id: 差し替える行 id}、例 {"S1-1": "2S-1"}）で
#   2 番以降の行を 1 番の行の設定（ghost・win_shift・決め打ちの秒）のまま描く。決め打ちの秒は行ごとの歌い出し（t_exit は歌い終わり）の差だけずらす
ORDER = cfg.get('order', ORDER); SUB = cfg.get('sub', {})
def first_start(l): return min(u['start'] for u in l['units'] if u.get('start'))
def L_(lid): return lines[SUB.get(lid, lid)]
prev_end = None; G_KEEP = set()
for i, lid in enumerate(ORDER):
    l = L_(lid); e = last_end(l) + 0.05
    ds = first_start(l) - first_start(lines[lid]); de = last_end(l) - last_end(lines[lid])   # 差し替えなしなら 0
    nxt = L_(ORDER[i + 1]) if i + 1 < len(ORDER) else None
    t_exit = e if nxt is None else min(e, min(u['start'] for u in nxt['units'] if u.get('start')) - 0.4)
    if lid == 'S1-4': t_exit = 128.3 + de
    nb = (43.6 - first_start(lines['A2-1']) + first_start(l)) if prev_end is None else prev_end + 0.36
    if lid in ('B1-1', 'S1-1'): nb = max(nb, {'B1-1': 72.06, 'S1-1': 99.3}[lid] + ds)
    win = WIN
    if lid in cfg.get('win_shift', {}):   # 数値＝横ずらし、[横, 縦] ＝縦は画面半高に対する上下ずらし
        ws = cfg['win_shift'][lid]; dx, dz = (ws if isinstance(ws, list) else (ws, 0.0))
        win = (WIN[0] + dx * HW, WIN[1], WIN[2] + dz * HH)   # 顔の寄りでは視線の先へ
    st0 = rng.getstate()
    placed = LY.place_line(l, font, clk, rng, SIZE, win, t_exit, 'fall_each', name=SUB.get(lid, lid).replace('-', ''), not_before=nb, ghost=GH.get(lid))
    if SUB.get(lid, lid) in FADE2A:   # 11-23 fade2a：1 番の設定で置いた分の乱数の先（st1）を覚え、置き直してから st1 へ戻す
        st1 = rng.getstate(); mode_, li_ = FADE2A[SUB.get(lid, lid)]
        for ob_, *_ in placed: bpy.data.objects.remove(ob_)
        for ob_ in [o for o in bpy.data.objects if o.name.startswith(('g_', 'ash')) and (o.users_collection and o.users_collection[0].name == 'GHOST')]:
            if ob_.name not in G_KEEP: bpy.data.objects.remove(ob_)
        rng.setstate(st0)
        placed = LY.place_line(l, font, clk, rng, SIZE, win, t_exit, 'fall' if mode_ == 'words' else 'fall_each', name=SUB.get(lid, lid).replace('-', ''), not_before=nb, ghost=fade2a(mode_, li_, l, nb))
        recolor_2a(placed, mode_, li_, l)
        rng.setstate(st1)
    if FADE2A: G_KEEP.update(o.name for o in bpy.data.objects)
    if SUB.get(lid, lid) in cfg.get('hold_lines', []):   # 11-22 2A：落ちずに浮いたまま残す（落ちる・消えるキー＝位置・回転・hide_render の最後のキーを外す。乱数の並びは同じ）
        for ob_, *_ in placed:
            for fc_ in C.fcurves(ob_):
                if fc_.data_path in ('location', 'rotation_euler', 'hide_render') and len(fc_.keyframe_points) > 1:
                    fc_.keyframe_points.remove(fc_.keyframe_points[-1])
    if lid in RNG_KEEP and lid not in SUB and RNG_KEEP[lid]['units'] != l['units']:   # 11-22 rng_keep：字を直した行の後も乱数の並びを旧のままに（旧の行を空打ちして捨てる）
        rng.setstate(st0); before = set(bpy.data.objects)
        LY.place_line(RNG_KEEP[lid], font, clk, rng, SIZE, win, t_exit, 'fall_each', name='rk' + lid.replace('-', ''), not_before=nb, ghost=GH.get(lid))
        for ob in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(ob)
    if cfg.get('big_words') and lid in ('S1-1', 'S1-2'):   # 「歌えよ！」「語れよ！」だけ大きく出して鮮やかに消す（tools/big_words.py。渡さなければ今のまま）
        import big_words as BW
        for _o in bpy.data.objects: _o['_pre_big'] = 1
        if cfg.get('slam_layout'):     # 11-23 3S：叩きつけの字の置き場を差し替える（{行の頭の字: [[横, 縦, 大きさ, 傾き], …]}）。渡さなければ今のまま
            for _L in (BW.SLAM_LAYOUT, BW.SLAM_LAYOUT_R, BW.SLAM_LAYOUT_X): _L.update({k_: [tuple(x_) for x_ in v_] for k_, v_ in cfg['slam_layout'].items()})
        BW.apply(placed, cfg['big_words'], font, clk, SIZE, HW, HH, cfg.get('big_k'))
        for _o in bpy.data.objects:      # 叩きつけで作られた物（印の無い物）。名前・番地は消した行の字と重なることがあるので印で見分ける
            if '_pre_big' not in _o: _o['_big'] = 1
    prev_end = e

if cfg.get('keep_mat') or cfg.get('drop_mat'):   # 11-22 2A：行・字を選んで描く（字の材質名＝行名＋字の番号、例 2A40）。keep_mat＝それだけ残す／drop_mat＝それを消す
    for ob in list(scn.objects):
        if ob.type != 'MESH': continue
        mn = ob.data.materials[0].name.split('.')[0] if ob.data.materials and ob.data.materials[0] else ''
        if (cfg.get('keep_mat') and mn not in cfg['keep_mat']) or mn in cfg.get('drop_mat', []): bpy.data.objects.remove(ob)
if cfg.get('no_big'):       # 11-23 3S：行だけを描く（叩きつけの字＝big_words が作った物を消す）。叩きつけは only_big の回で別に描いて 2D で重ねる
    for ob in list(scn.objects):
        if ob.type in ('MESH', 'CURVE', 'FONT') and '_big' in ob: bpy.data.objects.remove(ob)
if cfg.get('only_big'):     # 11-23 2S v1：叩きつけの字（big_words が作った物）だけを描く（行は消す）
    for ob in list(scn.objects):
        if ob.type in ('MESH', 'CURVE', 'FONT') and '_big' not in ob: bpy.data.objects.remove(ob)
gcol = bpy.data.collections.get('GHOST')
for ob in list(scn.objects):
    if ob.type == 'CAMERA': continue
    is_g = gcol is not None and ob.name in gcol.objects
    if (LAYER == 'text') == is_g: bpy.data.objects.remove(ob)
C.render(cfg, clk)
