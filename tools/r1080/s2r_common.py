"""[r1080 11-26 T10] 2 番サビ（2S）の 2D を解像度の倍率つきで描く写し（tools/r1080/*_r.py の 2S 分）が共通に使う物。
元の 2S の 2D（tools/sabi2_v8_2d.py・sabi2_v8_sky.py・sabi2_v15_2d.py・sabi2_v15_sky.py・sabi2_v15b〜v18_2d.py・lyric_fall_2s_hook.py・
sabi2_v19b_join2b.py・s2sky_gc_v1.py）は 960×540 に固定で、画素の値（ぼかしの σ・ずらし・字の大きさ・落ちる量など）を直に書いている。
写しは S2R_W／S2R_H（既定 960×540）で描き、画素の値を K＝W/960 倍する。K＝1 なら元と同じ画素になること（突き合わせで確かめる）。
入力の層（人物の 3D の連番、歌詞の層、落ちる字の写し）は大きさが違えば (W,H) へ伸ばして読む（1080 の層ができる前の試し用）。"""
import os
from PIL import Image
W = int(os.environ.get('S2R_W', '960')); H = int(os.environ.get('S2R_H', '540'))
K = W / 960.0
assert abs(H / 540.0 - K) < 1e-9, (W, H)
def kp(v): return v * K
def ki(v): return int(round(v * K))
def kodd(v):
    """MedianFilter・MaxFilter などの奇数の大きさ"""
    n = int(round(v * K)); return n if n % 2 else n + 1
def fit(im, size, resample=Image.BICUBIC):
    """層を (w,h) に（同じ大きさならそのまま＝K＝1 で元と同じ画素）"""
    return im if im.size == tuple(size) else im.resize(tuple(size), resample)
