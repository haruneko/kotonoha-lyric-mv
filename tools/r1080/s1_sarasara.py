"""[r1080 11-27] 1S「さらさら」の背景の降る字（設計 docs/s1_sarasara_design_1127.md の v3b、作者 11-27 OK「よいけど二割減らすか」→ 量を 2 割減）。
tools/r1080/sabi_2d_r.py の背景の句の後（人物・歌詞の前）から、env S1_SAND=1 の時だけ呼ぶ（無ければ今と同じ画）。
値はモック tools/r1080/s1_sand_mock.py（SAND_V3=1、作者に見せた v3b の env）と同じで、句の量（rate）だけ 18→14.4。値は 1080 の px で決め、W/1920 倍で描く。
  句：assets/past_lyric_phrases.txt を空白で分け、3〜8 字は丸ごと、9 字以上は助詞の後ろで切る（3 字以上）。記号は落とす。
  字：1080 で 10〜34 px（u^2.3、小さいほど多く暗くゆっくり）。同じ句の字は縦書きの読む順に近く（縦の間 3〜5×、横 ±0.8×大きさ）。
  動き：落ちる速さ 画の高さの 14〜25%/秒、±12% のゆっくりした波（0.2〜0.5 Hz）、右へ 2.5%/秒、横の揺れ ±0.25×大きさ、傾き ±8°（±4° 揺れる）。昇らない。
  時刻：画の外で 109.5〜114.5 に増え、117.8〜119.8 に細る。見せるのは 113.80（cut5 の頭）から。残った字は 120.3〜120.85 に薄れる。
  歌詞の枠の上は背景の句と同じく 2 割まで沈める。"""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT = os.environ['LM_FONT_DIR_WSL'] + '/BIZ-UDMinchoM.ttc'
T_ON, T_OFF, SHOW, FADE = (109.5, 114.5), (117.8, 119.8), 113.80, (120.3, 120.85)
RATE = 18.0 * 0.8
SMIN, SMAX, SK = 10.0, 34.0, 2.3
VMIN, VMAX, FLUT, FF, DRIFT, SWAY, TILT, TSW = 0.14, 0.25, 0.12, (0.2, 0.5), 0.025, 0.25, 8.0, 4.0
X0, SX, SPARSE, SCAT, GAP, VJ, AMIN, ASPAN = 0.24, 0.16, 0.18, 0.8, (3.0, 5.0), 0.06, 0.28, 0.34
PARTS = set('はがをにでともへやねよ')

def env(t):
    a = min(1, max(0, (t - T_ON[0]) / (T_ON[1] - T_ON[0]))); b = 1 - min(1, max(0, (t - T_OFF[0]) / (T_OFF[1] - T_OFF[0]))); return a * b

def cut_phrases():
    out = []
    for p in [x.strip() for x in open('assets/past_lyric_phrases.txt', encoding='utf-8') if x.strip() and not x.startswith('#')]:
        p = ''.join(ch for ch in p.replace('　', ' ') if ch not in '?？!！、。,.…・「」『』()（）"\'~〜')
        for seg in p.split(' '):
            if len(seg) < 3: continue
            if len(seg) <= 8: out.append(seg); continue
            cur = ''
            for i, ch in enumerate(seg):
                cur += ch
                if ch in PARTS and len(cur) >= 3 and len(seg) - i - 1 >= 3: out.append(cur); cur = ''
            if len(cur) >= 3: out.append(cur)
            elif out: out[-1] += cur
    return out

_CL = None
def clumps():
    global _CL
    if _CL is not None: return _CL
    rng = random.Random(11273); out = []; t = T_ON[0]; PH = cut_phrases(); EMAX = 1.3
    while t < T_OFF[1]:
        t += rng.expovariate(RATE * EMAX)
        if rng.random() < env(t) / EMAX:
            u = rng.random() ** SK; s = SMIN + (SMAX - SMIN) * u
            x = rng.uniform(-0.05, 0.95) if rng.random() < SPARSE else rng.gauss(X0, SX)
            ph = rng.choice(PH); vb = rng.uniform(VMIN, VMAX) * (0.8 + 0.4 * u)
            out.append(dict(t0=t, u=u, x=x, s=s, ph=ph, vb=vb, dx=[rng.gauss(0, SCAT) * s for _ in ph], gp=[rng.uniform(*GAP) for _ in ph],
                            sz=[s * rng.uniform(0.9, 1.1) for _ in ph], dv=[1 + rng.uniform(-1, 1) * VJ for _ in ph],
                            ph1=[rng.uniform(0, 6.283) for _ in ph], f1=[rng.uniform(*FF) for _ in ph], ph2=[rng.uniform(0, 6.283) for _ in ph],
                            rot=[rng.uniform(-1, 1) * TILT for _ in ph]))
    _CL = out; return out

_TILE = {}
def gtile(ch, sz, col, a, rot):
    sz = max(4, int(round(sz))); key = (ch, sz)
    if key not in _TILE:
        g = Image.new('L', (sz * 2, sz * 2), 0); ImageDraw.Draw(g).text((sz, sz), ch, font=ImageFont.truetype(FONT, sz), fill=255, anchor='mm'); _TILE[key] = g
    m = _TILE[key].rotate(rot, resample=Image.BICUBIC)
    im = Image.new('RGBA', m.size, col + (0,)); im.putalpha(m.point(lambda v: int(v * a))); return im
def mixcol(u): return tuple(int(a + (b - a) * u) for a, b in zip((150, 160, 196), (214, 220, 240)))

def layer(t, W, H):
    """その時刻の降る字の層（RGBA）。見せない時刻は None"""
    if t < SHOW or t > FADE[1]: return None
    q = W / 1920.0; fade = 1.0 - min(1.0, max(0.0, (t - FADE[0]) / (FADE[1] - FADE[0])))
    lays = [Image.new('RGBA', (W, H), (0, 0, 0, 0)) for _ in range(3)]
    for c in clumps():
        if c['t0'] > t: continue
        L = 0 if c['u'] < 0.35 else 1 if c['u'] < 0.75 else 2; a = (AMIN + ASPAN * c['u']) * fade; col = mixcol(c['u']); dt = t - c['t0']
        for i, ch in enumerate(c['ph']):
            w = 2 * math.pi * c['f1'][i]
            fall = c['vb'] * c['dv'][i] * H * (dt + FLUT / w * (math.sin(w * dt + c['ph1'][i]) - math.sin(c['ph1'][i])))
            y = (-c['s'] * 2 - sum(c['gp']) * c['s'] + sum(c['gp'][:i]) * c['s']) * q + fall
            x = c['x'] * W + c['dx'][i] * q + DRIFT * H * dt + SWAY * c['s'] * q * math.sin(0.5 * w * dt + c['ph2'][i])
            g = gtile(ch, c['sz'][i] * q, col, a, c['rot'][i] + TSW * math.sin(0.5 * w * dt + c['ph1'][i]))
            px, py = int(x - g.width / 2), int(y - g.height / 2)
            if 0 <= px < W - g.width and 0 <= py < H - g.height: lays[L].alpha_composite(g, (px, py))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for L, l in enumerate(lays):
        b = (0.8, 0.35, 0.0)[L] * q
        if b: l = l.filter(ImageFilter.GaussianBlur(b))
        gl = l.filter(ImageFilter.GaussianBlur(5 * q)); gl.putalpha(gl.split()[3].point(lambda a_: int(a_ * 0.5)))
        out.alpha_composite(gl); out.alpha_composite(l)
    return out

def draw(img, t, keep_out, W, H, k):
    """img（背景）に重ねる。keep_out＝歌詞の枠（sabi_2d_r の lyric_boxes）、k＝sabi_2d_r の k()（画素の倍率つき）"""
    from PIL import ImageChops
    lay = layer(t, W, H)
    if lay is None: return
    if keep_out:
        km = Image.new('L', (W, H), 0); kd = ImageDraw.Draw(km)
        for bx in keep_out: kd.rectangle([bx[0] - k(20), bx[1] - k(20), bx[2] + k(20), bx[3] + k(20)], fill=205)
        km = km.filter(ImageFilter.GaussianBlur(k(22))); lay.putalpha(ImageChops.multiply(lay.split()[3], ImageChops.invert(km)))
    img.alpha_composite(lay)
