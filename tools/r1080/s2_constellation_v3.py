"""[2S 星座 v3 11-27] 言葉の星座：先に星座の絵（星の並び）を作り、星座 1 つに言の葉 1 つを当てる。v1・v2 は変えない（設計の見本用）。
作者 11-27（v2 を見て）「星座一つに文章と言うか言の葉を当てて欲しい。先に星座らしい絵を作ってから、そこに言葉を配置するようにして。…横に並んだ星座がいくつあるか教えてくれよ」
  - 星座の絵 FIGS：星 5〜8 個の不規則な並び（W・凧・柄杓・長い柄杓・蠍の鉤・獅子の鎌）。星は読む順の折れ線（path）に並び、形を閉じる線（ex）を足すことがある。
  - 1 つの星座＝1 つの言の葉（前の曲・この曲の句、単独で意味が通るもの）。字の数＝星の数。字は読む順に星の上（折れ線をたどると読める）。
  - 星は字の形の小さな星（今の灯った端の字と同じ大きさ・にじみ・色＋星の点）。灯る前は薄い灰の字と小さな点（星座の形は見えている）。明るさは星ごとに違う。
  - 灯り方：そのカットで歌う音（build/lines.json の単位）に、星を折れ線の順に割り振る（長い音ほど多く、1 つの音で 1〜3 個、0.12 秒おき）。灯った星と前の星の間に線が走る（draw_threads と同じ）。
  - 1 カットに星座 1 つ（カット 7 は 2 つ）。前のカットからは持ち越さない（どのカットも頭の音で灯り始める）。奥の灰の言葉は置かない（空の字の星がある）。
  - 避ける所：人物と顔（keep）、歌詞の行の箱、口の高さの視線の先、天の川の帯（端の字なしの画の細かい明暗）。線も顔・歌詞・人物を通らない。描く字 13 px 以上（960）。"""
import math, os, random, sys
ROOT = os.environ['LM_ROOT']
sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import numpy as np

# 星座の絵：pts は読む順（x 0〜1、y は下向き）、ex は形を閉じる線（path の番号の組）
FIGS = {
    'W5': dict(name='W（カシオペヤふう）', pts=[(0.0, 0.15), (0.22, 0.62), (0.47, 0.30), (0.71, 0.80), (1.0, 0.20)], ex=[]),
    'kite6': dict(name='凧と尾', pts=[(0.0, 0.55), (0.16, 0.92), (0.40, 0.60), (0.72, 0.10), (1.0, 0.45), (0.70, 0.85)], ex=[(5, 2)]),
    'dipper7': dict(name='柄杓', pts=[(0.0, 0.16), (0.17, 0.0), (0.33, 0.14), (0.50, 0.42), (0.55, 0.88), (0.92, 0.96), (0.99, 0.52)], ex=[(6, 3)]),
    'dipper8': dict(name='長い柄杓', pts=[(0.0, 0.30), (0.12, 0.06), (0.27, 0.0), (0.40, 0.20), (0.52, 0.43), (0.56, 0.88), (0.93, 0.95), (0.99, 0.52)], ex=[(7, 4)]),
    'scorp8': dict(name='蠍の鉤', pts=[(0.0, 0.35), (0.12, 0.05), (0.28, 0.0), (0.38, 0.30), (0.36, 0.62), (0.52, 0.92), (0.76, 0.86), (0.90, 0.60)], ex=[]),
    'sickle8': dict(name='獅子の鎌', pts=[(0.06, 0.58), (0.0, 0.28), (0.16, 0.06), (0.36, 0.12), (0.43, 0.40), (0.63, 0.56), (0.86, 0.44), (1.0, 0.72)], ex=[(4, 0)]),
}
# カットごとの星座：(言の葉, 出典, 絵)
CUT_CONST = {
    1: [('ららららら', 'この曲 2B', 'W5')],
    2: [('ららららららら', '曲D', 'dipper7')],
    3: [('らららららら', '曲C', 'kite6')],
    4: [('らららららららら', '曲D', 'scorp8')],
    5: [('らららららららら', '曲G', 'dipper8')],
    6: [('らららららららら', 'この曲 2A', 'sickle8')],
    7: [('ららららららら', '曲I', 'dipper7'), ('ららららら', '曲F', 'W5')],
}
MIN_PX = 13.0

def figure_points(fig, cx, cy, wpx, rot, flip):
    """絵の星を画の位置へ（幅 wpx、回し rot、上下の返し flip）。左から右へ読む向きは保つ"""
    P = FIGS[fig]['pts']; out = []
    for x, y in P:
        y = (1 - y) if flip else y
        u, v = (x - 0.5) * wpx, (y - 0.45) * wpx * 0.62
        out.append((cx + u * math.cos(rot) - v * math.sin(rot), cy + u * math.sin(rot) + v * math.cos(rot)))
    return out

def busy_map(D, cn, W, H):
    from PIL import Image, ImageFilter
    a, b = next((c[1], c[2]) for c in D.CUTS if c[0] == cn)
    df = D.draw_field; D.draw_field = lambda *q, **k: None
    try: im = D.frame(D.tf(D.fo((a + b) / 2))).convert('L')
    finally: D.draw_field = df
    A = np.asarray(im, np.float32); Bb = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), np.float32)
    return np.asarray(Image.fromarray(np.clip(np.abs(A - Bb) * 4, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(10)), np.float32)

def build(D, log=print):
    from s2r_common import kp
    W, H = D.W, D.H
    for X in (D.FIELD, D.LIT, D.EVENTS, D.INHERIT, D.SEEDS): X.clear()
    units = [(ts, te, tx) for ts, te, tx in D.sung() if ts < 224.2]
    report = {}; ncol = 0
    for cn, a, b in D.CUTS:
        ci = D.cut_info(cn); keep = ci['keep']; face = ci['facenp']; busy = busy_map(D, cn, W, H)
        rng = random.Random(9300 + cn * 71)
        sink = D.gpos(dict(x=0.0, y=0.0, li=1), cn, b)[1] - D.gpos(dict(x=0.0, y=0.0, li=1), cn, a)[1]
        r = D.S.rec((a + b) / 2); mouth = D.P2(r, 'mouth') if r and 'mouth' in r else None; fc = D.FACING[cn]
        thr = 0.5 if cn == 7 else 0.7
        SLM = None
        if cn in (1, 3):      # 叩きつけの字（抗え！・らららら！）の着地の所も避ける
            from PIL import ImageFilter
            sl, _ = D.slam('text', (199.9, 206.9)[cn == 3])
            if sl is not None: SLM = np.asarray(sl.split()[3].point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(D.kodd(41)))) > 0
        def bad(px, py, rr):
            if not (MG[0] + rr < px < W - MG[0] - rr and MG[0] * 0.85 + rr < py < H - MG[0] * 0.85 - rr - sink): return True      # 星座の絵が画に収まる
            for yy in (py, py + sink):
                if keep[int(min(H - 1, yy)), int(px)] < thr: return True
            if D.lyr_fade(cn, px, py) < 0.95 or D.lyr_fade(cn, px, py + sink) < 0.95: return True
            if SLM is not None and SLM[int(py), int(px)]: return True
            if busy[int(py), int(px)] > (30 if cn != 7 else 70): return True      # カット 7 は帯が崩れて零れるので帯の縁まで許す
            if mouth and abs(py - mouth[1]) < kp(45) and 0 < (px - mouth[0]) * fc < kp(240): return True
            if cn == 7 and not (H * 0.05 < py < H * 0.90): return True      # カット 7 は振り上げで空が下へ流れる
            return False
        def seg_ok(p, q):
            for i in range(1, 10):
                x = p[0] + (q[0] - p[0]) * i / 10; y = p[1] + (q[1] - p[1]) * i / 10
                if face[int(y), int(x)] > 0.2 or keep[int(y), int(x)] < 0.45 or D.lyr_fade(cn, x, y) < 0.95: return False
                if SLM is not None and SLM[int(y), int(x)]: return False
            return True
        F = []; consts = []; MG = [kp(40)]
        for text, src, fig in CUT_CONST[cn]:
            assert len(text) == len(FIGS[fig]['pts']), (text, fig)
            best = None
            for tries in range(6000 if cn != 7 else 20000):
                MG[0] = kp(40) if tries < 0.6 * (6000 if cn != 7 else 20000) else kp(18)      # 置けなければ端の余白を詰める
                s = rng.randint(22, 27) * D.K; d = s * D.FK[1]
                wpx = kp((rng.uniform(240, 330) if tries < 3000 else rng.uniform(190, 260)) if cn != 7 else rng.uniform(130, 230)); rot = rng.gauss(0, 0.25); flip = rng.random() < 0.4
                cx, cy = rng.uniform(kp(80), W - kp(80)), rng.uniform(kp(60), H - kp(60))
                pts = figure_points(fig, cx, cy, wpx, rot, flip)
                if any(bad(x, y, d * 0.6) for x, y in pts): continue
                if any(math.hypot(x - g['x'], y - g['y']) < d * 2.6 for x, y in pts for g in F): continue
                if min(math.hypot(p[0] - q[0], p[1] - q[1]) for i, p in enumerate(pts) for q in pts[i + 1:]) < d * 1.9: continue      # 星（字）どうしが近すぎない
                edges = list(zip(range(len(pts) - 1), range(1, len(pts)))) + FIGS[fig]['ex']
                if not all(seg_ok(pts[i], pts[j]) for i, j in edges): continue
                best = (s, pts, edges, rot, flip, wpx); break
            if best is None: log('LOG const3 cut', cn, text, 'not placed', flush=True); continue
            s, pts, edges, rot, flip, wpx = best; cs = len(consts); g0 = len(F)
            mags = [1.0] + [rng.uniform(0.55, 1.0) for _ in pts[1:]]
            for i, ((x, y), ch) in enumerate(zip(pts, text)):
                F.append(dict(ch=ch, x=x, y=y, s=s * rng.uniform(0.95, 1.05), rot=rng.gauss(0, 5.0), li=1, ph=g0, gid=len(F), ck=g0, cs=cs, anc=g0, ci=i,
                              text=text, song=src, fig=fig, mag=mags[i], ex=[j for a_, j in edges if a_ == i and j != i + 1]))
            col = D.VOICE[ncol % 3]; ncol += 1
            consts.append(dict(text=text, src=src, fig=fig, col=col, g0=g0, n=len(pts), rot=round(rot, 2), flip=flip, w=round(wpx / D.K)))
        D.FIELD[cn] = F
        # 灯す：歌う音に星を折れ線の順に割り振る
        lit = D.LIT.setdefault(cn, {}); evs = D.EVENTS.setdefault(cn, [])
        us = [u for u in units if D.cut_at(u[0]) == cn]
        stars = [(c, i) for c in consts for i in range(c['n'])]
        if us and stars:
            du = [max(0.25, min(te - ts, 1.6)) for ts, te, _ in us]
            k = [1] * len(us) if len(stars) >= len(us) else [0] * len(us)
            rest = len(stars) - sum(k)
            while rest > 0:      # 長い音へ多く（1 つの音で 3 個まで）
                j = max(range(len(us)), key=lambda j: du[j] / (k[j] + 1) if k[j] < 3 else -1)
                if k[j] >= 3: break
                k[j] += 1; rest -= 1
            si = 0
            for (ts, te, _), kk in zip(us, k):
                for m in range(kk):
                    if si >= len(stars): break
                    c, i = stars[si]; si += 1; g = c['g0'] + i; t1 = ts + m * min(0.12, (te - ts) / max(1, kk))
                    lit[g] = (t1, c['col'])
                    path = [(g, t1)] if i == 0 else [(g - 1, t1 - 0.06), (g, t1)]
                    evs.append(dict(t=path[0][1], path=path, col=c['col']))
                    D.SEEDS.setdefault(cn, []).append((t1, F[g]['x'], F[g]['y'], c['col']))
        report[cn] = consts
        log('LOG const3 cut', cn, [(c['text'], c['fig'], c['w']) for c in consts], 'stars', len(stars), 'lit', len(lit), 'units', len(us), flush=True)
    return report

# ---------------------------------------------------------------- 描く
def draw_const(img, D, F, items, K, extra_stars=None):
    """items: [(g, x, y, a(灯り 0〜1 / None＝灯っていない), col, lf, w(白く光る 0〜1))]。星座の線は灯った星どうし（折れ線の隣と ex）"""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = img.size
    grey = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(grey)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); P = {}
    for g, x, y, a, col, lf, w in items:
        s_ = g['s'] * D.FK[1]; sx, sy = x - s_ * 0.62, y - s_ * 0.62
        if a is None:      # 灯る前：薄い灰の字と小さな点（形は見えている）
            D.paste_c(grey, D.glyph_tile(g['ch'], s_, (100, 108, 132) + (int(150 * lf * (0.7 + 0.3 * g['mag'])),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
            A = int(240 * lf * (0.6 + 0.4 * g['mag'])); r0 = (1.3 + 1.0 * g['mag']) * K; gd.ellipse([sx - r0, sy - r0, sx + r0, sy + r0], fill=(215, 226, 248, A)); continue
        m = 0.75 + 0.25 * g['mag']
        cc = D.mixc(col, (92, 100, 128), min(1.0, a * 1.25)); cc = D.mixc((246, 250, 255), cc, 0.55 * w)
        D.paste_c(lay, D.glyph_tile(g['ch'], s_ * (1.0 + 0.06 * a + 0.08 * w), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf * m),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
        if w > 0.01: D.paste_c(fl, D.glyph_tile(g['ch'], s_ * 1.1, col + (int(255 * w * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
        A = int(255 * min(1.0, 0.25 + 0.9 * a) * lf * m); r_ = (1.8 + 1.8 * g['mag']) * K
        sd.ellipse([sx - r_ * 2.2, sy - r_ * 2.2, sx + r_ * 2.2, sy + r_ * 2.2], fill=col + (A // 5,)); sd.ellipse([sx - r_, sy - r_, sx + r_, sy + r_], fill=(240, 248, 255, A))
        L_ = (4.0 + 7.0 * a * g['mag']) * K; sd.line([(sx - L_, sy), (sx + L_, sy)], fill=col + (A // 3,), width=max(1, int(round(K)))); sd.line([(sx, sy - L_), (sx, sy + L_)], fill=col + (A // 3,), width=max(1, int(round(K))))
        P[g['gid']] = (sx, sy, a * lf * (1 - w), col)
    U = {g['gid']: (x - g['s'] * D.FK[1] * 0.62, y - g['s'] * D.FK[1] * 0.62, lf, g) for g, x, y, a, col, lf, w in items if a is None}
    for gid, (xa, ya, lf, g) in U.items():      # 灯る前の星座の形：とても薄い線（星図の下書き）
        nb = [gid + 1] if gid + 1 < len(F) and F[gid + 1]['cs'] == g['cs'] else []
        nb += [g['anc'] + j for j in g.get('ex', [])]
        if gid - 1 >= 0 and F[gid - 1]['cs'] == g['cs'] and gid - 1 in P: nb.append(gid - 1)
        for o in nb:
            q = U.get(o) or (P[o] if o in P else None)
            if q: gd.line([(xa, ya), (q[0], q[1])], fill=(150, 175, 220, int(75 * lf)), width=max(1, int(round(K))))
    for g, x, y, a, col, lf, w in items:      # 線：折れ線の隣（gid+1、同じ星座）と形を閉じる線
        if g['gid'] not in P: continue
        nb = [g['gid'] + 1] if g['gid'] + 1 < len(F) and F[g['gid'] + 1]['cs'] == g['cs'] else []
        nb += [g['anc'] + j for j in g.get('ex', [])]
        for o in nb:
            if o in P:
                xa, ya, aa, c_ = P[g['gid']]; xb, yb, ab, _ = P[o]; k = min(aa, ab)
                if k > 0.04: sd.line([(xa, ya), (xb, yb)], fill=c_ + (int(150 * k),), width=max(1, int(round(K))))
    img.alpha_composite(grey.filter(ImageFilter.GaussianBlur(0.4 * K)))
    if extra_stars is not None: st.alpha_composite(extra_stars)
    gl = lay.filter(ImageFilter.GaussianBlur(2.0 * K)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
    img.alpha_composite(gl)
    f2 = fl.filter(ImageFilter.GaussianBlur(4.0 * K)); f2.putalpha(f2.split()[3].point(lambda v: min(255, int(v * 1.6)))); img.alpha_composite(f2)
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.7 * K))); img.alpha_composite(st); img.alpha_composite(lay)

def make_draw_field(D):
    from s2r_common import kp
    W, H = D.W, D.H
    def draw_field(img, t, cn, dy=0.0):
        F = D.field(cn); te = D.teff(t); its = []
        fade = 1.0
        if cn == 5: fade = 1 - 0.3 * D.ss((te - D.OPEN_T) / 0.8)
        for g in F:
            x, y = D.gpos(g, cn, te); y += dy
            if not (-kp(30) < x < W + kp(30) and -kp(30) < y < H + kp(30)): continue
            la = D.lit_a(cn, g['gid'], te); lf = D.lyr_fade(cn, x, y) * fade
            its.append((g, x, y, (la[0] if la and la[0] > 0.03 else None), (la[1] if la else None), lf, 0.0))
        draw_const(img, D, F, its, D.K)
    return draw_field

def figure_sheet(path):
    """星座の絵の候補（夜空の上に星と線だけ）"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    f = ImageFont.truetype(os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf', 20); W, H = 1440, 720
    img = Image.new('RGB', (W, H), (12, 15, 32)); rng = random.Random(5)
    d = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = rng.uniform(0, W), rng.uniform(0, H); v = int(rng.uniform(40, 120)); d.point((x, y), fill=(v, v, v + 20))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for k, (key, fg) in enumerate(FIGS.items()):
        cx, cy = 240 + (k % 3) * 480, 200 + (k // 3) * 340
        pts = figure_points(key, cx, cy, 300, 0.0, False)
        edges = list(zip(range(len(pts) - 1), range(1, len(pts)))) + fg['ex']
        for i, j in edges: ld.line([pts[i], pts[j]], fill=(150, 200, 255, 120), width=1)
        for i, (x, y) in enumerate(pts):
            m = 1.0 if i == 0 else rng.uniform(0.55, 1.0); r = 2.0 + 1.6 * m
            ld.ellipse([x - r, y - r, x + r, y + r], fill=(230, 240, 255, int(255 * m)))
            ld.text((x + 6, y + 4), str(i + 1), fill=(140, 150, 180, 160), font=ImageFont.truetype(os.environ['LM_FONT_DIR_WSL'] + '/NotoSansJP-VF.ttf', 11))
        ld.text((cx - 150, cy + 120), f'{fg["name"]}（星 {len(pts)}）', fill=(255, 225, 140, 255), font=f)
    g = lay.filter(ImageFilter.GaussianBlur(2.5)); im = img.convert('RGBA'); im.alpha_composite(g); im.alpha_composite(lay)
    im.convert('RGB').save(path)

if __name__ == '__main__' and sys.argv[1] == 'sheet':
    figure_sheet(sys.argv[2])
