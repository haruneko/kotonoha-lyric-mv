"""[v67 11-26] 3S の終わり「彩りが／ららららららら」を句ごと（彩りが／刹那の／間に／舞う）に、上から落として空いた所に置く 2D の歌詞層。
作者 11-26（v63 を見て）「文字の動き死ぬほどキモい。「彩りが」「刹那の」「間に」「舞う」のそれぞれの文字の時にどこに置けばいいかから逆算して文字を上から落として。」
  ・字の絵は今の行の層（Blender の text 層、V6.line_layers）から句ごとに切り出す（字形・色・点灯・ふわふわは他の 3S の行と同じ）。
    句の字がそろって「家」にいるコマ（層の中で落ち始める前）だけを使い、その外は一番近いそろったコマで止める。
  ・置き場（mode pplan）：句が着いてから退き始めるまでの全コマで、人物（W3 の c_ の α を膨らませた物）と、頭・顔・首・肩（proj_anim から、4 倍の重み）に重ならない所。
    同時に出ている前の句の箱とも重ねない。置き場は句ごとに一つで、着いた後は動かさない。
  ・入り：画の上の外から真下へ 0.44 秒で落ちて着く（QUAD の減速）。着地のクッション（tools/lyrics.py cushion と同じ形：着地 3 コマ前から沈み、+2 コマで最も深く縦 0.92・横 1.05、+12 コマで戻る。沈み＝字の大きさ×0.16）。
  ・退き：真下へ（put_falls と同じ速さ：29 コマで 335 px の 2 乗）、回さない・横に動かさない、画の下へ抜ける。
句の時刻（build/lines.json の 3S-4）：彩 276.18／刹 277.94／間 279.71／舞 280.29（う 280.59〜283.16）。"""
import json, math
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

W = int(__import__('os').environ.get('S3R_W', '480')); H = W * 9 // 16; R = W / 480.0      # r1080：画素の値は R 倍（置き場 spots は 480 の座標のまま渡し、ここで R 倍）
def RI(v): return int(round(v * R))
def MF(k): return 2 * int(round((k - 1) / 2 * R)) + 1
# 句：(名前, 歌い始め＝着く時刻, 入りの始め, 退きの始め)
PH = [('彩りが', 276.60, 276.21, 278.45),
      ('刹那の', 277.94, 277.50, 280.21),
      ('間に',   279.71, 279.27, 280.75),
      ('舞う',   280.29, 279.85, 280.85)]
import os
if os.environ.get('V67_PHV') == '2':      # v63d（作者「間にを左、舞うを右」）：舞う が右上で 刹那の の上に積み重ならないよう、刹那の を 279.75（の を歌い終えた所）に退かせ、舞う は 280.01 から落として 280.45 に着く
    PH = [('彩りが', 276.60, 276.21, 278.45), ('刹那の', 277.94, 277.50, 279.75), ('間に', 279.71, 279.27, 280.75), ('舞う', 280.45, 280.01, 280.95)]
SHK = {kv.split(':')[0]: float(kv.split(':')[1]) for kv in os.environ['V67_SHK'].split(',')} if os.environ.get('V67_SHK') else {}      # 句ごとの締まった影の強さ（v63f：間に:0.8）
T_IN = 0.44
REF_F = 6660          # 句の字の切り分けの基準のコマ（全部の字が着いている）
ROW_Y = 103.0         # 1 行目（彩りが）と 2 行目の境（重心の y）

def comps(a):
    lab, n = ndi.label(a > 20)
    out = []
    for i, s in enumerate(ndi.find_objects(lab), 1):
        m = lab[s] == i
        ys, xs = np.nonzero(m)
        out.append((i, s, ys.mean() + s[0].start, xs.mean() + s[1].start, m.sum()))
    return lab, out

def split_x(a):
    """2 行目の 3 句の境（刹那の｜間に｜舞う）。の と 間 の間は列の字の量の谷。に と 舞 は字が触れて一つの塊になるコマがあるので、
    舞 の右の縁（う の手前）から 舞 の幅（37 px）を引いた列で切る"""
    r = (a[RI(100):RI(165)] > 20).sum(0).astype(float)
    b1 = RI(214) + int(np.argmin(r[RI(214):RI(232)]))
    cols = np.nonzero(r[RI(280):RI(329)] > 0)[0]
    b2 = (RI(280) + int(cols.max()) - RI(37)) if len(cols) else RI(287)
    return b1, b2

def phrase_alpha_rgba(img):
    """層の 1 コマ（RGBA 480×270）→ 句ごとの RGBA（画全体の大きさ、他の句は消す）。1 行目は塊ごと、2 行目は列で切る"""
    a = np.asarray(img.split()[3]).astype(np.uint8)
    lab, cs = comps(a); b1, b2 = split_x(a)
    sel = {p[0]: np.zeros((H, W), bool) for p in PH}
    XX = np.arange(W)[None, :]
    for i, s, cy, cx, n in cs:
        if not (40 * R < cy < 175 * R and 110 * R < cx < 370 * R): continue      # 家から外れた（落ちている）字は使わない
        m = lab == i
        if cy < ROW_Y * R: sel['彩りが'] |= m
        else:
            sel['刹那の'] |= m & (XX < b1); sel['間に'] |= m & (XX >= b1) & (XX < b2); sel['舞う'] |= m & (XX >= b2)
    arr = np.asarray(img).copy(); res = {}
    for k, m in sel.items():
        q = arr.copy(); q[..., 3] = np.where(m, q[..., 3], 0); res[k] = q
    return res

class Phrases:
    def __init__(self, line_text, tF, F0=6600, F1=6800):
        """line_text(t) → 層の text の RGBA。句ごとに、字のそろったコマの絵を集める。
        r1080：画全体の句ごとの RGBA を全コマ持つと 1080 で数 GB になるので、基準のコマで箱を決めてから、箱（＋余白）の切り抜きだけ持つ（480 では前と同じ画素）"""
        self.tF = tF; self.frames = {}; self.mass = {k: {} for k, *_ in PH}; self.cen = {k: {} for k, *_ in PH}
        pr = phrase_alpha_rgba(line_text(tF(REF_F))); self.box = {}; p = RI(4)
        for k in pr:
            a = pr[k][..., 3]; ys, xs = np.nonzero(a > 20)
            self.box[k] = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        for F in range(F0, F1 + 1):
            im = line_text(tF(F))
            if im is None: continue
            pr = phrase_alpha_rgba(im); self.frames[F] = {}
            for k in pr:
                self.mass[k][F] = float(pr[k][..., 3].sum())
                self.cen[k][F] = ndi.center_of_mass(pr[k][..., 3]) if self.mass[k][F] > 0 else (0, 0)
                x0, y0, x1, y1 = self.box[k]
                self.frames[F][k] = Image.fromarray(pr[k]).crop((x0 - p, y0 - p, x1 + p, y1 + p))
        self.ok = {}; self.good = {}
        for k in self.mass:
            ref = self.mass[k][REF_F]; rc = self.cen[k][REF_F]
            g = []
            for F, m in self.mass[k].items():
                if abs(m - ref) > 0.12 * ref or m <= 0: continue
                c = self.cen[k][F]
                if abs(c[0] - rc[0]) < 3 * R and abs(c[1] - rc[1]) < 3 * R: g.append(F)
            g = sorted(g); self.good[k] = np.array(g); self.ok[k] = (g[0], g[-1])
    def sprite(self, k, F):
        g = self.good[k]; le = g[g <= F]; F = int(le[-1]) if len(le) else int(g[0])
        return self.frames[F][k]

def pos(k, t, spot, size):
    """句 k の時刻 t の左上（画）と縦横の倍率。spot＝着いた所の左上。描かない時は None"""
    name, t_land, t_in, t_out = next(p for p in PH if p[0] == k)
    sw, sh = size; x, y = spot
    if t < t_in: return None
    if t < t_land:
        u = (t - t_in) / (t_land - t_in); e = 1 - (1 - u) ** 2
        y0 = -sh - 6 * R; return (x, y0 + (y - y0) * e, 1.0, 1.0)
    if t < t_out:
        f = (t - t_land) * 24; dip = 0.16 * sh * 0.75
        if f < 2: w = math.sin(f / 2 * math.pi / 2)
        elif f < 12: w = 0.5 + 0.5 * math.cos((f - 2) / 10 * math.pi)
        else: w = 0.0
        return (x - sw * 0.05 * w / 2, y + dip * w + sh * 0.08 * w, 1 + 0.05 * w, 1 - 0.08 * w)
    n = (t - t_out) * 24; d = 335.0 * R * (n / 29.0) ** 2
    if y + d >= H: return None
    return (x, y + d, 1.0, 1.0)

def draw(img, P, spots, t):
    """img（RGBA 480×270）に句を置く。影は put_lines と同じ（α×0.7、σ4 相当）"""
    F = int(round(t * 24))
    for k, *_ in PH:
        sp = P.sprite(k, F); r = pos(k, t, (spots[k][0] * R, spots[k][1] * R), sp.size)
        if r is None: continue
        x, y, sx, sy = r
        if sx != 1 or sy != 1: sp = sp.resize((max(1, round(sp.width * sx)), max(1, round(sp.height * sy))), Image.BICUBIC)
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); L.paste(sp, (int(round(x)), int(round(y))), sp)
        sh = Image.new('RGBA', (W, H), (8, 9, 14, 0)); sh.putalpha(L.split()[3].point(lambda v: int(v * 0.7)).filter(ImageFilter.GaussianBlur(4 * R)))
        img.alpha_composite(sh)
        if k in SHK:      # v63f：明るい地（髪）の上だけ、字のすぐ下に締まった影を足す（地の明るさ 0.45〜0.75 で 0→1）
            bg = np.asarray(img.convert('L').filter(ImageFilter.GaussianBlur(6 * R))).astype(float) / 255
            wgt = np.clip((bg - 0.45) / 0.30, 0, 1) * SHK[k]
            a2 = np.asarray(L.split()[3].filter(ImageFilter.MaxFilter(MF(3))).filter(ImageFilter.GaussianBlur(1.6 * R))).astype(float) * wgt
            sh2 = Image.new('RGBA', (W, H), (8, 9, 14, 0)); sh2.putalpha(Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8)))
            img.alpha_composite(sh2)
        img.alpha_composite(L)

def prot_mask(e, YY, XX):
    m = np.zeros((H, W))
    if not e: return m
    q = lambda k: np.array(e[k]['uv'][:2]) * (W, H)
    hc = (q('head') + q('headtail')) / 2; r = 0.55 * np.linalg.norm(q('headtail') - q('chin')) + 6
    m[(XX - hc[0]) ** 2 + (YY - hc[1]) ** 2 < r * r] = 1
    for a, b in (('shoulderL', 'neck'), ('neck', 'shoulderR'), ('neck', 'chin')):
        pa, pb = q(a), q(b); d = pb - pa; L2 = max(1e-6, d @ d)
        u = np.clip(((XX - pa[0]) * d[0] + (YY - pa[1]) * d[1]) / L2, 0, 1)
        dd = (XX - pa[0] - u * d[0]) ** 2 + (YY - pa[1] - u * d[1]) ** 2
        m[dd < (0.4 * r) ** 2] = 1
    return m

def plan(P, src, foff=6049, hw=4.0, log=print, fixed=None, side=None, PM=8):
    """句ごとに置き場（左上）を決める。src＝3D の conte（c_####.png、proj_anim.json）。
    fixed＝{句: (x, y)} はそのまま使う。side＝{句: 'L'|'R'}：箱の中心を画の左半分／右半分に限る（作者 11-26「間にを左、舞うを右ならいいんじゃないかな？」）"""
    from scipy.signal import fftconvolve
    PJ = json.load(open(f'{src}/proj_anim.json')); YY, XX = np.mgrid[0:H, 0:W]
    spots = {}; placed = []
    for k, t_land, t_in, t_out in PH:
        sp = P.sprite(k, int(round(t_land * 24))); sw, sh = sp.size
        ta = (np.asarray(sp.split()[3]).astype(float) / 255 > 0.08).astype(float)
        tot = ta.sum(); acc = np.zeros((H - sh + 1, W - sw + 1))
        Fs = list(range(int(math.ceil(t_land * 24)), int(t_out * 24) + 1))
        if fixed and k in fixed:
            x, y = fixed[k]; spots[k] = (int(x), int(y)); placed.append((k, (int(x), int(y), sw, sh), int(t_land * 24), int(t_out * 24) + int(os.environ.get("V67_PT", "26"))))
            log(f'LOG spot {k} ({x},{y}) size {sw}x{sh} fixed'); continue
        for F in Fs:
            ca = np.asarray(Image.open(f'{src}/c_{F - foff:04d}.png').split()[3]).astype(float) / 255
            ca = ndi.maximum_filter(ca, 11) + hw * prot_mask(PJ.get(str(F - foff)), YY, XX)
            for (pk, (px, py, pw, ph), a, b) in placed:      # 同時に出ている句の箱（余白 8 px）
                if a <= F <= b: ca[max(0, py - PM):py + ph + PM, max(0, px - PM):px + pw + PM] += 3
            acc += fftconvolve(ca, ta[::-1, ::-1], mode='valid') / tot
        acc /= len(Fs)
        m = 6      # 画の縁から 6 px
        yy, xx = np.mgrid[0:acc.shape[0], 0:acc.shape[1]]
        pen = np.where((xx < m) | (yy < m) | (xx > acc.shape[1] - m) | (yy > acc.shape[0] - m), 1e3, 0)
        pen += 0.02 * np.abs(yy + sh / 2 - 0.32 * H) / H      # ごく少し、上の方
        if side and k in side: pen += np.where((xx + sw / 2 < W / 2) == (side[k] == 'L'), 0, 1e3)
        c = acc + pen; y, x = np.unravel_index(np.argmin(c), c.shape)
        spots[k] = (int(x), int(y)); placed.append((k, (int(x), int(y), sw, sh), int(t_land * 24), int(t_out * 24) + int(os.environ.get("V67_PT", "26"))))
        log(f'LOG spot {k} ({x},{y}) size {sw}x{sh} overlap {acc[y, x]:.3f} frames {Fs[0]}-{Fs[-1]} ok {P.ok[k]}')
    return spots
