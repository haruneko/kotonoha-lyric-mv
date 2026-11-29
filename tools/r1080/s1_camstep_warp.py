"""[r1080 11-26] 人物の層を「カメラも 2 コマ打ち」で描いた物（cfg cam_step・overscan、tools/r1080/s1_3d_r.py S1R_CAMSTEP=1）を、
毎コマの本当のカメラでの画の位置へ 2D でずらす（作者「カメラワークによる変化は二コマになってなくない？」）。
  打ったカメラでの点（proj の uv）→ 本当のカメラでの点（uvt）の相似変換（平行移動・拡大・回転）を、頭・首・目・鼻・口・あご・肩・胸の点で最小二乗で求めて、
  体＋眉 0.5（tools/sabi1_brow.py の merge と同じ）を premultiplied のまま Lanczos でずらし、overscan の外側を切って元の大きさにする。
  proj_anim.json の uv は本当のカメラの値（uvt を切った後の画の座標へ）に、cam は本当のカメラに置き換える（2D の顔のマスク・字の置き場は今のまま毎コマの顔を追う）。
速いカメラの振り（1 コマで WARP_FB_PX＝20 px を超えてずれる所。99.70 の寄りの押し込み 72 だけ）は 2D のずらしでは形が合わないので、
  WARP_FB_DIR（毎コマのカメラで描いた人物＝体＋眉済みの連番 s1r_v1/conte3d/conte）を縮めて使い、proj もそちらの値にする。
usage: uv run --with opencv-python-headless --with numpy python3 tools/r1080/s1_camstep_warp.py <A tag> <B tag> <出力 dir（新しい）> <W> <H>   → <出力>/conte/f_####.png・proj_anim.json・warp.json"""
import json, os, sys
import numpy as np, cv2
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
B_FR = (409, 578)
PTS = ['head', 'neck', 'eyeL', 'eyeR', 'nose', 'mouth', 'chin', 'brow', 'shoulderL', 'shoulderR', 'chest']

def sim_fit(a, b):
    """b ≈ s R a + t（Umeyama）"""
    ma, mb = a.mean(0), b.mean(0); A, Bm = a - ma, b - mb
    U, S, Vt = np.linalg.svd(Bm.T @ A / len(a)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (A ** 2).sum(1).mean()
    return s, R, mb - s * R @ ma

def main(ta, tb, out, W, H):
    A, Bd = f'out/work/r1080/s1/3d/{ta}/conte', f'out/work/r1080/s1/3d/{tb}/conte'
    assert not os.path.exists(out), out
    os.makedirs(out + '/conte')
    pa = json.load(open(A + '/proj_anim.json')); pb = json.load(open(Bd + '/proj_anim.json'))
    for f in range(B_FR[0], B_FR[1] + 1): pa[str(f)] = pb[str(f)]
    PO = {}; LOG = {}
    for f in range(49, 772):
        src = Bd if B_FR[0] <= f <= B_FR[1] else A
        r = pa[str(f)]; m = r['camt']['ovs']
        im = cv2.imread(f'{src}/f_{f:04d}.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        br = cv2.imread(f'{src}/b_{f:04d}.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        Ho, Wo = im.shape[:2]
        # 眉 0.5 を重ねる（PIL の alpha_composite と同じ：straight の over）
        ba = br[..., 3:] * 0.5; ia = im[..., 3:]
        oa = ba + ia * (1 - ba)
        pm = br[..., :3] * ba + im[..., :3] * ia * (1 - ba)          # premultiplied の色
        P = np.dstack([pm, oa])
        ks = [k for k in PTS if k in r and 'uvt' in r[k] and r[k]['uv'][2] > 0]
        a = np.array([[r[k]['uv'][0] * Wo, r[k]['uv'][1] * Ho] for k in ks]); b = np.array([[r[k]['uvt'][0] * Wo, r[k]['uvt'][1] * Ho] for k in ks])
        s, R, t = sim_fit(a, b)
        res = float(np.abs((s * (R @ a.T)).T + t - b).max())
        M = np.hstack([s * R, t[:, None]])
        moved = float(np.abs(b - a).max())
        FB = os.environ.get('WARP_FB_DIR')
        if FB and moved > float(os.environ.get('WARP_FB_PX', '20')):
            fb = cv2.imread(f'{FB}/f_{f:04d}.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
            fp = np.dstack([fb[..., :3] * fb[..., 3:], fb[..., 3:]])
            fp = cv2.resize(fp, (W, H), interpolation=cv2.INTER_AREA)
            al = fp[..., 3:]; col = np.where(al > 1e-6, fp[..., :3] / np.maximum(al, 1e-6), 0)
            cv2.imwrite(f'{out}/conte/f_{f:04d}.png', np.round(np.clip(np.dstack([col, al]), 0, 1) * 255).astype(np.uint8))
            PO[str(f)] = json.load(open(f'{FB}/proj_anim.json'))[str(f)]
            LOG[f] = dict(dx=0, dy=0, s=1, rot=0, fit_res_px=round(res, 3), moved_px=round(moved, 2), fallback=True); continue
        if moved > 0.02:
            P = cv2.warpAffine(P, M, (Wo, Ho), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            P[..., 3] = np.clip(P[..., 3], 0, 1); P[..., :3] = np.clip(P[..., :3], 0, P[..., 3:])
        x0, y0 = int(round(m * W)), int(round(m * H)); P = P[y0:y0 + H, x0:x0 + W]
        al = P[..., 3:]; col = np.where(al > 1e-6, P[..., :3] / np.maximum(al, 1e-6), 0)
        o = np.dstack([col, al]); cv2.imwrite(f'{out}/conte/f_{f:04d}.png', np.round(np.clip(o, 0, 1) * 255).astype(np.uint8))
        LOG[f] = dict(dx=round(float(t[0] + (s * R @ np.array([Wo / 2, Ho / 2]))[0] - Wo / 2), 2), dy=round(float(t[1] + (s * R @ np.array([Wo / 2, Ho / 2]))[1] - Ho / 2), 2),
                      s=round(float(s), 5), rot=round(float(np.degrees(np.arctan2(R[1, 0], R[0, 0]))), 3), fit_res_px=round(res, 3), moved_px=round(moved, 2))
        q = {}
        for k, v in r.items():
            if isinstance(v, dict) and 'uvt' in v:
                u, vv, z = v['uvt']; q[k] = dict(uv=[round(u * (1 + 2 * m) - m, 4), round(vv * (1 + 2 * m) - m, 4), z], rel=v['rel'])
            elif k == 'camt': q['cam'] = dict(v)
            elif k != 'cam': q[k] = v
        PO[str(f)] = q
    json.dump(PO, open(out + '/conte/proj_anim.json', 'w'), ensure_ascii=False)
    json.dump(LOG, open(out + '/warp.json', 'w'))
    mv = [v['moved_px'] for v in LOG.values()]; rs = [v['fit_res_px'] for v in LOG.values()]
    print('LOG warp frames', len(LOG), 'moved px max', max(mv), 'mean', round(float(np.mean(mv)), 2), 'fit residual max', max(rs), flush=True)

if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
