"""[r1080 11-26] 「カメラの見えも 2 コマ」の 2D のずらし（区間を問わない版。docs/render_board.md の作り方）。
cam_step＋overscan で描いた sabi_conte 系の連番の dir（proj_anim.json に uvt・camt）を、1 コマごとに 打ったカメラ→本当のカメラ の相似変換でずらして overscan を切る。
  ずらす層：WARP_LAYERS（既定 f,b,c＝体・眉・人物だけ）。同じ変換を全部に掛ける。ほかの層（w_＝本当のカメラで描いた字の層など）はそのまま（元の大きさであることを確かめて）写す。
  1 コマで WARP_FB_PX（既定 20）px を超えてずれる所は、WARP_FB_DIR（毎コマのカメラで描いた同じ体の連番、元の大きさ）の同じ名前の層と proj を使う。無ければずらす（印を付ける）。
  proj_anim.json：uv を uvt（切った後の座標）に、cam を camt に置き換える。
usage: uv run --with opencv-python-headless --with numpy python3 tools/r1080/camstep_warp_dir.py <src conte dir> <出力 conte dir（新しい）> <W> <H>   → 出力に連番・proj_anim.json・warp.json"""
import json, os, re, shutil, sys
import numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
PTS = ['head', 'neck', 'eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow', 'shoulderL', 'shoulderR', 'chest']
SRC, OUT, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
LAY = os.environ.get('WARP_LAYERS', 'f,b,c').split(','); FB = os.environ.get('WARP_FB_DIR'); FBPX = float(os.environ.get('WARP_FB_PX', '20'))

def sim_fit(a, b):
    ma, mb = a.mean(0), b.mean(0); A, Bm = a - ma, b - mb
    U, S, Vt = np.linalg.svd(Bm.T @ A / len(a)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (A ** 2).sum(1).mean()
    return s, R, mb - s * R @ ma

def warp_png(p, M, m, out):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    Ho, Wo = im.shape[:2]
    P = np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]])
    if M is not None:
        P = cv2.warpAffine(P, M, (Wo, Ho), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        P[..., 3] = np.clip(P[..., 3], 0, 1); P[..., :3] = np.clip(P[..., :3], 0, P[..., 3:])
    x0, y0 = int(round(m * W)), int(round(m * H)); P = P[y0:y0 + H, x0:x0 + W]
    assert P.shape[:2] == (H, W), (p, P.shape)
    al = P[..., 3:]; col = np.where(al > 1e-6, P[..., :3] / np.maximum(al, 1e-6), 0)
    cv2.imwrite(out, np.round(np.clip(np.dstack([col, al]), 0, 1) * 255).astype(np.uint8))

def job(f):
    r = PA[str(f)]; m = r['camt']['ovs']; info = {}
    Ho = int(round(H * (1 + 2 * m))); Wo = int(round(W * (1 + 2 * m)))
    ks = [k for k in PTS if k in r and 'uvt' in r[k] and r[k]['uv'][2] > 0]
    a = np.array([[r[k]['uv'][0] * Wo, r[k]['uv'][1] * Ho] for k in ks]); b = np.array([[r[k]['uvt'][0] * Wo, r[k]['uvt'][1] * Ho] for k in ks])
    s, R, t = sim_fit(a, b); moved = float(np.abs(b - a).max()); res = float(np.abs((s * (R @ a.T)).T + t - b).max())
    c = np.array([Wo / 2, Ho / 2]); d = s * R @ c + t - c
    info = dict(dx=round(float(d[0]), 2), dy=round(float(d[1]), 2), s=round(float(s), 5), rot=round(float(np.degrees(np.arctan2(R[1, 0], R[0, 0]))), 3), fit_res_px=round(res, 3), moved_px=round(moved, 2))
    fb = FB and moved > FBPX and os.path.exists(f'{FB}/proj_anim.json')
    for L in LAY:
        p = f'{SRC}/{L}_{f:04d}.png'
        if not os.path.exists(p): continue
        if fb:
            q = f'{FB}/{L}_{f:04d}.png'
            if os.path.exists(q): shutil.copy(q, f'{OUT}/{L}_{f:04d}.png'); continue
        warp_png(p, np.hstack([s * R, t[:, None]]) if moved > 0.02 else None, m, f'{OUT}/{L}_{f:04d}.png')
    info['fallback'] = bool(fb); info['big_no_fb'] = bool(moved > FBPX and not fb)
    return f, info

if __name__ == '__main__':
    assert not os.path.exists(OUT), OUT
    os.makedirs(OUT)
    PA = json.load(open(f'{SRC}/proj_anim.json'))
    fs = sorted(int(k) for k in PA)
    with ProcessPoolExecutor(int(os.environ.get('NPROC', '6'))) as ex: LOG = dict(ex.map(job, fs))
    PFB = json.load(open(f'{FB}/proj_anim.json')) if FB and os.path.exists(f'{FB}/proj_anim.json') else {}
    PO = {}
    for f in fs:
        r = PA[str(f)]; m = r['camt']['ovs']
        if LOG[f]['fallback']: PO[str(f)] = PFB[str(f)]; continue
        q = {}
        for k, v in r.items():
            if isinstance(v, dict) and 'uvt' in v:
                u, vv, z = v['uvt']; q[k] = dict(uv=[round(u * (1 + 2 * m) - m, 4), round(vv * (1 + 2 * m) - m, 4), z], rel=v['rel'])
            elif k == 'camt': q['cam'] = dict(v)
            elif k != 'cam': q[k] = v
        PO[str(f)] = q
    # ずらさない層（w_ など）：元の大きさを確かめて写す
    for fn in sorted(os.listdir(SRC)):
        mm = re.match(r'([a-z]+)_(\d{4})\.png$', fn)
        if fn == 'proj_anim.json' or (mm and mm.group(1) in LAY): continue
        if mm:
            from PIL import Image
            assert Image.open(f'{SRC}/{fn}').size == (W, H), fn
        shutil.copy(f'{SRC}/{fn}', f'{OUT}/{fn}')
    json.dump(PO, open(f'{OUT}/proj_anim.json', 'w'), ensure_ascii=False)
    json.dump(LOG, open(f'{OUT}/../{os.path.basename(OUT)}_warp.json', 'w'))
    mv = [v['moved_px'] for v in LOG.values()]
    print('LOG warp frames', len(LOG), 'moved max', max(mv), 'mean', round(float(np.mean(mv)), 2), 'fit res max', max(v['fit_res_px'] for v in LOG.values()),
          'fallback', sum(v['fallback'] for v in LOG.values()), 'big without fallback', [f for f, v in LOG.items() if v['big_no_fb']], flush=True)
