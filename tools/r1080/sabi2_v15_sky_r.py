"""[r1080 11-26 T10] tools/sabi2_v15_sky.py の解像度の倍率つきの写し（元は変えない）。2S カット 7（tools/r1080/s2_c7_r.py）で使う。
W,H は tools/r1080/s2r_common.py（S2R_W／S2R_H、既定 960×540）、画素の値は K＝W/960 倍。K＝1 なら元と同じ画素。
計画（かけら PATCH・崩れの粒 SPA・昇る星 RIS・色の星 COL_ST・灰の字 GREM など）は s2_c7_r.py が 960 で一度決めて K 倍して入れる
（乱数・受け入れの判定を 960 と同じにするため）。ここで倍率を掛けたのは描く時の値：かけらの縁 fe・低周波のむらのぼかし・写しの余白（−8）・
人物の後ろの暗がり（MaxFilter 9・σ22）・割れ目の x（SRC_X）・崩れの前線（＋40・70／20／26 px）・パンの量（PAN_SKY・PAN_CH）・灰の字の沈み 4 px／秒・
歌詞の箱の薄めの表の目（6 px）・間奏の色のぼかし σ36・星の大きさ。案 A／B（sky_a・sky_b・霧）と v8〜v11 の置き換えられた段（spill・frags・band_tex）は
カット 7 の描きでは呼ばないので 960 のまま。
--- 以下、元の説明 ---
[v15 11-24] tools/sabi2_v14_sky.py の複製。彩りだけが剥がれて昇る（末尾の v15 の段）。
[v14 11-24] tools/sabi2_v12d_sky.py の複製。崩れた天の川が星になって昇り、終わりの星空（間奏の頭の星の群れ）に収まる（末尾の v14 の段）。
[v12d 11-24] tools/sabi2_v12c_sky.py の複製。パンを 221.47 からじわじわ（末尾の v12d の段）。
[v12c 11-24] tools/sabi2_v12_sky.py の複製。かけらがカメラと一緒に昇り、画はその速さでゆっくり上へ（末尾の v12c の段）。
[v12 11-24] tools/sabi2_v11_sky.py の複製。カット 7：天の川が全部崩れて昇る（末尾の v12 の段）。2D のスワイプは tools/sabi2_v12_2d.py。
[v11 11-24] tools/sabi2_v10_sky.py の複製。カット 7：崩れた天の川がゆっくり舞って消える（A）／昇る（B）（末尾の v11 の段で spill を置き換え）。
[v10 11-24] tools/sabi2_v8_sky.py の複製。カット 7 の零れの向きを直した（末尾の v10 の段で spill を置き換え）。
[v8 11-24] tools/sabi2_v4_sky.py の複製。作者 §14「彩りが刹那に舞うの裏で零れていく天の川はやるならもっと派手にやってほしい、すごく良い演出だから半端にやらないでほしい」→
  カット 7 で天の川の帯が割れ目から零れ落ちる（spill）：帯の割れ目が灯って開き、星の粒と細い光条が流れ落ちて、223.82「舞う」で渦に巻かれて舞い上がり、そのあと雪のように降りながら薄れる。
  強さは V8_SPILL（1.0＝本線、1.7 前後＝もっと強い版）。帯は割れた所が空いていく（零れた分だけ帯が痩せる）。
2S v4 の星空（tools/sabi2_v4_2d.py から呼ぶ）。docs/sabi2_spec_v3.md §9-8。
共通：
  - 星は世界の向き（方位・高さ）に固定し、そのコマのカメラの向き・レンズで画へ写す → カットをまたいで同じ空（星はカメラの向きでずれる）。
  - 句ごとの「空のかけら」（M、0〜1 の柔らかい場）：句の頭の声の色の連鎖の終わりの近くで出て、ゆっくり育ち、引いて、次の句は別の所に出る。
    かけらは画の位置で持つ（カットが変わっても消えない・入れ替わらない）。人物の顔を避ける場所は、そのかけらが生きている間のカット全部で決める。
  - 212.9（目線が上がる）から空の明るさが一段上がる（0.5 秒かけて）。カット 7 はかけらが小さな空の破片に割れて舞い、ゆっくり薄れる。
見た目（V4_SKY）：
  A 星が灯る：全面に暗い星。かけらの所だけ星が明るく大きく、細かい星が増える（塗りの島は作らない、ごく薄い寒色の明かりだけ）
  B 字の霧が晴れる：灰紺の霧（細かい灰の字が層になって流れる）が画を覆い、かけらの所で霧が晴れて、下の深い星空が覗く。晴れ間の縁は月明かりの雲のように少し明るい。
                    人物の後ろの霧は暗く落として、白い服と霧が混ざらないようにする
  C 天の川の帯：人物の頭の上を弧で渡る星の帯（画の位置で固定、中の星はカメラの向きでずれる）。かけらは帯に沿って灯り、灯る所が帯の上を移る"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = None
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s2r_common import W, H, K, kp, ki, kodd, fit
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def ss(x):
    x = np.clip(x, 0.0, 1.0); return x * x * (3 - 2 * x)
def lin_ease(u):
    """ほぼ一定の速さ（頭と終わりだけ少し丸める）。面積の変化を一定の速さにする"""
    u = min(1.0, max(0.0, u)); return 0.9 * u + 0.1 * (u * u * (3 - 2 * u))

# ------------------------------------------------ 世界の星
_rng = np.random.default_rng(77)
NST = 13000
_az = _rng.uniform(-math.pi, math.pi, NST)
_el = np.arcsin(_rng.uniform(math.sin(math.radians(-35)), math.sin(math.radians(88)), NST))
STARV = np.stack([np.sin(_az) * np.cos(_el), np.cos(_az) * np.cos(_el), np.sin(_el)], 1).astype(np.float32)
STSZ = _rng.choice(np.array([1.4, 1.4, 1.4, 1.8, 1.8, 2.4, 3.2]), NST)
STBR = _rng.uniform(0.5, 1.0, NST)
STPH = _rng.uniform(0, 6.3, NST)
STCOL = np.array([(240, 242, 255), (200, 218, 255), (220, 206, 255)])[_rng.integers(0, 3, NST)]
# 細かい星（A のかけらの中・B の深い空・C の帯の中だけに見える）
NFI = 30000
_az2 = _rng.uniform(-math.pi, math.pi, NFI); _el2 = np.arcsin(_rng.uniform(math.sin(math.radians(-35)), math.sin(math.radians(88)), NFI))
FINEV = np.stack([np.sin(_az2) * np.cos(_el2), np.cos(_az2) * np.cos(_el2), np.sin(_el2)], 1).astype(np.float32)
FIBR = _rng.uniform(0.35, 0.9, NFI); FIPH = _rng.uniform(0, 6.3, NFI)

def project(V, rec, dy=0.0):
    """世界の向き V（N×3）→ 画の (x, y)、前にあるか"""
    f = np.array(rec['cam']['fwd'], np.float32); f /= np.linalg.norm(f)
    up = np.array((0, 0, 1), np.float32)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    fp = rec['cam']['lens'] / 36.0 * W
    z = V @ f; ok = z > 0.2
    x = W / 2 + fp * (V @ r) / np.maximum(z, 1e-3); y = H / 2 - fp * (V @ u) / np.maximum(z, 1e-3) + 0 * dy
    ok &= (x > -8 * K) & (x < W + 8 * K) & (y > -8 * K) & (y < H + 8 * K)
    return x, y, ok

def rec_shift(rec, da):
    """細かい星を 2 倍にするため、向きを少しずらした別の写し"""
    f = rec['cam']['fwd']; c, s_ = math.cos(da), math.sin(da)
    return dict(rec, cam=dict(rec['cam'], fwd=[f[0] * c - f[1] * s_, f[0] * s_ + f[1] * c, f[2]]))

def draw_star(d, X, Y, sz, col, A):
    if A < 4: return
    d.rectangle([X - sz / 2, Y - sz / 2, X + sz / 2, Y + sz / 2], fill=col + (A,))
    if sz >= 2.4 * K:
        L = 3 * K + 2.2 * sz
        d.line([(X - L, Y), (X + L, Y)], fill=col + (A // 3,)); d.line([(X, Y - L), (X, Y + L)], fill=col + (A // 3,))

# ------------------------------------------------ 句ごとのかけら
_LF = {}
def lowfreq(seed, gx=7, gy=4, blur=30):
    k = (seed, gx, gy, blur)
    if k in _LF: return _LF[k]
    lo = np.random.default_rng(seed).random((gy, gx)).astype(np.float32)
    m = np.asarray(Image.fromarray((lo * 255).astype('uint8')).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur * K))).astype(np.float32) / 255.0
    _LF[k] = m; return m

# (名前, 句の頭, 出る秒, 育つ秒, 引き始め, 引く秒, 半径 px, 置き方)。面積の変化が 1 秒 5% 以内になるよう半径・秒を合わせた（tools/sabi2_v4_metrics.py で確かめる）
PTAB = [
    ('P1', 198.53, 198.75, 3.4, 203.0, 5.0, 82, 'seed'),
    ('P2', 200.00, 200.90, 3.6, 205.4, 5.0, 105, 'seed'),
    ('P3', 205.59, 205.85, 3.0, 209.0, 4.5, 81, 'seed'),
    ('P4', 207.06, 207.45, 3.0, 210.4, 3.6, 94, 'seed'),
    ('P5', 212.65, 212.90, 5.0, 217.5, 6.0, 122, 'head'),      # 目線が上がる：顔の後ろに初めて
    ('P6', 214.41, 215.40, 4.0, 218.0, 5.0, 72, 'seed'),
    ('P7', 216.18, 217.00, 2.0, 218.8, 4.0, 60, 'seed'),      # 褪せゆく：見ている前で出て、すぐ薄れる
    ('P8', 219.71, 219.90, 3.0, 223.2, 3.6, 107, 'left'),      # 彩りが：見ている左の空
    ('P9', 221.47, 221.80, 2.0, 222.6, 3.0, 85, 'left2'),      # 刹那の：破片に割れて舞う
]
PATCH = []
def _cuts_of(a, b):
    return [c[0] for c in D.CUTS if c[1] < b and c[2] > a]
def plan_patches():
    prev = None
    for nm, tp, tb, G, td, Dd, R, how in PTAB:
        life = (tb, td + Dd)
        cs = _cuts_of(*life)
        keep = np.min(np.stack([D.cut_info(c)['keep'] for c in cs]), 0)
        if how == 'head':
            r = D.S.rec(213.6); ex = (D.P2(r, 'eyeL')[0] + D.P2(r, 'eyeR')[0]) / 2; ey = (D.P2(r, 'eyeL')[1] + D.P2(r, 'eyeR')[1]) / 2
            c = (ex + 70, ey - 90)
        elif how in ('left', 'left2'):
            c = (W * 0.24, H * 0.30) if how == 'left' else (W * 0.38, H * 0.17)
        else:
            cn = D.cut_at(tp + 0.01)
            evs = [e for e in D.EVENTS.get(cn, []) if e['t'] >= tp - 0.05]
            if evs:
                e = evs[0]; g = D.field(cn)[e['path'][-1][0]]; sx, sy = D.gpos(g, cn, e['path'][-1][1])
            else: sx, sy = W * 0.2, H * 0.3
            best = None
            for y in range(40, int(H * 0.75), 12):
                for x in range(40, W - 40, 12):
                    sc = keep[y, x] * 1.0 + 0.35 * (1 - y / H) - 0.0016 * math.hypot(x - sx, y - sy)
                    if prev is not None: sc += 0.0009 * min(400.0, math.hypot(x - prev[0], y - prev[1]))      # 前の句と別の所へ
                    if x - R * 0.6 < 0 or x + R * 0.6 > W: sc -= 0.3
                    if best is None or sc > best[0]: best = (sc, x, y)
            c = (best[1], best[2])
        # 引いていく間に少し流れる（次の所へ移る気配）
        PATCH.append(dict(nm=nm, tb=tb, G=G, td=td, Dd=Dd, R=R, c=c, seed=600 + len(PATCH)))
        prev = c
    for i, p in enumerate(PATCH):
        nx = PATCH[i + 1]['c'] if i + 1 < len(PATCH) else p['c']
        p['drift'] = ((nx[0] - p['c'][0]) * 0.18, (nx[1] - p['c'][1]) * 0.18)
    print('LOG patches', [(p['nm'], [int(v) for v in p['c']], p['R']) for p in PATCH], flush=True)

def life(p, t):
    g = lin_ease((t - p['tb']) / p['G']) if t > p['tb'] else 0.0
    return g * (1 - lin_ease((t - p['td']) / p['Dd']))

def mask(t, dy=0.0):
    """かけらの場 M（H×W、0〜1）。かけらは「広がる半径」で育つ（中の濃さは一定）＝面積が life に比例して一定の速さで変わる。縁は揺らぎで崩す"""
    M = np.zeros((H, W), np.float32)
    for p in PATCH:
        l = life(p, t)
        if l < 0.004: continue
        u = min(1.0, max(0.0, (t - p['tb']) / (p['td'] + p['Dd'] - p['tb'])))
        cx = p['c'][0] + p['drift'][0] * u; cy = p['c'][1] + p['drift'][1] * u + dy
        Re = p['R'] * math.sqrt(l)
        nz = lowfreq(p['seed'], 9, 6, 22); nz2 = lowfreq(p['seed'] + 50, 20, 12, 9)
        rr = np.sqrt(((XX - cx) / 1.30) ** 2 + ((YY - cy) / 0.85) ** 2) / (0.70 + 0.40 * nz + 0.25 * nz2)
        fe = 26.0 * K + 0.25 * Re
        g = np.clip((Re - rr) / fe + 0.5, 0, 1); g = g * g * (3 - 2 * g)
        M = 1 - (1 - M) * (1 - g)
    return M

def open_k(t):
    """212.9 からの空の明るさの一段（0.5 秒）と、終わりにかけての落ち着き"""
    return float(ss((t - D.OPEN_T) / 0.5))

# ------------------------------------------------ 地
_BG = None
def bg():
    global _BG
    if _BG is None: _BG = np.asarray(D.bg(1).convert('RGB')).astype(np.float32)
    return _BG

def star_layer(t, rec, M, base, gain, size_k, dy):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x, y, ok = project(STARV, rec)
    for i in np.nonzero(ok)[0]:
        X, Y = float(x[i]), float(y[i])
        if not (0 <= X < W and 0 <= Y < H): continue
        m = float(M[int(Y), int(X)])
        a = STBR[i] * (base + (gain - base) * m ** 1.1) * (0.85 + 0.15 * math.sin(2.9 * t + STPH[i]))
        draw_star(d, X, Y, STSZ[i] * K * (1.0 + size_k * m), tuple(int(v) for v in STCOL[i]), int(255 * min(1.0, a)))
    return lay

def fine_layer(t, rec, A, dy, col=(225, 232, 255)):
    """細かい星（1.2px）。A（H×W）の所だけ"""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x, y, ok = project(FINEV, rec)
    for i in np.nonzero(ok)[0]:
        X, Y = float(x[i]), float(y[i])
        if not (0 <= X < W and 0 <= Y < H): continue
        a = float(A[int(Y), int(X)]) * FIBR[i] * (0.8 + 0.2 * math.sin(3.3 * t + FIPH[i]))
        if a < 0.03: continue
        d.rectangle([X - 0.6, Y - 0.6, X + 0.6, Y + 0.6], fill=col + (int(255 * min(1.0, a)),))
    return lay

def _np2im(a): return Image.fromarray(np.clip(a, 0, 255).astype('uint8'), 'RGB').convert('RGBA')

# ------------------------------------------------ 案 A
def sky_a(t, rec, M, ok_, dy):
    base = bg().copy()
    glow = np.asarray(Image.fromarray((M * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(26))).astype(np.float32) / 255.0
    base += glow[..., None] * np.array((14, 22, 56), np.float32) * (0.7 + 0.5 * ok_)
    img = _np2im(base)
    st = star_layer(t, rec, M, 0.10 + 0.16 * ok_, 1.0, 0.45, dy)
    fi = fine_layer(t, rec, M ** 1.2 * (0.85 + 0.3 * ok_), dy)
    img.alpha_composite(fi); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.6))); img.alpha_composite(st)
    return img

# ------------------------------------------------ 案 B
_FOG = None
def fog_tex():
    """霧の素（2 枚の灰の字の層、画の 1.6 倍の大きさ）"""
    global _FOG
    if _FOG is None:
        rng = random.Random(4242); outs = []
        pool = [p for p in D.PHR if 3 <= len(p) <= 9]
        for li, (n, sz, al, col) in enumerate(((900, (9, 13), (60, 110), (150, 156, 178)), (300, (18, 26), (50, 90), (172, 178, 198)))):
            Wt, Ht = int(W * 1.6), int(H * 1.6)
            lay = Image.new('RGBA', (Wt, Ht), (0, 0, 0, 0))
            for _ in range(n):
                ph = rng.choice(pool); s_ = rng.randint(*sz); x = rng.uniform(0, Wt); y = rng.uniform(0, Ht)
                for ch, px, py, ss_, rot in D.phrase_layout(x, y, s_, ph, random.Random(rng.random()), spread=0.9, ang=rng.gauss(0, 0.25)):
                    D.paste_c(lay, D.glyph_tile(ch, ss_, col + (rng.randint(*al),)).rotate(rot, resample=Image.BICUBIC), px % Wt, py % Ht)
            outs.append(lay.filter(ImageFilter.GaussianBlur(0.9 if li == 0 else 1.6)))
        _FOG = outs
    return _FOG
def _wrapcrop(im, ox, oy):
    Wt, Ht = im.size; ox %= Wt; oy %= Ht
    big = Image.new('RGBA', (Wt * 2, Ht * 2)); big.paste(im, (0, 0)); big.paste(im, (Wt, 0)); big.paste(im, (0, Ht)); big.paste(im, (Wt, Ht))
    return big.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))
def cam_yaw_px(rec):
    f = rec['cam']['fwd']; return math.atan2(f[0], f[1]) * rec['cam']['lens'] / 36.0 * W
_DEEP = None
def deep_sky():
    global _DEEP
    if _DEEP is None:
        k = (YY / (H - 1))[..., None]
        base = np.array((8, 14, 46), np.float32) * (1 - k) + np.array((16, 26, 72), np.float32) * k      # 晴れ間の空は深い青（黒い穴に見せない）
        _DEEP = base + lowfreq(911, 12, 7)[..., None] * np.array((14, 26, 54), np.float32)
    return _DEEP
def sky_b(t, rec, M, ok_, dy):
    # 霧の濃さ：低い周波数のむら × 晴れ（M）。目線が上がってからは全体に少し薄く
    dens = 0.80 + 0.30 * (lowfreq(5150, 8, 5, 34) - 0.5) + 0.14 * (lowfreq(5151 + int(t // 9), 6, 4, 40) - 0.5) * 0
    # 晴れ間は霧らしく：大きくぼかし、細かい揺らぎで千切る（水たまり・穴の縁にしない）
    Mb = np.asarray(Image.fromarray((np.clip(M, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(16))).astype(np.float32) / 255.0
    wisp = lowfreq(5160, 26, 15, 7) * 0.6 + lowfreq(5161 + int(t * 0.5) % 3, 14, 8, 12) * 0.0 + 0.4 * lowfreq(5162, 40, 22, 5)
    Mc = np.clip(Mb * (0.55 + 0.9 * wisp) * 1.25, 0, 1)
    fogop = np.clip(dens * (1 - Mc) * (1 - 0.55 * ok_), 0, 1)
    deep = deep_sky()
    hz = np.array((58, 64, 86), np.float32) + lowfreq(5152, 10, 6, 28)[..., None] * np.array((16, 16, 20), np.float32)      # 霧の地の色
    img_np = deep * (1 - fogop[..., None]) + hz * fogop[..., None]
    # 晴れ間の縁：月明かりの雲の縁のように少し明るい
    gy, gx = np.gradient(np.asarray(Image.fromarray((Mc * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255.0)
    edge = np.clip(np.hypot(gx, gy) * 18, 0, 1) * (1 - Mc * 0.6)
    img_np += edge[..., None] * np.array((54, 64, 90), np.float32)
    img = _np2im(img_np)
    # 深い空の星（晴れ間で見える）
    st = star_layer(t, rec, 1 - fogop, 0.0, 1.0, 0.25, dy)
    fi = fine_layer(t, rec, np.clip(1 - fogop * 1.3, 0, 1), dy)
    fi2 = fine_layer(t + 1.7, rec_shift(rec, 0.013), np.clip(1 - fogop * 1.3, 0, 1) * 0.8, dy)
    img.alpha_composite(fi); img.alpha_composite(fi2); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.6))); img.alpha_composite(st)
    # 霧の字（2 層、別の速さで流れる。カメラの向きで少しずれる）
    yp = cam_yaw_px(rec)
    for li, tex in enumerate(fog_tex()):
        sp = (7.0, 13.0)[li]
        lay = _wrapcrop(tex, -t * sp - yp * (0.25, 0.4)[li] + 300 * li, -t * 2.0 * (li + 1) - dy * (0.6, 0.8)[li] + 170 * li)
        a = np.asarray(lay.split()[3]).astype(np.float32) * fogop * (0.95, 0.75)[li]
        lay.putalpha(Image.fromarray(np.clip(a, 0, 255).astype('uint8')))
        img.alpha_composite(lay)
    return img

# ------------------------------------------------ 案 C
def arc_y(x): return H * 0.12 + H * 0.33 * ((x - W * 0.5) / (W * 0.5)) ** 2
_BAND = None
def band_tex():
    """帯の芯の細かい星と雲（画の 3 倍の幅、横に流す）"""
    global _BAND
    if _BAND is None:
        Wt = W * 3; rng = random.Random(31)
        lay = Image.new('RGBA', (Wt, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for _ in range(9000):
            x = rng.uniform(0, Wt); v = rng.gauss(0, 26) + 100
            if 0 <= v < 200: d.rectangle([x - 0.6, v - 0.6, x + 0.6, v + 0.6], fill=(225, 232, 255, int(255 * rng.uniform(0.3, 1.0))))
        lo = np.random.default_rng(32).random((8, 60)).astype(np.float32)
        cl = np.asarray(Image.fromarray((lo * 255).astype('uint8')).resize((Wt, 200), Image.BICUBIC).filter(ImageFilter.GaussianBlur(10))).astype(np.float32) / 255.0
        prof = np.exp(-((np.arange(200) - 100) / 42.0) ** 2)[:, None]
        neb = np.zeros((200, Wt, 4), np.float32); neb[..., 0] = 80; neb[..., 1] = 118; neb[..., 2] = 200; neb[..., 3] = np.clip((0.3 + 0.9 * cl) * prof * 110, 0, 255)
        nb = Image.fromarray(neb.astype('uint8'), 'RGBA'); nb.alpha_composite(lay)
        _BAND = nb
    return _BAND
def band_field(dy):
    yc = arc_y(XX) + dy + (lowfreq(700, 9, 5, 30) - 0.5) * 50
    return np.exp(-((YY - yc) / 58.0) ** 2), yc
def sky_c(t, rec, M, ok_, dy):
    img = _np2im(bg().copy())
    Bm, yc = band_field(dy)
    lit = np.clip(Bm * (0.26 + 0.16 * ok_ + 0.85 * np.clip(M * 1.3, 0, 1)), 0, 1)      # 灯っていない所も帯と分かる濃さ
    if D.S.cut(t) == 7: lit = np.clip(lit * band_spill_k(t), 0, 1)      # v8：帯が灯ってから割れ目が空き、零れた分だけ痩せる
    # 帯：横に流す（カメラの向き）＋弧に沿って曲げる（列ごとに縦にずらす）
    tex = np.asarray(band_tex()).astype(np.float32); Wt = tex.shape[1]
    ox = int(-cam_yaw_px(rec) * 0.9 - t * 4.0) % Wt
    cols = (np.arange(W) + ox) % Wt
    rows = (YY - yc + 100).astype(np.int32)
    inb = (rows >= 0) & (rows < 200)
    samp = np.zeros((H, W, 4), np.float32)
    samp[inb] = tex[rows[inb], np.broadcast_to(cols, (H, W))[inb]]
    a = samp[..., 3:4] / 255.0 * lit[..., None] / np.maximum(Bm[..., None], 0.05) * np.clip(Bm[..., None] * 3, 0, 1)
    out = np.asarray(img.convert('RGB')).astype(np.float32) * (1 - np.clip(a, 0, 1)) + samp[..., :3] * np.clip(a, 0, 1)
    img = _np2im(out)
    st = star_layer(t, rec, lit, 0.08 + 0.12 * ok_, 1.0, 0.3, dy)
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.6))); img.alpha_composite(st)
    return img, lit

# ------------------------------------------------ 入口
def sky(t, te, cn, dy, ch):
    rec = D.S.rec(t)
    M = mask(te, dy); ok_ = open_k(te)
    if SKYK == 'A': img = sky_a(te, rec, M, ok_, dy); Mo = M
    elif SKYK == 'B': img = sky_b(te, rec, M, ok_, dy); Mo = M
    else: img, Mo = sky_c(te, rec, M, ok_, dy)
    return img, Mo

def halo(img, ch):
    """人物の後ろを少し暗く（白い服が霧・空と混ざらないように）。B は強め"""
    k = 0.42 if SKYK == 'B' else 0.16
    a = ch.split()[3]
    if a.getbbox() is None: return
    h = a.filter(ImageFilter.MaxFilter(kodd(9))).filter(ImageFilter.GaussianBlur(22 * K))
    dark = Image.new('RGBA', (W, H), (4, 6, 16, 0)); dark.putalpha(h.point(lambda v: int(v * k)))
    img.alpha_composite(dark)

# ------------------------------------------------ カット 7：かけらが破片に割れて舞う
FR = []
def plan_frags():
    rng = random.Random(9090)
    p9 = next(p for p in PATCH if p['nm'] == 'P9'); p8 = next(p for p in PATCH if p['nm'] == 'P8')
    for i in range(110):
        src = p9 if rng.random() < 0.6 else p8
        ts = 221.55 + rng.random() ** 1.3 * 2.4
        ang = rng.uniform(0, 6.283); rr = src['R'] * 0.6 * math.sqrt(rng.random())
        x0 = src['c'][0] + math.cos(ang) * rr * 1.3; y0 = src['c'][1] + math.sin(ang) * rr * 0.85
        FR.append(dict(ts=ts, x0=x0, y0=y0, vx=rng.uniform(14, 42), vy=rng.uniform(-16, 4), ax=rng.uniform(18, 46), ay=rng.uniform(10, 26),
                       w1=rng.uniform(0.5, 1.2), w2=rng.uniform(0.4, 1.0), p1=rng.uniform(0, 6.3), p2=rng.uniform(0, 6.3),
                       sz=rng.uniform(5, 15) * (1.25 if rng.random() < 0.2 else 1.0), r0=rng.uniform(0, 360), om=rng.uniform(-160, 160),
                       fo=224.4 + rng.uniform(0.0, 1.6), fd=rng.uniform(1.8, 2.6), nv=rng.randint(3, 5), sh=[rng.uniform(0.6, 1.0) for _ in range(5)], ph=rng.uniform(0, 6.3)))
FCOL = {'A': ((70, 96, 190), (235, 242, 255)), 'B': ((8, 12, 40), (230, 238, 255)), 'C': ((96, 132, 214), (240, 246, 255))}
def frag_state(f, t, dy):
    u = t - f['ts']
    x = f['x0'] + f['vx'] * u + f['ax'] * math.sin(f['w1'] * u + f['p1']) - f['ax'] * math.sin(f['p1'])
    y = f['y0'] + f['vy'] * u + f['ay'] * math.cos(f['w2'] * u + f['p2']) - f['ay'] * math.cos(f['p2']) + dy
    a = min(1.0, u / 0.5) * (1 - float(ss((t - f['fo']) / f['fd'])))
    return x, y, a
def frags(t, te, cn, dy):
    if cn != 7 or not FR: return None
    if te < 221.5: return None
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    fill, edge = FCOL[SKYK]
    for f in FR:
        if te < f['ts']: continue
        x, y, a = frag_state(f, te, dy)
        if a < 0.02 or not (-20 < x < W + 20 and -20 < y < H + 20): continue
        rot = math.radians(f['r0'] + f['om'] * (te - f['ts']))
        flip = abs(math.cos(rot * 0.7 + f['ph']))      # 花びらのように翻る（細くなる・光る）
        pts = []
        for k in range(f['nv']):
            th = rot + k * 2 * math.pi / f['nv']; rr = f['sz'] * f['sh'][k] * 0.5
            px, py = math.cos(th) * rr, math.sin(th) * rr * (0.35 + 0.65 * flip)
            pts.append((x + px, y + py))
        glint = 0.55 + 0.45 * (1 - flip) ** 3
        A = int(255 * a * (0.80 + 0.20 * math.sin(5 * te + f['ph'])))
        d.polygon(pts, fill=fill + (int(A * 0.85),), outline=tuple(int(c * glint + 40 * (1 - glint)) for c in edge) + (A,))
        d.rectangle([x - 0.8, y - 0.8, x + 0.8, y + 0.8], fill=edge + (A,))
    g = lay.filter(ImageFilter.GaussianBlur(1.6)); g.putalpha(g.split()[3].point(lambda v: int(v * 0.6)))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay)
    return out

# ------------------------------------------------ v8 カット 7：天の川が割れて零れる（spill）
# 流れ：220.6 帯がゆっくり灯る → 221.47「刹那」から割れ目が灯って開き、星の粒が細い光条を引いて流れ落ちる（だんだん太く速く）→
#       223.82「舞う」で渦の風に巻かれて舞い上がり、左の空いっぱいに広がる → 224.4〜 零れが細り、粒は雪のように降り・漂いながら薄れる（226.6〜 振り上げ）。
# 粒は人物の後ろ（人物の層の下）。歌詞の箱の中は 0.2 倍（D.lyr_fade）。丸いにじみは使わない（点・光条と、流れに沿ったごく薄い帯の霞）。
SPK = float(os.environ.get('V8_SPILL', '1.0'))
T_SP0 = 220.6; T_MAU = 223.8235; T_SPEND = 227.75
CRACKS = [(70, 26, 0.75), (186, 32, 1.0), (300, 28, 0.9), (402, 22, 0.65)]      # 割れ目（画の x、幅 px、強さ）。顔（x≈460〜）より左
def rmp(t, a, b): return float(ss((t - a) / (b - a)))
def gust(t):
    """舞う の渦の風（223.82 から立ち上がり 224.1 で最大、ゆっくり収まる）＋ そのあとの弱い揺れ"""
    return math.exp(-((t - 224.1) / 0.62) ** 2) if t < 224.1 else 0.28 + 0.72 * math.exp(-((t - 224.1) / 1.1) ** 2)
_BSX = None
def band_spill_k(t):
    """帯の明るさの倍率（列ごと）：灯る → 割れ目が灯ってから空く → 零れた分だけ痩せる"""
    global _BSX
    x = np.arange(W, dtype=np.float32)
    if _BSX is None:
        _BSX = (np.clip(sum(k * np.exp(-((x - c) / (w * 1.5)) ** 2) for c, w, k in CRACKS), 0, 1),
                np.clip(sum(k * np.exp(-((x - c) / (w * 0.9)) ** 2) for c, w, k in CRACKS), 0, 1),
                1 / (1 + np.exp((x - 560) / 40.0)))
    wide, core, left = _BSX
    s = min(SPK, 1.8)
    glow = 1 + s * (0.40 * rmp(t, 220.6, 223.7) - 0.30 * rmp(t, 224.2, 226.8)) * left
    glint = 0.9 * s * math.exp(-((t - 222.4) / 0.9) ** 2) * core      # 割れる前に割れ目が灯る
    hole = (0.30 * rmp(t, 222.2, 223.8) + 0.45 * rmp(t, 223.8, 226.0)) * min(1.0, 0.75 * s) * wide      # 割れ目が空く
    thin = 1 - 0.28 * s * rmp(t, 223.9, 226.8) * left      # 零れた分だけ帯が痩せる
    return ((glow + glint) * (1 - hole) * thin)[None, :]
def _emit(tt):
    e = 0.10 * np.clip((tt - 220.6) / 0.8, 0, 1) + 0.9 * ss((tt - 221.3) / 2.5) ** 1.4 + 0.55 * np.exp(-((tt - 224.0) / 0.40) ** 2)
    return e * (1 - ss((tt - 224.5) / 1.8))
SPF0 = None; SPP = None; SPA = None
def plan_spill():
    global SPF0, SPP, SPA
    rng = np.random.default_rng(4321)
    N = int(9000 * SPK)
    tt = np.linspace(T_SP0, 226.4, 4000); cdf = np.cumsum(_emit(tt)); cdf /= cdf[-1]
    tb = np.interp(rng.random(N), cdf, tt).astype(np.float32)
    pour = rng.random(N) < 0.62
    ck = rng.choice(len(CRACKS), N, p=np.array([c[2] for c in CRACKS]) / sum(c[2] for c in CRACKS))
    cx = np.array([c[0] for c in CRACKS], np.float32)[ck]; cw = np.array([c[1] for c in CRACKS], np.float32)[ck] * (1.0 + 0.25 * (SPK - 1))
    x0 = np.where(pour, cx + rng.normal(0, 1, N) * cw * 0.5, rng.uniform(-30, 560, N)).astype(np.float32)
    nz = lowfreq(700, 9, 5, 30)
    xi = np.clip(x0, 0, W - 1).astype(int); yb = arc_y(x0)
    yi = np.clip(yb, 0, H - 1).astype(int)
    y0 = (yb + (nz[yi, xi] - 0.5) * 50 + rng.normal(0, 1, N) * np.where(pour, 10, 18)).astype(np.float32)
    g = np.where(pour, rng.uniform(170, 290, N), rng.uniform(35, 75, N)) * (1 + 0.35 * (SPK - 1))
    drag = np.where(pour, rng.uniform(0.9, 1.3, N), rng.uniform(1.5, 2.2, N))
    cpl = np.where(pour, 0.5, 1.0)
    life = np.where(pour, rng.uniform(2.6, 4.2, N), rng.uniform(3.2, 5.0, N))
    br = rng.uniform(0.45, 1.0, N) * np.where(pour, 1.0, 0.85)
    u = rng.random(N); sz = np.where(u < 0.035, 3.0, np.where(u < 0.14, 2.0, 1.3))
    col = rng.integers(0, 4, N); ph = rng.uniform(0, 6.3, N)
    # 渦の風（流れ関数の 4 つの波の curl）
    modes = [(2 * math.pi / L * math.cos(a), 2 * math.pi / L * math.sin(a), w, p) for L, a, w, p in
             ((380, 0.6, 1.3, 0.3), (260, 2.1, -1.7, 1.9), (470, 3.6, 0.9, 4.0), (210, 5.0, 2.2, 2.7))]
    def field(x, y, t):
        vx = np.zeros_like(x); vy = np.zeros_like(x)
        for kx, ky, w, p in modes:
            c = np.cos(kx * x + ky * y + w * t + p); vx += ky * c; vy -= kx * c
        k = 1.0 / (2 * math.pi / 300); return vx * k, vy * k
    f0 = int(round((219.6 - D.T0) * D.FPS)) + 1; f1 = int(round((T_SPEND - D.T0) * D.FPS)) + 2
    P = np.zeros((f1 - f0 + 1, N, 2), np.float32); V = np.zeros_like(P)
    x = x0.copy(); y = y0.copy(); vx = rng.normal(-6, 8, N).astype(np.float32); vy = rng.uniform(0, 25, N).astype(np.float32)
    SUB = 3; dt = 1.0 / D.FPS / SUB
    for i, f in enumerate(range(f0, f1 + 1)):
        t = D.T0 + (f - 1) / D.FPS
        P[i, :, 0] = x; P[i, :, 1] = y; V[i, :, 0] = vx; V[i, :, 1] = vy
        for s_ in range(SUB):
            ts = t + s_ * dt; al = ts >= tb
            G = gust(ts) * (0.0 if ts < T_MAU - 0.05 else 1.0) * (SPK ** 0.6)
            G = G * rmp(ts, T_MAU - 0.05, T_MAU + 0.25)
            fx, fy = field(x, y, ts)
            wvx = -18.0 * (1 + G) + 150.0 * G * fx * cpl
            wvy = 150.0 * G * fy * cpl - (55.0 * G * np.where(pour, 0.35, 1.0))      # 舞う：舞い上がる
            ge = g * np.where(pour, 1 - 0.55 * rmp(ts, 224.2, 225.4), 1.0)
            ax = -drag * (vx - wvx); ay = ge - drag * (vy - wvy)
            vx = np.where(al, vx + ax * dt, vx); vy = np.where(al, vy + ay * dt, vy)
            x = np.where(al, x + vx * dt, x); y = np.where(al, y + vy * dt, y)
    SPF0 = f0; SPP = (P, V)
    SPA = dict(tb=tb, life=life, br=br, sz=sz, col=col, ph=ph, pour=pour)
    print('LOG spill', N, 'particles', 'SPK', SPK, flush=True)
SPCOL = np.array([(244, 248, 255), (206, 222, 255), (176, 204, 255), (218, 208, 255)])
_LYRM = None
def lyr_map():
    global _LYRM
    if _LYRM is None:
        st = ki(6); m = np.ones((H // st + 1, W // st + 1), np.float32)      # r1080：目は 6·K（960 と同じ所を見る）
        for j in range(m.shape[0]):
            for i in range(m.shape[1]): m[j, i] = D.lyr_fade(7, i * st, j * st)
        _LYRM = np.asarray(Image.fromarray((m * 255).astype('uint8')).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255.0
    return _LYRM
def spill(t, te, cn, dy):
    if cn != 7 or SPP is None or te < T_SP0: return None
    P, V = SPP; i = int(round((te - D.T0) * D.FPS)) + 1 - SPF0
    if not (0 <= i < len(P)): return None
    A_ = SPA; x = P[i, :, 0]; y = P[i, :, 1] + dy; vx = V[i, :, 0]; vy = V[i, :, 1]
    u = te - A_['tb']
    a = A_['br'] * ss(u / 0.35) * (1 - ss((u - (A_['life'] - 1.0)) / 1.0)) * (u > 0)
    a = a * (1 - 0.88 * rmp(te, 225.3, 227.7)) * (0.82 + 0.18 * np.sin(6.0 * te + A_['ph']))
    a = a * min(1.0, 0.75 + 0.25 * SPK)
    ok = (a > 0.02) & (x > -10) & (x < W + 10) & (y > -10) & (y < H + 10)
    LM = lyr_map()
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    SL = 1.7 / D.FPS      # 光条の長さ（1.7 コマ分の動き）
    for k in np.nonzero(ok)[0]:
        X, Y = float(x[k]), float(y[k])
        xi, yi = min(W - 1, max(0, int(X))), min(H - 1, max(0, int(Y)))
        e = min(1.0, (H - Y) / 40.0, (X + 10) / 30.0)
        A = float(a[k]) * float(LM[yi, xi]) * max(0.0, e)
        if A < 0.02: continue
        c = tuple(int(v) for v in SPCOL[A_['col'][k]]); Ai = int(255 * min(1.0, A))
        sx, sy = float(vx[k]) * SL, float(vy[k]) * SL
        if sx * sx + sy * sy > 4: d.line([(X - sx, Y - sy), (X, Y)], fill=c + (int(Ai * 0.55),))
        s = float(A_['sz'][k])
        d.rectangle([X - s / 2, Y - s / 2, X + s / 2, Y + s / 2], fill=c + (Ai,))
        if s >= 2.9:
            L_ = 7.0; d.line([(X - L_, Y), (X + L_, Y)], fill=c + (Ai // 3,)); d.line([(X, Y - L_), (X, Y + L_)], fill=c + (Ai // 3,))
    al = lay.split()[3]
    # 流れに沿ったごく薄い霞（天の川の雲の色）と光のにじみ（点に沿う。丸い玉は作らない）
    hz = al.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(min(255, v * 2.2 * min(1.4, 0.8 + 0.2 * SPK))))
    haze = Image.new('RGBA', (W, H), (84, 122, 206, 0)); haze.putalpha(hz)
    gl = lay.filter(ImageFilter.GaussianBlur(1.6)); gl.putalpha(gl.split()[3].point(lambda v: int(v * 0.7)))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(haze); out.alpha_composite(gl); out.alpha_composite(lay)
    return out

# ------------------------------------------------ v10 カット 7：零れの向き（上の v8 の spill を置き換える。Python は呼ぶ時に名前を引くので、ここで定義し直した物が使われる）
# 作者 §14（v8）「どこにむかってこぼれてるのか分からないから…ちゃんと向きを考えてほしい」→
#   元＝彼女が見ている左上の天の川の割れ目（1 か所、はっきり灯って開く）／行き先＝右下（彼女の後ろを通って画の下へ）。
#   流れの向きはカットの間ずっと一つ（滝に彼女の側への風が少し）。v8 の「渦で舞い上がる」はやめる。舞う（223.82）は流れが広がり、粒がひらひらする（向きは変えない）。
#   強さは cut7_stronger（V8_SPILL 1.7）を既定に。煙のような霞は薄く（星の点と細い光条で見せる）。
SPK = float(os.environ.get('V8_SPILL', '1.7'))
FLOW = (0.60, 0.80)      # 流れの向き（右下へ。x:y＝0.6:0.8）
PERP = (-0.80, 0.60)
SRC_X = 236.0 * K      # 割れ目の x（帯の上。彼女の目線の先）
def src_xy():
    nz = lowfreq(700, 9, 5, 30); x = SRC_X; y = float(arc_y(x)) + (float(nz[int(arc_y(x)), int(x)]) - 0.5) * 50
    return x, y
def gust(t):
    """舞う：流れが広がり、粒がひらひらする強さ（223.82 から立ち上がり 224.2 で最大、ゆっくり収まる）"""
    return rmp(t, 223.7, 224.2) * (0.35 + 0.65 * math.exp(-((t - 224.2) / 1.0) ** 2)) if t < 224.2 else 0.35 + 0.65 * math.exp(-((t - 224.2) / 1.0) ** 2)
_BSX = None
def band_spill_k(t):
    """帯の明るさの倍率（列ごと）：割れ目の所が灯り（221.0〜）、開いて（222.6〜）、流れ出た分だけ割れ目の周りが痩せる"""
    global _BSX
    x = np.arange(W, dtype=np.float32)
    if _BSX is None:
        _BSX = (np.exp(-((x - SRC_X) / 46.0) ** 2), np.exp(-((x - SRC_X) / 18.0) ** 2), np.exp(-((x - SRC_X) / 150.0) ** 2))
    wide, core, near = _BSX
    s = min(SPK, 1.8)
    glow = 1 + 0.25 * s * rmp(t, 220.6, 223.0) * near - 0.2 * s * rmp(t, 224.4, 227.0) * near
    glint = 1.6 * rmp(t, 220.9, 222.6) * (1 - 0.6 * rmp(t, 224.5, 227.2)) * (wide * 0.6 + core * 0.6)      # 割れ目が灯る（流れている間は灯ったまま）
    hole = 0.55 * rmp(t, 222.4, 224.0) * core + 0.25 * rmp(t, 223.6, 226.2) * wide      # 割れ目の芯が空く
    return ((glow + glint) * (1 - hole))[None, :]
def _emit(tt):
    e = 0.12 * np.clip((tt - 220.9) / 0.6, 0, 1) + 0.88 * ss((tt - 221.4) / 2.4) ** 1.3 + 0.7 * np.exp(-((tt - 224.1) / 0.45) ** 2)
    return e * (1 - 0.85 * ss((tt - 224.6) / 2.4))
def widen(tb): return 1.0 + 1.3 * np.exp(-((tb - 224.1) / 0.7) ** 2)
def plan_spill():
    global SPF0, SPP, SPA
    rng = np.random.default_rng(5150)
    N = int(9000 * SPK)
    tt = np.linspace(220.9, 227.0, 4000); cdf = np.cumsum(_emit(tt)); cdf /= cdf[-1]
    tb = np.interp(rng.random(N), cdf, tt).astype(np.float32)
    pour = rng.random(N) < 0.72      # 流れの芯（速い光条）／ひらひらする粒（遅い）
    sx, sy = src_xy(); wd = widen(tb)
    off = rng.normal(0, 1, N) * np.where(pour, 14, 30) * wd
    x0 = (sx + off).astype(np.float32)
    y0 = (arc_y(x0) + (sy - arc_y(sx)) + rng.normal(0, 1, N) * 6).astype(np.float32)
    g = np.where(pour, rng.uniform(170, 270, N), rng.uniform(50, 90, N)) * (1 + 0.35 * (SPK - 1))
    drag = np.where(pour, rng.uniform(0.75, 1.05, N), rng.uniform(1.2, 1.7, N))
    pv = rng.normal(0, 1, N) * np.where(pour, 9, 20) * wd      # 流れと直角の広がり（舞うの近くで太く）
    fl_a = np.where(pour, 10, 34) * rng.uniform(0.5, 1.2, N); fl_w = rng.uniform(2.0, 4.5, N); fl_p = rng.uniform(0, 6.3, N)
    life = np.where(pour, rng.uniform(3.4, 4.6, N), rng.uniform(3.6, 5.2, N))
    br = rng.uniform(0.5, 1.0, N) * np.where(pour, 1.0, 0.85)
    u = rng.random(N); sz = np.where(u < 0.03, 3.0, np.where(u < 0.14, 2.0, 1.3))
    col = rng.integers(0, 4, N); ph = rng.uniform(0, 6.3, N)
    f0 = int(round((219.6 - D.T0) * D.FPS)) + 1; f1 = int(round((T_SPEND - D.T0) * D.FPS)) + 2
    P = np.zeros((f1 - f0 + 1, N, 2), np.float32); V = np.zeros_like(P)
    a_ = np.zeros(N, np.float32); b_ = np.zeros(N, np.float32)      # 流れの向きの位置・速さ（a 沿い、b 直角）
    va = rng.uniform(8, 30, N).astype(np.float32)
    fx_, fy_ = FLOW; px_, py_ = PERP
    SUB = 3; dt = 1.0 / D.FPS / SUB
    for i, f in enumerate(range(f0, f1 + 1)):
        t = D.T0 + (f - 1) / D.FPS
        G = gust(t) * SPK ** 0.5
        flut = (fl_a * (0.35 + G)) * np.sin(fl_w * (t - tb) + fl_p)      # ひらひら（直角方向の揺れ。向きは変えない）
        bb = b_ + flut; x = x0 + fx_ * a_ + px_ * bb; y = y0 + fy_ * a_ + py_ * bb
        vb = pv + fl_a * (0.35 + G) * fl_w * np.cos(fl_w * (t - tb) + fl_p)
        P[i, :, 0] = x; P[i, :, 1] = y; V[i, :, 0] = fx_ * va + px_ * vb; V[i, :, 1] = fy_ * va + py_ * vb
        for s_ in range(SUB):
            ts = t + s_ * dt; al = ts >= tb
            ge = g * (1 - 0.25 * rmp(ts, 224.0, 224.6) * (1 - 0.0) + 0.25 * rmp(ts, 224.6, 225.6))      # 舞うの間だけ少しゆるむ（止まらない）
            va = np.where(al, np.maximum(10.0, va + (ge - drag * va) * dt), va)
            a_ = np.where(al, a_ + va * dt, a_); b_ = np.where(al, b_ + pv * dt, b_)
    SPF0 = f0; SPP = (P, V)
    SPA = dict(tb=tb, life=life, br=br, sz=sz, col=col, ph=ph, pour=pour)
    print('LOG spill v10', N, 'particles', 'SPK', SPK, 'src', [int(sx), int(sy)], flush=True)
def spill(t, te, cn, dy):
    if cn != 7 or SPP is None or te < 220.9: return None
    P, V = SPP; i = int(round((te - D.T0) * D.FPS)) + 1 - SPF0
    if not (0 <= i < len(P)): return None
    A_ = SPA; x = P[i, :, 0]; y = P[i, :, 1] + dy; vx = V[i, :, 0]; vy = V[i, :, 1]
    u = te - A_['tb']
    a = A_['br'] * ss(u / 0.3) * (1 - ss((u - (A_['life'] - 0.8)) / 0.8)) * (u > 0)
    a = a * (1 - 0.75 * rmp(te, 226.2, 227.7)) * (0.82 + 0.18 * np.sin(6.0 * te + A_['ph']))
    ok = (a > 0.02) & (x > -10) & (x < W + 10) & (y > -10) & (y < H + 30)
    LM = lyr_map()
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    SL = 1.8 / D.FPS
    for k in np.nonzero(ok)[0]:
        X, Y = float(x[k]), float(y[k])
        xi, yi = min(W - 1, max(0, int(X))), min(H - 1, max(0, int(Y)))
        A = float(a[k]) * float(LM[yi, xi])
        if A < 0.02: continue
        c = tuple(int(v) for v in SPCOL[A_['col'][k]]); Ai = int(255 * min(1.0, A))
        sx, sy = float(vx[k]) * SL, float(vy[k]) * SL
        if sx * sx + sy * sy > 4: d.line([(X - sx, Y - sy), (X, Y)], fill=c + (int(Ai * 0.55),))
        s = float(A_['sz'][k])
        d.rectangle([X - s / 2, Y - s / 2, X + s / 2, Y + s / 2], fill=c + (Ai,))
        if s >= 2.9:
            L_ = 7.0; d.line([(X - L_, Y), (X + L_, Y)], fill=c + (Ai // 3,)); d.line([(X, Y - L_), (X, Y + L_)], fill=c + (Ai // 3,))
    al = lay.split()[3]
    hz = al.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(min(70, v * 0.9)))      # v10：霞はごく薄く（煙に見せない）
    haze = Image.new('RGBA', (W, H), (84, 122, 206, 0)); haze.putalpha(hz)
    gl = lay.filter(ImageFilter.GaussianBlur(1.4)); gl.putalpha(gl.split()[3].point(lambda v: int(v * 0.6)))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(haze); out.alpha_composite(gl); out.alpha_composite(lay)
    return out

# ------------------------------------------------ v11 カット 7：崩れた天の川がゆっくり舞って消える（上の v8・v10 の spill を置き換える）
# 作者（v10）「舞っていったら消える形で舞う速度はゆっくりにするのはどうかな？天の川が崩れて天に登るのがいいのか？」→ 演出意図（docs/sabi2_spec_v3.md 末尾）：
#   2S の終わりは失う側。「彩りが ららららららら」＝色は一瞬舞って消える。昇る（取り戻す）のは 3S の「零れど」に取っておく。
#   A（推し）：左上の割れ目から帯が崩れ、粒（花びら・雪のような小さなかけら）がゆっくり翻りながら降り、舞いきった粒から消える（寿命 1.5〜3 秒）。
#              「刹那」から始まり、「舞う」（223.8）で一番多く、227.7 にはほぼ消える。帯は崩れた所が欠けたまま間奏へ。
#   B（比べる用）：同じ崩れ方で、粒がゆっくり天へ昇り、画の上へ抜けながら薄れる（最後の振り上げと同じ向き）。
#   v10 の割れ目の近くの明るい塊（粒がたまる）をなくす：割れ目の灯りを弱く、粒は崩れる縁の広がりに沿って生まれてすぐ離れる。
MODE = os.environ.get('V11_MODE', 'A')
SPK = float(os.environ.get('V11_K', '1.0'))
FLOW = (0.22, 0.97) if MODE == 'A' else (0.05, -1.0)      # 正味の流れ（検査用）
SRC_X = 236.0 * K
def crumble_w(t):
    """崩れた所の半幅（px）：刹那から広がり、舞うの後に止まる"""
    return 14.0 + 96.0 * rmp(t, 221.4, 224.6)
_BSX = None
def band_spill_k(t):
    """帯の明るさの倍率（列ごと）：割れ目が少し灯り → 崩れた幅だけ欠ける（欠けたまま戻らない）"""
    x = np.arange(W, dtype=np.float32); w = crumble_w(t)
    d = np.abs(x - SRC_X)
    hole = np.clip((w + 30 - d) / 60.0, 0, 1); hole = hole * hole * (3 - 2 * hole)
    hole *= 0.95 * rmp(t, 221.5, 223.0)
    edge = np.exp(-((d - w) / 22.0) ** 2) * 0.45 * rmp(t, 221.0, 222.0) * (1 - 0.7 * rmp(t, 224.6, 226.6))      # 崩れていく縁がほのかに灯る
    pre = 0.5 * np.exp(-(d / 26.0) ** 2) * rmp(t, 220.8, 221.6) * (1 - rmp(t, 221.6, 222.6))      # 割れる前に一点が灯る
    return ((1 + edge + pre) * (1 - hole))[None, :]
def _emit(tt):
    e = 0.12 * np.clip((tt - 221.47) / 0.4, 0, 1) + 0.88 * ss((tt - 221.47) / 2.3) ** 1.2
    return e * (1 - ss((tt - 223.9) / 1.6))
def plan_spill():
    global SPF0, SPP, SPA
    rng = np.random.default_rng(1111 if MODE == 'A' else 2222)
    N = int(4800 * SPK)      # 粒を減らして一つずつ見せる（霧の塊にしない）
    tt = np.linspace(221.47, 225.6, 4000); cdf = np.cumsum(_emit(tt)); cdf /= cdf[-1]
    tb = np.interp(rng.random(N), cdf, tt).astype(np.float32)
    # 生まれる所：その時の崩れの幅の中（縁寄り）。帯の芯の高さ ± 帯の太さ
    w = np.array([crumble_w(float(t)) for t in tb], np.float32)
    side = np.where(rng.random(N) < 0.5, -1, 1)
    x0 = SRC_X + side * w * np.sqrt(rng.random(N)) + rng.normal(0, 8, N)
    nz = lowfreq(700, 9, 5, 30); xi = np.clip(x0, 0, W - 1).astype(int); yb = arc_y(x0)
    y0 = yb + (nz[np.clip(yb, 0, H - 1).astype(int), xi] - 0.5) * 50 + rng.normal(0, 16, N)
    if MODE == 'A':
        vx = rng.normal(12, 12, N); vy = rng.uniform(45, 90, N)      # ゆっくり降りる（雪・花びら）、彼女の側へ少し
        life = rng.uniform(1.6, 3.0, N)
    else:
        vx = rng.normal(6, 12, N); vy = -rng.uniform(45, 85, N)      # ゆっくり昇る
        life = rng.uniform(2.0, 3.4, N)
    sw_a = rng.uniform(18, 42, N); sw_w = rng.uniform(1.4, 3.2, N); sw_p = rng.uniform(0, 6.3, N)      # 横の揺れ（ひらひら）
    sp_w = rng.uniform(2.0, 6.0, N) * np.where(rng.random(N) < 0.5, -1, 1); sp_p = rng.uniform(0, 6.3, N)      # 翻り
    ang = rng.uniform(0, 3.14, N)
    br = rng.uniform(0.5, 1.0, N)
    u = rng.random(N); sz = np.where(u < 0.08, 3.6, np.where(u < 0.45, 2.6, 1.4))      # 翻るかけら（2.6〜3.6）と細かい粒
    col = rng.integers(0, 4, N); ph = rng.uniform(0, 6.3, N)
    SPF0 = int(round((219.6 - D.T0) * D.FPS)) + 1; SPP = True
    SPA = dict(tb=tb, x0=x0.astype(np.float32), y0=y0.astype(np.float32), vx=vx, vy=vy, life=life, sw_a=sw_a, sw_w=sw_w, sw_p=sw_p,
               sp_w=sp_w, sp_p=sp_p, ang=ang, br=br, sz=sz, col=col, ph=ph)
    print('LOG spill v11', MODE, N, 'particles', flush=True)
def _pos(A_, u):
    """生まれた直後 0.5 秒は崩れ落ちる／浮き上がる勢いを少し足し、あとは一定のゆっくりした流れ＋横の揺れ"""
    kick = 1.0 + 0.8 * np.exp(-u / 0.35)
    x = A_['x0'] + A_['vx'] * u + A_['sw_a'] * (np.sin(A_['sw_w'] * u + A_['sw_p']) - np.sin(A_['sw_p']))
    y = A_['y0'] + A_['vy'] * (u + 0.8 * 0.35 * (1 - np.exp(-u / 0.35))) + 0.25 * A_['sw_a'] * (np.sin(2 * A_['sw_w'] * u + A_['sw_p']) - np.sin(A_['sw_p']))
    return x, y
def spill(t, te, cn, dy):
    if cn != 7 or SPA is None or te < 220.8: return None
    A_ = SPA; u = te - A_['tb']
    al = (u > 0) & (u < A_['life'])
    if not al.any(): return None
    x, y = _pos(A_, np.maximum(u, 0)); y = y + dy
    lf = A_['life']
    a = A_['br'] * ss(u / 0.7) * (1 - ss((u - 0.45 * lf) / (0.55 * lf)))      # 帯の上では薄く（塊にしない）、離れて舞う所で一番明るい      # 舞いきった粒から消える（後半で薄れる）
    a = a * (1 - 0.6 * rmp(te, 226.4, 227.7)) * al
    if MODE == 'B': a = a * np.clip((y + 10) / 60.0, 0, 1)      # 画の上へ抜けながら薄れる
    ok = (a > 0.02) & (x > -10) & (x < W + 10) & (y > -10) & (y < H + 10)
    LM = lyr_map()
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in np.nonzero(ok)[0]:
        X, Y = float(x[k]), float(y[k])
        xi, yi = min(W - 1, max(0, int(X))), min(H - 1, max(0, int(Y)))
        fl = abs(math.cos(A_['sp_w'][k] * u[k] + A_['sp_p'][k]))      # 翻り：細くなり、正面を向くと光る
        A = float(a[k]) * float(LM[yi, xi]) * (0.55 + 0.45 * (1 - fl) ** 2 + 0.25 * fl)
        if A < 0.02: continue
        c = tuple(int(v) for v in SPCOL[A_['col'][k]]); Ai = int(255 * min(1.0, A))
        s = float(A_['sz'][k]); th = float(A_['ang'][k] + 0.6 * A_['sp_w'][k] * u[k])
        L = s * (0.9 + 1.6 * fl); dx, dy_ = math.cos(th) * L / 2, math.sin(th) * L / 2      # 小さなかけら（翻る細い片）
        if s >= 2.0: d.line([(X - dx, Y - dy_), (X + dx, Y + dy_)], fill=c + (Ai,), width=1 if s < 3.2 else 2)
        d.rectangle([X - 0.7, Y - 0.7, X + 0.7, Y + 0.7], fill=c + (Ai,))
        if s >= 3.2 and fl < 0.3:
            L_ = 6.0; d.line([(X - L_, Y), (X + L_, Y)], fill=c + (Ai // 3,)); d.line([(X, Y - L_), (X, Y + L_)], fill=c + (Ai // 3,))
    hz = lay.split()[3].filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(min(50, v * 0.7)))
    haze = Image.new('RGBA', (W, H), (84, 122, 206, 0)); haze.putalpha(hz)
    gl = lay.filter(ImageFilter.GaussianBlur(1.3)); gl.putalpha(gl.split()[3].point(lambda v: int(v * 0.6)))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(haze); out.alpha_composite(gl); out.alpha_composite(lay)
    return out

def frags(t, te, cn, dy):
    """v11：v4 の多角形のかけら（P8・P9 の破片）は描かない。割れ目の近くの塊に見えていたため。崩れは spill の粒だけで見せる"""
    return None
# ------------------------------------------------ v12 カット 7：天の川が全部崩れて昇る（上の v11 の B を広げる）＋ 2D の上スワイプ（tools/sabi2_v12_2d.py）
# 作者（v11）「天の川全部にやらないとダメ…量は増やす前ので…うえに登っていくのに合わせてうえにスワイプして星空の画面」→
#   崩れは 221.47「刹那」に左上の割れ目から始まり、帯に沿って両方向へ進み、224.8 には帯の全部が崩れる。崩れた所は欠けたまま（終わりはかすかな跡だけ）。
#   かけらの量は A（増やす前、帯の幅あたり同じ密度）、ゆっくり翻りながら昇り、上へ抜けながら薄れる。
#   EXTRA_DY：スワイプで空を下へずらす量（星は空の上の本当の位置から入ってくる）。
MODE = 'B'
FLOW = (0.0, -1.0)
EXTRA_DY = 0.0
def project(V, rec, dy=0.0):
    f = np.array(rec['cam']['fwd'], np.float32); f /= np.linalg.norm(f)
    up = np.array((0, 0, 1), np.float32)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    fp = rec['cam']['lens'] / 36.0 * W
    z = V @ f; ok = z > 0.2
    x = W / 2 + fp * (V @ r) / np.maximum(z, 1e-3); y = H / 2 - fp * (V @ u) / np.maximum(z, 1e-3) + EXTRA_DY
    ok &= (x > -8 * K) & (x < W + 8 * K) & (y > -8 * K) & (y < H + 8 * K)
    return x, y, ok
FRONT_T = (221.47, 224.8)
def front(t):
    """崩れの前線の左右の x（割れ目から両方向へ。右は彼女の頭の後ろを通って画の右端まで）"""
    k = rmp(t, *FRONT_T) if t > FRONT_T[0] else 0.0
    return SRC_X - (SRC_X + 40 * K) * k, SRC_X + (W + 40 * K - SRC_X) * k
def crumble_w(t): return 0.0
def band_spill_k(t):
    x = np.arange(W, dtype=np.float32); xl, xr = front(t)
    din = np.minimum(x - xl, xr - x)      # 前線の内側への距離（外は負）
    hole = np.clip(din / (70.0 * K), 0, 1); hole = hole * hole * (3 - 2 * hole) * (0.88 if t > FRONT_T[0] else 0.0)
    edge = np.exp(-(din / (20.0 * K)) ** 2) * 0.7 * rmp(t, 221.2, 221.8) * (1 - rmp(t, 224.6, 225.3))      # 崩れていく縁がほのかに灯る
    pre = 0.5 * np.exp(-((x - SRC_X) / (26.0 * K)) ** 2) * rmp(t, 220.8, 221.5) * (1 - rmp(t, 221.5, 222.4))
    tail = 1 - 0.5 * rmp(t, 225.0, 226.6)      # 跡も薄れる
    return ((1 + edge + pre) * (1 - hole) * tail)[None, :]
def _emit(tt):
    e = 0.15 * np.clip((tt - 221.47) / 0.4, 0, 1) + 0.85 * ss((tt - 221.47) / 1.6)
    return e * (1 - 0.80 * ss((tt - 224.6) / 1.4))      # 帯が全部崩れたら細る（終わりまで少しだけ昇り続ける）
def plan_spill():
    global SPF0, SPP, SPA
    rng = np.random.default_rng(1212)
    N = int(4800 * (960 + 80) / 220.0 * 0.55 * SPK)      # r1080：数は 960 の幅で（粒を同じに）      # A の帯の幅あたりの量（A は崩れの幅 約 220 px に 4800 粒）。人物の後ろで見えない分を引いて 0.55
    tt = np.linspace(221.47, 227.3, 5000); cdf = np.cumsum(_emit(tt)); cdf /= cdf[-1]
    tb = np.interp(rng.random(N), cdf, tt).astype(np.float32)
    fr = np.array([front(float(t)) for t in tb], np.float32); xl, xr = fr[:, 0], fr[:, 1]
    atf = rng.random(N) < 0.55      # 前線から剥がれる／崩れた内側から遅れて離れる
    sl = (SRC_X - xl); sr = (xr - SRC_X); pl = sl / np.maximum(sl + sr, 1)
    sidel = rng.random(N) < pl
    xf = np.where(sidel, xl + rng.uniform(0, 40, N), xr - rng.uniform(0, 40, N))
    x0 = np.where(atf, xf, rng.uniform(xl, xr)) + rng.normal(0, 6, N)
    nz = lowfreq(700, 9, 5, 30); xi = np.clip(x0, 0, W - 1).astype(int); yb = arc_y(x0)
    y0 = yb + (nz[np.clip(yb, 0, H - 1).astype(int), xi] - 0.5) * 50 + rng.normal(0, 16, N)
    vx = rng.normal(0, 12, N); vy = -rng.uniform(40, 80, N)
    life = rng.uniform(2.0, 3.4, N)
    sw_a = rng.uniform(18, 42, N); sw_w = rng.uniform(1.4, 3.2, N); sw_p = rng.uniform(0, 6.3, N)
    sp_w = rng.uniform(2.0, 6.0, N) * np.where(rng.random(N) < 0.5, -1, 1); sp_p = rng.uniform(0, 6.3, N)
    ang = rng.uniform(0, 3.14, N); br = rng.uniform(0.5, 1.0, N)
    u = rng.random(N); sz = np.where(u < 0.08, 3.6, np.where(u < 0.45, 2.6, 1.4))
    col = rng.integers(0, 4, N); ph = rng.uniform(0, 6.3, N)
    SPF0 = int(round((219.6 - D.T0) * D.FPS)) + 1; SPP = True
    SPA = dict(tb=tb, x0=x0.astype(np.float32), y0=y0.astype(np.float32), vx=vx, vy=vy, life=life, sw_a=sw_a, sw_w=sw_w, sw_p=sw_p,
               sp_w=sp_w, sp_p=sp_p, ang=ang, br=br, sz=sz, col=col, ph=ph)
    print('LOG spill v12', N, 'particles', flush=True)

# ------------------------------------------------ v12c：昇るかけらに合わせてゆっくり上を見せる（上の v12 を置き換え）
# 作者「ワイプ遅くしてほしい。上がる速度に合わせて上を見せてほしいの」→ 画は 224.6〜227.4 でゆっくり上へ（頭はゆっくり、終わりは星空へ減速）。
#   空（星・帯・かけら）は PAN_SKY、人物は PAN_CH（tools/sabi2_v12c_2d.py）。
#   かけらはカメラと一緒に昇る：画の上で空のずれ（3D の振り上げ＋パン）を打ち消す分だけ余分に昇るので、画の中ではほぼ止まるか少し昇る。
#   帯の跡・星・人物は下へ流れる。かけら自身の昇りはパンの間は 0.35 倍（画の上へすぐ抜けない）。
PAN_T = (float(os.environ.get('V12C_P0', '224.6')), float(os.environ.get('V12C_P1', '227.4')))
PAN_SKY = float(os.environ.get('V12C_SKY', '250')) * K; PAN_CH = float(os.environ.get('V12C_CH', '640')) * K
RIDE = float(os.environ.get('V12C_RIDE', '1.0'))
def pan_k(t):
    """頭はゆっくり入り（u^1.6 で遅らせた余弦）、終わりは減速して止まる"""
    u = min(1.0, max(0.0, (t - PAN_T[0]) / (PAN_T[1] - PAN_T[0]))); v = u ** 1.6
    return 0.5 * (1 - math.cos(math.pi * v))
def _emit(tt):
    e = 0.15 * np.clip((tt - 221.47) / 0.4, 0, 1) + 0.85 * ss((tt - 221.47) / 1.6)
    return e * (1 - 0.62 * ss((tt - 224.6) / 1.4)) * (1 - ss((tt - 226.6) / 0.7))      # パンの間もかけらが生まれ続ける（一緒に昇るかけら）
_BGT = None
def bg_shift(t):
    """空のずれ（3D の振り上げ＋パン）。表をコマより細かく作って補間"""
    global _BGT
    if _BGT is None:
        ts = np.arange(219.5, 228.0, 1.0 / 96, dtype=np.float64)
        _BGT = (ts, np.array([D.tilt_dy(float(x), 7) + PAN_SKY * pan_k(float(x)) for x in ts]))
    return np.interp(t, *_BGT)
_GOT = None
def own_rise(t):
    """かけら自身の昇りの積分（パンの間は 0.35 倍）"""
    global _GOT
    if _GOT is None:
        ts = np.arange(219.5, 228.0, 1.0 / 96, dtype=np.float64)
        g = 1 - 0.65 * np.array([rmp(float(x), 224.6, 225.6) for x in ts])
        _GOT = (ts, np.concatenate([[0], np.cumsum((g[1:] + g[:-1]) / 2 * np.diff(ts))]))
    return np.interp(t, *_GOT)
CUR_TE = 0.0
def _pos(A_, u):
    tb = A_['tb']; te = CUR_TE
    x = A_['x0'] + A_['vx'] * u + A_['sw_a'] * (np.sin(A_['sw_w'] * u + A_['sw_p']) - np.sin(A_['sw_p']))
    ur = own_rise(te) - own_rise(tb)
    y = (A_['y0'] + A_['vy'] * (ur + 0.8 * 0.35 * (1 - np.exp(-u / 0.35)))
         + 0.25 * A_['sw_a'] * (np.sin(2 * A_['sw_w'] * u + A_['sw_p']) - np.sin(A_['sw_p']))
         - RIDE * (bg_shift(te) - bg_shift(np.minimum(tb, te))))      # カメラと一緒に昇る
    return x, y
_spill_v12 = spill
def spill(t, te, cn, dy):
    global CUR_TE
    CUR_TE = te; return _spill_v12(t, te, cn, dy)
def frag_screen(te, dy):
    """検査用：見えるかけらの画の上の位置と濃さ"""
    global CUR_TE
    CUR_TE = te; A_ = SPA; u = te - A_['tb']; al = (u > 0) & (u < A_['life'])
    x, y = _pos(A_, np.maximum(u, 0)); y = y + dy
    lf = A_['life']; a = A_['br'] * ss(u / 0.7) * (1 - ss((u - 0.45 * lf) / (0.55 * lf))) * al
    return x, y, a
_plan_v12 = plan_spill
def plan_spill():
    _plan_v12()
    rng = np.random.default_rng(77)
    late = SPA['tb'] > 224.4      # パンの間に生まれたかけらは長めに舞う（一緒に昇る間に見える）
    SPA['life'] = np.where(late, rng.uniform(3.0, 4.6, len(late)), SPA['life'])
    # 帯が全部崩れた後（224.6〜）に生まれるかけらは、画の右端の前線に固まらないよう帯の全体（画の中）にばらまく
    l2 = SPA['tb'] > 224.6; n2 = int(l2.sum())
    xn = rng.uniform(20, W - 20, n2).astype(np.float32); nz = lowfreq(700, 9, 5, 30); yb = arc_y(xn)
    SPA['x0'][l2] = xn; SPA['y0'][l2] = (yb + (nz[np.clip(yb, 0, H - 1).astype(int), xn.astype(int)] - 0.5) * 50 + rng.normal(0, 16, n2)).astype(np.float32)

_star_layer0 = star_layer
def star_layer(t, rec, M, base, gain, size_k, dy):
    """v12：帯が崩れて消えた後の星空が暗く沈まないよう、星の明るさを 225.6〜227.0 でゆっくり上げる（終わりの画は落ち着いた星空）"""
    return _star_layer0(t, rec, M, base + 0.24 * rmp(t, 225.6, 227.0), gain, size_k, dy)
SPA = None
SKYK = 'A'
def init(mod):
    global D, SKYK
    D = mod; SKYK = mod.SKY
    if not PATCH: plan_patches()
    if not FR: plan_frags()
    if SPA is None: plan_spill()

# ------------------------------------------------ v12d：パンは「刹那」（221.47、昇りはじめ）からじわじわ（上の v12c の pan_k を置き換え）
# 作者（v12c）「登りはじめからもうすこしじわじわうえに持ってって」→ 速さは 221.47 の 0 から 225.85 まで少しずつ上がり（ここまでで全体の CREEP_F）、
#   そのあと 226.55 で一番速く、227.4 で星空へ減速して止まる。速さの形は人物・空で同じ（量だけ違う＝視差）。
PAN_T = (221.47, 227.4)
CREEP_END, PEAK_T = 225.85, 226.55
CREEP_F = float(os.environ.get('V12D_CREEP', '0.24'))      # 225.85 までに送る割合（人物 580 px なら約 140 px：顔は画の中、歌詞から離れたまま）
PAN_SKY = float(os.environ.get('V12C_SKY', '260')) * K; PAN_CH = float(os.environ.get('V12C_CH', '580')) * K
_PK = None
def pan_k(t):
    global _PK
    if _PK is None:
        ts = np.arange(PAN_T[0], PAN_T[1] + 1e-6, 1.0 / 240)
        u1 = np.clip((ts - PAN_T[0]) / (CREEP_END - PAN_T[0]), 0, 1)
        v_c = u1 ** 1.5      # じわじわ：速さは 0 からゆっくり上がる
        a = np.clip((ts - CREEP_END) / (PEAK_T - CREEP_END), 0, 1); b = np.clip((ts - PEAK_T) / (PAN_T[1] - PEAK_T), 0, 1)
        sm = lambda x: x * x * (3 - 2 * x)
        # 速さの形（v1＝225.85 の速さを 1 として、山 vmax は後で割合から決める）
        def prof(vmax): return np.where(ts < CREEP_END, v_c, np.where(ts < PEAK_T, 1 + (vmax - 1) * sm(a), vmax * (1 - sm(b))))
        dt = 1.0 / 240
        def disp(vmax): v = prof(vmax); return np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * dt)])
        d0 = disp(1.0); i_c = int(np.searchsorted(ts, CREEP_END))
        # 225.85 までの量 / 全体 = CREEP_F になる vmax を二分で探す
        lo, hi = 1.0, 200.0
        for _ in range(60):
            m = (lo + hi) / 2; d = disp(m)
            if d[i_c] / d[-1] > CREEP_F: lo = m
            else: hi = m
        d = disp((lo + hi) / 2); _PK = (ts, d / d[-1])
    if t <= PAN_T[0]: return 0.0
    if t >= PAN_T[1]: return 1.0
    return float(np.interp(t, *_PK))
_BGT = None      # 空のずれの表は新しい pan_k で作り直す

# ------------------------------------------------ v14：崩れた天の川が星になって昇り、終わりの星空に収まる（上の v12d に足す）
# 作者（v13 通し）「登るのだと…間奏に入りやすいが文字が星になって登るのが見切れて地味」→
#   ・崩れの細かいかけら（v12d の粒）は半分・明るさ 0.55 に（地の質感として残す）。
#   ・「昇る星」（RISERS）を新しく足す：大きめの星の点＋細い光条・瞬き。数は少なく、はっきり。カメラより速く昇る（画の上で 1.5〜3 px／コマ）。
#     生まれた所（崩れていく帯）から、終わりの星空の居場所（227.4 の画の位置）へ、だんだん遅く収まる。昇りながら少しずつ明るくなる。
#     居場所の 45% は間奏の頭の 2 つの星の群れ（out/work/sabi2/s2v14_interlude_ref.png）の所 → 2S の終わりの星が間奏の星座につながる。
#     画の上で決めた道なので上の端で切れない。揺れは小さく。
#   ・終わりの空の色を 226.7〜227.7 で間奏の頭の空の色へ寄せる（tools/sabi2_v14_2d.py）。
RIS_N = int(os.environ.get('V14_RIS_N', '230'))
CL = [((265 * K, 220 * K), (60 * K, 26 * K), 0.25), ((725 * K, 140 * K), (40 * K, 22 * K), 0.20)]      # 間奏の頭の星の群れ（中心、広がり、割合）
RIS = None; RIS_END = 227.71
def plan_risers():
    """昇る星を選ぶ（受け入れ・棄却）。2 種：
    早い星（222.3〜225.9）：崩れていく帯から、画の上で 90〜170 px 昇りながら明るくなり、昇りきると薄れて空に溶ける（2.2〜3.2 秒）。
    遅い星（225.9〜226.7）：画が下がって帯が低くなった所から昇り、227.71 に終わりの星空の居場所（多くは間奏の頭の 2 つの星座）に収まって残る。"""
    global RIS
    rng = np.random.default_rng(1414); nz = lowfreq(700, 9, 5, 30)
    acc = []; tries = 0; n_e, n_l = int(RIS_N * 0.55), RIS_N - int(RIS_N * 0.55); ne = nl = 0
    while (ne < n_e or nl < n_l) and tries < 600000:
        tries += 1
        late = ne >= n_e or (nl < n_l and rng.random() < 0.5)
        tb = rng.uniform(225.9, 226.75) if late else rng.uniform(222.3, 225.9)
        xl, xr = front(tb); xl = max(xl, 15); xr = min(xr, W - 15)
        if xr - xl < 20: continue
        if late:
            uc = rng.random()
            if uc < 0.80:
                (cx, cy), (sx, sy), _ = CL[0] if uc < 0.45 else CL[1]
                xf = cx + rng.normal(0, sx * 0.8); yf = cy + rng.normal(0, sy * 0.8)
            else: xf = rng.uniform(40, W - 40); yf = rng.uniform(60, 320)
            x0 = xf + rng.normal(0, 40)
        else:
            x0 = rng.uniform(xl, xr); xf = x0 + rng.normal(0, 40); yf = None
        if not (xl <= x0 <= xr): continue
        yb = float(arc_y(x0)) + (float(nz[int(min(H - 1, max(0, arc_y(x0)))), int(min(W - 1, max(0, x0)))]) - 0.5) * 50
        y0 = yb + float(bg_shift(tb)) + rng.normal(0, 10)
        if y0 > H - 15: continue
        if late:
            te_ = 227.71; dyv = y0 - yf
            if not (70 <= dyv <= 200): continue
        else:
            dyv = rng.uniform(90, 170); yf = y0 - dyv; te_ = tb + rng.uniform(2.2, 3.2)
            if yf < 20: continue
        sp = math.hypot(dyv, xf - x0) / (te_ - tb)
        if not (25 <= sp <= (85 if late else 60)): continue
        acc.append((tb, x0, y0, xf, yf, te_, 1.0 if late else 0.0)); ne += (not late); nl += late
    A = np.array(sorted(acc)); N = len(A)
    RIS = dict(tb=A[:, 0], x0=A[:, 1], y0=A[:, 2], xf=A[:, 3], yf=A[:, 4], te=A[:, 5], late=A[:, 6] > 0.5, sz=rng.uniform(3.0, 5.2, N), br=rng.uniform(0.85, 1.0, N), ph=rng.uniform(0, 6.3, N),
               tw=rng.uniform(2.0, 4.0, N), wa=rng.uniform(1.5, 4.0, N), ww=rng.uniform(1.0, 2.0, N), col=rng.integers(0, 4, N))
    ncl = int(sum(1 for r in A if (abs(r[3] - 265) < 150 and abs(r[4] - 220) < 70) or (abs(r[3] - 725) < 110 and abs(r[4] - 140) < 60)))
    print('LOG risers', N, 'tries', tries, 'in clusters', ncl, 'tb', [round(float(x), 2) for x in np.percentile(A[:, 0], [0, 25, 50, 75, 100])], flush=True)
def ris_pos(te):
    R_ = RIS; u = np.clip((te - R_['tb']) / (R_['te'] - R_['tb']), 0, 1)
    e = 1 - (1 - u) ** 1.5      # 昇りはじめが一番速く（平均の 1.5 倍）、居場所へだんだん遅く収まる
    x = R_['x0'] + (R_['xf'] - R_['x0']) * e + R_['wa'] * np.sin(R_['ww'] * (te - R_['tb']) + R_['ph']) * (1 - e)
    y = R_['y0'] + (R_['yf'] - R_['y0']) * e
    return x, y, e
def risers(te, cn):
    if cn != 7 or RIS is None or te < 221.9: return None
    R_ = RIS; x, y, e = ris_pos(te); u = te - R_['tb']
    a = R_['br'] * ss(u / 0.45) * (0.45 + 0.55 * e) * (u > 0) * (0.85 + 0.15 * np.sin(R_['tw'] * te + R_['ph']))
    a = a * np.where(R_['late'], 1.0, 1 - ss((e - 0.6) / 0.4))      # 早い星は昇りきると空に溶ける
    LM = lyr_map()
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in np.nonzero(a > 0.02)[0]:
        X, Y = float(x[k]), float(y[k])
        if not (-10 < X < W + 10 and -10 < Y < H + 10): continue
        A = float(a[k]) * float(LM[min(H - 1, max(0, int(Y))), min(W - 1, max(0, int(X)))])
        c = tuple(int(v) for v in SPCOL[R_['col'][k]]); Ai = int(255 * min(1.0, A)); s = float(R_['sz'][k]) * (0.8 + 0.3 * e[k])
        d.rectangle([X - s / 2, Y - s / 2, X + s / 2, Y + s / 2], fill=c + (Ai,))
        L_ = s * (2.0 + 2.0 * e[k]) * (0.75 + 0.25 * math.sin(R_['tw'][k] * te * 1.3 + R_['ph'][k]))      # 細い光条（瞬き）
        d.line([(X - L_, Y), (X + L_, Y)], fill=c + (int(Ai * 0.6),)); d.line([(X, Y - L_), (X, Y + L_)], fill=c + (int(Ai * 0.6),))
        d.rectangle([X - s / 4, Y - s / 4, X + s / 4, Y + s / 4], fill=(255, 255, 255, Ai))      # 芯は白く
    g = lay.filter(ImageFilter.GaussianBlur(2.2)); g.putalpha(g.split()[3].point(lambda v: min(255, int(v * 1.3))))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay)
    return out
_plan_v14 = plan_spill
def plan_spill():
    _plan_v14()
    rng = np.random.default_rng(1415); N = len(SPA['tb'])
    SPA['br'] = SPA['br'] * 0.42 * (rng.random(N) < 0.5)      # 崩れの細かいかけらは半分・薄く（昇る星を主に）
    plan_risers()
REF = None
def ref_tone():
    """間奏の頭の空の色（星・字を消すため大きくぼかす）"""
    global REF
    if REF is None:
        im = Image.open(D.ROOT + '/out/work/sabi2/s2v14_interlude_ref.png').convert('RGB').resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(36 * K))
        REF = im.convert('RGBA')
    return REF

# ------------------------------------------------ v15：彩りだけが剥がれて昇る（上の v14 の昇る星を置き換え）。docs/sabi2_spec_v3.md 末尾・out/conte/sabi2/v14/review_counterpart.md
# 【作者】昇るのは字から剥がれた彩りだけ。字は砕かず、色の抜けた灰の字で残る（0.5〜1 秒、空の 0.5 倍の速さで下へ流れて消える）。
# 【作者】天の川も言葉でできている扱い：帯の崩れ＝帯の字から白〜淡い青の彩り（光の粒）が剥がれて昇り、帯の小さな灰の字が残って下へ流れる。
# 主役：カット 5〜6 の連鎖で灯った声の色の字（カット 7 で灯っている字）。1 字から大 1（十字）＋小 2〜3（点）の色の星。速さ ±40%・横の揺れ ±6〜10 px。
#   223.82「舞」に割れ目に近い 3〜4 字がいっせいに、224.1〜225.8 に残りが近い順に（間は詰まっていく）。離れる瞬間に字を 2〜3 コマ明るく。
#   色の星はカメラと一緒に昇る（画の上でも 1〜2.5 px／コマ昇る）。大の星は 227.72 に左上のゆるい群れ（間奏の頭の左上の星の群れの所）に収まり、色は保つ。
# 星の描き方は一つ（四角の点、大きい物だけ細い十字＝背景の星と同じ形）。崩れの粒も点で描く（翻る短い線はやめる）。
GREL = {}      # gid → 彩りが剥がれる秒
COL_ST = None; MOTE = None; GREM = None
GROUP = (250 * K, 175 * K, 175 * K, 85 * K)      # 大の星が収まる左上のゆるい群れ（中心 x, y, 半幅 x, y）。間奏の頭の左上の星の群れ（265,220）の少し上
def plan_v15(D2):
    global COL_ST, MOTE, GREM
    rng = np.random.default_rng(1515)
    F = D2.field(7); lits = [g for g in F if g['li'] == 1 and D2.LIT.get(7, {}).get(g['gid'])]
    sx_, sy_ = 236.0 * K, float(arc_y(236.0 * K))
    order = sorted(lits, key=lambda g: (g['x'] - sx_) ** 2 + (g['y'] - sy_) ** 2)
    n = len(order); first = 4
    for i, g in enumerate(order):
        if i < first: tr = 223.82 + 0.04 * i
        else: tr = 224.1 + 1.7 * ((i - first) / max(1, n - first - 1)) ** 0.62      # 間は詰まっていく
        GREL[g['gid']] = tr
    rows = []
    for i, g in enumerate(order):
        tr = GREL[g['gid']]; col = D2.LIT[7][g['gid']][1]; s_ = g['s'] * D2.FK[1]
        for j in range(1 + int(rng.integers(2, 4))):
            big = j == 0
            rows.append(dict(gid=g['gid'], tr=tr + (0 if big else rng.uniform(0.02, 0.2)), dx=rng.normal(0, s_ * 0.25), dy=rng.normal(0, s_ * 0.25),
                             v=(48 if big else 60) * rng.uniform(0.6, 1.4), sw=rng.uniform(6, 10) * (1 if rng.random() < 0.5 else -1), sf=rng.uniform(0.35, 0.8), sp=rng.uniform(0, 6.3),
                             sz=((rng.uniform(5.0, 6.0) if i % 2 == 0 else rng.uniform(3.4, 4.0)) if big else rng.uniform(1.8, 2.8)), col=col, big=big, cross=(big and i % 2 == 0), life=(99 if big else rng.uniform(1.2, 1.8)),
                             gx=GROUP[0] + rng.uniform(-1, 1) * GROUP[2], gy=GROUP[1] + rng.uniform(-1, 1) * GROUP[3], br=rng.uniform(0.85, 1.0), ph=rng.uniform(0, 6.3)))
    COL_ST = rows
    # 帯の灰の字（崩れの前線に生まれ、空の 0.5 倍で下へ流れ、0.6〜1.0 秒で消える）
    nz = lowfreq(700, 9, 5, 30); POOLC = list('彩色記憶言葉想時刻夜星光空影声花今日明風音心夢遠近消残降')
    gr = []
    for i in range(420):
        tb = rng.uniform(221.6, 225.2); xl, xr = front(tb)
        side = rng.random() < (236 * K - max(xl, 0)) / max(1, (min(xr, W) - max(xl, 0)))
        x0 = (xl if side else xr) + (rng.uniform(0, 30) if side else -rng.uniform(0, 30))
        if not (5 < x0 < W - 5): continue
        y0 = float(arc_y(x0)) + (float(nz[int(min(H - 1, arc_y(x0))), int(x0)]) - 0.5) * 50 + rng.normal(0, 14)
        gr.append(dict(tb=tb, x=x0, y=y0, ch=POOLC[int(rng.integers(0, len(POOLC)))], s=rng.uniform(6, 9), life=rng.uniform(0.6, 1.0), rot=rng.uniform(-25, 25), a=rng.uniform(0.35, 0.6)))
    GREM = gr
    print('LOG v15 lit glyphs', n, 'colour stars', len(rows), 'band grey glyphs', len(gr), flush=True)
def col_pos(r, te, D2, dyf):
    """色の星の画の位置。剥がれた時の字の画の位置から、画の上で昇る（カメラと一緒）。大の星は 227.72 に群れへ収まる"""
    g = D2.FIELD[7][r['gid']]; gx, gy = D2.gpos(g, 7, r['tr']); y_tr = gy + dyf(r['tr'])
    u = te - r['tr']
    x = gx + r['dx'] + r['sw'] * math.sin(2 * math.pi * r['sf'] * u + r['sp']) - r['sw'] * math.sin(r['sp'])
    y = y_tr + r['dy'] - r['v'] * u * (1 - 0.3 * min(1.0, u / 3.0))
    if r['big']:      # 群れへ寄せる（終わりに近いほど強く）
        k = ss((te - max(r['tr'], 225.0)) / (227.72 - max(r['tr'], 225.0))) ** 1.3
        x = x + (r['gx'] - x) * k; y = y + (r['gy'] - y) * k
    return x, y
def colour_stars(te, D2, dyf):
    if COL_ST is None: return None
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); LM = lyr_map()
    for r in COL_ST:
        u = te - r['tr']
        if u <= 0 or u > r['life']: continue
        x, y = col_pos(r, te, D2, dyf)
        if not (-10 < x < W + 10 and -10 < y < H + 10): continue
        a = r['br'] * ss(u / 0.25) * (1 - (0 if r['big'] else ss((u - 0.6 * r['life']) / (0.4 * r['life'])))) * (0.88 + 0.12 * math.sin(3.0 * te + r['ph']))
        a *= 0.85 + 0.15 * ss((te - 225.85) / 0.6)      # 225.85〜 一番明るく
        A = a * float(LM[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))]); Ai = int(255 * min(1.0, A)); c = tuple(int(v) for v in r['col']); s = r['sz']
        d.rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=c + (Ai,))
        if r['cross']:      # 十字は字の半分だけ（終わりの群れで十字の星が 20〜30）
            d.rectangle([x - s / 4, y - s / 4, x + s / 4, y + s / 4], fill=(240, 250, 255, Ai))
            L = 3 + 2.2 * s; d.line([(x - L, y), (x + L, y)], fill=c + (Ai // 2,)); d.line([(x, y - L), (x, y + L)], fill=c + (Ai // 2,))
    g = lay.filter(ImageFilter.GaussianBlur(1.4)); g.putalpha(g.split()[3].point(lambda v: min(255, int(v * 0.9))))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay); return out
def band_grey(te, D2, dyf):
    """帯の小さな灰の字（彩りが剥がれた後の残り）。生まれた時の帯の画の位置から、空の 0.5 倍で下へ"""
    if GREM is None: return None
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for r in GREM:
        u = te - r['tb']
        if u <= 0 or u > r['life']: continue
        y = r['y'] + dyf(r['tb']) + 0.5 * (dyf(te) - dyf(r['tb'])) + 4 * K * u
        a = r['a'] * ss(u / 0.15) * (1 - ss((u - 0.4 * r['life']) / (0.6 * r['life'])))
        g = D2.glyph_tile(r['ch'], r['s'], (120, 128, 150, int(255 * a))).rotate(r['rot'], resample=Image.BICUBIC)
        D2.paste_c(lay, g, r['x'], y)
    return lay
def spill_points(t, te, cn, dy):
    """崩れの粒（白〜淡い青の彩り）を点で描く（v12 の翻る短い線をやめる）。位置・濃さは v12c と同じ（カメラと一緒に昇る）"""
    if cn != 7 or SPA is None or te < 220.8: return None
    x, y, a = frag_screen(te, dy); u = te - SPA['tb']; ok = (a > 0.02) & (x > -5) & (x < W + 5) & (y > -5) & (y < H + 5) & (u > 0)
    LM = lyr_map(); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in np.nonzero(ok)[0]:
        if (k % 5) >= 3: continue      # 6 割だけ描く（v14 の量に合わせる。塊の砂に見せない）
        X, Y = float(x[k]), float(y[k]); A = float(a[k]) * 0.55 * (1 - 0.45 * ss((te - 226.6) / 1.1)) * float(LM[min(H - 1, int(Y)), min(W - 1, int(X))])
        if A < 0.02: continue
        s = 0.9 + 0.35 * float(SPA['sz'][k]); c = tuple(int(v) for v in SPCOL[SPA['col'][k]]); Ai = int(255 * min(1.0, A))
        d.rectangle([X - s / 2, Y - s / 2, X + s / 2, Y + s / 2], fill=c + (Ai,))
    g = lay.filter(ImageFilter.GaussianBlur(1.0)); g.putalpha(g.split()[3].point(lambda v: int(v * 0.5)))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay); return out
_plan_v15 = plan_spill
def plan_spill():
    _plan_v15()
    SPA['br'] = SPA['br'] / 0.42 * (SPA['br'] > 0) * 0.0 + np.random.default_rng(1516).uniform(0.5, 1.0, len(SPA['tb']))      # v15：粒は全部、v14 の半分にした分を戻す（明るさは描く所で 0.62）
def risers(te, cn): return None
