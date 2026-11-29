"""3S 相手役の見立て（out/conte/sabi3/review_counterpart.md「動画の前に作者に見せる静止画」1〜7）の静止画（11-24、動画にしない）。
顔：目で笑う（笑い 0.2〜0.3、眉は怒り 0・C3 の眉の骨は外す）、口わらい 0.30 以下、歯を見せない。275.9 は声の無い 0.5 秒の口を閉じた微笑み。首 20° と 10°。
3D：tools/sabi_conte_s2v9c.py（変えない）。秒はコマの格子に合わせ、静止画ごとに 1 コマずつの区間で姿勢・目線・顔を切り替える（同じ秒の別案は隣のコマで）。
usage: python3 tools/sabi3_v3_stills.py render TAG LOCKNO
       python3 tools/sabi3_v3_stills.py slam LOCKNO          （叩きつけの直し：え を大きく、よ＝右上・！＝右下、語れよ！は左右を返す）
       uv run --with pillow --with numpy python3 tools/sabi3_v3_stills.py boards TAG   → out/conte/sabi3/v3/"""
import json, math, os, subprocess, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
import sabi3_v1_stills as V1
import sabi3_d1 as D1
T, CM, OFF = V1.T, V1.CM, V1.OFF
TS, TE = 96.8, 130.6
def snap(t3):
    k = round((t3 - OFF - TS) * 24); return round(TS + k / 24 + OFF, 4)
MORPHS = ['怒り', 'じと目', '笑い', '口下', '困る', '真面目', 'なごみ', 'にこり', '口上', '下', '口わらい', '見開き', 'む']
def fz(d): return {m: float(d.get(m, 0.0)) for m in MORPHS}
FACE = dict(
    C3={'怒り': 0.8, 'じと目': 0.45, '笑い': 0.1, '口下': 0.3},
    EASE={'真面目': 0.10, 'じと目': 0.08, '見開き': 0.06},                                   # 眉がほどける、笑わない
    EYE={'笑い': 0.25, 'にこり': 0.35, 'なごみ': 0.05},                                       # 目元だけ
    EYEM={'笑い': 0.25, 'にこり': 0.35, 'なごみ': 0.05, '口わらい': 0.20, '口上': 0.25},      # 目元＋口角 弱
    EYEM3={'笑い': 0.30, 'にこり': 0.40, 'なごみ': 0.08, '口わらい': 0.25, '口上': 0.30},     # 目元＋口角（少し強め）
    V2MID={'口わらい': 0.55, 'にこり': 0.45, '口上': 0.25, '笑い': 0.06, '見開き': 0.08},    # 比べる用：v2 の 中
)
S = lambda **k: k
# look/eye：'cam' か (az, el)。az＋＝画の右（本人の左）
LIST = [
    S(id='t1', t=268.20, size='kata', face='C3', look='cam', eye='cam', what='転換 1：268.2 カメラ目線の覚悟（C3）'),
    S(id='t2', t=268.90, size='kata', face='C3', look=(-6, -2), eye=(-28, -6), what='転換 2：268.9 目だけ離れる（画の下の縁の色へ）。顔はまだ覚悟'),
    S(id='t3', t=271.20, size='kata', face='EASE', look=(20, 0), eye=(28, 2), what='転換 3：271.2 別の場所の色へ顔ごと向く。眉がほどける、笑わない'),
    S(id='s1', t=273.00, size='kata', face='EYEM', look=(12, 5), eye=(24, 10), what='歌いながら：273.0 さらの「あ」'),
    S(id='s2', t=275.30, size='kata', face='EYEM', look=(20, 4), eye=(28, 6), what='歌いながら：275.3 零れ「ど」（口は小さく）'),
    S(id='m1', t=275.76, size='kata', face='EYE', look=(20, 4), eye=(28, 6), what='275.9 口を閉じた微笑み：目元だけ／首 20°'),
    S(id='m2', t=275.80, size='kata', face='EYEM', look=(20, 4), eye=(28, 6), what='275.9 口を閉じた微笑み：目元＋口角 弱／首 20°（転換 4）'),
    S(id='m3', t=275.84, size='kata', face='V2MID', look=(20, 4), eye=(28, 6), what='275.9 比べる用：v2 の「中」／首 20°'),
    S(id='m4', t=275.88, size='kata', face='EYE', look=(10, 4), eye=(28, 6), what='275.9 口を閉じた微笑み：目元だけ／首 10°'),
    S(id='m5', t=275.92, size='kata', face='EYEM', look=(10, 4), eye=(28, 6), what='275.9 口を閉じた微笑み：目元＋口角 弱／首 10°'),
    S(id='m6', t=275.96, size='kata', face='V2MID', look=(10, 4), eye=(28, 6), what='275.9 比べる用：v2 の「中」／首 10°'),
    S(id='s3', t=276.50, size='kata', face='EYEM', look=(15, 6), eye=(22, 12), what='歌いながら：276.5 彩りの「ろ」'),
    S(id='p1', t=277.00, size='kata', face='EYEM', look=(12, 6), eye=(18, 14), what='頂点 277.0：肩上（顔に色の光を当てる版）'),
    S(id='p2', t=277.04, size='mune', face='EYEM', look=(12, 6), eye=(18, 14), what='頂点 277.0：v3 の胸上'),
    S(id='s4', t=281.50, size='kata', face='EYEM', look=(15, 4), eye=(22, 6), what='歌いながら：281.5 舞「う」（う 0.3）'),
    S(id='e1', t=282.80, size='kata', face='EYEM', look=(18, -2), eye=(26, -7), what='終わり：282.8 褪せて零れはじめた色を見て微笑む'),
    S(id='e2', t=283.60, size='kata', face='EYEM', look=(18, -2), eye=(26, -7), what='終わり：283.6 声の後、口を閉じた微笑み（1A\' へ食い込む）'),
]
for s in LIST: s['t'] = snap(s['t'])
# C3 の眉の骨：268.95 まで 1 → 271.1 で 0.2 → 272.0 で 0
FBW = [[TS, 1.0], [T(269.0), 1.0], [T(271.1), 0.2], [T(271.3), 0.2], [T(272.0), 0.0], [TE, 0.0]]

def build():
    st = sorted(LIST, key=lambda s: s['t']); ts = [T(s['t']) for s in st]
    bnd = [TS] + [(a + b) / 2 for a, b in zip(ts, ts[1:])] + [TE]
    pf = {k: [] for k in ('look', 'head', 'chest', 'center', 'face', 'handL', 'handR', 'eye', 'eye_inf')}
    cuts = []
    for i, s in enumerate(st):
        a, b = bnd[i], bnd[i + 1]
        pos, tgt, lens = V1.cam_of(s['size']); camrel = [round(pos[j] - CM[j], 4) for j in range(3)]
        look = camrel if s['look'] == 'cam' else V1.far(*s['look']); eye = camrel if s['eye'] == 'cam' else V1.far(*s['eye'])
        hd = (4, 0, 0) if s['face'] == 'C3' else (2, 0, 0)
        for k, v in (('look', look), ('head', hd), ('chest', (1, 0, 0)), ('center', (0, 0, -0.010)), ('face', fz(FACE[s['face']])),
                     ('handL', D1.L_SIDE), ('handR', D1.R_SIDE), ('eye', eye), ('eye_inf', 1.0)):
            pf[k] += [(a + 0.002, v, 'io'), (b - 0.002, v, 'io')]
        cuts.append(dict(n=i + 1, a=a, b=b + (0.1 if i == len(st) - 1 else 0), pos=pos, tgt=tgt, lens=lens))
    ex = D1.build()
    ex['over'] = dict(PERF=pf, CUTS=cuts, WIDE=ex['over']['WIDE'], LOOK_K=1.0, EYE_INF=0.0)
    ex.pop('face_bones', None)
    ex['face_bones_t'] = V1.FACE_BONES; ex['face_bones_w'] = FBW
    # 後半の歌う口は 0.5 倍（微笑みと重ねる）。前半（〜268.8）はそのまま
    ex['lip_boost'] = [[l[0], l[1], l[2] * (0.5 if l[0] >= T(268.9) else 1.0)] + l[3:] for l in ex['lip_boost']]
    ex.update(w=960, h=540, mode='stills', stills=ts, phys=False, samples=8, cams=['conte'])
    return ex

# 叩きつけ（相手役：え を 歌 の 6 割まで大きく、よ＝右上・！＝右下。語れよ！は左右を返す：語＝右、れよ！＝左。顔は目だけ避け、頬・髪・肩には掛けてよい）
SLAM_V3 = {'歌': [[-0.56, 0.24, 2.3, 14], [-0.58, -0.36, 1.45, -16], [0.58, 0.26, 2.0, 10], [0.62, -0.38, 1.7, -14]],
           '語': [[0.56, 0.24, 2.3, -14], [-0.60, 0.26, 1.5, 16], [-0.56, -0.30, 1.95, -10], [-0.66, -0.66, 1.2, 14]]}
def slam(ln):
    env = dict(os.environ, LOCK=f'{V1.SP}/bl{ln}.lock', RANGES=json.dumps([[254.9, 257.6], [261.9, 264.6]]), LAYERS='text',
               SW_EXTRA=json.dumps(dict(slam_layout=SLAM_V3), ensure_ascii=False))
    subprocess.run(['bash', 'tools/sabi3_words.sh', 's3v3slam-onlybig_slam_shatter_x2', '480', '270'], env=env, check=True)

if __name__ == '__main__':
    if sys.argv[1] == 'render': D1.run_blender(sys.argv[2], build(), sys.argv[3])
    elif sys.argv[1] == 'slam': slam(sys.argv[2])
    elif sys.argv[1] == 'list':
        for s in LIST: print(s['id'], s['t'], T(s['t']))
    elif sys.argv[1] == 'boards':
        import sabi3_v3_boards as BB; BB.main(sys.argv[2])
