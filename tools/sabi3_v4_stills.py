"""3S v4：さらさら 268.6〜 を「題字のすくう手のポーズのまま止め、カメラと世界が動き、色が立ち上る」（作者 11-24）の静止画。
相手役の見立て out/conte/sabi3/review_frozen_pose.md の 5 カット割り（§3）と §5 の静止画。
姿勢：scenes/scoop.py の形を測り（tools/s3v4_scoop_measure.py）、腕は IK（手首の目標＋pole）で解き直す。指は測った局所回転（SCOOP）。
      体は全部の静止画で同じ（呼吸 0、物理なし）。口パクなし（note_off で音を外す）。顔は閉じた口、最後だけ口角（口上・にやり）。
3D：tools/sabi_conte_s3v4.py（s2v9c の複製＋指 SCOOP＋3D の字の世界 tools/s3v4_world.py）。
各静止画は「描くコマ（体は同じなので何でもよい）」と「世界の時刻 wt」と「カメラ」を別に持つ。
usage: python3 tools/sabi3_v4_stills.py render main|face LOCKNO   → out/work/sabi_conte/s3v4_<job>/
       uv run --with pillow --with numpy python3 tools/sabi3_v4_boards.py"""
import json, math, os, subprocess, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
import sabi3_v1_stills as V1
import sabi3_d1 as D1
from sabi3_board import Hd
OFF = V1.OFF; TS, TE = 96.8, 130.6
def T(t3): return round(t3 - OFF, 4)
MEAS = json.load(open('out/work/sabi_conte/s3v4_measure/s3v4_measure.json'))
def hand(s):
    m = MEAS[s]; return Hd([round(x, 4) for x in m['p']], m['f'], m['n'], m['pole'], 'SCOOP')
H_L, H_R = hand('.L'), hand('.R')
FQ = {s: MEAS[s]['fq'] for s in ('.L', '.R')}
MORPHS = ['怒り', 'じと目', '笑い', '口下', '困る', '真面目', 'なごみ', 'にこり', '口上', '下', '口わらい', 'にやり', 'まばたき']
def fz(d): return {m: float(d.get(m, 0.0)) for m in MORPHS}
FACE0 = {}                                             # 閉じた口・素の目（目は開いて光が入る）
SMILE = {'S1': {'口上': 0.45}, 'S2': {'口上': 0.75, 'にやり': 0.18}}     # 口角だけ（口わらいは歯が出るので使わない）

def az_pos(az, d, z, y0=-0.03):
    a = math.radians(az); return (round(d * math.sin(a), 4), round(y0 - d * math.cos(a), 4), z)
# ---- カメラ（世界、m。彼女は原点に -Y を向いて立つ。az は正面 0 から本人の左回りに増える＝回る向きは一方向）
CAM = dict(
    title=dict(pos=(0.0, -2.361, 1.632), tgt=(0.0, -0.174, 1.257), lens=110),                     # 題字と同じ（scenes/scoop.py の値を 1/14.4）
    c1b=dict(pos=(0.0, -2.33, 1.627), tgt=(0.0, -0.174, 1.257), lens=110),                          # 1：ごくゆっくり寄る（3% の途中）
    c2=dict(pos=az_pos(165, 1.25, 1.62), tgt=(-0.25, -6.0, 0.55), lens=28),                         # 2：斜め後ろ・肩ごし（左肩）、上がりながら回る（途中）
    c3a=dict(pos=(-2.0, -0.40, 1.16), tgt=(0.0, -0.40, 1.03), lens=50),                             # 3：真横（本人の右）、顔は上の縁で切れる
    c3b=dict(pos=(-2.0, -0.40, 1.16), tgt=(-0.15, -0.48, 0.62), lens=85),                             # 3：零れ→ど で下へ振った所
    c4a=dict(pos=az_pos(300, 4.2, 0.30), tgt=(-0.2, -0.2, 0.75), lens=35),                          # 4：低い斜め前の遠く、小さい全身（逆光）
    c4b=dict(pos=az_pos(300, 4.2, 0.30), tgt=(0.3, 0.4, 1.95), lens=35),                            # 4：昇る色とあおり上げた頂点
    c5=dict(pos=az_pos(335, 0.72, 1.41), tgt=(0.0, -0.03, 1.39), lens=85),                         # 5：鼻から鎖骨の寄り（本命、目は見せない）
    c5e=dict(pos=az_pos(335, 0.90, 1.46), tgt=(0.0, -0.03, 1.43), lens=85),                        # 5：比べる用、目まで見せる
)
S = lambda **k: k
MAIN = [
    S(id='p_title', wt=269.5, cam='title', what='姿勢の確かめ：題字の画角そのまま（3S の体・光、灰の世界）'),
    S(id='c1a', wt=269.5, cam='title', what='1 さらさら① 269.5：題字と同じ画角、灰の世界'),
    S(id='c1b', wt=270.6, cam='c1b', what='1 さらさら① 270.6：最初の色が一つ（足もとの奥）'),
    S(id='c2', wt=271.8, cam='c2', what='2 さらさら② 271.8：斜め後ろ・肩ごし、遠くに色'),
    S(id='c3a', wt=273.5, cam='c3a', what='3 さらさら③ 273.5：真横、手は色を背にした影'),
    S(id='c3b', wt=275.6, cam='c3b', what='3 零れど 275.6：落ちた灰の字が ど で色に変わり昇る'),
    S(id='c4a', wt=276.6, cam='c4a', what='4 彩りが 276.6：小さい全身の影、昇る色とあおり上げ'),
    S(id='c4b', wt=278.5, cam='c4b', what='4 刹那の 278.5：色の頂点'),
    S(id='c5a', wt=280.8, cam='c5', what='5 舞う 280.8：鼻から鎖骨、閉じた口'),
    S(id='c5b', wt=282.5, cam='c5', what='5 舞う 282.5：口角（本命 S1）'),
    S(id='h1', wt=283.6, cam='c5', what='渡し 283.6：色が褪せはじめ、口角はそのまま'),
    S(id='h2', wt=285.5, cam='title', what='渡し 285.5 ふたつ：題字の画角、灰の字が手に落ちる'),
]
FACEJ = [
    S(id='f5a', wt=280.8, cam='c5', what='鼻から下：280.8 閉じた口'),
    S(id='f5b', wt=282.5, cam='c5', what='鼻から下：282.5 口角'),
    S(id='f5ea', wt=280.8, cam='c5e', what='目まで：280.8 閉じた口'),
    S(id='f5eb', wt=282.5, cam='c5e', what='目まで：282.5 口角'),
]
FACE_OF = {'c5b': SMILE['S1'], 'h1': SMILE['S1']}
LOOK = V1.far(4, -6)          # 頭：ほぼ正面、少し下（手の方）。全部の静止画で同じ
EYE = V1.far(26, 12)          # 目：本人の左上の色（カメラは本人の右側から寄るので外れる）
JOBS = {'main': MAIN, 'face': FACEJ}

def build(lst):
    # 描くコマ：3S 256.0 から 0.25 秒おき（体・顔は全部同じなので、コマは区切りに使うだけ）
    for i, s in enumerate(lst): s['t'] = round(TS + OFF + 2.0 + i * 0.25 + 0.0001, 4); s['t'] = round(round((s['t'] - OFF - TS) * 24) / 24 + TS + OFF, 4)
    st = lst; ts = [T(s['t']) for s in st]
    bnd = [TS] + [(a + b) / 2 for a, b in zip(ts, ts[1:])] + [TE]
    pf = {k: [] for k in ('look', 'head', 'chest', 'center', 'face', 'handL', 'handR', 'eye', 'eye_inf')}
    cuts = []; wt = {}
    for i, s in enumerate(st):
        a, b = bnd[i], bnd[i + 1]; c = CAM[s['cam']]
        fc = dict(FACE0); fc.update(FACE_OF.get(s['id'], {}))
        for k, v in (('look', LOOK), ('head', (2, 0, 0)), ('chest', (4, 0, 0)), ('center', (0, 0, 0)), ('face', fz(fc)),
                     ('handL', H_L), ('handR', H_R), ('eye', EYE), ('eye_inf', 1.0)):
            pf[k] += [(a + 0.002, v, 'io'), (b - 0.002, v, 'io')]
        cuts.append(dict(n=i + 1, a=a, b=b + (0.1 if i == len(st) - 1 else 0), pos=c['pos'], tgt=c['tgt'], lens=c['lens']))
        wt['%.4f' % T(s['t'])] = s['wt']
    ex = dict(over=dict(PERF=pf, CUTS=cuts, WIDE=dict(tgt=(0.0, -0.05, 0.84), az=45, el=4, dist=3.5, lens=50), LOOK_K=1.0, EYE_INF=0.0,
                        BREATH=dict(period=3.4, chest=0.0, center=0.0)),
              note_off=1000.0, w=960, h=540, dim=1.0, transparent=True, ld=0.7, ad=0.8, twist_max=100, swing_max=40, proj=dict(on=1), cams=['conte'],
              eye_v5=dict(max_rot=36.0, min_cam=0.0, pitch_min=-8.0, pitch_max=16.0), eye_v5_iter=3,
              mode='stills', stills=ts, phys=False, samples=16, finger_quats=FQ, world3d=True, world_t=wt)
    ex.update(V1.LIGHT)
    return ex

def run_blender(tag, cfg, ln):
    WT = f"{os.environ['LM_WIN_TEMP_WSL']}/lm_sc/{tag}"
    dst = f'out/work/sabi_conte/{tag}'
    if os.path.exists(dst): subprocess.run(['rm', '-rf', dst])
    subprocess.run(['rm', '-rf', WT]); os.makedirs(WT); os.makedirs('out/work/sabi_conte/logs', exist_ok=True)
    wp = lambda p: subprocess.check_output(['wslpath', '-w', p]).decode().strip()
    cfg = dict(cfg, tools=wp(ROOT + '/tools'), root=wp(ROOT), out=wp(WT))
    log = f'{ROOT}/out/work/sabi_conte/logs/{tag}.log'
    B = os.environ['LM_BLENDER']
    json.dump(cfg, open(WT + '/cfg.json', 'w', encoding='utf-8'), ensure_ascii=False)
    cmd = ['flock', f'{V1.SP}/bl{ln}.lock', B, '-b', '--python', wp(ROOT + '/tools/sabi_conte_s3v4.py'), '--', '@' + wp(WT + '/cfg.json')]
    with open(log, 'w') as lf: rc = subprocess.run(cmd, cwd='/mnt/c', stdout=lf, stderr=subprocess.STDOUT).returncode
    print('rc', rc, flush=True)
    subprocess.run(f'grep -E "^LOG (w3|eye_v5 iter|stills done|pole_angle)|Traceback|Error" {log} | cut -c1-300 | head -30', shell=True)
    subprocess.run(['cp', '-r', WT, dst], check=True); subprocess.run(['rm', '-rf', WT])
    json.dump({s['id']: dict(s, T=T(s['t'])) for s in JOBS[tag.split('_')[-1]]}, open(dst + '/stills.json', 'w'), ensure_ascii=False, indent=0)

if __name__ == '__main__':
    if sys.argv[1] == 'render':
        job = sys.argv[2]; cfg = build(JOBS[job])
        if job == 'face':
            cfg['facevar'] = [dict(tag='C0', face=fz({}), mouth={}, lipk=0.0), dict(tag='S1', face=fz(SMILE['S1']), mouth={}, lipk=0.0),
                              dict(tag='S2', face=fz(SMILE['S2']), mouth={}, lipk=0.0)]
        run_blender('s3v4_' + job, cfg, sys.argv[3])
