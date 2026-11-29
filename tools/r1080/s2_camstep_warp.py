"""[r1080 11-26] 2 番サビの人物の層を「カメラも 2 コマ打ち」（tools/r1080/s2_3d_r.py S2R_CAMSTEP_OVS＝m で描いた物）から、毎コマの本当のカメラへ 2D でずらして組む。
作者 11-26：りりせの出る所は全部「カメラの見えも 2 コマ」（体と同じコマで打ったカメラで描き、本当のカメラの画の位置へずらす）。
tools/r1080/s1_camstep_warp.py（1S）と同じ考え：打ったカメラでの点（proj の uv）→ 本当のカメラでの点（uvt）の相似変換を、頭・首・目・鼻・口・あご・肩・胸の点で最小二乗で求めて
  体 f_ と眉 b_ を（別々に、同じ変換で）premultiplied のまま Lanczos でずらし、overscan の外を切る。眉は 2D（Src.img）が 0.5 で重ねるので、ここでは重ねない（今の 2S の作りと同じ）。
  1 コマで WARP_FB_PX（20 px、元の画の大きさで）を超えて動く所は、ずらしでは形が合わないので止まる（毎コマのカメラの絵が要る。数を出す）。
組み（tools/sabi2_v19_assemble.py と同じ並べ方）：
  47–105 Ak／106–232 C26／233–274 Ak／275–407 A／408–493 C5／494–575 C26 → <出力>/conte（W×H、proj_anim.json は本当のカメラ）
  576–772 B2（上に余白 TE）→ <出力>_c7top/conte（W×(H+TE)、proj_anim.json は元の画の座標＝下の H 行の座標、proj_anim_ext.json は余白つきの座標）と <出力>/conte（下の H 行）
usage: uv run --with opencv-python-headless --with numpy python3 tools/r1080/s2_camstep_warp.py <出力 dir（新しい）> <W> <H> <TE> A=<dir> Ak=<dir> C5=<dir> C26=<dir> B2=<dir>
  （各 dir は out/work/r1080/s2/3d/<名前>、その下の conte を読む）"""
import json, os, sys
import numpy as np, cv2
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
PTS = ['head', 'neck', 'eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow', 'shoulderL', 'shoulderR', 'chest']
SRCMAP = [(47, 105, 'Ak'), (106, 232, 'C26'), (233, 274, 'Ak'), (275, 407, 'A'), (408, 493, 'C5'), (494, 575, 'C26'), (576, 772, 'B2')]
C7 = 576

def sim_fit(a, b):
    ma, mb = a.mean(0), b.mean(0); A, Bm = a - ma, b - mb
    U, S, Vt = np.linalg.svd(Bm.T @ A / len(a)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (A ** 2).sum(1).mean()
    return s, R, mb - s * R @ ma

def warp_png(path, M, moved, crop, out):
    if not os.path.exists(path): return False
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    P = np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]])
    Ho, Wo = P.shape[:2]
    if moved > 0.02:
        P = cv2.warpAffine(P, M, (Wo, Ho), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        P[..., 3] = np.clip(P[..., 3], 0, 1); P[..., :3] = np.clip(P[..., :3], 0, P[..., 3:])
    x0, y0, w, h = crop; P = P[y0:y0 + h, x0:x0 + w]
    al = P[..., 3:]; col = np.where(al > 1e-6, P[..., :3] / np.maximum(al, 1e-6), 0)
    cv2.imwrite(out, np.round(np.clip(np.dstack([col, al]), 0, 1) * 255).astype(np.uint8)); return True

def true_rec(r, m):
    q = {}
    for k, v in r.items():
        if isinstance(v, dict) and 'uvt' in v:
            u, vv, z = v['uvt']; q[k] = dict(uv=[round(u * (1 + 2 * m) - m, 5), round(vv * (1 + 2 * m) - m, 5), z], rel=v['rel'])
        elif k == 'camt': q['cam'] = dict(r.get('cam', {}), **{kk: vv for kk, vv in v.items() if kk != 'ovs'})
        elif k != 'cam': q[k] = v
    return q

def remap(o, H, TE):
    if isinstance(o, dict):
        return {k: ([v[0], round((v[1] * (H + TE) - TE) / H, 5)] + v[2:] if k == 'uv' and isinstance(v, list) and len(v) >= 2 else remap(v, H, TE)) for k, v in o.items()}
    if isinstance(o, list): return [remap(x, H, TE) for x in o]
    return o

def main(out, W, H, TE, dirs):
    D1, D7 = f'{out}/conte', f'{out}_c7top/conte'
    for d in (D1, D7): assert not os.path.exists(d), d; os.makedirs(d)
    PJ = {k: json.load(open(f'{v}/conte/proj_anim.json')) for k, v in dirs.items()}
    PO, PT, PE, LOG = {}, {}, {}, {}
    FBPX = float(os.environ.get('WARP_FB_PX', '20')); over = []
    for a, b, tg in SRCMAP:
        src = f'{dirs[tg]}/conte'
        for f in range(a, b + 1):
            r = PJ[tg][str(f)]; m = r['camt']['ovs']; Ht = H + (TE if f >= C7 else 0)
            Wo, Ho = int(round(W * (1 + 2 * m))), int(round(Ht * (1 + 2 * m)))
            ks = [k for k in PTS if k in r and 'uvt' in r[k] and r[k]['uv'][2] > 0]
            A_ = np.array([[r[k]['uv'][0] * Wo, r[k]['uv'][1] * Ho] for k in ks]); B_ = np.array([[r[k]['uvt'][0] * Wo, r[k]['uvt'][1] * Ho] for k in ks])
            s, R, t = sim_fit(A_, B_); M = np.hstack([s * R, t[:, None]])
            res = float(np.abs((s * (R @ A_.T)).T + t - B_).max()); moved = float(np.abs(B_ - A_).max())
            if moved > FBPX * W / 1920.0: over.append((f, round(moved, 1)))
            crop = (int(round(m * W)), int(round(m * Ht)), W, Ht)
            if f < C7:
                for p in ('f', 'b'): warp_png(f'{src}/{p}_{f:04d}.png', M, moved, crop, f'{D1}/{p}_{f:04d}.png')
                PO[str(f)] = true_rec(r, m)
            else:
                for p in ('f', 'b'):
                    if warp_png(f'{src}/{p}_{f:04d}.png', M, moved, crop, f'{D7}/{p}_{f:04d}.png'):
                        im = cv2.imread(f'{D7}/{p}_{f:04d}.png', cv2.IMREAD_UNCHANGED); cv2.imwrite(f'{D1}/{p}_{f:04d}.png', im[TE:TE + H])
                q = true_rec(r, m); PE[str(f)] = q; PT[str(f)] = remap(q, H, TE); PO[str(f)] = PT[str(f)]
            LOG[f] = dict(s=round(float(s), 5), rot=round(float(np.degrees(np.arctan2(R[1, 0], R[0, 0]))), 3), fit_res_px=round(res, 3), moved_px=round(moved, 2), src=tg)
    json.dump(PO, open(f'{D1}/proj_anim.json', 'w'), ensure_ascii=False)
    json.dump(PT, open(f'{D7}/proj_anim.json', 'w'), ensure_ascii=False); json.dump(PE, open(f'{D7}/proj_anim_ext.json', 'w'), ensure_ascii=False)
    for n in ('anchors.json', 'step_mouth.json', 'mouth_smooth.json'):
        p = f'{dirs["C26"]}/conte/../{n}'
        if not os.path.exists(p): p = f'{dirs["C26"]}/{n}'
        if os.path.exists(p): os.system(f'cp "{p}" "{out}/{n}"')
    json.dump(LOG, open(f'{out}/warp.json', 'w'))
    mv = [v['moved_px'] for v in LOG.values()]; rs = [v['fit_res_px'] for v in LOG.values()]
    print('LOG warp frames', len(LOG), 'moved px max', max(mv), 'mean', round(float(np.mean(mv)), 2), 'fit residual max', max(rs), flush=True)
    big = sorted(((v['moved_px'], f) for f, v in LOG.items()), reverse=True)[:10]
    print('LOG biggest moves (px at the drawn size)', big, flush=True)
    print('LOG over', FBPX, 'px (1920 換算)：', len(over), over[:20], flush=True)

if __name__ == '__main__':
    out, W, H, TE = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    dirs = dict(x.split('=', 1) for x in sys.argv[5:])
    main(out, W, H, TE, dirs)
