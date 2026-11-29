"""[il2c v18 11-24] 間奏 2（227.71〜254.1）。tools/il2_v17.py の上に重ねる（元は触らない）。2S 側は tools/sabi2_v18_2d.py。
作者 11-24：「そんな決まり落とすときにもないよ？？？…その指示で書かれた内容もチェックして」「そも字が登るのいらなくない？？」
洗い出し：out/conte/review_sway/audit.md
変えた所：
  1. 昇る字（IL-1 の灰白の 1 字ずつ、il2_2d_v15.RISE、228.6〜234 ごろ）をやめる。字が着いて灯っていた上の夜空の星は同じ時刻にそのまま灯る。
     色は 2S で剥がれて昇る色の星（受け継いだ星、まっすぐ昇る）が運ぶ。
  2. 立ち上り（249.41〜254.1）の昇る箔：字の形（tile2）をやめ、光の粒（丸い点＋淡い光輪）にする。道（真上、横 0）・色（銀→淡い金→白）・濃さ・数は v17 のまま。
     灰の昔の句（闇の中の静かな字の板）は動かない地として残す。
  uv run --with pillow --with numpy --with scipy python3 tools/il2_v18.py OUT_DIR [F0 F1]"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image
import il2_v17 as V17
V = V17.V; IL = V.IL
_DONE = []
RISE_BAK = []
def init18():
    if _DONE: return
    V17.init17()
    RISE_BAK[:] = list(IL.RISE); IL.RISE[:] = []      # 昇る字をやめる（星の灯る時刻 st['ta'] は計画のまま）
    _DONE.append(1)
    print('LOG il18 rising glyphs removed', len(RISE_BAK), 'foil', len(V.FOIL), flush=True)

# ---- 2. 箔を光の粒に（v16 の tile2 の代わりに、字の大きさに見合った丸い点）
_tile2 = IL.tile2
_DOT = {}
def dot_tile(ch, s, col):
    """字の代わりの光の粒：芯（半径 ~0.11×字の大きさ）＋淡い光輪。字の tile2 と同じく RGBA を返す"""
    k = (round(s * 2) / 2, tuple(col))
    if k not in _DOT:
        r = max(0.8, 0.11 * s); R = int(math.ceil(r * 4)) + 1; n = 2 * R + 1
        yy, xx = np.mgrid[0:n, 0:n] - R; d2 = (xx * xx + yy * yy).astype(float)
        a = np.exp(-d2 / (2 * r * r)) + 0.25 * np.exp(-d2 / (2 * (2.6 * r) ** 2))
        a = np.clip(a / a.max(), 0, 1)
        im = np.zeros((n, n, 4), np.uint8); im[..., :3] = np.array(col, np.uint8)[None, None]; im[..., 3] = (a * 255).astype(np.uint8)
        _DOT[k] = Image.fromarray(im, 'RGBA')
    return _DOT[k].copy()
_rise16 = V.rise16
def rise18(t):
    """v16 の rise16 と同じ（箔だけ粒に）。tile2 は昔の句の板でも使うので、箔を描く間だけ差し替える"""
    # 板（SRC）は v16 の色 (96..150) の灰で描かれる。箔は foil_col（銀〜白）。色で見分ける：板の色は 3 つだけ
    BOARD = {(96, 98, 104), (150, 150, 152), (124, 124, 128)}
    def tile_by_col(ch, s, col):
        return _tile2(ch, s, col) if tuple(col) in BOARD else dot_tile(ch, s, col)
    IL.tile2 = tile_by_col
    try: return _rise16(t)
    finally: IL.tile2 = _tile2
V.rise16 = rise18

def frame(F):
    init18(); return V.frame(F)
OUT = None
def _w(F):
    frame(F).convert('RGB').save(f'{OUT}/F_{F}.png'); return F
def _pinit(out):
    global OUT
    OUT = out; init18()
if __name__ == '__main__':
    out = sys.argv[1]; F0, F1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (5465, 6097)
    assert not os.path.exists(out) or os.environ.get('IL18_ADD'), out
    os.makedirs(out, exist_ok=True)
    Fs = [int(x) for x in os.environ['IL18_LIST'].split(',')] if os.environ.get('IL18_LIST') else list(range(F0, F1 + 1))
    import multiprocessing as mp
    init18()
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=_pinit, initargs=(out,)) as pool:
        n = sum(1 for _ in pool.imap(_w, Fs, chunksize=2))
    print('LOG frames', n, flush=True)
