"""MMD の物理（髪・スカートの剛体）を効かせる。Blender 内で import して使う。
使い方：
    PH.begin(arm)                 # ポーズを付ける前に呼ぶ（1 コマ目に素の姿勢をキー）
    ... ポーズ、root の位置・向き・大きさ ...
    PH.settle(root, arm, f_pose=12, f_end=72)   # f_pose までに姿勢へ移り、f_end まで物理を流す
静止画は f_end 以降の時刻で撮る（揺れが収まってから）。"""
import bpy


def _key_all(arm, frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert('location', frame=frame)
        if pb.rotation_mode == 'QUATERNION': pb.keyframe_insert('rotation_quaternion', frame=frame)
        else: pb.keyframe_insert('rotation_euler', frame=frame)


def begin(arm):
    _key_all(arm, 1)


def settle(root, arm, f_pose=12, f_end=72, gravity_scale=None, substeps=10, iterations=20):
    scn = bpy.context.scene
    _key_all(arm, f_pose)
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = root; root.select_set(True)
    bpy.ops.mmd_tools.build_rig()
    rbw = scn.rigidbody_world
    rbw.substeps_per_frame = substeps; rbw.solver_iterations = iterations
    rbw.point_cache.frame_start = 1; rbw.point_cache.frame_end = max(f_end + 200, scn.frame_end)
    if gravity_scale is None: gravity_scale = root.scale[0]          # 体が大きいぶん重力も大きく（揺れの速さを実寸に合わせる）
    scn.gravity = (0, 0, -9.81 * gravity_scale)
    for f in range(1, f_end + 1):                                     # 物理は 1 コマずつ順に進める必要がある
        scn.frame_set(f)
    return f_end
