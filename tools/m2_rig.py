"""m2：意味のある値でポーズを作る操作系（docs/research_m2/D_handkey.md §2.2・§7 の実装）。Blender 内で import。
座標はすべてアーマチュア空間（+X＝本人の左、−Y＝正面、+Z＝上。身長 1.64 ほど）。
  R = Rig(arm, body_mesh)
  R.build(spec) → {骨名: (quat, loc)}   spec は dict（下の build() を参照）
使う骨：センター・足ＩＫ（重心と歩）、下半身（腰の傾き・ひねり）、上半身・上半身2（軸の曲げ・傾き・ひねりを配分）、肩（すくめ・前出し）、
腕＋腕捩＋ひじ（2 本骨の IK を解析的に解き、ひじの面のねじりを腕捩へ）、手捩＋手首（手の向き：前腕まわりのねじりを手捩へ、残りを手首へ）、
指（1 本ずつ：付け根・中・先、開き）、親指（対向・曲げ・寄せ）、首・頭（絶対の向きを 35:65 に配分）、両目、眉。"""
import bpy, math
from mathutils import Vector, Matrix, Quaternion

FING = ('人指', '中指', '薬指', '小指')
X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def seg_dist(p1, q1, p2, q2):
    """線分 p1q1 と p2q2 の最短距離"""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1.dot(d1), d2.dot(d2), d2.dot(r)
    if a < 1e-12 and e < 1e-12: return r.length
    if a < 1e-12: s, t = 0.0, min(1.0, max(0.0, f / e))
    else:
        c = d1.dot(r)
        if e < 1e-12: t, s = 0.0, min(1.0, max(0.0, -c / a))
        else:
            b = d1.dot(d2); den = a * e - b * b
            s = min(1.0, max(0.0, (b * f - c * e) / den)) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0: t, s = 0.0, min(1.0, max(0.0, -c / a))
            elif t > 1: t, s = 1.0, min(1.0, max(0.0, (b - c) / a))
    return ((p1 + d1 * s) - (p2 + d2 * t)).length


class Rig:
    def __init__(self, arm, body=None):
        self.arm = arm; self.pb = arm.pose.bones
        for b in self.pb: b.rotation_mode = 'QUATERNION'
        self.reset()
        self.rest = {b.name: b.matrix.copy() for b in self.pb}
        self.rest3i = {n: m.to_3x3().inverted() for n, m in self.rest.items()}
        self.rh = {b.name: b.head.copy() for b in self.pb}; self.rt = {b.name: b.tail.copy() for b in self.pb}
        self.sw = (self.rh['腕.L'] - self.rh['腕.R']).length
        self.L1 = (self.rh['ひじ.L'] - self.rh['腕.L']).length; self.L2 = (self.rh['手首.L'] - self.rh['ひじ.L']).length
        self.cmid = (self.rh['腕.L'] + self.rh['腕.R']) / 2
        self.prof = None
        if body is not None: self._chest_profile(body)

    # ---------- 基本 ----------
    def upd(self): bpy.context.view_layer.update()

    def reset(self):
        for b in self.pb: b.rotation_quaternion = Quaternion(); b.location = Vector()
        self.upd()

    def rot(self, name, axis, deg):
        """骨を（アーマチュア空間の）軸まわりに、骨の根元を中心に回す"""
        if abs(deg) < 1e-7: return
        b = self.pb[name]; h = b.matrix.to_translation()
        b.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ b.matrix
        self.upd()

    def rotq(self, name, q):
        b = self.pb[name]; h = b.matrix.to_translation()
        b.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ b.matrix
        self.upd()

    def move(self, name, vec):
        b = self.pb[name]; m = b.matrix.copy(); m.translation = m.translation + Vector(vec); b.matrix = m; self.upd()

    def aim(self, name, d):
        b = self.pb[name]; cur = (b.tail - b.head).normalized(); d = Vector(d).normalized()
        self.rotq(name, cur.rotation_difference(d))

    def delta(self, name):
        """素の姿勢からの回転（3x3、アーマチュア空間）"""
        return (self.pb[name].matrix.to_3x3().normalized() @ self.rest3i[name])

    def xform(self, name):
        """素の姿勢の点を今の姿勢へ運ぶ 4x4"""
        return self.pb[name].matrix @ self.rest[name].inverted()

    def chest_pt(self, v):
        """胸の座標（両肩の中点が原点、上半身2 と一緒に動く）→ アーマチュア空間"""
        return self.xform('上半身2') @ (self.cmid + Vector(v))

    def chest_dir(self, v):
        return (self.delta('上半身2') @ Vector(v)).normalized()

    # ---------- 体 ----------
    def body(self, sp):
        if sp.get('center'): self.move('センター', sp['center'])
        for s in 'LR':
            if sp.get('ik' + s): self.move('足ＩＫ.' + s, sp['ik' + s])
            if sp.get('foot_yaw' + s): self.rot('足ＩＫ.' + s, Z_, sp['foot_yaw' + s])
            if sp.get('foot_pitch' + s): self.rot('足ＩＫ.' + s, self.delta('足ＩＫ.' + s) @ X_, sp['foot_pitch' + s])   # ＋でつま先が下がる（かかとが浮く）
        hp = sp.get('hip', (0, 0, 0))     # (前傾, 左の腰が上がる傾き, ひねり：＋で正面が本人の左へ)
        self.rot('下半身', X_, hp[0]); self.rot('下半身', Y_, -hp[1]); self.rot('下半身', Z_, hp[2])
        sb = sp.get('spine', (0, 0, 0)); k = sp.get('spine_split', (0.4, 0.6))   # (前傾, 上体が本人の左へ傾く, ひねり)
        for n, w in (('上半身', k[0]), ('上半身2', k[1])):
            self.rot(n, Z_, sb[2] * w); self.rot(n, self.delta(n) @ Y_, sb[1] * w); self.rot(n, self.delta(n) @ X_, sb[0] * w)
        sh = sp.get('shrug', (0, 0)); fw = sp.get('sh_fwd', (0, 0)); C = self.delta('上半身2')
        self.rot('肩.L', C @ Y_, -sh[0]); self.rot('肩.R', C @ Y_, sh[1])
        self.rot('肩.L', C @ Z_, -fw[0]); self.rot('肩.R', C @ Z_, fw[1])

    def head(self, sp):
        """頭の向きを絶対（アーマチュア空間）で決める：(うなずき＋で下, 左右＋で本人の左, 傾き＋で頭頂が本人の左へ)。首 35%・頭が残り"""
        hd = sp.get('head', (6, 0, 0)); k = sp.get('neck_share', 0.35)
        tgt = (Matrix.Rotation(math.radians(hd[1]), 3, 'Z') @ Matrix.Rotation(math.radians(hd[0]), 3, 'X') @ Matrix.Rotation(math.radians(hd[2]), 3, 'Y')).to_quaternion()
        rel = tgt @ self.delta('頭').to_quaternion().inverted()
        self.rotq('首', Quaternion().slerp(rel, k))
        self.rotq('頭', tgt @ self.delta('頭').to_quaternion().inverted())
        ey = sp.get('eyes')              # (上目＋, 横＋で本人の左)：頭の中での向き
        if ey and '両目' in self.pb:
            H = self.delta('頭'); self.rot('両目', H @ X_, -ey[0]); self.rot('両目', H @ Z_, ey[1])
        br = sp.get('brow')              # (内側を下げる角度, 下げる量)
        if br:
            H = self.delta('頭')
            self.rot('眉.L', H @ Y_, -br[0]); self.rot('眉.R', H @ Y_, br[0])
            self.move('眉.L', H @ Vector((0, 0, -br[1]))); self.move('眉.R', H @ Vector((0, 0, -br[1])))

    # ---------- 腕 ----------
    def ik_arm(self, s, T, pole, twist_share=0.7, twist_max=75):
        """2 本骨の IK（解析解）。手首を T へ、ひじを pole の向きへ。ひじの曲がる面のねじりは腕捩に配る。戻り値：(誤差, 腕捩の角度)"""
        pb = self.pb; S = pb['腕' + s].head.copy(); L1, L2 = self.L1, self.L2
        d = Vector(T) - S; D = min(max(d.length, abs(L1 - L2) + 1e-4), (L1 + L2) * 0.999); n = d.normalized()
        a = (L1 * L1 - L2 * L2 + D * D) / (2 * D); h = math.sqrt(max(L1 * L1 - a * a, 0.0))
        p = Vector(pole); p = p - n * p.dot(n)
        p = p.normalized() if p.length > 1e-6 else n.orthogonal().normalized()
        E = S + n * a + p * h; Tc = S + n * D
        self.aim('腕' + s, E - S)
        ax = (E - S).normalized()
        f0 = self.delta('腕' + s) @ Vector((0, -1, 0)); f0 = f0 - ax * f0.dot(ax)
        u = (Tc - E); u = u - ax * u.dot(ax); tw = 0.0
        if u.length > 1e-4 and f0.length > 1e-4:
            f0.normalize(); u.normalize()
            tw = math.degrees(math.atan2(ax.dot(f0.cross(u)), f0.dot(u))) * twist_share
            tw = max(-twist_max, min(twist_max, tw))
            self.rot('腕捩' + s, ax, tw)
        self.aim('ひじ' + s, Tc - pb['ひじ' + s].head)
        return (pb['手首' + s].head - Vector(T)).length, tw

    def hand_frame(self, s):
        """(指の向き, 手のひらの法線, 親指側への横向き)"""
        pb = self.pb; wr = pb['手首' + s].head
        f = ((pb['中指１' + s].head + pb['人指１' + s].head) / 2 - wr).normalized()
        c = (pb['人指１' + s].head - wr).cross(pb['小指１' + s].head - wr).normalized()
        n = c if s == '.R' else -c
        n = (n - f * n.dot(f)).normalized()
        r = (pb['人指１' + s].head - pb['小指１' + s].head); r = (r - f * r.dot(f) - n * r.dot(n)).normalized()
        return f, n, r

    def orient_hand(self, s, f1, n1, twist_max=95):
        """指を f1、手のひらを n1 へ向ける。前腕まわりのねじりを手捩へ、残り（曲げ・反らし）を手首へ。戻り値：(手捩の角度, 手首の角度)"""
        pb = self.pb
        f1 = Vector(f1).normalized(); n1 = Vector(n1); n1 = (n1 - f1 * n1.dot(f1)).normalized()
        f0, n0, _ = self.hand_frame(s)
        M0 = Matrix((f0, n0, f0.cross(n0))).transposed(); M1 = Matrix((f1, n1, f1.cross(n1))).transposed()
        q = (M1 @ M0.inverted()).to_quaternion()
        ax = (pb['手首' + s].head - pb['ひじ' + s].head).normalized()
        v = Vector((q.x, q.y, q.z)); pr = ax * v.dot(ax)
        tw = Quaternion((q.w, pr.x, pr.y, pr.z))
        ang = 0.0
        if tw.magnitude > 1e-8:
            tw.normalize(); ang = 2 * math.atan2(Vector((tw.x, tw.y, tw.z)).dot(ax), tw.w)
            while ang > math.pi: ang -= 2 * math.pi
            while ang < -math.pi: ang += 2 * math.pi
        ang = max(-math.radians(twist_max), min(math.radians(twist_max), ang))
        self.rot('手捩' + s, ax, math.degrees(ang))
        f0, n0, _ = self.hand_frame(s); M0 = Matrix((f0, n0, f0.cross(n0))).transposed()
        q2 = (M1 @ M0.inverted()).to_quaternion()
        self.rotq('手首' + s, q2)
        return math.degrees(ang), math.degrees(q2.angle)

    def wrist_rel(self, s, flex=0, dev=0, pron=0):
        """前腕に対する手：pron＝手捩のねじり、flex＝＋で手のひら側へ曲げる（−で反らす）、dev＝＋で親指側へ"""
        pb = self.pb
        ax = (pb['手首' + s].head - pb['ひじ' + s].head).normalized()
        self.rot('手捩' + s, ax, pron)
        f, n, r = self.hand_frame(s)
        self.rot('手首' + s, f.cross(n), flex)
        f, n, r = self.hand_frame(s)
        self.rot('手首' + s, n, dev if (n.cross(f)).dot(r) > 0 else -dev)

    def arm_pose(self, s, a):
        """a = dict(tgt, sp='chest'|'sh'|'abs', pole, psp, f, n, osp, wrist=(flex, dev, pron))"""
        sp = a.get('sp', 'chest'); t = Vector(a['tgt'])
        if sp == 'chest': T = self.chest_pt(t)
        elif sp == 'sh': T = self.pb['腕' + s].head + t
        else: T = t
        pole = Vector(a.get('pole', (0, 0.3, -1)))
        if a.get('psp', 'abs') == 'chest': pole = self.chest_dir(pole)
        err, tw = self.ik_arm(s, T, pole, a.get('twist_share', 0.7))
        info = dict(ik_err=err, arm_twist=tw)
        if a.get('f') is not None:
            f1, n1 = Vector(a['f']), Vector(a['n'])
            if a.get('osp', sp) == 'chest': f1, n1 = self.chest_dir(f1), self.chest_dir(n1)
            info['hand_twist'], info['wrist'] = self.orient_hand(s, f1, n1)
        else:
            w = a.get('wrist', (0, 0, 0)); self.wrist_rel(s, *w); info['hand_twist'] = w[2]; info['wrist'] = math.hypot(w[0], w[1])
        return info

    # ---------- 指 ----------
    @staticmethod
    def curl3(c):
        """0〜1 の握り具合 → (付け根, 中, 先) の角度。握り拳で 85/100/62"""
        if isinstance(c, (tuple, list)): return tuple(c)
        return (85 * c, 100 * c ** 0.85, 62 * c)

    def finger(self, s, name, c, spread=0.0):
        pb = self.pb; f, n, r = self.hand_frame(s)
        b1 = pb[name + '１' + s]; fd = (b1.tail - b1.head).normalized(); ax = fd.cross(n).normalized()
        if spread: self.rot(name + '１' + s, n, spread if n.cross(fd).dot(r) > 0 else -spread)
        m, p, d = self.curl3(c)
        self.rot(name + '１' + s, ax, m); self.rot(name + '２' + s, ax, p); self.rot(name + '３' + s, ax, d)

    def thumb(self, s, opp=0.0, curl=0.0, add=0.0):
        """opp＝手のひらの前へ回す、curl＝第 1・第 2 関節を曲げる、add＝人差し指へ寄せる（−で開く）"""
        pb = self.pb; f, n, r = self.hand_frame(s)
        t = (pb['親指２' + s].tail - pb['親指０' + s].head).normalized()
        if opp: self.rot('親指０' + s, f, opp if f.cross(t).dot(n) > 0 else -opp)
        if add:
            t = (pb['親指２' + s].tail - pb['親指０' + s].head).normalized()
            self.rot('親指０' + s, n, add if n.cross(t).dot(f) > 0 else -add)
        if curl:
            b1 = pb['親指１' + s]; t = (b1.tail - b1.head).normalized()
            m = (pb['小指１' + s].head - b1.head); m = (m - t * m.dot(t)).normalized(); ax = t.cross(m).normalized()
            self.rot('親指１' + s, ax, curl * 0.55); self.rot('親指２' + s, ax, curl * 0.45)

    def hand(self, s, h):
        """h = dict(curl=(人,中,薬,小) 各 0〜1 か (付け根,中,先), spread=開き°, thumb=(opp, curl, add))"""
        sp = h.get('spread', 0.0); w = (1.0, 0.25, -0.45, -1.0)
        for i, name in enumerate(FING): self.finger(s, name, h['curl'][i], sp * w[i])
        self.thumb(s, *h.get('thumb', (0, 0, 0)))

    # ---------- 接触 ----------
    def hand_caps(self, s, rf=0.0085, rp=0.010):
        """手を線分（半径つき）の集まりで近似"""
        pb = self.pb; caps = []; wr = pb['手首' + s].head.copy()
        for name in FING:
            caps.append((wr, pb[name + '１' + s].head.copy(), rp))
            for k in '１２３': b = pb[name + k + s]; caps.append((b.head.copy(), b.tail.copy(), rf))
        for k in ('１', '２'): b = pb['親指' + k + s]; caps.append((b.head.copy(), b.tail.copy(), rf + 0.001))
        caps.append((wr, pb['親指１' + s].head.copy(), 0.008))
        return caps

    def wrap_fingers(self, s, other, curl_max=(1.0, 1.0, 1.0, 1.0), start=(0.1, 0.1, 0.1, 0.1), spread=0.0, gap=0.0, step=0.04):
        """手 s の指を 1 本ずつ曲げていき、相手の手（線分近似）に当たったところで止める（簡易の接触）。戻り値：各指の握り具合"""
        o = '.L' if s == '.R' else '.R'; caps = self.hand_caps(o); pb = self.pb; out = []
        w = (1.0, 0.25, -0.45, -1.0)
        for i, name in enumerate(FING):
            base = {k: pb[name + k + s].matrix.copy() for k in '１２３'}; c = start[i]; hit = None
            while True:
                for k in '１２３': pb[name + k + s].matrix = base[k]; self.upd()
                self.finger(s, name, c, spread * w[i])
                dmin = 9.0
                for k in '２３':
                    b = pb[name + k + s]
                    for (p, q, r) in caps: dmin = min(dmin, seg_dist(b.head, b.tail, p, q) - r - 0.0085)
                if dmin < gap:
                    if hit is None and c > start[i]:   # 当たる直前に戻す
                        c -= step
                        for k in '１２３': pb[name + k + s].matrix = base[k]; self.upd()
                        self.finger(s, name, c, spread * w[i])
                    break
                if c >= curl_max[i]: break
                c = min(curl_max[i], c + step)
            out.append(round(c, 2))
        return out

    def _chest_profile(self, body):
        """素の姿勢の胴の前面（x,z ごとのいちばん手前の y）を表に取る。手が胸にめり込んでいないかの検査用"""
        skip = ('腕', 'ひじ', '手', '親指', '人指', '中指', '薬指', '小指', '頭', '足', 'ひざ', 'つま先', 'skirt', '目', '眉', 'H_rib', '帽子', '僧帽筋')
        def use(nm):
            if nm.startswith(skip) or 'hair' in nm: return False
            if nm.startswith(('Left_rib_', 'Right_rib_')) and nm[-1] != '1': return False     # リボンの垂れは除く（結び目は入れる）
            return True
        gi = {g.index: g.name for g in body.vertex_groups}
        M = self.arm.matrix_world.inverted() @ body.matrix_world
        self.px0, self.pz0, self.pstep = -0.20, 0.95, 0.02; nx, nz = 21, 26
        cells = [[[] for _ in range(nz)] for _ in range(nx)]
        for v in body.data.vertices:
            if not v.groups: continue
            g = max(v.groups, key=lambda e: e.weight)
            if not use(gi.get(g.group, '')): continue
            p = M @ v.co; i = int(round((p.x - self.px0) / self.pstep)); j = int(round((p.z - self.pz0) / self.pstep))
            if 0 <= i < nx and 0 <= j < nz: cells[i][j].append(p.y)
        # 細いひも（パーカーのひも等）に引っぱられないように、マスごとに手前から 30% の値を取り、3x3 の中央値でならす
        raw = [[(sorted(c)[int(0.3 * len(c))] if len(c) >= 4 else None) for c in row] for row in cells]
        prof = [[None] * nz for _ in range(nx)]
        for i in range(nx):
            for j in range(nz):
                nb = sorted(raw[a][b] for a in range(max(0, i - 1), min(nx, i + 2)) for b in range(max(0, j - 1), min(nz, j + 2)) if raw[a][b] is not None)
                if nb: prof[i][j] = nb[len(nb) // 2]
        self.prof = prof

    def chest_clear(self, p):
        """点 p（アーマチュア空間）が胴の前面からどれだけ手前にあるか（＋＝離れている、−＝めり込み）。表の外は None"""
        if self.prof is None: return None
        q = self.xform('上半身2').inverted() @ Vector(p)
        i = int(round((q.x - self.px0) / self.pstep)); j = int(round((q.z - self.pz0) / self.pstep))
        if 0 <= i < len(self.prof) and 0 <= j < len(self.prof[0]) and self.prof[i][j] is not None: return self.prof[i][j] - q.y
        return None

    # ---------- 全体 ----------
    def build(self, sp):
        self.reset(); self.info = {}
        self.body(sp)
        for s, k in (('.L', 'armL'), ('.R', 'armR')):
            if sp.get(k): self.info[k] = self.arm_pose(s, sp[k])
        for s, k in (('.L', 'handL'), ('.R', 'handR')):
            h = sp.get(k)
            if h and not h.get('wrap'): self.hand(s, h)
        for s, k in (('.L', 'handL'), ('.R', 'handR')):       # 包む手は相手の手ができてから
            h = sp.get(k)
            if h and h.get('wrap'):
                self.thumb(s, *h.get('thumb', (0, 0, 0)))
                self.info[k + '_wrap'] = self.wrap_fingers(s, None, curl_max=h.get('curl_max', (1, 1, 1, 1)), start=h.get('curl', (0.1,) * 4), spread=h.get('spread', 0.0), gap=h.get('gap', 0.0))
        self.head(sp)
        rb = sp.get('ribbon', 0)        # 胸のリボンの垂れを下へ寝かせる角度（骨追従のままだと前へ突き出て、胸の前の手を突き抜ける）
        if rb:
            C = self.delta('上半身2')
            for n in ('Left_rib_2', 'Right_rib_2'): self.rot(n, C @ X_, rb)
        return self.capture()

    def capture(self):
        return {b.name: (b.rotation_quaternion.copy(), b.location.copy()) for b in self.pb}

    def apply(self, pose):
        for n, (q, l) in pose.items(): b = self.pb[n]; b.rotation_quaternion = q; b.location = l
        self.upd()
