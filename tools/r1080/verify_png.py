"""[r1080 11-26] 連番の PNG を全部開けて 1920x1080 で壊れていないか確かめる（Windows の一時置き場から mv した後に壊れるコマがある）。壊れがあれば終了コード 1。usage: python3 tools/r1080/verify_png.py <dir>…"""
import sys, os
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
def chk(p):
    try:
        im = Image.open(p); im.load(); return None if im.size == (1920, 1080) else (p, im.size)
    except Exception as e: return (p, str(e))
bad = []
for d in sys.argv[1:]:
    fs = sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith('.png'))
    with ThreadPoolExecutor(12) as ex: r = [x for x in ex.map(chk, fs) if x]
    print(d, len(fs), 'bad', len(r), r[:3]); bad += r
sys.exit(1 if bad else 0)
