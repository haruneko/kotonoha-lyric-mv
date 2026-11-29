"""m2：補間（docs/research_m2/D_handkey.md §2.1 の実装）。Blender 内で import。
  - キーの種類：key（決め。前後で速度 0）／hold（止め）／pass（通過点。速度を保つ。向きが反転する所だけ 0）
  - 予備動作：キーに anti=量 を付けると、動き出しの直後に逆向きへ少し戻る通過点を自動で挿す（骨の群ごとに効き方を変える）
  - 骨ごとの 2 次系（t3ssel8r の Second Order Dynamics：f＝速さ、z＝減衰（<1 で行き過ぎ）、r＝初期応答）で、遅れ・行き過ぎ・落ち着きを出す
  - 層：feet／root／torso／head／armL／armR ごとに別のキー列を持てる（頭だけ先に動く、足は通過で体は止めない、など）
キー：(時刻, 姿勢 dict{骨: (quat, loc)}, 種類, opts)。opts：anti, lead, a_in（入りの速度の残し 0〜）, a_out"""
import math
from mathutils import Vector, Quaternion

ARMK = ('腕', 'ひじ', '手捩', '手首', '手先', '親指', '人指', '中指', '薬指', '小指')
FINGK = ('親指', '人指', '中指', '薬指', '小指')


def layer_of(n):
    if n.startswith('足ＩＫ') or n.startswith('つま先ＩＫ'): return 'feet'
    if n in ('センター', 'グルーブ', '下半身'): return 'root'
    if n in ('首', '頭', '両目') or n.startswith('眉'): return 'head'
    if n.startswith(ARMK): return 'armL' if n.endswith('.L') else 'armR'
    return 'torso'


def dyn_of(n):
    """(f Hz, 減衰, 初期応答)。None はそのまま（足は滑らせない）"""
    if n.startswith('足ＩＫ') or n.startswith('つま先ＩＫ'): return None
    if n in ('センター', 'グルーブ'): return (2.4, 1.0, 0.3)
    if n == '下半身': return (2.6, 0.9, 0.2)
    if n == '上半身': return (2.8, 0.85, 0.2)
    if n == '上半身2': return (2.5, 0.75, 0.1)
    if n.startswith('肩'): return (2.6, 0.7, 0.0)
    if n == '首': return (3.4, 0.7, 0.3)
    if n == '頭': return (3.0, 0.55, 0.2)
    if n == '両目' or n.startswith('眉'): return (7.0, 0.9, 0.5)
    if n.startswith('腕捩') or n.startswith('腕'): return (2.6, 0.75, 0.2)
    if n.startswith('ひじ'): return (2.4, 0.68, 0.1)
    if n.startswith('手捩') or n.startswith('手首'): return (2.1, 0.55, 0.0)
    if n.startswith('小指'): return (3.6, 0.7, 0.0)
    if n.startswith('薬指'): return (3.3, 0.7, 0.0)
    if n.startswith('中指'): return (3.0, 0.7, 0.0)
    if n.startswith(FINGK): return (2.7, 0.7, 0.0)
    return (3.0, 0.9, 0.2)


def anti_gain(n):
    L = layer_of(n)
    if L == 'head': return 1.0
    if L == 'torso': return 0.8
    if L == 'root': return 0.5
    if L in ('armL', 'armR'): return 0.0 if n.startswith(FINGK) else 0.5
    return 0.0


def _qlog(qa, qb):
    d = qa.inverted() @ qb
    if d.w < 0: d = -d
    return Vector(d.to_exponential_map())


def _extrap(qa, qb, k):
    """qa から qb への回転を k 倍（負なら逆向き）"""
    v = _qlog(qa, qb)
    return qa @ Quaternion(v * k) if v.length > 1e-9 else qa.copy()


def _h(u, a, b):
    u2 = u * u; u3 = u2 * u
    return (u3 - 2 * u2 + u) * a + (-2 * u3 + 3 * u2) + (u3 - u2) * b


class Track:
    def __init__(self, name, keys):
        """keys：[(t, quat, loc, kind, opts)]"""
        g = anti_gain(name); K = []
        for i, (t, q, l, kind, o) in enumerate(keys):
            a = o.get('anti', 0.0) * g
            if i > 0 and a > 0:
                t0, q0, l0 = K[-1][0], K[-1][1], K[-1][2]
                lead = min(o.get('lead', 0.18), 0.4 * (t - t0))
                K.append((t0 + lead, _extrap(q0, q, -a), l0 - (l - l0) * a, 'pass', {}))
            K.append((t, q, l, kind, o))
        for i in range(1, len(K)):            # 符号をそろえる
            if K[i][1].dot(K[i - 1][1]) < 0: K[i] = (K[i][0], -K[i][1], K[i][2], K[i][3], K[i][4])
        self.K = K; n = len(K); self.name = name
        self.sa = [0.0] * n; self.sb = [0.0] * n     # 区間 i（K[i]→K[i+1]）の入りと出の傾き（回転）
        self.lt = [Vector((0, 0, 0)) for _ in range(n)]   # 位置の接線
        for i in range(n):
            kind, o = K[i][3], K[i][4]
            if 0 < i < n - 1 and kind == 'pass':
                d1 = _qlog(K[i - 1][1], K[i][1]); d2 = _qlog(K[i][1], K[i + 1][1]); dt1 = K[i][0] - K[i - 1][0]; dt2 = K[i + 1][0] - K[i][0]
                th1, th2 = d1.length, d2.length
                if th1 > 1e-5 and th2 > 1e-5:
                    c = max(0.0, d1.dot(d2) / (th1 * th2)); w = 0.5 * (th1 / dt1 + th2 / dt2) * c
                    self.sb[i - 1] = min(3.0, w * dt1 / th1); self.sa[i] = min(3.0, w * dt2 / th2)
                self.lt[i] = (K[i + 1][2] - K[i - 1][2]) / (K[i + 1][0] - K[i - 1][0])
            else:
                if i > 0 and o.get('a_in'): self.sb[i - 1] = o['a_in']
                if i < n - 1 and o.get('a_out'): self.sa[i] = o['a_out']

    def at(self, t):
        K = self.K
        if t <= K[0][0]: return K[0][1], K[0][2]
        if t >= K[-1][0]: return K[-1][1], K[-1][2]
        i = max(j for j in range(len(K)) if K[j][0] <= t)
        dt = K[i + 1][0] - K[i][0]; u = (t - K[i][0]) / dt
        q = K[i][1].slerp(K[i + 1][1], _h(u, self.sa[i], self.sb[i]))
        u2, u3 = u * u, u * u * u; p0, p1, m0, m1 = K[i][2], K[i + 1][2], self.lt[i] * dt, self.lt[i + 1] * dt
        l = p0 * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + p1 * (-2 * u3 + 3 * u2) + m1 * (u3 - u2)
        return q, l


class SOD:
    def __init__(self, f, z, r, x0):
        self.k1 = z / (math.pi * f); self.k2 = 1 / (2 * math.pi * f) ** 2; self.k3 = r * z / (2 * math.pi * f)
        self.xp = x0.copy(); self.y = x0.copy(); self.yd = x0 * 0.0

    def step(self, dt, x):
        xd = (x - self.xp) / dt; self.xp = x.copy()
        k2 = max(self.k2, dt * dt / 2 + dt * self.k1 / 2, dt * self.k1)
        self.y = self.y + self.yd * dt
        self.yd = self.yd + (x + xd * self.k3 - self.y - self.yd * self.k1) * (dt / k2)
        return self.y


def make_tracks(layers, names, built, dyn_scale=None):
    """layers：{層名: [(t, spec_id, kind, opts)]}（'body' が既定）。built：{spec_id: pose}"""
    tr = {}
    for n in names:
        keys = layers.get(layer_of(n)) or layers['body']
        tr[n] = Track(n, [(k[0], built[k[1]][n][0], built[k[1]][n][1], k[2], (k[3] if len(k) > 3 else {})) for k in keys])
    return tr


def bake(tracks, t0, t1, fps, sub=4, dyn=True, dyn_over=None):
    """t0 から t1 まで毎コマの {骨: [(quat, loc), ...]}。2 次系は 1 コマを sub に割って進める"""
    out = {}; nf = int(round((t1 - t0) * fps)) + 1; dt = 1.0 / (fps * sub)
    for n, tk in tracks.items():
        p = (dyn_over or {}).get(n, dyn_of(n)) if dyn else None
        res = []
        if p is None:
            for i in range(nf): res.append(tk.at(t0 + i / fps))
        else:
            q, l = tk.at(t0); sq = SOD(p[0], p[1], p[2], Vector(q[:])); sl = SOD(p[0], max(p[1], 0.9), p[2], Vector(l[:])); prev = Vector(q[:])
            for i in range(nf):
                if i > 0:
                    for k in range(1, sub + 1):
                        q, l = tk.at(t0 + (i - 1) / fps + k * dt); v = Vector(q[:])
                        if v.dot(prev) < 0: v = -v
                        prev = v; yq = sq.step(dt, v); yl = sl.step(dt, Vector(l[:]))
                    res.append((Quaternion(yq).normalized(), Vector(yl)))
                else: res.append((q.copy(), l.copy()))
        out[n] = res
    return out


# ---------- 動きの検査（採点表 A13） ----------
def speeds(seq, fps):
    """毎コマの角速度（°/s）"""
    return [math.degrees(seq[i][0].rotation_difference(seq[i + 1][0]).angle) * fps for i in range(len(seq) - 1)]


def analyze(baked, tracks, t0, fps, chain, windows):
    """windows：[(名前, ta, tb)]。chain：根元→末端の骨名。戻り値：窓ごとの {骨: (最高速 °/s, その時刻)}、通過点での停止数、行き過ぎ、止めの動き量"""
    rep = {}
    for wname, ta, tb in windows:
        ia, ib = int(round((ta - t0) * fps)), int(round((tb - t0) * fps)); d = {}
        for n in chain:
            if n not in baked: continue
            sp = speeds(baked[n], fps)[ia:ib]
            if not sp: continue
            m = max(sp); d[n] = (round(m, 1), round(ta + sp.index(m) / fps, 2))
        rep[wname] = d
    stalls = {}; over = {}
    for n in chain:
        if n not in baked: continue
        sp = speeds(baked[n], fps); tk = tracks[n]; cnt = 0; tot = 0
        for i, k in enumerate(tk.K):
            if k[3] != 'pass' or i == 0 or i == len(tk.K) - 1: continue
            d1 = _qlog(tk.K[i - 1][1], k[1]); d2 = _qlog(k[1], tk.K[i + 1][1])
            if d1.length < 1e-4 or d2.length < 1e-4 or d1.dot(d2) <= 0: continue      # 向きが反転する通過点（予備動作）は止まってよい
            j = int(round((k[0] - t0) * fps))
            if not (1 <= j < len(sp) - 1): continue
            a = int(round((tk.K[i - 1][0] - t0) * fps)); b = int(round((tk.K[i + 1][0] - t0) * fps)); seg = sp[max(0, a):b]
            mean = sum(seg) / max(1, len(seg))
            if mean < 2.0: continue
            tot += 1
            if sp[j] < 0.15 * mean: cnt += 1
        stalls[n] = (cnt, tot)
        # 行き過ぎ：止めに入るキー（次のキーが同じ姿勢か、最後のキー）で、キー間の進み具合が 1 を越えた最大
        mx = 0.0
        for i in range(len(tk.K) - 1):
            qa, qb = tk.K[i][1], tk.K[i + 1][1]; v = _qlog(qa, qb); L = v.length
            if L < math.radians(3): continue
            if i + 2 < len(tk.K) and _qlog(qb, tk.K[i + 2][1]).length > math.radians(0.5): continue
            a = int(round((tk.K[i + 1][0] - t0) * fps)); b = min(len(baked[n]) - 1, a + int(0.7 * fps))
            for j in range(max(0, a - 3), b):
                pr = _qlog(qa, baked[n][j][0]).dot(v) / (L * L)
                mx = max(mx, pr - 1.0)
        over[n] = round(mx, 3)
    return rep, stalls, over


def hold_motion(seq, fps, ta, tb, t0):
    """区間の中の動き量（°、コマ間の回転の合計）"""
    ia, ib = int(round((ta - t0) * fps)), int(round((tb - t0) * fps))
    return round(sum(math.degrees(seq[i][0].rotation_difference(seq[i + 1][0]).angle) for i in range(max(0, ia), min(len(seq) - 1, ib))), 2)
