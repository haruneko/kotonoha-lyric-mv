"""3S（最後のサビ 254.1〜283.2）の絵コンテ 3 案を「カットの一枚絵」で（作者 11-23「三案ともカットの一枚絵で作って欲しい」）。
作者が決めたこと：間奏の白（254.0）からの明転で決め顔 C3（口 v3a・前髪越しの眉 0.5）。正面・カメラ目線（全曲で初めて）。歌えよ！語れよ！は叩きつけ。
全曲でいちばん色の多い星空（暖色と全部の色相はここで初めて）。3S＝1S の +155.2941 秒。
案ごとに違えるもの（未決）：カメラ、星空の写し具合、字の置き場。
  案 A「真正面の一本道」：カメラは正面の軸の上で寄り引きだけ。字と色は顔のまわりに左右対称
  案 B「寄りから空へ」：目の寄りから始め、画の大きさを大きく振る（目だけ → 全曲でいちばん広い引き → 寄り → 空へ）。星空は少しずつ見せる
  案 C「左右に振る」：顔を画の左右の 1/3 に置き、空いた側の空に色と字。歌えよ！と語れよ！で左右逆（1S の作者の注文を正面でやる）
作り：3D は tools/sabi_conte.py（腕は IK、頭は見る点、眉は cfg face_bones で C3 の形）、口は note_off で 3S の音、歌えよ！語れよ！は lip_boost（v3a）。
     眉だけの層（brow_layer）を 0.5 で重ねる。歌詞は tools/sabi3_words.sh（行だけ s3lines、叩きつけだけ s3slam_<案>）。2D（星空・色）はこのファイル。
usage: python3 tools/sabi3_board.py render A|B|C [lock 1|2]     → out/work/sabi_conte/s3b_<案>/
       python3 tools/sabi3_board.py slam A|B|C [lock 1|2]       → out/work/sabi_words/s3slam_<案>-onlybig_slam_shatter_x2/
       uv run --with pillow python3 tools/sabi3_board.py board A|B|C → out/conte/sabi3/<案>/cut*.png、out/conte/sabi3/board_<案>.jpg"""
import colorsys, json, math, os, random, subprocess, sys
ROOT = os.environ['LM_ROOT']; sys.path.insert(0, ROOT + '/tools'); os.chdir(ROOT)
SP = os.environ['LM_TMP']
OFF = 155.2941
TS, TE = 96.8, 130.6
def T(t3): return round(t3 - OFF, 4)            # 3S の秒 → 1 番の秒（sabi_conte の時間軸）
CM = (0.0, -0.003, 1.316)                        # 胸の座標の原点（世界）
W, H, FPS = 960, 540, 24

# ------------------------------------------------------------ 顔（モーフ）
ALLM = ['怒り', 'じと目', '笑い', '口下', '困る', '真面目', 'なごみ', 'にこり', '口上', 'まばたき', '下']
def fz(d): return {m: float(d.get(m, 0.0)) for m in ALLM}
FACES = dict(
    C3={'怒り': 0.8, 'じと目': 0.45, '笑い': 0.1, '口下': 0.3},          # 決め顔（作者 11-22「C3 かな？」）
    SING={'怒り': 0.45, 'じと目': 0.22, '笑い': 0.08, '口下': 0.15},      # 歌い上げる：C3 を弱めた決意
    KOBORE={'怒り': 0.35, '困る': 0.30, 'じと目': 0.12},                  # 零れど：零れても睨む（悲しみを混ぜる）
    PEAK={'怒り': 0.22, '真面目': 0.25, '笑い': 0.06},                    # 彩りが：目を開いて受ける
    MAU={'怒り': 0.12, 'なごみ': 0.22, 'にこり': 0.12},                   # 舞う：決意のまま少しほどける
)
FACE_BONES = [['眉.L', 'Y', -15, [0, 0, -0.022]], ['眉.R', 'Y', 15, [0, 0, -0.022]]]     # C3 の眉（tools/face_front.py と同じ値）

# 手：体の横に下ろす（画には入れない。IK の目標）
def nz(v):
    l = math.sqrt(sum(x * x for x in v)); return [round(x / l, 4) for x in v]
def Hd(p, f, n, pole, h): return dict(p=p, f=nz(f), n=nz(n), pole=nz(pole), h=h)
L_SIDE = Hd([0.190, -0.135, -0.420], [0.10, -0.15, -0.97], [-0.92, 0.35, 0.0], [0.4, 1.0, -0.2], 'RELAX')
R_SIDE = Hd([-0.190, -0.135, -0.420], [-0.10, -0.15, -0.97], [0.92, 0.35, 0.0], [-0.4, 1.0, -0.2], 'RELAX')

# ------------------------------------------------------------ 案
# カット：dict(a, b, t＝代表のコマ, ly＝歌詞, cam=(pos, tgt, lens), face, look（None＝カメラを見る）, head（うなずき＋で顎を引く, 左右, 傾き）, chest（前傾, 傾き, ひねり）,
#             sky=dict(amt 星の量, field 色の場, white 明転の白, bright 頂点の明るさ, rise 昇る色, fall 零れる色, swirl 舞う色, side 色の寄る側 -1/0/1),
#             lyr＝行の置き場の希望（'top' 'bottom' 'left' 'right' 'none'）, why＝目的の 1 行)
def C(a, b, t, ly, cam, face, why, sky, lyr='top', look=None, head=(4, 0, 0), chest=(1, 0, 0)):
    return dict(a=a, b=b, t=t, ly=ly, cam=cam, face=face, why=why, sky=sky, lyr=lyr, look=look, head=head, chest=chest)
S = dict
PLAN = {
 'A': dict(title='案A「真正面の一本道」', sub='カメラは正面の軸の上で寄り引きだけ（横へ回らない）。字と色は顔のまわりに左右対称。星空は最初から画いっぱい、引くたびに色の量が増える',
   cuts=[C(254.1, 255.0, 254.55, '（明転）', ((0, -1.15, 1.49), (0, -0.05, 1.47), 50), 'C3', '白の中から決め顔が浮かぶ。全曲で初めて目が合う', S(amt=0.6, field=0.6, white=0.55), 'none'),
         C(255.0, 256.47, 256.05, '歌えよ！', ((0, -2.05, 1.52), (0, -0.05, 1.50), 50), 'C3', '少し引いた正面。叫びの字が顔の左右の空に叩きつく（1S より広い）', S(amt=0.85, field=0.8), 'none'),
         C(256.47, 262.0, 259.0, 'らららららら', ((0, -2.3, 1.50), (0, -0.05, 1.80), 35), 'SING', 'まっすぐ引く。彼女は画の下 1/3、全部の色相の星空が初めて画を埋める', S(amt=1.0, field=1.0), 'top'),
         C(262.0, 263.53, 263.15, '語れよ！', ((0, -0.80, 1.48), (0, -0.05, 1.47), 50), 'C3', '正面へ一気に寄る。顔が画を占め、字は四隅に叩きつく', S(amt=0.9, field=0.9), 'none'),
         C(263.53, 269.0, 266.0, 'ららららららら', ((0, -1.40, 1.50), (0, -0.05, 1.47), 50), 'SING', '寄りのまま目を外さない。行は顔の横、色は後ろでゆっくり流れる', S(amt=0.9, field=0.9), 'bottom'),
         C(269.0, 275.7, 274.6, 'らららららららら', ((0, -1.75, 1.48), (0, -0.05, 1.52), 50), 'KOBORE', '零れた色が下から昇っていく（落ちずに舞い上がる）。正面のまま', S(amt=0.9, field=0.9, rise=1.0), 'top'),
         C(275.7, 277.94, 277.3, '彩りが', ((0, -2.75, 1.50), (0, -0.05, 1.95), 35), 'PEAK', 'いちばん明るい所で 1 拍止める。空いっぱいの色', S(amt=1.0, field=1.0, bright=1.0), 'top'),
         C(277.94, 283.2, 281.5, 'ららららららら', ((0, -3.3, 1.55), (0, -0.05, 2.35), 28), 'MAU', '大きく引いて空へ。色が舞い昇り、1A\' の星空へ渡す', S(amt=1.0, field=1.0, swirl=1.0), 'top')]),
 'B': dict(title='案B「寄りから空へ」', sub='目だけの寄りから始め、画の大きさを大きく振る（目 → 全曲でいちばん広い引き → 寄り → 空へ）。星空は少しずつ見せ、引きの 1 枚で一気に開く',
   cuts=[C(254.1, 255.0, 254.55, '（明転）', ((0, -0.60, 1.49), (0, -0.05, 1.475), 85), 'C3', '白から最初に出るのは目だけ。目が合うことを画の全部にする', S(amt=0.3, field=0.4, white=0.4), 'none'),
         C(255.0, 256.47, 256.05, '歌えよ！', ((0, -1.10, 1.49), (0, -0.05, 1.46), 50), 'C3', '肩から上の寄り。字が画の縁を埋め、空はまだ字の隙間に少し', S(amt=0.5, field=0.5), 'none'),
         C(256.47, 262.0, 259.5, 'らららららら', ((0, -3.3, 1.55), (0, -0.05, 2.55), 24), 'SING', '全曲でいちばん広い引きへ切る。小さな彼女の上に色の星空が開く', S(amt=1.0, field=1.0), 'top'),
         C(262.0, 263.53, 263.15, '語れよ！', ((0, -1.65, 1.50), (0, -0.05, 1.48), 50), 'C3', '胸から上の正面へ戻る。字は空に散って叩きつく', S(amt=0.9, field=0.9), 'none'),
         C(263.53, 269.0, 266.5, 'ららららららら', ((0, -1.05, 2.05), (0, -0.05, 1.42), 50), 'SING', '少し上から。顎を引いて上目でこちらを見る（見下さない決意の角度）', S(amt=0.9, field=0.9), 'right'),
         C(269.0, 275.7, 274.6, 'さらさら…零れど', ((0.70, 1.60, 1.75), (-0.30, -1.5, 1.90), 35), 'KOBORE', '肩越しに彼女の見る先。零れた色が下から空へ昇る（このカットだけ目線を外す）', S(amt=0.9, field=0.9, rise=1.0), 'left', look=[0.0, -2.0, 0.9], head=(0, 0, 0)),
         C(275.7, 277.94, 277.3, '彩りが', ((0, -0.85, 1.48), (0, -0.05, 1.47), 50), 'PEAK', '顔の寄り。いちばん明るい色が顔を照らす所で 1 拍止める', S(amt=1.0, field=1.0, bright=1.0), 'none'),
         C(277.94, 283.2, 281.5, 'ららららららら', ((0, -2.0, 1.60), (0, -0.05, 2.20), 28), 'MAU', 'カメラが上がり、彼女は画の下へ抜ける。画は色の空だけに（1A\' へ）', S(amt=1.0, field=1.0, swirl=1.0), 'top')]),
 'C': dict(title='案C「左右に振る」', sub='顔を画の左右 1/3 に置き、空いた側の空に色と字を集める。歌えよ！と語れよ！で左右逆（1S の作者の注文を正面の目線でやる）。頂点だけ真ん中',
   cuts=[C(254.1, 255.0, 254.55, '（明転）', ((0, -1.20, 1.49), (0, -0.05, 1.47), 50), 'C3', '白から真正面の決め顔（ここだけ真ん中）', S(amt=0.6, field=0.6, white=0.55), 'none'),
         C(255.0, 256.47, 256.05, '歌えよ！', ((-0.80, -1.45, 1.50), (-0.18, 0.05, 1.50), 50), 'C3', '顔は画の右 1/3、斜め前から目線。左の空に叫びの字', S(amt=0.85, field=0.85, side=-1), 'none', chest=(1, 0, -8)),
         C(256.47, 262.0, 259.5, 'らららららら', ((-1.2, -2.0, 1.52), (-0.36, 0.20, 1.75), 35), 'SING', '同じ側へ流れて引く。左に色の星空が広がる', S(amt=1.0, field=1.0, side=-1), 'left', chest=(1, 0, -10)),
         C(262.0, 263.53, 263.15, '語れよ！', ((0.80, -1.45, 1.50), (0.18, 0.05, 1.50), 50), 'C3', '左右逆：顔は画の左 1/3、右の空に字', S(amt=0.9, field=0.9, side=1), 'none', chest=(1, 0, 8)),
         C(263.53, 269.0, 266.5, 'ららららららら', ((1.2, -2.0, 1.52), (0.36, 0.20, 1.72), 35), 'SING', '右へ流れて引く。右の空に色と行', S(amt=1.0, field=1.0, side=1), 'right', chest=(1, 0, 10)),
         C(269.0, 272.4, 271.0, 'さらさら さらさら', ((1.0, -1.35, 1.49), (0.25, 0.10, 1.50), 50), 'KOBORE', '顔は左 1/3。右の空から色がさらさら零れ落ちる', S(amt=0.9, field=0.9, side=1, fall=1.0), 'right', chest=(1, 0, 10)),
         C(272.4, 275.7, 274.6, 'らららららららら', ((1.0, -1.35, 1.49), (0.25, 0.10, 1.50), 50), 'KOBORE', '同じ画で、零れた色が逆に昇りはじめる（落ちずに舞い上がる）', S(amt=0.9, field=0.9, side=1, rise=1.0), 'right', chest=(1, 0, 10)),
         C(275.7, 277.94, 277.3, '彩りが', ((0, -2.6, 1.50), (0, -0.05, 1.90), 35), 'PEAK', '真ん中へ戻る。いちばん明るい所で 1 拍止める（左右の色が一つに）', S(amt=1.0, field=1.0, bright=1.0), 'top'),
         C(277.94, 283.2, 281.5, 'ららららららら', ((-0.8, -3.2, 1.55), (-0.55, -0.05, 2.30), 28), 'MAU', '引いて空へ。顔は右下、左上へ色が舞い昇る', S(amt=1.0, field=1.0, swirl=1.0, side=-1), 'left', chest=(1, 0, -6))]),
}
SLAM_T = {'歌': 256.05, '語': 263.15}

def cam_dict(n, a, b, cam):
    pos, tgt, lens = cam
    return dict(n=n, a=T(a), b=T(b), pos=tuple(pos), tgt=tuple(tgt), lens=lens)

def build(p):
    perf = {k: [] for k in ('look', 'head', 'chest', 'center', 'face', 'handL', 'handR')}
    cuts = []
    pl = PLAN[p]['cuts']
    for i, c in enumerate(pl):
        pos = c['cam'][0]
        look = c['look'] or [round(x - y, 4) for x, y in zip(pos, CM)]
        # 首の向き（胸に対して）の検算：45° を越えない
        yaw = 1.0 * math.degrees(math.atan2(look[0], -look[1])) + c['head'][1]
        assert abs(yaw - c['chest'][2]) <= 45, (p, i, yaw, c['chest'][2])
        ka = TS if i == 0 else T(c['a']) + 0.30
        kb = TE if i == len(pl) - 1 else T(c['b']) - 0.04
        for k, v in (('look', look), ('head', c['head']), ('chest', c['chest']), ('center', (0, 0, -0.010)),
                     ('face', fz(FACES[c['face']])), ('handL', L_SIDE), ('handR', R_SIDE)):
            perf[k] += [(ka, v, 'io'), (kb, v, 'io')]
        cuts.append(cam_dict(i + 1, c['a'], c['b'], c['cam']))
    cuts[0]['a'] = TS; cuts[-1]['b'] = TE + 0.1
    WIDE = dict(tgt=(0.0, -0.05, 0.84), az=45, el=4, dist=3.5, lens=50)
    over = dict(PERF=perf, CUTS=cuts, WIDE=WIDE, LOOK_K=1.0, EYE_INF=0.0)
    ex = dict(over=over, note_off=OFF, w=W, h=H, key=(0.25, -0.90, 0.45), key_e=2.5, dim=1.0, rim_dir=(-0.35, 0.85, 0.40), rim_energy=6.0, rim_amount=0.9,
              transparent=True, hair_clamp=[0.80, 0.82, 0.92], ld=0.7, ad=0.8, twist_max=100, swing_max=40, proj=dict(on=1), cams=['conte'], phys=True,
              lip_boost=[[T(254.95), T(256.47), 1.0], [T(262.0), T(263.53), 1.0]], face_bones=FACE_BONES, brow_layer=True, brow_hold=['face', 'body'])
    return ex, [T(c['t']) for c in pl]

# ------------------------------------------------------------ 叩きつけの置き場（案ごと。横＝画面半幅比、縦＝画面半高比、字の高さ（画面の高さ≒4.8）、傾き°）
SLAM_LAYOUTS = {
 'A': {'歌': [[-0.62, 0.40, 2.2, 14], [-0.70, -0.46, 1.5, -20], [0.62, -0.44, 1.7, 12], [0.70, 0.36, 2.0, -16]],
       '語': [[-0.74, 0.48, 1.9, -14], [-0.80, -0.52, 1.4, 18], [0.76, -0.50, 1.6, -10], [0.82, 0.40, 1.9, 16]]},
 'B': {'歌': [[-0.70, 0.46, 2.0, 15], [-0.76, -0.50, 1.4, -22], [0.70, -0.48, 1.6, 12], [0.78, 0.38, 1.9, -16]],
       '語': [[-0.62, 0.44, 2.3, -14], [-0.34, -0.62, 1.5, 18], [0.34, -0.62, 1.6, -10], [0.66, 0.40, 2.0, 16]]},
 'C': {'歌': [[-0.62, 0.42, 2.3, 14], [-0.72, -0.42, 1.6, -22], [-0.22, -0.60, 1.6, 12], [-0.12, 0.50, 1.8, -14]],
       '語': [[0.22, 0.46, 2.2, -14], [0.72, 0.42, 1.6, 18], [0.34, -0.56, 1.7, -12], [0.80, -0.30, 1.9, 16]]},
}

# ------------------------------------------------------------ 2D：星空（世界の向きに固定した星を、そのカットのカメラで写す）
PAL = [(255, 170, 84), (255, 214, 150), (255, 122, 92), (236, 104, 140), (200, 124, 232), (112, 150, 255), (60, 190, 190), (132, 212, 140)]   # 琥珀・淡い金・朱・薔薇・菫・青・青緑・若草
def vec_of(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return (math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))      # yaw 0＝彼女の後ろ（正面のカメラから見える空）
STARS = None
def stars():
    global STARS
    if STARS is None:
        rng = random.Random(3303); STARS = []
        import sb_v7_panels as SB
        pool = SB.POOL
        for i in range(16000):
            # 天の川の帯（左下→右上へ傾いた大円）に寄せる
            yaw = rng.uniform(-180, 180)
            band = 22 * math.sin(math.radians(yaw)) + 18
            pitch = band + rng.gauss(0, 14) if rng.random() < 0.45 else math.degrees(math.asin(rng.uniform(-0.6, 1.0)))
            gly = rng.random() < 0.035
            STARS.append(dict(v=vec_of(yaw, pitch), c=PAL[rng.randrange(len(PAL))], b=rng.uniform(0.35, 1.0), r=rng.random(),
                              s=rng.choice((1.0, 1.0, 1.0, 1.4, 1.4, 1.9, 2.5)), gly=gly, ch=pool[rng.randrange(len(pool))], gs=rng.uniform(7, 13), rot=rng.uniform(-15, 15)))
    return STARS
def cam_basis(rec):
    Fv = rec['cam']['fwd']; lens = rec['cam']['lens']
    def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    def nzv(a): l = math.sqrt(sum(x * x for x in a)); return [x / l for x in a]
    R = nzv(cross(Fv, [0, 0, 1])); U = cross(R, Fv)
    return Fv, R, U, lens
def proj_dir(basis, v):
    Fv, R, U, lens = basis
    z = sum(a * b for a, b in zip(v, Fv))
    if z <= 0.05: return None
    k = lens / 36.0
    return (0.5 + sum(a * b for a, b in zip(v, R)) / z * k) * W, (0.5 - sum(a * b for a, b in zip(v, U)) / z * k * W / H) * H
def mixc(a, b, k): return tuple(int(x + (y - x) * k) for x, y in zip(a, b))

def sky(rec, sk):
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    basis = cam_basis(rec)
    amt, field, side = sk.get('amt', 1.0), sk.get('field', 1.0), sk.get('side', 0)
    # 地の階調：縦は世界の上下（カメラの向きで動く）。上 深い紺 → 地平 葡萄色 → 下 暗い紫
    img = Image.new('RGBA', (W, H)); px = img.load()
    g = Image.new('RGB', (1, 64)); gp = g.load()
    for j in range(64):
        y = (j + 0.5) / 64 * H
        x = W / 2
        # この画素の向きの仰角
        Fv, R, U, lens = basis; k = lens / 36.0
        u = (x / W - 0.5) / k; v = -(y / H - 0.5) / (k * W / H)
        d = [Fv[i] + R[i] * u + U[i] * v for i in range(3)]; l = math.sqrt(sum(a * a for a in d)); el = math.degrees(math.asin(d[2] / l))
        top, mid, bot = (6, 8, 28), (30, 18, 56), (16, 10, 30)
        def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
        c = mixc(mixc(mid, bot, sm(-el / 40)), top, sm((el + 5) / 75))
        gp[0, j] = c
    img = g.resize((W, H), Image.BICUBIC).convert('RGBA')
    # 色の場：大きく柔らかい横長の明かり（丸いぼけにしない）。世界の向きに置き、カメラで写す。side で片側へ寄せる
    sw, sh = W // 8, H // 8
    lay = Image.new('RGBA', (sw, sh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    FIELDS = [(-40, 30, PAL[0]), (-12, 55, PAL[3]), (18, 35, PAL[4]), (45, 22, PAL[6]), (-25, 5, PAL[2]), (30, 60, PAL[5]), (5, 15, PAL[1]), (60, 45, PAL[7]), (-60, 40, PAL[5]),
              (-5, 32, PAL[2]), (12, 2, PAL[0]), (-30, 70, PAL[4]), (35, 8, PAL[3]), (-70, 15, PAL[6]), (75, 25, PAL[1]), (0, 85, PAL[5])]
    FIELDS = FIELDS + [(y_ + 180, p_, PAL[(i_ * 3 + 1) % len(PAL)]) for i_, (y_, p_, _) in enumerate(FIELDS)]      # 後ろ側の空にも
    for yaw, pitch, c in FIELDS:
        wgt = 1.0
        if side:
            # 画の片側（side）に寄る色：カメラの向きに対する左右で重み
            q = proj_dir(basis, vec_of(yaw, pitch))
            wgt = 0.25 if q is None else (0.25 + 0.75 * max(0.0, min(1.0, 0.5 + side * (q[0] / W - 0.5) * 2.2)))
        q = proj_dir(basis, vec_of(yaw, pitch))
        if q is None: continue
        x, y = q[0] / 8, q[1] / 8
        fw = basis[3] / 50.0                          # 寄りほど場は大きく写る
        rx, ry = 0.42 * sw * fw, 0.22 * sh * fw * 1.6
        for kk in range(10, 0, -1):
            f = kk / 10
            d.ellipse([x - rx * f, y - ry * f, x + rx * f, y + ry * f], fill=c + (int(255 * 0.75 * field * wgt * (1 - f) ** 1.2 + 1),))
    lay = lay.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BICUBIC)
    img = Image.alpha_composite(img, lay)
    # 天の川：帯の上の点を写して太い柔らかい線で（色は帯に沿って色相を回す）
    band = Image.new('RGBA', (sw, sh), (0, 0, 0, 0)); d = ImageDraw.Draw(band)
    prev = None
    for k in range(0, 361, 4):
        yaw = k - 180; pitch = 22 * math.sin(math.radians(yaw)) + 18
        q = proj_dir(basis, vec_of(yaw, pitch))
        c = PAL[(k // 45) % len(PAL)]
        if q and prev:
            d.line([(prev[0] / 8, prev[1] / 8), (q[0] / 8, q[1] / 8)], fill=c + (int(140 * field),), width=max(4, int(sw * 0.20 * basis[3] / 50)))
        prev = q
    band = band.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
    img = Image.alpha_composite(img, band)
    if sk.get('bright'):      # 頂点：色の場をもう一度重ねて空そのものを明るく
        pm = Image.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 255)), lay).convert('RGB').point(lambda v: int(v * 0.9))
        img = ImageChops.screen(img.convert('RGB'), pm).convert('RGBA')
    # 星：光の点（明るいものだけ細い 4 方向の光条）と、前の曲の歌詞の小さな字。丸いぼけは使わない
    import sb_v7_panels as SB
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); gl = []
    br = 1.0 + 0.8 * sk.get('bright', 0)
    for st in stars():
        if st['r'] > amt: continue
        q = proj_dir(basis, st['v'])
        if q is None or not (-20 < q[0] < W + 20 and -20 < q[1] < H + 20): continue
        wgt = 1.0
        if side: wgt = 0.35 + 0.65 * max(0.0, min(1.0, 0.5 + side * (q[0] / W - 0.5) * 2.5))
        a = min(1.0, st['b'] * wgt * br)
        A = int(255 * a)
        if st['gly']:
            gl.append((st, q, A)); continue
        x, y = q; r_ = st['s']
        d.ellipse([x - r_ / 2, y - r_ / 2, x + r_ / 2, y + r_ / 2], fill=st['c'] + (A,))
        if r_ >= 2.5 and a > 0.6:
            L = 4 + 5 * a
            d.line([(x - L, y), (x + L, y)], fill=st['c'] + (int(A * 0.45),), width=1); d.line([(x, y - L), (x, y + L)], fill=st['c'] + (int(A * 0.45),), width=1)
    halo = lay.filter(ImageFilter.GaussianBlur(1.6)); img.alpha_composite(halo); img.alpha_composite(lay)
    for st, (x, y), A in gl:
        SB.paste_c(img, SB.glyph_tile(st['ch'], int(st['gs']), st['c'] + (int(A * 0.8),)).rotate(st['rot'], resample=Image.BICUBIC), x, y)
    return img

def motes(kind, t, seed, face_box=None, side=0):
    """昇る色（rise）・零れる色（fall）・舞う色（swirl）：光の点＋細い尾（丸いぼけなし）。字の欠片（小さな字）も混ぜる。
    画の下の外（言葉の山の側）から来る。体の上には描かない（呼ぶ側で体の後ろに置く）"""
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    import sb_v7_panels as SB
    rng = random.Random(seed); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); gl = []
    n = 260
    for i in range(n):
        c = PAL[rng.randrange(len(PAL))]
        x = rng.uniform(0, W)
        if side: x = W / 2 + side * abs(rng.gauss(0.18, 0.28)) * W
        if kind == 'rise':
            y = H * (1.05 - rng.random() ** 0.7 * 1.1); L = rng.uniform(8, 26) * (0.5 + y / H); dx, dy = rng.gauss(0, 0.12), 1.0
        elif kind == 'fall':
            y = H * rng.random() ** 1.3; L = rng.uniform(10, 34); dx, dy = rng.gauss(0, 0.12), -1.0
        else:   # swirl：画の下から左右へ渦を巻いて昇る
            ang = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0.1, 0.75)
            x = W * (0.5 + 0.55 * rr * math.cos(ang)); y = H * (0.95 - 0.9 * rr * (0.6 + 0.4 * math.sin(ang)))
            if side: x = W * (0.5 + side * 0.25) + (x - W / 2) * 0.9
            L = rng.uniform(14, 40); dx, dy = -math.sin(ang) * 0.8, 0.6
        a = rng.uniform(0.45, 1.0); A = int(255 * a); s = rng.choice((1.4, 1.8, 2.4, 3.0))
        if rng.random() < (0.28 if kind == 'rise' else 0.12):
            gl.append((x, y, c, A, rng)); continue
        l = math.hypot(dx, dy); ux, uy = dx / l, dy / l
        for kk in range(8):        # 尾：進む向きと逆へ薄れる細い線
            f0, f1 = kk / 8, (kk + 1) / 8
            d.line([(x + ux * L * f0, y + uy * L * f0), (x + ux * L * f1, y + uy * L * f1)], fill=c + (int(A * (1 - f0) * 0.5),), width=1)
        d.ellipse([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=c + (A,))
    halo = lay.filter(ImageFilter.GaussianBlur(2.0)); out = Image.alpha_composite(halo, lay)
    for x, y, c, A, r in gl:
        SB.paste_c(out, SB.glyph_tile(SB.POOL[r.randrange(len(SB.POOL))], int(r.uniform(9, 16)), c + (A,)).rotate(r.uniform(-25, 25), resample=Image.BICUBIC), x, y)
    return out

# ------------------------------------------------------------ 2D：合成
def board(p):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
    src = os.environ.get('S3_SRC', f'out/work/sabi_conte/s3b_{p}2')
    od_ = os.environ.get('S3_OD', f'out/conte/sabi3/{p}')
    pj = json.load(open(src + '/proj.json'))
    od = od_; os.makedirs(od, exist_ok=True)
    pl = PLAN[p]['cuts']
    shots = []
    def wlayer(name, kind, t):
        f = int(round((t - 250.0) * FPS)) + 1
        for ff in (f, f - 1, f + 1):
            q = f'out/work/sabi_words/{name}/{kind}/f_{ff:04d}.png'
            if os.path.exists(q):
                im = Image.open(q).convert('RGBA'); return im if im.size == (W, H) else im.resize((W, H))
        return None
    for ci, c in enumerate(pl):
        t3 = c['t']; key = 'conte_%07.2f' % T(t3)
        rec = pj[key]
        sk = c['sky']
        img = sky(rec, sk)
        # 体（＋前髪越しの眉 0.5）
        ch = Image.open(f'{src}/{key}.png').convert('RGBA')
        bp = f'{src}/conte_brow_%07.2f.png' % T(t3)
        r_, g_, b_, a_ = ch.split()
        tint = (0.88, 0.86, 0.94) if not sk.get('bright') else (0.94, 0.90, 0.90)
        ch = Image.merge('RGBA', (r_.point(lambda v: v * tint[0]), g_.point(lambda v: v * tint[1]), b_.point(lambda v: v * tint[2]), a_))
        if os.path.exists(bp):
            br = Image.open(bp).convert('RGBA'); br.putalpha(br.split()[3].point(lambda v: int(v * 0.5))); br.putalpha(ImageChops.multiply(br.split()[3], a_))
            ch = Image.alpha_composite(ch, br)
        # 色の照り返し：体の縁に、左は暖色・右は寒色（頂点では両側とも暖色を強く）
        edge = ImageChops.subtract(a_, a_.filter(ImageFilter.MinFilter(9))).filter(ImageFilter.GaussianBlur(3))
        gx = Image.linear_gradient('L').rotate(90).resize((W, H))
        for col, m, k in (((255, 176, 110), ImageChops.invert(gx), 0.55), ((150, 170, 255) if not sk.get('bright') else (255, 150, 170), gx, 0.45)):
            mm = ImageChops.multiply(ImageChops.multiply(edge, m), a_).point(lambda v, k=k: int(v * k * (1.6 if sk.get('bright') else 1.0)))
            wl = Image.new('RGBA', (W, H), col + (0,)); wl.putalpha(mm); ch = Image.alpha_composite(ch, wl)
        if sk.get('bright'):      # 頂点：顔と体を色の明かりが包む（柔らかく足す）
            warm = Image.new('RGBA', (W, H), (255, 200, 150, 0)); warm.putalpha(a_.point(lambda v: int(v * 0.05))); ch = Image.alpha_composite(ch, warm)
        for kind in ('rise', 'fall', 'swirl'):
            if sk.get(kind): img = Image.alpha_composite(img, motes(kind, t3, 77 + ci, side=sk.get('side', 0)))
        if sk.get('bright'):      # 頂点：空だけを光らせる（顔は白く飛ばさない）
            img = ImageChops.screen(img, img.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.6)))
        img = Image.alpha_composite(img, ch)
        if sk.get('rise') or sk.get('swirl'):     # 体の外の手前にも少し（体の上には描かない）
            fr_ = motes('rise' if sk.get('rise') else 'swirl', t3 + 1, 177 + ci, side=sk.get('side', 0))
            fr_.putalpha(ImageChops.multiply(fr_.split()[3], ImageChops.invert(a_.filter(ImageFilter.MaxFilter(15))).point(lambda v: int(v * 0.55))))
            img = Image.alpha_composite(img, fr_)
        if sk.get('bright'):
            glow = img.filter(ImageFilter.GaussianBlur(22)); img = ImageChops.screen(img, glow.point(lambda v: int(v * 0.18)))
        # 顔の箱（字を避ける）
        qs = [(rec[k]['uv'][0] * W, rec[k]['uv'][1] * H) for k in ('eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow', 'head', 'headtail') if k in rec]
        ex_ = max(max(q[0] for q in qs) - min(q[0] for q in qs), max(q[1] for q in qs) - min(q[1] for q in qs))
        pad = 0.35 * ex_ + 24
        fb = (min(q[0] for q in qs) - pad, min(q[1] for q in qs) - pad, max(q[0] for q in qs) + pad, max(q[1] for q in qs) + pad)
        # 行（叩きつけ以外）：置き場の希望へ寄せて、顔の箱を避ける
        if c['lyr'] != 'none':
            parts = [x for x in (wlayer('s3lines-slam_shatter_x2', 'ghost', t3), wlayer('s3lines-slam_shatter_x2', 'text', t3))]
            al = None
            for im in parts:
                if im is not None: al = im.split()[3] if al is None else ImageChops.lighter(al, im.split()[3])
            if al is not None and al.getbbox():
                x0, y0, x1, y1 = al.getbbox(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                want = dict(top=(W / 2, H * 0.16), bottom=(W / 2, H * 0.84), left=(W * 0.26, H * 0.30), right=(W * 0.74, H * 0.30))[c['lyr']]
                best = None
                for s_ in (1.0, 0.85, 0.72, 0.6):
                    for tx in range(40, W - 39, 20):
                        for ty in range(30, H - 29, 20):
                            hw, hh = (x1 - x0) * s_ / 2, (y1 - y0) * s_ / 2
                            a0, a1, b0, b1 = tx - hw, tx + hw, ty - hh, ty + hh
                            if a0 < 8 or a1 > W - 8 or b0 < 6 or b1 > H - 6: continue
                            if not (a1 < fb[0] or a0 > fb[2] or b1 < fb[1] or b0 > fb[3]): continue
                            cst = abs(tx - want[0]) + abs(ty - want[1]) * 1.3 + 500 * (1 - s_)
                            if best is None or cst < best[0]: best = (cst, tx, ty, s_)
                if best:
                    _, tx, ty, s_ = best
                    def mv(im):
                        return im.transform((W, H), Image.AFFINE, (1 / s_, 0, cx - tx / s_, 0, 1 / s_, cy - ty / s_), resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
                    gh, tx_ = [mv(im) if im is not None else None for im in parts]
                    if gh is not None:
                        ga = gh.split()[3].filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.6))
                        glow = Image.merge('RGB', [ga.point(lambda v, cc=cc: int(v * cc / 255)) for cc in (255, 196, 150)])
                        img = Image.alpha_composite(Image.new('RGBA', (W, H)), Image.merge('RGBA', (*ImageChops.add(img.convert('RGB'), glow).split(), Image.new('L', (W, H), 255))))
                    if tx_ is not None:
                        sh = Image.new('RGBA', (W, H), (8, 9, 14, 0)); sh.putalpha(tx_.split()[3].point(lambda v: int(v * 0.7)).filter(ImageFilter.GaussianBlur(8)))
                        img.alpha_composite(sh); img.alpha_composite(tx_)
        # 叩きつけ
        if c['ly'].startswith(('歌えよ', '語れよ')):
            sl = wlayer(f's3slam_{p}-onlybig_slam_shatter_x2', 'text', t3)
            if sl is not None:
                gb = sl.filter(ImageFilter.GaussianBlur(10)); gb.putalpha(gb.split()[3].point(lambda v: min(255, int(v * 1.2))))
                img.alpha_composite(gb); img.alpha_composite(sl)
        if sk.get('white'):      # 明転：間奏の終わりの白（暖かいクリーム）から。顔のまわりから先に晴れる（縁ほど白が残る）
            fx_, fy_ = (fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2
            m_ = Image.new('L', (W, H), 0); ImageDraw.Draw(m_).ellipse([fx_ - W * 0.32, fy_ - H * 0.55, fx_ + W * 0.32, fy_ + H * 0.55], fill=255)
            m_ = ImageChops.invert(m_.filter(ImageFilter.GaussianBlur(90))).point(lambda v: int(255 * (sk['white'] * 0.55 + (v / 255) * (1 - sk['white'] * 0.55)) * min(1.0, sk['white'] * 1.5)))
            wh = Image.new('RGBA', (W, H), (255, 248, 234, 255)); img = Image.composite(wh, img, m_)
            img = ImageChops.screen(img, img.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.45)))
        img = img.convert('RGB')
        fn = f'{od}/cut{ci + 1}_{t3:.2f}.png'; img.save(fn); shots.append((ci, fn))
        print('LOG', p, ci + 1, t3, 'fbox', [round(x) for x in fb], flush=True)
    # ボード
    FONT = os.environ['LM_FONT_LABEL']
    fT, fS, fC = ImageFont.truetype(FONT, 34), ImageFont.truetype(FONT, 20), ImageFont.truetype(FONT, 19)
    cw, ch_, cap, cols = 624, 351, 64, 3
    rows = (len(shots) + cols - 1) // cols
    B = Image.new('RGB', (cols * cw + (cols + 1) * 12, 100 + rows * (ch_ + cap + 12)), (24, 25, 30)); d = ImageDraw.Draw(B)
    d.text((14, 10), PLAN[p]['title'] + '　最後のサビ 3S（254.1〜283.2 秒）', font=fT, fill=(236, 236, 240))
    d.text((14, 58), PLAN[p]['sub'], font=fS, fill=(190, 192, 200))
    for j, (ci, fn) in enumerate(shots):
        c = pl[ci]
        x = 12 + (j % cols) * (cw + 12); y = 100 + (j // cols) * (ch_ + cap + 12)
        B.paste(Image.open(fn).resize((cw, ch_), Image.LANCZOS), (x, y))
        d.text((x + 2, y + ch_ + 4), f'カット{ci + 1}  {c["a"]:.1f}–{c["b"]:.1f} 秒（絵は {c["t"]:.2f}）「{c["ly"]}」', font=fC, fill=(230, 230, 236))
        d.text((x + 2, y + ch_ + 32), c['why'], font=fC, fill=(176, 180, 190))
    out = os.environ.get('S3_BOARD', f'out/conte/sabi3/board_{p}.jpg')
    B.save(out, quality=90); print('LOG board', out, flush=True)

if __name__ == '__main__':
    mode, p = sys.argv[1], sys.argv[2]
    ln = sys.argv[3] if len(sys.argv) > 3 else '1'
    if mode == 'render':
        ex, ts = build(p)
        ex.update(json.loads(os.environ.get('S3_EXTRA', '{}')))
        env = dict(os.environ, EXTRA=json.dumps(ex, ensure_ascii=False))
        tag = os.environ.get('S3_TAG', 's3b_' + p)
        subprocess.run(['flock', f'{SP}/bl{ln}.lock', 'bash', 'tools/sabi_conte.sh', 'stills', ','.join('%.4f' % t for t in ts), tag], env=env, check=True)
    elif mode == 'slam':
        ts = [SLAM_T['歌'], SLAM_T['語']]
        rg = json.dumps([[t - 0.02, t + 0.045] for t in ts])
        env = dict(os.environ, LOCK=f'{SP}/bl{ln}.lock', RANGES=rg, LAYERS='text', SW_EXTRA=json.dumps(dict(slam_layout=SLAM_LAYOUTS[p]), ensure_ascii=False))
        subprocess.run(['bash', 'tools/sabi3_words.sh', f's3slam_{p}-onlybig_slam_shatter_x2'], env=env, check=True)
    elif mode == 'board':
        board(p)
