"""[r1080 11-26] 2 番サビの「落ちる字を消した歌詞の層と落ちる字の写し」（out/work/lyfall_v35/s2_<層>、tools/sabi2_v35_lyrfall.py が 960 で作った物）を、
大きい歌詞の層（tools/r1080/s2_words_list.sh の出力）から作る。字の切り分け・追い方は 960 で決めた物をそのまま使い、測り直さない（1S の tools/r1080/s1_lyr_up.py と同じ考え）。
  消した層：960 で消した所（元の層より α が下がった画素。960 では必ず 0 まで消している）を K 倍（画素の繰り返し）に広げて大きい層を消す。範囲の外のコマは大きい層へのリンク。
  写し（_sprites.pkl）：960 の写しの箱（x, y, 大きさ）を K 倍し、大きい層の同じコマ（fs）から切り出す。字の形は 960 の写しの α>0 を K 倍に広げて 1 画素膨らませた覆い。
    meta の W・H・A・pxu も K 倍（tools/r1080/lyric_fall_2s_hook_r.py は meta の W と描く幅が同じなら伸ばさない）。
  K＝1（960 の層を渡す）なら今の lyfall_v35 と同じ画素になる（check）。
usage: uv run --with pillow --with numpy --with scipy python3 tools/r1080/s2_lyfall_up.py <大きい歌詞の層の置き場（<層>/text）> <新しい出力（LFH_DIR に渡す）>"""
import os, pickle, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
LAYERS = ('s2v1-slam_shatter_x2', 's2lyr7up-slam_shatter_x2', 's2lyr7rest-slam_shatter_x2')
V35 = 'out/work/lyfall_v35'; SW0 = 'out/work/sabi_words'

def main(big, out):
    assert not os.path.exists(out), out
    for n in LAYERS:
        d0, o0, s1 = f'{V35}/s2_{n}/text', f'{SW0}/{n}/text', f'{big}/{n}/text'
        dst = f'{out}/s2_{n}/text'; os.makedirs(dst)
        k = None; nl = ne = 0
        for fn in sorted(os.listdir(d0)):
            if not fn.endswith('.png'): continue
            if os.path.islink(f'{d0}/{fn}'):
                if os.path.exists(f'{s1}/{fn}'): os.symlink(os.path.realpath(f'{s1}/{fn}'), f'{dst}/{fn}'); nl += 1
                continue
            e = np.asarray(Image.open(f'{d0}/{fn}').convert('RGBA')); o = np.asarray(Image.open(f'{o0}/{fn}').convert('RGBA'))
            m = e[..., 3] < o[..., 3]
            im = np.asarray(Image.open(f'{s1}/{fn}').convert('RGBA')).copy()
            k = im.shape[1] // m.shape[1]; assert im.shape[0] == m.shape[0] * k and im.shape[1] == m.shape[1] * k, (fn, im.shape)
            if k > 1: m = np.kron(m, np.ones((k, k), bool))
            im[m] = 0; Image.fromarray(im, 'RGBA').save(f'{dst}/{fn}'); ne += 1
        P = pickle.load(open(f'{V35}/s2_{n}/_sprites.pkl', 'rb')); meta = dict(P['meta']); k = k or 1
        spr = []
        for s in P['sprites']:
            t = s['tile']; h, w = t.shape[:2]
            lay = np.asarray(Image.open(f'{s1}/f_{s["fs"]:04d}.png').convert('RGBA'))
            X, Y = s['x'] * k, s['y'] * k
            crop = lay[Y:Y + h * k, X:X + w * k].astype(np.float32)
            if k == 1: tile = t.copy()
            else:
                mk = np.kron(t[..., 3] > 0, np.ones((k, k), bool)); mk = ndi.binary_dilation(mk, iterations=1)
                ph, pw = crop.shape[:2]; mk = mk[:ph, :pw]
                tile = crop.copy(); tile[..., 3] *= mk; tile = np.clip(tile, 0, 255).astype(np.uint8)
            spr.append(dict(s, x=int(X), y=int(Y), tile=tile))
        meta.update(W=meta['W'] * k, H=meta['H'] * k, A=meta['A'] * k, pxu=meta['pxu'] * k)
        pickle.dump(dict(meta=meta, sprites=spr), open(f'{out}/s2_{n}/_sprites.pkl', 'wb'))
        print('LOG', n, 'K', k, 'erased', ne, 'links', nl, 'sprites', len(spr), flush=True)

def check(a, b):
    """2 つの出力（K＝1 の写しと元の lyfall_v35）を比べる"""
    for n in LAYERS:
        mx = 0; c = 0
        for fn in sorted(os.listdir(f'{b}/s2_{n}/text'))[::7]:
            if not fn.endswith('.png'): continue
            x = np.asarray(Image.open(f'{a}/s2_{n}/text/{fn}'), int); y = np.asarray(Image.open(f'{b}/s2_{n}/text/{fn}'), int); mx = max(mx, int(np.abs(x - y).max())); c += 1
        Pa = pickle.load(open(f'{a}/s2_{n}/_sprites.pkl', 'rb')); Pb = pickle.load(open(f'{b}/s2_{n}/_sprites.pkl', 'rb'))
        same = all(np.array_equal(p['tile'], q['tile']) and p['x'] == q['x'] and p['y'] == q['y'] for p, q in zip(Pa['sprites'], Pb['sprites'])) and Pa['meta'] == Pb['meta']
        print('check', n, 'frames', c, 'max', mx, 'sprites same', same, flush=True)

if __name__ == '__main__':
    if sys.argv[1] == 'check': check(sys.argv[2], sys.argv[3])
    else: main(sys.argv[1], sys.argv[2])
