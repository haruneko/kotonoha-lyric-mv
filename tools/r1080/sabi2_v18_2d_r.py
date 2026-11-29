"""[r1080 11-26 T10] tools/sabi2_v18_2d.py の解像度の倍率つきの写し（元は変えない）。2S カット 7（tools/r1080/s2_c7_r.py）で使う。
W,H は tools/r1080/s2r_common.py（S2R_W／S2R_H、既定 960×540）、画素の値は K＝W/960 倍。K＝1 なら元と同じ画素。
歌詞の層の大きさ LW／LH は描く大きさ（W,H）に（tools/r1080/lyric_fall_2s_hook_r.py の install_c7 がこの大きさで層を読む）。
元の層（out/work/sabi_words、960×540）を直に読む所（raw・plan_tracks・rebuild・ghost_mask）は RW／RH（960×540）の座標のまま。
ghost_mask は 960 で作って (W,H) へ伸ばす（層のずれ SPLIT は K 倍で入っているので 1/K で 960 へ戻す）。rebuild の層は wl18 が (W,H) へ伸ばす（元と同じ）。
--- 以下、元の説明 ---
[v18 11-24] 2S カット 7（219.6〜227.71）。tools/sabi2_v17_2d.py の上に重ねる（元は触らない）。
作者 11-24（v17）：「そんな決まり落とすときにもないよ？？？だから彩の字変な落ち方するんじゃん消してよ、そしてその指示で書かれた内容もチェックして」
         ＋「そも字が登るのいらなくない？？」
洗い出し：out/conte/review_sway/audit.md
変えた所：
  1. 歌詞の字の落ち方（Blender で描いた層 s2lyr7up／s2lyr7rest の「落ちる」は、横に ±0.3、奥へ ±0.5、回転 ±1.5 rad の転がり＋ふわふわのノイズが落ちる間も乗る）。
     カット 7 の 2S-4（彩りが／ららららららら）の字は、離れたコマで字の形を写し取り、2D で真下へだけ落とす（縦の動きは元の層の重さの付いた落ち方を測って使う。横 0・回転なし）。
     上の段（彩・り・が）は下の段（ららららららら）の字の上の縁に着く前に消える（字の下の縁が下の段の上の縁に届くまでに 0）。
     落ちる前の「浮いている」動き（作者の注文：歌詞の字は浮いていてほしい）はそのまま。
  2. 剥がれた彩りの膜（rest_lyrics.spill：字の形の色の膜が四方へ舞う、1 番サビの設定を 2S が受け継いでいた）：カット 7 では字の居場所の外へ出た分を消す（字の上で光るだけ）。
  3. ほかの昇る物・落ちる物は v17 のまま（色の星・崩れの粒・歌詞の粒はまっすぐ、灰の字は真下）。
  uv run --with pillow --with numpy --with scipy python3 tools/sabi2_v18_2d.py OUT_DIR [F0 F1]"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, ROOT + '/tools/r1080')
import sabi2_v17_2d_r as S17
sys.modules['sabi2_v17_2d'] = S17
from s2r_common import K
D = S17.D; B = S17.B; SK = S17.SK
ss = D.ss
RW, RH = 960, 540      # 元の歌詞の層（out/work/sabi_words）の大きさ
LW, LH = D.W, D.H      # r1080：描く歌詞の層の大きさ（lyric_fall_2s_hook_r が読む）
F_A, F_B = 1873, 2068  # 層のコマ（219.6〜227.72）
# 字の柱（層の座標）。上の段＝UP7、下の段＝REST7。列のすき間で切った（舞・う は重なるので 650 で切る）
GLY = {D.UP7: dict(row=(118, 214), steady=(1896, 1912), lower=True,
                   g=[('彩', 380, 470), ('り', 470, 511), ('が', 511, 580)]),
       D.REST7: dict(row=(204, 316), steady=(1908, 1944), lower=False,
                     g=[('刹', 248, 331), ('那', 331, 408), ('の', 408, 455), ('間', 455, 539), ('に', 539, 575), ('舞', 575, 650), ('う', 650, 702)])}
_RAW = {}
def raw(name, f):
    k = (name, f)
    if k not in _RAW:
        p = f'out/work/sabi_words/{name}/text/f_{f:04d}.png'
        _RAW[k] = np.asarray(Image.open(p).convert('RGBA')).copy() if os.path.exists(p) else None
    return _RAW[k]
def col_stat(a, x0, x1, y0):
    w = a[y0:, x0:x1, 3].astype(float); m = w.sum()
    if m < 255 * 40: return None
    ys, xs = np.mgrid[y0:RH, x0:x1]
    return float((xs * w).sum() / m), float((ys * w).sum() / m), m
TR = {}
A_FALL, N_FALL = 671.0, 29.0      # 元の落ち方：29 コマで 6 単位（QUAD の加速）＝層で 671 px（彩の落ち方を測って合わせた）
def plan_tracks():
    """字ごと：落ち始め f0（行の帯の中の濃さが半分を切るコマから、重さの付いた落ち方で逆算）・写し取り（f0 の前のコマの柱の中）"""
    if TR: return
    for name, G in GLY.items():
        r0, r1 = G['row']
        for ch, x0, x1 in G['g']:
            ms = [raw(name, f)[r0:r1, x0:x1, 3].astype(float).sum() for f in range(G['steady'][0], G['steady'][1] + 1)]
            hm = float(np.median(ms))
            a = raw(name, G['steady'][1]); ys = np.nonzero(a[r0:r1, x0:x1, 3].max(1) > 40)[0]
            gt, gb = r0 + int(ys.min()), r0 + int(ys.max())
            mrow = [raw(name, f)[r0:r1, x0:x1, 3].astype(float).sum() if raw(name, f) is not None else 0.0 for f in range(F_A, F_B)]
            f50 = None
            for i in range(G['steady'][1] - F_A, len(mrow) - 2):
                if max(mrow[i:i + 3]) < 0.5 * hm: f50 = F_A + i; break
            if f50 is None:
                TR[(name, ch)] = None; continue
            n = N_FALL * math.sqrt(((r1 - gb) + (gb - gt) / 2) / A_FALL); f0 = f50 - n; fs = int(math.floor(f0))
            a = raw(name, fs); spr = np.zeros_like(a); spr[r0:r1, x0:x1] = a[r0:r1, x0:x1]
            ys = np.nonzero(spr[..., 3].max(1) > 40)[0]; bot = int(ys.max()) if len(ys) else r1
            gap = None
            if G['lower']:      # 下の段の上の縁（同じ柱、落ち始めのコマ）
                b = raw(D.REST7, fs)
                yy = np.nonzero(b[r1 - 20:, x0:x1, 3].max(1) > 40)[0]
                if len(yy): gap = max(6.0, float(r1 - 20 + yy.min()) - bot - 2)
            TR[(name, ch)] = dict(x0=x0, x1=x1, r0=r0, r1=r1, fd=fs + 1, f0=f0, fs=fs, spr=spr, gap=gap, bot=bot)
            print('LOG v18 fall', name[:9], ch, 'f0', round(f0, 1), round(141.6 + (f0 - 1) / 24, 2), 'gap', gap, flush=True)
def drop_of(T, f): return A_FALL * (max(0.0, f - T['f0']) / N_FALL) ** 2
def rebuild(name, f):
    """離れた字を消し、写し取った形を真下へ落として置き直した層（RGBA の numpy）"""
    a = raw(name, f)
    if a is None: return None
    out = a.copy(); G = GLY[name]
    gone = [(ch, x0, x1) for ch, x0, x1 in G['g'] if TR.get((name, ch)) is not None and f >= TR[(name, ch)]['fd']]
    for ch, x0, x1 in gone:      # 先に元の落ちる字を全部消す
        T = TR[(name, ch)]
        out[T['r0']:, x0:x1] = 0
        out[T['r1']:, max(0, x0 - 30):min(RW, x1 + 30)] = 0      # 転がって柱からはみ出した分も
    for ch, x0, x1 in gone:
        T = TR[(name, ch)]
        d = drop_of(T, f); k = 1.0
        if T['gap'] is not None: k = 1 - ss(d / T['gap'])      # 上の段：下の段の字に届く前に消える
        else: k = 1 - ss((d - 260) / 40)
        if k <= 0.004 or d > RH: continue
        di = int(math.floor(d)); fr = d - di
        spr = T['spr'].astype(np.float32)
        sh = np.zeros_like(spr)
        for o, w in ((di, 1 - fr), (di + 1, fr)):      # 縦だけ半端な画素も（ちらつかない）
            if o < RH: sh[o:] += spr[:RH - o] * w
        sa = sh[..., 3:4] * k / 255.0
        oa = out[..., 3:4].astype(np.float32) / 255.0
        na = sa + oa * (1 - sa)
        rgb = (sh[..., :3] * sa + out[..., :3].astype(np.float32) * oa * (1 - sa)) / np.maximum(na, 1e-6)
        out = np.concatenate([np.clip(rgb, 0, 255), np.clip(na * 255, 0, 255)], 2).astype(np.uint8)
    return out
GH_MASK = {}
def ghost_mask():
    """剥がれた彩りの膜を、字の居場所（下の段・上の段の字の箱＋8 px）の中だけに（ROWS の座標）"""
    if 'm' in GH_MASK: return GH_MASK['m']
    dx, dy = D.SPLIT['off']['G4']; dx, dy = dx / K, dy / K
    m = Image.new('L', (RW, RH), 0); from PIL import ImageDraw; dr = ImageDraw.Draw(m)
    for name, G in GLY.items():
        a = raw(name, G['steady'][1])
        for ch, x0, x1 in G['g']:
            ys = np.nonzero(a[G['row'][0]:G['row'][1], x0:x1, 3].max(1) > 30)[0]
            if not len(ys): continue
            dr.rectangle([x0 + dx - 8, G['row'][0] + ys.min() + dy - 8, x1 + dx + 8, G['row'][0] + ys.max() + dy + 8], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(4))
    GH_MASK['m'] = m if m.size == (D.W, D.H) else m.resize((D.W, D.H), Image.BICUBIC); return GH_MASK['m']
ON = []
_wl = D.wl
def wl18(name, kind, t):
    if ON:
        f = int(round((t - D.WORDS_T0) * D.FPS)) + 1
        if F_A <= f < F_B and kind == 'text' and name in GLY:
            plan_tracks(); o = rebuild(name, f)
            if o is None: return None
            im = Image.fromarray(o, 'RGBA'); return im if im.size == (D.W, D.H) else im.resize((D.W, D.H))
        if F_A <= f < F_B and kind == 'ghost' and name == D.ROWS:
            im = _wl(name, kind, t)
            if im is None: return None
            im = im.copy(); im.putalpha(Image.fromarray((np.asarray(im.split()[3], np.float32) * np.asarray(ghost_mask(), np.float32) / 255).astype(np.uint8)))
            return im
    return _wl(name, kind, t)
D.wl = wl18

def _init(src, out):
    S17._init(src, out)      # 計画（GXF・層のずれ・歌詞の粒・「う」の位置）は v17 と同じ層で決める
    plan_tracks(); ON.append(1)
if __name__ == '__main__':
    out = sys.argv[1]; f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (529, 723)
    assert not os.path.exists(out) or os.environ.get('V18_ADD'), out
    os.makedirs(out, exist_ok=True); os.makedirs(out + '_480', exist_ok=True)
    src = ROOT + '/out/work/sabi_conte/s2v9c/conte'
    import multiprocessing as mp
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=_init, initargs=(src, out)) as pool:
        n = sum(1 for _ in pool.imap(B.render, range(f0, f1 + 1), chunksize=2))
    print('LOG frames', n, flush=True)
