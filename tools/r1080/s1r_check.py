"""[r1080 11-26 T03] 1 番サビの 1080 の人物の層の検査（何も書き換えない）。
  koma  <proj_anim.json>…            カットごとに首・肩・頭の 3D 位置が前のコマと同じコマの割合（2 コマ打ちで約 50%、毎コマ ≈0%。tools/sabi3_v16_koma.py と同じ物差し）
  cam   <新 proj> <旧 proj>          カット 1 の 70〜82 のカメラの高さ・横（mm）を並べる
  proj2 <新 proj> <旧 proj> <出力 dir> tools/motion_check_v61b.py の proj2（カメラ・口・体のキー・髪の先の飛び）を新旧に
  mouth <新 conte> <新 proj> <旧 conte> <旧 proj> <出力 dir>  口のまわりの窓の 1 コマの跳ね（motion_check_v61b.py の mouth_patch を 960 に縮めて）"""
import json, os, sys
import numpy as np
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
CUTS = [(98.8, 99.70, 'c1 入り'), (99.70, 103.2, 'c1 歌えよ'), (103.2, 106.76, 'c2'), (106.76, 110.3, 'c3 語れよ'), (110.3, 113.82, 'c4'),
        (113.82, 117.35, 'c5'), (117.35, 120.88, 'c6'), (120.88, 128.6, 'c7'), (128.6, 128.95, 'c8')]

def koma(js):
    P = json.load(open(js)); out = {}
    for a, b, n in CUTS:
        same = tot = 0; prev = None
        for f in sorted(int(k) for k in P):
            t = P[str(f)]['t']
            if not (a <= t < b): continue
            cur = tuple(round(x, 5) for k in ('neck', 'shoulderL', 'shoulderR', 'head') for x in P[str(f)][k]['rel'])
            if prev is not None: tot += 1; same += (cur == prev)
            prev = cur
        out[n] = (round(100 * same / max(1, tot), 1), tot)
    return out

def cam(jn, jo):
    N, O = json.load(open(jn)), json.load(open(jo))
    for f in range(68, 84):
        a, b = N[str(f)]['cam']['loc'], O[str(f)]['cam']['loc']
        print(f, N[str(f)]['t'], 'new z %.1f x %.1f' % (a[2] * 1000, a[0] * 1000), '| old z %.1f x %.1f' % (b[2] * 1000, b[0] * 1000))

def proj2(jn, jo, out):
    import motion_check_v61b as M
    os.makedirs(out, exist_ok=True); M.OUT = out
    M.SETS = [('1S_new', jn, 0.0, (98.8, 128.9)), ('1S_old', jo, 0.0, (98.8, 128.9))]
    M.proj2()

def mouth(dn, jn, do, jo, out):
    import cv2, motion_check_v61b as M
    res = []
    for name, d, js in (('1S_new', dn, jn), ('1S_old', do, jo)):
        PA = json.load(open(js)); fs = sorted(int(k) for k in PA if 98.8 <= PA[k]['t'] < 128.9)
        P = []; T = []; ok = []
        for f in fs:
            im = cv2.imread(f'{d}/f_{f:04d}.png', cv2.IMREAD_UNCHANGED)
            T.append(PA[str(f)]['t'])
            if im is None: P.append(None); ok.append(False); continue
            if im.shape[1] != 960: im = cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA)
            H, W = im.shape[:2]; u, v, w = PA[str(f)]['mouth']['uv']
            cx, cy = int(u * W), int(v * H); r = int(0.10 * W)
            if not (0 <= u <= 1 and 0 <= v <= 1 and w > 0): P.append(None); ok.append(False); continue
            x0, y0 = max(0, cx - r), max(0, cy - r // 2); x1, y1 = min(W, cx + r), min(H, cy + r)
            g = cv2.cvtColor(im[y0:y1, x0:x1, :3], cv2.COLOR_BGR2GRAY).astype(np.float32) * (im[y0:y1, x0:x1, 3].astype(np.float32) / 255)
            P.append(cv2.resize(g, (48, 40), interpolation=cv2.INTER_AREA)); ok.append(True)
        n = len(fs); pop = np.zeros(n)
        for i in range(1, n - 1):
            if ok[i - 1] and ok[i] and ok[i + 1]:
                a = float(np.abs(P[i] - P[i - 1]).mean()); b = float(np.abs(P[i] - P[i + 1]).mean()); c = float(np.abs(P[i + 1] - P[i - 1]).mean())
                pop[i] = min(a, b) - c
        z = M.zloc(pop, floor=0.4)
        k = 0
        for i in range(2, n - 2):
            if pop[i] >= 1.2 and z[i] >= 5:
                res.append(dict(src=name, t=round(T[i], 3), frame=fs[i], pop=round(float(pop[i]), 2), z=round(float(z[i]), 1))); k += 1
        print(name, n, 'コマ、口の旗', k)
    os.makedirs(out, exist_ok=True); json.dump(res, open(f'{out}/mouth_flags.json', 'w'), ensure_ascii=False, indent=1)
    for r_ in res: print(r_['src'], r_['t'], r_['frame'], r_['pop'], r_['z'])

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'koma':
        for js in a[1:]: print(js, koma(js))
    elif a[0] == 'cam': cam(a[1], a[2])
    elif a[0] == 'proj2': proj2(a[1], a[2], a[3])
    elif a[0] == 'mouth': mouth(*a[1:6])
