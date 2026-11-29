"""docs/plan_v7.md の絵コンテ（§2・§3・§5・§6・§7）のコマを 960×540 で組む → out/conte/v6/sb/*.png と panels.json。
2 版目：docs/conte_v6_fix.md（3 体チェックのまとめ）の §0・§1・§3 を反映。
  uv run --with pillow python3 tools/sb_v7_panels.py
材料：
  サビのりりせ：tools/sabi_keypose.py（KP_PLAN=v2 KP_CAMIN=1 KP_SARA=v3 KP_V7=1、顔 G）の stills → out/work/sabi_conte/sb8*（透過 PNG と proj.json）
  間奏：scenes/il_hourglass.py（tools/il_hourglass.sh v7 の設定）の stills → SB_IL
  作者 OK のカット・A1/題字/A2 の今の画：out/conte/sabi_face/v3_fuwa2_full-slam_shatter_x2.mp4、out/tests/pa_full_v5.mp4、out/tests/m2/stg2_3_nod_clasp.mp4
背景の句・彩りの箔・歌詞の置き場・色抜け・カメラの矢印は PIL の「目安」。本番は sabi_face_anim.py で描く。"""
import json, math, os, random, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
OUT = 'out/conte/v6/sb'; os.makedirs(OUT, exist_ok=True)
SP = os.environ.get('SB_SP', os.path.join(os.environ['LM_TMP'], 'sb'))
TMP = SP + '/fr'; os.makedirs(TMP, exist_ok=True)
SB_IL = os.environ.get('SB_IL', SP + '/il7g')
KPD = os.environ.get('SB_KPD', 'out/work/sabi_conte/sb10b,out/work/sabi_conte/sb10a,out/work/sabi_conte/sb9b,out/work/sabi_conte/sb9a,out/work/sabi_conte/sb8g,out/work/sabi_conte/sb8f2,out/work/sabi_conte/sb8f,out/work/sabi_conte/sb8e,out/work/sabi_conte/sb8d').split(',')     # 先にあるほうを使う
W, H = 960, 540
SERIF = os.environ['LM_FONT_DIR_WSL'] + '/NotoSerifJP-VF.ttf'
MIN = os.environ['LM_FONT_DIR_WSL'] + '/BIZ-UDMinchoM.ttc'
SANS = os.environ['LM_FONT_LABEL']
_FC = {}
def F(p, s):
    k = (p, int(s))
    if k not in _FC: _FC[k] = ImageFont.truetype(p, int(s))
    return _FC[k]
AMBER, VERM, PGOLD, GREY = (255, 186, 96), (240, 116, 72), (255, 228, 160), (150, 156, 172)
TINT = (0.66, 0.70, 0.84)
OKC = re.compile(r'^[ぁ-ヿ一-鿿々ー]+$')
PHR = [x.strip() for x in open('assets/past_lyric_phrases.txt', encoding='utf-8') if x.strip() and not x.startswith('#')]
PHR = [p for p in PHR if OKC.match(p)]                     # 記号・英字・字化けの元になる字を含む句は外す（§3 題字の字化け）
POOL = sorted(set(''.join(PHR)))                           # 彩りの字は前の曲の歌詞の字だけ（§1）
LINES = json.load(open('build/lines.json', encoding='utf-8'))
FIX = {}                                                   # 直しの項目と OK/NG（cut_id → [{item, status, note}]）
def fx(cid, item, status, note=''): FIX.setdefault(cid, []).append(dict(item=item, status=status, note=note))

# ---------------------------------------------------------------- 材料
def grab(src, t, name, off=0.0):
    p = f'{TMP}/{name}.png'
    if not os.path.exists(p):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % (t - off), '-i', src, '-frames:v', '1', p], check=True)
    return Image.open(p).convert('RGB').resize((W, H), Image.BICUBIC).convert('RGBA')
SABI = 'out/conte/sabi_face/v3_fuwa2_full-slam_shatter_x2.mp4'; PA = 'out/tests/pa_full_v5.mp4'; CLASP = 'out/tests/m2/stg2_3_nod_clasp.mp4'
def kp(t, cam='conte'):
    for d in KPD:
        p = f'{d}/{cam}_{t:07.2f}.png'
        if os.path.exists(p): return Image.open(p).convert('RGBA').resize((W, H), Image.BICUBIC)
    raise FileNotFoundError((cam, t))
PROJ = {}
for d in reversed(KPD):
    if os.path.exists(d + '/proj.json'): PROJ.update(json.load(open(d + '/proj.json')))
def pj(t, cam='conte'): return PROJ['%s_%07.2f' % (cam, t)]
def P2(r, k): return (r[k]['uv'][0] * W, r[k]['uv'][1] * H)
def face_poly(t):
    """顔の領域（px の多角形）：目・眉・鼻先・口・あご・頬の点（頭の向きから出した点、sabi_conte の proj）を凸包にして少し広げる"""
    r = pj(t); pts = [P2(r, k) for k in ('eyeL', 'eyeR', 'brow', 'nose', 'mouth', 'chin', 'cheekL', 'cheekR') if k in r]
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    pts = sorted(pts, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    return [(cx + (x - cx) * 1.7, cy + (y - cy) * 1.7) for x, y in pts], (cx, cy)
def face_mask(t, grow=0):
    poly, _ = face_poly(t); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    return m.filter(ImageFilter.MaxFilter(grow * 2 + 1)) if grow else m

def mixc(a, b, k): return tuple(int(y + (x - y) * k) for x, y in zip(a, b))
def col_at(t):   # 彩りの残り（1＝琥珀、0＝灰）：127.05 から抜け始め 128.9 で灰
    return 1.0 if t < 127.05 else max(0.0, 1 - (t - 127.05) / (128.9 - 127.05))

# ---------------------------------------------------------------- 字（句の花びら・彩りの箔）
def glyph_tile(ch, s, fill, font=MIN):
    s = max(6, int(s)); g = Image.new('RGBA', (s * 2, s * 2), (0, 0, 0, 0)); ImageDraw.Draw(g).text((s // 2, s // 2), ch, font=F(font, s), fill=fill); return g
def paste_c(img, g, x, y): img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
def phrase_layout(x, y, s, phrase, rng, spread=1.0, ang=0.0):
    """句を「読む順にゆるく寄った花びら」で並べる：字ごとに位置・傾き・大きさが違い、行はたわむ（剛体にしない）"""
    bend = rng.gauss(0, 0.05); out = []; u = -(len(phrase) - 1) / 2 * s * 1.15
    for k, ch in enumerate(phrase):
        px = x + u * math.cos(ang) + rng.gauss(0, s * 0.18 * spread); py = y + u * math.sin(ang) + bend * u * u / s + rng.gauss(0, s * 0.22 * spread)
        out.append((ch, px, py, s * rng.uniform(0.88, 1.12), rng.gauss(0, 16 * spread)))
        u += s * (1.0 + 0.35 * spread * rng.random())
    return out
def draw_phrase(img, lay, fill, alpha):
    for ch, px, py, ss, rot in lay:
        paste_c(img, glyph_tile(ch, ss, fill + (alpha,)).rotate(rot, resample=Image.BICUBIC), px, py)

def foil(img, ch, x, y, s, life, col, rot0=0.0, far=False):
    """彩り＝字の形の薄い箔（§1）：不透明度 0.6→0、昇るにつれ 1.15 倍に広がり ±15° めくれる（めくれは横の縮みと斜めのずれで）。
    遠い層も字の形のままぼかす（丸いぼけにしない）"""
    life = min(max(life, 0.0), 1.0); a = int(255 * 0.6 * (1 - life ** 1.8))      # 0.6 → 0（終わりで速く消える）
    if a <= 3: return
    k = 1 + 0.15 * life; ss = int(s * k); g = glyph_tile(ch, ss, col + (a,))
    curl = 15 * life * (1 if rot0 >= 0 else -1)
    g = g.transform(g.size, Image.AFFINE, (1 / max(0.55, math.cos(math.radians(curl * 2.2))), math.tan(math.radians(curl)) * 0.6, 0, 0, 1, 0), resample=Image.BICUBIC)
    g = g.rotate(rot0 + curl, resample=Image.BICUBIC, expand=True)
    if far: g = g.filter(ImageFilter.GaussianBlur(max(1.0, s * 0.08)))
    # 箔の薄い照り（字の形のまま）
    gl = g.filter(ImageFilter.GaussianBlur(max(1.5, s * 0.12))); gl.putalpha(gl.split()[3].point(lambda v: int(v * 0.5)))
    paste_c(img, gl, x, y); paste_c(img, g, x, y)

def bg_grad():
    img = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / (H - 1); d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip((10, 14, 34), (22, 30, 62))) + (255,))
    return img

def bg_phrases(t, seed=7, n=(14, 8, 3)):
    """背景で漂う前の曲の句（小さく暗い、3 層）。返り値：[(層, 句の並び, 明るさ, ぼけ)]"""
    rng = random.Random(seed); res = []
    for li, (cnt, sz, al, bl, spd) in enumerate(((n[0], (9, 13), 70, 1.6, 18), (n[1], (14, 19), 95, 0.8, 30), (n[2], (22, 28), 120, 0.0, 46))):
        for i in range(cnt):
            ph = rng.choice([p for p in PHR if 4 <= len(p) <= 8]); s = rng.randint(*sz); x = rng.uniform(60, W - 60)
            y = (rng.uniform(0, H + 200) + spd * (t - 98.8)) % (H + 200) - 100
            res.append((li, phrase_layout(x, y, s, ph, random.Random(rng.random()), spread=0.8, ang=rng.gauss(0, 0.25)), al, bl, rng.random()))
    return res

def background(t, seed=7, peel=None, col=1.0, avoid=None):
    """紺の階調＋前の曲の句。peel：句ごとの剥がれ（(句の番号) → 剥がれた時刻 or None）。剥がれる前の字は少し暖色、剥がれたら 3 割暗い灰（§1）"""
    img = bg_grad(); recs = bg_phrases(t, seed)
    for li in range(3):
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); bl = None
        for i, (l, ph, al, b, rr) in enumerate(recs):
            if l != li: continue
            bl = b; fill = (200, 208, 235); a = al
            if peel:
                tp = peel(i, rr, l)
                if tp is not None:
                    if t < tp: fill = mixc((236, 200, 160), fill, 0.25 * col + 0.0)          # 剥がれる前：少し暖色
                    else: fill = tuple(int(v * 0.7) for v in (200, 208, 235)); a = int(al * 0.85)   # 剥がれた後：3 割暗い灰
            if avoid is not None and any(avoid.getpixel((min(W - 1, max(0, int(x))), min(H - 1, max(0, int(y))))) > 0 for _, x, y, _, _ in ph): continue   # 2 回目の直し 11：人物の輪郭のそばに句を置かない
            draw_phrase(lay, ph, fill, a)
        if bl: lay = lay.filter(ImageFilter.GaussianBlur(bl))
        img.alpha_composite(lay)
    return img, recs

def char(t, cam='conte', warm=0.0, sweep=None):
    ch = kp(t, cam); r, g, b, a = ch.split()
    ch = Image.merge('RGBA', (r.point(lambda v: v * TINT[0]), g.point(lambda v: v * TINT[1]), b.point(lambda v: v * TINT[2]), a))
    if warm > 0 or sweep is not None:      # 頬と髪の縁の暖色の照り返し（全体に少し。L1 の調和は崩さない）
        # 2 回目の直し 10：照り返しは彩りの来る側（画の右）の頬と髪の縁だけ、強さは前の半分以下。体の輪郭・顔全体は塗らない
        poly, (cx, cy) = face_poly(t); fw = max(p[0] for p in poly) - min(p[0] for p in poly)
        sideg = Image.linear_gradient('L').rotate(90).resize((W, H)).transform((W, H), Image.AFFINE, (1, 0, -(cx - W / 2) * 1.0, 0, 1, 0))   # 顔の中心より右ほど 255
        sideg = sideg.point(lambda v: max(0, (v - 128) * 2))
        near = Image.new('L', (W, H), 0); ImageDraw.Draw(near).ellipse([cx - fw * 1.3, cy - fw * 1.6, cx + fw * 1.5, cy + fw * 1.1], fill=255); near = near.filter(ImageFilter.GaussianBlur(20))
        fm = ImageChops.multiply(face_mask(t, 10).filter(ImageFilter.GaussianBlur(22)), sideg).point(lambda v: int(v * 0.26 * warm))
        edge = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(9))).filter(ImageFilter.GaussianBlur(2))
        edge = ImageChops.multiply(ImageChops.multiply(edge, near), sideg).point(lambda v: int(v * 0.45 * warm))
        m = ImageChops.lighter(fm, edge)
        if sweep is not None:              # 頬を横切る暖色の帯（顔を上げるきっかけ）：sweep＝0〜1 の位置
            poly, (cx, cy) = face_poly(t); bx = cx - 160 + 320 * sweep
            sw = Image.new('L', (W, H), 0); ImageDraw.Draw(sw).polygon([(bx - 30, cy - 10), (bx + 0, cy - 10), (bx + 50, cy + 110), (bx + 20, cy + 110)], fill=135)   # 頬（目の下）を斜めに横切る細い帯
            m = ImageChops.lighter(m, ImageChops.multiply(sw.filter(ImageFilter.GaussianBlur(22)), a))
        m = ImageChops.multiply(m, a)
        wl = Image.new('RGBA', (W, H), (255, 186, 110, 0)); wl.putalpha(m)
        ch = Image.alpha_composite(ch, wl)
    return ch, a

def body_block(alpha, grow=28): return alpha.point(lambda v: 255 if v > 20 else 0).filter(ImageFilter.MaxFilter(grow * 2 + 1))
def blocked(x, y, masks):
    xi, yi = int(x), int(y)
    if not (0 <= xi < W and 0 <= yi < H): return False
    return any(m.getpixel((xi, yi)) > 0 for m in masks)

def slam(t, cut_face=None):
    out = None
    for kind in ('ghost', 'text'):
        p = f'out/work/sabi_words/full-slam_shatter_x2/{kind}/f_{round(t * 24) - round(43.82 * 24) + 1:04d}.png'
        if os.path.exists(p):
            im = Image.open(p).convert('RGBA').resize((W, H))
            out = im if out is None else Image.alpha_composite(out, im)
    if out is not None and cut_face is not None:   # 叩きつけの層に焼き込まれた次の行（「らららららら」）が顔に重なる所は抜く（歌詞は別の置き場に描く）
        a = out.split()[3]; out.putalpha(ImageChops.subtract(a, cut_face))
    return out

def lyric_box(t, xy, size=38):
    """歌詞の行（今歌っている句）と、置いたときの枠（px）"""
    ln = [l for l in LINES if l['start'] - 0.5 <= t <= l['end'] + 0.6]
    if not ln: return None, None
    l = ln[-1]; parts, cur, last = [], [], l['start']
    for u in l['units']:
        if u['text'] == '/': parts.append(cur); cur = []
        else:
            u = dict(u, start=u['start'] if u['start'] is not None else last); last = u['start']; cur.append(u)
    parts.append(cur)
    part = [p for p in parts if p and p[0]['start'] - 0.4 <= t] or parts[:1]; part = part[-1]
    fn = F(SERIF, size); wd = sum(fn.getlength(u['text']) + 2 for u in part)
    return part, (xy[0], xy[1], xy[0] + wd, xy[1] + size * 1.25)
def lyric(img, t, xy, size=38, col=1.0, note=True):
    part, box = lyric_box(t, xy, size)
    if not part: return None
    d = ImageDraw.Draw(img); x, y = xy; fn = F(SERIF, size)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh); xx = x
    for u in part: sd.text((xx + 2, y + 3), u['text'], font=fn, fill=(3, 4, 12, 150)); xx += fn.getlength(u['text']) + 2
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5))); xx = x
    for u in part:
        on = u['start'] <= t
        c = mixc((255, 226, 182), (236, 238, 248), col) if on else (200, 205, 225)
        d.text((xx, y), u['text'], font=fn, fill=c + ((255 if on else 110),)); xx += fn.getlength(u['text']) + 2
    if note:
        d.rectangle([x - 8, y - 6, xx + 6, y + size + 12], outline=(120, 230, 160, 200), width=1)
        d.text((x - 6, y + size + 14), '歌詞の置き場（目安）', font=F(SANS, 12), fill=(120, 230, 160, 230))
    return box

# ---------------------------------------------------------------- 注記
def label(img, cut, t, extra=''):
    d = ImageDraw.Draw(img); s = f'{cut}  {t:.2f}s' + (f'  {extra}' if extra else '')
    d.rectangle([0, 0, 12 + int(F(SANS, 15).getlength(s)), 24], fill=(0, 0, 0, 150)); d.text((6, 3), s, font=F(SANS, 15), fill=(255, 255, 255, 255))
def note(img, txt, xy=(8, -1), col=(255, 236, 160)):
    d = ImageDraw.Draw(img); fn = F(SANS, 15); lines = txt.split('\n'); x, y = xy
    if y < 0: y = H + y - 20 * len(lines)
    wmax = max(fn.getlength(s) for s in lines)
    d.rectangle([x - 4, y - 3, x + wmax + 6, y + 20 * len(lines) + 2], fill=(0, 0, 0, 160))
    for i, s in enumerate(lines): d.text((x, y + 20 * i), s, font=fn, fill=col + (255,))
def arrow(img, a, b, col=(120, 230, 255), w=4, txt=None):
    d = ImageDraw.Draw(img); d.line([a, b], fill=col + (255,), width=w)
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); L = 16
    d.polygon([b, (b[0] - L * math.cos(ang - 0.45), b[1] - L * math.sin(ang - 0.45)), (b[0] - L * math.cos(ang + 0.45), b[1] - L * math.sin(ang + 0.45))], fill=col + (255,))
    if txt: d.text(((a[0] + b[0]) / 2 + 8, (a[1] + b[1]) / 2 - 22), txt, font=F(SANS, 18), fill=col + (255,), stroke_width=2, stroke_fill=(0, 0, 0))
def frame_box(img, box, txt, col=(120, 230, 255)):
    d = ImageDraw.Draw(img); d.rectangle(box, outline=col + (255,), width=3)
    d.text((box[0] + 6, box[1] + 4), txt, font=F(SANS, 16), fill=col + (255,), stroke_width=2, stroke_fill=(0, 0, 0))
def outline_face(img, t, txt='顔（字・彩り・歌詞を置かない）', col=(255, 120, 140)):
    poly, (cx, cy) = face_poly(t); d = ImageDraw.Draw(img); d.line(poly + [poly[0]], fill=col + (200,), width=2)
    d.text((min(p[0] for p in poly), max(p[1] for p in poly) + 2), txt, font=F(SANS, 13), fill=col + (255,), stroke_width=2, stroke_fill=(0, 0, 0))
def save(img, name):
    img.convert('RGB').save(f'{OUT}/{name}.png'); return f'{OUT}/{name}.png'
def side(a, b, gap=8, la='', lb=''):
    S = Image.new('RGBA', (W, H), (0, 0, 0, 255)); w2 = (W - gap) // 2; h2 = int(w2 * 9 / 16); y0 = (H - h2) // 2
    S.paste(a.resize((w2, h2)), (0, y0)); S.paste(b.resize((w2, h2)), (w2 + gap, y0))
    d = ImageDraw.Draw(S); d.text((6, y0 - 26), la, font=F(SANS, 18), fill=(255, 255, 255)); d.text((w2 + gap + 6, y0 - 26), lb, font=F(SANS, 18), fill=(255, 220, 140))
    return S
PANELS = []
def panel(**k): PANELS.append(k)

# ---------------------------------------------------------------- さらさらの 1 字（bm00 の「言」と同じ光の輪）
GLYPH_CH = '言'
def glyph(img, t, col=1.0):
    r = pj(t).get('glyph')
    if not r: return None
    u, v, z = r['uv']; x, y = u * W, v * H
    if not (-80 < x < W + 80 and -80 < y < H + 80): return (x, y)
    s = int(0.030 / max(z, 0.2) * (50 / 36) * W)
    R = int(s * 3.2); halo = Image.new('RGBA', (R * 2, R * 2), (0, 0, 0, 0)); hd = ImageDraw.Draw(halo)
    for i in range(R, 0, -2):          # 光の輪：暖かい白の放射状の明かり（bm00 の「言」と同じ作り）
        k = 1 - i / R; hd.ellipse([R - i, R - i, R + i, R + i], fill=mixc((255, 236, 200), GREY, col) + (int(70 * k ** 1.6),))
    paste_c(img, halo.filter(ImageFilter.GaussianBlur(R * 0.08)), x, y)
    g = glyph_tile(GLYPH_CH, s, mixc((255, 240, 205), (205, 210, 225), col) + (255,), font=SERIF)
    gl = g.filter(ImageFilter.GaussianBlur(s * 0.18)); paste_c(img, gl, x, y); paste_c(img, gl, x, y); paste_c(img, g.rotate(8, resample=Image.BICUBIC), x, y)
    return (x, y, s)

# ================================================================ §2・§3：降る言葉の前／後（後はモック）
def scatter_mask(im, keep):
    """今の画の細い字（降る字）の画素：元の画と MinFilter の差が大きい所（keep の矩形＝歌詞・題字・人物・山は除く）"""
    er = im.filter(ImageFilter.MinFilter(7))
    d = ImageChops.subtract(im.convert('L'), er.convert('L')).point(lambda v: 255 if v > 38 else 0)
    k = Image.new('L', (W, H), 255); kd = ImageDraw.Draw(k)
    for b in keep: kd.rectangle(b, fill=0)
    return ImageChops.multiply(d, k)
def count_blobs(m, merge=5):
    """字の数の目安：画素を merge で太らせて 4 近傍でつながった塊を数える（1 字 ≒ 1 塊）"""
    m = m.filter(ImageFilter.MaxFilter(merge)).resize((W // 2, H // 2)); px = m.load(); w, h = m.size; seen = bytearray(w * h); n = 0
    for y in range(h):
        for x in range(w):
            if px[x, y] > 0 and not seen[y * w + x]:
                n += 1; st = [(x, y)]; seen[y * w + x] = 1
                while st:
                    a, b = st.pop()
                    for c, e in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= c < w and 0 <= e < h and not seen[e * w + c] and px[c, e] > 0: seen[e * w + c] = 1; st.append((c, e))
    return n
def measure_rows(im, box, thr=170, minc=4):
    """box の中の明るい字の行の高さ（px）：明るい画素が minc 個以上ある行の連なりのうち一番長いもの"""
    g = im.convert('L').crop(box); w, h = g.size; px = g.load(); rows = [sum(1 for x in range(w) if px[x, y] > thr) >= minc for y in range(h)]
    best = cur = 0
    for r in rows: cur = cur + 1 if r else 0; best = max(best, cur)
    return best
def keep_mask(im, text_boxes=(), big_thr=None):
    """残す所（2 回目の直し 15：四角い切れ目を出さない）：text_boxes の中の明るい字の画素（歌詞・題字・クレジット）を少し太らせたもの
    ＋ big_thr があれば明るく大きい塊（人物）を開閉処理で取り出したもの。縁はぼかす"""
    g = im.convert('L'); m = Image.new('L', (W, H), 0)
    for b in text_boxes:
        thr_ = b[4] if len(b) > 4 else 140; b = b[:4]
        t_ = g.crop(b).point(lambda v, thr_=thr_: 255 if v > thr_ else 0).filter(ImageFilter.MaxFilter(11)); m.paste(ImageChops.lighter(m.crop(b), t_), b[:2])
    if big_thr:
        bb = g.point(lambda v: 255 if v > big_thr else 0).filter(ImageFilter.MinFilter(13)).filter(ImageFilter.MaxFilter(21))
        m = ImageChops.lighter(m, bb)
    return m.filter(ImageFilter.GaussianBlur(3))
def erase(im, keep):
    er = im.filter(ImageFilter.MinFilter(15)).filter(ImageFilter.GaussianBlur(14))      # 字を消した背景の目安（紺の階調）
    if isinstance(keep, Image.Image): return Image.composite(im, er, keep)
    m = Image.new('L', (W, H), 255); d = ImageDraw.Draw(m)
    for b in keep: d.rectangle(b, fill=0)
    return Image.composite(er, im, m.filter(ImageFilter.GaussianBlur(6)))
def mock_fall(im, rng, nchars, region, small, big, val, avoid, funnel=None, rain=False, nbig=1):
    """消した 1 字と同じ字数を、前の曲の句の花びらで置く。句は水平にしない・字ごとに傾きと位置をばらす。
    読める大きさの句は nbig（＝同時に読めるのは 1 つまで）、残りは遠目の砂の大きさで暗め。funnel：頂へ向かう絞り。rain：下向きに降る並び"""
    x0, y0, x1, y1 = region; used = set(); placed = 0; tries = 0; out = []
    def bad(x, y, s, L):
        for b in avoid:
            if b[0] - s * L * 0.6 < x < b[2] + s * L * 0.6 and b[1] - s * 1.6 < y < b[3] + s * 1.6: return True
        return False
    nb = 0
    while placed < nchars and tries < 4000:
        tries += 1; isbig = nb < nbig
        ph = rng.choice([p for p in PHR if 4 <= len(p) <= (8 if isbig else 7) and p not in used])
        s = big if isbig else rng.uniform(small * 0.85, small * 1.15)
        if funnel:
            v = rng.random() ** 0.8; y = y0 + (y1 - y0) * v; half = funnel[0] + (funnel[1] - funnel[0]) * (1 - v)
            x = (x0 + x1) / 2 + rng.gauss(0, half / 2.2)
        else:
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if isbig and not (s * len(ph) * 0.7 < x < W - s * len(ph) * 0.7 and 70 < y < H - 70): continue     # 読める句は画の中に収める
        if bad(x, y, s, len(ph)): continue
        used.add(ph); nb += isbig
        if rain: ang = rng.choice((-1, 1)) * rng.uniform(1.05, 1.4)
        elif funnel: ang = rng.choice((-1, 1)) * rng.uniform(0.12, 0.3)          # 頂へ落ちる流れ：句は寝かせ気味のまま中心へ寄る（外へ開く弧にしない）
        else: ang = rng.choice((-1, 1)) * rng.uniform(0.25, 0.75)
        lay = phrase_layout(x, y, s, ph, rng, spread=1.6 if not isbig else 1.1, ang=ang)
        if funnel: lay = [(c_, (x0 + x1) / 2 + (px - (x0 + x1) / 2) * 0.9, py, ss, r_) for c_, px, py, ss, r_ in lay]   # 字も中心へ少し寄せる
        a = 235 if isbig else rng.randint(200, 245)
        draw_phrase(im, lay, (val, val + 4, min(255, val + 22)), a); placed += len(ph); out.append((ph, s, isbig))
    return out

def build_a():
    """11-15 作者：「読めることよりは砂の動きが優先」「砂時計の砂に見立てているのだからそのモチーフに見え得ない形に直していいはずがない」
    → 降る字の大きさ・量・動き・砂時計の絞りは作者 OK の版のまま。変えるのは、近くに落ちる粒が前の曲の歌詞のかけら（2〜4 字、読む順）になることだけ。
    前／後とも Blender の実物（同じ場面を frags の有無だけ替えて描いた静止画。歌詞の層は重ねていない）"""
    SD = SP + '/sand'
    def pair(cid, old, new, t, title):
        a = Image.open(f'{SD}/{old}/s_{t:05.1f}.png').convert('RGBA').resize((W, H)); b = Image.open(f'{SD}/{new}/s_{t:05.1f}.png').convert('RGBA').resize((W, H))
        label(a, cid, t, '今（作者 OK の版、実物）'); label(b, cid, t, '後（実物）：粒が前の曲の歌詞のかけら')
        ia = save(a, f'{cid}_{t:g}_before'); ib = save(b, f'{cid}_{t:g}_after')
        c = side(a, b, la='今', lb='後（大きさ・量・動き・絞りは同じ）'); note(c, title); return [save(c, f'{cid}_{t:g}_compare'), ia, ib]
    ims = pair('sbA1', 'a1_old', 'a1_new', 20.0, '近くで見ると前の曲の歌詞のかけら（2〜4 字、読む順）。遠目には今と同じ砂の流れ') + pair('sbA1', 'a1_old', 'a1_new', 24.0, '頂へ絞れて落ちる流れはそのまま')
    fx('sbA1', '11-15 作者：砂の動きが優先。大きさ・量・動き・絞りは今のまま、近くの粒が前の曲の歌詞のかけら', 'OK', 'a1v3_c.py の frags（新設）。かけらは 2〜4 字・平均 3.0 字、量は字数でそろえる（LAM 3.2→2.84）')
    fx('sbA1', '2回目 15：モックをやめて Blender の実物で前後を並べる', 'OK', '同じ場面を frags の有無だけ替えて描いた（歌詞の層なし）')
    fx('sbA1', '旧：大きい句を歌詞の 8 割に', '取り下げ', '作者 11-15 の指示で取り下げ（読める大きな句は作らない）')
    panel(cut_id='sbA1', t0=16.0, t1=29.4, bar='A1 の 9〜16 小節目', lyric='ときを きざむ 砂のよう／ららららら ららららら',
          purpose='降る砂粒が、近くで見ると作者の前の曲の歌詞のかけらだと分かる（砂の動きが優先、作者 11-15）',
          acting='なし', camera='今のまま（作者 OK）', effects='粒の大きさ・量・動き・頂への絞りは今のまま。粒の素材だけ前の曲の歌詞のかけら（2〜4 字、読む順にゆるく並ぶ）',
          join_to_next='変更なし（白飛びの奔流は 1 字ずつのまま）', images=ims, notes='Blender の静止画（960、歌詞の層なし）', decided_here=['かけらは 2〜4 字、量は字数でそろえる'], fixes=FIX.get('sbA1', []))
    ims = pair('sbOP', 'ti_old', 'ti_new', 37.0, '題字の裏：量・動きはそのまま、粒が前の曲の歌詞のかけら')
    fx('sbOP', '11-15 作者：砂の動きが優先／題字の裏も同じ作り', 'OK', 'a1v3_title3.py の frags（新設）。列の間隔を字数の比で延ばして量をそろえる')
    fx('sbOP', '2回目 15：モックをやめて実物で並べる', 'OK')
    panel(cut_id='sbOP', t0=30.07, t1=43.82, bar='題字（オープニング）', lyric='（題字）言の葉 歌声は刹那を寿ぐ', purpose='題字の裏で降る粒を前の曲の歌詞のかけらに（量・動きは今のまま）',
          acting='すくう手版のまま（作者 OK）', camera='今のまま', effects='粒の素材だけ替える', join_to_next='変更なし', images=ims, notes='Blender の静止画（題字の層だけの場面、人物・クレジットは重ねていない）', decided_here=[], fixes=FIX.get('sbOP', []))
    ims = pair('sbA2', 'a2_old', 'a2_new', 48.0, '雨の粒が前の曲の歌詞のかけら（字ごとに少し時間・位置をずらして読む順に）') + pair('sbA2', 'a2_old', 'a2_new', 62.0, '量・速さは今のまま')
    fx('sbA2', '11-15 作者：砂の動きが優先／雨も同じ作り', 'OK', 'rest_a2.py の frags（新設）。かけら 1 つで粒の数ぶん時間を進めて量をそろえる')
    panel(cut_id='sbA2', t0=43.82, t1=71.5, bar='Aメロ2', lyric='こぼれ おちた ららららら／剥がれた 彩どりは／ときを こえる らららららら／静かに…',
          purpose='背景の雨の粒を前の曲の歌詞のかけらに（量・動きは今のまま）', acting='なし', camera='今のまま（作者 OK）', effects='rest_a2.py の雨の粒だけ。花吹雪・ららららららら触らない',
          join_to_next='変更なし（71.0 Bメロへ）', images=ims, notes='Blender の静止画（歌詞の層なし）。読みが合っているかは作者に確認（fix_list A2-2）', decided_here=[], fixes=FIX.get('sbA2', []))

# ================================================================ §5 サビ
def frame_sabi(t, cut, ly=None, warm=0.0, sweep=None, petals=None, col=None, extra='', glyph_on=False, face_line=False):
    """1 コマ：背景（紺＋前の曲の句、剥がれ）→ 体の後ろの彩り → りりせ → 1 字 → 歌詞。返り値 (画, 情報)"""
    col = col_at(t) if col is None else col
    peel = petals['peel'] if petals else None
    ch, alpha = char(t, warm=warm, sweep=sweep)
    img, recs = background(t, peel=peel, col=col, avoid=body_block(alpha, 40))
    box = lyric_box(t, ly)[1] if ly else None
    masks = [body_block(alpha, 26), face_mask(t, 30)]
    if box:
        bm = Image.new('L', (W, H), 0); ImageDraw.Draw(bm).rectangle([box[0] - 40, box[1] - 30, box[2] + 40, box[3] + 30], fill=255); masks.append(bm)
    info = dict(n_foil=0)
    if petals: info['n_foil'] = petals['draw'](img, t, recs, col, masks)
    img.alpha_composite(ch)
    gp = glyph(img, t, col) if glyph_on else None
    if ly: lyric(img, t, ly, col=col)
    if face_line: outline_face(img, t)
    label(img, cut, t, extra)
    info.update(glyph=gp, box=box); return img, info

def glyph_box_gap(gp, box):
    if not gp or not box or len(gp) < 3: return None
    x, y, s = gp; dx = max(box[0] - x, 0, x - box[2]); dy = max(box[1] - y, 0, y - box[3]); return math.hypot(dx, dy) - s / 2

def build_s1_s4():
    imgs = {}
    for cid, a, b, ta, tb, lp, pur in (('sbS1', 99.7, 103.2, 100.6, 103.1, (40, 400), '歌えよ！斜め前の寄り（作者 OK）'),
                                         ('sbS2', 103.2, 106.76, 103.3, 106.6, (40, 420), '歌えよ！横顔（作者 OK）'),
                                         ('sbS3', 106.76, 110.3, 106.85, 110.2, (560, 420), '語れよ！左右逆の斜め前（作者 OK）'),
                                         ('sbS4', 110.3, 113.82, 110.4, 113.7, (590, 60), '語れよ！左右逆の横顔（作者 OK）')):
        ims = []
        for t, nm in ((ta, 'head'), (tb, 'tail')):
            g = grab(SABI, t, 'sabi_%.2f' % t, off=98.8); label(g, cid, t, '今の画（作者OK）')
            if t > a + 1.0:
                d = ImageDraw.Draw(g); d.rectangle([lp[0] - 8, lp[1] - 8, lp[0] + 360, lp[1] + 56], outline=(120, 230, 160), width=2)
                d.text((lp[0], lp[1] + 60), '歌詞はここへ（顔の反対側）。今は顔に重なる＝SB-5', font=F(SANS, 13), fill=(120, 230, 160), stroke_width=2, stroke_fill=(0, 0, 0))
            ims.append(save(g, f'{cid}_{nm}'))
        if cid in ('sbS1', 'sbS3'):
            tt = 101.5 if cid == 'sbS1' else 108.5
            for cam in ('front', 'side'):
                w = kp(tt, cam); bg = bg_grad(); bg.alpha_composite(w); label(bg, cid, tt, '手の確認：%s（本編に出ない）' % ('正面寄り' if cam == 'front' else '本人の右横'))
                note(bg, '右手：胸〜腰の高さで前へ・手のひら上（腹の前を横切らない）。左手：開いて胸\n語れよ！でも手は入れ替えない（構図・頭・胸だけ左右逆）')
                ims.append(save(bg, f'{cid}_hands_{cam}'))
        if cid == 'sbS4':
            fx('sbS4', 'sbS4_tail の歌詞の枠を顎の前・伸び始めの腕から外す（上へ）', 'OK', '右上（590,60）へ。113.82 からの腕（左下）と字の通り道（左）を避ける')
        if cid in ('sbS1', 'sbS3'):
            fx(cid, '右の前腕が腹の前を横切る → 胸〜腰の高さで前へ、横からのコマを足す', 'OK', 'IK の目標を本人の右前（aim -0.52,-0.88,-0.30、届く割合 0.74）に。正面寄りと右横の 2 枚')
        fx(cid, 'SB-8（髪の線）', 'NG', '未確認。コマ送りで確かめる（本番の連番で）')
        panel(cut_id=cid, t0=a, t1=b, bar='%.1f〜%.1f 小節' % ((a - 98.8) / 1.765 + 1, (b - 98.8) / 1.765 + 1),
              lyric={'sbS1': '歌えよ！／らららららら', 'sbS2': 'らららららら', 'sbS3': '語れよ！／ららららららら', 'sbS4': 'ららららららら'}[cid],
              purpose=pur + '。変えるのは手（画面の外がほとんど）と歌詞の置き場だけ', acting='顔 G・句単位の頭の動き（作者 OK）。右手は前・手のひら上、左手は胸',
              camera='今のまま（少し寄りながら回り込む）', effects='叩きつけの字（作者 OK）。叩きつけの後の歌詞は顔の反対側へ。顔の上では字の影を弱める',
              join_to_next={'sbS1': '103.2 斜め前→横顔。「らららららら」がカットをまたぐ：切りの 2 コマ前に行ごと薄れ、切りの頭から反対側へクッションで入り直す',
                            'sbS2': '106.76 語れよ！の叩きつけで左右逆の斜め前へ', 'sbS3': '110.3「ららららららら」がカットをまたぐ：sbS1 と同じ入り直し',
                            'sbS4': '113.82 さらさらの寄りへ：横顔から、画の左上の空きに現れた 1 字に気づいて本人の右前へ向き直る'}[cid],
              images=ims, notes='今の画は v3_fuwa2（腕を下ろした版）。手の変更は寄りの画にはほぼ出ない', fixes=FIX.get(cid, []),
              decided_here=(['カットをまたぐ行：切りの 2 コマ前から行ごと薄れ（3 コマ）、切りの頭から新しい側へ LY_CUSHION の着地（6 コマ）で入り直す'] if cid in ('sbS1', 'sbS3') else []))

SLIP = [0.0]
def build_s5_s6():
    LY5, LY6 = (40, 330), (40, 50)
    ims = []; gaps = []
    for t, tag, tx in ((113.84, 'head', '113.82：1 字「言」が画の左上の空き（横 0.3・縦 0.15）に全身で現れる'),
                       (114.2, '114.2', '114.2：目が字に向く'), (114.6, '114.6', '手のひらを上にして受けようとする（手先は鎖骨の高さ、左下の隅にぼけて）'),
                       (115.0, '115.0', None), (115.7, '115.7', '字は手のひらに入らず、先へ落ちる'), (116.4, '116.4', '上腕から返して追う（ひじが外へ、手のひらが下へ）'),
                       (117.30, 'tail', '字は画の左外へ。視線と手が追う → 切り')):
        im, info = frame_sabi(t, 'sbS5', ly=LY5, glyph_on=True, face_line=(tag == 'head'))
        g = glyph_box_gap(info['glyph'], info['box']);
        if g is not None: gaps.append(g)
        if tx: note(im, tx)
        if tag == 'head': arrow(im, (560, 470), (440, 470), txt='T.U＋回り込み（ゆっくり）')
        ims.append(save(im, 'sbS5_' + tag))
    fx('sbS5', '顔の寄り・手先は鎖骨の高さで左下の隅にぼかして', 'OK', 'ピント F2.0 を顔に（Blender の DOF）')
    fx('sbS5', '肘を曲げ前腕を 20〜30° 上げる・肩の高さで水平に伸ばさない', 'OK', '届く割合 0.66〜0.79、ひじは下と外')
    fx('sbS5', '順：手のひら上で受けようとする → 字が先へ落ちる → 上腕から返して追う', 'OK', '114.6 受け → 115.7 字が先へ → 116.6 返し始め → 117.9 追う')
    fx('sbS5', '「言」は 113.82 に左の空き（0.3, 0.15）に全身、114.2 までに目を向ける', 'OK')
    fx('sbS5', '字は常に指先より先、袖に載せない、歌詞の枠と 1 字ぶん離す', 'OK' if gaps and min(gaps) > 0 else 'NG', '枠との最小の隙間 %.0fpx' % (min(gaps) if gaps else -1))
    fx('sbS5', '「言」は bm00 の「言」と同じ光の輪', 'OK', '暖かい白の放射状の明かり＋明朝の白い字')
    panel(cut_id='sbS5', t0=113.82, t1=117.35, bar='サビ 9 小節目〜10 小節目（2 小節）', lyric='さらさら さらさら',
          purpose='降ってきた琥珀の 1 字（彩りをまとった言葉）に気づき、受けようとして逃し、追いすがる。何に手を伸ばしているかを画で分からせる（SB-4）',
          acting='113.82 語れよ！の向きから、左上の空きに現れた字へ向き直る（114.2 までに目）→ 114.6 右手を手のひら上にして鎖骨の高さへ（ひじは下、前腕が上がる）→ 字は手のひらに入らず先へ落ちる（115.7）→ 116.6 上腕から返す（ひじが外へ、手のひらが下へ。作者 11-11「腕からねじるように」）→ 前へ追う。左手はみぞおちへ少し下がる',
          camera='顔の寄り、本人の左前（az −26→−23、dist 1.0→0.92）、顔にピント（F2.0）、手は左下の隅にぼけて入る。ゆっくり寄りながら回り込む',
          effects='琥珀をまとった 1 字「言」（bm00 と同じ光の輪）：3D の道筋（sabi_keypose の GLY）を Blender で画面位置にし 2D で描く',
          join_to_next='117.35「らららららららら」の行頭で、本人の右前（az +20）からの寄りへ切る。字と手は画の左下に続く',
          images=ims, notes='字の位置・顔の多角形は proj.json（Blender の投影、鼻先・口・あごは頭の向きから出した点）', fixes=FIX.get('sbS5', []),
          decided_here=['伸ばす先の 1 字は「言」（bm00 と同じ字・同じ光の輪。Claude 案）', '字の道筋：左上の空き → 下へ（手のひらの上 10cm を通って先へ）→ 前へ流れて指先の外を抜ける（GLY の 11 点）',
                        '歌詞の置き場：sbS5 は左の中段（40,330）、sbS6 は左上（40,50）'])
    ims = []; gaps = []
    for t, tag, tx in ((117.40, 'head', '手前左下に伸ばす手（ぼけ）、奥右上に顔（ピント）、間に字'), (118.3, '118.3', '手首を起こし指を開いて字へ'),
                       (118.82, 'reach', '118.82「零」：いちばん伸びる。目は手先'), (119.10, 'slip', '119.10：字が指先の外（20〜30px）を抜けて下へ'),
                       (119.18, 'grasp0', '119.18：指が 2 コマ遅れて閉じ始める（空を握る）'), (119.30, 'grasp', None),
                       (119.55, 'hold', '119.55：腕はまだ下げない。視線はすり抜けた所に 1 拍残る'), (120.10, 'down0', '120.10：ここから下ろし始める'),
                       (120.37, 'down', '120.37：手を下ろし、ややうつむく'), (120.86, 'tail', 'うつむいたまま 120.9 をまたぐ')):
        im, info = frame_sabi(t, 'sbS6', ly=LY6, glyph_on=True, face_line=(tag == 'head'))
        g = glyph_box_gap(info['glyph'], info['box'])
        if g is not None: gaps.append(g)
        if tag == 'slip':
            r = pj(t); tip = P2(r, 'tipR'); gp = info['glyph']
            if gp: ImageDraw.Draw(im).line([tip, gp[:2]], fill=(255, 120, 140, 220), width=2); SLIP[0] = math.dist(tip, gp[:2]); tx += '（指先との距離 %.0fpx）' % SLIP[0]
        if tx: note(im, tx, (390, 30))
        ims.append(save(im, 'sbS6_' + tag))
    fx('sbS6', '2回目 9：117.30 は肘を曲げた形で手先を画に入れる／sbS6_reach の手のぼけを半分に、指を開いて字へ', 'OK', 'cut5 の終わりの届く割合を下げ（0.64〜0.70）、カメラを手の側へ。cut6 の絞り F2.0→F4.0')
    fx('sbS6', 'az +20〜+30、距離 1.3、手前左下に手（ぼけ）・奥右上に顔（ピント）・間に字', 'OK', 'az 20→18、dist 1.2（距離はカメラの探索で 1.2 が最も合った）、F2.0')
    fx('sbS6', '手首を 10〜20° 起こし指を開いて字へ（垂れた手にしない）', 'OK', '手首の反り 10°、指は SPREAD')
    fx('sbS6', '119.55 で腕を下げ始めない（下ろし始めは 120.10）', 'OK')
    fx('sbS6', 'すり抜けは指先の 20〜30px 外、指は 2 コマ遅れて空を握る', 'OK' if 18 <= SLIP[0] <= 34 else 'NG', '119.10 で指先（中指の先）から %.0fpx。119.14 に握りのキー（指は 3 コマ遅れ）' % SLIP[0])
    fx('sbS6', '目が字を追う（118.82 は手先、119.10〜119.55 はすり抜けた所）', 'OK')
    fx('sbS6', '顔の判定を鼻先の点から作り直す', 'OK', '頭の向きから鼻先・口・あご・眉・頬の点を出し、凸包を 1.35 倍')
    fx('sbS6', 'S1-3 のカットの変わり目（計画 119.0 と絵コンテ 117.35）をそろえる', 'OK', '117.35（行頭）に決める。計画の 119.0 は旧 CUTS（v2）の値。行頭なので行がカットをまたがない')
    panel(cut_id='sbS6', t0=117.35, t1=120.88, bar='サビ 11〜12 小節目', lyric='らららららららら',
          purpose='届かない。字が指先の外をすり抜けて零れる → 空を握る → 1 拍おいてから手を下ろしうつむく（作者 11-13「やめて手をおろしてややうつむく」、11-15「いきなり諦め過ぎ」）',
          acting='117.9 手首を起こし指を開いて追う → 118.82 いちばん伸びる（目は手先）→ 119.10 字が指先の外を抜ける → 119.14〜 指が遅れて閉じる（空を握る）→ 119.55 腕はそのまま、視線はすり抜けた所に残る → 120.10 下ろし始め → 120.80 手は体の横、ややうつむく',
          camera='本人の右前の寄り（az 20→18、dist 1.2→1.16、el 0）。顔にピント（F2.0）、手前の手はぼける。FIX に近いゆっくりした寄り',
          effects='琥珀の 1 字：指先の外を抜けて画の下へ（色はまとったまま、彩どりがの舞いへ渡す）',
          join_to_next='120.88「彩どりが」の頭で、伏せた目元の大寄り（cut7、顔は同じ横位置）へ切る。うつむきは切りをまたいで保つ',
          images=ims, notes='すり抜け 119.10、握り 119.14（指は 3 コマ遅れ）', fixes=FIX.get('sbS6', []),
          decided_here=['すり抜けを 119.10 に置く', '視線を残す 1 拍＝0.45 秒（119.10→119.55）', 'カットの変わり目は 117.35（行頭）'])

def s7_petals(amount=1.0, cap=None):
    """彩どりが の彩り：120.9〜121.7 は画面の下の縁（体の後ろの層）から最初の数枚、121.76〜は背景の灰の句から順に剥がれる（1/3 の句）"""
    def peel(i, rr, li):
        lim = {0: 0.45, 1: 0.6, 2: 1.0}[li] * amount   # 剥がれるのは手前の句ほど多く。amount で量
        if rr > lim: return None
        return 121.76 + (rr / lim) * 4.6             # 121.76〜126.4 に順に剥がれる
    first = [(120.95 + 0.13 * k, 70 + 150 * k, random.Random(k)) for k in range(6)]
    def draw(img, t, recs, col, masks):
        n = 0; back = Image.new('RGBA', (W, H), (0, 0, 0, 0)); front = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for ts, x0, rng in first:
            if t < ts: continue
            life = (t - ts) / 3.4; y = H + 20 - 150 * (t - ts); x = x0 + 25 * math.sin((t - ts) * 1.7)
            ch = POOL[int(rng.random() * len(POOL))]; c = mixc(rng.choice((AMBER, AMBER, VERM, PGOLD)), GREY, col)
            if not blocked(x, y, masks): foil(front, ch, x, y, 42, life, c, rot0=rng.uniform(-20, 20)); n += 1
        for i, (li, lay, al, bl, rr) in enumerate(recs):
            tp = peel(i, rr, li)
            if tp is None or t < tp: continue
            rng = random.Random(i * 13 + 1)
            for k, (ch, px, py, ss, rot) in enumerate(lay):
                life = (t - tp - 0.08 * k) / 3.2
                if life < 0 or life > 1: continue
                el = (t - tp - 0.08 * k)
                x = px + rng.gauss(0, 12) * el + 10 * math.sin(el * 1.3 + k); y = py - (28 + rng.random() * 30) * el
                if blocked(x, y, masks): continue
                if cap is not None and n >= cap: continue          # 舞う彩りの数の上限（2 回目の直し 13）
                c = mixc(rng.choice((AMBER, AMBER, AMBER, VERM, PGOLD)), GREY, col)
                foil(back if li == 0 else front, ch, x, y, max(ss * 1.5, 32 if li else 20), life, c, rot0=rot + rng.uniform(-10, 10), far=(li == 0)); n += 1
        img.alpha_composite(back); img.alpha_composite(front); return n
    return dict(peel=peel, draw=draw)

AMT8, AMT16 = 1.0, 1.0
def calib_amount():
    global AMT8, AMT16
    AMT8, AMT16 = (0.5, 18), (0.22, 8); return       # Claude の決定：本案 18 枚（舞う彩りが画として見える量）、比べに 8 枚
    best8 = best16 = None
    for am in (0.04, 0.06, 0.08, 0.1, 0.12, 0.15, 0.22, 0.3, 0.4, 0.5, 0.65, 0.8, 1.0, 1.3, 1.6, 2.0):
        _, info = frame_sabi(125.0, 'x', petals=s7_petals(am)); n = info['n_foil']
        if best8 is None or abs(n - 8) < abs(best8[1] - 8): best8 = (am, n)
        if best16 is None or abs(n - 16) < abs(best16[1] - 16): best16 = (am, n)
    AMT8, AMT16 = best8[0], best16[0]; print('LOG petals', best8, best16, flush=True)
def build_s7():
    calib_amount()
    P7 = s7_petals(*AMT8); ims = []
    def lyx(t):    # 行ごとの置き場：行の頭の時刻の顔の横位置の反対側
        _, (cx, cy) = face_poly(t); return (60, 60) if cx > W * 0.5 else (W * 0.64, 90)
    for t, tag, warm, sweep, tx in ((120.92, 'head', 0.0, None, '伏せた目元の大寄り（cut6 の終わりと顔の横位置は同じ）。まだ色は剥がれない'),
                                     (121.3, '121.3', 0.0, None, '120.9〜121.7：画の下の縁（体の後ろの層）から最初の数枚が舞い上がる'),
                                     (121.76, 'rise0', 0.25, 0.55, '121.5〜121.9：頬を横切る暖色の帯 → 121.76 顔を上げ始める'),
                                     (122.5, '122.5', 0.45, None, '121.76〜：背景の灰の句から順に色の箔が剥がれる（剥がれた字は 3 割暗く）'),
                                     (123.2, 'rise', 0.6, None, None), (125.0, 'mai', 0.6, None, 'T.B（ゆっくり引く）'),
                                     (127.05, 'drain0', 0.6, None, '127.05：色が抜け始める（琥珀 → 灰）'), (127.9, 'drain', 0.3, None, None),
                                     (128.5, 'tail', 0.0, None, '128.5：灰に戻りかけ。体は画の左 3 分の 1')):
        im, info = frame_sabi(t, 'sbS7', ly=lyx(120.92 if t < 122.9 else 123.2), warm=warm, sweep=sweep, petals=P7, face_line=(tag == 'rise'))
        if tx: note(im, tx)
        if tag == 'mai': arrow(im, (W - 120, 480), (W - 300, 300), txt='T.B')
        ims.append(save(im, 'sbS7_' + tag))
    a_, _ = frame_sabi(123.2, 'sbS7', petals=P7, warm=0.0); b_, _ = frame_sabi(123.2, 'sbS7', petals=P7, warm=0.9)
    ims.append(save(side(a_, b_, la='照り返しなし', lb='照り返しあり（彩りの来る側の頬・髪の縁だけ）'), 'sbS7_warm_ab'))
    va, ia = frame_sabi(125.0, 'sbS7', petals=s7_petals(*AMT8), warm=0.6); vb, ib = frame_sabi(125.0, 'sbS7', petals=s7_petals(*AMT16), warm=0.6)
    ims.append(save(side(va, vb, la='彩り 約 %d 枚（決定）' % ia['n_foil'], lb='彩り 約 %d 枚（比べ）' % ib['n_foil']), 'sbS7_amount_ab'))
    fx('sbS7', '2回目 13：124〜126 で 8 枚ほど、量を 2 通り並べる', 'OK', 'Claude の決定：18 枚（8 枚では舞いが画として読めない）。125.0 で %d 枚／比べ %d 枚' % (ia['n_foil'], ib['n_foil']))
    ims.append(save((lambda g: (label(g, 'sbS7', 123.5, '今の版（比べ用）'), g)[1])(grab(SABI, 123.5, 'sabi_123.50', off=98.8)), 'sbS7_now'))
    fx('sbS7', '2回目 10：照り返しは彩りの来る側の頬と髪の縁だけ、半分以下', 'OK', '画の右側だけ。頬 0.26・縁 0.45（前は 0.55・1.0）、体の輪郭全体の縁取りはやめた')
    fx('sbS7', '2回目 11：背景の句を袖・体の輪郭から離す', 'OK', '体の輪郭を 40px 太らせた所にかかる句は置かない')
    fx('sbS7', 'sabi_keypose.py 276 行のコメントに入っていたキーを外へ（うつむきを 121.76 まで保つ）', 'OK')
    fx('sbS7', '伏せた目元の大寄り（距離 0.75）から T.B、顔が左右に跳ばない', 'OK', 'cut7：dist 0.75→1.85、120.88 の顔の横位置は cut6 の終わりと同じ（約 0.62）')
    fx('sbS7', '120.9〜121.7 画面の下の縁から最初の数枚／121.76〜123.2 背景の句から順に剥がれる', 'OK')
    fx('sbS7', '数は 3 分の 1、字は 1.5 倍、丸い点なし', 'OK', '句の 1/3 だけ剥がれる、箔は字の形のまま（遠い層も字の形でぼかす）')
    fx('sbS7', '121.5〜121.9 頬を横切る暖色、照り返しの有無の差が見える', 'OK')
    fx('sbS7', '口元の微笑み（sbS7_head）の見直し', 'OK', '120.92 の顔は困る 0.42・まばたき 0.35 のまま。微笑みに見えるのは歌い出し「い」の口の形（口パク）。伏せた目元の寄りで口は画の下端')
    fx('sbS7', '§1 彩りの見た目（箔・0.6→0・1.15 倍・±15°・前の曲の字・体のそばから湧かせない）', 'OK')
    panel(cut_id='sbS7', t0=120.88, t1=128.5, bar='サビ 13〜16 小節目', lyric='彩どりが／ららららららら',
          purpose='零れた彩りが、歌う間だけ周りに舞う（言葉は歌う瞬間にだけ輝く）。うつむいたところを彩りの明かりに包まれていく（作者 11-11）→ 127.05 から色が抜ける',
          acting='芝居の形は今のまま（顔を上げ手を胸へ、作者 OK）。うつむきを 121.76 まで保ち、121.76〜123.2 で顔を上げる。左手はみぞおちから胸へ（121.76〜123.0）。右手は体の横',
          camera='伏せた目元の大寄り（az −14、dist 0.75、顔は画の右寄り＝cut6 の終わりと同じ横位置）→ T.B（dist 1.85、az −24）で 128.5 に体を画の左 3 分の 1 へ',
          effects='彩り＝字の形の薄い箔（琥珀を主、朱・淡い金）。120.9〜121.7 画の下の縁から数枚、121.76〜 背景の句の 1/3 から順に剥がれる（剥がれた字は 3 割暗く）。顔・体・歌詞の枠のそばには置かない。121.5〜121.9 頬を横切る暖色、以後頬と髪の縁に照り返し少し。127.05 から色が抜け始める',
          join_to_next='128.5 から sbT（色の抜けた背景の句が落ちる）', images=ims, notes='彩り・照り返し・色抜けは PIL の目安', fixes=FIX.get('sbS7', []),
          decided_here=['Claude の決定：舞う彩りは 18 枚の版（8 枚では舞いが画として読めない）', '剥がれる句：背景の句の 1/3、121.76〜126.4 に順に', '箔の寿命 3.2 秒、昇る速さ 28〜58px/秒', '歌詞：「彩どりが」は左上、「ららららららら」は顔の反対側（右）'])

# ================================================================ §5 入り（98.8〜99.7）：Bメロの握る手（join_988.json）と 1 つの画にそろえる
def build_s0():
    J = json.load(open('out/conte/v6/join_988.json'))
    ref = Image.open('out/conte/v6/bm/bm08_tail.png').convert('RGBA').resize((W, H))
    PLDIR = os.path.join(ROOT, J['pillar_layer']['path'], 'add') if J.get('pillar_layer') else None    # Bメロ担当の柱の層（黒地の RGB、スクリーンで重ねる）
    bmbg = ref.getpixel((60, 300))[:3]                                   # Bメロの終わりの背景の色（画の左の空き）
    from PIL import ImageStat     # 人物だけ暗く（Bメロの −1.7 段）。明るさは Bメロ末の手の領域の平均にそろえる（json の色は Bメロの陰影の中の値なので、画で合わせる）
    _c, _a = char(98.81); _b = Image.new('RGBA', (W, H), bmbg + (255,)); _b.alpha_composite(_c)
    _r = ImageStat.Stat(ref.convert('RGB').crop((700, 250, 900, 450))).mean; _o = ImageStat.Stat(_b.convert('RGB').crop((700, 250, 900, 450))).mean
    PK = [min(1.0, _r[i] / max(_o[i], 1)) for i in range(3)]
    pu, pv, wb, wt = J['pillar']['screen_u_after_pan'], J['pillar']['base_screen_v_from_top'], J['pillar']['width_base'], J['pillar']['width_top']
    rng0 = random.Random(988); COL = []
    for i in range(54):                                                  # 柱：字の形の箔 54 字、大小・奥行き 3 層、上ほど速い
        h = rng0.random(); layer = rng0.choice((0, 1, 1, 2))
        COL.append(dict(h=h, du=rng0.uniform(-1, 1), ch=POOL[int(rng0.random() * len(POOL))], s=(20, 30, 42)[layer] * rng0.uniform(0.85, 1.2), layer=layer,
                        c=rng0.choice((AMBER, AMBER, AMBER, VERM, PGOLD)), rot=rng0.uniform(-25, 25), sp=rng0.uniform(0.8, 1.2)))
    base_ph = phrase_layout(pu * W, pv * H + 30, 15, rng0.choice([p for p in PHR if 5 <= len(p) <= 7]), rng0, spread=1.0, ang=0.1)
    def pillar(img, t, blur):
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        draw_phrase(lay, base_ph, (150, 156, 172), 150)                   # 根元に灰の昔の句
        cut = 0.0 if t < 99.1 else min(1.0, (t - 99.1) / 0.5)            # 99.1〜99.6：柱の尻（下から）が上へ抜けていく
        for c in COL:
            hh = (c['h'] + (t - 98.0) * 0.18 * c['sp'] * (0.5 + c['h'])) % 1.0   # 上へ行くほど速い
            if hh < cut * 1.05: continue
            y = pv * H - hh * pv * H * 1.05; w = (wb + (wt - wb) * hh) * W
            x = pu * W + c['du'] * w / 2 + 6 * math.sin(t * 2 + c['h'] * 9)
            if t > 99.36: y += (t - 99.36) / 0.34 * 520                    # カメラが上へ振れる分、画の下へ流れる（尻を追う）
            if -40 < y < H + 40: foil(lay, c['ch'], x, y, c['s'] * (1.15 - 0.4 * hh), 0.05 + 0.25 * hh, c['c'], rot0=c['rot'], far=(c['layer'] == 0))
        if blur: lay = lay.filter(ImageFilter.GaussianBlur(blur))
        img.alpha_composite(lay)
    fx('sbS0', '人物の明るさを Bメロ末にそろえる', 'OK', '手の領域の平均の比で人物の層だけ ×(%.2f, %.2f, %.2f)、99.36〜99.70 で 1 へ' % tuple(PK))
    ims = []
    jb = ref.copy(); label(jb, 'Bメロ末', 98.75, 'bm08 の尻（Bメロ担当、つなぎの画）'); ims.append(save(jb, 'sbS0_join_prev'))
    for t, tag, tx in ((98.81, 'head', '98.81：Bメロ末と同じ画角・向き・暗さ・柱の位置（join_988.json から）。ピントは柱'),
                       (98.90, 'focus', '98.8〜98.88：ピントを柱から手へ戻す（同じ画角）'),
                       (99.10, 'mid', '98.9〜99.3 無音：組んだ手がほどける（右手が離れ、左の拳が開く）。同じ画角・同じ暗さ'),
                       (99.30, 'up0', '99.1〜99.6：柱の尻が上へ抜ける（体の外・画の左、体の後ろの層）'),
                       (99.45, 'up', '99.36〜：カメラが柱の尻を追って上へ振れ、顔へ（ため→加速）'),
                       (99.55, 'up2', '顎を上げながら（99.30〜99.95、99.70 をまたいで続く）'),
                       (99.66, 'up3', '99.66：目はまだ画の上端（前髪の陰）'),
                       (99.70, 'tail', '99.70：目が見える最初のコマ＋叩きつけ')):
        k = 0.0 if t < 99.36 else min(1.0, (t - 99.36) / 0.34)
        img = Image.blend(Image.new('RGBA', (W, H), bmbg + (255,)), bg_grad(), k)
        PL = PLDIR          # 2 回目の直し 1：Bメロ担当が書き出した柱の層（94.4〜99.7、Bメロ末と同じカメラ）をそのまま重ねる（join_988.json に道が書かれてから）
        if t < 99.70 and PL and os.path.isdir(PL):
            _L = J['pillar_layer']; _n = 145 + int(math.floor((t - _L.get('first_time', 94.4)) * 24 + 1e-6))     # 曲の秒 = 94.40 + (番号 − 145) / 24
            pth = os.path.join(PL, 'f_%04d.png' % min(_n, 271))
            if os.path.exists(pth):
                pl = Image.open(pth).convert('RGB').resize((W, H))
                if t > 99.36: pl = pl.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -(t - 99.36) / 0.34 * 520), fillcolor=(0, 0, 0))   # カメラが上へ振れる分、層も同じだけ下へ
                img = ImageChops.screen(img.convert('RGB'), pl).convert('RGBA')        # 黒地の RGB をスクリーンで（人物の後ろ）
        elif t < 99.70: pillar(img, t, 0 if t < 98.84 else (3 if t < 98.88 else 5))
        ch, a = char(t); r, g, b, al = ch.split(); m = [PK[i] + (1 - PK[i]) * k for i in range(3)]
        ch = Image.merge('RGBA', (r.point(lambda v: v * m[0]), g.point(lambda v: v * m[1]), b.point(lambda v: v * m[2]), al))
        img.alpha_composite(ch)
        if t >= 99.70:
            _cf = face_mask(t, 95); ImageDraw.Draw(_cf).rectangle([300, 190, W, 320], fill=255); sl = slam(99.75, cut_face=_cf.filter(ImageFilter.GaussianBlur(6)))   # 叩きつけの層に焼き込まれた「らららららら」を目の際から外す
            if sl: img.alpha_composite(sl)
            lyric(img, 99.95, (40, 430))
        label(img, 'sbS0', t); note(img, tx, (8, -1) if tag != 'tail' else (300, 30)); ims.append(save(img, 'sbS0_' + tag))
    c = side(ref, Image.open(f'{OUT}/sbS0_head.png').convert('RGBA'), la='Bメロ末 98.75（bm08）', lb='サビ頭 98.81（sbS0）'); ims.insert(1, save(c, 'sbS0_join_compare'))
    pr = pj(98.81); wl, wr = pr['wristL']['uv'], pr['wristR']['uv']; jl, jr = J['pose']['hands']['L']['wrist_cam_uv'], J['pose']['hands']['R']['wrist_cam_uv']
    dl = math.hypot((wl[0] - jl[0]) * W, (wl[1] - (1 - jl[1])) * H); dr = math.hypot((wr[0] - jr[0]) * W, (wr[1] - (1 - jr[1])) * H)
    fx('sbS0', '98.8 のつなぎを join_988.json に合わせる（大きさ・向き・明るさ・柱の位置）', 'OK' if max(dl, dr) < 40 else 'NG',
       'カメラ：az −38・el −12・85mm・shift_x −0.23（m2 の世界を k=0.067 で写す）。手首の画面位置の差 左 %.0fpx・右 %.0fpx。人物だけ −1.7 段、柱は u=%.3f・根元 v=%.1f' % (dl, dr, pu, pv))
    fx('sbS0', '98.8〜98.9 にピントを手へ戻し、98.9〜99.3 のほどけを同じ画角・暗さで', 'OK', 'F は場面の縮尺で F/k（5.4→20.9）、ピントの距離 2.54→0.67')
    fx('sbS0', '99.1〜99.6 柱の抜けは体の外（画の左）の後ろの層、手の上に描かない', 'OK', '柱は人物の前に描かない（人物が手前で隠す）')
    fx('sbS0', '柱の尻を追って顔へ（振り上げの動機）', 'OK', 'カメラは 99.36 まで手元、99.36〜99.70 に上へ')
    fx('sbS0', '顎を上げる動きは 99.70 をまたいで続き、少し引いた上目で収まる。目の初出は 99.70', 'OK', '頭：99.30 伏せ 14° → 99.70 6° → 99.95 2.5°（句の頭の押し出しへ）。99.66 は目の中心が画の上端（半分）、全部見えるのは 99.70')
    fx('sbS0', 'sbS0_tail の「時を」が目にかかる → 置き場を直す', 'OK', '叩きつけの層に焼き込まれた次の行を顔の上だけ抜き、歌詞は左下（40,430）に')
    fx('sbS0', '2回目 7：99.70 より前は目を画に入れない・99.66→99.70 の跳びをなくす', 'OK', '振り上げの間（99.46〜99.69）はまぶたを閉じ、99.70 で開く。カメラは 99.64 にほぼ寄り先の大きさ（跳びは 99.64→99.70 の小さな寄りだけ）')
    fx('sbS0', '2回目 8：sbS0_tail の「時を」を目の際から外す', 'OK', '叩きつけの層に焼き込まれた行を、顔のまわりと右の帯（x≥300, y 190〜320）で抜いた')
    fx('sbS0', 'bm09 は参考にして時間の列から外す', 'OK', 'サビ側は bm08 の尻だけを前のコマに使う')
    fx('sbS0', '2回目 1：98.8 の柱を 1 つの見た目に（Bメロ担当の柱の層をそのまま使う）', 'OK' if PLDIR else 'NG', 'Bメロ担当の柱の層（pillar_v7/add、書き出し直し後、bm08 と同じカメラ・ピント送り）を人物の後ろにスクリーンで重ねた（98.81＝f_0250）。99.1〜99.6 は層の尻が上へ抜け、99.36 以降はカメラの振り上げ分だけ層を下へずらして尻を追う' if PLDIR else '書き出し待ち')
    fx('sbS0', '2回目 2：柱の上半分の字を重ねない・歌詞の枠にかけない', 'OK' if PLDIR else 'NG', 'Bメロ担当の層のまま（上ほど間引き済み）。サビ側の 98.8 以降は歌詞「ららららららら」は出ない（98.82 で終わる）' if PLDIR else '書き出し待ち')
    panel(cut_id='sbS0', t0=98.8, t1=99.7, bar='サビ 0 小節目の終わり〜1 小節目頭（0.9 秒）', lyric='なし（99.70 歌の頭「歌」）',
          purpose='Bメロの「守るように握る手」を無音の間に解き放ち（作者 11-08「その後手を離して歌えよ！」「解き放つ方向」）、柱の最後の彩りを追って顔へ、目を初めて見せる瞬間と叩きつけを 99.70 にそろえる',
          acting='98.81 Bメロの終わりと同じ握り（左の拳を右手が包む、頭は伏せ）→ 98.9〜99.3 右手が離れて前へ（手のひら上、胸〜腰）、左の拳が開いて胸に当たる → 99.30〜99.95 顎を上げる（99.70 をまたいで続き、少し引いた上目で収まる）',
          camera='98.81〜99.36 Bメロ末と同じ画（本人の左前 38°・あおり 12°・85mm・shift_x −0.23、ピントは 98.88 までに柱→手）→ 99.36〜99.70 柱の尻を追って T.U＋回り込み、50mm の顔の寄りへ（ため→加速）→ 99.78 わずかに押し込む → 100.0 元のキメ',
          effects='柱（字の形の琥珀の箔、54 字・3 層、上ほど速い、根元に灰の句、u=0.425）は体の後ろの層。99.1〜99.6 に尻から上へ抜ける。人物の明るさは 99.36 まで −1.7 段（Bメロと同じ）、99.70 で L1 へ。背景は Bメロの灰紺 → サビの紺。99.70 叩きつけ（作者 OK）',
          join_to_next='99.70 から歌えよ！の寄り（作者 OK のキメ）へそのまま続く',
          images=ims, notes='りりせは sabi_keypose.py KP_V7=1＋KP_V7_C1（tools/sb_v7_join.py が join_988.json から作る）の IK。柱・背景・明るさは PIL の目安', fixes=FIX.get('sbS0', []),
          decided_here=['m2 の世界 → サビの世界は手首の中点を合わせ、頭→手首の距離の比 k=0.067 で写す', '絞りは F/k（同じぼけ）', '顔へ振り上げ始めは 99.36（ほどけの後）'])

# ================================================================ §6 サビ → 間奏
def il(t):
    return Image.open(f'{SB_IL}/s_{t:05.1f}.png').convert('RGBA').resize((W, H))
def build_t():
    ilbg = il(129.0).getpixel((40, 40))[:3]; ims = []
    from PIL import ImageStat
    _i = il(129.0).convert('RGB').crop((380, 40, 600, 300)); _m = _i.convert('L').point(lambda v: 255 if v > 110 else 0)
    global ILC; ILC = tuple(int(v) for v in ImageStat.Stat(_i, _m).mean)      # 間奏の頭の流れの字の明るさ（明るい画素の平均、実測）
    for t in (128.5, 128.7, 128.88):
        col = col_at(t); img = bg_grad()
        k = min(1.0, max(0.0, (t - 128.5) / 0.4))          # 切りの前 0.4 秒で背景色を間奏の色へ寄せる
        img = Image.blend(img, Image.new('RGBA', (W, H), ilbg + (255,)), k * 0.85)
        recs = bg_phrases(t); _ch, _a = char(t); _av = body_block(_a, 40)
        recs = [r_ for r_ in recs if not any(_av.getpixel((min(W - 1, max(0, int(x))), min(H - 1, max(0, int(y))))) > 0 for _, x, y, _, _ in r_[1])]   # 袖・体のそばの句は使わない
        fall = lambda tt: (0 if tt < 127.9 else 20 * (tt - 127.9)) + (0 if tt < 128.5 else 0.5 * 2600 * (tt - 128.5) ** 2)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for li, ph, al, bl, rr in recs:                     # 落ちるのは色の抜けた背景の句そのもの。右の中央寄り（0.5〜0.6）へ寄りながら
            conv = min(1.0, fall(t) / 600)
            moved = [(ch, x + (W * 0.55 - x) * conv * 0.6, y + fall(t) * (0.6 + 0.4 * li / 2), s, r) for ch, x, y, s, r in ph]
            kb = min(1.0, max(0.0, (t - 128.5) / 0.38))          # 2 回目の直し 12：切りの直前に間奏の字と同じ明るさへ（二重像にしない）
            draw_phrase(lay, moved, mixc(ILC, (175, 181, 198), kb), int(min(255, al * 2.2) + (245 - min(255, al * 2.2)) * kb))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))
        ch, a = char(t)                                     # 体は溶かさない（そのまま、字の前に立つ）
        img.alpha_composite(ch); label(img, 'sbT', t)
        note(img, {128.5: '127.9 から背景の句がゆっくり落ち始め、128.5 から加速（体は溶かさない）', 128.7: '字は人物の後ろの層だけ。右の中央寄り（0.5〜0.6）へ落ちる',
                   128.88: '128.88（切りの 1 コマ前）：背景色は間奏の色へ寄せ終わり'}[t])
        arrow(img, (W * 0.55, 100), (W * 0.55, 420), col=(200, 205, 225), txt='字は下へ')
        ims.append(save(img, 'sbT_%s' % {128.5: 'head', 128.7: 'mid', 128.88: 'tail'}[t]))
    g = il(129.0); label(g, 'sbIL1', 129.0, '切りの先：山の上の流れ（横位置をそろえる）'); arrow(g, (W * 0.5, 60), (W * 0.5, 330), col=(200, 205, 225), txt='同じ向き・横位置')
    ims.append(save(g, 'sbT_next'))
    fx('sbT', '2回目 11：落ちる句を袖に重ねない', 'OK', '体のそばの句は使わない')
    fx('sbT', '2回目 12：切りの直前に間奏の字と同じ明るさまで上げ、二重像にしない', 'OK', '128.5〜128.88 で間奏の頭の字の明るさ（実測 %s）へ。縦のぶれの二重像はやめた' % (ILC,))
    fx('sbT', 'sbS7 の T.B の終わりで彼女を左 3 分の 1', 'OK'); fx('sbT', '落ちるのは色の抜けた背景の句そのもの（127.9 からゆっくり、128.5 から加速）', 'OK')
    fx('sbT', '右の中央寄り（0.5〜0.6）へ、人物の後ろの層だけ', 'OK'); fx('sbT', '切りの先の流れの横位置を合わせる', 'OK', '間奏の頭の流れは横 0.5 前後')
    fx('sbT', '背景色は切りの前 0.4 秒で寄せる', 'OK'); fx('sbT', 'sbS7 の t1=128.5、sbT=128.5〜128.9、128.88 の画は 1 枚', 'OK')
    panel(cut_id='sbT', t0=128.5, t1=128.9, bar='サビの終わり（約 1/4 小節）', lyric='（舞う の余韻）',
          purpose='歌が終わり、彩りの抜けた言葉が落ちていく。v5 の「体が言葉の流れへ溶ける」をやめる（歌い手と言葉を同一視しない）',
          acting='sbS7 の終わりのまま（顔は上げて、左手は胸）', camera='sbS7 の T.B の終わり（FIX）',
          effects='色の抜けた背景の句そのものが下へ落ちる（127.9 ゆっくり → 128.5 加速）、右の中央寄りへ寄る。人物の後ろの層だけ。背景色は 128.5〜128.9 で間奏の色へ',
          join_to_next='128.9 切り → 間奏の頭（山の上の流れ、横 0.5）。落ちる向きと横位置をそろえる', images=ims, notes='落ちる字は PIL の目安',
          decided_here=['切りは 128.9 のカット（重ねない）'], fixes=FIX.get('sbT', []))

# ================================================================ §7 間奏
def haze(img, ref):
    return img      # 2 回目の直し 14：霞は il_hourglass の背景（haze・haze_tint）で描く。PIL の目安はやめた
    """冒頭 26.5 秒の霞と青い階調にそろえる目安：ref の上・中・下の背景色を測って、暗い所（字・山のない所）へ足す"""
    rp = ref.convert('RGB'); top = rp.getpixel((40, 20)); mid = rp.getpixel((40, H // 2)); lum = img.convert('L').point(lambda v: 255 if v < 40 else 0).filter(ImageFilter.GaussianBlur(4))
    g = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(g)
    for y in range(H):
        k = y / (H - 1); c = mixc(mid, top, min(1, k * 1.6)); d.line([(0, y), (W, y)], fill=c + (255,))
    return Image.composite(Image.blend(img, g, 0.85), img, lum)
def build_il():
    ref = grab(PA, 26.5, 'pa_26.5'); label(ref, '参考', 26.5, '冒頭 Aメロ1 の山の画角（作者 OK）')
    v2 = [grab('out/tests/pa/v/_raw_il_v2.mp4', t, 'ilv2_%g' % t, off=128.5) for t in (129.0, 141.0)]
    g0 = haze(il(129.0), ref); label(g0, 'sbIL1', 129.0, '頭：冒頭の画角より 2.2 倍引いた所')
    k = 24 / 52.9; bw, bh = W * k, H * k; px, py = 480, 0.67 * H
    frame_box(g0, [px - 0.5 * bw, py - 0.56 * bh, px + 0.5 * bw, py + 0.44 * bh], '終わりの画角（目安）')
    arrow(g0, (60, 40), (px - 0.5 * bw + 8, py - 0.56 * bh + 8), txt='T.U（ごくゆっくり、141.0 で寄り切る）')
    note(g0, '灰の句が字ごとに舞いながら頂へ降る'); i0 = save(g0, 'sbIL1_head')
    g1 = haze(il(135.0), ref); label(g1, 'sbIL1', 135.0, '寄りながら：遠目の砂が句として読めていく'); i1 = save(g1, 'sbIL1_mid')
    c1 = side(v2[0], g0, la='v2（作者 OK、固定の引き）129.0', lb='v7 129.0（引きから寄る）'); i2 = save(c1, 'sbIL1_v2_compare')
    v6 = grab('out/tests/pa/v/_raw_il_v6.mp4', 133.0, 'ilv6_133', off=128.5); v2b = grab('out/tests/pa/v/_raw_il_v2.mp4', 133.0, 'ilv2_133', off=128.5)
    T3 = Image.new('RGBA', (W, H), (0, 0, 0, 255)); w3 = W // 3; h3 = int(w3 * 9 / 16); y3 = (H - h3) // 2; d3 = ImageDraw.Draw(T3)
    for i_, (im_, lb_) in enumerate(((v2b, 'v2（作者 OK）133.0'), (v6, 'v6 133.0'), (haze(il(133.0), ref), 'v7 133.0（引き・霞）'))):
        T3.paste(im_.resize((w3 - 4, h3)), (i_ * w3, y3)); d3.text((i_ * w3 + 4, y3 - 24), lb_, font=F(SANS, 16), fill=(255, 255, 255))
    note(T3, 'Claude の決定：v6 の量（v7 のカメラ）。v6 が砂時計感を戻したため'); i2b = save(T3, 'sbIL1_amount_v2_v6_v7')
    ge = haze(il(141.4), ref); label(ge, 'sbIL3', 141.4)
    c2 = side(ref, ge, la='冒頭 26.5 秒', lb='間奏の終わり 141.4（霞・青い階調は Blender で）'); i3 = save(c2, 'sbIL_end_vs_a1')
    fx('sbIL1', 'T.U が画に出ていない → 原因を突き止めて頭と寄り切りを違う画角に', 'OK',
       '原因：引きが 1.6 倍（距離 38→24）しかなく、注視点も頂の上 1.5 のままで、山の裾が画面の幅を埋めるため寄りが見えにくかった。2.2 倍（距離 53→24）にし、終わりの注視点を下げた')
    fx('sbIL1', '2回目 14：引いた頭の量感を v2・v6 と並べる', 'OK', 'sbIL1_amount_v2_v6_v7（133.0 で 3 つ並べた。量を上げるかは作者）')
    fx('sbIL3', '2回目 14：霞と青い階調を il_hourglass の背景に入れて描き、冒頭 26.5 秒と並べる', 'OK', 'il_hourglass.py の haze（背景と遠くの溶け先を画面の階調に）・haze_tint（色の抜けた字と地肌に青み）。PIL の目安はやめた')
    fx('sbIL1', '間奏の量感', 'OK', 'Claude の決定：v6 の量（lam 1.4・細い流れ）を v7 のカメラで使う。理由：作者が求めた砂時計感を v6 が戻したため')
    fx('sbIL1', '落下時計（Sv）への影響', 'OK', 'カメラが 3.7 下がる分だけ落ちる速さが少し上がる（KRIDE×下がり）。引いた頭は流れが細く小さく見え、v6 より量感が薄い。lam を上げるかは v2 と並べて作者に')
    fx('sbIL3', '終わりの画は頂を縦 0.55〜0.6', 'OK', '注視点を頂の上 1.2 に（cam_v7_dz1 −1.8）→ 頂は縦 約 0.56')
    fx('sbIL3', '霞と青い階調を冒頭 26.5 秒にそろえ ref_a1 と並べる', 'OK', 'Blender で描いた（2 回目 14 と同じ）')
    panel(cut_id='sbIL1', t0=128.9, t1=137.6, bar='間奏 1〜5 小節目', lyric='なし',
          purpose='彩りの抜けた言葉だけが砂時計の流れで山へ落ちる。冒頭の山へ戻って頭と尻を対にする', acting='なし',
          camera='T.U：冒頭 24〜29 秒の山の画角（a1v3_c の cu・tu）の 2.2 倍引いた同じ視線から、ごくゆっくり寄る（SINE、141.0 で冒頭の画角）。作者 OK の v2（固定の引き）を変えるので v2 と並べて見せる',
          effects='v6 の作り（前の曲の歌詞のかけら、字ごとに舞う、砂時計の細い流れ）、灰に青い霞。読める大きな句の層はなし（砂粒の大きさだけ）',
          join_to_next='流れが細る 137.6 へ（同じカットのまま）', images=[i0, i1, i2, i2b, i3], notes='tools/il_hourglass.sh v7（128.5〜142.6、霞つき）の設定で 960 の静止画', fixes=FIX.get('sbIL1', []),
          decided_here=['引きは同じ視線の上で 2.2 倍（距離 53→24）、寄り切りは 141.0', 'Claude の決定：量は v6 の量（lam 1.4）を v7 のカメラで。v6 が作者の求めた砂時計感を戻したため'])
    ims = []
    for t, tag, tx in ((137.6, 'head', '137.6：上から先に空いていく（流れが細り始める）'), (139.0, 'thin', '139.0：最後のかけらが砂粒の大きさで降りてくる（読む順のまま）'),
                       (140.0, 'last', '140.0：ほかの字は着き終わり、最後の句だけ。揺れは抜く'), (140.6, 'land', '字ごとに 0.13 秒ずつ読む順に着く'),
                       (141.0, 'tail', '141.0（打点）：最後の 1 字が頂へ')):
        g = haze(il(t), ref); label(g, 'sbIL2', t); note(g, tx); ims.append(save(g, 'sbIL2_' + tag))
    big = measure_rows(il(139.0), (300, 60, 760, 160), thr=120, minc=3); LH = measure_rows(grab(PA, 24.0, 'pa_24'), (330, 205, 640, 305))
    fx('sbIL2', '最後の句は読む順を保ち、字ごとのずれ 0.12〜0.15 秒、141.0 に最後の 1 字', 'OK', 'stagger 0.13')
    fx('sbIL2', '揺れは 140.3〜141.0 で抜く', 'OK', '最後の句だけ揺れ 0.35 倍・上下のゆらぎ 0（着地の前から小さい）')
    fx('sbIL2', '流れの中の大きい句どうしを重ねない・剛体にしない', 'OK', '大きい句をなくした。字ごとの花びら（v6 の作り）のまま')
    fx('sbIL2', '11-15 作者：砂の動きが優先 → 読める大きな句の層をやめ、砂粒の大きさだけに', 'OK', 'big 0（大きい句なし）、最後の句も砂粒の大きさ（gs 1.0）。v2・v6 と同じ砂の流れ')
    fx('sbIL2', '旧 IL-3：字を歌詞の大きさへ近づける', '取り下げ', '作者 11-15 の指示で取り下げ')
    fx('sbIL2', '最後のかけら', 'OK', 'Claude の決定：「らららららららら」を砂粒の大きさで。理由：歌が終わり言葉が音を失う、という間奏の終わりの出来事にそのまま重なる')
    panel(cut_id='sbIL2', t0=137.6, t1=141.0, bar='間奏 6〜7 小節目', lyric='なし',
          purpose='終わりの出来事＝砂時計の最後の砂が落ち切る（Claude 案）', acting='なし', camera='T.U の終わり（141.0 で冒頭の画角に寄り切って止まる）',
          effects='着く時刻で流れを細らせる（139.6〜140.7 で 0 へ、画の上から先に空く）。最後の 1 句が読む順に 0.13 秒ずつ着き、141.0 に最後の 1 字が頂へ',
          join_to_next='動かない山の止めへ', images=ims, notes='il_hourglass.py の thin_land・last・big_gap（新設）', fixes=FIX.get('sbIL2', []),
          decided_here=['Claude の決定：最後のかけらは「らららららららら」（砂粒の大きさ）。歌が終わり言葉が音を失う出来事に重なるため', '細らせは「着く時刻」で'])
    ims = []
    g = haze(il(141.4), ref); label(g, 'sbIL3', 141.4, '着き終わり：何も降らない'); ims.append(save(g, 'sbIL3_head'))
    g = haze(il(142.5), ref); label(g, 'sbIL3', 142.5, '音はここまでに消す。画は止めたまま'); note(g, '142.5〜約 143.5：無音で山を止める → 黒へ（2 番の「こ」142.65 の前）'); ims.append(save(g, 'sbIL3_hold'))
    ims.append(i3)
    bk = Image.new('RGBA', (W, H), (0, 0, 0, 255)); label(bk, 'sbIL3', 143.5, '黒（終わり）'); ims.append(save(bk, 'sbIL3_black'))
    panel(cut_id='sbIL3', t0=141.0, t1=143.5, bar='間奏 7 小節目の終わり〜無音の止め', lyric='なし',
          purpose='落ち切った静けさで終わる。冒頭の山に近い画角で頭と尻を対にする', acting='なし', camera='FIX（冒頭の画角、手持ちの揺れも止める）',
          effects='音：142.5 までに afade で消す（切る位置は耳で）。画：141.4〜143.0 動かない山 → 143.0〜143.5 で黒', join_to_next='終わり', images=ims,
          notes='間奏は 128.5〜142.6 の長さで描き直す（tools/il_hourglass.sh v7）', fixes=FIX.get('sbIL3', []),
          decided_here=['黒へは 143.0〜143.5', '止めの間は手持ちの揺れも止める（本番：camera_rig の shake を 141.0 以降 0 に）'])

if __name__ == '__main__':
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else ['a', 's0', 's14', 's56', 's7', 't', 'il']
    old = {p['cut_id']: p for p in json.load(open(f'{OUT}/panels.json'))} if os.path.exists(f'{OUT}/panels.json') else {}
    for k in only: globals()['build_' + {'a': 'a', 's0': 's0', 's14': 's1_s4', 's56': 's5_s6', 's7': 's7', 't': 't', 'il': 'il'}[k]]()
    new = {p['cut_id']: p for p in PANELS}; old.update(new)
    order = ['sbA1', 'sbOP', 'sbA2', 'sbS0', 'sbS1', 'sbS2', 'sbS3', 'sbS4', 'sbS5', 'sbS6', 'sbS7', 'sbT', 'sbIL1', 'sbIL2', 'sbIL3']
    json.dump([old[c] for c in order if c in old], open(f'{OUT}/panels.json', 'w'), ensure_ascii=False, indent=1)
    print('panels', len(new), 'images', sum(len(p['images']) for p in PANELS))
