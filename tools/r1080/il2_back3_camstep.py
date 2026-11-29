"""[r1080 11-26] 間奏2 の見上げるりりせの後ろ頭（tools/il2_back3.py、姿勢は止まったまま・物理なし、カメラだけ毎コマ回り込む）を「カメラも 2 コマ打ち」の見えにする。
作者 11-26：りりせの出る所は全部、カメラによる見えの変化も 2 コマ（描くカメラを 2 コマで打ち、2D で本当のカメラの位置へずらす）。
姿勢が止まっているので、打ったカメラで描いた絵＝打った頭のコマ a（1 コマ目から 2 コマずつ：a＝f−((f−1) mod 2)）の毎コマの絵そのもの。
  コマ f には a の絵（overscan つきで描いた物）を、a のカメラ→f のカメラの画の上の動き（頭のまわりの 3D の点を両方のカメラで写した相似変換）でずらして使い、overscan の外を切る。
  1 コマで WARP_FB_PX（20 px、1920 換算）を超えて動く所は毎コマのカメラの絵のまま（tools/r1080/s1_camstep_warp.py と同じ）。
  cams.json（本当の毎コマのカメラ）はそのまま写す（2D の天球は本当のカメラで写るので、空は毎コマ・人物の見えだけ 2 コマ）。
usage: uv run --with opencv-python-headless --with numpy python3 tools/r1080/il2_back3_camstep.py <overscan つきの連番 dir> <overscan m> <出力 dir（新しい）> <W> <H>"""
import json, math, os, shutil, sys
import numpy as np, cv2
SRC, M_, OUT, W, H = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
assert not os.path.exists(OUT), OUT; os.makedirs(OUT)
js = json.load(open(f'{SRC}/cams.json')); F0 = js['F0']; CAMS = {int(k): v for k, v in js['cams'].items()}; HC = np.array(js['head'])
FP = W / (2 * math.tan(math.radians(35)))      # lens 18/tan35、センサー 36 の横合わせ（overscan の絵も同じ画素の大きさ）
g = np.linspace(-1, 1, 5); PTS = np.array([HC + np.array((x * 0.22, y * 0.22, z * 0.25 - 0.12)) for x in g for y in g for z in g])
def proj(F):
    c = CAMS[F]; Mr = np.array(c['R']); r2, u2, nf = Mr[:, 0], Mr[:, 1], Mr[:, 2]; d = PTS - np.array(c['pos'])
    z = d @ (-nf); x = d @ r2; y = d @ u2
    return np.stack([W * (1 + 2 * M_) / 2 + FP * x / z, H * (1 + 2 * M_) / 2 - FP * y / z], 1), z
def sim_fit(a, b):
    ma, mb = a.mean(0), b.mean(0); A, Bm = a - ma, b - mb
    U, S, Vt = np.linalg.svd(Bm.T @ A / len(a)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (A ** 2).sum(1).mean()
    return s, R, mb - s * R @ ma
fs = sorted(int(x[2:6]) for x in os.listdir(SRC) if x.startswith('f_') and x.endswith('.png'))
FBPX = float(os.environ.get('WARP_FB_PX', '20'))
LOG = {}
for f in fs:
    a = f - ((f - 1) % 2)
    im = cv2.imread(f'{SRC}/f_{a:04d}.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    P = np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]]); Ho, Wo = P.shape[:2]
    pa, za = proj(F0 + a - 1); pt, zt = proj(F0 + f - 1); ok = (za > 0.05) & (zt > 0.05)
    s, R, t = sim_fit(pa[ok], pt[ok]); moved = float(np.abs(pt[ok] - pa[ok]).max()); res = float(np.abs((s * (R @ pa[ok].T)).T + t - pt[ok]).max())
    fb = moved > FBPX * W / 1920.0      # 速いカメラ（234.8〜236.5 の下がって頭が下から入る所）は 2D のずらしで形が合わない → 毎コマのカメラの絵（1S と同じ考え）
    if fb:
        im = cv2.imread(f'{SRC}/f_{f:04d}.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        P = np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]]); a = f
    if a != f and moved > 0.02:
        P = cv2.warpAffine(P, np.hstack([s * R, t[:, None]]), (Wo, Ho), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        P[..., 3] = np.clip(P[..., 3], 0, 1); P[..., :3] = np.clip(P[..., :3], 0, P[..., 3:])
    x0, y0 = int(round(M_ * W)), int(round(M_ * H)); P = P[y0:y0 + H, x0:x0 + W]
    al = P[..., 3:]; col = np.where(al > 1e-6, P[..., :3] / np.maximum(al, 1e-6), 0)
    cv2.imwrite(f'{OUT}/f_{f:04d}.png', np.round(np.clip(np.dstack([col, al]), 0, 1) * 255).astype(np.uint8))
    LOG[f] = dict(anchor=a, moved_px=round(moved, 2), fit_res_px=round(res, 3), fallback=fb)
shutil.copy2(f'{SRC}/cams.json', f'{OUT}/cams.json'); json.dump(LOG, open(f'{OUT}/warp.json', 'w'))
mv = [v['moved_px'] for v in LOG.values()]; rs = [v['fit_res_px'] for v in LOG.values()]
print('LOG il2 back3 camstep frames', len(LOG), 'fallback', sum(v['fallback'] for v in LOG.values()), 'moved max', max(mv), 'fit residual max', max(rs), flush=True)
