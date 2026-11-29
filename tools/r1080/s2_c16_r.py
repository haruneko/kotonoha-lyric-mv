"""[r1080 11-26 T10] 2 番サビ（2S）カット 1〜6（2S の f1〜528＝通し 4742〜5269）の 2D を、解像度の倍率つきで描く入口。
今の通しの 2S の頭は `tools/s2sky_gc_v1.py c16 OUT 1 528`（out/work/s2sky_gc/v2/c16、960）＝
  tools/sabi2_v8_2d.py（D）＋ 空の地の持ち上げ（lift_bg 1.6）＋ 新しい空（patch_sky 'c16'：字の星・世界に固定の大円）
  → tools/sabi2_v19_2d.py c16 s2v10_on2c（tone_patch：宵闇の色、slam_patch：カット 3 の叩きつけの影）→ lyric_fall_2s_hook.install（歌詞が真下へ落ちる）→ D.comp。
ここでは同じ順で、D と星空を倍率つきの写し（tools/r1080/sabi2_v8_2d_r.py・sabi2_v8_sky_r.py）に替えて回す。元のファイルは変えない。
  - 写しを sys.modules の 'sabi2_v8_2d'・'sabi2_v8_sky' として先に入れる（元を読ませない）。
  - tone_patch は写しのファイルから char_layer を読んで exec する（写しの char_layer は K 倍済み）。
  - slam_patch は元の文（GaussianBlur(5)・MaxFilter(5)・GaussianBlur(3)）を探すので写しには合わない → 同じ直しを K 倍で当てる slam_patch_r。
  - s2sky_gc_v1.make_sky_c の字の星のにじみ GaussianBlur(0.6) は 960 の画素 → 0.6·K に直した make_sky_c を s2sky_gc_v1 の中で定義し直す
    （字の星の大きさ・光輪・帯の粒は元から W/480 で伸びる）。
  - 歌詞の落ち方は tools/r1080/lyric_fall_2s_hook_r.py（有れば。無ければ元の lyric_fall_2s_hook）。
環境：S2R_W／S2R_H（既定 960×540。1080 は 1920 1080）、NPROC（既定 8）、
  S2R_SRC（3D の連番。既定 out/work/sabi_conte/s2v10_on2c/conte。大きさが違えば伸ばして読む）、S2R_WORDS（歌詞の層の根。既定 out/work/sabi_words）、
  S2R_LAYOUT（置き方の記録 pkl。既定は out/work/s2r_c16/layout_960.pkl が有ればそれ。'' で毎回その解像度で求める。tools/r1080/sabi2_v8_2d_r.py の説明）。
usage:
  S2R_W=1920 S2R_H=1080 NPROC=4 uv run -q --with pillow --with numpy --with scipy python3 tools/r1080/s2_c16_r.py OUT F0 F1     → OUT/f_%04d.png（OUT は無い dir）
  （F0 F1 の代わりに f,f,… の並びも可）
  python3 tools/r1080/s2_c16_r.py cmp <dir A> <dir B> <f,f,..|a:b>     ← A を B の大きさに LANCZOS で縮めて差（max・mean・PSNR）"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)

def frames(a):
    fs = []
    for x in a.split(','):
        fs += list(range(int(x.split(':')[0]), int(x.split(':')[1]) + 1)) if ':' in x else [int(x)]
    return fs

if __name__ == '__main__' and sys.argv[1] == 'cmp':
    import numpy as np
    from PIL import Image
    A, B = sys.argv[2], sys.argv[3]; ps = []
    for f in frames(sys.argv[4]):
        b = Image.open(f'{B}/f_{f:04d}.png').convert('RGB'); a = Image.open(f'{A}/f_{f:04d}.png').convert('RGB')
        if a.size != b.size: a = a.resize(b.size, Image.LANCZOS)
        d = np.abs(np.asarray(a).astype(float) - np.asarray(b).astype(float)); mse = (d ** 2).mean()
        p = 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse); ps.append(p)
        print(f, 'max', int(d.max()), 'mean', round(float(d.mean()), 4), 'psnr', round(p, 2), 'n>8', int((d.max(2) > 8).sum()), flush=True)
    print('ALL', len(ps), 'psnr min', round(min(ps), 2), 'mean', round(float(np.mean(ps)), 2)); sys.exit()

sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/r1080')
_LAY0 = ROOT + '/out/work/s2r_c16/layout_960.pkl'
os.environ.setdefault('S2R_LAYOUT', _LAY0 if os.path.exists(_LAY0) else '')
import sabi2_v8_sky_r; sys.modules['sabi2_v8_sky'] = sabi2_v8_sky_r
import sabi2_v8_2d_r as D; sys.modules['sabi2_v8_2d'] = D
assert D.SK is sabi2_v8_sky_r
from s2r_common import K
D_PATH = ROOT + '/tools/r1080/sabi2_v8_2d_r.py'

import s2sky_gc_v1 as GC

def scale_gc(GC):
    """make_sky_c の中の 960 の画素の値（字の星のにじみ 0.6）を K 倍にして定義し直す"""
    src = open(ROOT + '/tools/s2sky_gc_v1.py', encoding='utf-8').read()
    fn = src[src.index('def make_sky_c(SK):'):]; fn = fn[:fn.index('\ndef patch_sky(')]
    a = 'img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.6)))'; assert fn.count(a) == 1
    GC.__dict__['_K'] = K
    exec(fn.replace(a, 'img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.6 * _K)))'), GC.__dict__)

def slam_patch_r(D, path):
    """tools/sabi2_v19_2d.py の slam_patch と同じ直し（カット 3 の叩きつけの影：字を 5 px 太らせてぼかし 3、濃さ 0.9）を K 倍で"""
    src = open(path, encoding='utf-8').read()
    fn = src[src.index('def draw_lyrics('):]; fn = fn[:fn.index('\n_FLT = []')]
    a = "sh = Image.new('RGBA', (W, H), (8, 6, 4, 0)); sh.putalpha(sx.split()[3].filter(ImageFilter.GaussianBlur(kp(5))).point(lambda v: int(v * 0.6)))"
    assert fn.count(a) == 1
    fn = fn.replace(a, "sh = Image.new('RGBA', (W, H), (8, 6, 4, 0)); sh.putalpha(sx.split()[3].filter(ImageFilter.GaussianBlur(kp(5))).point(lambda v: int(v * 0.6)) if si != 1 else sx.split()[3].filter(ImageFilter.MaxFilter(kodd(5))).filter(ImageFilter.GaussianBlur(kp(3))).point(lambda v: int(v * 0.9)))")
    exec(fn, D.__dict__); print('LOG slam_patch_r cut3 shadow K', K, flush=True)

if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1])
    fs = frames(sys.argv[2]) if len(sys.argv) == 3 else list(range(int(sys.argv[2]), int(sys.argv[3]) + 1)) if len(sys.argv) > 3 else list(range(1, 529))
    src = os.environ.get('S2R_SRC', ROOT + '/out/work/sabi_conte/s2v10_on2c/conte')
    print('LOG r1080 2S c16', D.W, D.H, 'K', K, 'src', src, 'layout', os.environ.get('S2R_LAYOUT') or '(native)', 'frames', len(fs), flush=True)
    # s2sky_gc_v1.py c16 と同じ順
    GC.lift_bg(D); scale_gc(GC); GC.patch_sky(D.SK, 'c16')
    import sabi2_v19_2d as T19
    T19.tone_patch(D, D_PATH); slam_patch_r(D, D_PATH)
    try: import lyric_fall_2s_hook_r as LFH
    except ImportError: import lyric_fall_2s_hook as LFH
    LFH.install(D)
    D.comp(src, out, ','.join(str(f) for f in fs))
