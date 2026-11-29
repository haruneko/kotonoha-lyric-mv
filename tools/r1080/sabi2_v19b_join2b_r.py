"""[r1080 11-26 T10] tools/sabi2_v19b_join2b.py の解像度の倍率つきの写し（元は変えない）。S2R_W／S2R_H（既定 960×540）、K＝W/960。
  画素の値を K 倍：地のメディアン 21、人物の縁を外す x 470・y 250／x 640、覆いのぼかし 0.6、むらのぼかし 30、沈む 10 px（fade）。
  2B の最後のコマは JOIN2B_SRC（PNG、どの大きさでも (W,H) へ伸ばす）。無ければ元と同じ（通し v35 の 480 の F4741 を伸ばす）。
  1080 では 2B の 1080 の連番の F_4741 を渡す（元は 480 の通しの画＝撮影処理の後の画なので、撮影処理の後の 2B の画を渡す）。
--- 以下、元の説明 ---
[v19b 11-25] 2B→2S のつなぎ（out/conte/review_joins/joins_review.md B）：197.58〜198.33 の 0.75 秒が、ほぼ空の暗い画になっていた。
2B の最後のコマで青く灯っていた字を、2S の頭の暗い画の上に同じ画面の位置のまま残し、0.75 秒で字から光の粒がほどけて上へ昇り、2S の最初の星のかけらになる。
（手本は 98.8 の B→1S：立ち上る字が切れ目をまたいで続く。2B そのものは変えない）
2B の最後のコマは通しの out/tests/pa_full_v35_no2s_rough.mp4（480）の 197.54（F4741）から取り、960 へ上げて使う。
  灯った字の取り方：地（メディアンでぼかした明るさ）より 30 以上明るく浮いた所（画の x 430〜、人物の縁は取らない）を柔らかい覆いにし、色は 2B の画のまま。
  時刻：〜197.70 は字のまま。197.70〜198.15 に場所ごとのむら（低い周波数のノイズ）の順でほどける（字の濃さが 0.12 秒で抜け、その所から粒が出る）。
  粒：字の覆いから 900 粒。出た所から上へ 40〜95 px／秒（960）で昇り、少しずつ遅くなる。色は字の色から白へ。0.22 秒保って 0.3 秒で薄れ、198.30〜198.50 で全部消える（198.53 の顔の上に粒を残さない）。
[v19c 11-25] 作者の筋「言葉として落ちてきた文字は登らなくて、剥がれた彩りとしての文字は登っていいんだよ」：2B の終わりの字は灰の「言葉」なので昇らない。
  JOIN_MODE=fade（既定）：字はその場に残り、197.80〜198.40 にその場で薄れる（薄れながら真下へ少しだけ沈む：最大 10 px／960）。粒は出さない。JOIN_MODE=rise が v19b の昇る粒。
  uv run --with pillow --with numpy --with scipy python3 tools/sabi2_v19b_join2b.py SRC_2S_DIR OUT_DIR"""
import math, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools/r1080')
from s2r_common import W, H, K, ki, kodd
T0 = 197.6
def tf2(f): return T0 + (f - 1) / 24
def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
SP = os.path.join(os.environ['LM_TMP'], 'v19/join2b')

def last_2b():
    if os.environ.get('JOIN2B_SRC'): return Image.open(os.environ['JOIN2B_SRC']).convert('RGB').resize((W, H), Image.BICUBIC)
    p = f'{SP}/F4741.png'
    if not os.path.exists(p):
        os.makedirs(SP, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'out/tests/pa_full_v35_no2s_rough.mp4', '-vf', 'select=eq(n\\,4741)', '-frames:v', '1', p], check=True)
    return Image.open(p).convert('RGB').resize((W, H), Image.BICUBIC)

def plan():
    I = last_2b(); im = np.asarray(I, np.float32)
    L = np.asarray(I.convert('L'), np.float32); bg = np.asarray(I.convert('L').filter(ImageFilter.MedianFilter(kodd(21))), np.float32)
    m = np.clip((L - bg - 16) / 30, 0, 1)      # 地より明るく浮いた字（v35 の 2B の終わりの字は青ではなく白に近い灰）
    m[:, :ki(470)] = 0; m[ki(250):, :ki(640)] = 0      # 人物（画の左）の縁と胸の飾りは取らない
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6 * K)), np.float32) / 255
    rng = np.random.default_rng(1958)
    lo = rng.random((6, 10)).astype(np.float32)
    nz = np.asarray(Image.fromarray((lo * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(30 * K)), np.float32) / 255
    nz = (nz - nz.min()) / max(1e-6, nz.max() - nz.min())
    td = 197.70 + 0.45 * (0.75 * nz + 0.25 * rng.random((H, W)).astype(np.float32))      # ほどける時刻（場所ごと）
    ys, xs = np.nonzero(m > 0.25); w = m[ys, xs].astype(np.float64); idx = rng.choice(len(xs), size=min(900, len(xs)), replace=False, p=(w / w.sum()).astype(np.float64) / float((w / w.sum()).astype(np.float64).sum()))
    P = dict(x=xs[idx].astype(float), y=ys[idx].astype(float), td=td[ys[idx], xs[idx]] + rng.uniform(0, 0.05, len(idx)), v=rng.uniform(40, 95, len(idx)),
             col=im[ys[idx], xs[idx]], s=rng.uniform(0.7, 1.4, len(idx)))
    print('LOG join2b mask px', int((m > 0.25).sum()), 'particles', len(idx), flush=True)
    return im, m, td, P

MODE = os.environ.get('JOIN_MODE', 'fade')
def overlay_fade(t, im, m):
    k = 1 - ss((t - 197.80) / 0.60); sink = 10.0 * K * ss((t - 197.80) / 0.60)
    lay = np.zeros((H, W, 4), np.float32); lay[..., :3] = np.clip(im * 1.2, 0, 255); lay[..., 3] = m * k * 255
    L = Image.fromarray(lay.astype(np.uint8), 'RGBA')
    if sink > 0.01: L = L.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -sink), resample=Image.BILINEAR, fillcolor=(0, 0, 0, 0))
    return L, None
def overlay(t, im, m, td, P):
    if MODE == 'fade': return overlay_fade(t, im, m)
    a = m * np.clip(1 - (t - td) / 0.12, 0, 1)
    a = np.where(t < td, m, a)
    lay = np.zeros((H, W, 4), np.float32); lay[..., :3] = np.clip(im * 1.2, 0, 255); lay[..., 3] = a * 255      # 暗い地の上で 2B の灯りと同じに見えるよう少し明るく
    # 粒
    u = t - P['td']; on = u > 0
    acc = np.zeros((H, W, 3), np.float32)
    if on.any():
        uu = u[on]; y = P['y'][on] - P['v'][on] * uu * (1 - 0.25 * np.minimum(1, uu / 1.0)); x = P['x'][on]
        al = np.array([ss(q / 0.08) * (1 - ss((q - 0.22) / 0.3)) for q in uu]) * (1 - ss((t - 198.30) / 0.2))      # 198.5 の顔の前に消える
        k = np.clip(uu / 0.6, 0, 1)[:, None]; col = P['col'][on] * (1 - k) + np.array([235, 245, 255.0]) * k
        for xi, yi, ai, ci, si in zip(x, y, al, col, P['s'][on]):
            if ai < 0.01: continue
            X, Y = int(round(xi)), int(round(yi))
            r = 1 if si > 1.0 else 0
            if 0 <= X < W and 0 <= Y < H: acc[max(0, Y - r):Y + r + 1, max(0, X - r):X + r + 1] += ci * ai * 0.9
    glow = np.asarray(Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32)
    acc = acc + glow * 0.8
    pa = np.clip(acc.max(-1), 0, 255)
    pl = np.zeros((H, W, 4), np.float32); pl[..., :3] = np.where(pa[..., None] > 0, np.clip(acc, 0, 255) * 255 / np.maximum(pa[..., None], 1), 0); pl[..., 3] = pa
    return Image.fromarray(lay.astype(np.uint8), 'RGBA'), Image.fromarray(pl.astype(np.uint8), 'RGBA')

def main(src, out):
    assert not os.path.exists(out), out
    os.makedirs(out)
    im, m, td, P = plan(); n = 0
    for f in range(1, 724):
        p = f'{src}/f_{f:04d}.png'; t = tf2(f)
        if t > 198.55:
            shutil.copy2(p, f'{out}/f_{f:04d}.png'); continue
        base = Image.open(p).convert('RGBA'); g, pt = overlay(t, im, m, td, P)
        base.alpha_composite(g)
        if pt is not None: base.alpha_composite(pt)
        base.convert('RGB').save(f'{out}/f_{f:04d}.png'); n += 1
    print('LOG join2b frames drawn', n, flush=True)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
