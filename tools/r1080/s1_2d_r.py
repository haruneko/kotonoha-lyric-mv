"""[r1080 11-26] 1 番サビ（98.8〜128.9＝通し 2371〜3093）の 2D を、解像度の倍率つきで描く入口。
今の通しの 1S（v62j）は 2 つの作りの和：
  - 2D の連番 f_0049〜0771：tools/sabi1_sky_v3.py（v58_rebuild.sh s1、out/work/lyfall_v57/s1sky_v57/fr）
  - そのうち f_0745〜0771 だけ tools/il1_v62j_s1end.py（sbT の落ちを外した版、out/work/il1_v61i/s1end_v62j/fr）。この直しは t≥127.9（f≥748）だけに効く
  → ここでは il1_v62j_s1end の直しを入れたまま 49〜771 を一度に描く（f<748 は sabi1_sky_v3 と同じ画）。
仕組み：tools/r1080/sabi_2d_r.py・sabi1_v22_2d_r.py（倍率 K つきの写し）を sys.modules の 'sabi_2d'・'sabi1_v22_2d' として先に入れてから、
  元の tools/sabi1_sky_v1〜v3.py・il1_v62j_s1end.py をそのまま読み込む（空・星の描き方は元から W/480 で伸びるので写さない）。
環境：v58_rebuild.sh s1 と同じ（source out/work/sabi_conte/kpenv_v17.sh; NO_GLYPH=1 SRC_TAG=v20b S22_LYD=out/work/lyfall_v57/s1v57）に加えて
  S1R_W／S1R_H（既定 960×540。1080 は 1920 1080）、入力の置き場 S1R_SRC・S1R_WORDS・S1R_RISE・S1R_SPR_SRC・S1R_PLAN（tools/r1080/sabi_2d_r.py の説明）。
usage:
  S1R_OUT=<新しい dir> uv run --with pillow --with numpy --with scipy python3 tools/r1080/s1_2d_r.py <f,f,..|a:b>     （NPROC 既定 8）
  python3 tools/r1080/s1_2d_r.py cmp <dir A> <dir B> <f,f,..|a:b>      ← 2 つの連番の画素の差（同じなら max 0）
次（1080 のとき）：python3 tools/fx1080.py apply <dir>/f_%04d.png <F>/f_%05d.png satsuei+gmap+grain --base-h 270 --start 49 --out-start 2371 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
  （今の通しは 960 → 480 に縮めてから fx.py を掛けている＝tools/splice_v35.py s1seg。粒は 270 の画素の大きさ）"""
import os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)

def frames(a):
    fs = []
    for x in a.split(','):
        fs += list(range(*[int(v) for v in x.split(':')])) if ':' in x else [int(x)]
    return fs

if __name__ == '__main__' and sys.argv[1] == 'cmp':
    import numpy as np
    from PIL import Image
    A, B = sys.argv[2], sys.argv[3]; worst = (0, None); tot = []
    for f in frames(sys.argv[4]):
        a = np.asarray(Image.open(f'{A}/f_{f:04d}.png').convert('RGB')).astype(int); b = np.asarray(Image.open(f'{B}/f_{f:04d}.png').convert('RGB')).astype(int)
        d = np.abs(a - b); tot.append(d.mean()); print(f, 'max', d.max(), 'mean', round(float(d.mean()), 4), 'n>2', int((d.max(2) > 2).sum()), flush=True)
        if d.max() > worst[0]: worst = (int(d.max()), f)
    print('ALL frames', len(tot), 'mean', round(float(np.mean(tot)), 4), 'worst max', worst); sys.exit()

sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import sabi_2d_r; sys.modules['sabi_2d'] = sabi_2d_r
import sabi1_v22_2d_r; sys.modules['sabi1_v22_2d'] = sabi1_v22_2d_r
import il1_v62j_s1end as E            # sabi1_sky_v3 → v2 → v1 → （上の写し）を読み、sbT の落ちを外す
V22 = E.V22; assert V22 is sabi1_v22_2d_r and E.S is sabi_2d_r

if __name__ == '__main__':
    outf = os.environ['S1R_OUT']; os.makedirs(outf, exist_ok=True)
    fs = [f for f in frames(sys.argv[1]) if not os.path.exists(f'{outf}/f_{f:04d}.png')]
    print('LOG r1080 1S', sabi_2d_r.W, sabi_2d_r.H, 'K', sabi_2d_r.K, 'frames', len(fs), flush=True)
    n = int(os.environ.get('NPROC', '8'))
    from multiprocessing import Pool
    with Pool(n, initializer=V22.init, initargs=(outf,), maxtasksperchild=40) as pool:
        for x in pool.imap_unordered(V22.render_one, fs): print('done', x, flush=True)
