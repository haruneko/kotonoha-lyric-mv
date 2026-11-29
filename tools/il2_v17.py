"""[il2c v17 11-24] 間奏 2（227.71〜254.1）。tools/il2_v16.py の流れ・カメラ・見上げる影はそのまま、空を「星空とわかる」形に。
作者 11-24（v16）：「色はつかないならむしろ星空とわかる感じでいいよ、なんか今の絵はわざとらしい。それと、文字がうえに昇る時なんで左右に揺らすの？？…」
変えた所（2S 側は tools/sabi2_v17_2d.py）：
  1. 星の明るさ：1 粒ずつ N(>F) ∝ F^-1.25（輝星表の等級ごとの数：1 等で約 3.1 倍）。F 0.6 以上を段 2、2.0 以上（全体の約 2%）だけ細い十字の段 3。
     天の川の帯の星は暗い側（F の下限 0.05、0.6 倍）で数が多い＝帯に沿って密になる。
  2. 色：12 色相をやめ、星の色味（青白 30%・白 35%・黄白 25%・淡い橙 10%、彩度 0.2 以下）。
  3. 星座の置き場をやめた（2S の色の星は同じ x のまま上へ昇り、でたらめな高さで止まる）。
  4. 昇る字（IL-1）の横の揺れと横の寄りをやめ、まっすぐ昇る。立ち上りの箔の横の流れ（±0.6%）もやめる。
  流れ（褪せ 247.06・闇・銀→淡い金→白）と人物・カメラは v16 のまま。
  uv run --with pillow --with numpy --with scipy python3 tools/il2_v17.py OUT_DIR [F0 F1]"""
import os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
import numpy as np
import sabi2_v17_2d as S17
import il2_v16 as V
IL = V.IL
_DONE = []
def init17():
    if _DONE: return
    V.init(); rng = np.random.default_rng(1719)
    ns = len(IL.STARS); SV = IL.SV; band = V._R['band']
    F = S17.pick_flux(rng, len(SV)); F[band] = 0.6 * (0.05 * rng.random(band.sum()) ** (-1 / S17.SLOPE))
    tier = S17.flux_tier(F); amp = S17.flux_amp(F) * rng.uniform(0.85, 1.0, len(SV))
    rgb = np.array([S17.pick_tint(rng) for _ in range(len(SV))])
    V._R['tier'] = tier; V._R['rgb'] = rgb; V._R['bmul'] = amp / np.maximum(IL.SB, 1e-3)
    for i, st in enumerate(IL.STARS):
        st['tier'] = int(tier[i]); st['rgb'] = rgb[i]; st['b'] = float(amp[i])
    for r in IL.RISE: r['x0'] = r['st']['x']; r['sw'] = 0.0
    for nd in IL.NEAR: nd['rgb'] = S17.pick_tint(rng)
    for f in V.FOIL: f['x1'] = f['x0']
    _DONE.append(1)
    print('LOG il17 tiers', {k: int((tier == k).sum()) for k in (1, 2, 3)}, flush=True)
_init16 = V.init
def frame(F):
    init17(); return V.frame(F)
OUT = None
def _w(F):
    frame(F).convert('RGB').save(f'{OUT}/F_{F}.png'); return F
def _pinit(out):
    global OUT
    OUT = out; init17()
if __name__ == '__main__':
    out = sys.argv[1]; F0, F1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (5465, 6097)
    assert not os.path.exists(out) or os.environ.get('IL17_ADD'), out
    os.makedirs(out, exist_ok=True)
    Fs = [int(x) for x in os.environ['IL17_LIST'].split(',')] if os.environ.get('IL17_LIST') else list(range(F0, F1 + 1))
    import multiprocessing as mp
    init17()
    with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=_pinit, initargs=(out,)) as pool:
        n = sum(1 for _ in pool.imap(_w, Fs, chunksize=2))
    print('LOG frames', n, flush=True)
