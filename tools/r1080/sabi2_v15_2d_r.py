"""[r1080 11-26 T10] tools/sabi2_v15_2d.py の解像度の倍率つきの写し（元は変えない）。2S カット 7（tools/r1080/s2_c7_r.py）で使う。
W,H は tools/r1080/s2r_common.py（S2R_W／S2R_H、既定 960×540）、画素の値は K＝W/960 倍。K＝1 なら元と同じ画素。
空は tools/r1080/sabi2_v15_sky_r.py（sys.modules の 'sabi2_v15_sky' にも入れる）。この写しも 'sabi2_v15_2d' として入る（後の v15b〜v18 の写しが読む）。
計画（端の字 FIELD・声の色の連鎖・行の置き場 GXF・層のずれ SPLIT・歌詞の粒 LMOTE・歌詞の箱 LYRBOX）は s2_c7_r.py が 960 で決めて K 倍して入れる。
倍率を掛けた描く時の値：沈む速さ SINK・歌詞の箱のまわり（30／26／40）・顔の箱の下限 40・人物の地のぼかし σ40・リム（ずらし 3・σ0.8・首から 40／160）・
顔の抜き σ12・端の薄れ（2・26）・上の段の抜き（MaxFilter 7・σ2.5）・行の切り分けの x（340〜540）・歌詞の影 σ6・剥がれの光 σ3・
人物の送り CH_KEYS・余白の連番の読み（幅 W へ伸ばす）。人物の 3D（Src・余白つき OS_DIR）は大きさが違えば伸ばして読む。
カット 1〜6 だけで使う所（draw_field・draw_threads・叩きつけ・eye_guard・kime_hole・計画の探し）は 960 のまま。
--- 以下、元の説明 ---
[2S v15 11-24] tools/sabi2_v14_2d.py の複製（空は sabi2_v15_sky）。彩りだけが剥がれて昇る・灰の字が残る・歌の間は顔を残す（末尾の v15 の段）。
[2S v14 11-24] tools/sabi2_v12d_2d.py の複製（空は sabi2_v14_sky）。昇る星を人物の後ろに、終わりの空を間奏の頭の色へ。
[2S v12d 11-24] tools/sabi2_v12c_2d.py の複製（空は sabi2_v12d_sky）。パンは刹那からじわじわ、人物は頭の上に余白のある 3D（s2v9_c7top）から切り出す。3D の元は s2v9。
[2S v12c 11-24] tools/sabi2_v12b2_2d.py の複製（空は sabi2_v12c_sky、パンは SK.pan_k）。
[2S v12b2 11-24] tools/sabi2_v12b_2d.py の複製：ぶれの写しを 1.5 px ごとに（縞をなくす）、頭の上を薄くする高さを送った量までに。
[2S v12b 11-24] tools/sabi2_v12_2d.py の複製。作者「この長さなら上ワイプももう少し早いほうがいい」→ スワイプを 225.95〜226.95（1.0 秒）、人物のぶれ 0.5 コマ分。
[2S v12 11-24] tools/sabi2_v11_2d.py の複製（空は sabi2_v12_sky）。カット 7 の終わりに 2D の上スワイプ（frame を末尾で置き換え）。カット 7 だけ描く（s2v12_c7）。
[2S v11 11-24] tools/sabi2_v10_2d.py の複製（空は sabi2_v11_sky）。カット 7 だけ描く（s2v11a_c7・s2v11b_c7）。
[2S v10 11-24] tools/sabi2_v8_2d.py の複製（空は sabi2_v10_sky：零れの向きを直した版）。カット 7 だけ描く（s2v10_c7）。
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
    sz = max(x1 - x0, y1 - y0, 40 * K); p = pad * sz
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
    occ = al.filter(ImageFilter.MaxFilter(kodd(31))).filter(ImageFilter.GaussianBlur(20 * K))
    fb = (min(q[0] for q in fbs), min(q[1] for q in fbs), max(q[2] for q in fbs), max(q[3] for q in fbs))
    occ_np = np.asarray(occ).astype(np.float32) / 255.0
    fm = Image.new('L', (W, H), 0); ImageDraw.Draw(fm).ellipse(fb, fill=255); fm = fm.filter(ImageFilter.GaussianBlur(30 * K))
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
    m = np.asarray(Image.fromarray((lo * 255).astype('uint8')).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40 * K))).astype(np.float32) / 255.0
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
            s = rng.randint(*sz); x = rng.uniform(30, W - 30); y = rng.uniform(20, H - 20)
            lay = phrase_layout(x, y, s, ph, random.Random(rng.random()), spread=spread, ang=rng.gauss(0, 0.3))
            if any(not (8 < px < W - 8 and 8 < py < H - 8) or keep[int(py), int(px)] < (0.6 if tries < 400 else 0.45) for _, px, py, _, _ in lay): continue
            if any(math.hypot(px - g['x'], py - g['y']) < max(ss_, g['s']) * 1.2 for _, px, py, ss_, _ in lay for g in out): continue
            for ch, px, py, ss_, rot in lay: out.append(dict(ch=ch, x=px, y=py, s=ss_, rot=rot, li=li, ph=len(out)))
            made += 1
    for i, g in enumerate(out): g['gid'] = i
    FIELD[cn] = out; return out
SINK = (3.0 * K, 6.0 * K)      # 沈む px/秒（奥・手前）
def gpos(g, cn, t):
    a = next(c[1] for c in CUTS if c[0] == cn)
    return g['x'], g['y'] + SINK[g['li']] * (teff(t) - a)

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
                start = min(cands, key=lambda g: math.hypot(gpos(g, cn, ts)[0] - px, gpos(g, cn, ts)[1] - py) - 200 * far(g) + rng.uniform(0, 30))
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
                    if d < 14 or d > 170: continue
                    c_ = d - 120 * far(g) + rng.uniform(0, 20)
                    if best is None or c_ < best[0]: best = (c_, g, d)
                if best is None: break
                _, g, d = best; tcur += 0.05 + d / 1100.0; path.append((g['gid'], tcur)); cur = g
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
import sabi2_v15_sky_r as SK      # v15：彩りだけが剥がれて昇る
sys.modules['sabi2_v15_sky'] = SK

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
        dx = max(x0 - 30 * K - x, 0, x - x1 - 30 * K); dy_ = max(y0 - 26 * K - y, 0, y - y1 - 26 * K)
        if dx == 0 and dy_ == 0: return 0.2
        d = math.hypot(dx, dy_)
        if d < 40 * K: return 0.2 + 0.8 * d / (40 * K)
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
        if not (-30 < x < W + 30 and -30 < y < H + 30): continue
        la = lit_a(cn, g['gid'], te) if g['li'] == 1 else None
        lf = lyr_fade(cn, x, y)
        if la and la[0] > 0.03: lit.append((g, x, y, (la[0], la[1], lf)))
        col = (92, 100, 128) if g['li'] == 1 else (70, 78, 104)
        al = int((150 if g['li'] == 1 else 120) * fade * lf)
        paste_c(lays[g['li']], glyph_tile(g['ch'], g['s'] * FK[g['li']], col + (al,)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
    img.alpha_composite(lays[0].filter(ImageFilter.GaussianBlur(1.2))); img.alpha_composite(lays[1])
    if lit:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        LP = {}
        for g, x, y, (a, col, lf) in lit:
            cc = mixc(col, (92, 100, 128), min(1.0, a * 1.25))
            s_ = g['s'] * FK[1]
            paste_c(lay, glyph_tile(g['ch'], s_ * (1.0 + 0.06 * a), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
            # 星の点（字の左上の角）。星座の線はこの点どうしを結ぶ
            sx, sy = x - s_ * 0.62, y - s_ * 0.62; A = int(255 * min(1.0, 0.25 + 0.9 * a) * lf)
            sd.rectangle([sx - 1.0, sy - 1.0, sx + 1.0, sy + 1.0], fill=(236, 246, 255, A))
            L_ = 2.5 + 3.5 * a; sd.line([(sx - L_, sy), (sx + L_, sy)], fill=col + (A // 3,)); sd.line([(sx, sy - L_), (sx, sy + L_)], fill=col + (A // 3,))
            LP[g['gid']] = (sx, sy, a * lf, col)
        for ev in EVENTS.get(cn, []):      # 星座の線：灯っている連鎖の字どうし（両端が灯っている間だけ、薄く）
            pth = [q[0] for q in ev['path']]
            for ga, gb in zip(pth, pth[1:]):
                if ga in LP and gb in LP:
                    xa, ya, aa, col = LP[ga]; xb, yb, ab, _ = LP[gb]
                    k = min(aa, ab)
                    if k > 0.04: sd.line([(xa, ya), (xb, yb)], fill=col + (int(110 * k),), width=1)
        gl = lay.filter(ImageFilter.GaussianBlur(2.0)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
        img.alpha_composite(gl); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.7))); img.alpha_composite(st); img.alpha_composite(lay)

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
            d.line([(pa[0], pa[1] + dy), (hx, hy + dy)], fill=col + (int(170 * fd),), width=2)
            if u < 1:
                A = 255; L_ = 7
                d.rectangle([hx - 1.5, hy + dy - 1.5, hx + 1.5, hy + dy + 1.5], fill=(240, 250, 255, A))
                d.line([(hx - L_, hy + dy), (hx + L_, hy + dy)], fill=col + (180,)); d.line([(hx, hy + dy - L_), (hx, hy + dy + L_)], fill=col + (180,))
    g = lay.filter(ImageFilter.GaussianBlur(1.5)); img.alpha_composite(g); img.alpha_composite(lay)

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
    sx = -FACING[cn] * 3 * K
    sh = a.transform((W, H), Image.AFFINE, (1, 0, -sx, 0, 1, K), fillcolor=0)
    edge = ImageChops.subtract(a, sh).filter(ImageFilter.GaussianBlur(0.8 * K))
    r_ = S.rec(t)
    if r_:      # 頭と肩の高さまで（下へは薄く）
        cy = P2(r_, 'neck')[1]
        grad = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(grad)
        for y in range(H): gd.line([(0, y), (W, y)], fill=int(255 * (1 - ss((y - cy - 40 * K) / (160 * K)))))
        edge = ImageChops.multiply(edge, grad)
    rim = Image.new('RGBA', (W, H), RIMC + (0,)); rim.putalpha(edge.point(lambda v: min(255, int(v * 0.85))))
    ch.alpha_composite(rim)
    return ch

# ---------------------------------------------------------------- 歌詞
def wl(name, kind, t):
    p = f"{os.environ.get('S2R_WORDS', 'out/work/sabi_words')}/{name}/{kind}/f_{int(round((t - WORDS_T0) * FPS)) + 1:04d}.png"      # [r1080] 1080 の層は S2R_WORDS
    if not os.path.exists(p): return None
    im = Image.open(p).convert('RGBA'); return im if im.size == (W, H) else im.resize((W, H))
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
        for s_ in (1.0, 0.9, 0.8, 0.72):
            for dx in range(-640, 641, 16):
                for dy in range(-360, 361, 16):
                    a0, a1 = cx + (x0 - cx) * s_ + dx, cx + (x1 - cx) * s_ + dx; b0, b1 = cy + (y0 - cy) * s_ + dy, cy + (y1 - cy) * s_ + dy
                    if a0 < 70 or a1 > W - 50 or b0 < 16 or b1 > H - 16: continue
                    fm = ci['face'][int(b0):int(b1):6, int(a0):int(a1):6].mean() / 255.0 if False else ci['facenp'][int(b0):int(b1):6, int(a0):int(a1):6].max()
                    ov = occ[int(b0):int(b1):6, int(a0):int(a1):6].mean() * 1.5 + fm * 3.0
                    if cn == 1 and b0 < H * 0.45 and a0 < W * 0.55: ov += 0.5          # 叩きつけの空き（左上）を空けておく
                    if cn == 3 and b0 < H * 0.45 and a1 > W * 0.45: ov += 0.5          # 右上
                    if b0 - 50 < my < b1 + 50 and (a0 - 260 < mx < a1 + 260): ov += 0.6         # 口の高さの横（口から出たように見える）を避ける
                    c_ = ov * 900 + (abs(dx) + abs(dy)) * 0.15 + 300 * (1 - s_)
                    if best is None or c_ < best[0]: best = (c_, dx, dy, s_)
        XF[('row', cn)] = (best[1], best[2], best[3], (cx, cy)) if best else (0, 0, 1.0, (cx, cy))
        print('LOG row', cn, bb, XF[('row', cn)][:3], flush=True)
    # 叩きつけ：着地した字の芯を、カット 1 は左上・カット 3 は右上の空きへ（口の高さより上）
    for i, (a, b) in enumerate(SLAMS):
        im, _ = slam('text', (199.9, 206.9)[i])
        bb = im.split()[3].point(lambda v: 255 if v > 200 else 0).getbbox() if im else (0, 0, W, H)
        cn = (1, 3)[i]; ci = cut_info(cn); r = S.rec((199.3, 206.3)[i]); my = P2(r, 'mouth')[1] if r else H / 2
        reg = (W * 0.04, H * 0.10, W * 0.52, min(H * 0.52, my - 30)) if i == 0 else (W * 0.57, H * 0.11, W * 0.97, min(H * 0.52, my - 30))
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        s_ = min(0.66, (reg[2] - reg[0]) / bw, (reg[3] - reg[1]) / bh)
        cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        XF[('slam', i)] = ((reg[0] + reg[2]) / 2 - cx, (reg[1] + reg[3]) / 2 - cy, s_, (cx, cy))
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse([reg[0] - 110, reg[1] - 200, reg[2] + 60, reg[3] + (130 if i == 1 else 60)], fill=255); SLAMREG[i] = m.filter(ImageFilter.GaussianBlur(30))
        print('LOG slam', i, bb, reg, XF[('slam', i)][:3], flush=True)
        XF[('slam', i)] = (0, 0, 1.0, (W / 2, H / 2))      # lyr7：層はもう最終の画角
def xform(im, xf):
    dx, dy, sc, (cx, cy) = xf
    if dx == 0 and dy == 0 and sc == 1.0: return im
    return im.transform((W, H), Image.AFFINE, (1 / sc, 0, cx - (cx + dx) / sc, 0, 1 / sc, cy - (cy + dy) / sc), resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
def face_hole(im, t, pad=0.25):
    r = S.rec(t)
    if r is None: return im
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse(face_box(r, pad), fill=255); m = m.filter(ImageFilter.GaussianBlur(12 * K))
    o = im.copy(); o.putalpha(ImageChops.multiply(im.split()[3], ImageChops.invert(m))); return o

def eye_guard(im, t, band_on=True):
    """v6anim：入ってくる叩きつけの字が目を横切らないよう、両目のまわりだけ字を抜く（着地した字は目から離れているので変わらない）"""
    r = S.rec(t)
    if r is None or 'eyeL' not in r: return im
    (xl, yl), (xr, yr) = P2(r, 'eyeL'), P2(r, 'eyeR'); d = max(30.0, math.hypot(xr - xl, yr - yl))
    m = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(m)
    rx, ry = max(0.95 * d, 44.0), max(0.75 * d, 36.0)      # 3/4 の顔では両目の間が縮むので、下限を画の px で
    for x, y in ((xl, yl), (xr, yr)): dr.ellipse([x - rx, y - ry, x + rx, y + 0.8 * ry], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(12))
    # 目の高さの帯（目のすぐ上〜顎）では、字は人物の後ろを通る（人物の覆いで抜く）。着地した字は眉より上・顔の外なので変わらない
    if band_on and 'brow' in r and 'chin' in r:
        by, cy = P2(r, 'brow')[1], P2(r, 'chin')[1]; y0 = (yl + yr) / 2 - 0.30 * (cy - (yl + yr) / 2)      # 目のすぐ上から（眉の上の前髪に乗る着地の字は抜かない）
        band = Image.new('L', (W, H), 0); ImageDraw.Draw(band).rectangle([0, y0, W, cy], fill=255); band = band.filter(ImageFilter.GaussianBlur(6))
        ca = S.img(t).split()[3].filter(ImageFilter.MaxFilter(7))
        m = ImageChops.lighter(m, ImageChops.multiply(band, ca))
    o = im.copy(); o.putalpha(ImageChops.multiply(im.split()[3], ImageChops.invert(m))); return o

def kime_hole(im, t):
    """v6：赤枠（tools/kime_search.py comp_one）と同じ顔の抜き：顔の点の箱を 32% 広げた楕円、ぼかし 12"""
    r = S.rec(t)
    if r is None: return im
    qs = [P2(r, q) for q in ('eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow', 'head', 'headtail', 'cheekL', 'cheekR') if q in r]
    x0, y0 = min(p[0] for p in qs), min(p[1] for p in qs); x1, y1 = max(p[0] for p in qs), max(p[1] for p in qs)
    pw, ph = (x1 - x0) * 0.32, (y1 - y0) * 0.32
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse([x0 - pw, y0 - ph, x1 + pw, y1 + ph], fill=255); m = m.filter(ImageFilter.GaussianBlur(12))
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
        _EM = Image.fromarray((np.clip((e - 2 * K) / max(1, L7_EDGE * K), 0, 1) ** 1.5 * 255).astype('uint8'), 'L')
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
    ra = r.split()[3].point(lambda v: 255 if v > 50 else 0).filter(ImageFilter.MaxFilter(kodd(7))).filter(ImageFilter.GaussianBlur(2.5 * K))
    u = u.copy(); u.putalpha(ImageChops.multiply(u.split()[3], ra.point(lambda v: 255 - int(v * 0.82))))
    u.alpha_composite(r); return u
def kx0(v): return v if K == 1 else v * K
def kx1(v): return v if K == 1 else (v + 1) * K - 1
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
            return [('G1', sh(cut_(rw, 0, kx1(500)), 'G1')), ('G1', cut_(rw, kx0(501), W))]
        return [('G1', sh(cut_(rw, 0, kx1(420)), 'G1')), ('G2', sh(cut_(rw, kx0(421), W), 'G2'))]
    if te < 205.25: return [('G1', rw)]
    if te < 212.35: return [('G1', cut_(rw, 0, kx1(440))), ('G2', cut_(rw, kx0(441), W))]
    if te < 219.55: return [('G2', cut_(rw, kx0(540), W)), ('G3', cut_(rw, 0, kx1(539)))]
    if te < 219.92:      # 2S-3 の残り（せゆく）は落ちきるまで 2S-3 の置き場で。2S-4 はその上から入る
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rectangle([kx0(340), kx0(360 if te < 219.65 else 400), W, H], fill=255)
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
        best = None
        for s0 in (1.0, 0.9, 0.8, 0.72):
            s_ = s0 * LYR_K
            for dx in range(-640, 641, 16):
                for dy in range(-360, 361, 16):
                    a0, a1 = cx + (x0 - cx) * s_ + dx, cx + (x1 - cx) * s_ + dx; b0, b1 = cy + (y0 - cy) * s_ + dy, cy + (y1 - cy) * s_ + dy
                    if a0 < 60 or a1 > W - 50 or b0 < 16 or b1 > H - 30: continue
                    ovs = []
                    for ci in cis:
                        fm = ci['facenp'][int(b0):int(b1):6, int(a0):int(a1):6].max()
                        ovs.append(ci['occ'][int(b0):int(b1):6, int(a0):int(a1):6].mean() * 1.5 + fm * 3.0)
                    ov = max(ovs) + 0.3 * sum(ovs) / len(ovs)
                    if g == 'G1' and b0 < H * 0.45 and a0 < W * 0.55: ov += 0.5      # 抗え！の空き（左上。叩きつけはカット 2 の頭まで残る）
                    if g == 'G2' and b0 < H * 0.45 and a1 > W * 0.45: ov += 0.5      # らららら！の空き（右上）
                    for mx, my in mouths:
                        if b0 - 50 < my < b1 + 50 and (a0 - 260 < mx < a1 + 260): ov += 0.6; break      # 口の高さの横を避ける（どのカットでも）
                    c_ = ov * 900 + (abs(dx) + abs(dy)) * 0.15 + 300 * (1 - s0)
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
                ga = rw.split()[3].filter(ImageFilter.GaussianBlur(3 * K)).point(lambda v: int(v * 0.45))
                gl = Image.new('RGBA', (W, H), (150, 200, 240, 0)); gl.putalpha(ga); img.alpha_composite(gl)
            else:
                sh = Image.new('RGBA', (W, H), (6, 8, 16, 0)); sh.putalpha(rw.split()[3].point(lambda v: int(v * 0.6)).filter(ImageFilter.GaussianBlur(6 * K)))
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
                    sh = Image.new('RGBA', (W, H), (8, 6, 4, 0)); sh.putalpha(sx.split()[3].filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.6)))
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
    if not EVENTS: build_events()
    if not XF: place_rows()
    if not GXF: place_groups()
    if not _FLT: plan_flashes()
    if L7_ROWSPLIT == '1' and not SPLIT['off']: split_offsets()
    SPLIT['on'] = L7_ROWSPLIT == '1'      # 行の置き場（GXF）は元の ROWS で決めてから分けた層に切り替える
    SK.init(sys.modules[__name__])
def render_one(f):
    t = tf(f)
    frame(t).convert('RGB').save(f'{OUTF}/f_{f:04d}.png'); return f

def comp(src_tag, out_tag, frames=None):
    src = f'out/work/sabi_conte/{src_tag}/conte' if os.path.isdir(f'out/work/sabi_conte/{src_tag}/conte') else src_tag
    outf = out_tag if out_tag.startswith('/') else f'out/work/sabi2/{out_tag}'; assert not os.path.exists(outf) or os.environ.get('V4_ADD'), outf; os.makedirs(outf, exist_ok=True)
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

# ---------------------------------------------------------------- v12：上スワイプ（2D）
# 作者（v11）「うえに登っていくのに合わせてうえにスワイプして星空の画面」→ 昇るかけらを追うように画を上へ送る：
#   人物の層は下へ SW_CH px（画の下へ抜ける）、空（星・帯・かけら・灰の字）は SW_SKY px（視差、星は空の上の本当の位置から入る）。
#   3D の振り上げ（225.9〜）はそのまま重ねる。歌詞（う）はスワイプの頭までに薄れて消える。人物には動きの速さに合わせた縦のぶれ。
SW_T = (float(os.environ.get('V12_SW0', '225.95')), float(os.environ.get('V12_SW1', '226.95')))
SW_CH = float(os.environ.get('V12_SWCH', '580')); SW_SKY = float(os.environ.get('V12_SWSKY', '230'))
LYR_OUT = (225.25, 225.85)
BLUR_F = float(os.environ.get('V12_BLUR', '0.5'))      # v12b：スワイプを 1.0 秒に縮めて人物の速さが最大 45 px／コマ → ぶれを 0.5 コマ分に
def sw_k(t):
    u = min(1.0, max(0.0, (t - SW_T[0]) / (SW_T[1] - SW_T[0]))); return u * u * u * (u * (u * 6 - 15) + 10)      # smootherstep（頭と終わりで加速度 0）
def shift_v(im, d):
    if abs(d) < 0.01: return im
    return im.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -d), resample=Image.BILINEAR, fillcolor=(0, 0, 0, 0))

# ---------------------------------------------------------------- v12d：人物の層（頭の上に余白を足した 3D の連番を使う）
# 作者（v12c）「これはレンダリングもどうにか直してね」→ カット 7 の 221.3〜は out/work/sabi_conte/s2v9_c7top/conte（画の上に余白、元の 960×540 は下の 540 行）。
#   下へ送ると余白の中の頭の上（帽子）がそのまま見える。上を薄くするごまかし（v12b2・v12c）はやめる。余白の連番が無いコマだけ元の連番（＋薄く）で描く。
END_TINT = float(os.environ.get('V14_TINT', '0.7')); TINT_T = (226.6, 227.7)      # v14：終わりの暗く沈める（v12）をやめ、間奏の頭の空の色へ
OS_DIR = os.environ.get('V12D_OS', ROOT + '/out/work/sabi_conte/s2v9_c7top/conte')
OS_LOG = []
def char_full(t, cn, te):
    """(人物の画, 上の余白の行数)。色・リムは char_layer と同じ（高さだけ違う）"""
    f = S.f(t); p = f'{OS_DIR}/f_{f:04d}.png'
    if cn == 7 and os.path.exists(p):
        im = Image.open(p).convert('RGBA')
        if im.width != W: im = im.resize((W, int(round(im.height * W / im.width))), Image.BICUBIC)      # r1080：960 の余白つきの連番を伸ばす
        Hp = im.height; off = Hp - H
        bp = f'{OS_DIR}/b_{f:04d}.png'
        if os.path.exists(bp):
            b = fit(Image.open(bp).convert('RGBA'), im.size); b.putalpha(b.split()[3].point(lambda v: int(v * 0.5))); im.alpha_composite(b)
        r, g, b_, a = im.split()
        k = tuple(min(1.0, x + 0.07) for x in TINT); kc = CUT_DIM.get(cn, 1.0); k = tuple(x * kc for x in k)
        im = Image.merge('RGBA', (r.point(lambda v: v * k[0]), g.point(lambda v: v * k[1]), b_.point(lambda v: v * k[2]), a))
        sx = -FACING[cn] * 3 * K
        sh = a.transform((W, Hp), Image.AFFINE, (1, 0, -sx, 0, 1, K), fillcolor=0)
        edge = ImageChops.subtract(a, sh).filter(ImageFilter.GaussianBlur(0.8 * K))
        r_ = S.rec(t)
        if r_:
            cy = P2(r_, 'neck')[1] + off
            yy = np.arange(Hp, dtype=np.float32)[:, None]; u = np.clip((yy - cy - 40 * K) / (160 * K), 0, 1); gr = (255 * (1 - u * u * (3 - 2 * u))).repeat(W, 1)
            edge = ImageChops.multiply(edge, Image.fromarray(gr.astype('uint8')))
        rim = Image.new('RGBA', (W, Hp), RIMC + (0,)); rim.putalpha(edge.point(lambda v: min(255, int(v * 0.85))))
        im.alpha_composite(rim)
        return im, off
    ch0 = char_layer(t, cn)
    if cn == 7 and sw_k(te) > 0:      # 余白の連番が無いコマ：v12c と同じく上を薄く
        OS_LOG.append(f)
        a0 = np.asarray(ch0.split()[3]).astype(np.float32); fh = min(56.0 * K, max(6.0 * K, SW_CH * sw_k(te) * 0.9)); a0 *= np.clip(np.arange(H, dtype=np.float32) / fh, 0, 1)[:, None] ** 1.5
        ch0 = ch0.copy(); ch0.putalpha(Image.fromarray(a0.astype('uint8')))
    return ch0, 0
def crop_shift(P, off, d):
    """余白つきの画から、下へ d 送った 960×540 を切り出す（元の画は下の 540 行）"""
    if off == 0 and abs(d) < 0.01: return P
    return P.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, off - d), resample=Image.BILINEAR, fillcolor=(0, 0, 0, 0))
def frame(t, parts=None):
    cn = S.cut(t); te = teff(t)
    k = sw_k(te) if cn == 7 else 0.0
    dch = SW_CH * k; dsk = SW_SKY * k
    dy = tilt_dy(t, cn) + dsk
    SK.EXTRA_DY = dsk
    P, off = char_full(t, cn, te)
    if dch > 0.5:      # 縦のぶれ（BLUR_F コマ分、写しは 1.5 px ごと）
        k0 = sw_k(te - BLUR_F / FPS) if cn == 7 else 0.0; d0 = SW_CH * k0
        n = max(1, min(24, int(abs(dch - d0) / 1.5) + 1))
        acc = np.zeros((H, W, 4), np.float32)
        for i in range(n):
            dd = dch + (d0 - dch) * i / max(1, n - 1) if n > 1 else dch
            a_ = np.asarray(crop_shift(P, off, dd)).astype(np.float32); a_[..., :3] *= a_[..., 3:4] / 255.0; acc += a_
        acc /= n; rgb = np.where(acc[..., 3:4] > 0, acc[..., :3] / np.maximum(acc[..., 3:4] / 255.0, 1e-3), 0)
        ch = Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), acc[..., 3:4]], 2).astype('uint8'), 'RGBA')
    else: ch = crop_shift(P, off, dch)
    img, M = SK.sky(t, te, cn, dy, ch)
    if parts is not None: parts['sky'] = img.copy(); parts['M'] = M
    draw_field(img, t, cn, dy)
    fr_ = SK.frags(t, te, cn, dy)
    if fr_ is not None: img.alpha_composite(fr_)
    sp_ = SK.spill(t, te, cn, dy)
    if sp_ is not None: img.alpha_composite(sp_)
    if parts is not None: parts['spill'] = sp_
    draw_threads(img, t, cn, dy)
    if cn == 7:      # v14：終わりの空の色を間奏の頭へ寄せる（昇る星はその上）
        kt = END_TINT * ss((te - TINT_T[0]) / (TINT_T[1] - TINT_T[0]))
        if kt > 0.001: img = Image.blend(img, SK.ref_tone(), kt)
        rs = SK.risers(te, cn)
        if rs is not None: img.alpha_composite(rs)
    SK.halo(img, ch)
    img.alpha_composite(ch)
    img = roll(img, ROLL.get(cn, 0.0))
    lk = 1.0 - ss((te - LYR_OUT[0]) / (LYR_OUT[1] - LYR_OUT[0])) if cn == 7 else 1.0
    if lk > 0.001:
        if lk < 0.999:
            ly = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_lyrics(ly, t, cn)
            ly.putalpha(ly.split()[3].point(lambda v: int(v * lk))); img.alpha_composite(ly)
        else: draw_lyrics(img, t, cn)
    return img

# ---------------------------------------------------------------- v12c：パンの速さ・形は空の側（SK.pan_k）に揃える
# 作者「ワイプ遅くしてほしい。上がる速度に合わせて上を見せてほしいの」→ 224.6〜227.4 でゆっくり。人物は PAN_CH、空は PAN_SKY（視差）。
sw_k = SK.pan_k; SW_T = SK.PAN_T; SW_CH = SK.PAN_CH; SW_SKY = SK.PAN_SKY
BLUR_F = float(os.environ.get('V12_BLUR', '0.3'))      # 遅いのでぶれは軽く

# ---------------------------------------------------------------- v15：彩りだけが剥がれて昇る（frame を置き換え）
# ・空のずれ（背景の星・帯・端の字）＝ v14 と同じ（3D の振り上げ＋パン 260 px）。色の星・崩れの粒はカメラと一緒に昇る。灰の字は空の 0.5 倍で下へ（中間の速さの層）。
# ・人物の 2D の送りは「う」（〜227.72）の間に顔を画から出さない量だけ：227.5 で目が画の下の縁、227.71 で帽子と前髪の上だけが残る（V15_CH*）。
# ・奥のぼけた灰の字と歌詞の影の行（ぼけた四角）はカット 7 では描かない。声の色は歌の間は薄めない（剥がれるまで灯ったまま）。
CH_KEYS = [(t_, v_ * K) for t_, v_ in ((221.47, 0.0), (225.85, 20.0), (227.0, 70.0), (227.5, 120.0), (227.72, 190.0))]      # 人物の 2D の送り（px）。間は速さが滑らかにつながる補間
def ch_shift(t):
    ts = np.array([k[0] for k in CH_KEYS]); vs = np.array([k[1] for k in CH_KEYS])
    if t <= ts[0]: return 0.0
    if t >= ts[-1]: return float(vs[-1])
    from scipy.interpolate import PchipInterpolator
    global _CHI
    try: _CHI
    except NameError: _CHI = PchipInterpolator(ts, vs)
    return float(_CHI(t))
def dyf(t): return tilt_dy(t, 7) + SW_SKY * sw_k(t)
def lit_a(cn, gid, t):
    v = LIT.get(cn, {}).get(gid)
    if v is None or t < v[0]: return None
    ta, col = v; el = t - ta
    a = min(1.0, el / 0.10) * (0.35 + 0.65 * math.exp(-max(0.0, el - 0.4) / 2.6))
    if cn == 6: a *= 1 - 0.7 * ss((t - 216.4) / 2.6)
    if cn == 7:
        a = max(a, 0.55)      # v15：歌の間は薄めない
        tr = SK.GREL.get(gid)
        if tr is not None:
            if t >= tr + 0.06: return None      # 彩りが剥がれた
            if t >= tr - 0.09: a = min(1.0, a * 1.8)      # 離れる 2〜3 コマ前から明るく
    return a, col
_rp0 = row_pieces
def row_pieces(kind, te):
    if kind == 'ghost' and te >= 219.6: return []      # v15：カット 7 は歌詞の影の行（ぼけた四角）を描かない
    return _rp0(kind, te)
def gstate(g, te):
    """端の字の (x, y, 灰の濃さ倍率)。剥がれた字は空の 0.5 倍で下へ流れ、0.5〜1 秒で消える"""
    x, y = gpos(g, 7, te); tr = SK.GREL.get(g['gid'])
    if tr is None or te < tr: return x, y + dyf(te), 1.0
    life = 0.5 + 0.5 * ((g['gid'] * 7919) % 100) / 100.0
    k = 1 - ss((te - tr - 0.15) / life)
    return x, y + dyf(tr) + 0.5 * (dyf(te) - dyf(tr)), k
def draw_field_v15(img, t):
    te = teff(t); F = field(7); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lit = []
    for g in F:
        if g['li'] == 0: continue      # 奥のぼけた灰の字は描かない
        x, y, k = gstate(g, te)
        if k < 0.01 or not (-30 < x < W + 30 and -30 < y < H + 30): continue
        lf = lyr_fade(7, x, y); la = lit_a(7, g['gid'], te)
        if la and la[0] > 0.03: lit.append((g, x, y, la, lf))
        rel = SK.GREL.get(g['gid']) is not None and te >= SK.GREL[g['gid']]
        al = int((150 if not rel else 190) * 0.45 * lf * k)      # 剥がれた字は少しはっきりした灰で残る
        paste_c(lay, glyph_tile(g['ch'], g['s'] * FK[1], (100, 108, 132) + (al,)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
    img.alpha_composite(lay)
    if lit:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        for g, x, y, (a, col), lf in lit:
            cc = mixc(col, (92, 100, 128), min(1.0, a * 1.25)); s_ = g['s'] * FK[1]
            paste_c(lay, glyph_tile(g['ch'], s_ * (1.0 + 0.06 * a), cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * lf),)).rotate(g['rot'], resample=Image.BICUBIC), x, y)
            sx, sy = x - s_ * 0.62, y - s_ * 0.62; A = int(255 * min(1.0, 0.25 + 0.9 * a) * lf)
            sd.rectangle([sx - 1.0, sy - 1.0, sx + 1.0, sy + 1.0], fill=(236, 246, 255, A))
        gl = lay.filter(ImageFilter.GaussianBlur(2.0)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
        img.alpha_composite(gl); img.alpha_composite(st); img.alpha_composite(lay)
# 歌詞の字が消える所から白い粒 1〜2（舞・う など）
LMOTE = []
def plan_lyric_motes():
    from scipy import ndimage
    comps = {}
    for f in range(fo(224.4), fo(227.71) + 1, 3):
        t = tf(f); ly = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_lyrics(ly, t, 7)
        a = np.asarray(ly.split()[3]) > 80; lab, n = ndimage.label(ndimage.binary_dilation(a, iterations=3))
        cs = []
        for i in range(1, n + 1):
            ys, xs = np.nonzero((lab == i) & a)
            if len(xs) > 30: cs.append((float(xs.mean()), float(ys.mean())))
        comps[f] = cs
    rng = np.random.default_rng(1517); fs = sorted(comps)
    for f0, f1 in zip(fs, fs[1:]):
        for (x, y) in comps[f0]:
            if not any(math.hypot(x - x2, y - y2) < 40 for x2, y2 in comps[f1]):
                for j in range(int(rng.integers(1, 3))):
                    LMOTE.append(dict(tb=tf(f0) + 0.06 + 0.1 * j, x=x + rng.normal(0, 6), y=y + rng.normal(0, 6), v=rng.uniform(40, 60), life=rng.uniform(1.2, 1.8), ph=rng.uniform(0, 6.3)))
    print('LOG lyric motes', len(LMOTE), flush=True)
def lyric_motes(te):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); any_ = False
    for r in LMOTE:
        u = te - r['tb']
        if u <= 0 or u > r['life']: continue
        x = r['x'] + 5 * math.sin(2.2 * u + r['ph']); y = r['y'] - r['v'] * u; a = ss(u / 0.2) * (1 - ss((u - 0.6 * r['life']) / (0.4 * r['life'])))
        Ai = int(235 * a); s = 2.4; d.rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=(240, 246, 255, Ai)); any_ = True
    if not any_: return None
    g = lay.filter(ImageFilter.GaussianBlur(1.2)); out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay); return out
END_TINT = float(os.environ.get('V15_TINT', '0.8'))
_V15P = []
def frame(t, parts=None):
    if not _V15P: SK.plan_v15(sys.modules[__name__]); plan_lyric_motes(); _V15P.append(1)
    cn = S.cut(t); te = teff(t)
    dsk = SW_SKY * sw_k(te); dy = tilt_dy(t, cn) + dsk; SK.EXTRA_DY = dsk
    dch = ch_shift(te); P, off = char_full(t, cn, te)
    d0 = ch_shift(te - 0.3 / FPS)
    if abs(dch - d0) > 1.5 * K:      # 速い所だけ軽い縦のぶれ
        n = int(abs(dch - d0) / 1.5) + 1; acc = np.zeros((H, W, 4), np.float32)
        for i in range(n):
            a_ = np.asarray(crop_shift(P, off, dch + (d0 - dch) * i / (n - 1))).astype(np.float32); a_[..., :3] *= a_[..., 3:4] / 255.0; acc += a_
        acc /= n; rgb = np.where(acc[..., 3:4] > 0, acc[..., :3] / np.maximum(acc[..., 3:4] / 255.0, 1e-3), 0)
        ch = Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), acc[..., 3:4]], 2).astype('uint8'), 'RGBA')
    else: ch = crop_shift(P, off, dch)
    img, M = SK.sky(t, te, cn, dy, ch)
    draw_field_v15(img, t)
    bg_ = SK.band_grey(te, sys.modules[__name__], dyf)
    if bg_ is not None: img.alpha_composite(bg_)
    kt = END_TINT * ss((te - 226.6) / 1.1)
    if kt > 0.001: img = Image.blend(img, SK.ref_tone(), kt)
    sp_ = SK.spill_points(t, te, cn, dy)
    if sp_ is not None: img.alpha_composite(sp_)
    cs = SK.colour_stars(te, sys.modules[__name__], dyf)
    if cs is not None: img.alpha_composite(cs)
    lm = lyric_motes(te)
    if lm is not None: img.alpha_composite(lm)
    SK.halo(img, ch); img.alpha_composite(ch)
    draw_lyrics(img, t, cn)
    return img
