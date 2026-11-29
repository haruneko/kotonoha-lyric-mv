"""[11-27 写し] tools/r1080/s2b_compose.py の写し（元は変えない）。env S2B_GB で終わりのコマを延ばす（2S の入りを白まで 2B のまま続ける）。text が足りない所は透明。
[元] [r1080 11-26] 2B（170.3〜197.6＝通し 4087〜4741）を、今の通しと同じ組み方で 1 本の連番にする（解像度の倍率つき）。
今の通し（v62j）の 2B の作り（調べた結果）：
  - 世界：out/work/pa_full_v25/f_w2.mp4 の 2B の部分＝tools/sec2b_2d.py（sec2b v4：touch fr_b2t_v4・b2 fr_b2r_v3、cfg lyr=v2d）の f2d。
    宵闇（tools/dusk_v35.py）は 2B に掛かっていない：f_w2_dusk2.mkv が f_w2_nodusk.mkv と違うのは 4425〜4530 だけで、そこは v52b で nodusk に替えた。
    → 1080 では宵闇のマスク（dusk_mask_v35）は要らない。
  - 歌詞：ghost＝sec2b v2d final/ghost、text＝lyfall_v57 の s2ab_h3 の計画（tools/v57_cfg/s2ab_h3.json：v61c の「か」の直しを含む）で落とした層。
  - 組み：tools/sec2ab_v35_compose.py と同じ（ghost のにじみ gblur σ7、字の影 σ5）→ fx satsuei+gmap+grain（gmap_op=0.25 glow_thr=240 diff_op=0.18）。
    163.2〜170.3 の bm_fade は 2A の側なので 2B には無い。
1080 では画素の値を K＝H/270 倍（σ7→28、σ5→20）、撮影処理は tools/fx1080.py --base-h 270（粒は 480 の通しと同じ大きさ）。
usage: uv run --with pillow --with numpy python3 tools/r1080/s2b_compose.py <世界 dir（f_%04d、4087＝1）> <ghost dir（f_%04d、4087＝1）> <text dir（f_%04d、141.6＝1）> <出力 dir（F が無いこと）>
  出力：<出力>/comp/c_%05d.png、<出力>/F/f_%05d.png（通しのコマ番号 4087〜4741）。大きさは世界の連番の大きさで決まる（ghost・text も同じ大きさであること）"""
import os, subprocess, sys, time
from struct import unpack
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
FPS = 24; GA, GB = 4087, int(os.environ.get('S2B_GB', 4742)); N = GB - GA; SN_TEXT = GA - round(141.6 * FPS) + 1      # text の 4087 は f_0690
def size(p):
    with open(p, 'rb') as f: h = f.read(24)
    return unpack('>II', h[16:24])

if __name__ == '__main__':
    WD, GD, TD, O = sys.argv[1:5]
    assert not os.path.exists(O + '/F'), O + '/F'
    W, H = size(f'{WD}/f_0001.png'); K = H / 270
    TDX = O + '/text_ext'; os.makedirs(TDX, exist_ok=True); from PIL import Image as _I
    _I.new('RGBA', size(f'{WD}/f_0001.png'), (0, 0, 0, 0)).save(TDX + '/blank.png')
    for i in range(SN_TEXT, SN_TEXT + N):
        src = f'{TD}/f_{i:04d}.png'; os.symlink(os.path.realpath(src) if os.path.exists(src) else os.path.realpath(TDX + '/blank.png'), f'{TDX}/f_{i:04d}.png')
    TD = TDX
    for p in (f'{WD}/f_{N:04d}.png', f'{GD}/f_0001.png', f'{GD}/f_{N:04d}.png', f'{TD}/f_{SN_TEXT:04d}.png', f'{TD}/f_{SN_TEXT + N - 1:04d}.png'):
        assert os.path.exists(p), p; assert size(p) == (W, H), (p, size(p), (W, H))
    LYF = (f"[1:v]format=rgba,setpts=PTS-STARTPTS,split[g][g2];[g2]gblur=sigma={7 * K:g},colorchannelmixer=aa=1.6[gb];"
           f"[2:v]format=rgba,setpts=PTS-STARTPTS,split[l][l2];[l2]colorchannelmixer=rr=0:rg=0:rb=0:gr=0:gg=0:gb=0:br=0:bg=0:bb=0:ra=0:ga=0:ba=0:aa=0.75,lutrgb=r=3:g=4:b=12,gblur=sigma={5 * K:g}[sh];"
           "[w][gb]overlay=format=auto[w1];[w1][g]overlay=format=auto[w2];[w2][sh]overlay=format=auto[w3];[w3][l]overlay=format=auto[v]")
    os.makedirs(O + '/comp', exist_ok=True); t = time.time()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{WD}/f_%04d.png', '-framerate', str(FPS), '-i', f'{GD}/f_%04d.png',
                    '-framerate', str(FPS), '-start_number', str(SN_TEXT), '-i', f'{TD}/f_%04d.png',
                    '-filter_complex', f'[0:v]setpts=PTS-STARTPTS,format=yuv444p[w];' + LYF, '-map', '[v]', '-frames:v', str(N), '-pix_fmt', 'rgb24',
                    '-start_number', str(GA), f'{O}/comp/c_%05d.png'], check=True)
    print('comp', N, 'frames', round(time.time() - t, 1), 's', flush=True); t = time.time()
    os.makedirs(O + '/F')
    subprocess.run(['python3', 'tools/fx1080.py', 'apply', f'{O}/comp/c_%05d.png', f'{O}/F/f_%05d.png', 'satsuei+gmap+grain', '--base-h', '270',
                    '--start', str(GA), '--out-start', str(GA), '--set', 'gmap_op=0.25', '--set', 'glow_thr=240', '--set', 'diff_op=0.18'], check=True)
    print('fx', round(time.time() - t, 1), 's', flush=True)
