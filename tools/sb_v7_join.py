"""98.8 のつなぎ（docs/conte_v6_fix.md §0）：Bメロ担当の out/conte/v6/join_988.json（m2_stg の世界、身長およそ 21）を、
サビ（sabi_conte、身長およそ 1.5、肩の中点 CM）の入りのカメラのキーに直す。手の中点どうしを合わせ、大きさは頭→手首の比で k 倍。
  python3 tools/sb_v7_join.py  → 標準出力に KP_V7_C1 の JSON（tools/sabi_keypose.py の KP_V7=1 と一緒に使う）
絞りは場面が k 倍に縮むので F/k（同じぼけ）。shift_x はそのまま。"""
import json, math, os
ROOT = os.environ['LM_ROOT']
J = json.load(open(f'{ROOT}/out/conte/v6/join_988.json'))
CM = (0.0, -0.01, 1.32)                       # sabi_conte の肩の中点（世界、proj.json の投影から当てた値）
# サビ側の握り（KP_V7 の L_CL・R_CL）を 98.81 で解いた手首と頭（CM からの位置、proj.json）
OURS = dict(wristL=(0.041, -0.1716, -0.1202), wristR=(-0.0028, -0.2289, -0.1092), head=(0.0019, -0.0064, 0.101))
def sub(a, b): return [x - y for x, y in zip(a, b)]
def add(a, b): return [x + y for x, y in zip(a, b)]
def mul(a, k): return [x * k for x in a]
bh = J['pose']['head_world']; bl = J['pose']['hands']['L']['wrist_world']; br = J['pose']['hands']['R']['wrist_world']
d_b = (math.dist(bh, bl) + math.dist(bh, br)) / 2; d_s = (math.dist(OURS['head'], OURS['wristL']) + math.dist(OURS['head'], OURS['wristR'])) / 2
k = d_s / d_b
mid_b = mul(add(bl, br), 0.5); mid_s = add(mul(add(OURS['wristL'], OURS['wristR']), 0.5), CM)
cam = add(mid_s, mul(sub(J['camera']['location'], mid_b), k)); tgt = add(mid_s, mul(sub(J['camera']['target'], mid_b), k))
v = sub(cam, tgt); d = math.sqrt(sum(x * x for x in v)); el = math.degrees(math.asin(v[2] / d)); az = math.degrees(math.atan2(-v[0], -v[1]))
fs0 = J['camera']['fstop'] / k; fs1 = 1.4 / k
fd0 = J['pillar']['depth'] * k; fd1 = J['pillar']['hands_depth'] * k
base = dict(az=round(az, 2), el=round(el, 2), dist=round(d, 4), tgt=[round(x, 4) for x in tgt], lens=J['camera']['lens_mm'], shift_x=J['camera']['shift_x'])
keys = [(98.8, dict(base, fstop=round(fs0, 2), fdist=round(fd0, 3)), 'io'),
        (98.88, dict(base, fstop=round(fs1, 2), fdist=round(fd1, 3)), 'out'),                 # 98.8〜98.88 ピントを柱から手へ戻す
        (99.36, dict(base, fstop=round(fs1, 2), fdist=round(fd1, 3)), 'lin'),                 # ほどけは同じ画角・同じ暗さで（99.36 まで手元）
        (99.64, dict(az=-12.5, el=-4.0, dist=0.93, tgt=[-0.03, -0.088, 1.462], lens=50.0, shift_x=0.0, fstop=64.0, fdist=0.93), (0.55, 0.0, 0.35, 1.0)),   # 柱の尻を追って顔へ。99.64 にほぼ寄り先の大きさ（跳ばない）。目は閉じたまま
        (99.70, dict(az=-11.5, el=-4.1, dist=0.915, tgt=[-0.03, -0.085, 1.474], lens=50.0, shift_x=0.0, fstop=64.0, fdist=0.915), 'lin'),                    # 99.70 目が開く（目の初出）
        (99.78, dict(az=-9.8, el=-4.3, dist=0.905, tgt=[-0.03, -0.08, 1.484], lens=50.0, shift_x=0.0, fstop=64.0, fdist=0.905), 'out'),
        (100.0, 'base', 'soft')]
if __name__ == '__main__':
    import sys
    print(json.dumps(keys), file=sys.stdout)
    print('k=%.4f az=%.1f el=%.1f dist=%.3f F %.1f→%.1f fdist %.2f→%.2f' % (k, az, el, d, fs0, fs1, fd0, fd1), file=sys.stderr)
