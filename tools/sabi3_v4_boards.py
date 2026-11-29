"""3S v4 さらさら 以降（すくう手のまま止める）のボード。tools/sabi3_v4_stills.py の描いた層（out/work/sabi_conte/s3v4_main・s3v4_face）から、out/conte/sabi3/v4/ へ。
人物と 3D の字（灰の積もり・落ちる灰・昇る色・手前の大きい句）は Blender の本物の層。空・地面の地・色の光・逆光の影・字の光のにじみは仮（2D）。
usage: uv run --with pillow --with numpy python3 tools/sabi3_v4_boards.py"""
import json, math, os, random, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
OD = 'out/conte/sabi3/v4'; os.makedirs(OD, exist_ok=True)
W, H = 480, 270
FONT = os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf'
fT = ImageFont.truetype(FONT, 13); fS = ImageFont.truetype(FONT, 11); fH = ImageFont.truetype(FONT, 18)
PAL = [(255, 158, 77), (255, 209, 140), (255, 115, 92), (237, 102, 148), (199, 122, 242), (115, 153, 255), (71, 204, 204), (140, 224, 140)]

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def cprog(t):
    """世界の色の量（0＝灰、1＝頂点）。270.0 に一つ → 275.3 ど で広がる → 277〜283 頂点 → 283.16 から褪せる"""
    k = 0.04 * sm((t - 269.7) / 1.0) + 0.18 * sm((t - 270.9) / 2.5) + 0.25 * sm((t - 274.3) / 1.5) + 0.53 * sm((t - 275.3) / 2.0)
    return k * (1 - 0.75 * sm((t - 283.16) / 2.2))

def sky(t, cam, seed=3):
    """空と地面の地（仮）：カメラの向き（proj の cam.fwd と lens）から地平線の高さを出す"""
    c = cprog(t); fw = cam['fwd']; pitch = math.asin(max(-1, min(1, fw[2])))
    fpx = cam['lens'] / 36.0 * W; hy = H / 2 + fpx * math.tan(pitch)
    ys = np.arange(H)[:, None].astype(float)
    u = np.clip((hy - ys) / (fpx * 0.9), 0, 1)                    # 地平線から上へ 0→1
    g_top, g_hor = np.array((14, 15, 22.)), np.array((50, 52, 62.))
    c_top, c_mid, c_hor = np.array((14, 10, 30.)), np.array((52, 28, 72.)), np.array((190, 100, 84.))
    grey = g_hor + (g_top - g_hor) * (u ** 0.6)[..., None]
    col = np.where((u < 0.35)[..., None], c_hor + (c_mid - c_hor) * (u / 0.35)[..., None], c_mid + (c_top - c_mid) * ((u - 0.35) / 0.65)[..., None] ** 0.8)
    s = grey * (1 - c) + col * c
    below = ys > hy
    gd = np.array((16, 16, 22.)) * (1 - c) + np.array((44, 26, 40.)) * c
    s = np.where(below[..., None], gd + (s * 0 + (np.array((60, 50, 58.)) * c + np.array((30, 31, 38.)) * (1 - c)) - gd) * np.exp(-(ys - hy) / 30.0)[..., None], s)
    img = np.clip(s * np.ones((1, W, 1)), 0, 255).astype(np.uint8)
    im = Image.fromarray(img).convert('RGBA')
    if c > 0.05:      # 色のもや（空の中の淡い色の雲、仮）
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); r = random.Random(seed)
        for i in range(int(26 * c)):
            x = r.uniform(0, W); y = r.uniform(hy - fpx * 0.7, hy + 10); rr = r.uniform(30, 90); cc = PAL[r.randrange(8)]
            d.ellipse((x - rr, y - rr * 0.45, x + rr, y + rr * 0.45), fill=cc + (int(34 * c),))
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(26)))
    return im

def glow(rgba, k=0.9):
    """色の字の光のにじみ（仮）：彩度と明るさの高い画素だけをぼかして足す"""
    a = np.asarray(rgba).astype(float) / 255.0
    mx = a[..., :3].max(-1); mn = a[..., :3].min(-1); sat = (mx - mn) / np.maximum(mx, 1e-3)
    m = ((sat > 0.42) & (mx > 0.55)).astype(float) * a[..., 3]
    g = (a[..., :3] * m[..., None] * 255).astype(np.uint8)
    gi = Image.fromarray(g).filter(ImageFilter.GaussianBlur(5)); gi2 = Image.fromarray(g).filter(ImageFilter.GaussianBlur(14))
    return ImageChops.add(ImageChops.add(Image.new('RGB', rgba.size), gi.point(lambda v: int(v * k))), gi2.point(lambda v: int(v * k * 0.8)))

def load(job, sid, var=None):
    S = json.load(open(f'out/work/sabi_conte/s3v4_{job}/stills.json'))[sid]
    base = f'out/work/sabi_conte/s3v4_{job}' + (f'/{var}' if var else '')
    key = 'conte_%07.2f' % S['T']
    im = Image.open(f'{base}/{key}.png').convert('RGBA')
    pj = json.load(open(f'{base}/proj.json'))[key]
    return S, im, pj

def compose(job, sid, var=None, light=0.0, shadow=0.0, size=(W, H)):
    S, im, pj = load(job, sid, var)
    t = S['wt']; im = im.resize(size, Image.LANCZOS)
    bg = sky(t, pj['cam']).resize(size)
    base = f'out/work/sabi_conte/s3v4_{job}' + (f'/{var}' if var else '')
    ch = Image.open(f"{base}/conte_chr_{S['T']:07.2f}.png").convert('RGBA').resize(size, Image.LANCZOS)
    # 人物の型：人物だけの層の不透明度。ただし字が手前にある画素（全体の層と人物だけの層が違う）は外す
    fa = np.asarray(im).astype(float) / 255; ca = np.asarray(ch).astype(float) / 255
    same = (np.abs(fa[..., :3] - ca[..., :3]).max(-1) < 0.10).astype(float)
    M = Image.fromarray((ca[..., 3] * same * 255).astype(np.uint8))
    body = ch
    if shadow:      # 逆光の影（仮）：人物を暗く、縁に色の光
        rgb = np.asarray(im).astype(float); a = rgb[..., 3:] / 255.0
        dark = rgb[..., :3] * (1 - shadow) + np.array((30, 22, 46.)) * shadow * 0.4
        al = Image.fromarray((a[..., 0] * 255).astype(np.uint8)); er = al.filter(ImageFilter.MinFilter(5))
        rim = np.clip((np.asarray(al).astype(float) - np.asarray(er).astype(float)) / 255.0, 0, 1)[..., None]
        dark = dark * (1 - rim) + np.array((255, 176, 140.)) * rim * 0.9 + dark * rim * 0.1
        body = Image.fromarray(np.concatenate([np.clip(dark, 0, 255), rgb[..., 3:]], -1).astype(np.uint8))
    if light:       # 顔と髪に、下と横から色の光（仮）
        a = body.split()[3]; w_, h_ = body.size
        xs = np.linspace(0, 1, w_)[None, :, None]; ys = np.linspace(0, 1, h_)[:, None, None]
        px = np.array((255, 150, 90.)) * (1 - xs) + np.array((150, 120, 255.)) * xs
        px = px * (0.5 + 0.5 * ys) + np.array((240, 110, 170.)) * (1 - ys) * 0.35
        L = Image.fromarray(np.clip(px * np.ones((h_, w_, 1)), 0, 255).astype(np.uint8))
        L = Image.composite(L, Image.new('RGB', body.size), a.point(lambda v: int(v * light)))
        rgb = ImageChops.screen(body.convert('RGB'), L); body = Image.merge('RGBA', (*rgb.split(), a))
    out = Image.alpha_composite(bg, im).convert('RGB')
    if light or shadow:
        mod = Image.alpha_composite(bg, body).convert('RGB'); out = Image.composite(mod, out, M)
    return out, S, pj

def handpx(pj, size=(W, H)):
    """手の大きさ：手首の奥行きでの縮尺（480 幅で 1 m が何 px か）。画に入っていなければ 0"""
    fpx = pj['cam']['lens'] / 36.0 * W; best = 0.0
    for k in ('wristL', 'wristR', 'tipL', 'tipR'):
        u, v, z = pj[k]['uv']
        if -0.02 <= u <= 1.02 and -0.02 <= v <= 1.02 and z > 0: best = max(best, fpx / z)
    return best
def eyes_in(pj):
    return any(0 <= pj[k]['uv'][0] <= 1 and 0 <= pj[k]['uv'][1] <= 1 and pj[k]['uv'][2] > 0 for k in ('eyeL', 'eyeR'))

def board(fn, title, sub, items, cols, cell=(W, H)):
    cw, ch = cell; rows = (len(items) + cols - 1) // cols
    B = Image.new('RGB', (cols * (cw + 10) + 10, 58 + rows * (ch + 40)), (22, 22, 26)); d = ImageDraw.Draw(B)
    d.text((10, 6), title, font=fH, fill=(236, 236, 240)); d.text((10, 33), sub, font=fS, fill=(214, 172, 120))
    for i, (im, lab) in enumerate(items):
        x = 10 + (i % cols) * (cw + 10); y = 58 + (i // cols) * (ch + 40)
        B.paste(im, (x, y)); d.text((x, y + ch + 4), lab, font=fT, fill=(230, 230, 236))
    B.save(f'{OD}/{fn}', quality=90); print('LOG board', fn, B.size, flush=True)

def crop_mouth(im, pj, size, cs=200, zoom=0.11):
    """口のまわりの切り抜き（2 倍以上の寄り）"""
    P = lambda k: np.array(pj[k]['uv'][:2]) * np.array(size)
    m = P('mouth'); ch = P('chin'); L = max(25, np.linalg.norm(m - ch) * 2.6)
    return im.crop((int(m[0] - L), int(m[1] - L * 0.8), int(m[0] + L), int(m[1] + L * 1.2))).resize((cs, cs), Image.LANCZOS)

LIGHT = {'c4a': 0.0, 'c4b': 0.0, 'c5a': 0.22, 'c5b': 0.26, 'h1': 0.16, 'f5a': 0.22, 'f5b': 0.26, 'f5ea': 0.22, 'f5eb': 0.26}
SHADOW = {'c3a': 0.7, 'c3b': 0.6, 'c4a': 0.75, 'c4b': 0.75}
NOTE = {
    'c1a': '1 268.60–270.88 さらさら①｜題字と同じ画角、ごくゆっくり 3% 寄る',
    'c1b': '1 270.6｜最初の色が一つ（足もとの奥、灰の字が色に）',
    'c2': '2 270.88–272.65 さらさら②｜斜め後ろ肩ごし、上がりつつ左回り',
    'c3a': '3 272.65–276.18 さらさら③｜真横、手は色を背にした影',
    'c3b': '3 零れ 274.41 で落ちる字を追い下へ振る｜ど 275.29 で色に',
    'c4a': '4 276.18–280.29 彩りが｜小さい全身の影、色と一緒にあおり上げ',
    'c4b': '4 278.5 刹那の｜色の頂点（あおり上げの終わり）',
    'c5a': '5 280.29–283.8 舞う｜鼻から鎖骨、ほぼ止め 3% 寄り。閉じた口',
    'c5b': '5 282.5｜口角（281.2–282.2 で上がる、弱 S1）',
    'h1': '渡し 283.6｜色が褪せはじめ灰に戻って落ちる。口角そのまま',
    'h2': "渡し 285.5 ふたつ｜題字の画角、灰の字が手に落ちて抜ける",
}

def main():
    chk = {}
    def rec(job, sid, pj, size=(W, H)):
        g = pj.get('gaze') or {}
        chk[f'{job}:{sid}'] = dict(hand_px=round(float(handpx(pj, size)), 1), eyes_in_frame=eyes_in(pj), camL=g.get('camL'), camR=g.get('camR'))
        return chk[f'{job}:{sid}']
    C = {}
    for sid in ['p_title', 'c1a', 'c1b', 'c2', 'c3a', 'c3b', 'c4a', 'c4b', 'c5a', 'c5b', 'h1', 'h2']:
        im, S, pj = compose('main', sid, light=LIGHT.get(sid, 0), shadow=SHADOW.get(sid, 0)); C[sid] = (im, S, pj); rec('main', sid, pj)
    href = chk['main:p_title']['hand_px']
    for k in chk: chk[k]['hand_vs_title'] = round(chk[k]['hand_px'] / href, 2)
    clip()
    # 1 題字と 1 カット目
    ti = Image.open('out/keep/2026-11-08/sc_c2/f_0157.png').convert('RGBA').resize((W, H), Image.LANCZOS)
    tb = Image.new('RGBA', (W, H), (16, 16, 24, 255)); tb.alpha_composite(ti)
    board('1_title_vs_cut1.jpg', '1 題字（33 秒）と 3S の 1 カット目（同じ画角）',
          '左＝題字の素材（すくう手 sc_c2、字と霞なし）／中＝3S 269.5（3D の灰の世界）／右＝270.6 最初の色が一つ。体は IK で解き直した同じ形。空・地は仮（2D）',
          [(tb.convert('RGB'), '題字 33.0（素材の 1 コマ）'), (C['c1a'][0], '3S 269.5 灰の世界'), (C['c1b'][0], '3S 270.6 最初の色が一つ')], cols=3)
    # 2 5 カットの絵コンテ（sarasara_board）
    it = [(C[k][0], NOTE[k]) for k in ('c1a', 'c1b', 'c2', 'c3a', 'c3b', 'c4a', 'c4b', 'c5a', 'c5b')]
    board('sarasara_board.jpg', '2 さらさら〜舞う 5 カット（りりせは題字のすくう手のまま止める、口パクなし）',
          '回る向きは一方向（正面→左肩の後ろ→右の真横→右前の低い遠く→右前の寄り）。切るのは句の頭だけ。空・地・色の光・逆光の影は仮（2D）、字と人物は 3D', it, cols=3)
    # 4 頂点
    board('4_peak_278.5.jpg', '4 頂点 278.5（4 カット目のあおり上げの終わり）', '色の量と彼女に当たる光。彼女は逆光の小さい全身（影と縁の光は仮 2D）',
          [(C['c4b'][0], NOTE['c4b']), (C['c4a'][0], NOTE['c4a'])], cols=2)
    # 7 渡し
    board('7_handoff.jpg', "7 1A' への渡し（Claude の案、作者に聞く）", '283.6 褪せはじめ（口角そのまま）／285.5 ふたつ（題字の画角に戻る）',
          [(C['h1'][0], NOTE['h1']), (C['h2'][0], NOTE['h2'])], cols=2)
    # 3 微笑みの組（480 実寸＋口の寄り）
    it = []; it2 = []
    for sid, var, lab in (('f5a', 'C0', '鼻から下 280.8 閉じた口'), ('f5b', 'S1', '鼻から下 282.5 口角 S1（弱）'), ('f5b', 'S2', '鼻から下 282.5 口角 S2'),
                          ('f5ea', 'C0', '目まで 280.8 閉じた口'), ('f5eb', 'S1', '目まで 282.5 口角 S1（弱）'), ('f5eb', 'S2', '目まで 282.5 口角 S2')):
        im, S, pj = compose('face', sid, var=var, light=LIGHT[sid]); r = rec('face', f'{sid}/{var}', pj)
        g = f"・目線 {r['camL']:.0f}°/{r['camR']:.0f}°" if r['eyes_in_frame'] and r['camL'] is not None else ''
        it.append((im, lab + g))
        big, _, pj2 = compose('face', sid, var=var, light=LIGHT[sid], size=(960, 540))
        it2.append((crop_mouth(big, pj2, (960, 540), cs=230), lab))
    board('3_smile_pairs.jpg', '3 微笑みの組（480 の実寸）：上＝鼻から下（本命）／下＝目まで見せる（比べる用）',
          '口角だけ（口上 0.45／口上 0.75＋にやり 0.18）。目・眉・頬は動かさない。歯は出さない。色の光は仮（2D）', it, cols=3)
    board('3_smile_mouth_crop.jpg', '3 口の寄り（960 から切り抜き、約 2.4 倍）', '左から 閉じた口／S1／S2。上＝鼻から下の画角、下＝目までの画角', it2, cols=3, cell=(230, 230))
    json.dump(chk, open(f'{OD}/checks.json', 'w'), ensure_ascii=False, indent=0)
    print(json.dumps(chk, ensure_ascii=False))

def clip():
    """§5-5 色の向き：人物なしの 2 秒（tools/s3v4_colour_clip.py の層＋仮の空）。0.3 秒おきの 3 コマの帯も"""
    import subprocess, sabi3_v4_stills as V
    src = 'out/work/sabi_conte/s3v4_clip'; dst = 'out/work/sabi_conte/s3v4_clip_comp'; os.makedirs(dst, exist_ok=True)
    c = V.CAM['c4b']; fw = np.array(c['tgt']) - np.array(c['pos']); fw = fw / np.linalg.norm(fw)
    cam = dict(fwd=list(fw), lens=c['lens']); fs = sorted(f for f in os.listdir(src) if f.startswith('f_')); outs = []
    for i, f in enumerate(fs):
        t = 277.0 + i / 24.0; im = Image.open(f'{src}/{f}').convert('RGBA')
        o = Image.alpha_composite(sky(t, cam), im).convert('RGB'); d = ImageDraw.Draw(o)
        d.text((6, 4), f'色の向き（人物なし）{t:.2f}　灰＝暗くまっすぐ下／色＝揺れて昇り遅くなる。空は仮', font=fS, fill=(235, 235, 240))
        o.save(f'{dst}/f_{i:03d}.png'); outs.append(o)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', '24', '-i', f'{dst}/f_%03d.png', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
                    f'{OD}/5_colour_direction.mp4'], check=True)
    board('5_colour_direction_strip.jpg', '5 色の向き：0.3 秒おきの 3 コマ（277.0／277.3／277.6、人物なし）', '同じ字を追うと、色は上へ揺れながら昇り、灰はまっすぐ下へ。動画 5_colour_direction.mp4（2 秒）',
          [(outs[k], f'{277.0 + k / 24:.2f}') for k in (0, 7, 14)], cols=3)

if __name__ == '__main__':
    main()
