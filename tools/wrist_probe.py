# 11-21 作者「手首のぐねんぐねんやばい…動きの早いところ探して」：手首まわりの骨の向きをコマごとに書き出す（Blender の中で使う）。
#   sample(scn, cam, arm) → 1 コマ分の dict。手（手首の骨）・前腕（ひじ）・手捩 の世界の向き（四元数）と、手首の画面の位置・画に入っているか。
#   解析は tools/wrist_report.py（Blender の外）。
#   単体でも動く：blender -b <baked.blend> --python tools/wrist_probe.py -- <out.jsonl> <f0> <f1> [time_offset_sec]
import json, sys

def sample(scn, cam, arm):
    from bpy_extras.object_utils import world_to_camera_view
    MW = arm.matrix_world; pb = arm.pose.bones; d = {}
    for s in ('.L', '.R'):
        q = lambda n: [round(x, 6) for x in (MW @ pb[n + s].matrix).to_quaternion()]
        p = MW @ pb['手首' + s].head
        c = world_to_camera_view(scn, cam, p) if cam else None
        vis = bool(c and c.z > 0 and -0.05 <= c.x <= 1.05 and -0.05 <= c.y <= 1.05)
        d[s[1]] = dict(hand=q('手首'), fore=q('ひじ'), tw=q('手捩'), uv=[round(c.x, 3), round(c.y, 3)] if c else None, vis=vis)
    if TIPS: d['tips'] = tips(scn, cam, arm)
    return d

# 11-21 作者「髪とリボンの先の座標…時系列で物理の荒ぶりを測れるのでは」：物理の鎖の先（骨の tail）を、髪は頭・リボンとスカートは上半身2 の座標で。
#   単位は 上半身2 の骨の長さ＝1（モデルの大きさに依らない。cm への直しは wrist_report 側）
TIPS = ['F_hair_00b', 'F_hair_01', 'F_hair_02', 'F_hair_03', 'F_hair_04b', 'LB_hair_1', 'LB_hair_2', 'LB_hair_3', 'LB_hair_4', 'RB_hair_1', 'RB_hair_2', 'RB_hair_3', 'RB_hair_4',
        'H_rib1', 'H_rib2', 'Left_rib_6', 'Right_rib_6', 'skirt_4_0', 'skirt_4_4', 'skirt_4_8', 'skirt_4_12', 'skirt_4_16']
def tips(scn, cam, arm):
    from bpy_extras.object_utils import world_to_camera_view
    MW = arm.matrix_world; pb = arm.pose.bones; L = pb['上半身2'].length; o = {}
    for n in TIPS:
        if n not in pb: continue
        ref = pb['頭'] if 'hair' in n or n.startswith('H_') else pb['上半身2']
        Mi = (MW @ ref.matrix).inverted(); w = MW @ pb[n].tail; p = Mi @ w
        c = world_to_camera_view(scn, cam, w) if cam else None
        o[n] = [round(p.x / L, 5), round(p.y / L, 5), round(p.z / L, 5), bool(c and c.z > 0 and 0 <= c.x <= 1 and 0 <= c.y <= 1)]
    return o

if __name__ == '__main__' and '--' in sys.argv:
    import bpy
    a = sys.argv[sys.argv.index('--') + 1:]
    out, f0, f1 = a[0], int(a[1]), int(a[2]); off = float(a[3]) if len(a) > 3 else 0.0
    scn = bpy.context.scene; fps = scn.render.fps
    if f1 <= 0: f0, f1 = scn.frame_start, scn.frame_end
    print('LOG range', f0, f1, 'fps', fps, 'cams', [o.name for o in bpy.data.objects if o.type == 'CAMERA'], flush=True)
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE' and '手首.L' in o.pose.bones][0]
    with open(out, 'w', encoding='utf-8') as fo:
        for f in range(f0, f1 + 1):
            scn.frame_set(f)
            fo.write(json.dumps(dict(f=f, t=round(off + f / fps, 4), cam=scn.camera.name if scn.camera else None, **sample(scn, scn.camera, arm))) + '\n')
    print('LOG wrist_probe done', out, flush=True)
