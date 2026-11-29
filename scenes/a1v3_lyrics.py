"""Aメロ1 の歌詞だけを透明背景で描く（世界の映像の上に重ねる）。窓は全編で固定：画面の左寄り・やや上。
cfg: plan（'A'/'B'、退場の差はない）"""
import sys, json, os
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, math, random
import bl_common as C, toon as T, lyrics as LY

scn, clk = C.new_scene(cfg)
scn.eevee.taa_render_samples = cfg.get('samples', 16)
scn.render.film_transparent = True
scn.render.image_settings.color_mode = 'RGBA'
scn.view_settings.view_transform = 'Standard'
lines = {l['id']: l for l in json.load(open(cfg['root'] + r'\build\lines.json', encoding='utf-8'))}
font = bpy.data.fonts.load(os.environ['LM_FONT_DIR_WIN'] + '/NotoSerifJP-VF.ttf')
LENS, D = 32, 7.6
cam = C.camera((0, -D, 0), (90, 0, 0), lens=LENS)
HW = D * 18 / LENS; HH = HW * 9 / 16
WIN = (0.0, 0.0, 0.22 * HH)                 # 窓の中心（全編、画面の中央やや上）
SIZE = 0.62
rng = random.Random(41)
def last_end(l): return max(u['end'] for u in l['units'] if u.get('start'))
# 窓は 1 つ：前の行が歌い終わって沈み始めてから、次の行が入る（行どうしを重ねない）
e1 = last_end(lines['A1-1']) + 0.05; e2 = last_end(lines['A1-2']) + 0.05; e3 = last_end(lines['A1-3']) + 0.05
LY.place_line(lines['A1-1'], font, clk, rng, SIZE, WIN, e1, 'fall_each', name='a')          # 歌い終えた字から落ちる
LY.place_line(lines['A1-2'], font, clk, rng, SIZE, WIN, e2, 'fall_each', name='b', not_before=e1 + 0.36)
LY.place_line(lines['A1-3'], font, clk, rng, SIZE, WIN, e3 - 0.05, 'fall_each', name='c', not_before=e2 + 0.36)    # 落ちていく言葉
g4 = LY.place_line(lines['A1-4'], font, clk, rng, SIZE, WIN, 29.7, 'gust', name='d', gust_dir=(1.0, 0.0, 0.62), not_before=e3 + 0.1)
# 白へ飛ぶのに合わせて歌詞も白く光って飛ぶ（白の上に灰色の字が残らない）
for ob, m, u, home in g4:
    N = m.node_tree.nodes
    for fr, c, e in ((clk.f(29.5), None, None), (clk.f(29.95), (1, 1, 1, 1), 3.0)):
        if c is None:
            N['col'].outputs[0].keyframe_insert('default_value', frame=fr); N['emit'].outputs[0].keyframe_insert('default_value', frame=fr)
        else:
            N['col'].outputs[0].default_value = c; N['col'].outputs[0].keyframe_insert('default_value', frame=fr)
            N['emit'].outputs[0].default_value = e; N['emit'].outputs[0].keyframe_insert('default_value', frame=fr)
C.render(cfg, clk)
