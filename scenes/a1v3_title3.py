"""題字（27.8〜43.82）：「る」のあいだ白く飛んでいた画面を、「る」の終わり（30.07）に言葉の花吹雪が通り過ぎると、紺の空間に題字がある（ページめくりの比喩）。
33.24 の小節頭で題字は左へ寄り、右に公式イラスト（2D で後から重ねる）と歌手名・クレジット。
背景の言葉は 1 字ずつ（言葉ごとのゆるい塊で）画面全体に万遍なく降り、題字・クレジットの裏では暗く沈む。40.29 からふたたび言葉の花吹雪が吹き込み、43.82（Aメロ2）の手前で白へ飛ぶ。"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
from mathutils import Vector
import bl_common as C, toon as T, motion as M, heap as HP, gust as GU, v3_world as W

TITLE_1 = '言の葉'
scn, clk = C.new_scene(cfg)
TITLE_2 = cfg.get('subtitle', '歌声は刹那を寿ぐ')   # 11-21 作者：「彩りは澄み刹那を寿ぐ」に（cfg subtitle / sub_size で差し替え。既定は旧のまま）
SUB_SIZE = cfg.get('sub_size', 0.44)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
T_OFF = cfg['t0'] - 1 / cfg['fps']
rng = random.Random(9)
cam = C.camera((0, -12.0, 0.0), (90, 0, 0), lens=35)

# 題字（中央やや上）
TITLE_COL = (0.95, 0.93, 0.88, 1)
title = bpy.data.objects.new('title', None); scn.collection.objects.link(title)
tm = []
# 11-22 cfg sub_steps：[[句, 秒], …]。句ごとにその時刻から出す。
# cfg title_fall（11-22 作者「題字も降らせるか。それで順々に出す…下に落とさなくていい、ただしふわふわ浮かす」）：
#   題字「言の葉」も字幕も 1 字ずつ上の縁の外から降りてきて、所定の位置で止まり（落ちきらない）、あとはふわふわ浮く。回さない。
#   title_fall = {"t0": 題字の降り始め, "dt": 字の間隔, "fall": 降りる秒, "sub_dt": 字幕の字の間隔}
STEPS = cfg.get('sub_steps'); FALL = cfg.get('title_fall')
def glyph_row(text, size, z, t_list, rng_):
    obs = []
    for ch, ts in zip(text, t_list):
        ob = C.text_mesh(ch, font, size=size, loc=(0, 0, z), extrude=size * 0.06, bevel=0); bpy.context.view_layer.update()
        obs.append([ob, ob.dimensions.x, ch, ts])
    adv = [max(w, size * 0.55) for _, w, _, _ in obs]; gap = size * 0.08
    tot = sum(adv) + gap * (len(obs) - 1); x = -tot / 2
    for (ob, w, ch, ts), a_ in zip(obs, adv):
        ob.location.x = x + a_ / 2; x += a_ + gap
        m = T.text_material('tf_' + ch + str(len(tm)), TITLE_COL, 1.25); rv = m.node_tree.nodes['reveal'].outputs[0]
        ob.data.materials.append(m); T.glyph_hull(ob, 0.014); ob.parent = title; tm.append(m)
        X0, Z0 = ob.location.x, z; fps = cfg['fps']; f0 = max(1, clk.f(ts)); nf = round((FALL['fall'] if size > 1 else FALL.get('sub_fall', FALL['fall'])) * fps)
        ph = rng_.uniform(0, 6.28); ph2 = rng_.uniform(0, 6.28); sw = rng_.uniform(0.10, 0.18) * size / 0.44 * (0.5 if size > 1 else 1)
        H0 = 3.4 - z + size if size > 1 else FALL.get('sub_h', 0.45)          # 題字は上の縁の外から。字幕は題字の下の空きの中を短く（題字を横切らない）
        f_end = clk.f(43.82) + 2
        for f in range(f0, f_end + 1, 2):
            u = (f - f0) / nf
            if u < 1:
                e = 1 - (1 - u) ** 3                                       # 降りて、ゆっくり止まる
                dz = H0 * (1 - e); dx = sw * math.sin(ph + u * 5.0) * (1 - e)   # 揺れは止まるにつれて消える（回さない）
            else: dz = dx = 0.0
            tt = (f - f0) / fps
            bob = min(1.0, max(0.0, u)) * (0.035 * size / 0.44 * (0.6 if size > 1 else 1)) * math.sin(ph2 + tt * 2 * math.pi / 3.6)
            bx = min(1.0, max(0.0, u)) * 0.012 * math.sin(ph + tt * 2 * math.pi / 5.1)
            ob.location = (X0 + dx + bx, 0, Z0 + dz + bob); ob.keyframe_insert('location', frame=f)
        rv.default_value = 0; rv.keyframe_insert('default_value', frame=f0); rv.default_value = 1; rv.keyframe_insert('default_value', frame=f0 + round((0.5 if size > 1 else 0.8) * fps))
        for o_ in [ob] + list(ob.children):
            o_.hide_render = True; o_.keyframe_insert('hide_render', frame=1)
            o_.hide_render = False; o_.keyframe_insert('hide_render', frame=f0)
    return obs
if FALL:
    frng = random.Random(41)
    glyph_row(TITLE_1, 1.25, 0.85, [FALL['t0'] + i * FALL['dt'] for i in range(len(TITLE_1))], frng)
    txt = ''.join(p for p, _ in STEPS); tl = [t + i * FALL['sub_dt'] for p, t in STEPS for i in range(len(p))]
    glyph_row(txt, SUB_SIZE, -0.30, tl, frng)
else:
  for body, size, z in ((TITLE_1, 1.25, 0.85),) + (() if STEPS else ((TITLE_2, SUB_SIZE, -0.30),)):
    ob = C.text_mesh(body, font, size=size, loc=(0, 0, z), extrude=size * 0.06, bevel=0)
    m = T.text_material('t_' + body, TITLE_COL, 1.25); m.node_tree.nodes['reveal'].outputs[0].default_value = 1
    ob.data.materials.append(m); T.glyph_hull(ob, 0.014); ob.parent = title; tm.append(m)
if STEPS and not FALL:
    parts = []
    for i, (body, ts) in enumerate(STEPS):
        ob = C.text_mesh(body, font, size=SUB_SIZE, loc=(0, 0, -0.30), extrude=SUB_SIZE * 0.06, bevel=0); bpy.context.view_layer.update()
        parts.append((ob, ob.dimensions.x, body, ts))
    gap = SUB_SIZE * 0.06; tot = sum(w for _, w, _, _ in parts) + gap * (len(parts) - 1); x = -tot / 2
    for ob, w, body, ts in parts:
        ob.location.x = x + w / 2; x += w + gap
        m = T.text_material('ts_' + body, TITLE_COL, 1.25); rv = m.node_tree.nodes['reveal'].outputs[0]
        ob.data.materials.append(m); T.glyph_hull(ob, 0.014); ob.parent = title; tm.append(m)
        f0 = max(1, clk.f(ts)); f1 = f0 + round(0.6 * cfg['fps'])
        rv.default_value = 0; rv.keyframe_insert('default_value', frame=f0); rv.default_value = 1; rv.keyframe_insert('default_value', frame=f1)
        ob.location.z = -0.38; ob.keyframe_insert('location', index=2, frame=f0); ob.location.z = -0.30; ob.keyframe_insert('location', index=2, frame=f1)
        M.key_ease(ob, f1, 'SINE', 'EASE_OUT')
        for o_ in [ob] + list(ob.children):            # 出る前は描かない（reveal 0 でも縁の暗い影が透けるため）
            o_.hide_render = True; o_.keyframe_insert('hide_render', frame=1)
            o_.hide_render = False; o_.keyframe_insert('hide_render', frame=f0)
        print('LOG sub_step', body, ts, f0, flush=True)
title.location = (0, 0.5, 0); title.keyframe_insert('location', frame=1)
title.location = (0, 0.0, 0); title.keyframe_insert('location', frame=clk.f(32.9))   # じわ寄り
# cfg title_center：33.24 で左へ寄らず中央に残る（すくう手を画面の真ん中に重ねる版）。title_dz で少し上へ
TC = cfg.get('title_center', False); TDZ = cfg.get('title_dz', 0.0)
title.location = (0, 0.0, TDZ) if TC else (-2.35, 0.0, 0.25); title.keyframe_insert('location', frame=clk.f(33.24) + 14)   # 小節頭で左へ（右にイラスト）
title.keyframe_insert('location', frame=clk.f(40.29))
title.location = (0, -0.6, TDZ + 0.05) if TC else (-2.6, -0.6, 0.3); title.keyframe_insert('location', frame=clk.f(43.82))   # 花吹雪の中でわずかに寄る
M.key_ease(title, 1, 'EXPO', 'EASE_OUT'); M.key_ease(title, clk.f(32.9), 'EXPO', 'EASE_OUT'); M.key_ease(title, clk.f(40.29), 'SINE', 'EASE_IN_OUT')
C.drift(title, loc_amp=0.02, rot_amp=0.01, period_frames=90, seed=0.3)

# 背景：イントロのあいだずっと、題字の奥を言葉が 1 字ずつ（言葉ごとのゆるい塊で）ひらひら降り続ける。
# 画面全体に万遍なく（列×時間のジッター格子）。題字・クレジットの裏では消さずに暗く沈める（画面座標の楕円）。
words_t = [w for w in C.HEAP_WORDS if '言' not in w]
FRAGS_T = [f for f in HP.load_frags(cfg['root']) if '言' not in f] if cfg.get('frags') else None   # 11-15：前の曲の歌詞のかけら（読む順）。大きさ・量・動きは今のまま
chars_t = sorted((set(''.join(words_t)) | (set(''.join(FRAGS_T)) if FRAGS_T else set())) - {' '})
plib, psizes, pmat = HP.word_lib(font, chars_t, 0.62, ext=0.05, res=2, name='petal_t', air_tint=(0.36, 0.40, 0.56))
pid = {ch: i for i, ch in enumerate(chars_t)}
# 題字とクレジットの裏を暗くする楕円（Window 座標）。中心・半径にキー
nt = pmat.node_tree; Nn = nt.nodes; Lk = nt.links
em = [n for n in Nn if n.bl_idname == 'ShaderNodeEmission'][0]; src = em.inputs['Color'].links[0].from_socket
tc = Nn.new('ShaderNodeTexCoord'); sepw = Nn.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Window'], sepw.inputs[0])
vals = {}
for nm in ('cx', 'cy', 'rx', 'ry'):
    v = Nn.new('ShaderNodeValue'); v.name = nm; vals[nm] = v
def mth(op, a_, b_):
    n = Nn.new('ShaderNodeMath'); n.operation = op
    for i, x in enumerate((a_, b_)):
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: Lk.new(x, n.inputs[i])
    return n.outputs[0]
ex = mth('DIVIDE', mth('SUBTRACT', sepw.outputs['X'], vals['cx'].outputs[0]), vals['rx'].outputs[0])
ey = mth('DIVIDE', mth('SUBTRACT', sepw.outputs['Y'], vals['cy'].outputs[0]), vals['ry'].outputs[0])
r2 = mth('ADD', mth('MULTIPLY', ex, ex), mth('MULTIPLY', ey, ey))
mr = Nn.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; Lk.new(r2, mr.inputs['Value'])
mr.inputs['From Min'].default_value = 0.84; mr.inputs['From Max'].default_value = 1.18; mr.inputs['To Min'].default_value = 0.55; mr.inputs['To Max'].default_value = 1.0
mul = Nn.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
Lk.new(src, mul.inputs['A']); Lk.new(mr.outputs['Result'], mul.inputs['B']); Lk.new(mul.outputs['Result'], em.inputs['Color'])
for fr, (cx, cy, rx, ry) in ((1, (0.5, 0.60, 0.36, 0.20)), (clk.f(33.24), (0.5, 0.60, 0.36, 0.20)), (clk.f(33.24) + 14, (0.5, 0.60 + TDZ * 0.14, 0.36, 0.22) if TC else (0.31, 0.55, 0.26, 0.40))):
    for nm, v in zip(('cx', 'cy', 'rx', 'ry'), (cx, cy, rx, ry)):
        vals[nm].outputs[0].default_value = v; vals[nm].outputs[0].keyframe_insert('default_value', frame=fr)
VP = 1.6; ZL = -40.0
prng = random.Random(21); fpts = []
NCOL, DT = 11, 2.2
if FRAGS_T:     # 字の数をそろえる：かけらの平均字数の比で間隔を延ばす
    _r = random.Random(3); _o = sum(len(HP.char_groups(words_t, _r, 1)[0]) for _ in range(3000)) / 3000; _n = sum(len(HP.frag_piece(_r, FRAGS_T)) for _ in range(3000)) / 3000
    DT = DT * _n / _o; print('LOG title frags', round(_o, 2), round(_n, 2), 'DT', round(DT, 3), flush=True)
for col in range(NCOL):
    t_top = 18.0 + ((col * 0.618) % 1.0) * DT
    while t_top < 44.0:
        u = -1.1 + (col + 0.5 + prng.uniform(-0.35, 0.35)) * 2.2 / NCOL
        tg = t_top + prng.uniform(-0.6, 0.6)
        py = prng.uniform(13.0, 21.0); dist = py + 12.0
        hh = dist * 10.125 / 35; hw = dist * 18 / 35
        w = HP.frag_piece(prng, FRAGS_T) if FRAGS_T else HP.char_groups(words_t, prng, 1)[0]
        psi = prng.uniform(-0.5, 0.5); e_dir = (math.cos(psi), 0.3 * math.sin(psi), 0.12 * prng.gauss(0, 1))
        for cp in HP.char_params(w, prng, e_dir):
            spd = 1.0 + prng.gauss(0, 0.05); ts_k = tg + cp['dts']
            ztop = hh + 1.5 + cp['dh']
            s0 = spd * VP * ts_k + (ztop - ZL)
            fpts.append(dict(land=(u * hw, py, ZL), rot=(1.5708, 0, 0), s0=s0, spd=spd * VP, ts=ts_k, gof=cp['gof'], sepv=cp['sepv'],
                             sxy=(0, 0, 0), ph=cp['ph'], fq=cp['fq'], turn=cp['turn'], scl=cp['scl'], amp=cp['amp'], wid=pid[cp['ch']]))
        t_top += DT
HP.build_fall(fpts, plib, 'petals_t', t_off=T_OFF, clock=None, cam=None, env_d=0.001, kf_d=0.001, z_cut=-14.0)
print('LOG title chars', len(fpts), flush=True)

# 花吹雪：33.24 には画面を埋めていて、34.3 までに右上へ通り過ぎる
glib, _, _ = HP.word_lib(font, HP.glyph_chunks(C.HEAP_WORDS, seed=5), 0.62, ext=0.05, res=2, name='gustlib', glow_col=(1, 1, 1, 1), top=(0.62, 0.64, 0.72, 1))
gdir = Vector((1.0, 0.0, 0.7)).normalized()
GU.build(glib, cfg.get('n_surge', 2200), box_c=(-9.0, -2.0, -4.5), box_r=(6.0, 6.0, 4.0), direction=tuple(gdir),
         t0=29.75, t1=30.55, v0=(16, 24), acc=(10, 22), rate_pow=1.0, glow=(29.0, 29.5, 2.6), swirl=1.6, t_off=T_OFF, name='gust_t')

sun = bpy.data.lights.new('key', 'SUN'); sun.energy = T.KEY_E; sun.angle = math.radians(8)
key = bpy.data.objects.new('key', sun); scn.collection.objects.link(key); key.rotation_euler = (math.radians(50), 0, math.radians(-30))
T.finish(scn, key, rim_energy=0)
# 終わり：40.29 から花吹雪が吹き込み（控えめ→画面を埋める）、43.5 で白へ。Aメロ2 は白から始まる
GU.build(glib, 600, box_c=(-11.0, 6.0, -5.0), box_r=(6.0, 8.0, 3.5), direction=tuple(gdir), t0=40.3, t1=42.2, v0=(8, 14), acc=(4, 10),
         rate_pow=1.5, glow=(41.5, 43.4, 1.4), swirl=1.4, t_off=T_OFF, name='gust_e1')
GU.build(glib, 2400, box_c=(-9.0, -2.0, -4.5), box_r=(6.0, 6.0, 4.0), direction=tuple(gdir), t0=42.1, t1=43.7, v0=(16, 24), acc=(12, 26),
         rate_pow=1.2, glow=(42.4, 43.4, 2.6), swirl=1.7, t_off=T_OFF, name='gust_e2')
W.exposure_keys(scn, [(1, 8.0), (clk.f(30.2), 8.0), (clk.f(30.75), 0.0), (clk.f(42.6), 0.0), (clk.f(43.1), 0.9), (clk.f(43.5), 8.0)],
                [(clk.f(30.2), 'EXPO', 'EASE_OUT'), (clk.f(42.6), 'QUAD', 'EASE_IN'), (clk.f(43.1), 'EXPO', 'EASE_IN')])
C.render(cfg, clk)
