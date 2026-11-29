"""立ち姿に「生きている」小さな動きを足す（Blender 内で import）。docs/idle_motion.md の方針：
  - 呼吸：1 小節（3.53 s）で 1 回。吸う 60%（ゆっくり）／吐く 40%。胸（上半身・上半身2）がわずかに起き、両肩が少し上がる。
  - 重心の揺れ：2 小節で左右へ（センターを ±1.5 cm）。下半身と上半身が逆に傾いて釣り合う（少し遅れて）。
  - 頭：周期の違う 2 つの波を重ねたゆっくりしたノイズ（±0.5°）。胸より遅れる。
  - 左右非対称：左右の腕は位相と大きさをずらす。
  - 風：風の力場（強さが吹いたり止んだり）＋弱い乱流。髪・リボン・スカートの剛体がそよぐ。
使い方（ポーズを付けた後、PH.settle の前に）：
    IDLE.alive(arm, clk, t0, t1, f_from=11)   # 毎コマにキー（ボーンのローカルの回転・位置）
    IDLE.wind(scn, clk, t0, t1)               # PH.settle（build_rig）の後に呼ぶ
"""
import bpy, math
from mathutils import Vector, Quaternion

BAR = 3.53


def _ease(u):
    u = min(1.0, max(0.0, u)); return 0.5 - 0.5 * math.cos(math.pi * u)


def breath(t, period=BAR, inhale=0.6):
    """0（吐ききり）〜1（吸いきり）"""
    f = (t / period) % 1.0
    return _ease(f / inhale) if f < inhale else 1.0 - _ease((f - inhale) / (1 - inhale))


def noise(t, a, ph=0.0):
    return a * (0.6 * math.sin(2 * math.pi * t / 5.3 + ph) + 0.4 * math.sin(2 * math.pi * t / 8.1 + 1.7 * ph + 0.9))


def alive(arm, clk, t0, t1, f_from=11, k=1.0, cfg=None):
    """毎コマ、基準ポーズに小さな回転・移動を足してキーを打つ。k＝全体の強さ"""
    cfg = cfg or {}
    pb = arm.pose.bones
    names = [n for n in ('センター', '下半身', '上半身', '上半身2', '首', '頭', '肩.L', '肩.R', '腕.L', '腕.R') if n in pb]
    base, M3 = {}, {}
    for n in names:
        b = pb[n]; b.rotation_mode = 'QUATERNION' if b.rotation_mode == 'QUATERNION' else b.rotation_mode
        q = b.rotation_quaternion.copy() if b.rotation_mode == 'QUATERNION' else b.rotation_euler.to_quaternion()
        base[n] = (q, b.location.copy()); M3[n] = b.matrix.to_3x3().normalized().inverted()
    rest3 = {n: arm.data.bones[n].matrix_local.to_3x3().inverted() for n in names}
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    W = cfg.get('w_amp', 0.015) * k          # 重心の揺れ（m）
    f = f_from; f_end = clk.f(t1) + 1
    while f <= f_end:
        t = clk.t0 + (f - 1) / clk.fps
        b = breath(t); b2 = breath(t - 0.12)
        s = math.sin(2 * math.pi * t / (2 * BAR) + 0.4); s2 = math.sin(2 * math.pi * (t - 0.35) / (2 * BAR) + 0.4)
        rot = {   # 名前 → [(軸（アーマチュア空間）, 角度°)]
            '下半身': [(Y, 0.6 * s2 * k)],
            '上半身': [(X, -0.5 * b * k), (Y, -0.5 * s2 * k)],
            '上半身2': [(X, -0.45 * b2 * k)],
            '首': [(Z, noise(t - 0.3, 0.35 * k, 0.5)), (X, noise(t - 0.3, 0.2 * k, 2.1))],
            '頭': [(Z, noise(t - 0.5, 0.4 * k, 1.3)), (X, -0.25 * b2 * k + noise(t - 0.5, 0.2 * k, 3.3)), (Y, noise(t, 0.3 * k, 4.4))],
            '肩.L': [(Y, -0.8 * b * k)],
            '肩.R': [(Y, 0.7 * breath(t - 0.05) * k)],
            '腕.L': [(X, (0.35 * b + noise(t, 0.4, 0.2)) * k)],
            '腕.R': [(X, (0.25 * b2 + noise(t, 0.4, 2.6)) * k)],
        }
        for n in names:
            q0, l0 = base[n]; bone = pb[n]
            q = q0.copy()
            for ax, deg in rot.get(n, []):
                q = q @ Quaternion((M3[n] @ ax).normalized(), math.radians(deg))
            if bone.rotation_mode == 'QUATERNION':
                bone.rotation_quaternion = q; bone.keyframe_insert('rotation_quaternion', frame=f)
            else:
                bone.rotation_euler = q.to_euler(bone.rotation_mode); bone.keyframe_insert('rotation_euler', frame=f)
            if n == 'センター':
                bone.location = l0 + rest3[n] @ Vector((W * s, 0, -0.004 * k * b)); bone.keyframe_insert('location', frame=f)
        f += 1
    for n in names:     # 現在値は基準ポーズに戻す（PH.settle が f_pose に全ボーンをキーするため）
        q0, l0 = base[n]; bone = pb[n]; bone.location = l0
        if bone.rotation_mode == 'QUATERNION': bone.rotation_quaternion = q0
        else: bone.rotation_euler = q0.to_euler(bone.rotation_mode)
    bpy.context.view_layer.update()


def wind(scn, clk, t0, t1, strength=None, direction=(-0.6, -0.5, 0.0), turb=None, seed=3):
    """風の力場（吹いたり止んだり）＋弱い乱流。剛体ワールドの effector_weights も確かめる"""
    import random
    rng = random.Random(seed)
    strength = 220.0 if strength is None else strength
    turb = strength * 0.35 if turb is None else turb
    d = Vector(direction).normalized()
    bpy.ops.object.effector_add(type='WIND', location=(-d.x * 40, -d.y * 40, 18))
    w = bpy.context.object; w.name = 'wind'
    w.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    w.field.flow = 0.0; w.field.noise = 0.3; w.field.seed = seed; w.field.shape = 'PLANE'
    f = 1; f_end = clk.f(t1) + 1; g = 0.5
    while f <= f_end:     # 突風：ゆっくりした強弱＋時々の一吹き
        t = clk.t0 + (f - 1) / clk.fps
        base = 0.45 + 0.25 * math.sin(2 * math.pi * t / 6.7 + 0.8) + 0.15 * math.sin(2 * math.pi * t / 2.9)
        if rng.random() < 0.06: g = 1.0
        g *= 0.92
        w.field.strength = strength * max(0.0, base + 0.5 * g); w.field.keyframe_insert('strength', frame=f)
        f += 2
    bpy.ops.object.effector_add(type='TURBULENCE', location=(0, 0, 18))
    tu = bpy.context.object; tu.name = 'turb'; tu.field.strength = turb; tu.field.size = 6.0; tu.field.flow = 0.0; tu.field.seed = seed + 1
    rbw = scn.rigidbody_world
    if rbw is not None:
        ew = rbw.effector_weights; ew.all = 1.0; ew.wind = 1.0; ew.turbulence = 1.0; ew.collection = None
    return w, tu
