"""BVH → りりせ（MMD モデル）への自前リターゲット（第2段階の実証、docs/research_m2/E_bridge.md §2・§3 の方式）。Blender 内で import して使う。

考え方
  りりせの骨 b の「レストからのずれ」D_b（アーマチュア空間の回転。骨のワールド回転 = D_b · レスト回転）を、元の関節のワールド回転から作る：
      D_b(t) = R_src(t) · R_ref^-1 · M_b
  R_ref は元の骨格の「基準姿勢」での関節のワールド回転、M_b は「りりせのレスト → 元の基準姿勢」の骨ごとの合わせ。
  M_b は関節の位置から決める：腕・肩は りりせのレストの骨の向きを元の基準姿勢の骨の向きへ回す最小回転（A スタンスと T スタンスの差がここで消える）、
  手は 中指の向き＋人指→小指 の 2 本で枠を作って合わせる、胴・首・頭・脚・足は「どちらも直立」とみなして向き（ヨー）だけ。
  基準姿勢：Kimodo(SOMA) は T ポーズ（tools/m2_soma_ref.py が NPZ から求めた回転）。BVH の角度 0 が人の形でない骨格（バンナム）は、
  立ち姿のコマ ref_frame を基準姿勢とみなす（そのコマで胴が直立・手首がまっすぐ、という仮定が入る）。
MMD 固有の処理
  ・ねじり：腕 のねじり成分は 腕捩 へ、前腕＋手のねじりは 手捩 へ（ひじ・手首には曲げだけ残す）
  ・足：足ＩＫ に足首の位置（脚の長さの比で縮める）と足の向き。足・ひざ には元の回転を「IK の初期値」として入れる（ひざの向きが決まる）
  ・センター：左右の脚の付け根の中点が、元の中点（同じ比で縮めたもの）に来るように移動を入れる。グルーブ・全ての親 は動かさない
  ・肩P は 0、指は触らない（別の層：VPD）
  ・30fps → 24fps は四元数の slerp で再標本化
接触：contact() が 2 本骨の IK を解析的に解く（ひじの向きは移し替えた結果から借りる）。Blender の IK コンストレイントは 腕捩 があると届かないので使わない。
"""
import bpy, json, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
import m2_bvh

SIDES = (('.L', 'Left'), ('.R', 'Right'))
ARM_CHAIN = ('肩', '腕', 'ひじ', '手首')


def soma_map():
    rot = {'下半身': 'Hips', '上半身': 'Spine1', '上半身2': 'Chest', '首': 'Neck1', '頭': 'Head'}
    dirs, frames = {}, {}
    for s, S in SIDES:
        rot.update({'肩' + s: S + 'Shoulder', '腕' + s: S + 'Arm', 'ひじ' + s: S + 'ForeArm', '手首' + s: S + 'Hand',
                    '足' + s: S + 'Leg', 'ひざ' + s: S + 'Shin', '足ＩＫ' + s: S + 'Foot'})
        dirs.update({'肩' + s: (S + 'Shoulder', S + 'Arm'), '腕' + s: (S + 'Arm', S + 'ForeArm'), 'ひじ' + s: (S + 'ForeArm', S + 'Hand')})
        frames['手首' + s] = ((S + 'Hand', S + 'HandMiddle2'), (S + 'HandIndex2', S + 'HandPinky2'))
    return dict(rot=rot, dirs=dirs, frames=frames, hips='Hips', leg=('LeftLeg', 'RightLeg'), knee=('LeftShin', 'RightShin'), ankle=('LeftFoot', 'RightFoot'))


def bandai_map():
    rot = {'下半身': 'Hips', '上半身': 'Spine', '上半身2': 'Chest', '首': 'Neck', '頭': 'Head'}
    dirs = {}
    for s, S in (('.L', '_L'), ('.R', '_R')):
        rot.update({'肩' + s: 'Shoulder' + S, '腕' + s: 'UpperArm' + S, 'ひじ' + s: 'LowerArm' + S, '手首' + s: 'Hand' + S,
                    '足' + s: 'UpperLeg' + S, 'ひざ' + s: 'LowerLeg' + S, '足ＩＫ' + s: 'Foot' + S})
        dirs.update({'肩' + s: ('Shoulder' + S, 'UpperArm' + S), '腕' + s: ('UpperArm' + S, 'LowerArm' + S), 'ひじ' + s: ('LowerArm' + S, 'Hand' + S),
                     '手首' + s: ('LowerArm' + S, 'Hand' + S)})      # 手先の関節が無いので、基準のコマでは手首はまっすぐとみなす
    return dict(rot=rot, dirs=dirs, frames={}, hips='Hips', leg=('UpperLeg_L', 'UpperLeg_R'), knee=('LowerLeg_L', 'LowerLeg_R'), ankle=('Foot_L', 'Foot_R'))


MAPS = {'soma': soma_map, 'bandai': bandai_map}


def _m3(a): return Matrix(np.asarray(a).tolist())
def _v(a): return Vector(np.asarray(a).tolist())


def swing(a, b):
    """a を b に重ねる最小回転（3x3）"""
    return Vector(a).normalized().rotation_difference(Vector(b).normalized()).to_matrix()


def frame_of(d, across):
    x = Vector(d).normalized(); y = Vector(across); y = (y - x * y.dot(x)).normalized(); z = x.cross(y)
    return Matrix((x, y, z)).transposed()


def swing_twist(q, axis):
    """q = swing · twist（twist は axis まわり、先に掛かる）"""
    a = Vector(axis).normalized(); v = Vector((q.x, q.y, q.z)); p = a * v.dot(a)
    tw = Quaternion((q.w, p.x, p.y, p.z))
    if tw.magnitude < 1e-9: tw = Quaternion()
    tw.normalize()
    return q @ tw.inverted(), tw


def twist_angle(tw, axis):
    a = Vector(axis).normalized(); ang = 2 * math.atan2(Vector((tw.x, tw.y, tw.z)).dot(a), tw.w)
    return math.degrees((ang + math.pi) % (2 * math.pi) - math.pi)


class Retarget:
    def __init__(self, arm, bvh_path, kind='soma', ref_json=None, ref_frame=0, yaw_deg=0.0, origin=True, hand_as_forearm=False):
        self.arm = arm; self.kind = kind; self.map = MAPS[kind]()
        b = self.bvh = m2_bvh.load(bvh_path); self.fps = 1.0 / b.dt
        pos, rot = b.fk()
        if yaw_deg == 'auto':      # 最初のコマで正面（-Y）を向くように
            ac = pos[0, b.idx(self.map['leg'][0])] - pos[0, b.idx(self.map['leg'][1])]; yaw_deg = -math.degrees(math.atan2(ac[1], ac[0]))
        if yaw_deg or origin:      # 全体を回す・最初のコマの腰を原点の上へ
            Y = np.array(Matrix.Rotation(math.radians(yaw_deg), 3, 'Z'))
            o = pos[0, b.idx(self.map['hips'])].copy(); o[2] = 0
            if not origin: o[:] = 0
            pos = (pos - o) @ Y.T; rot = Y @ rot
        self.pos, self.rot = pos, rot; self.T = pos.shape[0]
        self.J = {n: i for i, n in enumerate(b.names)}
        B = arm.data.bones
        self.Rrest = {x.name: x.matrix_local.to_3x3() for x in B}
        self.head = {x.name: x.head_local.copy() for x in B}
        self.parent = {x.name: (x.parent.name if x.parent else None) for x in B}
        # ---- 基準姿勢 ----
        if ref_json:     # T ポーズ：関節のワールド回転が与えられている。位置は OFFSET から FK
            C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); rj = json.load(open(ref_json))['rot']
            Rref = np.stack([C @ np.array(rj[n]) for n in b.names]); pref = np.zeros((len(b.names), 3))
            for j in range(len(b.names)):
                p = b.parent[j]
                if p >= 0: pref[j] = pref[p] + Rref[p] @ (np.array(b.offset[j]) * 0.01)
            self.Yref = Matrix.Identity(3)
        else:            # 立ち姿のコマを基準姿勢とみなす
            Rref = rot[ref_frame]; pref = pos[ref_frame]
            ac = _v(pref[self.J[self.map['leg'][0]]] - pref[self.J[self.map['leg'][1]]]); ac.z = 0     # 左−右
            self.Yref = Matrix.Rotation(math.atan2(ac.y, ac.x), 3, 'Z')                               # りりせは左が +X
        self.Rref, self.pref = Rref, pref
        # ---- 骨ごとの合わせ M_b ----
        self.M = {}
        for tb, sj in self.map['rot'].items():
            M = self.Yref.copy()
            if tb in self.map['frames']:
                (a0, a1), (c0, c1) = self.map['frames'][tb]; s = tb[-2:]
                Fs = frame_of(_v(pref[self.J[a1]] - pref[self.J[a0]]), _v(pref[self.J[c1]] - pref[self.J[c0]]))
                Ft = frame_of(self.head['中指１' + s] - self.head[tb], self.head['小指１' + s] - self.head['人指１' + s])
                M = Fs @ Ft.transposed()
            elif tb in self.map['dirs']:
                a0, a1 = self.map['dirs'][tb]; dt = self.tdir(tb)
                M = swing(self.Yref @ dt, _v(pref[self.J[a1]] - pref[self.J[a0]])) @ self.Yref
            self.M[tb] = M
        if hand_as_forearm:      # 手先の関節が無い骨格：基準のコマで「手は前腕と同じずれ」（手首まっすぐ・ねじれなし）とみなす
            for s, _ in SIDES: self.M['手首' + s] = self.M['ひじ' + s]
        # ---- D_b(t) ----
        self.D = {}
        for tb, sj in self.map['rot'].items():
            j = self.J[sj]; Mi = self.M[tb]
            A = np.array(_m3(Rref[j]).transposed() @ Mi)       # R_ref^-1 · M
            self.D[tb] = [_m3(rot[t, j] @ A) for t in range(self.T)]
        # ---- 体格比・床 ----
        Ll, Lk, La = (self.J[self.map[k][0]] for k in ('leg', 'knee', 'ankle'))
        src_leg = np.linalg.norm(pref[Lk] - pref[Ll]) + np.linalg.norm(pref[La] - pref[Lk])
        tgt_leg = (self.head['ひざ.L'] - self.head['足.L']).length + (self.head['足首.L'] - self.head['ひざ.L']).length
        self.k = tgt_leg / src_leg
        az = np.minimum(pos[:, self.J[self.map['ankle'][0]], 2], pos[:, self.J[self.map['ankle'][1]], 2])
        self.ground = float(np.percentile(az, 5))
        self.loc = {}; self.contacts = []
        self._legs_center()

    def tdir(self, tb):
        s = tb[-2:]; nxt = {'肩': '腕', '腕': 'ひじ', 'ひじ': '手首', '手首': '中指１'}[tb[:-2]] + s
        return (self.head[nxt] - self.head[tb]).normalized()

    def _map_pos(self, p):
        z0 = self.head['足ＩＫ.L'].z
        return Vector((self.k * p[0], self.k * p[1], z0 + self.k * (p[2] - self.ground)))

    def _legs_center(self):
        m = self.map; jl, jr = (self.J[x] for x in m['leg']); piv = self.head['下半身']
        mid_rest = (self.head['足.L'] + self.head['足.R']) / 2
        self.center = []; self.ankle = {'.L': [], '.R': []}
        for t in range(self.T):
            mid = self._map_pos((self.pos[t, jl] + self.pos[t, jr]) / 2)
            self.center.append(mid - (piv + self.D['下半身'][t] @ (mid_rest - piv)))
            for (s, _), an in zip(SIDES, m['ankle']): self.ankle[s].append(self._map_pos(self.pos[t, self.J[an]]))

    # ---------- りりせ側の FK（位置） ----------
    def chain_D(self, name, t):
        """骨 name の実際のずれ（動かしていない中間骨は親のずれを継ぐ）"""
        while name is not None:
            if name in self.D and not name.startswith('足ＩＫ'): return self.D[name][t]
            name = self.parent[name]
        return Matrix.Identity(3)

    def head_pos(self, name, t):
        p = self.parent[name]
        if p is None: return self.head[name].copy()
        base = self.head_pos(p, t) + self.chain_D(p, t) @ (self.head[name] - self.head[p])
        if name == 'センター': base = base + self.center[t]
        return base

    # ---------- 接触：2 本骨の IK ----------
    def contact(self, side, target, weights, tip_off, tip_bone=None):
        """side='.R'。target：アーマチュア空間の点（Vector、または t→Vector の関数）。weights[t]：0〜1。
        tip_off：手首の根元から指先までの、手のレスト枠での差（指のポーズ込みで測った値）。手の向き（ワールド）は元のまま保つ。"""
        a, f, h = '腕' + side, 'ひじ' + side, '手首' + side
        L1 = (self.head[f] - self.head[a]).length; L2 = (self.head[h] - self.head[f]).length; log = []
        for t in range(self.T):
            w = weights[t]
            if w <= 0: continue
            s = self.head_pos(a, t)
            u0 = self.D[a][t] @ (self.head[f] - self.head[a]); e0 = s + u0
            f0 = self.D[f][t] @ (self.head[h] - self.head[f]); w0 = e0 + f0
            tgt = target(t) if callable(target) else target
            Da0, Df0, Dh0 = self.D[a][t], self.D[f][t], self.D[h][t]; Dh = Dh0
            # ひじの向き：移し替えた結果から借りる。ただし腕がほぼ伸び切っていると向きが決まらないので、その分だけ「下・やや外」に寄せる
            nat = Vector((-0.35 if side == '.R' else 0.35, 0.0, -1.0))
            # 手は前腕に付いて回る（手首の曲がりは元のまま）ので、「ひじ → 指先」を 1 本の骨とみなして 2 本骨で解く。指先がちょうど標的に来る
            v2 = f0 + Dh0 @ tip_off; L2e = v2.length; tip0 = e0 + v2
            wt = tip0.lerp(Vector(tgt), w)
            d = wt - s; dist = max(abs(L1 - L2e) + 1e-4, min(L1 + L2e - 1e-4, d.length)); n = d.normalized()
            n0 = (tip0 - s).normalized(); pole = (e0 - s) - n0 * (e0 - s).dot(n0); bent = min(1.0, pole.length / (0.35 * L1))    # 元の腕の曲がりの向き
            pole = swing(n0, n) @ pole                                                                                        # …を新しい向きへ運ぶ
            pn = nat - n * nat.dot(n); pole = pole.normalized() * bent + pn.normalized() * (1 - bent) if pole.length > 1e-6 else pn
            pole = (pole - n * pole.dot(n)).normalized()
            ca = (L1 * L1 + dist * dist - L2e * L2e) / (2 * L1 * dist); sa = math.sqrt(max(0.0, 1 - ca * ca))
            e1 = s + (n * ca + pole * sa) * L1; w1 = s + n * dist
            Sf = swing(v2, w1 - e1); Dh = Sf @ Dh0; w0 = tip0
            self.D[a][t] = swing(u0, e1 - s) @ Da0; self.D[f][t] = Sf @ Df0; self.D[h][t] = Dh
            log.append((t, w, (wt - w0).length, d.length > L1 + L2e))
        self.contacts.append(log)
        return log

    # ---------- ローカル回転へ ----------
    def local_tracks(self):
        """{骨名: [Quaternion]*T}, {骨名: [Vector]*T}, 統計"""
        R = self.Rrest; out = {}; loc = {}; stats = {}
        def basis(name, D, Dp): return (R[name].transposed() @ Dp.transposed() @ D @ R[name]).to_quaternion()
        I = Matrix.Identity(3)
        for t in range(self.T):
            D = {k: v[t] for k, v in self.D.items()}
            q = {}
            q['下半身'] = basis('下半身', D['下半身'], I); q['上半身'] = basis('上半身', D['上半身'], I)
            q['上半身2'] = basis('上半身2', D['上半身2'], D['上半身']); q['首'] = basis('首', D['首'], D['上半身2']); q['頭'] = basis('頭', D['頭'], D['首'])
            for s, _ in SIDES:
                sh, a, at, f, ft, h = (x + s for x in ('肩', '腕', '腕捩', 'ひじ', '手捩', '手首'))
                q[sh] = basis(sh, D[sh], D['上半身2'])
                ax = self.tdir(a); Q = (D[sh].transposed() @ D[a]).to_quaternion(); sw, tw = swing_twist(Q, ax)
                Da = D[sh] @ sw.to_matrix()                                    # 腕：ねじり抜き
                q[a] = basis(a, Da, D[sh]); q[at] = basis(at, D[a], Da)        # 腕捩：ねじり
                fx = self.tdir(f); Q2 = (D[a].transposed() @ D[f]).to_quaternion(); sw2, tw2 = swing_twist(Q2, fx)
                Df = D[a] @ sw2.to_matrix()                                    # ひじ：曲げだけ
                q[f] = basis(f, Df, D[a])
                Q3 = (Df.transposed() @ D[h]).to_quaternion(); s3, t3 = swing_twist(Q3.inverted(), fx)    # Q3 = twist · swing
                Dt = Df @ t3.inverted().to_matrix()
                q[ft] = basis(ft, Dt, Df); q[h] = basis(h, D[h], Dt)
                stats.setdefault('腕捩' + s, []).append(twist_angle(tw, ax)); stats.setdefault('手捩' + s, []).append(twist_angle(t3.inverted(), fx))
                lg, kn, ik = '足' + s, 'ひざ' + s, '足ＩＫ' + s
                q[lg] = basis(lg, D[lg], D['下半身']); q[kn] = basis(kn, D[kn], D[lg])
                q[ik] = basis(ik, D[ik], I)
                loc.setdefault(ik, []).append(R[ik].transposed() @ (self.ankle[s][t] - self.head[ik]))
            loc.setdefault('センター', []).append(R['センター'].transposed() @ self.center[t])
            for k, v in q.items(): out.setdefault(k, []).append(v)
        for k, v in out.items():           # 符号をそろえる（逆回りの補間を防ぐ）
            for i in range(1, len(v)):
                if v[i].dot(v[i - 1]) < 0: v[i].negate()
        self.stats = {k: (round(min(v), 1), round(max(v), 1)) for k, v in stats.items()}
        return out, loc

    def bake(self, f0=1, fps=24, t0=0.0, t1=None):
        """元の時刻 t0〜t1（秒）を、シーンの f0 コマ目から fps でキーにする。戻り値：打った最後のコマ"""
        rot, loc = self.local_tracks(); pb = self.arm.pose.bones
        t1 = (self.T - 1) / self.fps if t1 is None else min(t1, (self.T - 1) / self.fps)
        n = int(math.floor((t1 - t0) * fps + 1e-6)) + 1
        for i in range(n):
            x = (t0 + i / fps) * self.fps; a = min(int(math.floor(x)), self.T - 1); b = min(a + 1, self.T - 1); u = x - a
            for name, tr in rot.items():
                p = pb[name]; p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = tr[a].slerp(tr[b], u)
                p.keyframe_insert('rotation_quaternion', frame=f0 + i)
            for name, tr in loc.items():
                p = pb[name]; p.location = tr[a].lerp(tr[b], u); p.keyframe_insert('location', frame=f0 + i)
        self.baked = dict(f0=f0, fps=fps, t0=t0, n=n)
        return f0 + n - 1

    def src_index(self, frame):
        b = self.baked; x = (b['t0'] + (frame - b['f0']) / b['fps']) * self.fps
        return max(0, min(self.T - 1, int(round(x))))

    # ---------- 検査 ----------
    def check(self, frames, tips=('人指先.R',)):
        """焼いたあとの実際の姿勢を測る：骨の向きの誤差（度）、足首の位置の誤差（cm）、足の滑り（cm）、脚の伸び切り"""
        scn = bpy.context.scene; pb = self.arm.pose.bones; mw = self.arm.matrix_world
        err = {}; ank = []; out = dict(tips={k: [] for k in tips})
        pairs = dict(self.map['dirs']); pairs.pop('手首.L', None); pairs.pop('手首.R', None)
        nxt = {'肩': '腕', '腕': 'ひじ', 'ひじ': '手首'}
        for fr in frames:
            scn.frame_set(fr); bpy.context.view_layer.update(); t = self.src_index(fr)
            for tb, (a0, a1) in pairs.items():
                d = (pb[nxt[tb[:-2]] + tb[-2:]].head - pb[tb].head).normalized(); sd = _v(self.pos[t, self.J[a1]] - self.pos[t, self.J[a0]]).normalized()
                err.setdefault(tb, []).append(math.degrees(d.angle(sd)))
            for s, _ in SIDES:
                ank.append((pb['足首' + s].head - self.ankle[s][t]).length * 100)
            for k in tips: out['tips'][k].append((fr, (mw @ pb[k].head).copy()))
        out['dir_err_deg'] = {k: round(max(v), 1) for k, v in err.items()}
        out['ankle_err_cm_max'] = round(max(ank), 1)
        # 足の滑り：元の足首が床近く（+2.5cm 以内）にある連続区間での、りりせ側の足ＩＫ目標の水平移動の最大
        slide = {}
        for (s, _), an in zip(SIDES, self.map['ankle']):
            z = self.pos[:, self.J[an], 2]; mx = 0.0; st = None
            for t in range(self.T + 1):
                on = t < self.T and z[t] < self.ground + 0.025
                if on and st is None: st = t
                if not on and st is not None:
                    if t - st >= 4:
                        P = [Vector((p.x, p.y)) for p in self.ankle[s][st:t]]
                        mx = max(mx, max((p - P[0]).length for p in P) * 100)
                    st = None
            slide[s] = round(mx, 1)
        out['slide_cm'] = slide; out['twist_deg'] = self.stats; out['k'] = round(self.k, 3)
        return out


# ---------- 元の骨格を棒人形で並べて見せる ----------
def stick_figure(rt, f0, n, offset=(0.9, 0, 0), radius=0.012, color=(0.9, 0.55, 0.2, 1), skip=('Thumb', 'Index', 'Ring', 'Pinky', 'Jaw', 'Eye', 'Middle')):
    b = rt.bvh; scn = bpy.context.scene; off = Vector(offset)
    m = bpy.data.materials.new('stick'); m.use_nodes = True; N = m.node_tree.nodes; N.clear()
    o_ = N.new('ShaderNodeOutputMaterial'); e_ = N.new('ShaderNodeEmission'); e_.inputs['Color'].default_value = color; e_.inputs['Strength'].default_value = 1.0
    m.node_tree.links.new(e_.outputs[0], o_.inputs['Surface'])
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1, depth=1, location=(0, 0, 0)); proto = bpy.context.object
    proto.data.transform(Matrix.Translation((0, 0, 0.5))); proto.data.materials.append(m)
    objs = []
    for j, nme in enumerate(b.names):
        p = b.parent[j]
        if p < 0 or b.parent[p] < 0 or any(k in nme for k in skip): continue
        o = proto.copy(); scn.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; objs.append((o, p, j))
    proto.location = (0, 0, -50)
    zo = rt.head['足ＩＫ.L'].z - rt.ground * 1.0
    for i in range(n):
        t = rt.src_index(f0 + i)
        for o, p, j in objs:
            a = _v(rt.pos[t, p]); c = _v(rt.pos[t, j]); d = c - a
            o.location = a + off + Vector((0, 0, zo)); o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()) if d.length > 1e-6 else Quaternion()
            o.scale = (radius, radius, max(d.length, 1e-4))
            o.keyframe_insert('location', frame=f0 + i); o.keyframe_insert('rotation_quaternion', frame=f0 + i); o.keyframe_insert('scale', frame=f0 + i)
    return [o for o, _, _ in objs]
