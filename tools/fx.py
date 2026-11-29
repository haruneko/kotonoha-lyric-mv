#!/usr/bin/env python3
"""エフェクト（撮影処理）ポストパス。ffmpeg だけで動く（numpy/PIL 不要）。

レンダー済みの PNG / 連番 / mp4 に「3DCG 感を消す」処理をかける。Blender の再レンダーは不要。

使い方:
  python3 tools/fx.py apply <in> <out> <chain> [--set key=val ...]
      chain はプリセット名を + でつなぐ（左から順に適用）。例: satsuei+paper+vig
      in: 画像 / 動画 / 連番パターン（frame_%04d.png）。out: .png / .mp4 / 連番パターン
  python3 tools/fx.py sheet <in.png> <out.png> <chain1,chain2,...> [--cols 3] [--set ...]
      元画像（orig）と各チェーンを並べ、ラベル付きの比較シートを作る
  python3 tools/fx.py list

プリセットは PRESETS を参照。数値は 1080p 基準で、入力の高さに合わせて自動でスケールする。
"""
import math, os, subprocess, sys, json, tempfile, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FXDIR = os.path.join(ROOT, 'assets', 'fx')
CACHE = os.path.join(ROOT, 'build', 'fx_cache')
FONT = os.environ['LM_FONT_LABEL']

# ---------------------------------------------------------------- 調整値（--set key=val で上書き可）
P = dict(
    # 撮影処理
    diff_sigma=16, diff_op=0.28,           # ディフュージョン：ぼかし半径(px@1080) と スクリーン合成の不透明度
    glow_thr=225, glow_s1=6, glow_s2=30, glow_op=0.8,   # 透過光：輝度しきい値(0-255) とにじみ半径2段
    glow_tint='0.80:0.90:1.0',             # 透過光の色（R:G:B 乗数）。白い字なら薄い水色寄り
    para_op=0.45,                          # パラ（グラデーション）の強さ
    para_light='0.55,0.62,0.85',           # パラ上（入射光側）の色 0-1
    para_dark='0.35,0.38,0.62',            # パラ下（乗算）の色 0-1。1 で効果なし
    # 紙・粒子
    paper='paper001', paper_op=0.22, grain=7,
    # トーン（網点）
    tone_period=8, tone_shade=0.55, tone_lift=30,
    # グラデーションマップ
    gmap_op=0.6,
    pal='kotonoha',                        # 限定パレット名（kotonoha=16色、navy=暖色なし8色）
    # 色収差・周辺減光
    ca=0.004, vig=0.55,
    # 線（輪郭の太らせ）
    ink_thr=60, ink_px=1, ink_op=0.8, ink_keep=150,
    # 二コマ打ち＋線のゆらぎ
    boil_px=1.5, boil_scale=24,
    # 入射光（ライトリーク）
    leak_op=0.5,
)

def rgb(s): return [float(v) for v in s.split(',')]

# ---------------------------------------------------------------- 補助画像（純 Python で PGM/PPM を書く、キャッシュ）
def _write_pnm(path, w, h, rows, ch):
    with open(path, 'wb') as f:
        f.write(b'P%d\n%d %d\n255\n' % (6 if ch == 3 else 5, w, h))
        for r in rows: f.write(bytes(r))

def _cached(name, gen):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name)
    if not os.path.exists(p): gen(p)
    return p

def tone_pattern(W, H, period):
    """45度に傾いた網点のしきい値マップ（グレー）。周期 period px"""
    q = max(3, int(round(period)))
    def gen(p):
        ca = [math.cos(2 * math.pi * i / q) for i in range(W + H + 2)]
        rows = []
        for y in range(H):
            rows.append([int(127.5 + 63.0 * (ca[x + y] + ca[x - y + H])) for x in range(W)])
        _write_pnm(p, W, H, rows, 1)
    return _cached(f'tone_{W}x{H}_{q}.pgm', gen)

def para_maps(lc, dc):
    """パラ用：上=スクリーン（入射光側、左上から）／下=乗算。低解像度で作り、ffmpeg で拡大"""
    w, h = 320, 180
    def gen_l(p):
        rows = []
        for y in range(h):
            r = []
            for x in range(w):
                d = math.hypot((x + 60) / w, (y + 40) / h * 0.75) / 1.1
                f = max(0.0, 1 - d) ** 1.6
                r += [int(255 * c * f) for c in lc]
            rows.append(r)
        _write_pnm(p, w, h, rows, 3)
    def gen_d(p):
        rows = []
        for y in range(h):
            t = min(1.0, max(0.0, (y / h - 0.45) / 0.55)); t = t * t * (3 - 2 * t)
            rows.append([int(255 * (1 - (1 - c) * t)) for x in range(w) for c in dc])
        _write_pnm(p, w, h, rows, 3)
    key = '_'.join('%.2f' % c for c in lc + dc)
    return _cached(f'paraL_{key}.ppm', gen_l), _cached(f'paraD_{key}.ppm', gen_d)

def leak_map():
    """右上から差し込む入射光（ライトリーク）。水色〜白、少しだけ暖色を混ぜる"""
    w, h = 320, 180
    def gen(p):
        rows = []
        for y in range(h):
            r = []
            for x in range(w):
                # 斜めの帯（光芒）＋右上の円
                u = (x - w * 0.95) / w; v = (y + h * 0.15) / h
                d = math.hypot(u, v * 0.8)
                core = max(0.0, 1 - d / 0.75) ** 2.2
                band = max(0.0, 1 - abs((x / w) * 0.6 + (y / h) - 0.85) / 0.12) * max(0, 1 - d)
                f = min(1.0, core + 0.35 * band)
                r += [int(255 * f * c) for c in (0.95, 0.90, 0.98)]
            rows.append(r)
        _write_pnm(p, w, h, rows, 3)
    return _cached('leak_v1.ppm', gen)

def palette_img(name):
    """限定パレット（16x16 = 256 マス。色を繰り返して埋める）"""
    pals = {
        # 紺の空間／白い字（無彩の灰白）／りりせ（肌・水色・白服・金）を想定した 16 色
        'kotonoha': ['0a0c1e', '141a36', '252c55', '3c4478', '6670a6', '9aa0cf', 'cfd2ee', 'f6f5fb',
                     'b9bdd0', 'e3e3ea', 'f8e2d6', 'eebfae', 'c98e8c', '8fb4d9', '4f6f9e', 'd9b25a'],
        # Aメロ用：暖色なし（字の側面が肌色に化けない）8 色
        'navy': ['080a1a', '11162e', '1d2447', '2f3866', '4c5690', '7a83b8', 'b3b8dc', 'eceef8'],
    }
    cols = pals[name]
    def gen(p):
        flat = []
        for i in range(256):
            c = cols[i % len(cols)]; flat += [int(c[j:j + 2], 16) for j in (0, 2, 4)]
        _write_pnm(p, 16, 16, [flat[i * 48:(i + 1) * 48] for i in range(16)], 3)
    return _cached(f'pal_{name}.ppm', gen)

# ---------------------------------------------------------------- プリセット
class Ctx:
    def __init__(s, W, H, dur, is_video):
        s.W, s.H, s.k, s.dur, s.video = W, H, H / 1080.0, dur, is_video
        s.inputs = []; s.n = 0
    def lab(s):
        s.n += 1; return f'v{s.n}'
    def still(s, path, scale=True):
        """静止画を追加入力（動画なら尺分ループ）。画面サイズに合わせ gbrp で返す"""
        s.inputs.append(path); i = len(s.inputs)
        l = s.lab(); return f'[{i}:v]scale={s.W}:{s.H}:flags=bicubic,format=gbrp[{l}];', l
    def px(s, v): return max(0.5, v * s.k)

def f_diffusion(c, a):
    """ディフュージョン：ぼかしたコピーをスクリーンで薄く重ねる（フォギー）"""
    x, y, o = c.lab(), c.lab(), c.lab()
    return (f'[{a}]split[{x}][{y}];[{y}]gblur=sigma={c.px(P["diff_sigma"])}[{y}_b];'
            f'[{x}][{y}_b]blend=all_mode=screen:all_opacity={P["diff_op"]}[{o}];'), o

def f_glow(c, a):
    """透過光（T光）：明るい所だけ抜き出して2段ににじませ、スクリーン。白い字・光る字向け"""
    x, y, o = c.lab(), c.lab(), c.lab(); t = P['glow_thr']
    tr, tg, tb = P['glow_tint'].split(':')
    # 光源マスク：min(R,G,B)。肌（B が低い）は光らせず、白に近い所だけを抜く
    return (f'[{a}]split[{x}][{y}];[{y}]extractplanes=r+g+b[{y}_r][{y}_g][{y}_bb];'
            f'[{y}_r][{y}_g]blend=all_mode=darken[{y}_rg];[{y}_rg][{y}_bb]blend=all_mode=darken,format=gray,'
            f'lut=c0=\'clip((val-{t})*255/(255-{t}),0,255)\':c1=\'clip((val-{t})*255/(255-{t}),0,255)\':c2=\'clip((val-{t})*255/(255-{t}),0,255)\',format=gbrp,'
            f'colorchannelmixer=rr={tr}:gg={tg}:bb={tb},split[{y}_1][{y}_2];'
            f'[{y}_1]gblur=sigma={c.px(P["glow_s1"])}[{y}_a];[{y}_2]gblur=sigma={c.px(P["glow_s2"])},'
            f'lutrgb=r=\'min(val*1.6,255)\':g=\'min(val*1.6,255)\':b=\'min(val*1.6,255)\'[{y}_b];'
            f'[{y}_a][{y}_b]blend=all_mode=screen[{y}_c];'
            f'[{x}][{y}_c]blend=all_mode=screen:all_opacity={P["glow_op"]}[{o}];'), o

def f_para(c, a):
    """パラ：左上からの明るいグラデーション（スクリーン）＋下側を紺で乗算"""
    pl, pd = para_maps(rgb(P['para_light']), rgb(P['para_dark']))
    s1, l1 = c.still(pl); s2, l2 = c.still(pd); m, o = c.lab(), c.lab()
    return (s1 + s2 + f'[{a}][{l1}]blend=all_mode=screen:all_opacity={P["para_op"]}:shortest=1[{m}];'
            f'[{m}][{l2}]blend=all_mode=multiply:all_opacity={P["para_op"]}:shortest=1[{o}];'), o

def f_satsuei(c, a):
    """撮影処理セット：ディフュージョン → 透過光 → パラ → 軽い周辺減光"""
    s1, a = f_diffusion(c, a); s2, a = f_glow(c, a); s3, a = f_para(c, a)
    o = c.lab()
    return s1 + s2 + s3 + f'[{a}]vignette=angle=PI/6,format=gbrp[{o}];', o

def f_grain(c, a):
    """フィルムグレイン（輝度のみ・毎フレーム変化）"""
    o = c.lab()
    return f'[{a}]format=yuv444p,noise=c0s={P["grain"]}:c0f=t+u,format=gbrp[{o}];', o

def f_paper(c, a):
    """紙の凹凸（ambientCG Paper の高さマップ）をリニアライト的に足す＋グレイン。黒を少し持ち上げる"""
    s1, t = c.still(os.path.join(FXDIR, P['paper'] + '_height_1080.png'))
    m, o = c.lab(), c.lab(); op = P['paper_op']
    sg, g = f_grain(c, m)
    return (s1 + f'[{a}][{t}]blend=all_expr=\'clip(A+(B-140)*{op}*(0.6+A/255),0,255)\':shortest=1,'
            f'lutrgb=r=\'8+val*0.97\':g=\'8+val*0.97\':b=\'14+val*0.94\'[{m}];' + sg), g

def f_tone(c, a):
    """スクリーントーン：輝度と網点しきい値を比べ、暗部〜中間に網点の陰を乗算"""
    pat = tone_pattern(c.W, c.H, P['tone_period'] * c.k)
    s1, t = c.still(pat)
    x, y, m, o = c.lab(), c.lab(), c.lab(), c.lab()
    sh = P['tone_shade']; lift = P['tone_lift']
    return (s1 + f'[{a}]split[{x}][{y}];'
            f'[{y}]format=gray,lut=c0=\'{lift}+val*{(255 - lift) / 255:.3f}\':c1=\'{lift}+val*{(255 - lift) / 255:.3f}\':c2=\'{lift}+val*{(255 - lift) / 255:.3f}\'[{y}_g];[{t}]format=gray[{t}_g];'
            f'[{y}_g][{t}_g]blend=all_expr=\'clip((A-B)*4+128,0,255)\':shortest=1,'
            f'lut=c0=\'{255 * sh:.0f}+val*{1 - sh:.3f}\':c1=\'{255 * sh:.0f}+val*{1 - sh:.3f}\':c2=\'{255 * sh:.0f}+val*{1 - sh:.3f}\',format=gbrp[{m}];'
            f'[{x}][{m}]blend=all_mode=multiply[{o}];'), o

def f_gmap(c, a):
    """グラデーションマップ：輝度 → 紺→藍→薄紫→白 の 4 点ランプ、元画像と混ぜる"""
    x, y, o = c.lab(), c.lab(), c.lab(); op = P['gmap_op']
    return (f'[{a}]split[{x}][{y}];[{y}]format=gray,format=gbrp,'
            f'curves=r=\'0/0.04 0.35/0.17 0.7/0.60 1/1\':g=\'0/0.05 0.35/0.20 0.7/0.60 1/0.98\':'
            f'b=\'0/0.13 0.35/0.42 0.7/0.86 1/0.97\'[{y}_m];'
            f'[{x}][{y}_m]blend=all_expr=\'A*{1 - op}+B*{op}\'[{o}];'), o

def _pal(c, a, dither):
    s1, p = c.still(palette_img(P['pal']), scale=False)
    s1 = s1.replace(f'scale={c.W}:{c.H}:flags=bicubic,format=gbrp', 'format=rgb24')
    o = c.lab(); b = c.lab()
    return (s1 + f'[{a}]smartblur=lr=1.5:ls=-0.0:lt=0,format=rgb24[{b}];'
            f'[{b}][{p}]paletteuse=dither={dither}:diff_mode=none,format=gbrp[{o}];'), o

def f_poster(c, a):
    """限定パレット（16 色・ディザなし）＝ポスタリゼーション"""
    return _pal(c, a, 'none')

def f_dither(c, a):
    """限定パレット＋ベイヤーディザ（レトロ／ドット絵寄り）"""
    return _pal(c, a, 'bayer:bayer_scale=3')

def f_ca(c, a):
    """色収差：R を拡大・B を縮小方向にずらす（中心から放射状）"""
    W, H = c.W, c.H; s = P['ca']
    r, g, b, o = c.lab(), c.lab(), c.lab(), c.lab()
    W2 = int(W * (1 + 2 * s)) // 2 * 2; H2 = int(H * (1 + 2 * s)) // 2 * 2
    W1 = int(W * (1 + s)) // 2 * 2; H1 = int(H * (1 + s)) // 2 * 2
    return (f'[{a}]extractplanes=r+g+b[{r}][{g}][{b}];'
            f'[{r}]scale={W2}:{H2},crop={W}:{H},setsar=1[{r}_s];[{g}]scale={W1}:{H1},crop={W}:{H},setsar=1[{g}_s];'
            f'[{g}_s][{b}][{r}_s]mergeplanes=0x001020:gbrp[{o}];'), o

def f_vig(c, a):
    """周辺減光"""
    o = c.lab()
    return f'[{a}]vignette=angle={P["vig"]:.3f},format=gbrp[{o}];', o

def f_cavig(c, a):
    """色収差＋周辺減光"""
    s1, a = f_ca(c, a); s2, a = f_vig(c, a); return s1 + s2, a

def f_ink(c, a):
    """輪郭の太らせ：輝度エッジを抜いて膨張し、暗い線として乗算（紺寄りの黒）"""
    x, y, o = c.lab(), c.lab(), c.lab(); t = P['ink_thr']; op = P['ink_op']
    dil = ','.join(['dilation'] * max(1, int(round(P['ink_px'] * c.k * 2))))
    # 明るい面（白い字・白服の内側）には線を載せない：輝度 > ink_keep の所はマスクで抜く
    return (f'[{a}]split[{x}][{y}];[{y}]format=gray,split[{y}_e][{y}_k];'
            f'[{y}_e]sobel,lut=c0=\'if(gt(val,{t}),255,0)\':c1=\'if(gt(val,{t}),255,0)\':c2=\'if(gt(val,{t}),255,0)\',{dil},gblur=sigma=0.7[{y}_l];'
            f'[{y}_k]lut=c0=\'if(gt(val,{P["ink_keep"]}),0,255)\':c1=\'if(gt(val,{P["ink_keep"]}),0,255)\':c2=\'if(gt(val,{P["ink_keep"]}),0,255)\'[{y}_kk];'
            f'[{y}_l][{y}_kk]blend=all_expr=\'A*B/255\',format=gbrp,'
            f'lutrgb=r=\'255-val*{op}\':g=\'255-val*{op*0.97:.3f}\':b=\'255-val*{op*0.85:.3f}\'[{y}_m];'
            f'[{x}][{y}_m]blend=all_mode=multiply[{o}];'), o

def f_twos(c, a):
    """二コマ打ち（24fps で 2 フレームずつ保持）"""
    o = c.lab()
    return f'[{a}]fps=12,fps=24[{o}];', o

def f_boil(c, a):
    """二コマ打ち＋ラインボイル：2 フレームごとに変わる低周波ノイズで ±boil_px 画素だけ揺らす"""
    W, H = c.W, c.H; amp = P['boil_px'] * c.k; sc = P['boil_scale']
    w, h = max(8, W // sc), max(8, H // sc)
    x, y, o = c.lab(), c.lab(), c.lab()
    # ノイズ源は 12fps。小さく作って拡大＝低周波。値 128±amp
    def nz(l, seed):
        return (f'nullsrc=s={w}x{h}:r=12:d={c.dur + 0.5:.2f},format=gray,geq=lum=\'128+{amp:.2f}*2*(random({seed})-0.5)\','
                f'scale={W}:{H}:flags=bicubic,format=gbrp[{l}];')
    return (nz(x, 1) + nz(y, 2) +
            f'[{a}]fps=12[{a}_h];[{a}_h][{x}][{y}]displace=edge=smear,fps=24[{o}];'), o

def f_leak(c, a):
    """入射光／ライトリーク：右上から差す光をスクリーン"""
    s1, t = c.still(leak_map()); o = c.lab()
    return s1 + f'[{a}][{t}]blend=all_mode=screen:all_opacity={P["leak_op"]}:shortest=1[{o}];', o

def _combo(chain, **over):
    """複数プリセットを一時的なパラメータ上書き付きでつなぐ"""
    def f(c, a):
        keep = {k: P[k] for k in over}; P.update(over); out = ''
        for n in chain.split('+'):
            sn, a = PRESETS[n](c, a); b = c.lab(); out += sn + f'[{a}]format=gbrp[{b}];'; a = b
        P.update(keep); return out, a
    return f

# 推奨の組み合わせ（区間ごと）。docs/research_fx.md §5 を参照
f_dry = _combo('gmap+paper+vig', gmap_op=0.25, vig=0.45)
f_dry.__doc__ = "推奨・Aメロ（乾いた紺）：弱グラデーションマップ＋紙＋グレイン＋周辺減光。ディフュージョンは使わない"
f_illust = _combo('satsuei+gmap+paper', gmap_op=0.25)
f_illust.__doc__ = "推奨・りりせ／山（22〜30s）：撮影処理＋弱グラデーションマップ＋紙"
f_kira = _combo('satsuei+leak+paper', glow_thr=210, glow_op=1.0, glow_s2=45, diff_op=0.32, leak_op=0.4, paper_op=0.15)
f_kira.__doc__ = "推奨・白く光る字の決め（つまむ一字・題字）：強い透過光＋入射光＋撮影処理＋薄い紙"

PRESETS = dict(diffusion=f_diffusion, glow=f_glow, para=f_para, satsuei=f_satsuei, grain=f_grain,
               paper=f_paper, tone=f_tone, gmap=f_gmap, poster=f_poster, dither=f_dither, ca=f_ca,
               vig=f_vig, cavig=f_cavig, ink=f_ink, twos=f_twos, boil=f_boil, leak=f_leak,
               illust=f_illust, dry=f_dry, kira=f_kira)
LABELS = dict(orig='元画像', diffusion='ディフュージョン', glow='透過光', para='パラ',
              satsuei='撮影処理（ディフュ＋透過光＋パラ）', grain='グレイン', paper='紙＋グレイン',
              tone='スクリーントーン', gmap='グラデーションマップ', poster='限定パレット',
              dither='限定パレット＋ディザ', ca='色収差', vig='周辺減光', cavig='色収差＋周辺減光',
              ink='輪郭線の太らせ', twos='二コマ打ち', boil='二コマ＋線ゆらぎ', leak='入射光',
              illust='推奨B：撮影＋紙＋弱グラマ', dry='推奨A：乾いた紺（紙＋弱グラマ）',
              kira='推奨C：決めの光（強透過光＋入射光）')

# ---------------------------------------------------------------- 実行
def probe(path):
    if '%' in path:
        import glob, re
        first = sorted(glob.glob(re.sub(r'%0?\d*d', '*', path)))[0]
        w, h = probe(first)[:2]
        n = len(glob.glob(re.sub(r'%0?\d*d', '*', path)))
        return w, h, n / 24.0, True
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height,nb_frames:format=duration', '-of', 'json', path],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out); s = d['streams'][0]
    dur = float(d.get('format', {}).get('duration', 0) or 0)
    video = os.path.splitext(path)[1].lower() not in ('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff')
    return s['width'], s['height'], dur, video

def build(chain, W, H, dur, video):
    c = Ctx(W, H, dur, video)
    g = '[0:v]format=gbrp[v0];'; a = 'v0'
    for name in [n for n in chain.split('+') if n and n != 'orig']:
        s, a = PRESETS[name](c, a); g += s
        b = c.lab(); g += f'[{a}]format=gbrp[{b}];'; a = b   # プリセット間は必ず gbrp に揃える
    return c, g + f'[{a}]null[out]'

def apply(inp, out, chain):
    W, H, dur, video = probe(inp)
    c, g = build(chain, W, H, dur, video)
    cmd = ['ffmpeg', '-v', 'error', '-y']
    cmd += (['-framerate', '24'] if '%' in inp else []) + ['-i', inp]
    for p in c.inputs:
        cmd += (['-loop', '1', '-t', '%.3f' % (dur + 1), '-framerate', '24'] if video else []) + ['-i', p]
    cmd += ['-filter_complex', g, '-map', '[out]']
    if out.lower().endswith('.mp4'):
        cmd += ['-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', '24']
        if video and '%' not in inp: cmd += ['-map', '0:a?', '-c:a', 'copy']
    else:
        cmd += ['-pix_fmt', 'rgb24'] + ([] if video else ['-frames:v', '1'])
    r = subprocess.run(cmd + [out])
    if r.returncode: print('FILTER:', g, file=sys.stderr); sys.exit(r.returncode)

def sheet(inp, out, chains, cols):
    W, H, _, _ = probe(inp)
    tmp = tempfile.mkdtemp(prefix='fxsheet_')
    try:
        tiles = []
        for i, ch in enumerate(chains):
            p = os.path.join(tmp, f't{i}.png')
            if ch == 'orig': shutil.copy(inp, p)
            else: apply(inp, p, ch)
            tiles.append((p, '＋'.join(LABELS.get(n, n) for n in ch.split('+'))))
        rows = (len(tiles) + cols - 1) // cols
        cmd = ['ffmpeg', '-v', 'error', '-y']
        for p, _ in tiles: cmd += ['-i', p]
        fs = max(14, H // 20)
        g = ''
        for i, (_, lab) in enumerate(tiles):
            lab = lab.replace(':', '\\:').replace("'", '')
            g += (f'[{i}:v]format=rgb24,drawtext=fontfile={FONT}:text=\'{lab}\':fontsize={fs}:'
                  f'fontcolor=white:box=1:boxcolor=black@0.6:boxborderw={fs // 3}:x={fs // 2}:y=h-th-{fs}[t{i}];')
        n = len(tiles)
        for j in range(n, rows * cols):   # 空きマス
            g += f'color=c=0x202020:s={W}x{H}:d=1,format=rgb24[t{j}];'
        lay = '|'.join(f'{(j % cols) * W}_{(j // cols) * H}' for j in range(rows * cols))
        g += ''.join(f'[t{j}]' for j in range(rows * cols)) + f'xstack=inputs={rows * cols}:layout={lay}[out]'
        subprocess.run(cmd + ['-filter_complex', g, '-map', '[out]', '-frames:v', '1', out], check=True)
    finally:
        shutil.rmtree(tmp)

def main(argv):
    if not argv or argv[0] in ('-h', '--help'): print(__doc__); return
    sets = [argv[i + 1] for i, x in enumerate(argv) if x == '--set']
    for s in sets:
        k, v = s.split('=', 1)
        P[k] = type(P[k])(v) if not isinstance(P[k], str) else v
    cols = int(argv[argv.index('--cols') + 1]) if '--cols' in argv else 3
    if argv[0] == 'list':
        for k, f in PRESETS.items(): print(f'{k:10s} {LABELS[k]:24s} {f.__doc__.strip().splitlines()[0]}')
    elif argv[0] == 'apply': apply(argv[1], argv[2], argv[3])
    elif argv[0] == 'sheet': sheet(argv[1], argv[2], argv[3].split(','), cols)
    else: print(__doc__)

if __name__ == '__main__':
    main(sys.argv[1:])
