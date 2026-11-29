"""[r1080 11-26 T10] tools/sabi2_v8_2d.py（2S カット 1〜6 の 2D）の解像度の倍率つきの写し（元は変えない）。
大きさは tools/r1080/s2r_common.py（S2R_W／S2R_H、既定 960×540、K＝W/960）。K＝1 なら元と同じ画素（tools/r1080/s2_c16_r.py で突き合わせる）。
  - 画素の値を K 倍：ぼかしの σ、Max/MinFilter の大きさ（kodd）、ずらし・余白・箱・半径、字の大きさ（端の灰の字 field の sz）、線の太さ、
    沈む速さ SINK（px/秒）、声の色の連鎖の距離（14・170 px、cost の 200・120・乱数の 30・20、字から字へ渡る時間 d/1100）、
    行の置き場の探し（±640・16 px の格子、端の余白、口の横 260・50、cost の距離の項）、行を群に割る列（420・440・500・540・340 など層の x）、
    顔の抜きの下限 40 px、リムのずらし 3 px、端の薄れ L7_EDGE（26 px）、カット 7 の割れ・零れ（sabi2_v8_sky_r）。
  - 割合・角度・時刻・色はそのまま。
  - 入力（人物の 3D の連番 f_／b_、歌詞の層）は大きさが違えば (W,H) へ伸ばして読む（fit）。歌詞の層の置き場は S2R_WORDS（既定 out/work/sabi_words）。
  - 置き方の記録（S2R_LAYOUT）：端の灰の字の置き場・声の色の連鎖・行の群の置き場（GXF）・層のずれ（ND_OFF・SPLIT）・閃光・空のかけら（PATCH）・
    カット 7 の破片（FR）は、空き（keep）を画素で探して決めるので、解像度が変わると格子・丸めで別の所を選ぶことがある。
    S2R_LAYOUT=<pkl> が有ればそれを読み K 倍で使う（960 で決めた置き場を 1080 でもそのまま＝作者 OK の画の配置）。無ければ求めてから書く。
--- 以下、元の説明 ---
[2S v8 11-24] tools/sabi2_lyr7_2d.py の複製。作者 §14：叩きつけを あらがえ！案 c（ら を読めるように直した d の層）に、カット 7 の天の川が零れる演出を派手に（tools/sabi2_v8_sky.py の spill）。
[2S lyr7 11-24] tools/sabi2_v6anim_2d.py の複製（元は変えない）。作者 §13「本物の歌詞の描画がなんか変なのでコマごとに見てほしい。抗えとかクリップされてるし」→
  - 叩きつけの字は、2D で縮めて動かす前提の画角で直接描いた層（tools/sabi2_lyr7_stg.py の cam_fit：s2lyr7a1・a2）を使う。2D の xform はしない。
    元の層は 960×540 の外へはみ出した字を切っていたので、縮めると「抗」の左・上、「掻」の上が画の中で直線に切れ、入りの大きな字も帯の端で切れていた。
  - 叩きつけの字を人物の後ろへ通す抜き（eye_guard の目の高さの帯）・空きの楕円（SLAMREG）をやめる（字が髪・顔で欠けて見えた）。LYR7_* で切り替え。
  - 落ちる字は画の端で切らず、端の手前で薄れて消える（EDGE_FADE）。
  - 上の段の落ちる字が下の段の字に重なる所（2S-3 の らららららら → らららららららら、2S-4 の 彩りが → ららららららら）は、
    上の段だけの層（s2lyr7up）と残りの層（s2lyr7rest）に分けて描き、落ちる字は下の段の字の所で薄くして後ろを通す。
[2S v6anim 11-24] tools/sabi2_v6_2d.py の複製。作者 §10「文字はもっと小さくていいかも、星座ふうにするなら文字は読めるか読めないかでもいい」→
  歌詞の行（叩きつけ以外）を LYR_K 倍に小さく、端の灰の字・声の色の字も FK 倍に小さく。灯った字は星の点を添え、連鎖の字どうしを細い線で結ぶ（星座ふう）。
  叩きつけ（抗え！・らららら！）はキメの固定のまま。ただし入ってくる大きな字が目を横切らないよう、目のまわりだけ字を抜く（eye_guard）。
[2S v6 11-24] tools/sabi2_v4_2d.py の複製。キメ（カット 1・3）は赤枠 1-1・3-1 と同じ 2D：人物の色を変えない（TINT・CUT_DIM・2D のリムなし）、叩きつけの字の明るさを落とさない（らららら！の 0.82 をやめる）、
抗え！の間は次の行（らららららら）を出さない（赤枠に無い。カット 2 の頭で灯す）。ほかのカットは人物を灰色に沈めない（TINT を弱く）。星空は C。
[2S v4 11-23 夜] tools/sabi2_v3_2d_lyrfix.py の複製（歌詞の決まりはそのまま）＋：入りの 197.6〜198.53 は顔を出さない（字だけの画）・
星空を作り直し（カットをまたいで同じ空、星はカメラの向きでずらす。句ごとに出て育ち、引いて、別の所へ移る。見た目は案 A／B／C を V4_SKY で切り替え）・
カット 7 でかけらを本当に舞わせる（223.8 で消さない）・声の色をカットごとに 0 へ戻さない（前のカットの灯った字を次のカットの近い字が引き継ぐ）・カメラの傾きは 3D で（ROLL なし）。
[lyrfix 11-23] 歌詞の行を「カットごと」ではなく「行（句）ごと」に置き、カットをまたいでも画面の同じ所に保つ（1S と同じ）。
叩きつけの区間の行だけの層（s2v1nd-base）は通常の層と行の位置がずれているので、句ごとのずれを測って戻す。元：tools/sabi2_v3_2d.py
2S v3 の 2D（docs/sabi2_spec_v3.md 案A＋§7）。tools/sabi2_v3.py の comp から呼ぶ。v2 の tools/sabi2_2d.py は変えない。
重ねるもの（下から）：
  背景：濃い紺のぼかし（§7F。顔の後ろに灰の字の群れを置かない）
  端の灰の字：2B・2A・前の曲の歌詞の句をゆるくまとめて、顔の周りを避けて画の端に（2B から残る「ららららら」「不確かな」も）
  星空のかけら：197.6〜212.1 は句ごとに画の端で生まれて育つ（顔の後ろは紺のまま）。212.6＋7 コマで顔の後ろに初めて広がる（明るさが一段上がる）。
               216.2〜 見ている前で薄れる。219.6〜 カット 7 で見ているかけら、223.8 で散って消える。丸いにじみは使わない（星は 1〜2 px の点と細い光条）
  声の色：歌う字（音）の頭ごとに、端の灰の字に寒色が灯り、字から字へ連鎖する。生まれる所は人物から離れた字（手・体・口から出さない）。連鎖の終わりがその句のかけらの種
  りりせ（眉の層 0.5 を重ねる）＋反対側の頬に寒色の細いリム（2D）。カット 3 は画を 5° 傾ける
  歌詞：行（浮く字）はカットごとに顔を避けて置く。抗え！・らららら！は叩きつけの字（抑えた琥珀）を画の上の空きに、口の高さを避けて
  212.1〜212.6：全部止める（息継ぎ）"""
import json, math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
os.environ.setdefault('SB_SP', os.path.join(os.environ['LM_TMP'], 'sb'))
from sb_v7_panels import glyph_tile, paste_c, phrase_layout, PHR, mixc
sys.path.insert(0, ROOT + '/tools/r1080')
from s2r_common import W, H, K, kp, ki, kodd, fit
FPS = 24
WORDS = os.environ.get('S2R_WORDS', 'out/work/sabi_words')
LAYOUT = os.environ.get('S2R_LAYOUT', '')
T0, T1 = 197.6, 227.71
OFF, TS1 = 98.824, 96.8
FREEZE = (212.1, 212.6)
OPEN_T = 212.6 + 7 / 24          # 画の中で目を開ける（カット 5 の頭から 7 コマ）
WORDS_T0 = 141.6
ROWS = 's2v1-slam_shatter_x2'; ROWS_ND = 's2v1nd-base'; ONLY = 's2v1-onlybig_slam_shatter_x2'
ONLY7 = (os.environ.get('V8_SLAM1', 's2aragae_v8e-onlybig_slam_shatter_x2'), 's2lyr7c2-onlybig_slam_shatter_x2')      # v8：叩きつけ 1 は あらがえ！案 c の直し（d の置き場、e＝ら・が の入りを小さく）      # lyr7：叩きつけ 1・2 を最終の画角で描いた層
UP7, REST7 = 's2lyr7up-slam_shatter_x2', 's2lyr7rest-slam_shatter_x2'      # lyr7：2S-3・2S-4 の上の段だけ／それ以外
L7_HOLE = os.environ.get('LYR7_HOLE', 'none'); L7_EYE = os.environ.get('LYR7_EYE', '0'); L7_REG = os.environ.get('LYR7_REG', '0')
L7_ROWSPLIT = os.environ.get('LYR7_ROWSPLIT', '1'); L7_EDGE = int(os.environ.get('LYR7_EDGE', '26'))
SLAMW = ((198.0, 200.79), (205.2, 207.89))      # 叩きつけを描いた区間（行は行だけの層から）
SLAMS = ((198.35, 200.3), (205.4, 207.06))      # 叩きつけの字を出す区間（カットの終わりで切る）
VOICE = [(96, 214, 255), (120, 236, 220), (172, 172, 255)]
RIMC = (130, 205, 255)
CUTS = [(1, 197.6, 200.0), (2, 200.0, 205.3), (3, 205.3, 207.06), (4, 207.06, 212.6), (5, 212.6, 216.15), (6, 216.15, 219.6), (7, 219.6, 227.71)]
ROLL = {}      # v4：カット 3 の 5° は 3D のカメラで傾ける（赤枠 3-1 と同じ）
FACE_IN = 198.53      # §9-5：ここまで顔を出さない
SKY = os.environ.get('V4_SKY', 'C')
FACING = {1: -1, 2: -1, 3: 1, 4: 1, 5: 1, 6: 1, 7: -1}      # 顔の向き（画の x、−1＝左）
def fo(t): return int(round((t - T0) * FPS)) + 1
def tf(f): return T0 + (f - 1) / FPS
def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def teff(t): return FREEZE[0] if FREEZE[0] <= t < FREEZE[1] else t

# ---------------------------------------------------------------- りりせの連番
class Src:
    def __init__(self, d):
        self.d = d; self.PA = json.load(open(d + '/proj_anim.json'))
        ks = sorted(int(k) for k in self.PA); self.f0, self.f1 = ks[0], ks[-1]
        self.keys = ks; self.dense = (len(ks) == ks[-1] - ks[0] + 1)
    def f(self, t):
        f = min(self.f1, max(self.f0, int(round((teff(t) - OFF - TS1) * FPS)) + 1))
        if self.dense or str(f) in self.PA: return f
        cn = cut_at(teff(t)); same = [k for k in self.keys if int(self.PA[str(k)]['cam']['cut'][3:]) == cn]      # テスト（まばらな stills）：同じカットの一番近いコマ
        return min(same or self.keys, key=lambda k: abs(k - f))
    def rec(self, t): return self.PA.get(str(self.f(t)))
    def img(self, t):
        im = fit(Image.open(f'{self.d}/f_{self.f(t):04d}.png').convert('RGBA'), (W, H))
        bp = f'{self.d}/b_{self.f(t):04d}.png'
        if os.path.exists(bp):      # 前髪越しの眉 0.5
            b = fit(Image.open(bp).convert('RGBA'), (W, H)); b.putalpha(b.split()[3].point(lambda v: int(v * 0.5))); im.alpha_composite(b)
        return im
    def cut(self, t):
        r = self.rec(t)
        return int(r['cam']['cut'][3:]) if r else 1
S = None
def P2(r, k): return (r[k]['uv'][0] * W, r[k]['uv'][1] * H)

def face_box(r, pad=0.5):
    qs = [P2(r, q) for q in ('eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow', 'head', 'headtail', 'cheekL', 'cheekR') if q in r]
    x0, x1 = min(q[0] for q in qs), max(q[0] for q in qs); y0, y1 = min(q[1] for q in qs), max(q[1] for q in qs)
    sz = max(x1 - x0, y1 - y0, kp(40)); p = pad * sz
    return (x0 - p, y0 - p * 1.3, x1 + p, y1 + p)

# ---------------------------------------------------------------- カットごとの「空き」（顔と体から離れた所）
CUTINFO = {}
def cut_info(cn):
    """カットの真ん中のコマで：顔の箱、人物の覆い（ぼかして広げたアルファ）、空いている側"""
    if cn in CUTINFO: return CUTINFO[cn]
    a, b = next((c[1], c[2]) for c in CUTS if c[0] == cn)
    ms = [a + (b - a) * k for k in (0.15, 0.5, 0.85)]
    al = None; fbs = []
    for t in ms:
        im = S.img(t); x = im.split()[3]
        al = x if al is None else ImageChops.lighter(al, x)
        r = S.rec(t)
        if r: fbs.append(face_box(r, 0.6))
    occ = al.filter(ImageFilter.MaxFilter(kodd(31))).filter(ImageFilter.GaussianBlur(kp(20)))
    fb = (min(q[0] for q in fbs), min(q[1] for q in fbs), max(q[2] for q in fbs), max(q[3] for q in fbs))
    occ_np = np.asarray(occ).astype(np.float32) / 255.0
    fm = Image.new('L', (W, H), 0); ImageDraw.Draw(fm).ellipse(fb, fill=255); fm = fm.filter(ImageFilter.GaussianBlur(kp(30)))
    keep = np.clip(1.0 - np.maximum(occ_np, np.asarray(fm).astype(np.float32) / 255.0) * 1.15, 0, 1)      # 1＝空き
    CUTINFO[cn] = dict(fb=fb, occ=occ_np, keep=keep, face=fm, facenp=np.asarray(fm).astype(np.float32) / 255.0)
    return CUTINFO[cn]

# ---------------------------------------------------------------- 背景（濃い紺のぼかし）
_BG = {}
def bg(cn):
    if cn in _BG: return _BG[cn].copy()
    rng = np.random.default_rng(301)      # v4：地のむらはカットで変えない
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    top, bot = np.array((11, 14, 31), np.float32), np.array((20, 24, 46), np.float32)
    k = (ys / (H - 1))[..., None]; img = top * (1 - k) + bot * k
    # 大きな柔らかいむら（雲ではなく、空気の厚み）
    lo = rng.random((6, 10)).astype(np.float32)
    m = np.asarray(Image.fromarray((lo * 255).astype('uint8')).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(kp(40)))).astype(np.float32) / 255.0
    img = img + (m[..., None] - 0.5) * np.array((8, 9, 16), np.float32)
    # 周辺を少し落とす
    v = 1 - 0.28 * (((xs - W / 2) / (W / 2)) ** 2 + ((ys - H / 2) / (H / 1.6)) ** 2)
    img = np.clip(img * v[..., None], 0, 255).astype('uint8')
    _BG[cn] = Image.fromarray(img, 'RGB').convert('RGBA'); return _BG[cn].copy()

# ---------------------------------------------------------------- 端の灰の字（カットごと）
B_PHR = ['ららららら', '不確かな', 'ららららららら', '今では今では', 'ららららら', 'ららららららら', 'ららららら', 'らららららららら',
         'らららららら', 'ららららら', 'ららららら', 'らららららら', 'ららららら']
FIELD = {}
def field(cn):
    """[dict(ch, x, y, s, rot, li, gid)]。li 0＝奥（小さくぼけ）、1＝手前（声の色が灯る）。空き（keep）の高い所だけに置く"""
    if cn in FIELD: return FIELD[cn]
    ci = cut_info(cn); keep = ci['keep']
    rng = random.Random(4100 + cn * 53); out = []
    pool = [p for p in PHR if 4 <= len(p) <= 8]
    for li, (n, sz, spread) in enumerate(((16, (12, 16), 0.9), (11, (22, 30), 0.7))):
        tries = 0; made = 0
        while made < n and tries < 900:
            tries += 1
            if li == 1 and tries == 400 and made < 5: sz = (15, 20)      # v4：寄りのカット（空きが狭い）は手前の字を小さくして置く（声の色を 0 にしない）
            ph = rng.choice(B_PHR) if (li == 1 and rng.random() < 0.55) or (li == 0 and rng.random() < 0.25) else rng.choice(pool)
            s = rng.randint(*sz) * K; x = rng.uniform(kp(30), W - kp(30)); y = rng.uniform(kp(20), H - kp(20))
            lay = phrase_layout(x, y, s, ph, random.Random(rng.random()), spread=spread, ang=rng.gauss(0, 0.3))
            if any(not (kp(8) < px < W - kp(8) and kp(8) < py < H - kp(8)) or keep[int(py), int(px)] < (0.6 if tries < 400 else 0.45) for _, px, py, _, _ in lay): continue
            if any(math.hypot(px - g['x'], py - g['y']) < max(ss_, g['s']) * 1.2 for _, px, py, ss_, _ in lay for g in out): continue
            for ch, px, py, ss_, rot in lay: out.append(dict(ch=ch, x=px, y=py, s=ss_, rot=rot, li=li, ph=len(out)))
            made += 1
    for i, g in enumerate(out): g['gid'] = i
    FIELD[cn] = out; return out
SINK = (3.0, 6.0)      # 沈む px/秒（奥・手前）
def gpos(g, cn, t):
    a = next(c[1] for c in CUTS if c[0] == cn)
    return g['x'], g['y'] + SINK[g['li']] * K * (teff(t) - a)

# ---------------------------------------------------------------- 声の色の連鎖
def sung():
    L = {l['id']: l for l in json.load(open('build/lines.json'))}; out = []
    for lid in ('2S-1', '2S-2', '2S-3', '2S-4'):
        for u in L[lid]['units']:
            if u.get('start') is not None: out.append((u['start'], u['end'], u['text']))
    return out
EVENTS = {}; LIT = {}; SEEDS = {}
def cut_at(t):
    for c in CUTS:
        if c[1] <= t < c[2]: return c[0]
    return 7
def build_events():
    """v4：カットごとに組む。カットの頭で、前のカットの灯った字（まだ明るいもの）を、新しいカットの近い字が同じ色・同じ時刻で引き継ぐ（声の色を 0 へ戻さない）"""
    rng = random.Random(2311); k = 0
    units = sung()
    for cn, a, b in CUTS:
        F = field(cn); lit = LIT.setdefault(cn, {}); ci = cut_info(cn)
        if cn > 1:
            pF = field(cn - 1); taken = set()
            for gid, (ta, col) in sorted(LIT.get(cn - 1, {}).items(), key=lambda x: x[1][0]):
                la = lit_a(cn - 1, gid, a - 1e-3)
                if la is None or la[0] < 0.05: continue
                px, py = gpos(pF[gid], cn - 1, a)
                cand = [(math.hypot(gpos(g, cn, a)[0] - px, gpos(g, cn, a)[1] - py), g['gid']) for g in F if g['li'] == 1 and g['gid'] not in lit and g['gid'] not in taken]
                if not cand: continue
                d, ng = min(cand)
                lit[ng] = (ta, col); taken.add(ng)      # 近い順に引き継ぐ（距離の上限なし：0 へ戻さないことを優先）
            INHERIT[cn] = len(taken)
        for ts, te, tx in units:
            if cut_at(ts) != cn: continue
            if ts >= 224.2: continue      # 「う」の伸ばしは色を足さない（灯った色が舞いながら薄れる）
            cands = [g for g in F if g['li'] == 1 and g['gid'] not in lit]
            if not cands: continue
            prev = SEEDS.get(cn, [])
            def far(g):
                x, y = gpos(g, cn, ts); return ci['keep'][int(min(H - 1, max(0, y))), int(min(W - 1, max(0, x)))]
            if prev:
                px, py = prev[-1][1], prev[-1][2]
                start = min(cands, key=lambda g: math.hypot(gpos(g, cn, ts)[0] - px, gpos(g, cn, ts)[1] - py) - kp(200) * far(g) + rng.uniform(0, kp(30)))
            else:
                start = max(cands, key=lambda g: far(g) + rng.uniform(0, 0.3))
            n = 3 + (1 if te - ts > 0.5 else 0) + (2 if te - ts > 1.5 else 0)
            path = [(start['gid'], ts)]; cur = start; tcur = ts
            for j in range(n - 1):
                cx, cy = gpos(cur, cn, tcur)
                best = None
                for g in F:
                    if g['li'] != 1 or g['gid'] in lit or any(g['gid'] == q[0] for q in path): continue
                    x, y = gpos(g, cn, tcur); d = math.hypot(x - cx, y - cy)
                    if d < kp(14) or d > kp(170): continue
                    c_ = d - kp(120) * far(g) + rng.uniform(0, kp(20))
                    if best is None or c_ < best[0]: best = (c_, g, d)
                if best is None: break
                _, g, d = best; tcur += 0.05 + d / (1100.0 * K); path.append((g['gid'], tcur)); cur = g
            col = VOICE[k % 3]; k += 1
            for gid, ta in path: lit[gid] = (ta, col)
            ex, ey = gpos(cur, cn, tcur)
            SEEDS.setdefault(cn, []).append((tcur, ex, ey, col))
            EVENTS.setdefault(cn, []).append(dict(t=ts, path=path, col=col))
INHERIT = {}
def lit_a(cn, gid, t):
    v = LIT.get(cn, {}).get(gid)
    if v is None or t < v[0]: return None
    ta, col = v; el = t - ta
    a = min(1.0, el / 0.10) * (0.35 + 0.65 * math.exp(-max(0.0, el - 0.4) / 2.6))
    if cn == 6: a *= 1 - 0.7 * ss((t - 216.4) / 2.6)            # 褪せゆく：見ている前で薄れる
    if cn == 7: a *= 1 - 0.85 * ss((t - 224.6) / 2.6)          # v4：舞いながらゆっくり薄れる（223.8 で消さない）
    return a, col

# ---------------------------------------------------------------- 星空（v4 は tools/sabi2_v4_sky.py）
import sabi2_v8_sky_r as SK; sys.modules.setdefault('sabi2_v8_sky', SK)      # r1080：倍率つきの写し。v8：カット 7 の天の川が零れる（spill）

# ---------------------------------------------------------------- 字を描く
LYRBOX = {}
def lyr_box(cn):
    """v4：そのカットの歌詞の行の箱（GXF で置いた後の画の位置）。灰の字・声の色をその中では薄くして、歌詞の周りを散らかさない"""
    if cn in LYRBOX: return LYRBOX[cn]
    bx = []
    for g, cns, lids in GROUPS:
        if cn not in cns or g not in GXF: continue
        for lid in lids:
            ps = [im for gg, im in row_pieces('text', GFULL[lid]) if gg == g]
            if not ps: continue
            bb = xform(ps[0], GXF[g]).split()[3].point(lambda v: 255 if v > 60 else 0).getbbox()
            if bb: bx.append(bb)
    LYRBOX[cn] = bx; return bx
def lyr_fade(cn, x, y):
    for x0, y0, x1, y1 in lyr_box(cn):
        dx = max(x0 - kp(30) - x, 0, x - x1 - kp(30)); dy_ = max(y0 - kp(26) - y, 0, y - y1 - kp(26))
        if dx == 0 and dy_ == 0: return 0.2
        d = math.hypot(dx, dy_)
        if d < kp(40): return 0.2 + 0.8 * d / kp(40)
    return 1.0

def draw_field(img, t, cn, dy=0.0):
    F = field(cn); te = teff(t)
    lays = [Image.new('RGBA', (W, H), (0, 0, 0, 0)) for _ in range(2)]
    lit = []
    fade = 1.0
    if cn == 5: fade = 1 - 0.55 * ss((te - OPEN_T) / 0.8)
    if cn in (6, 7): fade = 0.45
    for g in F:
        x, y = gpos(g, cn, te); y += dy
        if not (-kp(30) < x < W + kp(30) and -kp(30) < y < H + kp(30)): continue
        la = lit_a(cn, g['gid'], te) if g['li'] == 1 else None
        lf = lyr_fade(cn, x, y)
        if la and la[0] > 0.03: lit.append((g, x, y, (la[0], la[1], lf)))
        col = (92, 100, 128) if g['li'] == 1 else (70, 78, 104)
        al = int((150 if g['li'] == 1 else 120) * fade * lf)
        paste_c(lays[g['li']], glyph_tile(g['ch'], g['s'] * FK[g['li']], col + (al,)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
    img.alpha_composite(lays[0].filter(ImageFilter.GaussianBlur(kp(1.2)))); img.alpha_composite(lays[1])
    if lit:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        LP = {}
        for g, x, y, (a, col, lf) in lit:
            cc = mixc(col, (92, 100, 128), min(1.0, a * 1.25))
            s_ = g['s'] * FK[1]
            paste_c(lay, glyph_tile(g['ch'], s_ * (1.0 + 0.06 * a), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
            # 星の点（字の左上の角）。星座の線はこの点どうしを結ぶ
            sx, sy = x - s_ * 0.62, y - s_ * 0.62; A = int(255 * min(1.0, 0.25 + 0.9 * a) * lf)
            sd.rectangle([sx - kp(1.0), sy - kp(1.0), sx + kp(1.0), sy + kp(1.0)], fill=(236, 246, 255, A))
            L_ = kp(2.5 + 3.5 * a); sd.line([(sx - L_, sy), (sx + L_, sy)], fill=col + (A // 3,), width=ki(1)); sd.line([(sx, sy - L_), (sx, sy + L_)], fill=col + (A // 3,), width=ki(1))
            LP[g['gid']] = (sx, sy, a * lf, col)
        for ev in EVENTS.get(cn, []):      # 星座の線：灯っている連鎖の字どうし（両端が灯っている間だけ、薄く）
            pth = [q[0] for q in ev['path']]
            for ga, gb in zip(pth, pth[1:]):
                if ga in LP and gb in LP:
                    xa, ya, aa, col = LP[ga]; xb, yb, ab, _ = LP[gb]
                    k = min(aa, ab)
                    if k > 0.04: sd.line([(xa, ya), (xb, yb)], fill=col + (int(110 * k),), width=ki(1))
        gl = lay.filter(ImageFilter.GaussianBlur(kp(2.0))); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
        img.alpha_composite(gl); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(kp(0.7)))); img.alpha_composite(st); img.alpha_composite(lay)

def draw_threads(img, t, cn, dy=0.0):
    te = teff(t); F = field(cn); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for ev in EVENTS.get(cn, []):
        p = ev['path']
        if te < ev['t'] or te > p[-1][1] + 0.35: continue
        pts = [(ta, gpos(F[gid], cn, ta)) for gid, ta in p]; col = ev['col']
        for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
            if te < ta: break
            u = min(1.0, (te - ta) / max(1e-3, tb - ta)); hx, hy = pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u
            fd = max(0.0, 1 - (te - tb) / 0.3) if te > tb else 1.0
            if fd <= 0: continue
            d.line([(pa[0], pa[1] + dy), (hx, hy + dy)], fill=col + (int(170 * fd),), width=ki(2))
            if u < 1:
                A = 255; L_ = kp(7)
                d.rectangle([hx - kp(1.5), hy + dy - kp(1.5), hx + kp(1.5), hy + dy + kp(1.5)], fill=(240, 250, 255, A))
                d.line([(hx - L_, hy + dy), (hx + L_, hy + dy)], fill=col + (180,), width=ki(1)); d.line([(hx, hy + dy - L_), (hx, hy + dy + L_)], fill=col + (180,), width=ki(1))
    g = lay.filter(ImageFilter.GaussianBlur(kp(1.5))); img.alpha_composite(g); img.alpha_composite(lay)

# ---------------------------------------------------------------- 人物
LYR_K = float(os.environ.get('V6A_LYR_K', '0.6'))      # v6anim：歌詞の行の大きさ（v6 比）
FK = {0: 0.70, 1: 0.60}      # v6anim：端の字の大きさ（奥・手前）
TINT = (0.97, 0.98, 1.0)      # v6：灰色に沈めない（v4 は 0.86・0.88・0.95）
CUT_DIM = {}
KIME_CUTS = (1, 3)
def char_layer(t, cn):
    if t < FACE_IN: return Image.new('RGBA', (W, H), (0, 0, 0, 0))      # 入りは字だけの画
    ch = S.img(t); r, g, b, a = ch.split()
    if cn in KIME_CUTS: return ch      # v6：赤枠と同じ（色も 2D のリムも足さない）
    k = TINT
    if cn >= 5:      # 開いてからは少し明るく（星空の側の光）
        u = ss((teff(t) - OPEN_T) / 0.55) if cn == 5 else 1.0
        k = tuple(x + (min(1.0, x + 0.07) - x) * u for x in TINT)
    kc = CUT_DIM.get(cn, 1.0); k = tuple(x * kc for x in k)      # v4：寄りのカットは人物を少し落として切り替わりの明るさの段差を縮める
    ch = Image.merge('RGBA', (r.point(lambda v: v * k[0]), g.point(lambda v: v * k[1]), b.point(lambda v: v * k[2]), a))
    # 反対側の頬に寒色の細いリム（顔の向きの反対側の縁）
    sx = -FACING[cn] * kp(3)
    sh = a.transform((W, H), Image.AFFINE, (1, 0, -sx, 0, 1, kp(1)), fillcolor=0)
    edge = ImageChops.subtract(a, sh).filter(ImageFilter.GaussianBlur(kp(0.8)))
    r_ = S.rec(t)
    if r_:      # 頭と肩の高さまで（下へは薄く）
        cy = P2(r_, 'neck')[1]
        grad = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(grad)
        for y in range(H): gd.line([(0, y), (W, y)], fill=int(255 * (1 - ss((y - cy - kp(40)) / kp(160)))))
        edge = ImageChops.multiply(edge, grad)
    rim = Image.new('RGBA', (W, H), RIMC + (0,)); rim.putalpha(edge.point(lambda v: min(255, int(v * 0.85))))
    ch.alpha_composite(rim)
    return ch

# ---------------------------------------------------------------- 歌詞
def wl(name, kind, t):
    p = f'{WORDS}/{name}/{kind}/f_{int(round((t - WORDS_T0) * FPS)) + 1:04d}.png'
    if not os.path.exists(p): return None
    im = Image.open(p).convert('RGBA'); return im if im.size == (W, H) else im.resize((W, H))      # 元と同じ伸ばし方（既定の BICUBIC）
def flash_of(im): return int(np.percentile(np.asarray(im.split()[3]), 2)) if im is not None else 0
def rows(kind, t):
    if any(a <= t < b for a, b in SLAMW): return wl(ROWS_ND, kind, t) if kind == 'text' else None
    return wl(ROWS, kind, t)
def only_name(t): return ONLY7[0] if t < 203 else ONLY7[1]
def slam(kind, t):
    o_ = wl(only_name(t), kind, t)
    if o_ is None: return None, 0
    fl = flash_of(o_); al = o_.split()[3]
    if fl: al = al.point(lambda v: max(0, v - fl) * 255 // max(1, 255 - fl))
    if kind == 'ghost' and flash_of(wl(only_name(t), 'text', t)): return None, 0
    sl = o_.copy(); sl.putalpha(al); return sl, fl
def desat(im, k):
    r, g, b, a = im.split(); l = im.convert('L')
    return Image.merge('RGBA', (Image.blend(r, l, k), Image.blend(g, l, k), Image.blend(b, l, k), a))
XF = {}; SLAMREG = {}
def place_rows():
    for cn, a, b in CUTS:
        ts = [a + 0.05 + k * (b - a - 0.1) / 16 for k in range(17)]
        bbs = []
        for t in ts:
            im = rows('text', teff(t))
            if im is None: continue
            g = im.split()[3].point(lambda v: 255 if v > 60 else 0).getbbox()
            if g: bbs.append(g)
        if not bbs: XF[('row', cn)] = (0, 0, 1.0, (W / 2, H / 2)); continue
        md = lambda i: sorted(g[i] for g in bbs)[len(bbs) // 2]
        bb = (md(0), md(1), md(2), md(3))      # 中央値（落ちていく字は数えない）
        ci = cut_info(cn); occ = ci['occ']
        rm = S.rec((a + b) / 2); mx, my = P2(rm, 'mouth') if rm else (W / 2, H / 2)
        x0, y0, x1, y1 = bb; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; best = None
        g6 = ki(6)
        for s_ in (1.0, 0.9, 0.8, 0.72):
            for dx in range(-ki(640), ki(640) + 1, ki(16)):
                for dy in range(-ki(360), ki(360) + 1, ki(16)):
                    a0, a1 = cx + (x0 - cx) * s_ + dx, cx + (x1 - cx) * s_ + dx; b0, b1 = cy + (y0 - cy) * s_ + dy, cy + (y1 - cy) * s_ + dy
                    if a0 < kp(70) or a1 > W - kp(50) or b0 < kp(16) or b1 > H - kp(16): continue
                    fm = ci['facenp'][int(b0):int(b1):g6, int(a0):int(a1):g6].max()
                    ov = occ[int(b0):int(b1):g6, int(a0):int(a1):g6].mean() * 1.5 + fm * 3.0
                    if cn == 1 and b0 < H * 0.45 and a0 < W * 0.55: ov += 0.5          # 叩きつけの空き（左上）を空けておく
                    if cn == 3 and b0 < H * 0.45 and a1 > W * 0.45: ov += 0.5          # 右上
                    if b0 - kp(50) < my < b1 + kp(50) and (a0 - kp(260) < mx < a1 + kp(260)): ov += 0.6         # 口の高さの横（口から出たように見える）を避ける
                    c_ = ov * 900 + (abs(dx) + abs(dy)) * 0.15 / K + 300 * (1 - s_)
                    if best is None or c_ < best[0]: best = (c_, dx, dy, s_)
        XF[('row', cn)] = (best[1], best[2], best[3], (cx, cy)) if best else (0, 0, 1.0, (cx, cy))
        print('LOG row', cn, bb, XF[('row', cn)][:3], flush=True)
    # 叩きつけ：着地した字の芯を、カット 1 は左上・カット 3 は右上の空きへ（口の高さより上）
    for i, (a, b) in enumerate(SLAMS):
        im, _ = slam('text', (199.9, 206.9)[i])
        bb = im.split()[3].point(lambda v: 255 if v > 200 else 0).getbbox() if im else (0, 0, W, H)
        cn = (1, 3)[i]; ci = cut_info(cn); r = S.rec((199.3, 206.3)[i]); my = P2(r, 'mouth')[1] if r else H / 2
        reg = (W * 0.04, H * 0.10, W * 0.52, min(H * 0.52, my - kp(30))) if i == 0 else (W * 0.57, H * 0.11, W * 0.97, min(H * 0.52, my - kp(30)))
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        s_ = min(0.66, (reg[2] - reg[0]) / bw, (reg[3] - reg[1]) / bh)
        cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        XF[('slam', i)] = ((reg[0] + reg[2]) / 2 - cx, (reg[1] + reg[3]) / 2 - cy, s_, (cx, cy))
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse([reg[0] - kp(110), reg[1] - kp(200), reg[2] + kp(60), reg[3] + kp(130 if i == 1 else 60)], fill=255); SLAMREG[i] = m.filter(ImageFilter.GaussianBlur(kp(30)))
        print('LOG slam', i, bb, reg, XF[('slam', i)][:3], flush=True)
        XF[('slam', i)] = (0, 0, 1.0, (W / 2, H / 2))      # lyr7：層はもう最終の画角
def xform(im, xf):
    dx, dy, sc, (cx, cy) = xf
    if dx == 0 and dy == 0 and sc == 1.0: return im
    return im.transform((W, H), Image.AFFINE, (1 / sc, 0, cx - (cx + dx) / sc, 0, 1 / sc, cy - (cy + dy) / sc), resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
def face_hole(im, t, pad=0.25):
    r = S.rec(t)
    if r is None: return im
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse(face_box(r, pad), fill=255); m = m.filter(ImageFilter.GaussianBlur(kp(12)))
    o = im.copy(); o.putalpha(ImageChops.multiply(im.split()[3], ImageChops.invert(m))); return o

def eye_guard(im, t, band_on=True):
    """v6anim：入ってくる叩きつけの字が目を横切らないよう、両目のまわりだけ字を抜く（着地した字は目から離れているので変わらない）"""
    r = S.rec(t)
    if r is None or 'eyeL' not in r: return im
    (xl, yl), (xr, yr) = P2(r, 'eyeL'), P2(r, 'eyeR'); d = max(kp(30.0), math.hypot(xr - xl, yr - yl))
    m = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(m)
    rx, ry = max(0.95 * d, kp(44.0)), max(0.75 * d, kp(36.0))      # 3/4 の顔では両目の間が縮むので、下限を画の px で
    for x, y in ((xl, yl), (xr, yr)): dr.ellipse([x - rx, y - ry, x + rx, y + 0.8 * ry], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(kp(12)))
    # 目の高さの帯（目のすぐ上〜顎）では、字は人物の後ろを通る（人物の覆いで抜く）。着地した字は眉より上・顔の外なので変わらない
    if band_on and 'brow' in r and 'chin' in r:
        by, cy = P2(r, 'brow')[1], P2(r, 'chin')[1]; y0 = (yl + yr) / 2 - 0.30 * (cy - (yl + yr) / 2)      # 目のすぐ上から（眉の上の前髪に乗る着地の字は抜かない）
        band = Image.new('L', (W, H), 0); ImageDraw.Draw(band).rectangle([0, y0, W, cy], fill=255); band = band.filter(ImageFilter.GaussianBlur(kp(6)))
        ca = S.img(t).split()[3].filter(ImageFilter.MaxFilter(kodd(7)))
        m = ImageChops.lighter(m, ImageChops.multiply(band, ca))
    o = im.copy(); o.putalpha(ImageChops.multiply(im.split()[3], ImageChops.invert(m))); return o

def kime_hole(im, t):
    """v6：赤枠（tools/kime_search.py comp_one）と同じ顔の抜き：顔の点の箱を 32% 広げた楕円、ぼかし 12"""
    r = S.rec(t)
    if r is None: return im
    qs = [P2(r, q) for q in ('eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow', 'head', 'headtail', 'cheekL', 'cheekR') if q in r]
    x0, y0 = min(p[0] for p in qs), min(p[1] for p in qs); x1, y1 = max(p[0] for p in qs), max(p[1] for p in qs)
    pw, ph = (x1 - x0) * 0.32, (y1 - y0) * 0.32
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse([x0 - pw, y0 - ph, x1 + pw, y1 + ph], fill=255); m = m.filter(ImageFilter.GaussianBlur(kp(12)))
    o = im.copy(); o.putalpha(ImageChops.multiply(im.split()[3], ImageChops.invert(m))); return o

# ---------------------------------------------------------------- [lyrfix] 行は句ごとに置く（カットをまたいで画面に固定）
GROUPS = [('G1', (1, 2), ('2S-1',)), ('G2', (4,), ('2S-2',)), ('G3', (5, 6), ('2S-3',)), ('G4', (7,), ('2S-4',))]
GFULL = {'2S-1': 200.75, '2S-2': 207.85, '2S-3': 214.0, '2S-4': 221.0}      # 句が全部並んでいて、まだ落ちていない時
GSTEADY = {'2S-1': (200.85, 205.1), '2S-2': (207.95, 212.0), '2S-3': (212.9, 219.0), '2S-4': (220.0, 227.4)}
GXF = {}; ND_OFF = {}
GFADE = {'G2': (207.06, 0.25), 'G1': (200.0, 0.25)}      # v6：らららららら は抗え！の間は出さない（赤枠と同じ）      # ららららららら はらららら！のキメ（カット 3）では出さず、カット 4 の頭で 0.25 秒で灯す（キメの画で口の横に行を置かない）
def _col(x0, x1):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rectangle([x0, 0, x1, H], fill=255); return m
def _phase(a, b):
    a = np.asarray(a.split()[3]).astype(np.float32); b = np.asarray(b.split()[3]).astype(np.float32)
    F = np.fft.fft2(a) * np.conj(np.fft.fft2(b)); F /= np.abs(F) + 1e-6; r = np.fft.ifft2(F).real
    y, x = np.unravel_index(r.argmax(), r.shape)
    return (x - W if x > W // 2 else x, y - H if y > H // 2 else y)
_EM = None
def edge_mask():
    global _EM
    if _EM is None:
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); e = np.minimum(np.minimum(xs, W - 1 - xs), np.minimum(ys, H - 1 - ys))
        _EM = Image.fromarray((np.clip((e - kp(2)) / max(1, kp(L7_EDGE)), 0, 1) ** 1.5 * 255).astype('uint8'), 'L')
    return _EM
SPLIT = dict(on=False, off={})
def split_offsets():
    """UP7・REST7 は今の rest_lyrics.py で描いたので、11-22 に描いた ROWS と行の置き場が平行にずれている（2S-3 と 2S-4 で別）。位相相関で測って戻す"""
    for key, ts in (('G3', (213.0, 214.4, 216.4, 218.0)), ('G4', (220.5, 221.7, 222.5, 224.0))):
        ds = []
        for t in ts:
            c = wl(REST7, 'text', t); c.alpha_composite(wl(UP7, 'text', t)); ds.append(_phase(wl(ROWS, 'text', t), c))
        SPLIT['off'][key] = (int(np.median([d[0] for d in ds])), int(np.median([d[1] for d in ds])))
    print('LOG split_off', SPLIT['off'], flush=True)
def split_rows(te):
    """lyr7：上の段（UP7）の落ちる字は、残り（REST7）の字のある所で薄くして後ろを通す"""
    if not SPLIT['on']: return None
    u, r = wl(UP7, 'text', te), wl(REST7, 'text', te)
    if u is None or r is None: return None
    dx, dy = SPLIT['off']['G3' if te < 219.6 else 'G4']
    u, r = [im.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), fillcolor=(0, 0, 0, 0)) for im in (u, r)]
    ra = r.split()[3].point(lambda v: 255 if v > 50 else 0).filter(ImageFilter.MaxFilter(kodd(7))).filter(ImageFilter.GaussianBlur(kp(2.5)))
    u = u.copy(); u.putalpha(ImageChops.multiply(u.split()[3], ra.point(lambda v: 255 - int(v * 0.82))))
    u.alpha_composite(r); return u
def row_pieces(kind, te):
    """[(群, 字の層)]。層は通常の行層（ROWS）の座標にそろえてある"""
    nd = any(a <= te < b for a, b in SLAMW)
    rw = rows(kind, te)
    if kind == 'text' and L7_ROWSPLIT == '1' and te >= 212.35 and not nd:
        sp = split_rows(te)
        if sp is not None: rw = sp
    if rw is None: return []
    def cut_(im, x0, x1):
        o = im.copy(); o.putalpha(ImageChops.multiply(im.split()[3], _col(x0, x1))); return o
    def sh(im, g):
        dx, dy = ND_OFF[g]; return im.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), fillcolor=(0, 0, 0, 0))
    if nd:
        if te < 203:      # 叩きつけ 1（抗え！）：行は 2S-1 だけ。x>500 は 2B の残り（ずれていない）
            return [('G1', sh(cut_(rw, 0, ki(501) - 1), 'G1')), ('G1', cut_(rw, ki(501), W))]
        return [('G1', sh(cut_(rw, 0, ki(421) - 1), 'G1')), ('G2', sh(cut_(rw, ki(421), W), 'G2'))]
    if te < 205.25: return [('G1', rw)]
    if te < 212.35: return [('G1', cut_(rw, 0, ki(441) - 1)), ('G2', cut_(rw, ki(441), W))]
    if te < 219.55: return [('G2', cut_(rw, ki(540), W)), ('G3', cut_(rw, 0, ki(540) - 1))]
    if te < 219.92:      # 2S-3 の残り（せゆく）は落ちきるまで 2S-3 の置き場で。2S-4 はその上から入る
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rectangle([ki(340), ki(360 if te < 219.65 else 400), W, H], fill=255)
        a = rw.copy(); a.putalpha(ImageChops.multiply(rw.split()[3], m))
        b = rw.copy(); b.putalpha(ImageChops.multiply(rw.split()[3], ImageChops.invert(m)))
        return [('G3', a), ('G4', b)]
    return [('G4', rw)]
def place_groups():
    ND_OFF['G1'] = _phase(wl(ROWS, 'text', 200.75), wl(ROWS_ND, 'text', 200.75))
    ND_OFF['G2'] = _phase(wl(ROWS, 'text', 207.85), wl(ROWS_ND, 'text', 207.85))
    print('LOG nd_off', ND_OFF, flush=True)
    for g, cns, lids in GROUPS:
        boxes = []
        for lid in lids:
            a, b = GSTEADY[lid]; bbs = []
            for k in range(17):
                t = a + k * (b - a) / 16
                ps = [im for gg, im in row_pieces('text', t) if gg == g]
                if not ps: continue
                bb = ps[0].split()[3].point(lambda v: 255 if v > 60 else 0).getbbox()
                if bb: bbs.append(bb)
            if bbs:
                md = lambda i: sorted(q[i] for q in bbs)[len(bbs) // 2]
                boxes.append((md(0), md(1), md(2), md(3)))
            ps = [im for gg, im in row_pieces('text', GFULL[lid]) if gg == g]
            bb = ps[0].split()[3].point(lambda v: 255 if v > 60 else 0).getbbox() if ps else None
            if bb: boxes.append(bb)
        x0, y0, x1, y1 = min(q[0] for q in boxes), min(q[1] for q in boxes), max(q[2] for q in boxes), max(q[3] for q in boxes)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cis = [cut_info(c) for c in cns]
        mouths = []
        for c in cns:
            ca, cb = next((q[1], q[2]) for q in CUTS if q[0] == c)
            for tt in (ca + (cb - ca) * 0.25, (ca + cb) / 2, ca + (cb - ca) * 0.75):
                r = S.rec(tt)
                if r: mouths.append(P2(r, 'mouth'))
        best = None; g6 = ki(6)
        for s0 in (1.0, 0.9, 0.8, 0.72):
            s_ = s0 * LYR_K
            for dx in range(-ki(640), ki(640) + 1, ki(16)):
                for dy in range(-ki(360), ki(360) + 1, ki(16)):
                    a0, a1 = cx + (x0 - cx) * s_ + dx, cx + (x1 - cx) * s_ + dx; b0, b1 = cy + (y0 - cy) * s_ + dy, cy + (y1 - cy) * s_ + dy
                    if a0 < kp(60) or a1 > W - kp(50) or b0 < kp(16) or b1 > H - kp(30): continue
                    ovs = []
                    for ci in cis:
                        fm = ci['facenp'][int(b0):int(b1):g6, int(a0):int(a1):g6].max()
                        ovs.append(ci['occ'][int(b0):int(b1):g6, int(a0):int(a1):g6].mean() * 1.5 + fm * 3.0)
                    ov = max(ovs) + 0.3 * sum(ovs) / len(ovs)
                    if g == 'G1' and b0 < H * 0.45 and a0 < W * 0.55: ov += 0.5      # 抗え！の空き（左上。叩きつけはカット 2 の頭まで残る）
                    if g == 'G2' and b0 < H * 0.45 and a1 > W * 0.45: ov += 0.5      # らららら！の空き（右上）
                    for mx, my in mouths:
                        if b0 - kp(50) < my < b1 + kp(50) and (a0 - kp(260) < mx < a1 + kp(260)): ov += 0.6; break      # 口の高さの横を避ける（どのカットでも）
                    c_ = ov * 900 + (abs(dx) + abs(dy)) * 0.15 / K + 300 * (1 - s0)
                    if best is None or c_ < best[0]: best = (c_, dx, dy, s_, [round(float(o), 2) for o in ovs])
        GXF[g] = (best[1], best[2], best[3], (cx, cy)) if best else (0, 0, 1.0, (cx, cy))
        print('LOG group', g, (x0, y0, x1, y1), GXF[g][:3], 'cost', round(best[0], 1) if best else None, best[4] if best else None, flush=True)
FLASH_LOG = []
def draw_lyrics(img, t, cn):
    te = teff(t)
    si = next((i for i, (a, b) in enumerate(SLAMS) if a <= te < b), None)
    for kind in ('ghost', 'text'):
        ps = row_pieces(kind, te)
        rw = None
        own = {g: cns for g, cns, _ in GROUPS}
        for g, im in ps:
            if cn not in own[g]: continue      # 前の句の残りは、句のカットが終わったら一緒に切る（次のカットへ持ち越して跳ばせない）
            if g in GFADE:
                k = ss((t - GFADE[g][0]) / GFADE[g][1])
                if k < 1: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * k)))
            x = xform(desat(im, 0.55), GXF[g])
            if rw is None: rw = x
            else: rw.alpha_composite(x)
        if rw is not None:
            rw = face_hole(rw, t)
            if L7_EDGE > 0: rw.putalpha(ImageChops.multiply(rw.split()[3], edge_mask()))      # lyr7：画の端で切れない（端の手前で薄れる）
            if kind == 'ghost':      # 剥がれる色は寒色の淡い光（小さくぼかす。丸いにじみにしない）
                ga = rw.split()[3].filter(ImageFilter.GaussianBlur(kp(3))).point(lambda v: int(v * 0.45))
                gl = Image.new('RGBA', (W, H), (150, 200, 240, 0)); gl.putalpha(ga); img.alpha_composite(gl)
            else:
                sh = Image.new('RGBA', (W, H), (6, 8, 16, 0)); sh.putalpha(rw.split()[3].point(lambda v: int(v * 0.6)).filter(ImageFilter.GaussianBlur(kp(6))))
                img.alpha_composite(sh); img.alpha_composite(rw)
        if si is not None and cn == (1, 3)[si]:      # v6anim：叩きつけの字はそのキメのカットで終わる（次のカットの頭のコマに残さない。§9-4）
            sl, fl = slam(kind, te)
            if sl is not None:
                sx = xform(sl, XF[('slam', si)])
                if L7_HOLE == 'kime' and t >= FACE_IN: sx = kime_hole(sx, t)      # 赤枠と同じ顔の抜き（着地の字は顔の外なので、効くのは入りの大きな字だけ）
                if L7_EYE == '1': sx = eye_guard(sx, t, False)      # 目のまわりだけ（帯で人物の後ろへ通すのはやめた）
                if L7_REG == '1': sx.putalpha(ImageChops.multiply(sx.split()[3], SLAMREG[si]))
                r_, g_, b_, a_ = sx.split()
                kd = 1.0      # v4：らららら！は字の着地の明るさを少し抑える（明るくなる跳ねを 1 秒 3 回以内に）
                sx = Image.merge('RGBA', (r_.point(lambda v: int(v * 0.90 * kd)), g_.point(lambda v: int(v * 0.86 * kd)), b_.point(lambda v: int(v * 0.80 * kd)), a_))      # 抑えた琥珀（白く飛ばさない）
                cov = sum(a_.point(lambda v: 1 if v > 128 else 0).histogram()[1:]) / (W * H)
                if kind == 'ghost': pass      # 叩きつけのにじみは描かない（四角に切れて見える：v2 の頬・首の桃色の四角）
                else:
                    sh = Image.new('RGBA', (W, H), (8, 6, 4, 0)); sh.putalpha(sx.split()[3].filter(ImageFilter.GaussianBlur(kp(5))).point(lambda v: int(v * 0.6)))
                    img.alpha_composite(sh); img.alpha_composite(sx)
                    if fl and kind == 'text' and FLASH_OK(te) and cn == (1, 3)[si]:      # 閃光は叩きつけのカットの中だけ
                        img.alpha_composite(Image.new('RGBA', (W, H), (250, 240, 225, int(fl * 0.16))))
_FLT = []
def FLASH_OK(t):
    """閃光は 1 秒に 3 回まで（閃光の頭の秒を記録して数える。前もって決める）"""
    return any(a <= t < b for a, b in _FLT)
def plan_flashes():
    """閃光の区間を決める：連続した閃光のコマを 1 回と数え、1 秒の窓に 3 回を超えたら落とす（頭の 2 回＋キメの着地を残す）"""
    fl = []
    for a, b in SLAMS:
        f0, f1 = int(round((a - T0) * FPS)), int(round((b - T0) * FPS))
        on = None
        for f in range(f0, f1 + 1):
            t = T0 + f / FPS; x = flash_of(wl(only_name(t), 'text', t)) > 0
            if x and on is None: on = t
            if not x and on is not None: fl.append((on, t)); on = None
    keep = []
    for s_ in fl:
        if sum(1 for k in keep if s_[0] - k[0] < 1.0) < 1: keep.append(s_)      # v4：字の着地・カットの切り替わりも跳ねに数えるので閃光は 1 秒に 1 回まで
    keep = [x for x in keep if not any(abs(x[0] - c) < 0.3 for c in (FACE_IN, 205.3))]      # v6anim：顔が入る・キメへ切る直後の閃光は落とす（1 秒に明るくなる跳ね 4 回→3 回、3 コマの明暗の点滅をなくす）。ほかの閃光は v6 のまま
    _FLT[:] = keep; print('LOG flashes', [(round(a, 2), round(b, 2)) for a, b in fl], 'keep', [(round(a, 2), round(b, 2)) for a, b in keep], flush=True)

# ---------------------------------------------------------------- 1 コマ
def roll(img, deg):
    if abs(deg) < 0.01: return img
    th = math.radians(abs(deg)); k = math.cos(th) + (W / H) * math.sin(th) + 0.01
    big = img.resize((int(W * k) + 2, int(H * k) + 2), Image.BICUBIC).rotate(deg, resample=Image.BICUBIC)
    x0 = (big.width - W) // 2; y0 = (big.height - H) // 2
    return big.crop((x0, y0, x0 + W, y0 + H))
def tilt_dy(t, cn):
    """カット 7 の振り上げ：カメラの仰ぎの変化を背景の下への流れに"""
    if cn != 7: return 0.0
    r = S.rec(t); r0 = S.rec(225.9)
    if not r or not r0: return 0.0
    p = math.asin(max(-1, min(1, r['cam']['fwd'][2]))); p0 = math.asin(max(-1, min(1, r0['cam']['fwd'][2])))
    return (p - p0) * (r['cam']['lens'] / 36.0 * W) if teff(t) > 225.9 else 0.0
def frame(t, parts=None):
    """parts（検査用の辞書）を渡すと層を入れて返す"""
    cn = S.cut(t); te = teff(t)
    dy = tilt_dy(t, cn)
    ch = char_layer(t, cn)
    img, M = SK.sky(t, te, cn, dy, ch)
    if parts is not None: parts['sky'] = img.copy(); parts['M'] = M
    draw_field(img, t, cn, dy)
    fr_ = SK.frags(t, te, cn, dy)
    if fr_ is not None: img.alpha_composite(fr_)
    if parts is not None: parts['frags'] = fr_
    sp_ = SK.spill(t, te, cn, dy)      # v8：天の川が割れて零れる（人物の後ろ）
    if sp_ is not None: img.alpha_composite(sp_)
    if parts is not None: parts['spill'] = sp_
    draw_threads(img, t, cn, dy)
    SK.halo(img, ch)
    img.alpha_composite(ch)
    img = roll(img, ROLL.get(cn, 0.0))
    draw_lyrics(img, t, cn)
    k = ss((te - 225.9) / 1.8) * 0.16      # 終わりはゆっくり少し暗く
    if k > 0: img = Image.blend(img, Image.new('RGBA', (W, H), (18, 22, 42, 255)), k)
    return img

OUTF = None
def init(src, outf):
    global S, OUTF
    S = Src(src); OUTF = outf
    if LAYOUT and os.path.exists(LAYOUT) and not EVENTS: load_layout(LAYOUT)
    if not EVENTS: build_events()
    if not XF: place_rows()
    if not GXF: place_groups()
    if not _FLT: plan_flashes()
    if L7_ROWSPLIT == '1' and not SPLIT['off']: split_offsets()
    SPLIT['on'] = L7_ROWSPLIT == '1'      # 行の置き場（GXF）は元の ROWS で決めてから分けた層に切り替える
    SK.init(sys.modules[__name__])
    if LAYOUT and not os.path.exists(LAYOUT): save_layout(LAYOUT)

# ---------------------------------------------------------------- [r1080] 置き方の記録（960 で決めた配置を K 倍で使う）
def save_layout(path):
    import pickle
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    d = dict(K=K, FIELD=FIELD, EVENTS=EVENTS, LIT=LIT, SEEDS=SEEDS, INHERIT=INHERIT, XF=XF, GXF=GXF, ND_OFF=ND_OFF,
             SPLIT_OFF=SPLIT['off'], FLT=list(_FLT), PATCH=SK.PATCH, FR=SK.FR)
    with open(path + '.tmp', 'wb') as fp: pickle.dump(d, fp)
    os.replace(path + '.tmp', path); print('LOG layout saved', path, 'K', K, flush=True)
def load_layout(path):
    import pickle
    d = pickle.load(open(path, 'rb')); r = K / d['K']
    def s(v): return v if r == 1.0 else v * r
    def sxf(xf): dx, dy, sc, (cx, cy) = xf; return (s(dx), s(dy), sc, (s(cx), s(cy)))
    for cn, F in d['FIELD'].items(): FIELD[cn] = [dict(g, x=s(g['x']), y=s(g['y']), s=s(g['s'])) for g in F]
    EVENTS.update(d['EVENTS']); LIT.update(d['LIT']); INHERIT.update(d['INHERIT'])
    for cn, v in d['SEEDS'].items(): SEEDS[cn] = [(tc, s(ex), s(ey), col) for tc, ex, ey, col in v]
    for k, v in d['XF'].items(): XF[k] = sxf(v)
    for k, v in d['GXF'].items(): GXF[k] = sxf(v)
    for k, (x, y) in d['ND_OFF'].items(): ND_OFF[k] = (s(x), s(y))
    for k, (x, y) in d['SPLIT_OFF'].items(): SPLIT['off'][k] = (s(x), s(y))
    _FLT[:] = d['FLT']
    SK.PATCH[:] = [dict(p, c=(s(p['c'][0]), s(p['c'][1])), R=s(p['R']), drift=(s(p['drift'][0]), s(p['drift'][1]))) for p in d['PATCH']]
    SK.FR[:] = [dict(f, **{k: s(f[k]) for k in ('x0', 'y0', 'vx', 'vy', 'ax', 'ay', 'sz')}) for f in d['FR']]
    print('LOG layout loaded', path, 'K', d['K'], '→', K, flush=True)
def render_one(f):
    t = tf(f)
    frame(t).convert('RGB').save(f'{OUTF}/f_{f:04d}.png'); return f

def comp(src_tag, out_tag, frames=None):
    src = f'out/work/sabi_conte/{src_tag}/conte' if os.path.isdir(f'out/work/sabi_conte/{src_tag}/conte') else src_tag
    outf = out_tag if out_tag.startswith('/') else f'out/work/sabi2/{out_tag}'; assert not os.path.exists(outf) or os.environ.get('V4_ADD'), outf; os.makedirs(outf, exist_ok=True)      # r1080：OUT は新しい dir を渡す
    init(src, outf)
    print('LOG events', {k: len(v) for k, v in EVENTS.items()}, 'lit', {k: len(v) for k, v in LIT.items()}, flush=True)
    fs = [int(x) for x in frames.split(',')] if frames else list(range(1, fo(T1)))
    from multiprocessing import Pool
    with Pool(int(os.environ.get('NPROC', '8')), initializer=_initp, initargs=(src, outf)) as pool:
        n = sum(1 for _ in pool.imap(render_one, fs, chunksize=4))
    print('LOG frames', n, flush=True)
def _initp(src, outf): init(src, outf)

def stills_src(stdir, outdir):
    """stills の出力（conte_*.png・conte_brow_*.png・proj.json）を連番の形に（テスト用）。2S の秒→1 番の連番"""
    import shutil
    os.makedirs(outdir, exist_ok=True); pj = json.load(open(stdir + '/proj.json')); PA = {}
    for k, r in pj.items():
        t1 = float(k[6:]); f = int(round((t1 - TS1) * FPS)) + 1
        shutil.copy(f'{stdir}/{k}.png', f'{outdir}/f_{f:04d}.png')
        bp = f'{stdir}/conte_brow_{k[6:]}.png'
        if os.path.exists(bp): shutil.copy(bp, f'{outdir}/b_{f:04d}.png')
        PA[str(f)] = dict(r, t=t1)
    json.dump(PA, open(outdir + '/proj_anim.json', 'w'))
