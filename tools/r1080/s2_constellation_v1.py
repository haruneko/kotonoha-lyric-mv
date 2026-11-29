"""[2S 星座 v1 11-27] 2 番サビ（2S）の「言葉の星座」を、言の葉（意味の通る句のまとまり）ごとに組み直す差し替え。元のファイルは変えない。
作者 11-27「ニサビ…言葉の星座がなんか怪しい。ちゃんと一個一個文字の塊として言の葉にしてほしいし、星座もまとめてほしい。
  …こういう塊であるべきの読める文字が意外と意味のない変な言葉になってるのを確認してほしい」
今（tools/sabi2_v8_2d.py・sabi2_v15_2d.py の field／build_events、960 の記録 layout_960.pkl・plan960.pkl）：
  - 端の字は句を phrase_layout（字ごとに位置・傾き・大きさを散らし、字の間は字の幅の約 1.8 倍）で置くので、句が字の群れに見え、隣の句と混ざる。
  - 声の色の連鎖は「近い字」を 1 字ずつ渡り、別の句の字へ跳ぶ → 灯って線で結ばれた字を読むと「そる迫に」「生き不」「も手な」「好夕か確」のような意味のない並び。
  - カットの頭の引き継ぎは「前のカットの灯った字に一番近い字」を 1 字ずつ灯す → カット 5 で 31 字・カット 6 で 52 字・カット 7 で 47 字がばらばらに灯り、
    カット 6・7 は歌う間に灯る物が残らず（全部もう灯っている）、星座の線が 1 本も無い。
  （一覧は tools/r1080/s2_constellation_v1.py audit で出す）
v1：
  - 星座＝同じ曲の言の葉 3〜5 個のまとまり。言の葉は前の曲（assets/past_lyric_phrases.txt の句）と
    この曲の 2A・2B の句だけ。1 つの言の葉は字を詰めて一行に（字の間は字の幅の 1.08 倍、揺れは小さく）置き、一塊で読める。
  - 灯るのは言の葉ごと：歌う音（build/lines.json の単位）の頭ごとに、いま灯している星座の次の言の葉が灯る（字は読む順に 0.03 秒ずつ）。
    線は前の言の葉の星（頭の字の左上）から次の言の葉の星へ走り（draw_threads と同じ走り方）、灯った言の葉どうしは星座の線で残る。
    星座の中は同じ声の色（星座ごとに VOICE を回す）。長い音（1.5 秒より長い）は 2 つ灯す。
  - カットの頭の引き継ぎ：前のカットで灯していた星座（最後の 1 つ）を、同じ言の葉・同じ色・同じ灯った時刻で新しいカットの最初の星座として置く（声の色を 0 に戻さない）。
  - 灰の奥の層（li=0）も言の葉の一行で（小さくぼかすのは今のまま）。歌詞の行の箱（lyr_box）・人物と顔（cut_info の keep）を避けて置く。
  - カット 7：剥がれて昇る仕組み（sabi2_v15_sky.plan_v15 の GREL・色の星、v15b の白く光って剥がれる、v16 の ROWS）はそのまま。
    剥がれる順だけ言の葉ごとに（割れ目に近いららららら、言の葉の中は 0.035 秒ずつ）。星は言の葉の頭に 1 つ、星座の線は剥がれた所で切れる。
使い方（K＝1、960 で決める。描くのは s2c_c16_r.py・s2c_c7_r.py）：
  python3 tools/r1080/s2_constellation_v1.py audit            今の記録の星座の字の並びを一覧
  （計画は tools/r1080/s2c_plan_v1.py）"""
import math, os, random, sys
ROOT = os.environ['LM_ROOT']
sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')

# ---------------------------------------------------------------- 言の葉（曲ごと。並びは星座の中で灯る候補の順）
CONST = {
    '2B': ('この曲 2B', ['ららららら', '不確かな', 'ららららららら', 'らららららららら', 'ららららら', 'ららららららら', 'ららららら']),
    '2A': ('この曲 2A', ['らららららら', 'ららららら', 'らららららららら', 'ときをおしむ', 'らららららら']),
    'LM': ('曲D', ['らららららららら', 'らららららら', 'らららららららら', 'らららららららら', 'ららららららら', 'らららららららら']),
    'HV': ('曲C', ['らららららららら', 'らららららら', 'ららららららら', 'らららららら', 'らららららら']),
    'KM': ('曲G', ['らららら', 'ららららららら', 'らららららららら', 'らららららららら', 'ららららららら', 'らららら']),
    'RB': ('曲F', ['らららららら', 'ららららら', 'らららららら', 'ららららら', 'ららららららら']),
    'EP': ('曲B', ['ららららららら', 'ららららら', 'らららららら', 'ららららららら', 'らららら']),
    'PC': ('曲E', ['ららららら', 'らららら', 'らららららら', 'らららららららら', 'ららららら', 'ららららら', 'らららららら']),
    'YK': ('曲H', ['らららら', 'ららららら', 'ららららら', 'ららららら', 'ららららら', 'ららららららら']),
    'CR': ('曲I', ['ららららららら', 'ららららららら', 'らららららら', 'らららららららら']),
    'DR': ('曲A', ['ららららららら', 'らららららららら', 'らららららららら', 'らららららら']),
}
# カットごとの星座の曲（引き継いだ星座の後に、この順で足す）。歌詞の時に寄せる：
#   1 抗え！＝2B の続き／2 らららららら＝曲D・曲E／3 らららら！＝曲C／4 ららららららら＝曲C（らららららら）・2A／
#   5 らららららら＝曲G（ららららららら）・曲F／6 らららららららら＝2A（らららららららら）・曲B／7 らららららららららら＝曲H（ららららら）・曲I（ららららららら）
CUT_SONGS = {1: ['2B', 'EP', 'DR'], 2: ['LM', 'PC', 'DR'], 3: ['HV', 'KM'], 4: ['HV', '2A', 'LM'], 5: ['KM', 'RB', 'PC'], 6: ['2A', 'EP', 'CR'], 7: ['YK', 'CR', 'RB']}
NMAX = 4            # 1 つの星座の言の葉の数（多くて）
STEP = 1.08         # 言の葉の字の送り（描く字の幅の倍）

def chunk_layout(x, y, s, fk, text, rng, ang):
    """言の葉を一行に：(ch, px, py, s, rot)。s は field の字の大きさ（描くのは s·fk）。x,y は言の葉の真ん中"""
    d = s * fk; n = len(text); out = []
    bend = rng.gauss(0, 0.015)
    sizes = [s * rng.uniform(0.96, 1.04) for _ in text]
    u = -(n - 1) / 2 * d * STEP
    for k, ch in enumerate(text):
        px = x + u * math.cos(ang); py = y + u * math.sin(ang) + bend * u * u / d + rng.gauss(0, d * 0.035)
        out.append((ch, px, py, sizes[k], rng.gauss(0, 2.5)))
        u += d * STEP
    return out

# ---------------------------------------------------------------- 置き方と灯し方（D＝sabi2_v8_2d_r か sabi2_v15_2d_r、S が入っていること）
def _units(D):
    return [(ts, te, tx) for ts, te, tx in D.sung() if ts < 224.2]

def build(D, log=print):
    """D.FIELD・LIT・EVENTS・INHERIT・SEEDS を全カット分作り直す。返り値は一覧（カット→星座）"""
    from s2r_common import kp
    W, H = D.W, D.H
    for X in (D.FIELD, D.LIT, D.EVENTS, D.INHERIT, D.SEEDS): X.clear()
    units = _units(D); report = {}; carry = None; ncol = [0]
    for cn, a, b in D.CUTS:
        ci = D.cut_info(cn); keep = ci['keep']; rng = random.Random(7100 + cn * 61)
        us = [u for u in units if D.cut_at(u[0]) == cn]
        need = sum(2 if te - ts > 1.5 else 1 for ts, te, _ in us)
        sink = D.gpos(dict(x=0.0, y=0.0, li=1), cn, b)[1] - D.gpos(dict(x=0.0, y=0.0, li=1), cn, a)[1]      # カットの間に沈む量
        F = []; occ = []      # occ：置いた字 (x, y, r)
        def fits(lay, li, thr):
            for ch, px, py, s_, _ in lay:
                if not (kp(10) < px < W - kp(10) and kp(10) < py < H - kp(12) - (sink if li == 1 else 0)): return False
                for yy in (py, py + (sink if li == 1 else sink * 0.5)):
                    if keep[int(min(H - 1, yy)), int(px)] < thr: return False
                if D.lyr_fade(cn, px, py) < 0.95 or D.lyr_fade(cn, px, py + sink) < 0.95: return False
                r = s_ * D.FK[li] * 0.5
                for ox, oy, orr, och in occ:
                    if math.hypot(px - ox, py - oy) < (r + orr) * (2.6 if och else 1.35): return False
            return True
        def put(lay, li, ck, cs, text, song):
            g0 = len(F)
            for i, (ch, px, py, s_, rot) in enumerate(lay):
                F.append(dict(ch=ch, x=px, y=py, s=s_, rot=rot, li=li, ph=g0, gid=len(F), ck=ck, cs=cs, anc=g0, ci=i, text=text, song=song))
                occ.append((px, py, s_ * D.FK[li] * 0.5, True))
            return g0
        # ---- 手前（灯る）：星座
        consts = []      # dict(song, col, chunks=[anchor gid…])
        songs = []
        if carry: songs.append(carry['song'])
        songs += [s for s in CUT_SONGS[cn] if s not in songs]
        sz = (22, 30)
        target = need + (carry['n'] if carry else 0) + (0 if cn == 7 else 1)      # カット 7 は言の葉を全部灯す（灯らない言の葉は剥がれて昇れない）
        for si, song in enumerate(songs):
            if sum(len(c['chunks']) for c in consts) >= target and consts: break
            texts = list(CONST[song][1])
            if carry and si == 0: texts = carry['texts'] + [t for t in texts if t not in carry['texts']]
            used = {F[g]['text'] for c in consts for g in c['chunks']}
            texts = [t for t in texts if t not in used]
            best = None
            for trial in range(60):      # 星座の真ん中：空きの高い所、ほかの星座から離して
                cx, cy = rng.uniform(kp(90), W - kp(90)), rng.uniform(kp(50), H - kp(70))
                if keep[int(cy), int(cx)] < 0.75: continue
                dd = min([math.hypot(cx - c['c'][0], cy - c['c'][1]) for c in consts] or [kp(400)])
                sc = min(dd, kp(400)) + rng.uniform(0, kp(40))
                if best is None or sc > best[0]: best = (sc, cx, cy)
            if best is None: continue
            _, cx, cy = best
            cs = len(consts); chunks = []; nmax = NMAX if not (carry and si == 0) else max(NMAX, carry['n'] + 1)
            if cn == 7: nmax = min(nmax, max(2, target - sum(len(c['chunks']) for c in consts)))
            for ti, text in enumerate(texts):
                if len(chunks) >= nmax: break
                ok = False
                for tries in range(500):
                    rad = kp(50) + kp(110) * min(1.0, tries / 250)
                    sz_ = sz if tries < 300 else (17, 22)
                    s = rng.randint(*sz_) * D.K
                    x = cx + rng.uniform(-1, 1) * rad * 1.5; y = cy + rng.uniform(-1, 1) * rad * 0.8
                    lay = chunk_layout(x, y, s, D.FK[1], text, random.Random(rng.random()), rng.gauss(0, 0.10))
                    if fits(lay, 1, 0.6 if tries < 350 else 0.5): ok = True; break
                if ok: chunks.append(put(lay, 1, len(F), cs, text, song))
                elif carry and si == 0 and ti < carry['n']: chunks.append(None)      # 引き継ぐ言の葉が置けない（数をそろえるため空き）
            chunks = [c for c in chunks if c is not None]
            if len(chunks) < 2:      # 星座にならない：外す（この星座の字は F の終わりにまとまっている）
                if chunks:
                    del F[min(chunks):]; occ[:] = [(g['x'], g['y'], g['s'] * D.FK[g['li']] * 0.5, True) for g in F]
                continue
            # 星座の中の灯る順：頭は（引き継ぎなら引き継いだ順）空きの一番高い所→近い順
            def far(g): x, y = D.gpos(F[g], cn, a); return keep[int(min(H - 1, max(0, y))), int(min(W - 1, max(0, x)))]
            if carry and si == 0:
                order = chunks
            else:
                rest = list(chunks); cur = max(rest, key=far); order = [cur]; rest.remove(cur)
                while rest:
                    px, py = F[cur]['x'], F[cur]['y']; cur = min(rest, key=lambda g: math.hypot(F[g]['x'] - px, F[g]['y'] - py)); order.append(cur); rest.remove(cur)
            if carry and si == 0: col = carry['col']
            else: col = D.VOICE[ncol[0] % 3]; ncol[0] += 1
            consts.append(dict(song=song, col=col, chunks=order, c=(cx, cy)))
        # ---- 奥（灰、ぼかす）：言の葉 1 つずつ（星座にしない）
        pool = [(t, k) for k, (_, ts) in CONST.items() for t in ts if t not in {F[g]['text'] for g in range(len(F))}]
        made = 0
        for tries in range(900):
            if made >= 9: break
            t, song = rng.choice(pool); s = rng.randint(12, 16) * D.K
            x = rng.uniform(kp(40), W - kp(40)); y = rng.uniform(kp(20), H - kp(20))
            lay = chunk_layout(x, y, s, D.FK[0], t, random.Random(rng.random()), rng.gauss(0, 0.12))
            if fits(lay, 0, 0.6 if tries < 400 else 0.45): put(lay, 0, len(F), -1, t, song); made += 1; pool.remove((t, song))
        D.FIELD[cn] = F
        # ---- 灯す
        lit = D.LIT.setdefault(cn, {}); evs = D.EVENTS.setdefault(cn, [])
        slots = [(c, g) for c in consts for g in c['chunks']]
        def light(g, ta, col):
            for q in F:
                if q['ck'] == g: lit[q['gid']] = (ta + 0.03 * q['ci'], col)
        k = 0
        if carry:
            c0 = consts[0] if consts and consts[0]['song'] == carry['song'] else None
            n = 0
            if c0:
                for (ta, col), g in zip(carry['lit'], c0['chunks']): light(g, ta, col); n += 1
            k = n; D.INHERIT[cn] = n
        for ts, te, tx in us:
            for rep in range(2 if te - ts > 1.5 else 1):
                if k >= len(slots): break
                c, g = slots[k]; i = c['chunks'].index(g)
                t0 = ts + rep * 0.5 * (te - ts)
                if i == 0:
                    path = [(g, t0)]; tl = t0
                else:
                    pg = c['chunks'][i - 1]; (x0, y0), (x1, y1) = D.gpos(F[pg], cn, t0), D.gpos(F[g], cn, t0)
                    tl = t0 + 0.05 + math.hypot(x1 - x0, y1 - y0) / (1100.0 * D.K); path = [(pg, t0), (g, tl)]
                light(g, tl, c['col']); evs.append(dict(t=t0, path=path, col=c['col'])); k += 1
                ex, ey = D.gpos(F[g], cn, tl); D.SEEDS.setdefault(cn, []).append((tl, ex, ey, c['col']))
        # ---- 次のカットへ：最後に灯していた星座
        carry = None
        for c in reversed(consts):
            lg = [g for g in c['chunks'] if g in lit]
            if lg:
                carry = dict(song=c['song'], col=c['col'], texts=[F[g]['text'] for g in lg] + [F[g]['text'] for g in c['chunks'] if g not in lit],
                             lit=[lit[g] for g in lg], n=len(lg)); break
        report[cn] = [dict(song=c['song'], src=CONST[c['song']][0], col=c['col'], chunks=[(F[g]['text'], lit.get(g, (None,))[0]) for g in c['chunks']]) for c in consts]
        report[cn].append(dict(song='-', src='奥の灰（星座にしない）', col=None, chunks=[(g['text'], None) for g in F if g['li'] == 0 and g['ci'] == 0]))
        log('LOG const cut', cn, 'need', need, 'consts', [(c['song'], len(c['chunks'])) for c in consts], 'lit chunks', sum(1 for c in consts for g in c['chunks'] if g in lit),
            'inherit', D.INHERIT.get(cn), 'back', made, flush=True)
    return report

# ---------------------------------------------------------------- 描く：カット 1〜6（sabi2_v8_2d_r.draw_field の差し替え）
def make_draw_field_c16(D):
    from PIL import Image, ImageDraw, ImageFilter
    from s2r_common import kp, ki
    W, H = D.W, D.H; ss = D.ss
    def draw_field(img, t, cn, dy=0.0):
        F = D.field(cn); te = D.teff(t)
        lays = [Image.new('RGBA', (W, H), (0, 0, 0, 0)) for _ in range(2)]
        lit = []; fade = 1.0
        if cn == 5: fade = 1 - 0.55 * ss((te - D.OPEN_T) / 0.8)
        if cn in (6, 7): fade = 0.45
        for g in F:
            x, y = D.gpos(g, cn, te); y += dy
            if not (-kp(30) < x < W + kp(30) and -kp(30) < y < H + kp(30)): continue
            la = D.lit_a(cn, g['gid'], te) if g['li'] == 1 else None
            lf = D.lyr_fade(cn, x, y)
            if la and la[0] > 0.03: lit.append((g, x, y, (la[0], la[1], lf)))
            col = (92, 100, 128) if g['li'] == 1 else (70, 78, 104)
            al = int((150 if g['li'] == 1 else 120) * fade * lf)
            D.paste_c(lays[g['li']], D.glyph_tile(g['ch'], g['s'] * D.FK[g['li']], col + (al,)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
        img.alpha_composite(lays[0].filter(ImageFilter.GaussianBlur(kp(1.2)))); img.alpha_composite(lays[1])
        if not lit: return
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        LP = {}
        for g, x, y, (a, col, lf) in lit:
            cc = D.mixc(col, (92, 100, 128), min(1.0, a * 1.25)); s_ = g['s'] * D.FK[1]
            D.paste_c(lay, D.glyph_tile(g['ch'], s_ * (1.0 + 0.06 * a), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
            if g['ci'] == 0:      # 星は言の葉の頭の字の左上に 1 つ
                sx, sy = x - s_ * 0.62, y - s_ * 0.62; A = int(255 * min(1.0, 0.25 + 0.9 * a) * lf)
                sd.rectangle([sx - kp(1.0), sy - kp(1.0), sx + kp(1.0), sy + kp(1.0)], fill=(236, 246, 255, A))
                L_ = kp(2.5 + 3.5 * a); sd.line([(sx - L_, sy), (sx + L_, sy)], fill=col + (A // 3,), width=ki(1)); sd.line([(sx, sy - L_), (sx, sy + L_)], fill=col + (A // 3,), width=ki(1))
                LP[g['gid']] = (sx, sy, a * lf, col, D.LIT[cn][g['gid']][0], g['cs'])
        for cs in {v[5] for v in LP.values()}:      # 星座の線：同じ星座の灯った言の葉の星を灯った順に
            ps = sorted((v[4], gid) for gid, v in LP.items() if v[5] == cs)
            for (_, ga), (_, gb) in zip(ps, ps[1:]):
                xa, ya, aa, col = LP[ga][:4]; xb, yb, ab, _ = LP[gb][:4]; k = min(aa, ab)
                if k > 0.04: sd.line([(xa, ya), (xb, yb)], fill=col + (int(110 * k),), width=ki(1))
        gl = lay.filter(ImageFilter.GaussianBlur(kp(2.0))); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
        img.alpha_composite(gl); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(kp(0.7)))); img.alpha_composite(st); img.alpha_composite(lay)
    return draw_field

# ---------------------------------------------------------------- 描く：カット 7（sabi2_v15b_2d_r.draw_field の差し替え）
def make_draw_field_c7(B):
    from PIL import Image, ImageDraw, ImageFilter
    D = B.D; SK = B.SK; W, H = D.W, D.H; K = D.K; ss = D.ss
    def draw_field(img, t):
        te = D.teff(t); F = D.field(7); grey = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lit = []
        for g in F:
            if g['li'] == 0: continue
            x, y, k = B.gstate(g, te)
            if not (-30 * K < x < W + 30 * K and -30 * K < y < H + 30 * K): continue
            lf = D.lyr_fade(7, x, y); s_ = g['s'] * D.FK[1]
            if k is not None:
                if k < 0.01: continue
                D.paste_c(grey, D.glyph_tile(g['ch'], s_, B.GREY + (int(255 * 0.8 * k * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y); continue
            v = D.LIT.get(7, {}).get(g['gid'])
            if v is None or te < v[0]:
                D.paste_c(grey, D.glyph_tile(g['ch'], s_, (100, 108, 132) + (int(150 * 0.45 * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y); continue
            ta, col = v; el = te - ta
            a = max(0.55, min(1.0, el / 0.10) * (0.35 + 0.65 * math.exp(-max(0.0, el - 0.4) / 2.6)))
            tr = SK.GREL.get(g['gid']); w = 0.0
            if tr is not None and te >= tr - 0.125: w = ss((te - (tr - 0.125)) / 0.085); a = 1.0
            lit.append((g, x, y, a, col, lf, w))
        img.alpha_composite(grey)
        if not lit: return
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); LP = {}
        for g, x, y, a, col, lf, w in lit:
            cc = D.mixc(col, (92, 100, 128), min(1.0, a * 1.25)); cc = D.mixc((246, 250, 255), cc, 0.55 * w); s_ = g['s'] * D.FK[1]
            tile = D.glyph_tile(g['ch'], s_ * (1.0 + 0.06 * a + 0.08 * w), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf),)).rotate(g['rot'], resample=Image.BICUBIC)
            D.paste_c(lay, tile, x, y)
            if w > 0.01: D.paste_c(fl, D.glyph_tile(g['ch'], s_ * 1.1, col + (int(255 * w * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
            if g['ci'] == 0:
                sx, sy = x - s_ * 0.62, y - s_ * 0.62; A = int(255 * min(1.0, 0.25 + 0.9 * a) * lf * (1 - w))
                sd.rectangle([sx - K, sy - K, sx + K, sy + K], fill=(236, 246, 255, A))
                LP[g['gid']] = (sx, sy, min(1.0, a) * lf * (1 - w), col, D.LIT[7][g['gid']][0], g['cs'])
        for cs in {v[5] for v in LP.values()}:
            ps = sorted((v[4], gid) for gid, v in LP.items() if v[5] == cs)
            for (_, ga), (_, gb) in zip(ps, ps[1:]):
                xa, ya, aa, col = LP[ga][:4]; xb, yb, ab, _ = LP[gb][:4]; k = min(aa, ab)
                if k > 0.04: sd.line([(xa, ya), (xb, yb)], fill=col + (int(110 * k),), width=max(1, int(round(K))))
        gl = lay.filter(ImageFilter.GaussianBlur(2.0 * K)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
        img.alpha_composite(gl)
        f2 = fl.filter(ImageFilter.GaussianBlur(4.0 * K)); f2.putalpha(f2.split()[3].point(lambda v: min(255, int(v * 1.6)))); img.alpha_composite(f2)
        img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.7 * K))); img.alpha_composite(st); img.alpha_composite(lay)
    return draw_field

def chunk_grel(SK, D):
    """plan_v15 の後で：剥がれる時刻を言の葉ごとに（割れ目に近いららららら。言の葉の中は読む順に 0.035 秒ずつ）。色の星の tr も同じだけずらす"""
    from s2r_common import K
    F = D.FIELD[7]; sx_, sy_ = 236.0 * K, float(SK.arc_y(236.0 * K))
    cks = {}
    for gid in SK.GREL: cks.setdefault(F[gid]['ck'], []).append(gid)
    order = sorted(cks, key=lambda c: min((F[g]['x'] - sx_) ** 2 + (F[g]['y'] - sy_) ** 2 for g in cks[c]))
    n = len(order); new = {}
    for i, c in enumerate(order):
        t0 = 223.82 if i == 0 else 224.1 + 1.7 * ((i - 1) / max(1, n - 2)) ** 0.62
        for gid in cks[c]: new[gid] = t0 + 0.035 * F[gid]['ci']
    for r in SK.COL_ST: r['tr'] += new[r['gid']] - SK.GREL[r['gid']]
    SK.GREL.update(new)
    print('LOG const chunk_grel chunks', n, [''.join(F[g]['ch'] for g in sorted(cks[c])) for c in order], flush=True)

# ---------------------------------------------------------------- 今の記録の一覧
def audit():
    import pickle
    os.chdir(ROOT)
    PH = [x.strip() for x in open('assets/past_lyric_phrases.txt', encoding='utf-8') if x.strip() and not x.startswith('#')]
    B_PHR = ['ららららら', '不確かな', 'ららららららら', '今では今では', 'ららららら', 'ららららららら', 'ららららら', 'らららららららら', 'らららららら', 'ららららら', 'ららららら', 'らららららら', 'ららららら']
    V = set(B_PHR) | set(p for p in PH if 4 <= len(p) <= 8)
    def seg(F, li):
        gs = [g for g in F if g['li'] == li]; n = len(gs); best = [None] * (n + 1); best[0] = []
        for i in range(n):
            if best[i] is None: continue
            for L in range(1, 9):
                if i + L <= n and best[i + L] is None and ''.join(g['ch'] for g in gs[i:i + L]) in V: best[i + L] = best[i] + [gs[i:i + L]]
        return best[n]
    for name, path in (('c16', 'out/work/s2r_c16/layout_960.pkl'), ('c7', 'out/work/r1080/s2c7_plan/plan960.pkl')):
        d = pickle.load(open(path, 'rb'))
        for cn in (range(1, 7) if name == 'c16' else [7]):
            F = d['FIELD'][cn]; phs = seg(F, 1); pid = {g['gid']: k for k, p in enumerate(phs) for g in p}
            txt = lambda k: ''.join(g['ch'] for g in phs[k])
            lit = d['LIT'].get(cn, {}); evs = d['EVENTS'].get(cn, [])
            print(f'== カット {cn}：手前の句 {len(phs)}：', ' / '.join(txt(k) for k in range(len(phs))))
            for ev in evs:
                s = ''.join(F[gid]['ch'] for gid, _ in ev['path']); ks = {pid[gid] for gid, _ in ev['path']}
                print(f'  {ev["t"]:.2f} 秒 線で結ばれる字「{s}」（{len(ks)} 句から：' + '、'.join(f'{F[gid]["ch"]}＜{txt(pid[gid])}' for gid, _ in ev['path']) + '）')
            inh = [gid for gid in lit if not any(gid == q[0] for ev in evs for q in ev['path'])]
            if inh: print(f'  前のカットから引き継いで灯る字 {len(inh)}（線なし、灯る順）：', ''.join(F[g]['ch'] for g in sorted(inh, key=lambda g: lit[g][0])))

if __name__ == '__main__' and sys.argv[1] == 'audit':
    audit()
