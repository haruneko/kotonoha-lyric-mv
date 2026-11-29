"""[11-27 bmcs] Bメロの「カメラの見えも 2 コマ」の 2D：scenes/m2_stg_bmcs.py（cfg cs_split）が描いた
  w（今と同じ全部・本当のカメラ）、b（人物を映さない背景）、t（人物だけ・本当のカメラ・ほかは holdout）、s（人物だけ・打ったカメラ・overscan）
から、人物だけを「打ったカメラの絵を本当のカメラの位置へずらした物」に差し替える：
  out = W + S' − T + (aT − aS')·B       （S' は s を uvs→uvt の相似変換でずらした物。すべて premultiplied）
  人物以外（背景・手前の字・光）は W のまま。人物の縁で T と S' の形がずれた細い所だけ B（背景）で埋める。
  相似変換（平行移動・拡大・回転）は体の点（頭・首・目・あご・胸・腰・肩・ひじ・手首・指先）の uvs→uvt を重み付きの最小二乗で。
  画の中の点を重く（手首・指先は 3 倍：触れる指先と字「彩」の当たりをずらさない）、画の外の点はごく軽く。
  s が無いコマ（カメラが打った値と同じ／1 コマで 20 px（1080）を超えてずれる）は W のまま。
出力：<out>/f_####.png（Blender のフレーム番号のまま＝tools/r1080/bm_compose.py の世界の連番と同じ）、<out>/warp.json
usage: uv run --with opencv-python-headless --with numpy python3 tools/r1080/bm_camstep_warp.py <fr dir> <out dir（新しい）> <出力の W> <出力の H> [w-only]
  w-only：W をそのまま（同じ大きさに直して）書く＝比べるための「今のまま」の版"""
import json, os, sys
import numpy as np, cv2
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
FIT = os.environ.get('BMCS_FIT', 'ecc')      # ecc（既定）／pts（点だけ。960b の版）
HANDS = {'wristL', 'wristR', 'tipL', 'tipR', 'idxL', 'idxR'}

def rd(p, alpha):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    assert im is not None, p
    im = im.astype(np.float32) / 255
    if alpha:
        assert im.shape[2] == 4, p
        a = im[..., 3:]; return np.dstack([im[..., :3] * a, a])          # premultiplied
    return im[..., :3]

def sim_fit(a, b, w):
    """b ≈ s R a + t（重み付きの Umeyama）"""
    w = w / w.sum(); ma = (w[:, None] * a).sum(0); mb = (w[:, None] * b).sum(0); A, Bm = a - ma, b - mb
    U, S, Vt = np.linalg.svd((w[:, None] * Bm).T @ A); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (w * (A ** 2).sum(1)).sum()
    return s, R, mb - s * R @ ma

def main(src, out, OW, OH, wonly=False):
    assert not os.path.exists(out), out
    os.makedirs(out)
    L = [json.loads(l) for l in open(f'{src}/cs_proj.jsonl', encoding='utf-8')]
    hd, recs = L[0], L[1:]
    W0, H0, WO, HO = hd['w'], hd['h'], hd['wo'], hd['ho']; K = 1080 / H0
    LOG = {}
    for r in recs:
        fr = r['fr']; Wm = rd(f'{src}/w_{fr:04d}.png', False)
        if wonly or not r.get('split'):
            o = Wm; LOG[fr] = dict(split=False, moved1080=r['moved1080'], same=r['same'])
        else:
            B = rd(f'{src}/b_{fr:04d}.png', False); T = rd(f'{src}/t_{fr:04d}.png', True); S = rd(f'{src}/s_{fr:04d}.png', True)
            ks, a, b, w = [], [], [], []
            for k, (us, vs, zs, ut, vt, zt) in r['p'].items():
                if zs <= 0 or zt <= 0: continue
                inside = -0.02 <= ut <= 1.02 and -0.02 <= vt <= 1.02
                ks.append(k); a.append((us * WO, vs * HO)); b.append((ut * W0, vt * H0))
                w.append((3.0 if k in HANDS else 1.0) if inside else 0.05)
            a, b, w = np.array(a), np.array(b), np.array(w)
            s, R, t = sim_fit(a, b, w)
            M = np.hstack([s * R, t[:, None]]); ecc = None
            if FIT == 'ecc':      # 11-27：点の当てはめを初めの値に、人物の画素（T と S の不透明度＋明るさ）で合わせ直す。肩越しの手前の肩のような視差を点だけでは追えない（960b の d4 で 1 コマおきに 5 px 揺れた）
                q = 0.5; Mi = cv2.invertAffineTransform(M)
                def feat(P_): g = cv2.resize(P_[..., 3] * 0.6 + P_[..., :3].mean(2) * 0.4, (int(W0 * q), int(H0 * q)), interpolation=cv2.INTER_AREA); return cv2.GaussianBlur(g, (0, 0), 1.0).astype(np.float32)
                S0 = cv2.warpAffine(S, M, (W0, H0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                tq = feat(T); sq = feat(S0)
                msk = cv2.dilate(((tq > 0.02) | (sq > 0.02)).astype(np.uint8), np.ones((9, 9), np.uint8))
                try:
                    cc, We = cv2.findTransformECC(tq, sq, np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-6), msk, 5)
                    We = We.astype(np.float64); We[:, 2] /= q       # T の座標 → S0 の座標
                    A = np.vstack([Mi, [0, 0, 1]]) @ np.vstack([We, [0, 0, 1]])      # T の座標 → S の座標
                    Mn = cv2.invertAffineTransform(A[:2])
                    if np.abs(We[:, :2] - np.eye(2)).max() < 0.02 and np.abs(We[:, 2]).max() < 40 / K: M = Mn; ecc = round(float(cc), 5)
                    else: ecc = 'far'
                except cv2.error: ecc = 'fail'
            Sw = cv2.warpAffine(S, M, (W0, H0), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            Sw[..., 3] = np.clip(Sw[..., 3], 0, 1); Sw[..., :3] = np.clip(Sw[..., :3], 0, Sw[..., 3:])
            o = Wm + Sw[..., :3] - T[..., :3] + (T[..., 3:] - Sw[..., 3:]) * B
            res = np.abs((s * (R @ a.T)).T + t - b).max(1) * K
            inn = w >= 1.0
            hand_res = {k: round(float(res[i]), 3) for i, k in enumerate(ks) if k in HANDS and inn[i]}
            dif = np.abs(Sw - T).max(2)
            LOG[fr] = dict(split=True, moved1080=r['moved1080'], s=round(float(s), 5), rot=round(float(np.degrees(np.arctan2(R[1, 0], R[0, 0]))), 4),
                           dx=round(float(t[0] + (s * R @ np.array([WO / 2, HO / 2]))[0] - W0 / 2) * K, 2), dy=round(float(t[1] + (s * R @ np.array([WO / 2, HO / 2]))[1] - H0 / 2) * K, 2),
                           res1080_in=round(float(res[inn].max()) if inn.any() else -1, 3), hands1080=hand_res,
                           npts_in=int(inn.sum()), diff_px=int((dif > 0.1).sum()), ecc=ecc, M=[round(float(x), 5) for x in M.ravel()])
        o = np.clip(o, 0, 1)
        if (OW, OH) != (W0, H0): o = cv2.resize(o, (OW, OH), interpolation=cv2.INTER_LANCZOS4 if OW > W0 else cv2.INTER_AREA); o = np.clip(o, 0, 1)
        cv2.imwrite(f'{out}/f_{fr:04d}.png', np.round(o * 255).astype(np.uint8))
    json.dump(LOG, open(f'{out}/warp.json', 'w'), indent=0)
    sp = [v for v in LOG.values() if v['split']]
    print('LOG frames', len(LOG), 'split', len(sp), 'fallback(moved>fb)', sum(1 for v in LOG.values() if not v['split'] and not v['same']),
          'moved1080 max', max((v['moved1080'] for v in LOG.values()), default=0),
          'res1080_in max', max((v['res1080_in'] for v in sp), default=0),
          'hand res max', max((x for v in sp for x in v['hands1080'].values()), default=0), flush=True)

if __name__ == '__main__': main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), len(sys.argv) > 5 and sys.argv[5] == 'w-only')
