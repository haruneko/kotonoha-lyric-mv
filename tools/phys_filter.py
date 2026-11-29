"""11-21 物理の仕上げフィルタ（作者「物理で厳しい時の緩和策ってないんかな」→ 案 2）。Blender の中で使う。シーンに依らない。
物理で動いた骨の「親に対する変換」をコマごとに受け取り、骨ごとに順に：
  (a) 跳びを消す … 前後 1 コマと比べて、そのコマだけ大きく外れていたら前後の中間（3 コマの中央値に当たる）に置き換える
  (b) 均す       … 四元数の向き（符号）をそろえてから、σ≈1 コマのガウスで重み平均
  (c) 1 コマの上限 … 1 コマに回ってよい角度（既定：髪 8°、リボン・スカート・その他 10°。骨の名前ごとに変えられる）
最後に strength（0〜1）で元と混ぜる。物理の結果の後処理なので、姿勢を手で打つものではない。

使い方（入口。推奨は鎖の座標で扱う下の形。骨ごとの親に対する回転を別々に均すと、鎖の中で打ち消し合う揺れが崩れて先が暴れる）：
    import phys_filter as PF
    PHB = [物理で動く pose bone の一覧]（mmd_tools なら constraints に 'mmd_tools_rigid_track' がある骨。親から子の順に）
    物理を 1 コマずつ進めながら：cap[f] = PF.capture_rel(arm, PHB)      # 鎖の外の最初の祖先（頭・上半身2 など）に対する 4x4
    opt = PF.opts(cfg.get('phys_filter'))
    if opt:
        cap, rep = PF.apply(cap, opt)
        cap = {f: PF.rel_to_basis(arm, d, PHB) for f, d in cap.items()}     # 親に対する変換（matrix_basis）へ戻す
    → 物理の骨の rigid_track を止め（mute）、剛体の世界を止めて、cap の回転・位置をキーに打つ（scenes/m2_stg.py の phys_smooth を参照）
古い形（骨ごと）：
    cap = {frame: {bone_name: Matrix(4x4, 親に対する＝LOCAL 空間)}, …}     # 例：arm.convert_space(pose_bone=pb, matrix=pb.matrix, from_space='POSE', to_space='LOCAL')
    opt = PF.opts(cfg.get('phys_filter'))      # None / False → 切（opt は None を返す）。True → 既定。dict で上書き
    if opt: cap, rep = PF.apply(cap, opt)      # cap は同じ形で返る。rep は骨ごとの直した数（跳び・上限）
    → 返った cap をキーに打つ（rotation_quaternion と location）
opt の鍵：spike（True）、spike_k（2.0：前後との角度が、前と後の間の角度の何倍より大きければ跳び）、spike_min（1.5°）、
          sigma（1.0 コマ。0 で均さない）、max_deg（{'hair': 8, 'rib': 10, 'default': 10}：名前に含む語 → 度）、per_bone（{骨の名前: 度}）、strength（1.0）"""
import math

DEFAULT = dict(spike=True, spike_k=2.0, spike_min=1.5, sigma=1.0, max_deg={'hair': 8.0, 'rib': 10.0, 'default': 10.0}, per_bone={}, strength=1.0)


def opts(v):
    if not v: return None
    o = dict(DEFAULT); o['max_deg'] = dict(DEFAULT['max_deg']); o['per_bone'] = {}
    if isinstance(v, dict):
        for k, x in v.items():
            if k in ('max_deg', 'per_bone'): o[k].update(x)
            else: o[k] = x
    return o


def _ang(a, b):
    d = abs(a.dot(b)); return math.degrees(2 * math.acos(min(1.0, d)))


def _limit_deg(name, o):
    if name in o['per_bone']: return o['per_bone'][name]
    for k, v in o['max_deg'].items():
        if k != 'default' and k.lower() in name.lower(): return v
    return o['max_deg'].get('default', 10.0)


def filter_quats(Q, L, name, o):
    """Q：四元数の列、L：位置の列（Vector）。直した列と (跳び数, 上限で抑えた数) を返す"""
    from mathutils import Quaternion, Vector
    n = len(Q); Q = [q.copy() for q in Q]
    for i in range(1, n):                       # 符号をそろえる
        if Q[i].dot(Q[i - 1]) < 0: Q[i] = -Q[i]
    Q0 = [q.copy() for q in Q]; L0 = [l.copy() for l in L]
    ns = 0
    if o['spike'] and n >= 3:                   # (a) 1 コマだけ外れた所（前後のコマは外れていない）を前後の中間に。続けて揺れる所は (b) に任せる
        fl = [False] * n
        for i in range(1, n - 1):
            dp, dn, dpn = _ang(Q[i], Q[i - 1]), _ang(Q[i], Q[i + 1]), _ang(Q[i - 1], Q[i + 1])
            fl[i] = min(dp, dn) > max(o['spike_min'], o['spike_k'] * dpn * 0.5)
        R = [q.copy() for q in Q]
        for i in range(1, n - 1):
            if fl[i] and not fl[i - 1] and not fl[i + 1]: R[i] = Q[i - 1].slerp(Q[i + 1], 0.5); ns += 1
        Q = R
    s = o['sigma']
    if s and s > 0 and n >= 3:                  # (b)
        r = max(1, int(math.ceil(2.5 * s))); W = [math.exp(-0.5 * (k / s) ** 2) for k in range(-r, r + 1)]
        R, RL = [], []
        for i in range(n):
            acc = Quaternion((0, 0, 0, 0)); al = Vector((0, 0, 0)); ws = 0.0
            for k in range(-r, r + 1):
                j = i + k
                if 0 <= j < n:
                    q = Q[j] if Q[j].dot(Q[i]) >= 0 else -Q[j]
                    w = W[k + r]; acc = Quaternion((acc.w + w * q.w, acc.x + w * q.x, acc.y + w * q.y, acc.z + w * q.z)); al = al + L[j] * w; ws += w
            acc.normalize(); R.append(acc); RL.append(al / ws)
        Q, L = R, RL
    lim = _limit_deg(name, o); nl = 0           # (c)
    if lim and lim > 0:
        R = [Q[0]]
        for i in range(1, n):
            a = _ang(R[-1], Q[i])
            if a > lim: R.append(R[-1].slerp(Q[i], lim / a)); nl += 1
            else: R.append(Q[i])
        Q = R
    st = o.get('strength', 1.0)
    if st < 1.0:
        Q = [a.slerp(b, st) for a, b in zip(Q0, Q)]; L = [a.lerp(b, st) for a, b in zip(L0, L)]
    return Q, L, ns, nl


def apply(cap, o):
    """cap={frame:{bone:Matrix}} → 同じ形（骨ごとに (a)(b)(c)）と、{骨: (跳び, 上限)} を返す"""
    from mathutils import Matrix
    frames = sorted(cap); names = sorted(cap[frames[0]]) if frames else []
    out = {f: {} for f in frames}; rep = {}
    for nm in names:
        dec = [cap[f][nm].decompose() for f in frames]
        Q, L, ns, nl = filter_quats([d[1] for d in dec], [d[0] for d in dec], nm, o)
        for f, q, l, d in zip(frames, Q, L, dec):
            out[f][nm] = Matrix.LocRotScale(l, q, d[2])
        if ns or nl: rep[nm] = (ns, nl)
    return out, rep


# ---- 鎖ごとの座標で扱う入口（11-21 推奨）。骨ごとに「親に対する回転」を別々に均すと、鎖の中で打ち消し合っていた揺れが崩れて先が逆に暴れる
#      （talk3 の胸のリボンの先で確かめた）ので、物理の骨の向きを「鎖の外の最初の祖先（頭・上半身2 など）」に対する変換で取り、均してから親に対する変換へ戻す。
def anchor_of(pb_, phys_names):
    a = pb_.parent
    while a is not None and a.name in phys_names: a = a.parent
    return a

def capture_rel(arm, bones):
    """毎コマ呼ぶ（物理を評価した後）。{骨: 鎖の外の祖先に対する 4x4}"""
    names = {b.name for b in bones}; out = {}
    for b in bones:
        a = anchor_of(b, names); A = a.matrix if a is not None else None
        out[b.name] = (A.inverted() @ b.matrix) if A is not None else b.matrix.copy()
    return out

def rel_to_basis(arm, rel, bones):
    """1 コマ分の {骨: 祖先に対する 4x4} → {骨: 親に対する（matrix_basis）4x4}。basis = Rb⁻¹ Rp Mpar⁻¹ Mb（祖先の姿勢は消える）"""
    from mathutils import Matrix
    names = {b.name for b in bones}; out = {}
    for b in bones:
        Rb = b.bone.matrix_local; p = b.parent
        if p is None: out[b.name] = Rb.inverted() @ rel[b.name]; continue
        Rp = p.bone.matrix_local; Mp = rel[p.name] if p.name in names else Matrix.Identity(4)
        out[b.name] = Rb.inverted() @ Rp @ Mp.inverted() @ rel[b.name]
    return out
