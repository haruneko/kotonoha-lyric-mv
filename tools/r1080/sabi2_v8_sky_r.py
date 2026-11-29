"""[r1080 11-26 T10] tools/sabi2_v8_sky.py（2S の星空。tools/r1080/sabi2_v8_2d_r.py から呼ぶ）の解像度の倍率つきの写し（元は変えない）。
大きさは tools/r1080/s2r_common.py（K＝W/960）。K＝1 なら元と同じ画素。名前（W,H,XX,YY,D,project,STARV,FINEV,STBR,STSZ,STPH,STCOL,FIBR,bg,_np2im,
star_layer,sky_c,band_spill_k,lowfreq,mask など）は元と同じ（tools/s2sky_gc_v1.py の patch_sky が差し替える）。
  - K 倍：画の外の余白（±8・±10・±20 px）、星の点の大きさと光条（STSZ は元の値のまま持ち、描くときに K 倍）、細かい星の点、低い周波数のむらのぼかし（lowfreq の blur）、
    かけらの半径 R・縁の幅 26 px・置き場の探しの格子（40・12 px）と距離の項、顔の後ろのかけらのずらし（+70・−90）、空の明るみのぼかし、
    人物の後ろの暗み（MaxFilter 9・ぼかし 22）、帯（案 C）の芯の幅・ゆらぎ・流れの速さ、カット 7 の破片（大きさ・速さ）と零れ（割れ目の x・幅、
    出る所、重さ・風の速さ・渦の波長、点の大きさ・光条、ぼかし、歌詞の箱の薄れの格子）。
  - 割合・角度・時刻・乱数の順はそのまま（乱数を引いてから K 倍するので、K が違っても同じ星・同じ粒）。
--- 以下、元の説明 ---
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
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s2r_common import W, H, K, kp, ki, kodd

D = None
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
    ok &= (x > -kp(8)) & (x < W + kp(8)) & (y > -kp(8)) & (y < H + kp(8))
    return x, y, ok

def rec_shift(rec, da):
    """細かい星を 2 倍にするため、向きを少しずらした別の写し"""
    f = rec['cam']['fwd']; c, s_ = math.cos(da), math.sin(da)
    return dict(rec, cam=dict(rec['cam'], fwd=[f[0] * c - f[1] * s_, f[0] * s_ + f[1] * c, f[2]]))

def draw_star(d, X, Y, sz, col, A):
    """sz は 960 の画素（描くときに K 倍）"""
    if A < 4: return
    s = kp(sz)
    d.rectangle([X - s / 2, Y - s / 2, X + s / 2, Y + s / 2], fill=col + (A,))
    if sz >= 2.4:
        L = kp(3 + 2.2 * sz)
        d.line([(X - L, Y), (X + L, Y)], fill=col + (A // 3,), width=ki(1)); d.line([(X, Y - L), (X, Y + L)], fill=col + (A // 3,), width=ki(1))

# ------------------------------------------------ 句ごとのかけら
_LF = {}
def lowfreq(seed, gx=7, gy=4, blur=30):
    k = (seed, gx, gy, blur)
    if k in _LF: return _LF[k]
    lo = np.random.default_rng(seed).random((gy, gx)).astype(np.float32)
    m = np.asarray(Image.fromarray((lo * 255).astype('uint8')).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(kp(blur)))).astype(np.float32) / 255.0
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
        R = kp(R) if K != 1.0 else R
        life = (tb, td + Dd)
        cs = _cuts_of(*life)
        keep = np.min(np.stack([D.cut_info(c)['keep'] for c in cs]), 0)
        if how == 'head':
            r = D.S.rec(213.6); ex = (D.P2(r, 'eyeL')[0] + D.P2(r, 'eyeR')[0]) / 2; ey = (D.P2(r, 'eyeL')[1] + D.P2(r, 'eyeR')[1]) / 2
            c = (ex + kp(70), ey - kp(90))
        elif how in ('left', 'left2'):
            c = (W * 0.24, H * 0.30) if how == 'left' else (W * 0.38, H * 0.17)
        else:
            cn = D.cut_at(tp + 0.01)
            evs = [e for e in D.EVENTS.get(cn, []) if e['t'] >= tp - 0.05]
            if evs:
                e = evs[0]; g = D.field(cn)[e['path'][-1][0]]; sx, sy = D.gpos(g, cn, e['path'][-1][1])
            else: sx, sy = W * 0.2, H * 0.3
            best = None
            for y in range(ki(40), int(H * 0.75), ki(12)):
                for x in range(ki(40), W - ki(40), ki(12)):
                    sc = keep[y, x] * 1.0 + 0.35 * (1 - y / H) - 0.0016 * math.hypot(x - sx, y - sy) / K
                    if prev is not None: sc += 0.0009 * min(kp(400.0), math.hypot(x - prev[0], y - prev[1])) / K      # 前の句と別の所へ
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
        fe = kp(26.0) + 0.25 * Re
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
        draw_star(d, X, Y, STSZ[i] * (1.0 + size_k * m), tuple(int(v) for v in STCOL[i]), int(255 * min(1.0, a)))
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
        d.rectangle([X - kp(0.6), Y - kp(0.6), X + kp(0.6), Y + kp(0.6)], fill=col + (int(255 * min(1.0, a)),))
    return lay

def _np2im(a): return Image.fromarray(np.clip(a, 0, 255).astype('uint8'), 'RGB').convert('RGBA')

# ------------------------------------------------ 案 A
def sky_a(t, rec, M, ok_, dy):
    base = bg().copy()
    glow = np.asarray(Image.fromarray((M * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(kp(26)))).astype(np.float32) / 255.0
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
                for ch, px, py, ss_, rot in D.phrase_layout(x, y, s_ * K, ph, random.Random(rng.random()), spread=0.9, ang=rng.gauss(0, 0.25)):
                    D.paste_c(lay, D.glyph_tile(ch, ss_ * K, col + (rng.randint(*al),)).rotate(rot, resample=Image.BICUBIC), px % Wt, py % Ht)
            outs.append(lay.filter(ImageFilter.GaussianBlur(kp(0.9 if li == 0 else 1.6))))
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
    Mb = np.asarray(Image.fromarray((np.clip(M, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(kp(16)))).astype(np.float32) / 255.0
    wisp = lowfreq(5160, 26, 15, 7) * 0.6 + lowfreq(5161 + int(t * 0.5) % 3, 14, 8, 12) * 0.0 + 0.4 * lowfreq(5162, 40, 22, 5)
    Mc = np.clip(Mb * (0.55 + 0.9 * wisp) * 1.25, 0, 1)
    fogop = np.clip(dens * (1 - Mc) * (1 - 0.55 * ok_), 0, 1)
    deep = deep_sky()
    hz = np.array((58, 64, 86), np.float32) + lowfreq(5152, 10, 6, 28)[..., None] * np.array((16, 16, 20), np.float32)      # 霧の地の色
    img_np = deep * (1 - fogop[..., None]) + hz * fogop[..., None]
    # 晴れ間の縁：月明かりの雲の縁のように少し明るい
    gy, gx = np.gradient(np.asarray(Image.fromarray((Mc * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(kp(6)))).astype(np.float32) / 255.0)
    edge = np.clip(np.hypot(gx, gy) * kp(18), 0, 1) * (1 - Mc * 0.6)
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
        sp = kp((7.0, 13.0)[li])
        lay = _wrapcrop(tex, -t * sp - yp * (0.25, 0.4)[li] + kp(300) * li, -t * kp(2.0) * (li + 1) - dy * (0.6, 0.8)[li] + kp(170) * li)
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
        Wt = W * 3; rng = random.Random(31); BH = ki(200)
        lay = Image.new('RGBA', (Wt, BH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for _ in range(9000):
            x = rng.uniform(0, Wt); v = rng.gauss(0, kp(26)) + kp(100)
            if 0 <= v < BH: d.rectangle([x - kp(0.6), v - kp(0.6), x + kp(0.6), v + kp(0.6)], fill=(225, 232, 255, int(255 * rng.uniform(0.3, 1.0))))
        lo = np.random.default_rng(32).random((8, 60)).astype(np.float32)
        cl = np.asarray(Image.fromarray((lo * 255).astype('uint8')).resize((Wt, BH), Image.BICUBIC).filter(ImageFilter.GaussianBlur(kp(10)))).astype(np.float32) / 255.0
        prof = np.exp(-((np.arange(BH) - kp(100)) / kp(42.0)) ** 2)[:, None]
        neb = np.zeros((BH, Wt, 4), np.float32); neb[..., 0] = 80; neb[..., 1] = 118; neb[..., 2] = 200; neb[..., 3] = np.clip((0.3 + 0.9 * cl) * prof * 110, 0, 255)
        nb = Image.fromarray(neb.astype('uint8'), 'RGBA'); nb.alpha_composite(lay)
        _BAND = nb
    return _BAND
def band_field(dy):
    yc = arc_y(XX) + dy + (lowfreq(700, 9, 5, 30) - 0.5) * kp(50)
    return np.exp(-((YY - yc) / kp(58.0)) ** 2), yc
def sky_c(t, rec, M, ok_, dy):
    img = _np2im(bg().copy())
    Bm, yc = band_field(dy)
    lit = np.clip(Bm * (0.26 + 0.16 * ok_ + 0.85 * np.clip(M * 1.3, 0, 1)), 0, 1)      # 灯っていない所も帯と分かる濃さ
    if D.S.cut(t) == 7: lit = np.clip(lit * band_spill_k(t), 0, 1)      # v8：帯が灯ってから割れ目が空き、零れた分だけ痩せる
    # 帯：横に流す（カメラの向き）＋弧に沿って曲げる（列ごとに縦にずらす）
    tex = np.asarray(band_tex()).astype(np.float32); Wt = tex.shape[1]
    ox = int(-cam_yaw_px(rec) * 0.9 - t * kp(4.0)) % Wt
    cols = (np.arange(W) + ox) % Wt
    rows = (YY - yc + kp(100)).astype(np.int32)
    inb = (rows >= 0) & (rows < ki(200))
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
    h = a.filter(ImageFilter.MaxFilter(kodd(9))).filter(ImageFilter.GaussianBlur(kp(22)))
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
        if K != 1.0:
            for k_ in ('vx', 'vy', 'ax', 'ay', 'sz'): FR[-1][k_] *= K      # x0・y0 は PATCH（K 倍済み）から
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
        if a < 0.02 or not (-kp(20) < x < W + kp(20) and -kp(20) < y < H + kp(20)): continue
        rot = math.radians(f['r0'] + f['om'] * (te - f['ts']))
        flip = abs(math.cos(rot * 0.7 + f['ph']))      # 花びらのように翻る（細くなる・光る）
        pts = []
        for k in range(f['nv']):
            th = rot + k * 2 * math.pi / f['nv']; rr = f['sz'] * f['sh'][k] * 0.5
            px, py = math.cos(th) * rr, math.sin(th) * rr * (0.35 + 0.65 * flip)
            pts.append((x + px, y + py))
        glint = 0.55 + 0.45 * (1 - flip) ** 3
        A = int(255 * a * (0.80 + 0.20 * math.sin(5 * te + f['ph'])))
        d.polygon(pts, fill=fill + (int(A * 0.85),), outline=tuple(int(c * glint + 40 * (1 - glint)) for c in edge) + (A,), width=ki(1))
        d.rectangle([x - kp(0.8), y - kp(0.8), x + kp(0.8), y + kp(0.8)], fill=edge + (A,))
    g = lay.filter(ImageFilter.GaussianBlur(kp(1.6))); g.putalpha(g.split()[3].point(lambda v: int(v * 0.6)))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay)
    return out

# ------------------------------------------------ v8 カット 7：天の川が割れて零れる（spill）
# 流れ：220.6 帯がゆっくり灯る → 221.47「刹那」から割れ目が灯って開き、星の粒が細い光条を引いて流れ落ちる（だんだん太く速く）→
#       223.82「舞う」で渦の風に巻かれて舞い上がり、左の空いっぱいに広がる → 224.4〜 零れが細り、粒は雪のように降り・漂いながら薄れる（226.6〜 振り上げ）。
# 粒は人物の後ろ（人物の層の下）。歌詞の箱の中は 0.2 倍（D.lyr_fade）。丸いにじみは使わない（点・光条と、流れに沿ったごく薄い帯の霞）。
SPK = float(os.environ.get('V8_SPILL', '1.0'))
T_SP0 = 220.6; T_MAU = 223.8235; T_SPEND = 227.75
CRACKS = [(kp(c), kp(w), k) for c, w, k in ((70, 26, 0.75), (186, 32, 1.0), (300, 28, 0.9), (402, 22, 0.65))] if K != 1.0 else [(70, 26, 0.75), (186, 32, 1.0), (300, 28, 0.9), (402, 22, 0.65)]      # 割れ目（画の x、幅 px、強さ）。顔（x≈460〜）より左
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
                1 / (1 + np.exp((x - kp(560)) / kp(40.0))))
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
    x0 = np.where(pour, cx + rng.normal(0, 1, N) * cw * 0.5, rng.uniform(kp(-30), kp(560), N)).astype(np.float32)
    nz = lowfreq(700, 9, 5, 30)
    xi = np.clip(x0, 0, W - 1).astype(int); yb = arc_y(x0)
    yi = np.clip(yb, 0, H - 1).astype(int)
    y0 = (yb + (nz[yi, xi] - 0.5) * kp(50) + rng.normal(0, 1, N) * np.where(pour, kp(10), kp(18))).astype(np.float32)
    g = np.where(pour, rng.uniform(170, 290, N), rng.uniform(35, 75, N)) * (1 + 0.35 * (SPK - 1)) * K
    drag = np.where(pour, rng.uniform(0.9, 1.3, N), rng.uniform(1.5, 2.2, N))
    cpl = np.where(pour, 0.5, 1.0)
    life = np.where(pour, rng.uniform(2.6, 4.2, N), rng.uniform(3.2, 5.0, N))
    br = rng.uniform(0.45, 1.0, N) * np.where(pour, 1.0, 0.85)
    u = rng.random(N); sz = np.where(u < 0.035, 3.0, np.where(u < 0.14, 2.0, 1.3))      # 960 の画素（描くときに K 倍）
    col = rng.integers(0, 4, N); ph = rng.uniform(0, 6.3, N)
    # 渦の風（流れ関数の 4 つの波の curl）
    modes = [(2 * math.pi / L * math.cos(a), 2 * math.pi / L * math.sin(a), w, p) for L, a, w, p in
             ((kp(380), 0.6, 1.3, 0.3), (kp(260), 2.1, -1.7, 1.9), (kp(470), 3.6, 0.9, 4.0), (kp(210), 5.0, 2.2, 2.7))]
    def field(x, y, t):
        vx = np.zeros_like(x); vy = np.zeros_like(x)
        for kx, ky, w, p in modes:
            c = np.cos(kx * x + ky * y + w * t + p); vx += ky * c; vy -= kx * c
        k = 1.0 / (2 * math.pi / kp(300)); return vx * k, vy * k
    f0 = int(round((219.6 - D.T0) * D.FPS)) + 1; f1 = int(round((T_SPEND - D.T0) * D.FPS)) + 2
    P = np.zeros((f1 - f0 + 1, N, 2), np.float32); V = np.zeros_like(P)
    x = x0.copy(); y = y0.copy(); vx = (rng.normal(-6, 8, N) * K).astype(np.float32); vy = (rng.uniform(0, 25, N) * K).astype(np.float32)
    SUB = 3; dt = 1.0 / D.FPS / SUB
    for i, f in enumerate(range(f0, f1 + 1)):
        t = D.T0 + (f - 1) / D.FPS
        P[i, :, 0] = x; P[i, :, 1] = y; V[i, :, 0] = vx; V[i, :, 1] = vy
        for s_ in range(SUB):
            ts = t + s_ * dt; al = ts >= tb
            G = gust(ts) * (0.0 if ts < T_MAU - 0.05 else 1.0) * (SPK ** 0.6)
            G = G * rmp(ts, T_MAU - 0.05, T_MAU + 0.25)
            fx, fy = field(x, y, ts)
            wvx = kp(-18.0) * (1 + G) + kp(150.0) * G * fx * cpl
            wvy = kp(150.0) * G * fy * cpl - (kp(55.0) * G * np.where(pour, 0.35, 1.0))      # 舞う：舞い上がる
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
        g6 = ki(6); m = np.ones((H // g6 + 1, W // g6 + 1), np.float32)
        for j in range(m.shape[0]):
            for i in range(m.shape[1]): m[j, i] = D.lyr_fade(7, i * g6, j * g6)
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
    ok = (a > 0.02) & (x > -kp(10)) & (x < W + kp(10)) & (y > -kp(10)) & (y < H + kp(10))
    LM = lyr_map()
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    SL = 1.7 / D.FPS      # 光条の長さ（1.7 コマ分の動き）
    for k in np.nonzero(ok)[0]:
        X, Y = float(x[k]), float(y[k])
        xi, yi = min(W - 1, max(0, int(X))), min(H - 1, max(0, int(Y)))
        e = min(1.0, (H - Y) / kp(40.0), (X + kp(10)) / kp(30.0))
        A = float(a[k]) * float(LM[yi, xi]) * max(0.0, e)
        if A < 0.02: continue
        c = tuple(int(v) for v in SPCOL[A_['col'][k]]); Ai = int(255 * min(1.0, A))
        sx, sy = float(vx[k]) * SL, float(vy[k]) * SL
        if sx * sx + sy * sy > 4 * K * K: d.line([(X - sx, Y - sy), (X, Y)], fill=c + (int(Ai * 0.55),), width=ki(1))
        s0 = float(A_['sz'][k]); s = kp(s0)
        d.rectangle([X - s / 2, Y - s / 2, X + s / 2, Y + s / 2], fill=c + (Ai,))
        if s0 >= 2.9:
            L_ = kp(7.0); d.line([(X - L_, Y), (X + L_, Y)], fill=c + (Ai // 3,), width=ki(1)); d.line([(X, Y - L_), (X, Y + L_)], fill=c + (Ai // 3,), width=ki(1))
    al = lay.split()[3]
    # 流れに沿ったごく薄い霞（天の川の雲の色）と光のにじみ（点に沿う。丸い玉は作らない）
    hz = al.filter(ImageFilter.GaussianBlur(kp(10))).point(lambda v: int(min(255, v * 2.2 * min(1.4, 0.8 + 0.2 * SPK))))
    haze = Image.new('RGBA', (W, H), (84, 122, 206, 0)); haze.putalpha(hz)
    gl = lay.filter(ImageFilter.GaussianBlur(kp(1.6))); gl.putalpha(gl.split()[3].point(lambda v: int(v * 0.7)))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(haze); out.alpha_composite(gl); out.alpha_composite(lay)
    return out

SKYK = 'A'
def init(mod):
    global D, SKYK
    D = mod; SKYK = mod.SKY
    if not PATCH: plan_patches()
    if not FR: plan_frags()
    if SPP is None: plan_spill()
