"""[v61 11-26] scenes/ending_hg2_a1.py の写し（元は変えない）。足したのは cfg 'head_ramp'=[t0, len]（A1 の秒）だけ：
作者 11-26「そもそも字は降らねえ」→ 案に OK「ひとつ ふたつ は歌詞だけ、背景の灰の字は 零れゆく あたりから真下へ降り始め、A1 のように増える」。
  頭の流れ（一曲ずっと降っていたので頭から満ちていた）を、A1（11.8 から 2.6 秒で増える）と同じ形で t0 から増やす。
  乱数の並びは元のまま引き切ってから捨てる（後半の流れは元と同じ字・同じ位置。山の積もり方だけ頭の分わずかに変わる）。
--- 以下 元の説明 ---
[ending 11-25 hg2] 1A′（287〜312.4）＝「一曲ぶん降り積もった後の A1」。scenes/a1v3_c.py の写し（元は変えない）。絵コンテの静止画用。
時刻はすべて A1 の時刻で動かす（1A′ の秒 = A1 の秒 + 282.3529。A1R-1 の頭 283.8235 − A1-1 の頭 1.4706）。
A1 からの違い（それ以外は A1 のまま：カメラの道・流れの作り・字の大きさ・材質・光・床）：
  - 山：一曲ぶん。HH・HR を heap_k 倍（既定 1.2、字の大きさは同じ）。覆う字にサビの言葉（歌えよ・語れよ・抗え・足掻けよ・彩り・刹那）を語のまま混ぜる（作者 11-25「入れてみて」）。
  - 流れ：一曲ずっと降っていたので最初から満ちている（spawn0 から一定の量）。尽きる：ramp_dn（A1 の秒）で細り、306 ごろで新しい字は来なくなる（作者 11-25 ok の時刻）。
  - 突風・花吹雪・白は無し（1A′ は黒で閉じる。黒は 2D）。カメラの終わり（山の近く）は heap_k に合わせて伸ばす。
  - cfg 'stills'：1A′ の秒の一覧。その時刻の静止画 s_<秒>.png（RGB、紺の背景込み）と info.json（頂の画面位置）。
--- 以下 a1v3_c.py の元の説明 ---
Aメロ1 v3.2（0〜26.7、案B：りりせなし）：カットなしの 1 カメラ。
0〜15.59 上空の紺。奥を言葉が降る（はじめ少なく「ときを」の手前から増える）。歌詞は別に描いて重ねる（a1v3_lyrics.py）。
15.59 落ちていく言葉を追ってゆっくり下を向く → 19.12 の小節頭から加速して流れに沿って下へ潜り（山の全景は見せない）、22.65 の小節頭で
山の斜面すれすれに着く（クッション）。「ららららら」でピント送り（砂→読める言葉）。24.71「積み」から突風が起こり、カメラは
ゆっくり上がって引き、突風は「る」のあいだに強まり、「る」の終わり（30.07）に花吹雪が画面を埋めて白へ飛ぶ（短く）。白から題字へは a1v3_title3.py。"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
from mathutils import Vector
import bl_common as C, toon as T, motion as M, heap as HP, gust as GU, v3_world as W

scn, clk = C.new_scene(cfg)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
lines = {l['id']: l for l in json.load(open(cfg['root'] + r'\build\lines.json', encoding='utf-8'))}
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
rng = random.Random(11)
SIZE = W.SIZE
Z_L = 70.0                     # 歌詞の高さ（ずっと上空。最初は床が見えない）
VF = 2.6                       # 花びらの落ちる速さ
T_OFF = cfg['t0'] - 1 / cfg['fps']

# ---- 山。降る言葉は「歌い終えて落ちる歌詞」と「頂へ降り積もる流れ」の 1 系統（空の花びらの層は作者判断で外した） ----
OFF_S = 282.3529
HK = cfg.get('heap_k', 1.2)
W.HH, W.HR = 8.0 * HK, 17.0 * HK
SABI = cfg.get('sabi_words', ['歌えよ', '語れよ', '抗え', '足掻けよ', '彩り', '刹那'])
_gc = HP.glyph_chunks
HP.glyph_chunks = lambda words, *a, **k: _gc(words, *a, **k) + SABI * cfg.get('sabi_rep', 2)    # サビの言葉は語のまま（1〜3 字にばらさない）
hp, lib, sizes, heap = W.build_heap(font, n_cover=int(22000 * HK * HK), streams=[], t_off=T_OFF, vfall=VF)
HP.glyph_chunks = _gc
W.floor()
key = W.key_light(scn)

def on_heap(x, y, lift): return Vector((x, y, hp.height(x, y) + lift))
top = Vector((0, 0, hp.height(0, 0)))

# ---- カメラ（1 本、カットなし）----
c0 = Vector((0.0, -28.0, Z_L)); t0v = Vector((0.0, 0.0, Z_L - 0.5))
rig, cam, tg = M.camera_rig(c0, t0v, lens=32, shake=(0.12, 0.04, 0.04))
M.key_cam(rig, tg, 1, loc=c0, target=t0v, interp='LINEAR')                                  # 上空：ごくゆっくり沈み、少しずつ下を向く（寄らない）
M.key_cam(rig, tg, clk.f(21.84), loc=Vector((0.0, -30.0, 52.0)), target=Vector((0.0, 0.0, 40.0)), interp='SINE', easing='EASE_IN_OUT')   # 「砂のよう」まで寄らない
cu = Vector((-3.0 * HK, -24.0 * HK, 15.0 * HK)); tu = top + Vector((-1.0, 0, 3.0 * HK))                          # 「ららららら積み重な」でゆっくり降りて、山の近く（すれすれまでは寄らない）
M.key_cam(rig, tg, clk.f(26.18), loc=cu, target=tu, interp='LINEAR')
cl = cu; tl_ = tu
M.key_cam(rig, tg, clk.f(30.2), loc=cu + Vector((-1.2, -2.5, 1.5)) * HK, target=tu)              # 「る」のあいだ、わずかに引きながら突風へ
cu = cu + Vector((-1.2, -2.5, 1.5)) * HK

# ---- 頂へ降り積もる流れ：1 字ずつ、言葉ごとのゆるい塊で。カメラに乗る落下時計で、潜っても画面の中で常に降る ----
# （適用範囲：この流れと題字の裏だけ。突風・花吹雪の奔流は対象外。docs/a1_storyboard.md v3.9 の指摘）
VREL, KRIDE, H_SP, LAM = 3.4, 1.3, 11.0, 3.2
FPS = cfg['fps']; T0 = cfg['t0']; NF = scn.frame_end
zfc = [fc for fc in C.fcurves(rig) if fc.data_path == 'location' and fc.array_index == 2][0]
tt = [T0 + (f - 1) / FPS for f in range(1, NF + 1)]
cz = [zfc.evaluate(f) for f in range(1, NF + 1)]
Sv = [0.0] * NF; desc = 0.0
for i in range(NF):
    if i > 0: desc += max(0.0, cz[i - 1] - cz[i])
    Sv[i] = VREL * tt[i] + KRIDE * desc
Qv = [Sv[i] + cz[i] for i in range(NF)]
def interp(xs, ys, x):
    if x <= xs[0]: return ys[0] + (x - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0])
    if x >= xs[-1]: return ys[-1] + (x - xs[-1]) * (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if xs[m] <= x: lo = m
        else: hi = m
    u = (x - xs[lo]) / (xs[hi] - xs[lo]); return ys[lo] + u * (ys[hi] - ys[lo])
Q_of = lambda t_: interp(tt, Qv, t_); t_of_Q = lambda q: interp(Qv, tt, q); t_of_S = lambda s_: interp(Sv, tt, s_)
clk_ob = bpy.data.objects.new('fallclk', None); scn.collection.objects.link(clk_ob)
for i in range(NF):
    clk_ob.location.z = Sv[i]; clk_ob.keyframe_insert('location', index=2, frame=i + 1)
for fc in C.fcurves(clk_ob):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
chars = sorted(set(''.join(C.HEAP_WORDS)) - {' '})
FRAGS = HP.load_frags(cfg['root']) if cfg.get('frags') else None       # 11-15：降る砂粒を前の曲の歌詞のかけら（読む順）に。大きさ・量・動き・絞りは今のまま
if FRAGS:
    chars = sorted(set(chars) | set(''.join(FRAGS)))
    _r = random.Random(3); _old = sum(len(HP.char_groups(C.HEAP_WORDS, _r, 1)[0]) for _ in range(3000)) / 3000
    _new = sum(len(HP.frag_piece(_r, FRAGS)) for _ in range(3000)) / 3000
    if cfg.get('frags') != 'same':
        LAM = LAM * _old / _new; print('LOG frags avg', round(_old, 2), '->', round(_new, 2), 'LAM', round(LAM, 3), flush=True)
FRNG2 = random.Random(1916)      # frags='same'（v8、11-16 直し 10）：字の差し替え用の別の乱数（元の乱数の並びは崩さない）
clib, csizes, _ = HP.word_lib(font, chars, SIZE, ext=0.05, res=2, name='charlib', light=W.LIGHT)
cid = {ch: i for i, ch in enumerate(chars)}
frng = random.Random(91)
SP0 = cfg.get('spawn0', -40.0); LD0, LD1 = cfg.get('land_dn', (25.6, 28.1))     # 頂に着く量が細り始める／尽きる（A1 の秒。既定 = 307.95〜310.45）
q, qend = Q_of(SP0), Q_of(LD1); recs = []
while True:
    q += frng.expovariate(LAM)
    if q > qend: break
    ts_g = t_of_Q(q)
    u_ = frng.random()
    nx, ny = frng.gauss(0, 0.7), frng.gauss(0, 0.7)
    tl_g = t_of_S(Q_of(ts_g) + H_SP - hp.height(nx, ny))         # この塊が頂に着くおおよその時刻（A1 の秒）
    ramp = max(0.0, min(1.0, (LD1 - tl_g) / (LD1 - LD0)))           # 一曲ずっと降っていた → 着く量が細り、LD1 で尽きる（砂時計が空になる）
    if u_ > ramp: continue
    HRR = cfg.get('head_ramp')
    if HRR:
        hr = max(0.0, min(1.0, (ts_g - HRR[0]) / HRR[1])); hr = hr * hr * (3 - 2 * hr)
        drop_head = u_ > ramp * hr          # A1 と同じ増え方（乱数は下で引き切ってから捨てる）
    else: drop_head = False
    w0 = None
    if FRAGS and cfg.get('frags') == 'same':     # 元の 1 語を引いて（乱数の並びを保つ）、同じ字数の前の曲の歌詞のかけらに差し替える
        w0 = HP.char_groups(C.HEAP_WORDS, frng, 1)[0]; w = HP.frag_same(FRNG2, FRAGS, len(w0))
        if len(w) < len(w0): w = w + w0[len(w):]
    else:
        w = HP.frag_piece(frng, FRAGS) if FRAGS else HP.char_groups(C.HEAP_WORDS, frng, 1)[0]
    psi = frng.uniform(-0.5, 0.5); e_dir = (math.cos(psi), 0.3 * math.sin(psi), 0.12 * frng.gauss(0, 1))
    a = frng.uniform(0, 2 * math.pi); rho = math.sqrt(frng.random()); sxy = (math.cos(a) * rho, 0.6 * math.sin(a) * rho, 0.0)
    for k_, cp in enumerate(HP.char_params(w, frng, e_dir)):
        if w0: cp['ch0'] = w0[k_]            # 着地の計算（山の積もり方）は元の字の大きさで（山と流れの形を作者 OK の版と同じに保つ）
        ts_k = ts_g + cp['dts']; zl = hp.height(nx, ny)
        if not drop_head: recs.append((t_of_S(Q_of(ts_k) + H_SP + cp['dh'] - zl), ts_k, nx, ny, sxy, cp))
recs.sort(key=lambda r: r[0])
fpts = []
for tl, ts_k, nx, ny, sxy, cp in recs:
    p = hp.drop_word(nx + frng.gauss(0, 0.35), ny + frng.gauss(0, 0.35), csizes, tl, wid=cid[cp.get('ch0', cp['ch'])], sxy=sxy[:2])
    if p is None: continue
    s0 = Q_of(ts_k) + H_SP + cp['dh'] - p[2]
    fpts.append(dict(land=p[:3], rot=p[3], s0=s0, spd=1.0, ts=ts_k, gof=cp['gof'], sepv=cp['sepv'], sxy=sxy, ph=cp['ph'], fq=cp['fq'],
                     turn=cp['turn'], scl=cp['scl'], amp=cp['amp'], wid=cid[cp['ch']]))
HP.build_fall(fpts, clib, 'stream', t_off=T_OFF, clock=clk_ob, cam=cam, funnel=(1.0, 7.0))
print('LOG stream chars', len(fpts), flush=True)
cam.data.dof.use_dof = True; FD = cam.data.dof
def kd(fr, d, fs):
    FD.focus_distance = d; FD.keyframe_insert('focus_distance', frame=fr)
    FD.aperture_fstop = fs; FD.keyframe_insert('aperture_fstop', frame=fr)
kd(1, 40.0, 16.0); kd(clk.f(21.84), 40.0, 16.0)                       # 上空ではボケなし
kd(clk.f(26.18), (tu - cl).length, 2.4); kd(clk.f(30.2), (tu - cu).length, 2.0)

T.finish(scn, key, rim_dir=(0.2, 0.9, 0.5), rim_energy=6, rim_amount=0.9)
print('LOG stream last land (1A s)', round(max(r[0] for r in recs) + OFF_S, 2) if recs else None, 'n', len(fpts), flush=True)
from bpy_extras.object_utils import world_to_camera_view
if not cfg.get('stills'):        # 本番（11-25 夜）：A1 のコマ番号のまま連番（f_start〜frame_end）。f_k＝A1 の (k−1)/24 秒＝通しの番号 k+6776
    scn.frame_start = cfg.get('f_start', 1)
    if cfg.get('f_end'): scn.frame_end = cfg['f_end']
    C.render(cfg, clk); raise SystemExit
INFO = {}
for ts in cfg['stills']:
    fr = clk.f(ts - OFF_S)
    scn.frame_set(fr)                                     # 流れも山も時刻の式（GN）なので直接その番号へ
    bpy.context.view_layer.update()
    v = world_to_camera_view(scn, cam, top)
    INFO[ts] = dict(frame=fr, a1=round(ts - OFF_S, 3), peak=[round(v.x, 4), round(1 - v.y, 4), round(v.z, 2)])
    print('LOG still', ts, INFO[ts], flush=True)
    scn.render.filepath = cfg['frames'] + f'\\s_{ts:06.2f}.png'
    bpy.ops.render.render(write_still=True)
json.dump(dict(info=INFO, top=list(top), heap_k=HK, n_stream=len(fpts), last_land=(max(r[0] for r in recs) + OFF_S) if recs else None, lands=sorted(round(r[0] + OFF_S, 2) for r in recs)[-40:]), open(cfg['frames'] + '\\info.json', 'w'))
print('LOG end', flush=True)
