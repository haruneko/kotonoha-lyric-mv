"""[間奏1 v62j 11-26] 1S の最後のカット（「舞う」の終わり 127.9〜128.875＝通しの F3070〜3093）の背景の句から、古い間奏への「つなぎ」（sbT）を外して描き直す。
作者 11-26（v62i を見て）：「背景の字の降り方がシーンの変更後に変えるつもりがシーン転換前に変な変わり方してしまってるから、シーン変化のところよく見て！」
原因：tools/sabi_2d.py:620〜628 の sbT（11-15 の古い間奏＝山の上の流れへ切るためのつなぎ）。127.9 から背景の句そのものが落ち始め、128.5 から加速して
  画の横 0.515 へ絞り込み、明るさも 2.2 倍まで上がる。間奏の入りを空から落ちる案 A（v62i）に変えたので、この「柱になって落ちる」がカットの前に漏れて見える。
直し：tools/sabi1_sky_v3.py（通しの 1S の 2D、v58_rebuild.sh s1 と同じ環境）を読み込み、draw_bg_phrases の fall と明るさの上げだけを外す。
  背景の句は 1S の最後のカットのそれまでと同じ動き（bg_recs の落ち）のまま切りまで続き、新しい落ち（帯から）は切りの後 F3094 からだけ。
  ほかの層（人物・歌詞・空・彩り）は元のまま。元のスクリプトは変えない。
usage: v58_rebuild.sh s1 と同じ環境（source out/work/sabi_conte/kpenv_v17.sh; NO_GLYPH=1 SRC_TAG=v20b S22_LYD=out/work/lyfall_v57/s1v57）で
       S1K_OUT=<dir> uv run --with pillow --with numpy --with scipy python3 tools/il1_v62j_s1end.py 740,745:772"""
import os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import sabi1_sky_v3 as K3
S = K3.S; V22 = K3.V22

_dbp = S.draw_bg_phrases
def draw_bg_phrases(img, t, recs, avoid=None, keep_out=(), alpha_k=1.0, peeled=None, fall=None):
    if t >= 127.9:
        if t >= 128.5: alpha_k = alpha_k / (1.0 + 1.2 * min(1.0, (t - 128.5) / 0.38))      # sbT の明るさの上げを戻す
        fall = None                                                                      # sbT の落ちと絞り込みを外す
    return _dbp(img, t, recs, avoid=avoid, keep_out=keep_out, alpha_k=alpha_k, peeled=peeled, fall=fall)
S.draw_bg_phrases = draw_bg_phrases

if __name__ == '__main__':
    outf = os.environ['S1K_OUT']; os.makedirs(outf, exist_ok=True)
    fs = []
    for a in sys.argv[1].split(','):
        fs += list(range(*[int(v) for v in a.split(':')])) if ':' in a else [int(a)]
    fs = [f for f in fs if not os.path.exists(f'{outf}/f_{f:04d}.png')]
    from multiprocessing import Pool
    with Pool(int(os.environ.get('NPROC', '8')), initializer=V22.init, initargs=(outf,)) as pool:
        for x in pool.imap_unordered(V22.render_one, fs): print('done', x, flush=True)
