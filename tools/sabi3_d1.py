"""3S 下書きの動画 d1（11-24）。docs/sabi3_spec_v2.md の推しのカット割り＋Claude の仮決め：
  「記憶を」「彩りが」もカメラ目線（案A）／終わりの顔 (a) C3／まばたきなし（呼吸は Blender の BREATH）／零れど の止まって昇るを採用／入りは肩上の正面のまま歌えよ！へ（切らない）。
口は 2S s2v9c の直しを入れる：口の中のリム 0（mouth_rim0・mat_rim）／母音の替わり目は混ぜる（lip_boost の norm）／音の頭に子音の形（cons）。全区間を lip_boost で覆う。
3D は tools/sabi_conte_s2v9c.py（変えない）。光・顔・カメラの大きさは許可の静止画 v1（tools/sabi3_v1_stills.py）と同じ値。
usage: python3 tools/sabi3_d1.py anim TAG "49-398" LOCKNO      → out/work/sabi_conte/TAG/conte/f_####.png・b_####.png・proj_anim.json（480×270）
       python3 tools/sabi3_d1.py words                        → out/work/sabi_words/s3d1lines-slam_shatter_x2、s3d1slam-onlybig_slam_shatter_x2"""
import json, math, os, subprocess, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
import sabi3_v1_stills as V1
from sabi3_board import L_SIDE, R_SIDE
T, CM, EYE, LENS, OFF = V1.T, V1.CM, V1.EYE, V1.LENS, V1.OFF
SP = V1.SP
TS, TE = 96.8, 130.6
FACES = dict(V1.FACES)
ALLM = ['怒り', 'じと目', '笑い', '口下', '困る', '真面目', 'なごみ', 'にこり', '口上', '下']
def fz(d): return {m: float(d.get(m, 0.0)) for m in ALLM}

def camv(size, push=1.0, rise=0.0, tilt=0.0):
    """（az, el, dist, tgt）：カメラは目の高さ、狙いは目より下（目を画の上寄りに）"""
    pos, tgt, _ = V1.cam_of(size, push, rise)
    tgt = (tgt[0], tgt[1], tgt[2] + tilt)
    d = math.dist(pos, tgt); el = math.degrees(math.asin((pos[2] - tgt[2]) / d))
    return dict(az=0.0, el=round(el, 4), dist=round(d, 4), tgt=[round(x, 4) for x in tgt]), pos
def campos(size, push=1.0, rise=0.0): return V1.cam_of(size, push, rise)[0]

# ------------------------------------------------------------ カット（3S の秒）。keys は (3S 秒, (size, push, rise, tilt), 緩急)
CUTS3 = [
    dict(a=254.10, b=261.77, keys=[(254.10, ('kata', 1.0, 0, 0), 'io'), (255.00, ('kata', 1.02, 0, 0), 'io'), (256.47, ('kata', 1.02, 0, 0), 'io'),
                                   (261.77, ('mune', 1.0, 0, 0), 'lin')]),          # 明転〜歌えよ！（切らない）→ らららららら で胸上へ引く
    dict(a=261.77, b=268.60, keys=[(261.77, ('yori', 1.0, 0, 0), 'io'), (268.60, ('yori', 1.0, 0, 0), 'io')]),     # 語れよ！〜記憶を：寄りのまま
    dict(a=268.60, b=276.18, keys=[(268.60, ('kata', 1.0, 0, 0), 'io'), (275.29, ('yori', 0.98, 0, 0), 'lin'), (275.55, ('yori', 1.0, 0, 0), 'io'),
                                   (276.18, ('yori', 1.0, 0, 0), 'io')]),          # さらさら〜零れど：肩上から寄りへ押す、ど で 2%
    dict(a=276.18, b=277.94, keys=[(276.18, ('mune', 1.0, 0, 0), 'io'), (277.94, ('mune', 1.0, 0, 0), 'io')]),     # 彩りが：胸上、固定
    dict(a=277.94, b=284.50, keys=[(277.94, ('mune', 1.0, 0, 0), 'io'), (280.30, ('mune', 1.0, 0, 0), 'io'), (282.70, ('mune', 1.0, 0.44, 0), 'lin'),
                                   (283.20, ('mune', 1.0, 0.46, 0.10), 'io'), (284.50, ('mune', 1.0, 0.46, 0.10), 'io')]),   # 舞う：280.3 から上へ（毎秒 200px 前後）
]
def cuts():
    out = []
    for i, c in enumerate(CUTS3):
        ks = []
        for t3, (sz, pu, ri, ti), e in c['keys']:
            v, _ = camv(sz, pu, ri, ti); ks.append((T(t3), v, e))
        base = ks[0][1]; last = ks[-1][1]
        a = TS if i == 0 else T(c['a']); b = T(c['b'])
        out.append(dict(n=i + 1, a=a, b=b, lens=LENS, az=0.0, el=base['el'], dist=base['dist'], tgt=base['tgt'],
                        el_b=last['el'], dist_b=last['dist'], tgt_b=last['tgt'], keys=[(TS if (i == 0 and j == 0) else t_, v_, e_) for j, (t_, v_, e_) in enumerate(ks)]))
    return out

# ------------------------------------------------------------ 芝居（3S の秒のキー）。look/eye：'cam:<size>' か (az, el)
CAMP = {k: [round(x - c, 4) for x, c in zip(campos(k), CM)] for k in ('kata', 'mune', 'yori')}
CAMP['kata2'] = [round(x - c, 4) for x, c in zip(campos('kata', 1.02), CM)]
def P(spec):
    return CAMP[spec[4:]] if isinstance(spec, str) else V1.far(*spec)
# (秒, 顔, look, eye)。キーの間は 'io' で移る（短い間＝速い移り）
ACT = [
    (254.10, 'C3', 'cam:kata', 'cam:kata'),
    (256.47, 'C3', 'cam:kata2', 'cam:kata2'), (256.95, 'SING', 'cam:kata2', 'cam:kata2'),
    (261.70, 'SING', 'cam:mune', 'cam:mune'),
    (261.80, 'C3', 'cam:yori', 'cam:yori'),                # 語れよ！（切り替えと同時）
    (263.53, 'C3', 'cam:yori', 'cam:yori'), (263.95, 'SING', 'cam:yori', 'cam:yori'),
    (268.55, 'SING', 'cam:yori', 'cam:yori'),
    (268.62, 'SING5', 'cam:kata', 'cam:kata'),             # さらさら（肩上）
    (269.05, 'SING5', 'cam:kata', 'cam:kata'),
    (269.30, 'SING5', (14, 0), (34, 0)), (270.62, 'SING5', (14, 0), (34, 0)),       # ① 右へ零れる色を目で追う
    (270.92, 'SING5', (-14, 0), (-34, 0)), (272.40, 'SING5', (-14, 0), (-34, 0)),   # ② 左
    (272.68, 'SING5', (14, 0), (32, 0)), (274.05, 'SING5', (14, 0), (32, 0)),       # ③ 右
    (274.30, 'C3', (8, 0), (24, 0)),
    (274.80, 'C3', 'cam:yori', 'cam:yori'),                # 274.71「ぼ」で目がカメラへ
    (276.15, 'C3', 'cam:yori', 'cam:yori'),
    (276.20, 'PEAK', 'cam:mune', 'cam:mune'), (277.90, 'PEAK', 'cam:mune', 'cam:mune'),
    (278.20, 'C3', 'cam:mune', 'cam:mune'),                # 終わり (a) C3 のまま、カメラが上がっても目は前のまま
    (284.50, 'C3', 'cam:mune', 'cam:mune'),
]
def perf():
    pf = {k: [] for k in ('look', 'head', 'chest', 'center', 'face', 'handL', 'handR', 'eye', 'eye_inf')}
    for i, (t3, fc, lk, ey) in enumerate(ACT):
        t1 = TS if i == 0 else T(t3)
        for k, v in (('look', P(lk)), ('head', (4, 0, 0)), ('chest', (1, 0, 0)), ('center', (0, 0, -0.010)), ('face', fz(FACES[fc])),
                     ('handL', L_SIDE), ('handR', R_SIDE), ('eye', P(ey)), ('eye_inf', 1.0)):
            pf[k].append((t1, v, 'io'))
    pf['look'].append((TE, pf['look'][-1][1], 'io'))
    return pf

# ------------------------------------------------------------ 口（全区間を lip_boost で覆う。norm＝替わり目は混ぜる、cons＝音の頭の子音）
V3A = {'a': {'あ': 1.4}, 'i': {'い': 1.0, 'あ': 0.3}, 'u': {'う': 1.0, 'お': 0.5}, 'e': {'え': 1.2, 'あ': 0.5}, 'o': {'お': 1.3, 'あ': 0.4}}
NORM = {'a': {'あ': 0.62}, 'i': {'い': 0.45, 'あ': 0.10}, 'u': {'う': 0.50, 'お': 0.15}, 'e': {'え': 0.55, 'あ': 0.15}, 'o': {'お': 0.60, 'あ': 0.10}}
DO = dict(NORM, a={'お': 0.95, 'あ': 0.15})                # 零れど の「ど」（svp は ta）
END = dict(NORM, u={'う': 0.60})
CONS = {'r': dict(pre=0.07, rise=0.035, hold=0.0, post=0.05, depth=0.45, add={'い': 0.30}),
        'g': dict(pre=0.10, rise=0.04, hold=0.03, post=0.06, depth=0.60),
        'k': dict(pre=0.10, rise=0.04, hold=0.03, post=0.06, depth=0.60),
        'y': dict(pre=0.08, rise=0.04, hold=0.03, post=0.09, depth=0.55, add={'い': 0.55, 'う': 0.10}),
        't': dict(pre=0.08, rise=0.035, hold=0.02, post=0.05, depth=0.50, add={'い': 0.15}),
        'd': dict(pre=0.08, rise=0.035, hold=0.02, post=0.05, depth=0.50, add={'い': 0.15}),
        's': dict(pre=0.08, rise=0.035, hold=0.02, post=0.05, depth=0.35, add={'い': 0.25}),
        'n': dict(pre=0.07, rise=0.035, hold=0.0, post=0.05, depth=0.40),
        'm': dict(pre=0.07, rise=0.03, hold=0.02, post=0.05, depth=0.92),
        'b': dict(pre=0.07, rise=0.03, hold=0.02, post=0.05, depth=0.92)}
OP = {'norm': True, 'cons': CONS}
LIPB = [[T(254.95), T(256.47), 1.0, V3A, OP], [T(256.47), T(261.85), 1.0, NORM, OP], [T(261.95), T(263.53), 1.0, V3A, OP],
        [T(263.53), T(268.80), 1.0, NORM, OP], [T(269.00), T(275.22), 1.0, NORM, OP], [T(275.22), T(275.75), 1.0, DO, OP],
        [T(275.75), T(283.25), 1.0, END, OP]]
MAT = {'mat_rim': {'tan': 0.0, 'ha': 0.0}, 'mouth_rim0': ['あ', 'い', 'う', 'え', 'お', '△']}

def build():
    FACES['SING5'] = V1.FACES.get('SING5', {'怒り': 0.30, 'じと目': 0.15, '口下': 0.10})
    over = dict(PERF=perf(), CUTS=cuts(), WIDE=dict(tgt=(0.0, -0.05, 0.84), az=45, el=4, dist=3.5, lens=50), LOOK_K=1.0, EYE_INF=0.0)
    ex = dict(over=over, note_off=OFF, w=480, h=270, dim=1.0, transparent=True, ld=0.7, ad=0.8, twist_max=100, swing_max=40, proj=dict(on=1), cams=['conte'],
              lip_boost=LIPB, face_bones=V1.FACE_BONES, brow_layer=True, brow_hold=['face', 'body'],
              eye_v5=dict(max_rot=36.0, min_cam=0.0, pitch_min=-8.0, pitch_max=16.0), eye_v5_iter=3)
    ex.update(V1.LIGHT); ex.update(MAT)
    return ex

def run_blender(tag, cfg, ln):
    WT = f"{os.environ['LM_WIN_TEMP_WSL']}/lm_sc/{tag}"
    dst = f'out/work/sabi_conte/{tag}'
    assert not os.path.exists(dst), dst
    subprocess.run(['rm', '-rf', WT]); os.makedirs(WT); os.makedirs('out/work/sabi_conte/logs', exist_ok=True)
    wp = lambda p: subprocess.check_output(['wslpath', '-w', p]).decode().strip()
    cfg = dict(cfg, tools=wp(ROOT + '/tools'), root=wp(ROOT), out=wp(WT))
    log = f'{ROOT}/out/work/sabi_conte/logs/{tag}.log'
    B = os.environ['LM_BLENDER']
    json.dump(cfg, open(WT + '/cfg.json', 'w', encoding='utf-8'), ensure_ascii=False)
    cmd = ['flock', f'{SP}/bl{ln}.lock', B, '-b', '--python', wp(ROOT + '/tools/sabi_conte_s2v9c.py'), '--', '@' + wp(WT + '/cfg.json')]
    with open(log, 'w') as lf: rc = subprocess.run(cmd, cwd='/mnt/c', stdout=lf, stderr=subprocess.STDOUT).returncode
    print('rc', rc, flush=True)
    subprocess.run(f'grep -E "^LOG (eye_v5|anim done|mouth_rim0|phys_filter)|Traceback|Error" {log} | cut -c1-300 | head -30', shell=True)
    subprocess.run(['cp', '-r', WT, dst], check=True); subprocess.run(['rm', '-rf', WT])

def words():
    env = dict(os.environ, LOCK=f'{SP}/bl2.lock', RANGES=json.dumps([[254.0, 283.3]]), LAYERS='text ghost')
    subprocess.run(['bash', 'tools/sabi3_words.sh', 's3d1lines-slam_shatter_x2', '480', '270'], env=env, check=True)
    env = dict(os.environ, LOCK=f'{SP}/bl1.lock', RANGES=json.dumps([[254.9, 257.6], [261.9, 264.6]]), LAYERS='text',
               SW_EXTRA=json.dumps(dict(slam_layout=V1.SLAM_V1), ensure_ascii=False))
    subprocess.run(['bash', 'tools/sabi3_words.sh', 's3d1slam-onlybig_slam_shatter_x2', '480', '270'], env=env, check=True)

if __name__ == '__main__':
    if sys.argv[1] == 'anim':
        tag, frs, ln = sys.argv[2], sys.argv[3], sys.argv[4]
        cfg = dict(build(), mode='anim', phys=True, samples=8, per_frame=True, phys_filter=True,
                   frame_ranges=[[int(a), int(b)] for a, b in (p.split('-') for p in frs.split(','))],
                   brow_ranges=[[T(254.0), T(283.5)]], save_blend=False, gaze_log=True)
        run_blender(tag, cfg, ln)
    elif sys.argv[1] == 'words':
        words()
    elif sys.argv[1] == 'dump':
        print(json.dumps(build()['over']['CUTS'], indent=0)[:3000])
