"""3S 仕様 v2（docs/sabi3_spec_v2.md §8）の「作者の許可を取る静止画」（11-24）。
3D：tools/sabi_conte_s2v7face.py（2S の最新。黒目の測定 gaze_row・目線のねらい eye_v5・facevar・face_bones・brow_layer・lip_boost）をそのまま使う（変えない）。
    1 番の時間軸（3S − 155.2941）で、静止画ごとに短い区間を切り、その区間だけの姿勢・目線・顔・カメラを PERF／CUTS に書く。
光：C3 の OK の静止画（scenes/face_front_lab.py の keyfix：キーはカメラの向き＋上 0.15、rim_dir は顔に対して同じ向き）に合わせる（LIGHT）。
2D：星空・色・字の置き場は仮（ラフ）。叩きつけと行の字は本物の層（tools/sabi3_words.sh を 3S v1 の置き場で描き直す）。
usage:
  python3 tools/sabi3_v1_stills.py render match|main|caseA|endface     → out/work/sabi_conte/s3v1_<名>/
  python3 tools/sabi3_v1_stills.py words slam|lines                     → out/work/sabi_words/s3v1slam-onlybig_slam_shatter_x2／s3v1lines-slam_shatter_x2
  uv run --with pillow --with numpy python3 tools/sabi3_v1_stills.py compose  → out/conte/sabi3/v1/"""
import json, math, os, random, subprocess, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
SP = os.environ['LM_TMP']
LOCK = SP + '/bl2.lock'
OFF = 155.2941
def T(t3): return round(t3 - OFF, 4)
TS, TE = 96.8, 130.6
CM = (0.0, -0.003, 1.316)
EYE = (0.0, -0.030, 1.492)          # 両目の真ん中（世界、素の姿勢。s3b の proj から）
W, H = 960, 540
LENS = 62.0

# ------------------------------------------------------------ 顔
ALLM = ['怒り', 'じと目', '笑い', '口下', '困る', '真面目', 'なごみ', 'にこり', '口上', '下']
FACES = dict(
    C3={'怒り': 0.8, 'じと目': 0.45, '笑い': 0.1, '口下': 0.3},
    SING={'怒り': 0.45, 'じと目': 0.22, '笑い': 0.08, '口下': 0.15},
    PEAK={'怒り': 0.22, '真面目': 0.25, '笑い': 0.06},
    MAU={'怒り': 0.12, 'なごみ': 0.22, 'にこり': 0.12},
    EYESOFT={'怒り': 0.45, 'じと目': 0.30, '笑い': 0.16, '口下': 0.12},     # 終わり (c) 目元だけ緩める
)
def fz(d): return {m: float(d.get(m, 0.0)) for m in ALLM}
FACE_BONES = [['眉.L', 'Y', -15, [0, 0, -0.022]], ['眉.R', 'Y', 15, [0, 0, -0.022]]]

# ------------------------------------------------------------ カメラ（距離で寄り引き、レンズは C3 の 62mm）
SIZES = {'yori': (0.95, 0.42), 'kata': (1.10, 0.40), 'mune': (1.50, 0.34), 'match': (0.86, 0.43)}    # 距離 m、目の高さ（画の上から）
def cam_of(size, push=1.0, rise=0.0):
    d, v = SIZES[size]; d = d / push
    fh = d * 20.25 / LENS
    pos = (EYE[0], EYE[1] - d, EYE[2] + 0.005 + rise)
    tgt = (EYE[0], EYE[1], EYE[2] - (0.5 - v) * fh + rise)
    return pos, tgt, LENS
def dirv(az, el):
    a, e = math.radians(az), math.radians(el)
    return (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))       # az＋＝画の右（本人の左）
def far(az, el, r=3.0): return [round(EYE[i] + dirv(az, el)[i] * r - CM[i], 4) for i in range(3)]

# ------------------------------------------------------------ 静止画（3S の秒）
# look/eye：'cam'＝カメラ、(az, el)＝その向き（°、目の真ん中から）
S = lambda **k: k
MAIN = [
    S(id='s1', t=254.50, cut=1, size='kata', face='C3', look='cam', eye='cam', why='明転の途中（白が半分引く）'),
    S(id='ref_ta', t=255.40, cut=2, size='kata', push=1.012, face='C3', look='cam', eye='cam', why='口の基準（た＝あ 1.4）'),
    S(id='s2', t=256.05, cut=2, size='kata', push=1.02, face='C3', look='cam', eye='cam', why='歌えよ！'),
    S(id='s3', t=260.50, cut=3, size='mune', push=1.07, face='SING', look='cam', eye='cam', why='胸上へ引く（を の伸ばし、目線のまま）'),
    S(id='m_ka', t=262.15, cut=4, size='yori', face='C3', look='cam', eye='cam', why='語れよ「か」'),
    S(id='m_ta', t=262.45, cut=4, size='yori', face='C3', look='cam', eye='cam', why='語れよ「た」'),
    S(id='m_re', t=262.75, cut=4, size='yori', face='C3', look='cam', eye='cam', why='語れよ「れ」'),
    S(id='s4', t=263.15, cut=4, size='yori', face='C3', look='cam', eye='cam', why='語れよ！（一段寄り）「よ」'),
    S(id='s5', t=267.50, cut=5, size='yori', face='SING', look=(18, 0), eye=(36, 3), why='記憶を：首 18°＋目で右の灯った字'),
    S(id='s6', t=275.40, cut=6, size='yori', push=1.02, face='C3', look='cam', eye='cam', why='零れど の「ど」：目がカメラへ戻る'),
    S(id='s7', t=277.00, cut=7, size='mune', face='PEAK', look=(-12, 3), eye=(-28, 10), why='彩りが：左上の色を目で見る'),
]
CASEA = [
    S(id='s5A', t=267.50, cut=5, size='yori', face='SING', look='cam', eye='cam', why='案A（全部カメラ目線）の 記憶を'),
    S(id='s7A', t=277.00, cut=7, size='mune', face='PEAK', look='cam', eye='cam', why='案A（全部カメラ目線）の 彩りが'),
]
ENDF = [S(id='s8', t=281.50, cut=8, size='mune', face='C3', look='cam', eye='cam', why='ららららららら「う」')]
ENDVARS = [dict(tag='a', name='(a) C3 の睨みのまま', face=FACES['C3']), dict(tag='b', name='(b) 決意が少しほどける（MAU）', face=FACES['MAU']),
           dict(tag='c', name='(c) 目元だけ緩める', face=FACES['EYESOFT'])]
MATCH = [S(id='mt_yori', t=254.30, cut=1, size='match', face='C3', look='cam', eye='cam', why='C3 の OK の静止画と同じ大きさ'),
         S(id='mt_kata', t=254.60, cut=2, size='kata', face='C3', look='cam', eye='cam', why='肩上')]
FIX5 = [S(id='s5', t=267.50, cut=5, size='yori', face='SING5', look=(26, 0), eye=(36, 3), why='記憶を v2：首 26°＋目 10°（横目の睨みに見えないよう首に多く）')]
FACES['SING5'] = {'怒り': 0.30, 'じと目': 0.15, '笑い': 0.0, '口下': 0.10}
JOBS = {'fix5': FIX5, 'match': MATCH, 'main': MAIN, 'caseA': CASEA, 'endface': ENDF}

# 口：叫び 2 か所は v3a（作者「v3a かなー」）。伸ばしは小さく（暗い穴にしない）。零れど の「ど」は母音を お に（svp は ta）
V = lambda **k: {'a': k.get('a', {}), 'i': k.get('i', {}), 'u': k.get('u', {}), 'e': k.get('e', {}), 'o': k.get('o', {})}
LIPB = [[T(254.95), T(256.47), 1.0], [T(262.0), T(263.53), 1.0],
        [T(259.35), T(261.85), 1.0, V(i={'い': 0.5}, o={'お': 0.6})],
        [T(266.40), T(268.70), 1.0, V(u={'う': 0.5}, o={'お': 0.6})],
        [T(275.22), T(275.75), 1.0, V(e={'え': 0.5}, a={'お': 1.0})],
        [T(280.50), T(283.25), 1.0, V(a={'あ': 0.5}, u={'う': 0.6})]]

# 光：OK の C3（face_front_lab keyfix）と同じ向き。キー＝顔からカメラへ＋上 0.15、rim は face_lab の (0.2,0.9,0.5) を顔に対して同じ向きへ
LIGHT = dict(key=(0.0, -1.0, 0.15), key_e=2.5, rim_dir=(0.495, -0.778, 0.5), rim_energy=6.0, rim_amount=0.9)
from sabi3_board import L_SIDE, R_SIDE      # 手は体の横に下ろす（画には入れない）

def build(stills, light):
    st = sorted(stills, key=lambda s: s['t'])
    ts = [T(s['t']) for s in st]
    bnd = [TS] + [(a + b) / 2 for a, b in zip(ts, ts[1:])] + [TE]
    perf = {k: [] for k in ('look', 'head', 'chest', 'center', 'face', 'handL', 'handR', 'eye', 'eye_inf')}
    cuts = []
    for i, s in enumerate(st):
        a, b = bnd[i], bnd[i + 1]
        pos, tgt, lens = cam_of(s['size'], s.get('push', 1.0), s.get('rise', 0.0))
        camrel = [round(pos[j] - CM[j], 4) for j in range(3)]
        look = camrel if s['look'] == 'cam' else far(*s['look'])
        eye = camrel if s['eye'] == 'cam' else far(*s['eye'])
        ka, kb = a + 0.004, b - 0.004
        for k, v in (('look', look), ('head', (4, 0, 0)), ('chest', (1, 0, 0)), ('center', (0, 0, -0.010)), ('face', fz(FACES[s['face']])),
                     ('handL', L_SIDE), ('handR', R_SIDE), ('eye', eye), ('eye_inf', 1.0)):
            perf[k] += [(ka, v, 'io'), (kb, v, 'io')]
        cuts.append(dict(n=i + 1, a=a, b=b + (0.1 if i == len(st) - 1 else 0), pos=pos, tgt=tgt, lens=lens))
    WIDE = dict(tgt=(0.0, -0.05, 0.84), az=45, el=4, dist=3.5, lens=50)
    over = dict(PERF=perf, CUTS=cuts, WIDE=WIDE, LOOK_K=1.0, EYE_INF=0.0)
    ex = dict(over=over, note_off=OFF, w=W, h=H, dim=1.0, transparent=True, ld=0.7, ad=0.8, twist_max=100, swing_max=40, proj=dict(on=1), cams=['conte'],
              lip_boost=LIPB, face_bones=FACE_BONES, brow_layer=True, brow_hold=['face', 'body'],
              eye_v5=dict(max_rot=30.0, min_cam=0.0, pitch_min=-8.0, pitch_max=16.0), eye_v5_iter=3, mode='stills', stills=ts, phys=False, samples=8)
    ex.update(light)
    return ex

def run_blender(tag, cfg):
    WT = f"{os.environ['LM_WIN_TEMP_WSL']}/lm_sc/{tag}"
    dst = f'out/work/sabi_conte/{tag}'
    assert not os.path.exists(dst), dst
    subprocess.run(['rm', '-rf', WT]); os.makedirs(WT); os.makedirs('out/work/sabi_conte/logs', exist_ok=True)
    wp = lambda p: subprocess.check_output(['wslpath', '-w', p]).decode().strip()
    cfg = dict(cfg, tools=wp(ROOT + '/tools'), root=wp(ROOT), out=wp(WT))
    log = f'{ROOT}/out/work/sabi_conte/logs/{tag}.log'
    B = os.environ['LM_BLENDER']
    json.dump(cfg, open(WT + '/cfg.json', 'w', encoding='utf-8'), ensure_ascii=False)
    cmd = ['flock', LOCK, B, '-b', '--python', wp(ROOT + '/tools/sabi_conte_s2v7face.py'), '--', '@' + wp(WT + '/cfg.json')]
    with open(log, 'w') as lf: rc = subprocess.run(cmd, cwd='/mnt/c', stdout=lf, stderr=subprocess.STDOUT).returncode
    print('rc', rc, flush=True)
    subprocess.run(f'grep -E "^LOG (facevar|look|stills|eye_v5)|Traceback|Error" {log} | cut -c1-300 | head -40', shell=True)
    subprocess.run(['cp', '-r', WT, dst], check=True); subprocess.run(['rm', '-rf', WT])

# ------------------------------------------------------------ 字の層（叩きつけの置き場は 3S v1：歌えよ＝左にまとめる、語れよ＝右）
SLAM_V1 = {'歌': [[-0.58, 0.36, 1.6, 14], [-0.70, -0.08, 1.25, -18], [-0.56, -0.46, 1.35, 10], [-0.34, -0.50, 0.95, -14]],
           '語': [[0.64, 0.38, 1.45, -14], [0.70, -0.04, 1.1, 16], [0.66, -0.44, 1.25, -10], [0.40, -0.52, 0.9, 14]]}     # v4：上下左右の端で切れないよう内へ（v1〜v3 は端で切れた）
SLAM_T = [256.05, 263.15]
LINE_T = [254.50, 260.50, 267.50, 275.40, 277.00, 281.50]
def words(kind):
    if kind == 'slam':
        rg = json.dumps([[t - 0.02, t + 0.045] for t in SLAM_T])
        env = dict(os.environ, LOCK=LOCK, RANGES=rg, LAYERS='text', SW_EXTRA=json.dumps(dict(slam_layout=SLAM_V1), ensure_ascii=False))
        subprocess.run(['bash', 'tools/sabi3_words.sh', os.environ.get('S3V1_SLAM', 's3v1slam4') + '-onlybig_slam_shatter_x2'], env=env, check=True)
    else:
        rg = json.dumps([[t - 0.02, t + 0.045] for t in LINE_T])
        env = dict(os.environ, LOCK=LOCK, RANGES=rg, LAYERS='text ghost')
        subprocess.run(['bash', 'tools/sabi3_words.sh', 's3v1lines-slam_shatter_x2'], env=env, check=True)

if __name__ == '__main__':
    if sys.argv[1] == 'render':
        job = sys.argv[2]
        cfg = build(JOBS[job], LIGHT)
        if job == 'fix5':
            cfg['lip_boost'] = [x if abs(x[0] - T(266.40)) > 1e-6 else [x[0], x[1], 1.0, V(u={'う': 0.4}, o={'お': 0.45})] for x in cfg['lip_boost']]
        if job == 'endface':
            cfg['facevar'] = [dict(tag=v['tag'], face=v['face'], mouth={}, lipk=1.0) for v in ENDVARS]
        run_blender(os.environ.get('S3V1_TAG', 's3v1_' + job), cfg)
    elif sys.argv[1] == 'words':
        words(sys.argv[2])
    elif sys.argv[1] == 'compose':
        import sabi3_v1_compose as CP; CP.main()
