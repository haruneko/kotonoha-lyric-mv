"""Aメロ2（43.82〜71.47）の世界。三案の試作（docs/rest_plans_v1.md）。山はない（作者判断）。
cfg plan 1：奥に言葉がまばらに降る紺の空間。カメラはゆっくり後ろへ進み続け、「静かに」の終わりに止まる。
         2：奥（窓の後ろ）を言葉の雨がまばらに縦に流れ続ける。カメラ固定。雨は止まらない。
         3：空間なし（紺の余白だけ）。白から抜けるところだけ描く。
どちらも題字の終わりの白から、花吹雪が通り過ぎて紺へ戻る。"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
from mathutils import Vector
import bl_common as C, toon as T, motion as M, heap as HP, gust as GU, v3_world as W

PLAN = int(cfg.get('plan', 1))
scn, clk = C.new_scene(cfg)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
SIZE = W.SIZE; F = clk.f
T_OFF = cfg['t0'] - 1 / cfg['fps']
T_IN, T_END = 43.82, 72.1
SEC2A = cfg.get('sec2a', False)   # 11-23 2番Aメロ（142.1〜170.3）：同じ世界（雨の字、紺）を山なしで。白からの花吹雪は無し（間奏の山から溶かして入る＝合成側）。雨の乱数は別の種
if SEC2A: T_IN, T_END = cfg['t0'], cfg['t1'] + 0.5
key = W.key_light(scn)

c0 = Vector((0, 0, 0)); t0 = Vector((0, 30, -1.5))
rig, cam, tg = M.camera_rig(c0, t0, lens=32, shake=(0.12, 0.04, 0.04))
M.key_cam(rig, tg, 1, loc=c0, target=t0, interp='LINEAR')
V3 = cfg.get('v3', False)        # コンテ v3：カメラは止め（lab_entry.py と同じ位置）、奔流は 1 字ずつ。71.0 からの入りは lab_entry.py
if PLAN == 1 and V3:   # lab_entry.py と同じ止まった位置（そこへ 71.0 でつなぐ）
    cs, ts_ = Vector((0, -18, 0.45)), Vector((0, 12, -1.05))
    M.key_cam(rig, tg, 1, loc=cs, target=ts_, interp='LINEAR'); M.key_cam(rig, tg, F(T_END), loc=cs, target=ts_)
elif PLAN == 1:   # 後ろへ進み続ける（時は進む）→「静かに」の終わりに止まる
    M.key_cam(rig, tg, F(64.41), loc=c0 + Vector((0, -16, 0.4)), target=t0 + Vector((0, -16, 0.4)), interp='SINE', easing='EASE_OUT')
    M.key_cam(rig, tg, F(69.7), loc=c0 + Vector((0, -18, 0.45)), target=t0 + Vector((0, -18, 0.45)))
else:
    M.key_cam(rig, tg, F(T_END), loc=c0 + Vector((0.3, -0.5, 0)), target=t0)

# ---- 降る言葉（1 字ずつ、着地しない） ----
chars = sorted(set(''.join(C.HEAP_WORDS)) - {' '})
chars0 = list(chars)                                                    # 花吹雪（gust）の字は作者 OK のまま（v8：句の字を足しても変えない）
FRAGS = HP.load_frags(cfg['root']) if cfg.get('frags') else None       # 11-15：雨の粒を前の曲の歌詞のかけら（読む順、近くに並ぶ）に。大きさ・量・動きは今のまま
if FRAGS: chars = sorted(set(chars) | set(''.join(FRAGS)))
FV8 = cfg.get('frags') == 'v8'     # 11-16 直し 9：元の雨（乱数の並び・粒の数）はそのまま。粒の一部だけを句の頭にし、続きの字を降る向き（下・右下）へ置く
clib, csizes, _ = HP.word_lib(font, chars, SIZE, ext=0.05, res=2, name='charlib', light=W.LIGHT)
rng = random.Random(7 + PLAN + (500 if SEC2A else 0)); frng_ = random.Random(77)
if PLAN == 1: RATE, SPD, YR, XR, AMP = 7.0, 1.8, (8, 55), 22, 0.6
else:         RATE, SPD, YR, XR, AMP = 26.0, 4.2, (14, 45), 26, 0.08
pts = []; t = T_IN - 30.0 / SPD
while t < T_END:
    t += rng.expovariate(RATE)
    y = rng.uniform(*YR) - (16 if PLAN == 1 else 0) * rng.random()
    x = rng.uniform(-XR, XR) * (0.5 + y / YR[1])
    if PLAN == 2 and abs(x) < 4 and y < 22: continue          # 窓の真後ろの手前は空ける
    top = 9 + y * 0.32
    ch = rng.choice(chars0 if FV8 else chars)      # v8：元の字の一覧から引く（一覧の長さが変わると乱数の並びがずれるため）
    if FRAGS and not FV8:   # 1 粒のかわりに、かけらの字を読む順に近くへ（字ごとに少しずつ違う揺れ・高さ。量は字数でそろえる＝かけら 1 つで粒の数ぶん時間を進める）
        w_ = HP.frag_piece(frng_, FRAGS, 2, 4); sp_ = SIZE * 1.15
        for k_, c_ in enumerate(w_):
            pts.append(dict(land=(x + (k_ - (len(w_) - 1) / 2) * sp_ + frng_.gauss(0, 0.08), y + frng_.gauss(0, 0.15), -90.0), rot=(0, 0, 0),
                            s0=top + 90.0 + SPD * t + k_ * 0.18 + frng_.gauss(0, 0.12), spd=SPD, ts=t, gof=(0, 0, 0), sepv=(0, 0, 0), sxy=(0, 0, 0),
                            ph=rng.uniform(0, 6.28) if k_ == 0 else frng_.uniform(0, 6.28), fq=frng_.uniform(0.6, 1.2) if PLAN == 1 else 0.3,
                            turn=1 if (PLAN == 1 and frng_.random() < 0.3) else 0, scl=frng_.uniform(0.85, 1.15), amp=AMP, wid=chars.index(c_)))
        t += sum(rng.expovariate(RATE) for _ in range(len(w_) - 1))
        continue
    pts.append(dict(land=(x, y, -90.0), rot=(0, 0, 0), s0=top + 90.0 + SPD * t, spd=SPD, ts=t, gof=(0, 0, 0), sepv=(0, 0, 0), sxy=(0, 0, 0),
                    ph=rng.uniform(0, 6.28), fq=rng.uniform(0.6, 1.2) if PLAN == 1 else 0.3, turn=1 if (PLAN == 1 and rng.random() < 0.3) else 0,
                    scl=rng.uniform(0.85, 1.15), amp=AMP, wid=chars.index(ch)))
if FV8 and pts:
    # 見える粒の数は元のまま（句の続きの字を足したぶん、後の 1 字の粒を同じ数だけ抜く）。句に入る字は全体の 5 割以下、残りは 1 字の粒。
    # 句：字間 0.8〜1.5 字ぶん（不揃い）で、読む向き＝降る向き（真下〜右下 25°）。揺れは句の頭の位相から少しずつ遅れ（字間が呼吸し、行がたわむ）。
    # 傾き（揺れの振り子 ±20°）は字ごとに位相がずれるのでそろわない。同じ句は使わない
    pts.sort(key=lambda p_: p_['ts']); n_all = len(pts); out_, drop, used, n_ph = [], 0, set(), 0
    fr8 = random.Random(1916 + (500 if SEC2A else 0))
    for p_ in pts:
        if drop > 0: drop -= 1; continue
        if n_ph < 0.42 * n_all and fr8.random() < 0.20:
            for _ in range(20):
                w_ = HP.frag_piece(fr8, FRAGS, 2, 4)
                if w_ not in used: break
            used.add(w_); th = math.radians(fr8.uniform(0, 25)); dz = 0.0; dx = 0.0
            for k_, c_ in enumerate(w_):
                if k_: g_ = SIZE * fr8.uniform(0.8, 1.5); dz += g_ * math.cos(th); dx += g_ * math.sin(th)
                q_ = dict(p_, land=(p_['land'][0] + dx + fr8.gauss(0, 0.04), p_['land'][1] + fr8.gauss(0, 0.06), p_['land'][2]), s0=p_['s0'] - dz,
                          ph=p_['ph'] + 0.45 * k_ + fr8.gauss(0, 0.15), fq=p_['fq'] * (1 + fr8.gauss(0, 0.04)), scl=fr8.uniform(0.9, 1.1), wid=chars.index(c_))
                if k_: q_['turn'] = 0
                out_.append(q_)
            n_ph += len(w_); drop = len(w_) - 1
        else:
            out_.append(p_)
    print('LOG a2 v8 grains', n_all, '->', len(out_), 'in phrases', n_ph, flush=True)
    pts = out_
if PLAN == 3: pts = []                                    # 案3：空間なし（紺の余白だけ）
if pts: HP.build_fall(pts, clib, 'fall', t_off=T_OFF, cam=cam, env_d=0.001, kf_d=0.001, z_cut=-30)
print('LOG fall chars', len(pts), flush=True)

# ---- 白から：花吹雪が通り過ぎて紺へ ----
if SEC2A:
    T.finish(scn, key, rim_dir=(0.2, 0.9, 0.5), rim_energy=6, rim_amount=0.9)
else:
    scn.frame_set(F(T_IN)); bpy.context.view_layer.update()
    mw = cam.matrix_world; cpos = mw.translation.copy()
    fwd = -(mw.to_3x3() @ Vector((0, 0, 1))).normalized(); rt = (mw.to_3x3() @ Vector((1, 0, 0))).normalized(); up = rt.cross(fwd)
    glib, _, _ = HP.word_lib(font, ((chars0 if FV8 else chars) if V3 else HP.glyph_chunks(C.HEAP_WORDS, seed=5)), SIZE, ext=0.05, res=2, name='gustlib', glow_col=(1, 1, 1, 1), top=(0.92, 0.93, 0.98, 1))
    GU.build(glib, 2200, box_c=tuple(cpos + fwd * 10.0 - rt * 9.0 - up * 4.5), box_r=(6.0, 6.0, 4.0), direction=tuple((rt + up * 0.7).normalized()),
             t0=43.35, t1=44.15, v0=(16, 24), acc=(10, 22), rate_pow=1.0, glow=(42.5, 43.0, 2.6), swirl=1.6, t_off=T_OFF, name='gust_in')
    T.finish(scn, key, rim_dir=(0.2, 0.9, 0.5), rim_energy=6, rim_amount=0.9)
    W.exposure_keys(scn, [(1, 8.0), (F(T_IN), 8.0), (F(44.45), 0.0)], [(F(T_IN), 'EXPO', 'EASE_OUT')])
C.render(cfg, clk)
