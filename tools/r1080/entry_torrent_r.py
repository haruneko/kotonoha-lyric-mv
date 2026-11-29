"""[11-27] 1S・2S の入りの言葉の奔流（作者 11-27「一サビとニサビの入…ラスサビの入りと同じ言葉の奔流」「暗転はいれないで…奔流の向こう側は見えてる」「白飛びで良さそう」）の 1080 の組み。
奔流の作りは 3S の入り（tools/r1080/il2_end_torrent_r.py）と同じ：heap_words の 1〜3 字の縦書きの塊、上を軸に回る（|cos| で縮む、裏は暗い鏡）、厚みの暗い側面、奥ほど霞む、
v0＋a·τ、後ほど密、glow、下から満ちる暖かい明かり、白（淡いクリーム）へ抜ける、手前を吹き抜ける大きな塊、琥珀の面。時刻は 3S の着地（顔が映る）からの差（docs/design_entry_torrent_1127.md）：
  出はじめ L−6.16、クレッシェンドの終わり L−1.86、glow L−1.91〜L−0.41、白 L−1.61〜L−0.16、下からの明かり L−1.36〜L−0.21、手前の大きな塊 L−1.51〜L−0.36、着地 L で奔流が抜けて次の画。
3S と違う所：今の画を紺に沈めない（奔流は今の画の上の層、すき間から向こうが見える）。下地は撮影処理の後の画（2D の奔流は撮影処理の後に重ね、3S と同じく ±0.5 の粒）。
叩きつけの字（1S「歌えよ！」・2S「抗え！」の歌詞の層）は奔流・白の上に重ねる（3S と同じ）。
usage: uv run --with pillow --with numpy --with scipy python3 tools/r1080/entry_torrent_r.py <cfg.json> <out dir（新しい）> [n0 n1]
  cfg：{"L":着地秒, "base":[[a,b,"dir/f_%05d.png"],…], "slam":{"dir":…, "t0":…, "from":秒}, "seed":1}"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
CFG = json.load(open(sys.argv[1])); OUT = sys.argv[2]
L = CFG['L']; CR0 = L - 6.16; CR1 = L - 1.86; G0, G1 = L - 1.91, L - 0.41; WH0, WH1 = L - 1.61, L - 0.16
NA = int(sys.argv[3]) if len(sys.argv) > 3 else int(math.ceil(CR0 * 24)); NB = int(sys.argv[4]) if len(sys.argv) > 4 else int(round(L * 24)) - 1
os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080; Q = W / 960.0; QN = 2
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSerifJP-VF.ttf'
CREAM = np.array([253, 248, 236], np.float32) / 255; SIDE = np.array([0.035, 0.04, 0.085], np.float32); BGC = np.array([0.010, 0.013, 0.030], np.float32)
PCOL = [(1.0, 0.60, 0.24)] * 7 + [(1.0, 0.42, 0.20)] * 1 + [(1.0, 0.84, 0.52)] * 2
def ss(a, b, x): x = min(1.0, max(0.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def glyph_chunks(words, p=(0.55, 0.35, 0.10)):
    r = random.Random(11); out = []; seen = set()
    for w in words:
        i = 0
        while i < len(w):
            x = r.random(); n = 1 if x < p[0] else (2 if x < p[0] + p[1] else 3); c = w[i:i + n]; i += n
            if c.strip() and c not in seen: seen.add(c); out.append(c)
    return out
CHUNKS = glyph_chunks([l.split('#')[0].strip() for l in open('assets/heap_words.txt', encoding='utf-8') if l.split('#')[0].strip()])
_f = {}
def font(sz):
    if sz not in _f: f = ImageFont.truetype(FONT, sz); f.set_variation_by_name('Medium'); _f[sz] = f
    return _f[sz]
_s = {}
def sprite(txt, sz, q, back, Lt):
    k = (txt, sz, q, back, Lt)
    if k not in _s:
        if len(_s) > 4000: _s.clear()
        pad = 2 * QN; hh = int(sz * (1.05 * len(txt) - 0.05)) + 2 * pad; ww = sz + 2 * pad
        im = Image.new('L', (ww, hh), 0); d = ImageDraw.Draw(im)
        for i, ch in enumerate(txt): d.text((ww / 2, pad + sz * (0.5 + 1.05 * i)), ch, font=font(sz), fill=255, anchor='mm')
        if back: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        a = np.asarray(im.resize((max(1, int(round(ww * q))), hh), Image.BILINEAR), np.float32) / 255
        ext = max(1, int(round(sz * 0.10 * math.sqrt(max(0.0, 1 - q * q)))))
        s = np.zeros((a.shape[0], a.shape[1] + ext), np.float32)
        for i in range(ext + 1): s[:, i:i + a.shape[1]] = np.maximum(s[:, i:i + a.shape[1]], a)
        a = np.pad(a, ((0, 0), (0, ext)))
        if Lt >= 2:
            def tail(x):
                o = np.zeros((x.shape[0] + Lt, x.shape[1]), np.float32)
                for i in range(Lt): o[i:i + x.shape[0]] += x
                return o / Lt
            a, s = tail(a), tail(s)
        _s[k] = (a, np.clip(s, 0, 1))
    return _s[k]
rng = random.Random(CFG.get('seed', 1)); G = []
def cresc(t): x = min(1.0, max(0.0, (t - CR0) / (CR1 - CR0))); return x * x
t = CR0
while t < L:
    lam = 950.0 * max(0.01, cresc(t)) * (1.0 + 0.6 * ss(L - 1.86, L - 0.76, t)); t += rng.expovariate(lam)
    if t >= L: break
    z = rng.uniform(0.9, 3.4); sz = max(int(9 * Q), int(round(52 * Q / z * rng.uniform(0.9, 1.1))))
    V = (260 + 900 * cresc(t)) * rng.uniform(0.85, 1.15); v = V * 1.6 / z
    G.append(dict(t0=t, txt=rng.choice(CHUNKS), x=rng.uniform(-0.03, 1.03) * W, y0=H + sz * 3.4, v=v * Q, a=0.8 * v * Q, sz=sz, z=z, ph=rng.uniform(0, 6.283),
                  om=rng.uniform(0.25, 0.45) * 0.35 * v / 60, vary=rng.uniform(0.62, 1.0), col=np.array(rng.choice(PCOL), np.float32), bl=0.0 if z < 2.4 else 0.7 * Q))
for i in range(30):
    t0 = L - 1.51 + 1.15 * (i / 30) ** 0.8 + rng.uniform(-0.03, 0.03); z = rng.uniform(0.22, 0.5); sz = int(52 * Q / z); v = rng.uniform(1400, 2000)
    G.append(dict(t0=t0, txt=rng.choice(CHUNKS), x=rng.uniform(0.0, 1.0) * W, y0=H + sz * 2.2, v=v * Q, a=900 * Q, sz=sz, z=z, ph=rng.uniform(0, 6.283),
                  om=rng.uniform(2.5, 4.0), vary=rng.uniform(0.8, 1.0), col=np.array(rng.choice(PCOL), np.float32), bl=rng.choice([0.0, 2.0, 4.0]) * Q))
G.sort(key=lambda g: -g['z'])
BQ = 4 * QN
def blur3(acc, s):
    small = acc.reshape(H // BQ, BQ, W // BQ, BQ, 3).mean((1, 3)); small = ndi.gaussian_filter(small, (s / 4, s / 4, 0))
    return np.repeat(np.repeat(small, BQ, 0), BQ, 1)
YY = (np.arange(H, dtype=np.float32) / H)[:, None, None]
def base_at(n):
    for a, b, pat in CFG['base']:
        if a <= n <= b: return np.asarray(Image.open(pat % n).convert('RGB'), np.float32) / 255
    raise SystemExit(f'base が無い {n}')
def slam_at(t):
    S = CFG.get('slam')
    if not S or t < S['from']: return None
    f = os.path.join(S['dir'], f"f_{int(round((t - S['t0']) * 24)) + 1:04d}.png")
    if not os.path.exists(f): return None
    a = np.asarray(Image.open(f).convert('RGBA').resize((W, H), Image.LANCZOS), np.float32) / 255
    a[..., 3] *= np.clip((a[..., :3].mean(-1) - 0.08) / 0.10, 0, 1)      # 叩きつけの層の「暗い板」（1 コマの不透明な暗い面）は重ねない：字だけ。2S・1S の連番では板は人物の画に替わっている
    return a
for n in range(NA, NB + 1):
    t = n / 24.0; op = f'{OUT}/f_{n:05d}.png'
    if os.path.exists(op): continue
    img = base_at(n); gl = 2.6 * ss(G0, G1, t) ** 2; glow = np.zeros_like(img); sidek = 1 - ss(G0, G0 + 1.0, t)
    for g in G:
        dt = t - g['t0']
        if dt < 0: continue
        y = g['y0'] - g['v'] * dt - 0.5 * g['a'] * dt * dt
        if y < -g['sz'] * 4: continue
        vnow = g['v'] + g['a'] * dt; phi = g['ph'] + g['om'] * dt; c = math.cos(phi); q = max(0.06, round(abs(c) * 8) / 8); back = c < 0
        Lt = int(min(vnow / 110, 0.3 * g['sz'])); a, s = sprite(g['txt'], g['sz'], q, back, Lt); h_, w_ = a.shape
        top = int(round(y - (h_ - Lt) / 2)); left = int(round(g['x'] - w_ / 2))
        if top >= H or top + h_ <= 0 or left >= W or left + w_ <= 0: continue
        y0_, y1_ = max(0, top), min(H, top + h_); x0_, x1_ = max(0, left), min(W, left + w_)
        aa = a[y0_ - top:y1_ - top, x0_ - left:x1_ - left, None]; sa = s[y0_ - top:y1_ - top, x0_ - left:x1_ - left, None] * sidek
        fog = min(0.55, max(0.0, (g['z'] - 1.2) / 4.0))
        face = (g['col'] * 0.78 + CREAM * 0.22) * 1.7 * g['vary'] * (0.55 if back else 1.0) * (0.5 + 0.5 * abs(c)); face = face * (1 - fog) + BGC * fog
        side = SIDE * (1 - fog) + BGC * fog; reg = img[y0_:y1_, x0_:x1_]
        reg[:] = reg * (1 - sa) + side * sa; reg[:] = reg * (1 - aa) + face * aa
        if gl > 0: glow[y0_:y1_, x0_:x1_] += aa * gl * (1 - fog) * (g['col'] * 0.5 + 0.5)
    light = img + glow + blur3(glow, 6) * 0.8 + blur3(glow, 22) * 0.8
    gr = 0.9 * ss(L - 1.36, L - 0.21, t)
    light = light + (np.clip((YY - (1.0 - 1.25 * (0.3 + 0.7 * ss(L - 1.46, L - 0.26, t)))) / 0.8, 0, 1) ** 1.6) * gr * np.array([1.0, 0.74, 0.46], np.float32)
    E = 1.0 + 40.0 * ss(WH0, WH1, t) ** 2; wk = ss(WH0, WH1, t); o = np.minimum(light, 1.0) * (1 - wk) + (1.0 - np.exp(-E * light * 1.6)) * wk
    wv = np.clip((o.min(-1, keepdims=True) - 0.55) / 0.45, 0, 1); wv = wv * wv * (3 - 2 * wv); o = o * (1 - wv) + CREAM * wv * o.max(-1, keepdims=True)
    k = ss(WH1 - 0.1, WH1 + 0.05, t); o = o * (1 - k) + CREAM * k
    sl = slam_at(t)
    if sl is not None: o = o * (1 - sl[..., 3:]) + sl[..., :3] * sl[..., 3:]
    o = np.clip(o * 255 + np.random.default_rng(n).uniform(-0.5, 0.5, o.shape), 0, 255).astype(np.uint8)
    Image.fromarray(o).save(op)
    if n % 12 == 0: print('frame', n, round(t, 2), flush=True)
print('done', NA, NB, flush=True)
