"""[r1080 11-26] 3S（通しのコマ 6143〜）の 2D を、今の通し（v62j の 3S＝out/work/sabi3_rim59r/comp、tools/splice_v59r.sh）と同じ作りで、解像度を替えて描く。
元の塔：tools/sabi3_rim59r.py（RIM_K=0.75）→ tools/sky_lift55_3s.py（SKY_K=2.0）→ sabi3_v16 → v15 → v14b → v14 → v13 → v12 → palette_amber_3s → sabi3_v7 → sabi3_v6c_end。
ここでは同じ塔の倍率版（tools/r1080/s3r/s3r_*.py、R＝S3R_W/480 で画素の値を伸ばす）を読み込み、空の持ち上げと琥珀の縁を同じ値で掛ける。元のスクリプトは変えない。
  S3R_W     画の幅（既定 480＝元と同じ画素。1080 は 1920）
  S3R_OUT   出力先（新しい名前、必須。既にあれば止まる。S3R_ADD=1 で続きから）→ <OUT>/F_<n>.png
  S3R_A／S3R_B   人物の層（既定は 480 の s3v12_A・s3v16_B）
  S5_LINES／S5_SLAM   行の歌詞層・叩きつけの層（out/work/ からの相対。既定は 480 の層）
  S3R_XF    行の置き場（480 の座標の json {cut: [cx, cy, tx, ty, s]}）。R 倍して固定する（1080 で置き場を探し直さない）
  S3R_XFLOG 計算した置き場を 480 の座標で json に書く（480 の確かめの時）
usage: S3R_W=1920 S3R_OUT=… uv run --with pillow --with numpy --with scipy --with matplotlib python3 tools/r1080/s3r/s3r_run.py Fa Fb
  ※ 字の板の型の控え（sabi3_v7 の gtile は大きさを 0.1 px に丸めて覚える）があるので、画素まで同じにするには元と同じ区切りで走らせる：
     6143 6322／6323 6501／6502 6680（元：tools/splice_v59r.sh の 4 区切り、2 つ目からは頭の 1 コマを捨てる）。違う区切りでは字の大きさが 0.1 px 未満ずれる所がある（16/477 コマ、最大 78/255 の小さな所）。
  Fa が 6143 より後なら Fa−1 を先に描いて捨てる（元も区切りの頭の 1 コマを捨てていた：カメラの持ち越しなど、前のコマの状態を揃えるため）"""
import json, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, ROOT + '/tools')
OUT = os.environ['S3R_OUT']; assert not os.path.exists(OUT) or os.environ.get('S3R_ADD'), OUT
os.environ.setdefault('SKY_K', '2.0'); os.environ['S16_RIM'] = 'off'
if os.environ.get('S3R_A'): os.environ['S7_A'] = os.environ['S3R_A']
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
import s3r_v16 as C16
C14b = C16.C15.C14b; C14 = C14b.C14; PS = C14.PS; V6 = C16.V6; R = V6.R
assert V6.W == int(os.environ.get('S3R_W', '480'))

# ---- tools/sky_lift55_3s.py：空の地を SKY_K 倍（sky_B14 の top／地平は s3r_v14.py の SKYK で）
K = float(os.environ['SKY_K'])
_ng0 = PS.night_grad
def night_grad(W, H, top=(9, 12, 30), bot=(18, 24, 50)):
    return _ng0(W, H, tuple(K * x for x in top), tuple(K * x for x in bot))
PS.night_grad = night_grad
V6.OUTF = OUT

# ---- tools/sabi3_rim59r.py：人物の琥珀の縁（画素の値は R 倍）
RIM_K = float(os.environ.get('RIM_K', '0.75'))
RIM_COL = np.array([float(x) for x in os.environ.get('RIM_COL', '255,192,100').split(',')]) / 255.0
def add_rim(ch):
    if RIM_K <= 0: return ch
    a8 = ch.split()[3]
    a = np.asarray(a8).astype(float) / 255.0
    if a.max() <= 0: return ch
    er = np.asarray(a8.filter(ImageFilter.MinFilter(V6.MF(3)))).astype(float) / 255.0
    e1 = np.clip(a - er, 0, 1); band = np.clip(e1 + ndi.gaussian_filter(e1, 0.7 * R) * 0.6, 0, 1) * a
    ab = ndi.gaussian_filter(a, 1.5 * R); gy = np.gradient(ab, axis=0); gx = np.gradient(ab, axis=1)
    n = np.hypot(gx, gy) + 1e-6; up = np.clip(gy / n, 0, 1)
    wd = 0.45 + 0.55 * ndi.gaussian_filter(up, 1.0 * R)
    r = np.clip(band * wd * RIM_K, 0, 1)[..., None]
    arr = np.asarray(ch).astype(float); c = arr[..., :3] / 255.0
    hi = np.maximum(c.max(-1, keepdims=True), 0.92)
    c = c * (1 - r) + RIM_COL[None, None] / RIM_COL.max() * hi * r
    halo = np.clip(ndi.gaussian_filter(band * wd, 1.2 * R) * 1.4 - a, 0, 1) * RIM_K * 0.35
    ao = a + halo * (1 - a)
    cp = (c * a[..., None] + RIM_COL[None, None] * (halo * (1 - a))[..., None]) / np.maximum(ao, 1e-6)[..., None]
    out = np.concatenate([cp * 255, ao[..., None] * 255], -1)
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), 'RGBA')
_bA = V6.body_A
def body_A_rim(F):
    ch, a = _bA(F); return add_rim(ch), a
V6.body_A = body_A_rim
_bB = V6.body_B
V6.body_B = lambda F, t: add_rim(_bB(F, t))

# ---- 行の置き場：480 で決めた値を R 倍で固定
if os.environ.get('S3R_XF'):
    for k, v in json.load(open(os.environ['S3R_XF'])).items():
        V6.XF[int(k)] = None if v is None else tuple(x * R for x in v[:4]) + (v[4],)
print('LOG s3r_run W', V6.W, 'R', R, 'SKY_K', K, 'RIM_K', RIM_K, 'A', V6.SRC_A, 'B', V6.SRC_B, 'lines', V6.LINES3, 'slam', V6.SLAM, 'XF', V6.XF, flush=True)

if __name__ == '__main__':
    a, b = int(sys.argv[1]), int(sys.argv[2])
    os.makedirs(OUT, exist_ok=True)
    if a > C16.F0: C16.C13.frame13(a - 1)      # 前のコマ（捨てる）
    for F in range(a, b + 1):
        p = f'{OUT}/F_{F}.png'
        if os.path.exists(p): continue
        C16.C13.frame13(F).save(p)
        if F % 24 == 0: print('LOG comp', F, flush=True)
    if os.environ.get('S3R_XFLOG'):
        xf = {k: (None if v is None else [x / R for x in v[:4]] + [v[4]]) for k, v in V6.XF.items()}
        json.dump(xf, open(os.environ['S3R_XFLOG'], 'w'))
