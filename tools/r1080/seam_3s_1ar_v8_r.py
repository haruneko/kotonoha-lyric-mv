"""[r1080 11-26] tools/seam_3s_1ar_v8.py（v63g のつなぎ）の倍率版。元は変えない。tools/r1080/il2_end_torrent_r.py と同じ作り：
  TW（描く幅、既定 960）・OW（出す幅、既定 480）。元は 960 で描いて 480 に縮めていた。1080 は TW=OW=1920（縮めない）。
  画素の値（字の大きさ・速さ・加速・ぼかし・尾・最小の大きさ）は Q＝TW/960 倍。回る速さ（om）は元の速さで決める（乱数の引き方も元と同じ）。
  3S（SEAM_S3）と 1A′（SEAM_A1）は OW の大きさで読む（大きさが違えば OW に合わせる：F8 の 1080 ができるまでは 480 を伸ばす仮）。
  出力：<OUT>/F_<n>.png（OW 幅）。範囲 n0〜n1 だけ描く（並列用。塊の乱数は描く範囲に依らない）。
  TW=1920 OW=1920 SEAM_T0=276.21 SEAM_S3=… SEAM_A1=… uv run --with pillow --with numpy --with scipy python3 tools/r1080/seam_3s_1ar_v8_r.py <OUT> <n0> <n1>
--- 以下 v8 の説明 ---
[つなぎ v8 11-26] seam_3s_1ar_v7.py の写し。v7 の白い塊は小さく細かすぎて砂嵐のように見えた（題字の前の奔流の静止画と並べて）。
  塊を大きく（52/z、z 0.9〜3.4）、数を少し減らし（2000/秒）、昇る尾を短く（速さ/160）、彼女を沈めるのを早める（281.6〜282.8）＝暗い地に白い塊が浮く題字の前の見え方に寄せる。
--- 以下 v7 の説明 ---
[つなぎ v7 11-26] seam_3s_1ar_v6.py の写し。作者 11-26（v63）「奔流には撮影処理かけましょう、奔流を舞うから開始して長く出して、題字のときにちかいくらいの見た目にしてほしい。」
  ・湧き始めを「舞う」の頭（う 280.59）へ（v6 は 281.15）。x^1.5 で増え、口が隠れるのは 282.8 ごろ（湧いてしばらくは笑みが読める）。白・紺・「ひ」は v6 と同じ。
  ・見た目を冒頭の題字の前の奔流（a1v3_c、27.5〜29.9 秒）に寄せる：
      字の塊は横書きの 1〜4 字（題字の前と同じ）、色は白〜銀（ごく少し藤、まれに温かい白）。金の縦の柱はやめる。
      大きさは小さめで数を多く（奥ほど小さく霞む）、それぞれ傾き（±35°）を持ってゆっくり回り、昇る向きに尾を引く。手前を抜ける大きな塊は残す。
  ・撮影処理はこの外（tools/v67_final.sh：撮影処理前の 3S の上で作り、3S と同じ fx を一本で通す）。
--- 以下 v6 の説明 ---
[つなぎ v6 11-26] seam_3s_1ar_v5.py の写し。作者 11-26（v62c）「奔流が短すぎるなあ」→ 昇る奔流を白に飲まれる前に約 2 秒見せる。
  281.15 から下の縁で湧き、x^1.5 でなだらかに増えて胸→顎→口の順に下から覆う（口が消えるのは 282.9〜283.1、微笑みはそれまで読める）。白・紺・「ひ」は v5 と同じ。
  頭のコマ T_A は env SEAM_T0（既定 280.0。寄りの 4 案は 278.0 から＝カットが「刹那」で替わるので S3 の素をそこから使う）。
--- 以下 v5 の説明 ---
[つなぎ v5 11-26] seam_3s_1ar_v4.py の写し。作者 11-26（v61b）「（奔流は）もう少し長く」→ 昇る奔流を白に飲まれる前に約 1 秒見せる（微笑みはその分短く）。
  白のピーク（息 283.25〜283.30）と「ひ」で A1 の画は v4 と同じ。奔流は 281.95 から湧き、x^1.5 のなだらかな増え方（明るさの跳びを足さない）。
--- 以下 v4 の説明 ---
[つなぎ v4 11-26] seam_3s_1ar_v3.py の写し（元は変えない）。作者 11-26（v60）「正面向きになって明転、が遅いんでは？そもそも字は降らねえ」
→ 案（out/conte/a1r_head_redesign/board_timeline.jpg）に作者 OK：
  ・正面の微笑み（3S、寄りは tools/sabi3_v61.py で 281.65 に正面へ着く）を「舞う」の伸ばしの中に収める。
  ・282.20（伸ばしの 2 小節目の頭 6776 の少し前）から奔流が下から湧いて昇り（v10 は 282.35 で、白に隠れてほとんど見えなかった）、顎→口を消す（作り・色は v3 と同じ、時刻だけ前へ）。
  ・明転：白へ（間奏明けと同じく白へ抜ける。v3 の案 B「白へ抜けない」はやめる）。282.82〜283.25 で直線に白へ（v10 は 282.70）（L-2：1 コマの明るさの上がりを小さく）、
    283.30 までが白のピーク（息の頭 283.24）。奔流の尾は白の下で消し切る（昇ると降るを同時にしない）。
  ・白は灰で止めず、283.30〜283.55 で一気に A1 と同じ紺の画（1A′、F8：歌詞の行はもう出ている）へ落とす＝作者の言う「小暗転」。
  ・「ひ」6812 からは F8 だけ（人物なし、歌詞と降る字）。v3 の put_lines（行を奔流の上に重ねる）は使わない（行は F8 の画の中）。
入力：SEAM_S3（撮影処理済みの 3S、F_<n>）、SEAM_A1（1A′ の F8、F_<n>、6790〜）。出力 out/conte/seam_3s_1ar/<tag>/F/F_6720〜6811。
usage: SEAM_S3=.. SEAM_A1=.. uv run --with pillow --with numpy --with scipy python3 tools/seam_3s_1ar_v4.py <tag>
--- 以下 v3 の説明 ---
[つなぎ v3 11-26] v2 の写し。歌詞層と 1A' の連番を env SEAM_LYR／SEAM_A1 で替えられるようにしただけ（作者 11-26「ひねってとめるになってない？？ふわふわさせてほしい」→ ふわふわ版の層 out/work/a1_lyr_fw）。
[つなぎ v2] v1 の写し。3S は v15 の真正面の微笑み（out/work/sabi3_v15/comp、6860＝285.79 まで、6812 から先は 1A' の行なし）。
v1 から変えた所：
  - 微笑みは v15 でカメラが 283.6 ごろに落ち着いてから見える（口と顎、目は画の外）。v1 の 283.2〜283.35 で消すと笑みがほとんど見えないので、
    奔流を約 1.1 秒遅らせる：283.40 から湧き、284.2〜284.5 に口元を覆い、284.55 で湧きが止み、尾は 285.4 までに上へ抜ける。
    笑みは 283.6〜284.2 の約 0.6 秒、1A' の「ひとつ」の歌い出し（283.82）にかかって見える。
  - 1A' の行（ひとつ ふたつ 零れゆく）は 6812 から、F4 の画の字の所を、歌詞層（ending_hg2_full.py と同じ lyr・OFF1）の α で切り抜いて重ねる。影も同じ（α×0.7、σ7 相当）。
    行のまわりは奔流を少し沈める（読めるように）。
  - 奔流がクリームに見える → 面のクリーム混ぜ 0.22→0.10、明るさ 2.1→1.5、彩度落とし 0.15→0.08、字の裏の彼女をもっと沈める。
  - 暗転が速い → 彼女の画は闇へ落とさず、284.3〜285.0 の 0.7 秒で 1A' の世界（F4、もう明けている）へ溶かす。
  - 灰のぼけが残る → 手前の大きな塊はぼかしを弱め、褪せると同時に消える。285.1〜285.5 で残りの塊は全部消える。
以下 v1 の説明（時刻は v2 では上のとおり）：
[3S の終わり → 1A' のつなぎ 11-25 夜 粗い動画 v1] 作者「真正面の笑みをラスサビに入る時の奔流が消して1A'にしてほしい」
奔流の作りは間奏明け v3（tools/il2_end_torrent_v3.py、作者 OK）と同じ：heap_words の 1〜3 字の塊、縦書き、進む向きを軸にロール、側面の厚み、奥ほど霞む、上ほど速い、x² のクレッシェンド。
違う所（案 B：白へ抜けない）：
  - 奔流は彼女の画の上に重ねる（間奏明けは闇の上）。下から昇るので、顎→口→目の順に下から消していく。字の裏で彼女は奔流に飲まれて暗くなる。
  - 白へは抜けない。音が落ちる 283.25 で湧くのが止み、奔流の尾は上の縁から抜けていく。
  - 昇るにつれて琥珀が褪せて灰になる（「ららららららら昇る、すぐ褪せる」）。1A' の頭の画（紺の闇と灰の歌詞）に入るときは色がない（作者「1A' は琥珀要らない」）。
  - 283.833（コマ 6812）で 1A' の連番（ending_hg2/F4）へ。尾の残りの灰の塊は 284.2 までに上へ抜ける。
時刻（svp）：「ららららららら」の「う」は 280.588〜283.162 の伸ばし。283.24〜283.82 は息（音は −18〜−22 dB に落ちる）。1A' の「ひ」は 283.824。
  - 282.30〜：奔流が下の縁から湧きはじめる（伸ばしの最後の 1 小節弱。笑みはまだ見える）
  - 282.9〜283.25：満ちて、手前の大きな塊が抜け、顔まで覆う（伸ばしの終わり＝笑みが消える）
  - 283.25〜283.8：湧きが止み、尾が上へ抜けながら灰へ褪せる。下から 1A' の紺の闇が出る
  - 283.833：1A'（歌詞「ひとつ ふたつ 零れゆく」はここから）
素材（既定は 11-26 の v7 の値。11-26 に古い既定から直した）：3S は SEAM_S3（既定 out/work/fx52/S55）、歌詞層は SEAM_LYR（既定 out/work/a1_lyr_fw）、1A' は SEAM_A1（既定 out/work/ending_hg2/F5）。
  uv run --with pillow --with numpy --with scipy python3 tools/seam_3s_1ar_v1.py [tag]"""
import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
OUT = sys.argv[1]; NA, NB = int(sys.argv[2]), int(sys.argv[3])
os.makedirs(OUT, exist_ok=True)
TW, OW = int(os.environ.get('TW', '960')), int(os.environ.get('OW', '480')); OH = OW * 9 // 16; Q = TW / 960
S3 = os.environ['SEAM_S3']
LYR = os.environ.get('SEAM_LYR', 'out/work/a1_lyr_fw'); DK_L = 6776; OFF1 = (0, 0)     # F4・F5 は ずらしなし で作られている（歌詞層 f_0036 の字の箱と F4 6812 の字の箱が一致することで確かめた）
A1 = os.environ['SEAM_A1']
MP3 = 'assets/full_20261122.mp3'
W, H = TW, TW * 9 // 16
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSerifJP-VF.ttf'
T_A, T_B = float(os.environ.get('SEAM_T0', '280.0')), 283.8333
N_1A = 6812                                  # 283.833：1A' の頭
T_CR0, T_CR1 = 280.59, 282.95                # 湧く量のクレッシェンド（x²）
T_STOP = (283.05, 283.25)                    # 湧きが止む
N0, N1 = round(T_CR0 * 24) - 2, 6811
N_END = 6812                                 # 6812 から先は F8 だけ
W_UP, W_PK, W_DN = (282.66, 283.25), 283.30, 283.55     # v5：白の上げを v4 より早く始めてなだらかに（奔流が明るくなった分、1 コマの跳びを 15 未満に）     # 白：直線に上げる／ピークの終わり／紺へ落ち切る
WHITE_C = np.array([238, 240, 246], np.float32) / 255   # 冒頭の題字の前の白と同じ
G0, G1 = 281.40, 283.10                      # 光（間奏明けより弱く、白へは抜けない）
GREY = np.array([0.74, 0.76, 0.82], np.float32)        # 1A' の灰の字の色に寄せる
DARK = np.array([6.7, 8.8, 15.6], np.float32) / 255     # 1A' の頭（6812）の闇の平均の色
SIDE = np.array([0.035, 0.04, 0.085], np.float32)
CREAM = np.array([253, 248, 236], np.float32) / 255
PCOL = [(0.95, 0.96, 1.0)] * 7 + [(0.86, 0.84, 1.0)] * 2 + [(1.0, 0.95, 0.86)] * 1      # 白〜銀、少し藤、まれに温かい白（題字の前の奔流）
DESAT = 0.08
rng = random.Random(2125)

def ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0.0, 1.0); return x * x * (3 - 2 * x)
def cresc(t): x = min(1.0, max(0.0, (t - T_CR0) / (T_CR1 - T_CR0))); return x ** 1.5

def glyph_chunks(words, seed=5, p=(0.55, 0.35, 0.10)):
    r = random.Random(seed); out = []; seen = set()
    for w in words:
        i = 0
        while i < len(w):
            x = r.random(); n = 1 if x < p[0] else (2 if x < p[0] + p[1] else 3)
            c = w[i:i + n]; i += n
            if c.strip() and c not in seen: seen.add(c); out.append(c)
    return out
CHUNKS = glyph_chunks([l.split('#')[0].strip() for l in open('assets/heap_words.txt', encoding='utf-8') if l.split('#')[0].strip()], p=(0.2, 0.45, 0.35))      # 題字の前と同じく 2〜3 字の語が多い

_font = {}
def font(sz):
    if sz not in _font:
        f = ImageFont.truetype(FONT, sz); f.set_variation_by_name('Medium'); _font[sz] = f
    return _font[sz]
_base = {}
def base_sprite(txt, sz):
    """横書き（題字の前の奔流と同じ）。長さ方向が横"""
    k = (txt, sz)
    if k not in _base:
        pad = round(2 * Q); ww = int(sz * (1.02 * len(txt) - 0.02)) + 2 * pad; hh = sz + 2 * pad
        im = Image.new('L', (ww, hh), 0); d = ImageDraw.Draw(im)
        for i, ch in enumerate(txt): d.text((pad + sz * (0.5 + 1.02 * i), hh / 2), ch, font=font(sz), fill=255, anchor='mm')
        _base[k] = im
    return _base[k]
_spr = {}
def sprite(txt, sz, q, back, blur, L, ang=0):
    """q＝縦の縮み（横書きの塊が横の軸で転がる）、ang＝傾き（度、5° 刻み）、L＝昇る向きの尾"""
    k = (txt, sz, q, back, blur, L, ang)
    if k not in _spr:
        b = base_sprite(txt, sz)
        if back: b = b.transpose(Image.FLIP_TOP_BOTTOM)
        f = b.resize((b.width, max(1, int(round(b.height * q)))), Image.BILINEAR)
        ext = max(1, int(round(sz * 0.10 * math.sqrt(max(0.0, 1 - q * q)))))
        g = Image.new('L', (f.width, f.height + ext), 0)
        for i in range(ext + 1): g.paste(f, (0, i), f)      # 側面の厚み（下へ）
        fa = Image.new('L', g.size, 0); fa.paste(f, (0, 0))
        if ang: g = g.rotate(ang, resample=Image.BICUBIC, expand=True); fa = fa.rotate(ang, resample=Image.BICUBIC, expand=True)
        if blur: g = g.filter(ImageFilter.GaussianBlur(blur)); fa = fa.filter(ImageFilter.GaussianBlur(blur))
        a = np.asarray(fa, np.float32) / 255; s_ = np.asarray(g, np.float32) / 255
        if L >= 2:
            def tail(x):
                o = np.zeros((x.shape[0] + L, x.shape[1]), np.float32)
                for i in range(L): o[i:i + x.shape[0]] += x
                return o / L
            a, s_ = tail(a), tail(s_)
        _spr[k] = (a, np.clip(s_, 0, 1))
    return _spr[k]

# ---- 塊（間奏明け v3 と同じ出し方。量は 1.2 倍：彼女の画を覆い切るため）
G = []
LAM = 2000.0
t = T_CR0 - 0.05
while t < T_STOP[1]:
    lam = LAM * max(0.01, cresc(t)) * (1 - float(ss(*T_STOP, t))) + 1e-3; t += rng.expovariate(lam)
    if t >= T_STOP[1]: break
    z = rng.uniform(0.9, 3.4); sz = int(round(52 * Q / z * rng.uniform(0.85, 1.15)))
    V = (380 + 900 * cresc(t)) * rng.uniform(0.85, 1.15); v = V * 1.6 / z
    G.append(dict(t0=t, txt=rng.choice(CHUNKS), x=rng.uniform(-0.03, 1.03) * W, y0=H + sz * 3.4, v=v * Q, a=0.8 * v * Q, sz=max(round(9 * Q), sz), z=z,
                  ph=rng.uniform(0, 6.283), om=rng.uniform(0.25, 0.45) * 0.35 * v / 60, vary=rng.uniform(0.62, 1.0),
                  col=np.array(rng.choice(PCOL), np.float32), bl=0.0 if z < 2.4 else 0.7 * Q, ang0=rng.uniform(-35, 35), angv=rng.uniform(-40, 40)))
for i in range(22):     # 手前を抜ける大きな塊：笑みを消す最後の一押し（282.95〜283.35）
    t0 = 282.70 + 0.35 * (i / 22) ** 0.8 + rng.uniform(-0.03, 0.03); z = rng.uniform(0.22, 0.5); sz = int(52 * Q / z)
    G.append(dict(t0=t0, txt=rng.choice(CHUNKS), x=rng.uniform(0.0, 1.0) * W, y0=H + sz * 2.2, v=rng.uniform(1500, 2100) * Q, a=900 * Q, sz=sz, z=z,
                  ph=rng.uniform(0, 6.283), om=rng.uniform(2.5, 4.0), vary=rng.uniform(0.8, 1.0), col=np.array(rng.choice(PCOL), np.float32), bl=rng.choice([0.0, 0.0, 1.5]) * Q, hero=1, ang0=rng.uniform(-35, 35), angv=rng.uniform(-60, 60)))
G.sort(key=lambda g: -g['z'])
print('chunks', len(G), flush=True)

def blur(x, s):
    if x.ndim == 2: return blur(x[..., None], s)[..., 0]
    small = x.reshape(H // 4, 4, W // 4, 4, x.shape[2]).mean((1, 3))
    small = ndi.gaussian_filter(small, (s * Q / 4, s * Q / 4, 0))
    return np.repeat(np.repeat(small, 4, 0), 4, 1)
LUM = np.array([0.299, 0.587, 0.114], np.float32)
def tone(x):
    o = 1.0 - np.exp(-x * 1.6)
    wv = ss(0.55, 1.0, o.min(-1, keepdims=True)); o = o * (1 - wv) + CREAM * wv * o.max(-1, keepdims=True)
    gm = o.mean(-1, keepdims=True); return o * (1 - DESAT) + gm * DESAT

def fit(im): return im if im.size == (OW, OH) else im.resize((OW, OH), Image.BICUBIC)
def load_a1(n): return fit(Image.open(f'{A1}/F_{n}.png').convert('RGB'))
def load_s3(n):
    while not os.path.exists(f'{S3}/F_{n}.png'): n -= 1
    return fit(Image.open(f'{S3}/F_{n}.png').convert('RGB'))
def load(n):         # 奔流の前は 3S、後は 1A'
    return load_s3(n) if n < N0 else load_a1(n)
SHC = np.array((3, 4, 12), np.float32)
def lyr_alpha(n):
    """1A' の行の α（480）。ending_hg2_full.py と同じ層・同じずらし"""
    f = n - DK_L
    l = np.asarray(Image.open(f'{LYR}/f_{f:04d}.png').convert('RGBA'), np.float32)[..., 3]
    if f < 204:
        o = np.zeros_like(l); dx, dy = OFF1; Hh, Ww = l.shape
        o[max(0, dy):Hh + min(0, dy), max(0, dx):Ww + min(0, dx)] = l[max(0, -dy):Hh - max(0, dy), max(0, -dx):Ww - max(0, dx)]; l = o
    return np.asarray(Image.fromarray(l.astype(np.uint8)).resize((480, 270), Image.BILINEAR), np.float32) / 255
def put_lines(img, n, tal, dk=1.0):
    """F4 の画の字の所を α で切り抜いて重ねる。影（α×0.7、ぼかし）と、行のまわりの奔流を沈める暈"""
    a = lyr_alpha(n)[..., None]; x = np.asarray(img, np.float32); f4 = np.asarray(load_a1(n), np.float32)
    m0 = np.clip(ndi.gaussian_filter(ndi.maximum_filter(a[..., 0], size=9), 7) * 2.2, 0, 1)[..., None]
    m = np.maximum(m0 * tal[..., None] * 0.55, m0 * (1 - dk) * 0.60)      # 奔流の上、と、明るい彼女の肌・服の上（溶ける前）で沈める
    x = x * (1 - m) + SHC * m
    sh = ndi.gaussian_filter(a[..., 0] * 0.7, 5.25)[..., None]
    x = x * (1 - sh) + SHC * sh
    x = x * (1 - a) + f4 * a
    return Image.fromarray(np.clip(x, 0, 255).astype(np.uint8))

def wk_of(t):
    if t < W_UP[0]: return 0.0
    if t < W_UP[1]: return (t - W_UP[0]) / (W_UP[1] - W_UP[0])
    if t <= W_PK: return 1.0
    return 1.0 - float(ss(W_PK, W_DN, t))

def frame(n):
    t = n / 24.0; wk = wk_of(t)
    if t > W_PK:                                   # 白の後：1A′（F8）へ落とす
        out = np.asarray(load_a1(n), np.float32) / 255
        out = out * (1 - wk) + WHITE_C * wk
        return Image.fromarray(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8))
    base = np.asarray(load_s3(n).resize((W, H), Image.BICUBIC), np.float32) / 255
    gl = 1.0 * float(ss(G0, G1, t)) ** 2
    gk_all = float(ss(283.00, 283.30, t))
    gone = float(ss(283.22, 283.30, t))           # 白の下で残りの塊を消す
    col = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W, 1), np.float32); glow = np.zeros((H, W, 3), np.float32)
    for g in G:
        dt = t - g['t0']
        if dt < 0: continue
        y = g['y0'] - g['v'] * dt - 0.5 * g['a'] * dt * dt
        if y < -g['sz'] * 4: continue
        vnow = g['v'] + g['a'] * dt; phi = g['ph'] + g['om'] * dt
        c = math.cos(phi); q = max(0.06, round(abs(c) * 8) / 8); back = c < 0
        L = int(min(vnow / 160, 0.25 * g['sz']))
        ang = int(round((g['ang0'] + g['angv'] * dt) / 5) * 5)
        a, s = sprite(g['txt'], g['sz'], q, back, g['bl'], L, ang)
        h_, w_ = a.shape
        top = int(round(y - (h_ - L) / 2)); left = int(round(g['x'] - w_ / 2))
        if top >= H or top + h_ <= 0 or left >= W or left + w_ <= 0: continue
        y0_, y1_ = max(0, top), min(H, top + h_); x0_, x1_ = max(0, left), min(W, left + w_)
        aa = a[y0_ - top:y1_ - top, x0_ - left:x1_ - left, None]; sa = s[y0_ - top:y1_ - top, x0_ - left:x1_ - left, None]
        fog = min(0.55, max(0.0, (g['z'] - 1.2) / 4.0))
        hk = float(np.clip(1.0 - y / H, 0, 1)) * float(ss(282.40, 283.15, t)) * 0.7        # 上ほど褪せる（昇るにつれ）
        gk = max(gk_all, hk)
        tint = (g['col'] * 0.90 + CREAM * 0.10) * (1 - gk) + GREY * gk
        bright = 1.5 * (1 - gk) + 0.75 * gk
        face = tint * bright * g['vary'] * (0.55 if back else 1.0) * (0.5 + 0.5 * abs(c))
        face = face * (1 - fog) + DARK * fog * 3
        side = SIDE * (1 - fog) + DARK * fog
        sa = sa * (1 - float(ss(G0, G1, t)) * 0.3)
        aa = aa * (1 - gone); sa = sa * (1 - gone)
        reg = col[y0_:y1_, x0_:x1_]; ra = al[y0_:y1_, x0_:x1_]
        reg[:] = reg * (1 - sa) + side * sa; ra[:] = ra * (1 - sa) + sa
        reg[:] = reg * (1 - aa) + face * aa; ra[:] = ra * (1 - aa) + aa
        if gl > 0: glow[y0_:y1_, x0_:x1_] += aa * gl * (1 - fog) * (g['col'] * 0.5 + 0.5) * (1 - gk)
    eat = np.clip(blur(al, 18) * 2.6, 0, 1) * float(ss(281.60, 282.80, t))     # 彼女は奔流に飲まれる（字の重なりの下で暗く）
    base = base * (1 - eat * 0.95) + DARK * eat * 0.95
    tor = tone(col + blur(col, 5) * 0.20 + glow + blur(glow, 6) * 0.8)
    haze = tone(blur(col, 24) * 0.18 + blur(glow, 22) * 0.5)
    out = base * (1 - al) + tor * al
    out = 1 - (1 - out) * (1 - haze)
    out = out * (1 - wk) + WHITE_C * wk
    return Image.fromarray(np.clip(out * 255 + np.random.default_rng(n).uniform(-0.5, 0.5, out.shape), 0, 255).astype(np.uint8)).resize((OW, OH), Image.LANCZOS) if TW != OW else Image.fromarray(np.clip(out * 255 + np.random.default_rng(n).uniform(-0.5, 0.5, out.shape), 0, 255).astype(np.uint8))

for n in range(NA, NB + 1):
    im = frame(n) if N0 <= n <= N1 else load(n)
    im.save(f'{OUT}/F_{n}.png')
    if n % 24 == 0: print('frame', n, round(n / 24, 2), flush=True)
