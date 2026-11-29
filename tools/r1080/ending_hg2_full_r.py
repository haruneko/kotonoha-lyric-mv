"""[r1080 11-26 T12] tools/ending_hg2_full.py（1A′ 後半の 2D、通しの F8 の素 C8）の倍率版。元は変えない。
倍率 K ＝ 世界の層の高さ / 360（640×360 で決めた見え）。画素で書いていた値だけ K 倍にする（docs/code_review_fable_v51.md §4-3）：
  - OFF1（A1R-1 のずらし、今は 0,0）×K、f_0204〜0212 の「下へ落ちていく残りの字」の境 y=216 → 216K
  - 暈（HALO）の maximum_filter size 11 → 11K、gaussian σ9 → 9K
  - 歌詞の影 σ7 → 7K
  ほか（WHITE・HALO・HALO_T0・WFADE・色・α）は同じ。K=1 なら元と同じ式・同じ値（画素一致を確かめる）。
世界・歌詞の層は同じ大きさであること（1080：世界 out/work/r1080/a1r/world_v61b、歌詞 out/work/r1080/a1/text_h2＝lyric_fall_up の a1c_h2 の計画）。
[end2 11-27] 作者（1080 の通し）「最後の暗転が惜しい。動画止めるの早すぎ、全尺動画動かしたうえで暗転しないとダメだよ」→ 7459 で止めず 7497 まで描く。
  世界は f_0721 まで描き足した物（WD に f_0684〜0721 があること）。歌詞の層は A1 の f_0707 から突風で吹き上がる（1A′ では使えない）ので、
  LTAIL=i_a,f_b,i_e を渡すと i>i_a で歌詞のコマを f=(i_a−6776)＋… と遅くしながら進め（速さ 1 から線形に落とし、i_e で f_b に着く＝「る」が落ち着く）、
  コマの間は前後のコマを α を掛けた色で混ぜる。LTAIL なしなら元と同じ。
usage: uv run --with pillow --with numpy --with scipy python3 tools/r1080/ending_hg2_full_r.py <world_dir> <lyr_dir> <out_dir> [i0 i1]   → <out_dir>/C_<i>.png（撮影処理の前）"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ND
WD, LD, OD = sys.argv[1:4]
I0, I1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (6883, 7459)
DK = 6776
HALO = float(os.environ.get('HALO', 0.6)); HALO_T0 = float(os.environ.get('HALO_T0', 303.9))
WHITE = os.environ.get('WHITE', '1') == '1'
WF = tuple(int(v) for v in os.environ['WFADE'].split(',')) if os.environ.get('WFADE') else None
OFF1_480 = tuple(int(v) for v in os.environ.get('OFF1', '0,0').split(','))   # 640×360 の画素で書く
def shift(x, dx, dy):
    o = np.zeros_like(x); H, W = x.shape[:2]
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    o[yd, xd] = x[ys, xs]; return o
SH = np.array((3, 4, 12), np.float32)
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
os.makedirs(OD, exist_ok=True)
LT = tuple(int(v) for v in os.environ['LTAIL'].split(',')) if os.environ.get('LTAIL') else None
def lyr(i):
    f = i - DK
    if not LT or i <= LT[0]: return np.asarray(Image.open(f'{LD}/f_{f:04d}.png').convert('RGBA')).astype(np.float32)
    n = LT[2] - LT[0]; fa = LT[0] - DK; re = 2.0 * (LT[1] - fa) / n - 1.0; d = i - LT[0]
    fl = fa + d - (1.0 - re) / 2.0 * d * d / n; f0 = int(np.floor(fl)); u = fl - f0
    a = np.asarray(Image.open(f'{LD}/f_{f0:04d}.png').convert('RGBA')).astype(np.float32)
    if u < 1e-6: return a
    b = np.asarray(Image.open(f'{LD}/f_{f0 + 1:04d}.png').convert('RGBA')).astype(np.float32)
    al = a[..., 3:] * (1 - u) + b[..., 3:] * u
    c = (a[..., :3] * a[..., 3:] * (1 - u) + b[..., :3] * b[..., 3:] * u) / np.maximum(al, 1e-3)
    return np.concatenate([c, al], -1)
K = None
for i in range(I0, I1 + 1):
    f = i - DK; t = (i - 1) / 24.0
    w = np.asarray(Image.open(f'{WD}/f_{f:04d}.png').convert('RGB')).astype(np.float32)
    l = lyr(i)
    if K is None:
        Hh, Ww = w.shape[:2]; assert Hh % 360 == 0 and Ww * 9 == Hh * 16, (Ww, Hh); K = Hh // 360
        assert l.shape[:2] == w.shape[:2], (l.shape, w.shape)
        OFF1 = (OFF1_480[0] * K, OFF1_480[1] * K); YC = 216 * K; MF = 11 * K; SG_H = 9.0 * K; SG_S = 7.0 * K
        if K == 1: SG_H, SG_S = 9, 7            # 元と同じ型（int）で渡す
        print('K', K, 'OFF1', OFF1, 'YC', YC, 'MF', MF, 'sig', SG_H, SG_S, flush=True)
    if f < 204: l = shift(l, *OFF1)
    elif f <= 212:
        lo = l.copy(); lo[:YC] = 0; l = l.copy(); l[YC:] = 0; l = np.maximum(l, shift(lo, *OFF1))
    if WHITE:
        y = l[..., 0] * 0.30 + l[..., 1] * 0.59 + l[..., 2] * 0.11
        l = l.copy(); l[..., 0] = l[..., 1] = l[..., 2] = np.minimum(255, y * 1.04)
    a = l[..., 3] / 255.0
    k = HALO * sm((t - HALO_T0) / 0.8)
    if k > 0:
        m = ND.gaussian_filter(ND.maximum_filter(a, size=MF), SG_H)
        m = np.clip(m * 2.2, 0, 1)[..., None]
        bg = np.array((14, 16, 34), np.float32)
        w = w * (1 - k * m) + np.minimum(w, bg) * (k * m)
    if WF and WF[0] <= i <= WF[2]:
        w = w * (0.0 if i <= WF[1] else sm((i - WF[1]) / (WF[2] - WF[1] + 1)))
    s = ND.gaussian_filter(a * 0.7, SG_S)[..., None]
    w = w * (1 - s) + SH * s
    w = w * (1 - a[..., None]) + l[..., :3] * a[..., None]
    Image.fromarray(np.clip(w, 0, 255).astype(np.uint8)).save(f'{OD}/C_{i}.png')
    if i % 48 == 0: print('LOG', i, round(t, 2), flush=True)
