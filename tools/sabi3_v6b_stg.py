"""[s3v6b 11-25] tools/m2_stg_lyrics.py の複製。tools/big_words_s3v6b.py を big_words として読ませる。
m2_stg 用：scenes/rest_lyrics.py（歌詞の層）を、必要な区間だけ描く。rest_lyrics.py は変更せず、bl_common.render を差し替えて呼ぶ。
cfg は rest_lyrics.py と同じ（t0=43.82, t1=129.5, plan, layer, win_shift …）＋ ranges=[[秒a, 秒b], …]。連番の番号は通しと同じ（43.82 が f_0001）"""
import sys, json, os, runpy
cfg = json.loads(sys.argv[sys.argv.index('--') + 1]); sys.path.insert(0, cfg['tools'])
import bpy, bl_common as C
def render(cfg, clk):
    scn = bpy.context.scene
    for a, b in cfg['ranges']:
        scn.frame_start, scn.frame_end = clk.f(a), clk.f(b) - 1
        bpy.ops.render.render(animation=True)
C.render = render
import big_words_s3v6b; sys.modules['big_words'] = big_words_s3v6b      # s3v6b：叩きつけの入りを小さくした版を big_words として読ませる
runpy.run_path(os.path.join(cfg['root'], 'scenes', 'rest_lyrics.py'), run_name='__main__')
