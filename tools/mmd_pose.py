"""りりせ（MMD）を読み込み、言葉を拾い上げている姿勢を取らせる。Blender 内で import して使う"""
import bpy, math, os
from mathutils import Matrix, Vector

MODEL = os.environ['LM_MODEL_PMX_WIN']

def load(scale=0.08):
    bpy.ops.mmd_tools.import_model(filepath=MODEL, scale=scale)
    root = bpy.context.view_layer.objects.active
    while root.parent: root = root.parent
    arm = [o for o in root.children_recursive if o.type == 'ARMATURE'][0]
    return root, arm

def rot_world(arm, name, axis, deg):
    """ボーンを（アーマチュア空間の）軸まわりに、ボーンの根元を中心に回す"""
    pb = arm.pose.bones[name]
    h = pb.matrix.to_translation()
    R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h)
    pb.matrix = R @ pb.matrix
    bpy.context.view_layer.update()

def move(arm, name, vec):
    pb = arm.pose.bones[name]
    m = pb.matrix.copy(); m.translation = m.translation + Vector(vec)
    pb.matrix = m; bpy.context.view_layer.update()

def pose_pick(arm, h=1.7):
    """しゃがんで、右手で足元の言葉を拾い上げ、胸の前で見つめている"""
    move(arm, 'センター', (0, 0.08 * h, -0.30 * h))      # 腰を落とす（足は IK で床に残る）
    move(arm, '足ＩＫ.L', (0, 0.12 * h, 0))              # 片足を少し後ろへ
    rot_world(arm, '下半身', 'X', -10)
    rot_world(arm, '上半身', 'X', 28)                    # 前かがみ
    rot_world(arm, '首', 'X', 12); rot_world(arm, '頭', 'X', 14)   # うつむく
    # 右腕：下ろして前へ、ひじを曲げて手を胸の前に
    rot_world(arm, '腕.R', 'Y', -55); rot_world(arm, '腕.R', 'X', -45)
    rot_world(arm, 'ひじ.R', 'X', -75)
    # 左腕：自然に下ろして少し前
    rot_world(arm, '腕.L', 'Y', 60); rot_world(arm, '腕.L', 'X', -50); rot_world(arm, 'ひじ.L', 'X', -40)   # 両手で包むように

def hand_point(arm, name='手首.R'):
    pb = arm.pose.bones[name]
    return arm.matrix_world @ pb.tail
