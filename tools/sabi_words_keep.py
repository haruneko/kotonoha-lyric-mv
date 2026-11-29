"""11-22 v17b：tools/m2_stg_lyrics.py と同じく scenes/rest_lyrics.py を区間だけ描くが、描く前に cfg['keep_mats']（材質の名前の一覧、例 S140〜S142＝S1-4 の「彩りが」）の
字だけを残す（drop_mats なら逆にその字だけを消す。ほかの字の物体は消す。乱数の並び・配置は全行を置いた後なので変わらない）。サビの 2D（tools/sabi_2d.py の段の持ち主）で、上の段の字だけの画を得るため"""
import sys, json, os, runpy
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, bl_common as C
def render(cfg, clk):
    keep = set(cfg.get('keep_mats') or []); drop = set(cfg.get('drop_mats') or []); n = 0
    for ob in list(bpy.context.scene.objects):
        if ob.type != 'MESH': continue
        mats = [s.material.name for s in ob.material_slots if s.material]
        hit = any(m in (keep or drop) for m in mats)
        if hit: n += 1
        if (keep and not hit) or (drop and hit): bpy.data.objects.remove(ob)
    print('LOG keep' if keep else 'LOG drop', n, sorted(keep or drop), flush=True)
    scn = bpy.context.scene
    for a, b in cfg['ranges']:
        scn.frame_start, scn.frame_end = clk.f(a), clk.f(b) - 1
        bpy.ops.render.render(animation=True)
C.render = render
runpy.run_path(os.path.join(cfg['root'], 'scenes', 'rest_lyrics.py'), run_name='__main__')
