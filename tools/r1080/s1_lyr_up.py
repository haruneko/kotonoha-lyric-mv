"""[r1080 11-26] 1 番サビの歌詞の層の「落ちる字を消した層」（S22_LYD＝out/work/lyfall_v57/s1v57 と同じ形）を、大きい歌詞の層から作る。
今の s1v57（960）の中身：
  s1_main_text/f_1321〜2056：fuwa2irm の text 層から落ちる字を消した物。消し方は tools/sabi1_v57_lyr.py の erase（計画 lyfall_v57/s1b_main_text/_plan.pkl、cfg tools/v57_cfg/s1b.json）。
                              ただし叩きつけ（語れよ！）の 1505〜1552 は tools/sabi1_v22_lyr.py の erase（計画 lyfall_v35/s1_main_text/_plan.pkl）。
  s1_main_text/_plan.pkl：v57 の s1b の計画（tools/sabi1_v22_2d.py が落ちる字の写しに使う）。
  s1_rowsB/text：行だけの層（fuwa2irBs2）から v35 の計画で消した物（1333〜1551）。
ここでは 960 の計画で「消す所」（E かつ K でない所）を 960 で出し、K 倍（画素の繰り返し）に広げて大きい層を消す（tools/lyric_fall_up.py と同じ考え。字の切り分けを測り直さない）。
倍率 1（960 の層を渡す）なら今の s1v57 と同じ画素になる（check で確かめる）。
usage: uv run --with pillow --with numpy --with scipy python3 tools/r1080/s1_lyr_up.py <大きい fuwa2irm の text dir> <大きい fuwa2irBs2 の text dir> <新しい LYD dir> [nproc 4]
  → <LYD>/s1_main_text、<LYD>/s1_rowsB/text（2D は S22_LYD=<LYD>、落ちる字の写しは S1R_SPR_SRC=<大きい fuwa2irm の text dir>）"""
import json, os, sys, pickle, importlib
import numpy as np
from PIL import Image
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
from lyric_fall_up import load_plan
V = 'out/work/lyfall_v57'; V35 = 'out/work/lyfall_v35'
SLAM = (1505, 1552)
P = {}

def load():
    import sabi1_v57_lyr as E57, sabi1_v22_lyr as E35
    cfg57 = json.load(open('tools/v57_cfg/s1b.json'))
    for key, mod, er, pk, cfg in (('v57', importlib.import_module('lyric_fall_v57'), E57.erase, f'{V}/s1b_main_text/_plan.pkl', cfg57),
                                  ('v35', importlib.import_module('lyric_fall_v35'), E35.erase, f'{V35}/s1_main_text/_plan.pkl', {})):
        L, Gs, arr = load_plan(pk, mod)
        L.rgba = (lambda L_: (lambda f: np.full((L_.H, L_.W, 4), 255, np.float32)))(L)      # 消す所だけを知るため、真っ白の層で erase を回す
        P[key] = (L, Gs, arr, er, cfg)

def emask(key, f):
    L, Gs, arr, er, cfg = P[key]
    o = er(L, Gs, arr, cfg, f, None)
    return o[..., 3] == 0, L

def work(job):
    key, src, dst, f = job
    p = f'{src}/f_{f:04d}.png'
    if not os.path.exists(p): return None
    im = np.asarray(Image.open(p).convert('RGBA')).copy()
    m, L = emask(key, f); k = im.shape[1] // L.W
    assert im.shape[1] == L.W * k and im.shape[0] == L.H * k, (p, im.shape)
    if k > 1: m = np.kron(m, np.ones((k, k), bool))
    im[m] = 0
    Image.fromarray(im, 'RGBA').save(f'{dst}/f_{f:04d}.png')
    return f

if __name__ == '__main__':
    src, rsrc, out = sys.argv[1], sys.argv[2], sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    assert not os.path.exists(out), out
    dm, dr = f'{out}/s1_main_text', f'{out}/s1_rowsB/text'; os.makedirs(dm); os.makedirs(dr)
    load()
    os.symlink(os.path.realpath(f'{V}/s1b_main_text/_plan.pkl'), f'{dm}/_plan.pkl')
    jobs = [('v35' if SLAM[0] <= f <= SLAM[1] else 'v57', src, dm, f) for f in range(1321, 2057)]
    jobs += [('v35', rsrc, dr, f) for f in range(1321, 2057)]
    from multiprocessing import Pool
    with Pool(n) as pool:      # 計画（約 0.4 GB×2）は親で読み、fork で分け合う
        done = [x for x in pool.imap_unordered(work, jobs, chunksize=8) if x]
    print('LOG s1_lyr_up', out, 'frames', len(done), flush=True)
