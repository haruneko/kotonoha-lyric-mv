"""間奏（128.5〜143.65）v2：Aメロ1 の砂時計の世界にもどる。scenes/a1v3_c.py の山（v3_world.build_heap）と
「頂へ降り積もる流れ」（1 字ずつ・言葉ごとのゆるい塊・漏斗）をそのまま使い、歌詞・突風・白飛びは外す。
サビ「彩どりが ららららららら」の後なので色は抜けて（字と山の地肌を彩度 SAT まで落とす。紺の背景と遠景の溶け込みは元のまま）、
静かに言葉が頂へ降り続ける。カメラは A1 の「らららららららららら」付近の構図（山の斜め上から頂を見る）から、
ごくゆっくり降りながら少し回り込む。両端は落ち着いたまま（前後のクロスフェードは pa_compose 側）。
cfg 追加キー（EXTRA）：sat（彩度、既定 0.22）, lam（流れの密度、既定 2.4）, h_sp（生まれる高さ、既定 18）, clump（4 で v6：細い砂時計の流れ＋少しの読める断片、small_sp/big/gsz、1 でゆるい房：v3、2 で前の曲の歌詞の断片：v4、3 で同じ断片を花びらのゆるいまとまりで：v5）, gsz（v5 の空中の字の大きさ倍率）, big（gsz 倍にする断片の割合）, lyr_sp（v4 の字間）, funnel（漏斗 r0,r1、既定 [1,7]）, samples"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
from mathutils import Vector
import bl_common as C, toon as T, motion as M, heap as HP, v3_world as W

scn, clk = C.new_scene(cfg)
if cfg.get('haze'):   # plan_v7 §7 2 回目の直し 14：冒頭 26.5 秒の霞と青い階調（画の上・左ほど明るい紺）を背景に。haze＝[上の色, 下の色]（線形 RGB）、haze_x＝左の明るさの足し
    _hz = cfg['haze'] if isinstance(cfg['haze'], list) else [[0.011, 0.015, 0.040], [0.0037, 0.0043, 0.013]]
    wn = scn.world.node_tree.nodes; wl = scn.world.node_tree.links; bgn = wn['Background']
    tc = wn.new('ShaderNodeTexCoord'); sp = wn.new('ShaderNodeSeparateXYZ'); wl.new(tc.outputs['Window'], sp.inputs[0])
    mx = wn.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = -cfg.get('haze_x', 0.35); wl.new(sp.outputs['X'], mx.inputs[0])
    ad = wn.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.use_clamp = True; wl.new(sp.outputs['Y'], ad.inputs[0]); wl.new(mx.outputs[0], ad.inputs[1])
    ad2 = wn.new('ShaderNodeMath'); ad2.operation = 'ADD'; ad2.use_clamp = True; ad2.inputs[1].default_value = cfg.get('haze_x', 0.35) * 0.5; wl.new(ad.outputs[0], ad2.inputs[0])
    mc = wn.new('ShaderNodeMix'); mc.data_type = 'RGBA'
    mc.inputs['A'].default_value = tuple(_hz[1]) + (1,); mc.inputs['B'].default_value = tuple(_hz[0]) + (1,)
    wl.new(ad2.outputs[0], mc.inputs['Factor']); wl.new(mc.outputs['Result'], bgn.inputs['Color'])
scn.eevee.taa_render_samples = cfg.get('samples', 16)
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
SIZE = W.SIZE
VF = 2.6
FPS = cfg['fps']; T0 = cfg['t0']; T1 = cfg['t1']; NF = scn.frame_end
T_OFF = T0 - 1 / FPS
SAT = cfg.get('sat', 0.22)

# ---- 山（A1 と同じ堆積モデル・同じ seed）----
MOUND_W = None
if cfg.get('mound_frags'):   # 11-26 間奏1 v61i（作者 11-15「裏の言葉の山は昔の歌詞にしなさい」）：山の肌を前の曲の歌詞の句（3〜6 字の切れ端）で作る。A1 は渡さないので変わらない
    _mr = random.Random(cfg.get('mound_seed', 31)); MOUND_W = []; _seen = set()
    for _l in open(cfg['mound_frags'] if cfg['mound_frags'] != 1 else cfg['root'] + r'\assets\past_lyric_phrases.txt', encoding='utf-8'):
        _l = _l.strip()
        if not _l or _l.startswith('#') or any(c.isascii() and c.isalnum() for c in _l): continue
        _i = 0
        while _i < len(_l):
            _n = _mr.randint(3, 6); _c = _l[_i:_i + _n].strip(' 　'); _i += _n
            if len(_c) >= 2 and _c not in _seen: _seen.add(_c); MOUND_W.append(_c)
    print('LOG mound words', len(MOUND_W), MOUND_W[:8], flush=True)
hp, lib, sizes, heap = W.build_heap(font, streams=[], t_off=T_OFF, vfall=VF, lib_words=MOUND_W)
W.floor()
key = W.key_light(scn)
top = Vector((0, 0, hp.height(0, 0)))

# ---- カメラ：A1「らららららららららら」の構図（cu=(-3,-24,15)、頂の少し上を見る）の近くで、ゆっくり降りて少し回り込む ----
def orbit(az_deg, dist, z):
    a = math.radians(az_deg); return Vector((dist * math.sin(a), -dist * math.cos(a), z))
c0 = orbit(-4.0, 27.0, 19.5); t0v = top + Vector((-0.5, 0, 6.0))      # 入り：やや高く、頂へ集まる漏斗を見せる
c1 = orbit(-10.0, 25.0, 16.0); t1v = top + Vector((-1.0, 0, 3.6))     # 終わり：A1 の構図の近く
PRE = cfg.get('pre', 9.0)   # 流れを前もって流しておく秒（h_sp を上げて空の高くから降らせるときは長く）
if cfg.get('cam_tilt'):
    # 11-26 間奏1 v61i（作者の決定 docs/il1_author_notes.md）：v9 の引きの位置（cam_v7 k・end_a1 と同じ c0）から動かさず、首振り（ティルト）だけ。
    # cam_tilt＝[[秒, 仰角（度）| "w"（引きの向き＝v9 の入りの注視点）, 補間, ease], …]。寄りはしない（作者「寄らない。引きだけで通す」）
    cu = Vector((-3.0, -24.0, 15.0)); tu = top + Vector((-1.0, 0, 3.0)); kk = cfg.get('cam_v7_k', 2.2)
    c1_ = cu + Vector((-1.2, -2.5, 1.5)) * ((26.5 - 26.18) / (30.2 - 26.18))
    c0 = tu + (c1_ - tu) * kk; t0v = tu + Vector((0, 0, cfg.get('cam_v7_dz', 1.5)))
    _d0 = t0v - c0; _az = math.atan2(_d0.x, _d0.y); _pw = math.degrees(math.atan2(_d0.z, Vector((_d0.x, _d0.y, 0)).length)); _dd = _d0.length
    def _tg(p_):
        p_ = math.radians(_pw if p_ == 'w' else p_); return c0 + _dd * Vector((math.sin(_az) * math.cos(p_), math.cos(_az) * math.cos(p_), math.sin(p_)))
    _ks = cfg['cam_tilt']
    rig, cam, tg = M.camera_rig(c0, _tg(_ks[0][1]), lens=32, shake=tuple(cfg.get('shake', (0.06, 0.02, 0.02))))
    for _k in _ks:
        M.key_cam(rig, tg, clk.f(_k[0]), loc=c0, target=_tg(_k[1]), interp=(_k[2] if len(_k) > 2 else 'SINE'), easing=(_k[3] if len(_k) > 3 else 'EASE_IN_OUT'))
    c1, t1v = c0.copy(), t0v.copy()
    print('LOG cam_tilt c0', [round(x, 2) for x in c0], 'wide pitch', round(_pw, 2), 'az', round(math.degrees(_az), 2), flush=True)
elif cfg.get('cam_v7'):
    # docs/plan_v7.md §7（Claude 案）：冒頭 24〜29 秒の山の画角（a1v3_c.py の cu・tu）より引いた所から、ごくゆっくり頂へ寄り、
    # cam_v7_t（既定 141.0、最後の句の着地）で冒頭の画角に寄り切って止まる。引きは同じ視線の上で cam_v7_k 倍（既定 1.6）の距離
    cu = Vector((-3.0, -24.0, 15.0)); tu = top + Vector((-1.0, 0, 3.0)); kk = cfg.get('cam_v7_k', 1.6)
    c0 = tu + (cu - tu) * kk; t0v = tu + Vector((0, 0, cfg.get('cam_v7_dz', 1.5))); c1 = cu; t1v = tu + Vector((0, 0, cfg.get('cam_v7_dz1', 0.0)))   # dz1：終わりの注視点の上下（頂の縦位置）
    if cfg.get('end_a1'):   # v8（11-16 直し 8）：終わりの画は a1v3_c の 26.5 秒のカメラと同じ値（26.18 の cu から 30.2 の cu+(−1.2,−2.5,1.5) へ直線、26.5 はその 0.0796）
        c1 = cu + Vector((-1.2, -2.5, 1.5)) * ((26.5 - 26.18) / (30.2 - 26.18)); t1v = tu.copy()
        c0 = tu + (c1 - tu) * kk
    rig, cam, tg = M.camera_rig(c0, t0v, lens=32, shake=(0.06, 0.02, 0.02))
    M.key_cam(rig, tg, 1, loc=c0, target=t0v, interp='SINE', easing='EASE_IN_OUT')
    M.key_cam(rig, tg, clk.f(cfg.get('cam_v7_t', 141.0)), loc=c1, target=t1v, interp='SINE', easing='EASE_IN_OUT')
    if not cfg.get('cam_keys'): M.key_cam(rig, tg, NF, loc=c1, target=t1v, interp='CONSTANT')
elif not cfg.get('cam_keys'):
    rig, cam, tg = M.camera_rig(c0, t0v, lens=32, shake=(0.06, 0.02, 0.02))
    M.key_cam(rig, tg, 1, loc=c0, target=t0v, interp='SINE', easing='EASE_IN_OUT')
    M.key_cam(rig, tg, NF, loc=c1, target=t1v, interp='SINE', easing='EASE_IN_OUT')
# 11-22（2A・間奏 2 回目）：cam_keys＝[{t, tgt:[x,y,z] | tgt_s:[x,y,dz]（山の表面＋dz）| at:'c1'（v7 の終わりの画）, cam:[x,y,z] | rel:[az°,el°,距離]（注視点から。az は −Y から +X 向き）,
#   ip:'SINE'|'LINEAR'|'CONSTANT'（このキーから次のキーまでの補間。CONSTANT の次のキーでカットになる）, ease, fstop, lens}]。cam_v7 と一緒なら 141.0 までのキーはそのまま
CAMK = []
if cfg.get('cam_keys'):
    def _kpos(k):
        if k.get('at') == 'c1': return c1.copy(), t1v.copy()
        if 'tgt_s' in k: sx_, sy_, dz_ = k['tgt_s']; tg_ = Vector((sx_, sy_, hp.height(sx_, sy_) + dz_))
        else: tg_ = Vector(k['tgt'])
        if 'cam' in k: return Vector(k['cam']), tg_
        az_, el_, d_ = (math.radians(k['rel'][0]), math.radians(k['rel'][1]), k['rel'][2])
        return tg_ + d_ * Vector((math.sin(az_) * math.cos(el_), -math.cos(az_) * math.cos(el_), math.sin(el_))), tg_
    _k0 = _kpos(cfg['cam_keys'][0])
    if not cfg.get('cam_v7'):
        rig, cam, tg = M.camera_rig(_k0[0], _k0[1], lens=32, shake=tuple(cfg.get('shake', (0.06, 0.02, 0.02))))
    for k in cfg['cam_keys']:
        lc_, tg_ = _kpos(k); f_ = clk.f(k['t'])
        M.key_cam(rig, tg, f_, loc=lc_, target=tg_, interp=k.get('ip', 'SINE'), easing=k.get('ease', 'EASE_IN_OUT'))
        if 'lens' in k: cam.data.lens = k['lens']; cam.data.keyframe_insert('lens', frame=f_)
        CAMK.append((f_, lc_, tg_, k.get('fstop', 2.6), k.get('ip', 'SINE'), k.get('ease', 'EASE_IN_OUT')))
        print('LOG camkey', k['t'], [round(x, 2) for x in lc_], [round(x, 2) for x in tg_], flush=True)

# ---- 頂へ降り積もる流れ（a1v3_c.py と同じ作り。カメラに乗る落下時計）----
VREL, KRIDE, H_SP, LAM = 3.4, 1.3, cfg.get('h_sp', 18.0), cfg.get('lam', 2.4)   # H_SP：カメラより上で生まれる（画面の外から降りてくる）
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
FRAGS = []
if cfg.get('clump', 0) in (2, 3, 4):   # 降らせる歌詞の断片：assets/past_lyric_phrases.txt（作者の前の曲の歌詞。1 行 1 断片。cfg 'frags' で別ファイル）。なければこの曲の lines.json から
  import os
  fp = cfg.get('frags', cfg['root'] + r'\assets\past_lyric_phrases.txt')
  if os.path.exists(fp):
    FRAGS = [x.strip() for x in open(fp, encoding='utf-8') if x.strip() and not x.lstrip().startswith('#')]
  else:
    for l in json.load(open(cfg['root'] + r'\build\lines.json', encoding='utf-8')):
          cur = ''
          for u in l['units'] + [{'text': '/'}]:
              if u['text'] in (' ', '/'):
                  if cur: FRAGS.append(cur)
                  cur = ''
              else: cur += u['text']
  chars = sorted(set(chars) | set(''.join(FRAGS)))
  FRAGS_S = [f for f in FRAGS if len(f) <= cfg.get('small_max', 7)]   # 流れの砂にする短い断片（流れを細く保つ）
  print('LOG frags', len(FRAGS), 'chars', len(chars), flush=True)
clib, csizes, _ = HP.word_lib(font, chars, SIZE, ext=0.05, res=2, name='charlib', light=W.LIGHT)
cid = {ch: i for i, ch in enumerate(chars)}
CLUMP = cfg.get('clump', 0)          # 1：葉の房のように、2〜3 語（4〜10 字）がゆるくまとまって一緒に降り、ゆっくりほどける（v3）
FUNNEL = tuple(cfg.get('funnel', (1.0, 7.0)))

def clump_params(rng):
    """ふわっとゆるい房（剛体の塊にしない）：ひとつかみの花びらを放したように、数字がゆるく集まって生まれ、
    1 字ずつ自分の揺れ（位相・速さ・振幅ばらばら）・回転・少し違う落ちる速さで降りながら、だんだんほどけていく。
    房の大きさは 1〜9 字とばらつかせ、流れの中に濃いところと隙間をつくる（一様な雨にしない）。"""
    u = rng.random()
    n = rng.randint(1, 2) if u < 0.25 else (rng.randint(3, 5) if u < 0.6 else rng.randint(6, 9))
    pool = ''.join(HP.char_groups(C.HEAP_WORDS, rng, 4, max_len=4))
    R = 0.45 + 0.12 * math.sqrt(n)                       # 房の広がり（生まれた時。build_fall が時間とともに広げる）
    res = []
    for k in range(n):
        ch = pool[k % len(pool)]
        gof = (rng.gauss(0, R), rng.gauss(0, R * 0.7), rng.gauss(0, R * 0.8))
        sepv = (rng.gauss(0, 0.05), rng.gauss(0, 0.035), rng.gauss(0, 0.03))      # ほどける速さ（1 字ずつ別の向き）
        res.append(dict(ch=ch, gof=gof, sepv=sepv, ph=rng.uniform(0, 6.28), fq=min(1.35, max(0.7, 1 + rng.gauss(0, 0.15))),
                        turn=1.0 if rng.random() < 0.18 else 0.0, scl=rng.uniform(0.92, 1.08), amp=rng.uniform(0.35, 0.75),
                        dts=rng.gauss(0, 0.06), dh=gof[2] + rng.gauss(0, 0.1), spd=1.0 + rng.gauss(0, 0.035),
                        dsxy=(rng.gauss(0, 0.05), rng.gauss(0, 0.04))))
    return res

def lyric_params(rng):
    """歌詞の断片：読む順に横へ並べ（字の間は詰める。build_fall が時間とともに広げる）、1 字ずつ小さく揺れる。
    揺れの位相は字の並びに沿ってわずかにずらすだけ（読む順と読みやすさが先、揺れは控えめ）。回る字・速さの違いはなし。
    頂の近く（残り 6 で）だけ着地点へ散ってほどける。"""
    w = rng.choice(FRAGS); n = len(w); cc = (n - 1) / 2
    SPL = cfg.get('lyr_sp', 0.33)
    psi = rng.gauss(0, 0.18); ca, sa = math.cos(psi), math.sin(psi)
    ph_g = rng.uniform(0, 6.28); fq_g = 1 + rng.gauss(0, 0.08); res = []
    for k, ch in enumerate(w):
        u = (k - cc) * SPL
        gof = (u * ca + rng.gauss(0, 0.02), rng.gauss(0, 0.04), -u * sa + rng.gauss(0, 0.03))
        sepv = (u * 0.004 + rng.gauss(0, 0.006), rng.gauss(0, 0.006), rng.gauss(0, 0.004))
        res.append(dict(ch=ch, gof=gof, sepv=sepv, ph=ph_g + 0.2 * k + rng.gauss(0, 0.05), fq=fq_g * (1 + rng.gauss(0, 0.015)),
                        turn=0.0, scl=rng.uniform(0.95, 1.05), amp=rng.uniform(0.07, 0.12), dts=0.0, dh=gof[2] + rng.gauss(0, 0.02),
                        spd=1.0, dsxy=(0.0, 0.0)))
    return res

def petal_params(rng, gs=None, spl=None, pool=None):
    """v5：歌詞の断片を「たまたま言葉を綴っている花びらのひとつかみ」として降らせる。断片全体で共有する傾き・変形はなし。
    字は読む順に並んだ近くから生まれるが、1 字ずつ自分の位相・速さで揺れ（横・奥・上下）、自分の向きでひらひら傾く。
    字間は息をするように伸び縮みし、行はたわみ、字は少し列から外れてはまた戻る。横揺れの振幅は字間の半分未満に抑え、順番は入れ替わらない。"""
    w = rng.choice(pool or FRAGS); n = len(w); cc = (n - 1) / 2
    GS = gs if gs is not None else (cfg.get('gsz', 1.0) if rng.random() < cfg.get('big', 1.0) else 1.0)   # 空中の字の大きさ（倍）：big の割合で gsz 倍、残りは 1 倍（遠目の砂）。着地の前に 1 へ戻る
    SPL = (spl if spl is not None else cfg.get('lyr_sp', 0.36)) * GS
    bend = rng.gauss(0, 0.05); res = []                        # 行のゆるいたわみ（断片ごと。傾けた棒にはしない）
    for k, ch in enumerate(w):
        u = (k - cc) * SPL
        gof = (u + rng.gauss(0, 0.05) * GS, rng.gauss(0, 0.10) * GS, bend * u * u / GS + rng.gauss(0, 0.07) * GS)
        sepv = (u * 0.006 + rng.gauss(0, 0.010), rng.gauss(0, 0.012), rng.gauss(0, 0.008))
        res.append(dict(ch=ch, gof=gof, sepv=sepv, ph=rng.uniform(0, 6.28), fq=min(1.3, max(0.75, 1 + rng.gauss(0, 0.14))),
                        turn=1.0 if rng.random() < 0.03 else 0.0, scl=rng.uniform(0.93, 1.07), amp=rng.uniform(0.10, 0.16) * GS,
                        dts=0.0, dh=gof[2], spd=1.0, dsxy=(0.0, 0.0),
                        gs=GS, wz=rng.uniform(0.10, 0.18) * GS, wf=rng.uniform(0.9, 1.6), wph=rng.uniform(0, 6.28)))
    return res

frng = random.Random(91); last_big = [-1e9]
q, qend = Q_of(T0 - PRE), Q_of(cfg.get('stream_t1', T1) + 0.5); recs = []          # stream_t1：流れを作る終わり（2A で区間を延ばしても間奏の流れを変えない）          # 頭の時点ですでに降り続いている（9 秒前から流す）
while True:
    q += frng.expovariate(LAM)
    if q > qend: break
    ts_g = t_of_Q(q)
    if cfg.get('thin'):   # plan_v7 §7：流れが細る（a1v3_c の ramp を逆向きに）。thin＝[見えて細り始める秒, 止む秒]、thin_lead＝生まれてから画面に入るまでの秒
        ta_, tb_ = (x - cfg.get('thin_lead', 2.5) for x in cfg['thin']); u_ = max(0.0, min(1.0, (ts_g - ta_) / (tb_ - ta_))); u_ = u_ * u_ * (3 - 2 * u_)
        if frng.random() < u_: continue
    if not CLUMP: w = HP.char_groups(C.HEAP_WORDS, frng, 1)[0]
    psi = frng.uniform(-0.5, 0.5); e_dir = (math.cos(psi), 0.3 * math.sin(psi), 0.12 * frng.gauss(0, 1))
    a = frng.uniform(0, 2 * math.pi); rho = math.sqrt(frng.random()); sxy = (math.cos(a) * rho, 0.6 * math.sin(a) * rho, 0.0)
    nx, ny = frng.gauss(0, 0.7), frng.gauss(0, 0.7)
    if CLUMP == 4:   # v6：砂時計の細い流れ＝小さく短い断片をたくさん（漏斗は v2 と同じ細さ）。読ませる大きめの断片は少しだけ、カメラ寄りを漂って頂へ
        if frng.random() < cfg.get('big', 0.12) and ts_g - last_big[0] >= cfg.get('big_gap', 0.0):   # big_gap：大きい句どうしが重ならない間隔（秒）
            last_big[0] = ts_g
            sxy = (frng.uniform(-1.0, 1.0), -frng.uniform(0.8, 1.3), 0.0)
            cps = petal_params(frng, gs=cfg.get('gsz', 1.7), spl=0.36)
        else:
            cps = petal_params(frng, gs=1.0, spl=cfg.get('small_sp', 0.30), pool=FRAGS_S)
    for cp in (cps if CLUMP == 4 else petal_params(frng) if CLUMP == 3 else lyric_params(frng) if CLUMP == 2 else clump_params(frng) if CLUMP else HP.char_params(w, frng, e_dir)):
        ts_k = ts_g + cp['dts']; zl = hp.height(nx, ny)
        spd = cp.get('spd', 1.0); h0 = Q_of(ts_k) + H_SP + cp['dh'] - zl; S_ts = interp(tt, Sv, ts_k)
        sx = (sxy[0] + cp['dsxy'][0], sxy[1] + cp['dsxy'][1], 0.0) if 'dsxy' in cp else sxy
        recs.append((t_of_S(h0 if spd == 1.0 else S_ts + (h0 - S_ts) / spd), ts_k, nx, ny, sx, cp))   # 少し違う速さ：d = s0 − spd·S。着地は S = S_ts + (h0 − S_ts)/spd
if cfg.get('grain') and CLUMP == 4:   # v8（11-16 直し 8）：句と句の間に 1 字の粒を足して、切れ目のない砂の糸にする（団子の数珠にしない）。句の流れの乱数とは別
    grng = random.Random(92); SING = sorted(set(''.join(FRAGS_S))); qg = Q_of(T0 - PRE); ng_ = 0
    while True:
        qg += grng.expovariate(cfg['grain'])
        if qg > qend: break
        ts_g = t_of_Q(qg)
        if cfg.get('thin'):
            ta_, tb_ = (x - cfg.get('thin_lead', 2.5) for x in cfg['thin']); u_ = max(0.0, min(1.0, (ts_g - ta_) / (tb_ - ta_))); u_ = u_ * u_ * (3 - 2 * u_)
            if grng.random() < u_: continue
        a = grng.uniform(0, 2 * math.pi); rho = math.sqrt(grng.random()); sxy = (math.cos(a) * rho, 0.6 * math.sin(a) * rho, 0.0)
        nx, ny = grng.gauss(0, 0.7), grng.gauss(0, 0.7)
        for cp in petal_params(grng, gs=1.0, spl=cfg.get('small_sp', 0.30), pool=SING):
            ts_k = ts_g + cp['dts']; zl = hp.height(nx, ny)
            recs.append((t_of_S(Q_of(ts_k) + H_SP + cp['dh'] - zl), ts_k, nx, ny, sxy, cp)); ng_ += 1
    print('LOG grains', ng_, flush=True)
if cfg.get('last'):   # plan_v7 §7：最後の 1 句（読める大きさ）が last.t に字ごとに着地する。生まれる時刻は着地の時刻から逆に解く
    lr = random.Random(cfg['last'].get('seed', 5)); LT = cfg['last']['t']
    cps = petal_params(lr, gs=cfg['last'].get('gs', cfg.get('gsz', 1.7)), spl=0.36, pool=[cfg['last']['frag']])
    nx, ny = 0.0, 0.0; zl = hp.height(nx, ny); sxy = (0.0, -1.0, 0.0)
    for cp in cps:
        k_ = cps.index(cp)
        dt_ = -(len(cps) - 1 - k_) * cfg['last'].get('stagger', 0.13)      # 読む順に着く。最後の 1 字が last.t ちょうどに頂へ
        cp['amp'] *= cfg['last'].get('amp_k', 0.35); cp['wz'] = 0.0          # 着地の前は揺れを抜く（読む順を崩さない）
        lo_, hi_ = T0 - PRE, T1 + 0.5
        for _ in range(60):
            m_ = (lo_ + hi_) / 2
            if t_of_S(Q_of(m_) + H_SP + cp['dh'] - zl) < LT + dt_: lo_ = m_
            else: hi_ = m_
        cp['last'] = True; recs.append((LT + dt_, m_, nx, ny, sxy, cp))
    print('LOG last frag', cfg['last']['frag'], 'spawn', round(m_, 2), flush=True)
if cfg.get('thin_land'):   # plan_v7 §7：着く時刻で細らせる（[細り始め, 止む]）。止む時刻より後に着く字は出さない（最後の句だけ残す）→ 画面の上から先に空き、流れが下へ抜けていく
    la_, lb_ = cfg['thin_land']; lr2 = random.Random(17); keep = []
    for r_ in recs:
        if r_[5].get('last'): keep.append(r_); continue
        u_ = max(0.0, min(1.0, (r_[0] - la_) / (lb_ - la_))); u_ = u_ * u_ * (3 - 2 * u_) * (1 - cfg.get('thin_keep', 0.0))   # thin_keep：止んだ後も残す割合（11-26 間奏1 v61i：2A の降る字へ渡す）
        if lr2.random() >= u_: keep.append(r_)
    recs = keep
if cfg.get('stream2'):   # 11-22 2A-4：灰色の山へ新しい言葉がまた降る。land＝[着く最初の秒, 最後の秒]。乱数は別（間奏の流れは変えない）
    s2 = cfg['stream2']; frng2 = random.Random(s2.get('seed', 193)); la2, lb2 = s2['land']; q2 = Q_of(la2 - 12.0); n2 = 0
    while True:
        q2 += frng2.expovariate(s2.get('lam', LAM))
        if q2 > Q_of(lb2 + 0.5): break
        ts_g = t_of_Q(q2)
        if ts_g < s2.get('spawn_from', -1e9): continue      # この秒より前に生まれる字は出さない（前のカットの空に見えないように）
        a = frng2.uniform(0, 2 * math.pi); rho = math.sqrt(frng2.random()); sxy = (math.cos(a) * rho, 0.6 * math.sin(a) * rho, 0.0)
        nx, ny = frng2.gauss(0, s2.get('spread', 0.7)), frng2.gauss(0, s2.get('spread', 0.7))
        for cp in petal_params(frng2, gs=1.0, spl=cfg.get('small_sp', 0.30), pool=FRAGS_S):
            ts_k = ts_g + cp['dts']; zl = hp.height(nx, ny); tl_ = t_of_S(Q_of(ts_k) + H_SP + cp['dh'] - zl)
            if la2 <= tl_ <= lb2: recs.append((tl_, ts_k, nx, ny, sxy, cp)); n2 += 1
    print('LOG stream2', n2, flush=True)
recs.sort(key=lambda r: r[0])
print('LOG cam', [round(x, 2) for x in c0], '->', [round(x, 2) for x in c1], flush=True)
fpts = []
for tl, ts_k, nx, ny, sxy, cp in recs:
    p = hp.drop_word(nx + frng.gauss(0, 0.35), ny + frng.gauss(0, 0.35), csizes, tl, wid=cid[cp['ch']], sxy=sxy[:2])
    if p is None: continue
    spd = cp.get('spd', 1.0)
    s0 = Q_of(ts_k) + H_SP + cp['dh'] - p[2] + (spd - 1.0) * interp(tt, Sv, ts_k)
    fpts.append(dict(land=p[:3], rot=p[3], s0=s0, spd=spd, ts=ts_k, gof=cp['gof'], sepv=cp['sepv'], sxy=sxy, ph=cp['ph'], fq=cp['fq'],
                     turn=cp['turn'], scl=cp['scl'], amp=cp['amp'], wid=cid[cp['ch']], anc=(nx - p[0], ny - p[1], 0.0),
                     wz=cp.get('wz', 0.0), wf=cp.get('wf', 1.0), wph=cp.get('wph', 0.0), gs=cp.get('gs', 1.0)))
shost = HP.build_fall(fpts, clib, 'stream', t_off=T_OFF, clock=clk_ob, cam=cam, funnel=FUNNEL)
if CLUMP in (2, 3, 4):
    # 歌詞の断片は、空中では断片の基準点（nx, ny）からの並びで降り、頂の近く（build_fall の env：残り 6）で
    # はじめて 1 字ずつ自分の着地点へほどける。着地点の散らばり（drop_word の転がり）が空中の並びを崩さないように、
    # 「基準点 − 着地点」を env を掛けて足す（heap.py は変えず、作られたノードに足す）
    me = shost.data; at = me.attributes.new('anc', 'FLOAT_VECTOR', 'POINT')
    at.data.foreach_set('vector', [float(c) for p_ in fpts for c in p_['anc']])
    ng = shost.modifiers[0].node_group; Nn, Lk = ng.nodes, ng.links
    envn = [x for x in Nn if x.bl_idname == 'ShaderNodeMapRange' and abs(x.inputs['From Max'].default_value - 6.0) < 1e-6][0]
    spn = [x for x in Nn if x.bl_idname == 'GeometryNodeSetPosition'][0]
    src = spn.inputs['Offset'].links[0].from_socket
    na = Nn.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = 'anc'
    sc = Nn.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; Lk.new(na.outputs[0], sc.inputs[0]); Lk.new(envn.outputs['Result'], sc.inputs['Scale'])
    ad = Nn.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; Lk.new(src, ad.inputs[0]); Lk.new(sc.outputs[0], ad.inputs[1])
    Lk.new(ad.outputs[0], spn.inputs['Offset'])
    if CLUMP in (3, 4):   # 上下のゆらぎ（字ごと）：wz·sin(秒·wf + wph)·env。列から少し外れてはまた戻る
        for nm in ('wz', 'wf', 'wph', 'gs'):
            a_ = me.attributes.new(nm, 'FLOAT', 'POINT'); a_.data.foreach_set('value', [float(p_[nm]) for p_ in fpts])
        def NA(nm):
            x = Nn.new('GeometryNodeInputNamedAttribute'); x.data_type = 'FLOAT'; x.inputs['Name'].default_value = nm; return x.outputs[0]
        def MM(op, a_, b_):
            x = Nn.new('ShaderNodeMath'); x.operation = op
            for i_, v_ in enumerate((a_, b_)):
                if isinstance(v_, (int, float)): x.inputs[i_].default_value = v_
                else: Lk.new(v_, x.inputs[i_])
            return x.outputs[0]
        stn = Nn.new('GeometryNodeInputSceneTime')
        zw = MM('MULTIPLY', MM('MULTIPLY', NA('wz'), MM('SINE', MM('ADD', MM('MULTIPLY', stn.outputs['Seconds'], NA('wf')), NA('wph')), 0.0)), envn.outputs['Result'])
        cx = Nn.new('ShaderNodeCombineXYZ'); Lk.new(zw, cx.inputs['Z'])
        ad2 = Nn.new('ShaderNodeVectorMath'); ad2.operation = 'ADD'; Lk.new(ad.outputs[0], ad2.inputs[0]); Lk.new(cx.outputs[0], ad2.inputs[1])
        Lk.new(ad2.outputs[0], spn.inputs['Offset'])
        if cfg.get('gsz', 1.0) != 1.0:   # 空中では gs 倍、頂の近く（env）で 1 倍へ
            iop = [x for x in Nn if x.bl_idname == 'GeometryNodeInstanceOnPoints'][0]
            ssrc = iop.inputs['Scale'].links[0].from_socket
            k_ = MM('ADD', 1.0, MM('MULTIPLY', envn.outputs['Result'], MM('SUBTRACT', NA('gs'), 1.0)))
            Lk.new(MM('MULTIPLY', ssrc, k_), iop.inputs['Scale'])
print('LOG stream chars', len(fpts), flush=True)

cam.data.dof.use_dof = True; FD = cam.data.dof
for fr, tv, cv in ((1, t0v, c0), (NF, t1v, c1)):
    FD.focus_distance = (tv - cv).length; FD.keyframe_insert('focus_distance', frame=fr)
    FD.aperture_fstop = cfg.get('fstop_end', 2.6) if fr == NF else 2.6; FD.keyframe_insert('aperture_fstop', frame=fr)
if cfg.get('end_a1'):   # 寄り切り（cam_v7_t）からは a1v3_c の 26.5 秒と同じピント
    fe_ = clk.f(cfg.get('cam_v7_t', 141.0))
    FD.focus_distance = (t1v - c1).length; FD.keyframe_insert('focus_distance', frame=fe_); FD.aperture_fstop = cfg.get('fstop_end', 2.6); FD.keyframe_insert('aperture_fstop', frame=fe_)
if CAMK:   # cam_keys のピント（注視点まで）と絞り。補間はカメラのキーと同じ（NF のキーは消す）
    for fc in C.fcurves(cam.data):
        for kp in list(fc.keyframe_points):
            if kp.co.x >= NF - 0.5 and NF > CAMK[0][0]: fc.keyframe_points.remove(kp)
    for f_, lc_, tg_, fs_, ip_, es_ in CAMK:
        FD.focus_distance = (tg_ - lc_).length; FD.keyframe_insert('focus_distance', frame=f_); FD.aperture_fstop = fs_; FD.keyframe_insert('aperture_fstop', frame=f_)
        M.key_ease(cam.data, f_, ip_, es_)

# ---- 色を抜く：字と地肌の色を、紺へ溶かす手前で彩度 SAT に（背景・遠景の紺はそのまま）----
NAVY = HP.NAVY
for m in bpy.data.materials:
    if not m.node_tree: continue
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.bl_idname != 'ShaderNodeMix' or nd.data_type != 'RGBA' or nd.blend_type != 'MIX': continue
        sA = [s for s in nd.inputs if s.name == 'A' and s.type == 'RGBA'][0]
        sB = [s for s in nd.inputs if s.name == 'B' and s.type == 'RGBA'][0]
        if sB.is_linked or not sA.is_linked: continue
        if max(abs(a - b) for a, b in zip(sB.default_value, NAVY)) > 1e-4: continue
        lk = sA.links[0]; src = lk.from_socket; nt.links.remove(lk)
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = SAT
        nt.links.new(src, hs.inputs['Color'])
        if cfg.get('haze_tint'):   # 霞の青み：色の抜けた字と地肌に冒頭の山の青い階調を少し（明るさも少し落とす）
            mt = nt.nodes.new('ShaderNodeMix'); mt.data_type = 'RGBA'; mt.blend_type = 'MULTIPLY'; mt.inputs['Factor'].default_value = 1.0
            mt.inputs['B'].default_value = tuple(cfg['haze_tint']) + (1,)
            nt.links.new(hs.outputs['Color'], mt.inputs['A']); nt.links.new(mt.outputs['Result'], sA)
        else:
            nt.links.new(hs.outputs['Color'], sA)
        print('LOG desat', m.name, flush=True)

if cfg.get('fog_r'):   # v8（11-16 直し 8）：山の軸からの距離の霧。頂から離れた裾ほど紺へ溶かす（[r0, r1, 強さ]：r0 で 0、r1 で強さ）
    r0_, r1_, kf_ = cfg['fog_r']
    for m in bpy.data.materials:
        if not m.node_tree: continue
        nt = m.node_tree
        for nd in list(nt.nodes):
            if nd.bl_idname != 'ShaderNodeMix' or nd.data_type != 'RGBA' or nd.blend_type != 'MIX': continue
            sB = [x for x in nd.inputs if x.name == 'B' and x.type == 'RGBA'][0]; sF = nd.inputs['Factor']
            if sB.is_linked or not sF.is_linked or max(abs(a - b) for a, b in zip(sB.default_value, NAVY)) > 1e-4: continue
            Nn, Lk = nt.nodes, nt.links; src = sF.links[0].from_socket
            gp = Nn.new('ShaderNodeNewGeometry'); sp_ = Nn.new('ShaderNodeSeparateXYZ'); Lk.new(gp.outputs['Position'], sp_.inputs[0])
            r2 = Nn.new('ShaderNodeVectorMath'); r2.operation = 'LENGTH'; cxy = Nn.new('ShaderNodeCombineXYZ')
            Lk.new(sp_.outputs['X'], cxy.inputs['X']); Lk.new(sp_.outputs['Y'], cxy.inputs['Y']); Lk.new(cxy.outputs[0], r2.inputs[0])
            mr = Nn.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = r0_; mr.inputs['From Max'].default_value = r1_
            mr.inputs['To Max'].default_value = kf_; Lk.new(r2.outputs['Value'], mr.inputs['Value'])
            mxn = Nn.new('ShaderNodeMath'); mxn.operation = 'MAXIMUM'; Lk.new(src, mxn.inputs[0]); Lk.new(mr.outputs['Result'], mxn.inputs[1])
            Lk.new(mxn.outputs[0], sF)
    print('LOG fog_r', cfg['fog_r'], flush=True)
if cfg.get('haze') and cfg.get('haze_mat', True):   # 霞：遠くが溶ける先の紺（NAVY 一色）を、背景と同じ画面の階調にそろえる（床・字・地肌の遠くの溶け先と床の発光）
    _hz = cfg['haze'] if isinstance(cfg['haze'], list) else [[0.011, 0.015, 0.040], [0.0037, 0.0043, 0.013]]
    def _grad(nt):
        Nn, Lk = nt.nodes, nt.links
        tc = Nn.new('ShaderNodeTexCoord'); sp = Nn.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Window'], sp.inputs[0])
        mx = Nn.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = -cfg.get('haze_x', 0.35); Lk.new(sp.outputs['X'], mx.inputs[0])
        ad = Nn.new('ShaderNodeMath'); ad.operation = 'ADD'; Lk.new(sp.outputs['Y'], ad.inputs[0]); Lk.new(mx.outputs[0], ad.inputs[1])
        ad2 = Nn.new('ShaderNodeMath'); ad2.operation = 'ADD'; ad2.use_clamp = True; ad2.inputs[1].default_value = cfg.get('haze_x', 0.35) * 0.5; Lk.new(ad.outputs[0], ad2.inputs[0])
        mc = Nn.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.inputs['A'].default_value = tuple(_hz[1]) + (1,); mc.inputs['B'].default_value = tuple(_hz[0]) + (1,)
        Lk.new(ad2.outputs[0], mc.inputs['Factor']); return mc.outputs['Result']
    for m in bpy.data.materials:
        if not m.node_tree: continue
        nt = m.node_tree; g_ = None
        for nd in list(nt.nodes):
            socks = []
            if nd.bl_idname == 'ShaderNodeMix' and nd.data_type == 'RGBA' and cfg.get('haze_mat', True) != 'floor':   # 'floor'：床だけ（字の遠くは紺に溶かす＝A1 と同じ）
                socks = [x for x in nd.inputs if x.name == 'B' and x.type == 'RGBA' and not x.is_linked]
            elif nd.bl_idname == 'ShaderNodeEmission' and not nd.inputs['Color'].is_linked:
                socks = [nd.inputs['Color']]
            for sk in socks:
                if max(abs(a - b) for a, b in zip(sk.default_value, NAVY)) < 1e-4:
                    g_ = g_ or _grad(nt); nt.links.new(g_, sk)
    if cfg.get('haze_vol'):     # 遠くほど霞む（世界の体積：薄い青の散乱と吸収）。山の字を冒頭の青い霞の調子に
        wn = scn.world.node_tree.nodes; wl = scn.world.node_tree.links
        pv = wn.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = cfg['haze_vol']
        pv.inputs['Color'].default_value = tuple(cfg.get('haze_col', (0.30, 0.36, 0.75))) + (1,); pv.inputs['Absorption Color'].default_value = (0.6, 0.6, 0.9, 1)
        wl.new(pv.outputs[0], wn['World Output'].inputs['Volume'])
        scn.eevee.volumetric_end = 400.0; scn.eevee.volumetric_tile_size = '8'
    print('LOG haze', _hz, cfg.get('haze_vol'), flush=True)
if cfg.get('tint'):   # 11-22 2A：山に積もった字（1 語＝1 点）の一部に、字の形ごと淡い色。tint＝{p, seed, k, t_in:[秒,秒], fade:[秒,秒], fade_cam:[x,y,z], near_far:[d,d], dur, pal}
    tn = cfg['tint']; trng = random.Random(tn.get('seed', 222)); me_ = heap.data; NP_ = len(me_.vertices)
    PAL_ = tn.get('pal', [[1.0, 0.55, 0.66], [1.0, 0.72, 0.45], [0.50, 0.86, 1.0], [0.76, 0.62, 1.0], [0.62, 1.0, 0.70], [1.0, 0.93, 0.50]])
    co_ = [0.0] * (NP_ * 3); me_.vertices.foreach_get('co', co_)
    fc_ = tn.get('fade_cam', (0, -30, 12)); fc_ = CAMK[fc_][1] if isinstance(fc_, int) else Vector(fc_); dn_, df_ = tn.get('near_far', (5.0, 25.0)); fa_, fb_ = tn.get('fade', (151.5, 153.5))
    tcol, ta_, tf_ = [], [], []
    for i_ in range(NP_):
        on_ = trng.random() < tn.get('p', 0.28); c_ = trng.choice(PAL_); tcol += c_; ta_.append(tn.get('k', 0.85) * trng.uniform(0.75, 1.0) if on_ else 0.0)
        d_ = (Vector(co_[3 * i_:3 * i_ + 3]) - fc_).length; u_ = max(0.0, min(1.0, (d_ - dn_) / (df_ - dn_)))
        tf_.append(fa_ + (fb_ - fa_) * u_ + trng.gauss(0, tn.get('jit', 0.08)))
    for nm_, ty_, key_, vals_ in (('tcol', 'FLOAT_VECTOR', 'vector', tcol), ('ta', 'FLOAT', 'value', ta_), ('tf', 'FLOAT', 'value', tf_)):
        a_ = me_.attributes.new(nm_, ty_, 'POINT'); a_.data.foreach_set(key_, vals_)
    ng_ = heap.modifiers[0].node_group; Nn, Lk = ng_.nodes, ng_.links
    go_ = [x for x in Nn if x.bl_idname == 'NodeGroupOutput'][0]; last_ = go_.inputs[0].links[0].from_socket
    def NA(nm):
        x = Nn.new('GeometryNodeInputNamedAttribute'); x.data_type = 'FLOAT'; x.inputs['Name'].default_value = nm; return x.outputs[0]
    def MM(op, a_, b_=None):
        x = Nn.new('ShaderNodeMath'); x.operation = op
        for i_, v_ in enumerate((a_, b_)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): x.inputs[i_].default_value = v_
            else: Lk.new(v_, x.inputs[i_])
        return x.outputs[0]
    def SS(v_):   # smoothstep 0..1
        c_ = MM('MINIMUM', MM('MAXIMUM', v_, 0.0), 1.0); return MM('MULTIPLY', MM('MULTIPLY', c_, c_), MM('SUBTRACT', 3.0, MM('MULTIPLY', c_, 2.0)))
    st_ = Nn.new('GeometryNodeInputSceneTime'); tt_ = MM('ADD', st_.outputs['Seconds'], T_OFF)
    i0_, i1_ = tn.get('t_in', (142.1, 144.0))
    kin_ = SS(MM('DIVIDE', MM('SUBTRACT', tt_, i0_), max(0.01, i1_ - i0_)))
    kout_ = MM('SUBTRACT', 1.0, SS(MM('DIVIDE', MM('SUBTRACT', tt_, NA('tf')), tn.get('dur', 0.45))))
    tk_ = MM('MULTIPLY', MM('MULTIPLY', NA('ta'), kin_), kout_)
    sn_ = Nn.new('GeometryNodeStoreNamedAttribute'); sn_.data_type = 'FLOAT'; sn_.domain = 'INSTANCE'; sn_.inputs['Name'].default_value = 'tk'
    Lk.new(last_, sn_.inputs['Geometry']); Lk.new(tk_, sn_.inputs['Value']); Lk.new(sn_.outputs[0], go_.inputs[0])
    for m in bpy.data.materials:   # 色を抜いた後（灰の字）に、字の形ごと淡い色：A×tcol を tk で混ぜる（明るさは gain）
        if not m.node_tree: continue
        nt = m.node_tree
        for nd in list(nt.nodes):
            if nd.bl_idname != 'ShaderNodeMix' or nd.data_type != 'RGBA' or nd.blend_type != 'MIX': continue
            sA = [x for x in nd.inputs if x.name == 'A' and x.type == 'RGBA'][0]; sB = [x for x in nd.inputs if x.name == 'B' and x.type == 'RGBA'][0]
            if sB.is_linked or not sA.is_linked or max(abs(a - b) for a, b in zip(sB.default_value, NAVY)) > 1e-4: continue
            src = sA.links[0].from_socket
            ac_ = nt.nodes.new('ShaderNodeAttribute'); ac_.attribute_type = 'INSTANCER'; ac_.attribute_name = 'tcol'
            ak_ = nt.nodes.new('ShaderNodeAttribute'); ak_.attribute_type = 'INSTANCER'; ak_.attribute_name = 'tk'
            mu_ = nt.nodes.new('ShaderNodeMix'); mu_.data_type = 'RGBA'; mu_.blend_type = 'MULTIPLY'; mu_.inputs['Factor'].default_value = 1.0
            nt.links.new(src, mu_.inputs['A']); nt.links.new(ac_.outputs['Vector'], mu_.inputs['B'])
            gn_ = nt.nodes.new('ShaderNodeVectorMath'); gn_.operation = 'SCALE'; gn_.inputs['Scale'].default_value = tn.get('gain', 1.15)
            nt.links.new(mu_.outputs['Result'], gn_.inputs[0])
            mx_ = nt.nodes.new('ShaderNodeMix'); mx_.data_type = 'RGBA'; nt.links.new(ak_.outputs['Fac'], mx_.inputs['Factor'])
            nt.links.new(src, mx_.inputs['A']); nt.links.new(gn_.outputs[0], mx_.inputs['B']); nt.links.new(mx_.outputs['Result'], sA)
            print('LOG tint mat', m.name, flush=True)
    print('LOG tint on', sum(1 for x in ta_ if x > 0), 'of', NP_, flush=True)
if cfg.get('transparent'): scn.render.film_transparent = True; scn.render.image_settings.color_mode = 'RGBA'   # 間奏 IL-2：空は 2D で描く
if cfg.get('render_from'): scn.frame_start = clk.f(cfg['render_from'])    # 2A：流れは 128.5 から同じに作り、描くのは render_from から
T.finish(scn, key, rim_dir=(0.2, 0.9, 0.5), rim_energy=6, rim_amount=0.9)
if cfg.get('ev_in'):   # v8（11-16 直し 7）：間奏の頭で山の明るさを下げて、サビからの切り（128.9）の明るさの跳びを抑える。[[秒, EV], …]
    W.exposure_keys(scn, [(clk.f(t_), ev_) for t_, ev_ in cfg['ev_in']])
if cfg.get('cam_dump'):   # 11-26 間奏1 v61i：コマごとのカメラ（2D の空を同じ向きで写す）。[{f, loc, fwd, lens}]
    _cd = []
    for _f in range(scn.frame_start, scn.frame_end + 1):
        scn.frame_set(_f); _m = cam.matrix_world
        _cd.append(dict(f=_f, loc=list(_m.translation), fwd=list(-_m.col[2].xyz), up=list(_m.col[1].xyz), lens=cam.data.lens, sensor=cam.data.sensor_width))
    json.dump(_cd, open(cfg['cam_dump'], 'w'))
    print('LOG cam_dump', len(_cd), flush=True)
if cfg.get('stills') and cfg.get('stills_direct'):   # 静止画を直接そのコマで（降る字は時刻から決まるので順に進めなくてよい）
    for t_ in cfg['stills']:
        scn.frame_set(clk.f(t_)); scn.render.filepath = cfg['frames'] + f'\\s_{t_:06.2f}.png'; bpy.ops.render.render(write_still=True)
else:
    C.render(cfg, clk)
