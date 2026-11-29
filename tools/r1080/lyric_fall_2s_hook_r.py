"""[r1080 11-26 T10] tools/lyric_fall_2s_hook.py の解像度の倍率つきの写し（元は変えない）。API は同じ（install(D)／install_c7(S18)）。
  - 落ちる字の写し（_sprites.pkl）の座標・大きさ・落ちる量 A は、写しを作った解像度（meta の W）から描く解像度 D.W への倍率 S で伸ばす
    （1080 の歌詞の層から作り直した写しなら S＝1、960 の写しを 1080 で使う試しなら S＝2）。K＝1 なら元と同じ画素。
  - 影のぼかし σ6 は 6·K（K＝D.W/960）。
  - 落ちる字を消した層は LFH_DIR（既定は元と同じ out/work/lyfall_v35）から読み、大きさが違えば伸ばす（元と同じ）。
--- 以下、元の説明 ---
[2S v35 11-25] 2S の歌詞の落ち方を「回らずに真下へ、画の下の縁まで」にする差し込み（2S の 2D の描き手に入れる部品）。
作者 11-25「歌詞の落ち方、全編下に落ちるで、ただし二行目で消さなくていいよ下まで落として」。
素材（tools/sabi2_v35_lyrfall.py で作る。960×540、141.6 が f_0001）：
  out/work/lyfall_v35/s2_<層>/text/       落ちる字を消した歌詞の層（範囲の外は元へのリンク）。<層> = s2v1-slam_shatter_x2（2S-1・2S-2）、
                                           s2lyr7up-slam_shatter_x2（2S-3・2S-4 の上の段）、s2lyr7rest-slam_shatter_x2（下の段）
  out/work/lyfall_v35/s2_<層>/_sprites.pkl 落ちる字の写し（落ち始めの前のコマの形、層の座標の箱、f0・fs）。_plan.json は同じ中身の一覧
なぜ層の中で落とさないか：2S の 2D は歌詞の層を群ごとに 0.48〜0.6 倍に縮めて動かす（GXF）ので、層の下の縁が画では 440〜541 px になる
（カット 7 の G4 は 440 px）。層の中で落とすとそこで字が切れて消える。そこで落ちる字だけは画の座標で、群の縮み・ずらし（GXF、UP7/REST7 は SPLIT の
ずらしも）を同じに当てて、画の下の縁まで描く。字の色は元と同じ（desat 0.55）、顔の抜き（face_hole）・画の端の薄れ（edge_mask、下の縁 26 px）・
紺の影も元の draw_lyrics と同じ。落ちる字は、その場の歌詞の下に描く（重なった所は後ろを通る）。字の群のカットが終わると、元と同じく一緒に切る。
速さ：元の落ち方（lyrics.py の exit 'fall'：6 単位を 29 コマ、QUAD）＝層で d = 674·((f−f0)/29)² px。画では群の縮みが掛かる（元と同じ）。横 0・回転なし。

使い方（どちらも、描き始める前＝Pool を作る前に呼ぶ）：
  カット 1〜6（tools/sabi2_v8_2d.py の comp で描く）：
      import sabi2_v8_2d as D; import lyric_fall_2s_hook as LFH; LFH.install(D)
      （tone_patch・slam_patch など draw_lyrics を exec で書き換える差し込みを使うなら、それを先に当ててから install。install は今の D.draw_lyrics を包む）
  カット 7（tools/sabi2_v18_2d.py の重ねで描く）：
      import sabi2_v18_2d as S18; import lyric_fall_2s_hook as LFH; LFH.install_c7(S18)
      （v18 の rebuild（層の中で真下へ）を、落ちる字を消しただけの層に替え、落ちる字は S18.D.draw_lyrics の包みで描く。v18 の剥がれた膜の抜き
       （ghost_mask）はそのまま。tools/sabi2_v19_2d.py の fall_patch とは一緒に使わない：fall_patch は層の中で落とすので画の 440 px で字が切れる）
  LFH_OFF=1 で何もしない（比べる用）。"""
import math, os, pickle
import numpy as np
from PIL import Image, ImageChops, ImageFilter
ROOT = os.environ['LM_ROOT']
DIR = os.environ.get('LFH_DIR', ROOT + '/out/work/lyfall_v35')
LAYERS = ('s2v1-slam_shatter_x2', 's2lyr7up-slam_shatter_x2', 's2lyr7rest-slam_shatter_x2')
GROUP = {'2S-1': 'G1', '2S-2': 'G2', '2S-3': 'G3', '2S-4': 'G4'}
_SP = []; _META = {}
_SCALE = [None]
def set_scale(Wd):
    """描く幅 Wd に合わせて写しを伸ばす（一度だけ）"""
    sprites()
    if _SCALE[0] is not None: return
    S = Wd / float(_META.get('W', 960)); _SCALE[0] = S
    if S != 1.0:
        _META['A'] = _META['A'] * S
        for s in _SP:
            s['x'] = s['x'] * S; s['y'] = s['y'] * S
            s['img'] = s['img'].resize((max(1, round(s['img'].width * S)), max(1, round(s['img'].height * S))), Image.BICUBIC)
    print('LOG lyric_fall_2s_hook_r scale', S, flush=True)
def sprites():
    if not _SP:
        for n in LAYERS:
            P = pickle.load(open(f'{DIR}/s2_{n}/_sprites.pkl', 'rb')); _META.update(P['meta'])
            for s in P['sprites']:
                s = dict(s); s['img'] = Image.fromarray(s['tile'], 'RGBA'); _SP.append(s)
    return _SP

def text_layer(name, lf, size):
    """落ちる字を消した層（無ければ None）"""
    p = f'{DIR}/s2_{name}/text/f_{lf:04d}.png'
    if not os.path.exists(p): return None
    im = Image.open(p).convert('RGBA'); return im if im.size == size else im.resize(size)

def wrap_wl(D, wl):
    def wl35(name, kind, t):
        if kind == 'text' and name in LAYERS:
            return text_layer(name, int(round((t - D.WORDS_T0) * D.FPS)) + 1, (D.W, D.H))
        return wl(name, kind, t)
    return wl35

def draw_falls(D, img, t, cn):
    """落ちる字を画の座標で描く（元の draw_lyrics の前に呼ぶ＝その場の歌詞の下）"""
    te = D.teff(t); lf = (te - D.WORDS_T0) * D.FPS + 1; W, H = D.W, D.H
    own = {g: cns for g, cns, _ in D.GROUPS}; A, N = _META['A'], _META['N']
    can = None
    for s in sprites():
        if lf <= s['fs'] + 1e-6: continue
        g = GROUP[s['lid']]
        if cn not in own[g]: continue      # 群のカットが終わったら一緒に切る（元と同じ）
        d = A * (max(0.0, lf - s['f0']) / N) ** 2
        x, y = float(s['x']), float(s['y']) + d
        if s['layer'] != LAYERS[0] and D.SPLIT.get('on'):
            ox, oy = D.SPLIT['off']['G3' if te < 219.6 else 'G4']; x += ox; y += oy
        dx, dy, sc, (cx, cy) = D.GXF[g]
        X, Y = cx + dx + (x - cx) * sc, cy + dy + (y - cy) * sc
        if Y >= H: continue
        tile = D.desat(s['img'], 0.55)
        w_, h_ = max(1, round(tile.width * sc)), max(1, round(tile.height * sc))
        if (w_, h_) != tile.size: tile = tile.resize((w_, h_), Image.BICUBIC)
        if can is None: can = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        can.alpha_composite(tile, (int(round(X)), int(round(Y)))) if 0 <= round(X) and round(Y) >= 0 and round(X) + w_ <= W and round(Y) + h_ <= H else _paste_clip(can, tile, int(round(X)), int(round(Y)))
    if can is None: return
    can = D.face_hole(can, t)
    if getattr(D, 'L7_EDGE', 0) > 0: can.putalpha(ImageChops.multiply(can.split()[3], D.edge_mask()))
    sh = Image.new('RGBA', (W, H), (6, 8, 16, 0)); sh.putalpha(can.split()[3].point(lambda v: int(v * 0.6)).filter(ImageFilter.GaussianBlur(6 * W / 960.0)))
    img.alpha_composite(sh); img.alpha_composite(can)

def _paste_clip(can, tile, X, Y):
    W, H = can.size; x0, y0 = max(0, X), max(0, Y); x1, y1 = min(W, X + tile.width), min(H, Y + tile.height)
    if x0 >= x1 or y0 >= y1: return
    can.alpha_composite(tile.crop((x0 - X, y0 - Y, x1 - X, y1 - Y)), (x0, y0))

def wrap_draw(D, dl):
    def draw_lyrics35(img, t, cn):
        draw_falls(D, img, t, cn); return dl(img, t, cn)
    return draw_lyrics35

def install(D):
    """カット 1〜6：D = sabi2_v8_2d（今の D.wl・D.draw_lyrics を包む）"""
    if os.environ.get('LFH_OFF'): return
    set_scale(D.W); D.wl = wrap_wl(D, D.wl); D.draw_lyrics = wrap_draw(D, D.draw_lyrics)
    print('LOG lyric_fall_2s_hook_r c16', len(_SP), 'sprites', flush=True)

def install_c7(S18):
    """カット 7：S18 = sabi2_v18_2d（S18.D = sabi2_v15_2d）。v18 の層の中の落とし（rebuild）を、消しただけの層に替える"""
    if os.environ.get('LFH_OFF'): return
    D = S18.D; set_scale(D.W)
    S18.plan_tracks = lambda: None
    def rebuild35(name, f):
        im = text_layer(name, f, (S18.LW, S18.LH))
        return None if im is None else np.asarray(im).copy()
    S18.rebuild = rebuild35
    S18._wl = wrap_wl(D, S18._wl)      # 範囲の外（F_A〜F_B の外）も消した層を読む
    D.draw_lyrics = wrap_draw(D, D.draw_lyrics)
    print('LOG lyric_fall_2s_hook_r c7', len(_SP), 'sprites', flush=True)
