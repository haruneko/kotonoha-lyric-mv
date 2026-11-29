"""[aragae 11-24] tools/sabi2_lyr7_stg.py の複製。cfg bw_aragae で tools/big_words_aragae.py を big_words として読ませる。
[2S lyr7 11-24] tools/m2_stg_lyrics.py の複製（元は変えない）。叩きつけの字の層を、2D で縮めて動かした後と同じ画角のカメラで直接描く。
作者 §13「抗えとかクリップされてる」：元の層（s2v1-onlybig）は 960×540 の画の外へはみ出した字を切って描いており、2D で 0.5 倍に縮めて左上へ動かすと、
その切れ目（画の端・入りの大きな字の帯の端）が最終の画の中に出ていた。
cfg['cam_fit'] = dict(k=縮め, sx=横の shift, sy=縦の shift)：レンズを k 倍（画角を広く）＋ shift で、2D の xform（拡大縮小＋平行移動）と同じ写り。
  透視の写像は「焦点距離の倍率＋主点のずれ」＝画の拡大縮小＋平行移動なので、着地した字の見た目は 2D でやっていたものと同じになる（切れが無くなるだけ）。
  インパクトフレームの幕（imp_dark*／imp_lite*）は広い画角でも画を覆うよう大きくする。"""
import sys, json, os, runpy
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, bl_common as C
def render(cfg, clk):
    scn = bpy.context.scene
    cf = cfg.get('cam_fit')
    if cf:
        cam = scn.camera; cam.data.sensor_fit = 'HORIZONTAL'
        cam.data.lens = cam.data.lens * cf['k']; cam.data.shift_x = cf['sx']; cam.data.shift_y = cf['sy']
        for ob in scn.objects:
            if ob.name.startswith(('imp_dark', 'imp_lite')): ob.scale = (ob.scale[0] * 4, ob.scale[1] * 4, 1)
        print('LOG cam_fit', cam.data.lens, cam.data.shift_x, cam.data.shift_y, flush=True)
    for a, b in cfg['ranges']:
        scn.frame_start, scn.frame_end = clk.f(a), clk.f(b) - 1
        bpy.ops.render.render(animation=True)
C.render = render
if cfg.get('bw_aragae'):
    import big_words_aragae; sys.modules['big_words'] = big_words_aragae
elif cfg.get('bw_lyr7'):      # tools/big_words_lyr7.py を big_words として読ませる（rest_lyrics.py は変えない）
    import big_words_lyr7; sys.modules['big_words'] = big_words_lyr7
runpy.run_path(os.path.join(cfg['root'], 'scenes', 'rest_lyrics.py'), run_name='__main__')
