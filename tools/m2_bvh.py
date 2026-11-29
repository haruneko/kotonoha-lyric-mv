"""BVH を自前で読む（numpy だけ。Blender の中でも外でも使える）。
load(path) → Bvh。Bvh.fk() → (pos[T,J,3], rot[T,J,3,3])：ワールドの関節位置（m）と関節のワールド回転。
座標は Blender 流（Z が上）に直して返す：BVH の (x, y, z) → (x, -z, y)。"""
import numpy as np


def _rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); T = a.shape[0]
    R = np.zeros((T, 3, 3)); i = 'XYZ'.index(axis); j, k = (i + 1) % 3, (i + 2) % 3
    R[:, i, i] = 1; R[:, j, j] = c; R[:, k, k] = c; R[:, j, k] = -s; R[:, k, j] = s
    return R


class Bvh:
    def __init__(self):
        self.names, self.parent, self.offset, self.chan, self.end = [], [], [], [], {}
        self.frames = None; self.dt = 1 / 30

    def idx(self, n): return self.names.index(n)

    def fk(self, scale=0.01, zup=True):
        T = self.frames.shape[0]; J = len(self.names)
        pos = np.zeros((T, J, 3)); rot = np.zeros((T, J, 3, 3)); c = 0
        for j in range(J):
            loc = np.tile(np.array(self.offset[j], float), (T, 1)); R = np.tile(np.eye(3), (T, 1, 1))
            for ch in self.chan[j]:
                v = self.frames[:, c]; c += 1
                if ch.endswith('position'): loc[:, 'XYZ'.index(ch[0])] = v if self.parent[j] < 0 or True else v
                else: R = R @ _rot(ch[0], v)
            p = self.parent[j]
            if p < 0: pos[:, j] = loc; rot[:, j] = R
            else:
                pos[:, j] = pos[:, p] + np.einsum('tij,tj->ti', rot[:, p], loc); rot[:, j] = rot[:, p] @ R
        pos = pos * scale
        if zup:
            C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # (x,y,z) → (x,-z,y)
            pos = pos @ C.T; rot = C @ rot                              # 回転は左から掛けるだけ（関節ローカル軸はそのまま）
        return pos, rot

    def end_pos(self, pos, rot, name, scale=0.01):
        """End Site の位置（関節 name の先端）"""
        j = self.idx(name); return pos[:, j] + np.einsum('tij,j->ti', rot[:, j], np.array(self.end[j], float) * scale)


def load(path):
    b = Bvh(); stack = []; it = iter(open(path, encoding='utf-8', errors='replace').read().split('\n')); in_end = False
    for line in it:
        w = line.split()
        if not w: continue
        if w[0] in ('ROOT', 'JOINT'):
            b.names.append(w[1]); b.parent.append(stack[-1] if stack else -1); b.offset.append((0, 0, 0)); b.chan.append([]); cur = len(b.names) - 1; pend = cur
        elif w[0] == 'End': in_end = True
        elif w[0] == '{':
            if not in_end: stack.append(pend)
        elif w[0] == '}':
            if in_end: in_end = False
            else: stack.pop()
        elif w[0] == 'OFFSET':
            v = tuple(float(x) for x in w[1:4])
            if in_end: b.end[stack[-1]] = v
            else: b.offset[pend] = v
        elif w[0] == 'CHANNELS': b.chan[pend] = w[2:2 + int(w[1])]
        elif w[0] == 'Frames:': n = int(w[1])
        elif w[0] == 'Frame' and w[1] == 'Time:':
            b.dt = float(w[2]); rows = []
            for l in it:
                if l.strip(): rows.append([float(x) for x in l.split()])
            b.frames = np.array(rows[:n])
    return b
