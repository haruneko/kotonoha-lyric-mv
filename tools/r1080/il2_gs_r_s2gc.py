"""[r1080 11-26] 間奏2 の 1080（tools/r1080/il2_gs_r.py）を、2S の新しい空（tools/s2sky_gc_v1.py：字の星 S＋世界に固定の大円、作者 11-26 決定）を
引き継ぐ形で描く包み。元は変えない。2S の空（sabi2_v15_sky）に s2sky_gc_v1.patch_sky(…, 'c7') を当ててから il2_gs_r.py をそのまま走らせる。
  空の地の倍率は 1.0（2S の終わりで 1.0 に戻している。tools/il2_s2gc_v1.py と同じ）。
  2S の側（2S の最後の空・人物・崩れの粒）は il2_gs_r と同じく 960 の 2S の作業で描いて伸ばす。
  s2sky_gc_v1 は C.stars_acc（点の描き方）を il2_gs_r が字に替える前に取っておく（帯の粒は点で描く）ので、必ず先に読む。
  確かめ：IL2R_W=480 IL2R_H=270 で tools/il2_s2gc_v1.py の 480 の出力（out/work/s2sky_gc/il2v2）と同じ画素になること。
usage: il2_gs_r.py と同じ（IL2R_W／IL2R_H／IL2_BACK／NPROC、引数 OUT N0 N1）"""
import os, sys, runpy
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
os.environ['V12D_OS'] = ROOT + '/out/work/sabi_conte/s2v10_on2b_c7top/conte'
import s2sky_gc_v1 as G
G.KCUR[0] = 1.0
import sabi2_v15_2d as D
G.patch_sky(D.SK, 'c7')
sys.argv = [ROOT + '/tools/r1080/il2_gs_r.py'] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
