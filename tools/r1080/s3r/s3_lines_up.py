"""[r1080 11-26] 3S の行の歌詞層（tools/sabi3_v6b_lines.py の出力 out/work/sabi3_v6b/lines/s3d1lines2-slam_shatter_x2/text）を、大きい層（1080 で描いた同じ歌詞）に写す。
字を大きい層で測り直さない（tools/lyric_fall_up.py と同じ考え）：480 で決めた「どの字を残す・消す・薄める」と「落ちる字の型（sprites）」を、そのまま大きい層に当てる。
  残す量：480 の出力の α ÷ 480 の元の α を画素ごとに取り（元に字の無い画素は一番近い字の値）、R 倍に広げて大きい層の α に掛ける。
  元の層が閃きの板のコマ（sabi3_v6b_lines の条件と同じ）、出力が前のコマと同じ画素のコマ（1 コマの欠けの手当て）は、大きい層でも前のコマのまま。
  落ちる字の型：480 の型と同じ画素を持つ元のコマを探し（f0−15〜f0+3）、そのコマの大きい層から同じ所（R 倍、まわり 2 px 広げる）を型の形で切り出す。
倍率 1（大きい層＝480 の元）で走らせると 480 の出力と同じ画素になる（確かめ：--check）。
usage: uv run --with pillow --with numpy --with scipy python3 tools/r1080/s3r/s3_lines_up.py <大きい層の text dir> <出力 dir（新しい名前）> [--check]"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ND
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
SRC4 = 'out/work/sabi_words/s3d1lines2-slam_shatter_x2/text'
OUT4 = 'out/work/sabi3_v6b/lines/s3d1lines2-slam_shatter_x2/text'
BIG, OD = sys.argv[1], sys.argv[2]; assert not os.path.exists(OD), OD
W4, H4 = 480, 270

def ld(p): return np.asarray(Image.open(p).convert('RGBA'))
fs = sorted(int(n[2:6]) for n in os.listdir(OUT4) if n.startswith('f_') and n.endswith('.png'))
b0 = ld(f'{BIG}/f_{fs[0]:04d}.png'); H, W = b0.shape[:2]; R = W // W4; assert W == W4 * R and H == H4 * R, (W, H)
os.makedirs(OD + '/sprites')
prev_o4 = prev_s4 = prev_big = None; n_copy = 0
for f in fs:
    o4 = ld(f'{OUT4}/f_{f:04d}.png'); sp = f'{SRC4}/f_{f:04d}.png'
    s4 = ld(sp) if os.path.exists(sp) else None
    a = s4[..., 3].astype(float) if s4 is not None else None
    flash = a is not None and (a.mean() > 0.08 * 255 or (a > 40).mean() > 0.05)
    held = prev_o4 is not None and np.array_equal(o4, prev_o4) and (s4 is None or prev_s4 is None or not np.array_equal(s4, prev_s4))
    if (flash or held or s4 is None) and prev_big is not None:
        out = prev_big; n_copy += 1
    else:
        big = ld(f'{BIG}/f_{f:04d}.png').copy()
        ia, oa = s4[..., 3].astype(float), o4[..., 3].astype(float)
        dfn = ia > 0
        G = np.where(dfn, oa / np.maximum(ia, 1), 0.0)
        if dfn.any() and not dfn.all():
            _, (iy, ix) = ND.distance_transform_edt(~dfn, return_indices=True); G = np.where(dfn, G, G[iy, ix])
        Gb = np.repeat(np.repeat(G, R, 0), R, 1)
        al = np.clip(np.round(big[..., 3].astype(float) * Gb), 0, 255).astype(np.uint8)
        big[..., 3] = al; big[al == 0] = 0
        out = big
    Image.fromarray(out).save(f'{OD}/f_{f:04d}.png')
    prev_o4, prev_s4, prev_big = o4, s4, out

# 落ちる字の型
SP = json.load(open(f'{OUT4}/sprites/sprites.json')); res = []; worst = 0
for s_ in SP:
    sn = ld(f'{OUT4}/sprites/s_{s_["id"]:04d}.png'); h, w = sn.shape[:2]; x0, y0 = s_['x0'], s_['y0']; m = sn[..., 3] > 0
    best = None
    for g in range(int(s_['f0']) - 15, int(s_['f0']) + 4):
        p = f'{SRC4}/f_{g:04d}.png'
        if not os.path.exists(p): continue
        reg = ld(p)[y0:y0 + h, x0:x0 + w]
        if reg.shape[:2] != (h, w): continue
        d = np.abs(reg.astype(int) - sn.astype(int))[m].sum()
        if best is None or d < best[0]: best = (d, g)
    worst = max(worst, best[0] / max(1, m.sum()))
    pad = 2 if R > 1 else 0
    big = ld(f'{BIG}/f_{best[1]:04d}.png')
    X0, Y0 = x0 * R - pad, y0 * R - pad; X1, Y1 = (x0 + w) * R + pad, (y0 + h) * R + pad
    mb = np.zeros((Y1 - Y0, X1 - X0), bool); mb[pad:pad + h * R, pad:pad + w * R] = np.repeat(np.repeat(m, R, 0), R, 1)
    if pad: mb = ND.binary_dilation(mb, iterations=pad)
    cut = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8)
    ya, yb, xa, xb = max(0, Y0), min(H, Y1), max(0, X0), min(W, X1)
    cut[ya - Y0:yb - Y0, xa - X0:xb - X0] = big[ya:yb, xa:xb]
    cut[~mb] = 0
    Image.fromarray(cut).save(f'{OD}/sprites/s_{s_["id"]:04d}.png')
    res.append(dict(s_, x0=int(X0), y0=int(Y0), src=best[1]))
json.dump(res, open(f'{OD}/sprites/sprites.json', 'w'))
print('LOG lines_up R', R, 'frames', len(fs), 'copied', n_copy, 'sprites', len(res), 'worst sprite match (mean |diff| per px)', round(worst, 3), flush=True)

if '--check' in sys.argv:      # 倍率 1：480 の出力と同じか
    bad = 0
    for f in fs:
        a_, b_ = ld(f'{OD}/f_{f:04d}.png'), ld(f'{OUT4}/f_{f:04d}.png')
        a_ = a_ * (a_[..., 3:] > 0); b_ = b_ * (b_[..., 3:] > 0)
        if not np.array_equal(a_, b_): bad += 1; print('diff', f, np.abs(a_.astype(int) - b_).max(), (a_ != b_).any(-1).sum())
    for s_ in res:
        a_ = ld(f'{OD}/sprites/s_{s_["id"]:04d}.png'); b_ = ld(f'{OUT4}/sprites/s_{s_["id"]:04d}.png')
        if not np.array_equal(a_ * (a_[..., 3:] > 0), b_ * (b_[..., 3:] > 0)): bad += 1; print('sprite diff', s_['id'])
    print('LOG check bad', bad)
