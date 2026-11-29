"""[11-27 bmcs] tools/r1080/bm_compose.py（Bメロの 1080 の組み）を、世界の連番だけ差し替えて走らせる（bm_compose.py は触らない）。
世界の連番は tools/r1080/bm_camstep_warp.py の出力（1920x1080、f_0145〜＝Blender のフレーム）。歌詞・手前の箔・撮影処理は bm_compose.py と同じ。
usage: BM_TEXT=out/work/r1080/bm/bm_text_h2k python3 tools/r1080/bm_camstep_compose.py <out dir（新しい）> <touch の世界> <talk の世界> <nod の世界> <clasp の世界>"""
import json, os, sys, time, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_compose as B

if __name__ == '__main__':
    out = sys.argv[1]; WD = dict(zip(('touch', 'talk', 'nod', 'clasp'), sys.argv[2:6]))
    assert not os.path.exists(out), out
    os.makedirs(out + '/comp'); T = {}
    for p in B.PARTS:
        p = (p[0], WD[p[0]]) + tuple(p[2:])
        if p[0] in os.environ.get('BMCS_NOFRONT', '').split(','): p = p[:2] + (None,) + p[3:]      # 11-27：手前の箔の層を重ねない（1S の入りを言葉の奔流に替えた握る手）
        t = time.time(); B.part(*p, out); T[p[0]] = dict(frames=p[4] - p[3], sec=round(time.time() - t, 1), world=p[1]); print('comp', p[0], T[p[0]], flush=True)
    a, b = B.PARTS[0][3], B.PARTS[-1][4]
    t = time.time(); os.makedirs(out + '/F')
    subprocess.run(['python3', 'tools/fx1080.py', 'apply', f'{out}/comp/c_%05d.png', f'{out}/F/f_%05d.png', 'satsuei+gmap+grain', '--base-h', '270',
                    '--start', str(a), '--out-start', str(a), '--set', 'gmap_op=0.25'], check=True)   # bm_compose.py と同じ（--set は直後の 1 つだけ効く）
    T['fx'] = dict(frames=b - a, sec=round(time.time() - t, 1)); json.dump(T, open(f'{out}/times.json', 'w'), indent=1)
