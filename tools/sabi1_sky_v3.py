"""[1S 空 v3 11-26] 入りは B（地と一緒に現れる）。天の川が人物の後ろで切れる・顔の左右で空が違う、を直す。背景の句は「さらさら」から。計画 docs/sabi1_sky_unify_plan_v3.md
作者 11-26：「B でいいけど天の川が途中で切れて見えるのが気になる。というか顔の左右で空が違うくない？」「（背景の句が）落ち始めるのはさらさらからで。」
原因（空だけの画で確かめた）：3S の大円（POLE2）を 1S のカメラ（ほぼ +y、上向き 4°）で写すと、帯は画の左下から右上へ 35° の斜めに、
  ちょうど人物（画の真ん中）の後ろを通る。体と頭に隠れて、帯は頭の片側（右上）の切れ端だけになり、反対側は帯の無い星空になる。
直し：星の台帳・帯（同じ粒・同じ幅）は 3S とらららら、空全体を一つの回転 R で回す（星も帯も一緒に。1S の中では世界に固定のまま）。
  帯の頂を方位 65.5°・高さ 20°（S1K_APEX_AZ／EL）に置く：1S のカメラの向き（方位 −12° あたり）で帯は高さ約 4.5°、右上がり約 18° の斜めになり、
  頭の後ろを横切って頭の両側に見える（上向き 4° の寄りでは顔〜首の高さ、下向き 4° のカット 7 では帽子の高さ）。横顔のカット 2・4 では画に入らない。
usage: v1 と同じ環境で S1K_OUT=<dir> uv run --with pillow --with numpy --with scipy python3 tools/sabi1_sky_v3.py f,f,..|a:b"""
import math, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
os.environ['S1K_ENTRY'] = 'B'
os.environ.setdefault('S1K_GLIFT', '1.15')
import numpy as np
import sabi1_sky_v2 as K2
K = K2.K; S = K.S; PS = K.PS; V22 = K.V22

# ---- 背景の句：「さらさら」（113.82）から
K2.T_PH, K2.D_PH = 113.82, 0.8

# ---- 空全体を回す
AZ = math.radians(float(os.environ.get('S1K_APEX_AZ', '65.5')))
EL = math.radians(float(os.environ.get('S1K_APEX_EL', '20')))
P_NEW = np.array((-math.sin(AZ) * math.sin(EL), -math.cos(AZ) * math.sin(EL), math.cos(EL)))      # 帯の頂 (AZ, EL) に対する極
def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b); s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3)
    vx = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
    return np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)
R = rot_between(np.asarray(K.POLE2, float), P_NEW)
if os.environ.get('S1K_ROT', '1') == '1':
    PS.STARV = (PS.STARV.astype(float) @ R.T).astype(np.float32)
    PS.FINEV = (PS.FINEV.astype(float) @ R.T).astype(np.float32)
    K.BANDV2 = (K.BANDV2.astype(float) @ R.T).astype(np.float32)
    K.POLE2 = R @ np.asarray(K.POLE2, float)

if __name__ == '__main__':
    outf = os.environ['S1K_OUT']; os.makedirs(outf, exist_ok=True)
    a = sys.argv[1]
    fs = list(range(*[int(v) for v in a.split(':')])) if ':' in a else [int(v) for v in a.split(',')]
    fs = [f for f in fs if not os.path.exists(f'{outf}/f_{f:04d}.png')]
    from multiprocessing import Pool
    with Pool(int(os.environ.get('NPROC', '8')), initializer=V22.init, initargs=(outf,)) as pool:
        for x in pool.imap_unordered(V22.render_one, fs): print('done', x, flush=True)
