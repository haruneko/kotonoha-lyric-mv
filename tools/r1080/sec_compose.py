"""[r1080 11-26] 世界の連番＋歌詞の層（ghost・text）＋撮影処理で組む区間（2A・A2）を 1920x1080 の連番にする。
今の通しの組み方と同じで、画素の値だけ高さ/270 で伸ばす（作った高さはどれも 270）：
  - 歌詞の重ね：ghost のにじみ gblur σ7→7K、字の影 σ5→5K（tools/sec2ab_v35_compose.py・a2_v35_compose.py・pa_compose.py の LYF と同じ式）
  - 撮影処理：tools/fx1080.py satsuei+gmap+grain（--base-h 270、区間ごとの --set）
  - Bメロへの色褪せ（tools/bm_fade.py の b1／b2）：画素の値の折れ線なので解像度に関係しない。同じ式を連番に当てる
fx の値（11-26 夜）：tools/fx.py・fx1080.py の --set は直後の 1 つしか読まない。480 の組み（sec2ab_v35_compose・a2_v35_compose・m2_stg_compose）は
  `--set gmap_op=0.25 glow_thr=240 diff_op=0.18` と 1 つの --set に並べていたので、実際に効いていたのは gmap_op=0.25 だけ（glow_thr・diff_op は既定）。
  作者が OK した見えに合わせ、ここでも gmap_op=0.25 だけを渡す（最初の版は 3 つとも渡していて、2A の seq はその見え）。
区間：
  2a：通しの 3410〜4086（142.1〜170.3）。世界 out/work/r1080/s2a/world（f_0001＝142.1）。
      頭の 22 コマ（3410〜3431）：480 の素（f_w2）は間奏1 v9 の山から 0.9 秒の xfade で入り、通し v62i はそれを tools/il1_v61i_join.py で山だけ消して直している。
      間奏1 は作り直し中（1080 も未）なので、1080 では溶かさず 2A の世界をそのまま頭から出す（山は無く、降る字は頭から居る＝v62j の join の向き）。
      旧の溶かしは OLD_XFADE_2A と xfade_world に残した（今は使わない。使うなら SEC に xfade_in=OLD_XFADE_2A を足し、world_links の代わりに呼ぶ）。突き合わせは頭の 22 コマとそれ以降を分けて見る。
      歌詞：text＝out/work/r1080/s2a/text_h3（tools/lyric_fall_up.py で lyfall_v57/lyr2_text_h3 の計画＝v61c の 2B の直しを含む版。2A の字は g3 と同じ）、ghost＝out/work/r1080/s2a/lyr/ghost（141.6＝f_0001）。
      fx：gmap_op=0.25 glow_thr=240 diff_op=0.18。そのあと 163.2〜170.3 を bm_fade b2。
  a2：通しの 1052〜1715（43.82〜71.5）。tools/a2_v35_compose.py（q5：world5＋ghost5＋text の重ね → fx gmap_op=0.25 glow_thr=205）→ tools/a2bm_v35_seg.py
      （64.4〜71.5 を bm_fade b1、71.0 から 0.5 秒で Bメロへ xfade）と同じ。世界は 43.82〜71.0 が out/work/r1080/a2/world（rest_a2 v8、f_0001＝43.82）、
      71.0〜 が out/work/r1080/a2/entry（lab_entry slow、f_0001＝70.6。q5 の bent は _v4_entry を -ss 0.4 で切った物＝f_0011 が 71.0）。
      歌詞：text＝out/work/r1080/a2/text_g（lyric_fall_up で lyfall_v57/q5_text5_g の計画）、ghost＝out/work/r1080/a2/lyr/ghost（43.82＝f_0001、rng_keep 付きで描いた）。
      pulse（87〜94 秒）・暖色（75.88〜）はこの区間に掛からないので省く。溶かしの B 側は out/work/r1080/bm/seq/F の 1704〜1715。
出力：out/work/r1080/<区間>/seq/{comp/c_%05d.png, fx/f_%05d.png, F/f_%05d.png}（通しのコマ番号）、times.json
usage: uv run --with pillow --with numpy python3 tools/r1080/sec_compose.py 2a|a2 [出力 dir（既定 out/work/r1080/<s2a|a2>/seq）]"""
import json, os, subprocess, sys, time
import numpy as np
from PIL import Image
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
FPS = 24; W, H = 1920, 1080; K = H / 270
def tg(t): return round(t * FPS)
LYF = (f"[1:v]format=rgba,setpts=PTS-STARTPTS,split[g][g2];[g2]gblur=sigma={7 * K:g},colorchannelmixer=aa=1.6[gb];"
       f"[2:v]format=rgba,setpts=PTS-STARTPTS,split[l][l2];[l2]colorchannelmixer=rr=0:rg=0:rb=0:gr=0:gg=0:gb=0:br=0:bg=0:bb=0:ra=0:ga=0:ba=0:aa=0.75,lutrgb=r=3:g=4:b=12,gblur=sigma={5 * K:g}[sh];"
       "[w][gb]overlay=format=auto[w1];[w1][g]overlay=format=auto[w2];[w2][sh]overlay=format=auto[w3];[w3][l]overlay=format=auto[v]")
BMF = {'b1': (((9, 10, 30), (17, 19, 42)), ((21, 24, 41), (35, 38, 58))),      # tools/bm_fade.py と同じ値
       'b2': (((11, 12, 30), (18, 21, 43)), ((22, 25, 35), (36, 38, 50)))}
SEC = {
    '2a': dict(a=tg(142.1), b=tg(170.3), world='out/work/r1080/s2a/world', world_first=1, lyr_t0=141.6,
               text='out/work/r1080/s2a/text_h3', ghost='out/work/r1080/s2a/lyr/ghost',
               fx=['gmap_op=0.25'], bm_fade=('b2', 163.2, 170.3)),
    'a2': dict(a=tg(43.82), b=tg(71.5), world='out/work/r1080/a2/world', world_first=1, lyr_t0=43.82,
               world_alt=(tg(71.0), 'out/work/r1080/a2/entry', 11),
               text='out/work/r1080/a2/text_g', ghost='out/work/r1080/a2/lyr/ghost',
               fx=['gmap_op=0.25'], bm_fade=('b1', 64.4, 71.5),
               xfade_out=dict(dir='out/work/r1080/bm/seq/F', start=tg(71.0), dur=0.5)),
}
OLD_XFADE_2A = dict(src='out/tests/pa/v/_raw_il_v9.mp4', start=326, off=0.02, dur=0.9)   # 旧の頭の溶かし（使わない。上の注）

def size(p):
    from struct import unpack
    with open(p, 'rb') as f: h = f.read(24)
    return unpack('>II', h[16:24])

def xfade_world(S, out):
    """世界の頭を、前の区間の画から溶かして入れる（ffmpeg xfade fade と同じ重み）。結果を out/w/w_%05d.png（通しのコマ番号）に"""
    x = S['xfade_in']; a, n = S['a'], S['b'] - S['a']; os.makedirs(out + '/w', exist_ok=True)
    nx = next(i for i in range(n) if (i / FPS - x['off']) / x['dur'] >= 1.0)
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', x['src'], '-vf', f"fps={FPS},trim=start_frame={x['start']}:end_frame={x['start'] + nx},scale={W}:{H}:flags=lanczos+accurate_rnd+full_chroma_int",
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    for i in range(n):
        dst = f'{out}/w/w_{a + i:05d}.png'; src = os.path.realpath(f"{S['world']}/f_{S['world_first'] + i:04d}.png")
        if i < nx:
            A = np.frombuffer(dec.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).astype(np.float32)
            B = np.asarray(Image.open(src).convert('RGB'), np.float32); al = min(1.0, max(0.0, (i / FPS - x['off']) / x['dur']))
            Image.fromarray(np.clip(np.rint(A * (1 - al) + B * al), 0, 255).astype(np.uint8)).save(dst)
        else: os.symlink(src, dst)
    dec.wait(); return nx

def bm_fade(S, d_in, d_out):
    which, ta, tb = S['bm_fade']; P = BMF[which]; v = np.arange(256, dtype=float)
    os.makedirs(d_out, exist_ok=True)
    for g in range(S['a'], S['b']):
        src = f'{d_in}/f_{g:05d}.png'; dst = f'{d_out}/f_{g:05d}.png'
        if not (tg(ta) <= g < tg(tb)): os.symlink(os.path.realpath(src), dst); continue
        x = min(max(g / FPS - ta, 0) / (tb - ta), 1); w = x * x * (3 - 2 * x)
        L = np.stack([np.interp(v, [0, P[0][0][c], P[0][1][c], 255], [0, P[0][0][c] + (P[1][0][c] - P[0][0][c]) * w, P[0][1][c] + (P[1][1][c] - P[0][1][c]) * w, 255]) for c in range(3)])
        f = np.asarray(Image.open(src).convert('RGB'))
        gg = np.stack([L[c][f[..., c]] for c in range(3)], -1)
        m = np.clip((120 - f.astype(float) @ np.array([0.299, 0.587, 0.114])) / 60, 0, 1)[..., None]
        Image.fromarray(np.clip(np.rint(f + (gg - f) * m), 0, 255).astype(np.uint8)).save(dst)

def world_links(S, out):
    """世界の連番を通しのコマ番号のリンクに（world_alt：その g から別の連番へ切り替え）"""
    os.makedirs(out + '/w', exist_ok=True)
    for g in range(S['a'], S['b']):
        alt = S.get('world_alt')
        src = f"{alt[1]}/f_{g - alt[0] + alt[2]:04d}.png" if alt and g >= alt[0] else f"{S['world']}/f_{S['world_first'] + g - S['a']:04d}.png"
        assert os.path.exists(src), src; os.symlink(os.path.realpath(src), f'{out}/w/w_{g:05d}.png')

def xfade_out(S, d_in, d_out):
    """区間の終わりを次の区間の 1080 の連番へ溶かす（ffmpeg xfade fade と同じ重み：i コマ目で次の側が i/(dur*24)）"""
    x = S['xfade_out']; os.makedirs(d_out, exist_ok=True); nx = round(x['dur'] * FPS)
    for g in range(S['a'], S['b']):
        src = f'{d_in}/f_{g:05d}.png'; dst = f'{d_out}/f_{g:05d}.png'
        if not (x['start'] <= g < x['start'] + nx): os.symlink(os.path.realpath(src), dst); continue
        al = (g - x['start']) / nx
        A = np.asarray(Image.open(src).convert('RGB'), np.float32); B = np.asarray(Image.open(f"{x['dir']}/f_{g:05d}.png").convert('RGB'), np.float32)
        Image.fromarray(np.clip(np.rint(A * (1 - al) + B * al), 0, 255).astype(np.uint8)).save(dst)

if __name__ == '__main__':
    name = sys.argv[1]; S = SEC[name]; out = sys.argv[2] if len(sys.argv) > 2 else f'out/work/r1080/{"s2a" if name == "2a" else name}/seq'
    assert not os.path.exists(out + '/F'), out + '/F'
    a, b = S['a'], S['b']; n = b - a; sn = a - tg(S['lyr_t0']) + 1; T = {}
    for d, first in ((S['text'], sn), (S['ghost'], sn)):
        for i in (first, first + n - 1):
            p = f'{d}/f_{i:04d}.png'; assert os.path.exists(p), p; assert size(p) == (W, H), (p, size(p))
    world_links(S, out); assert size(f'{out}/w/w_{a:05d}.png') == (W, H) and size(f'{out}/w/w_{b - 1:05d}.png') == (W, H)
    t = time.time(); os.makedirs(out + '/comp', exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', str(a), '-i', f'{out}/w/w_%05d.png',
                    '-framerate', str(FPS), '-start_number', str(sn), '-i', f"{S['ghost']}/f_%04d.png", '-framerate', str(FPS), '-start_number', str(sn), '-i', f"{S['text']}/f_%04d.png",
                    '-filter_complex', f'[0:v]trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv444p[w];' + LYF, '-map', '[v]', '-frames:v', str(n), '-pix_fmt', 'rgb24',
                    '-start_number', str(a), f'{out}/comp/c_%05d.png'], check=True)
    T['comp'] = dict(frames=n, sec=round(time.time() - t, 1)); print('comp', T['comp'], flush=True)
    stages = ['fx'] + (['bmf'] if S.get('bm_fade') else []) + (['xf'] if S.get('xfade_out') else [])
    dirs = {st: (out + '/F' if st == stages[-1] else f'{out}/{st}') for st in stages}
    t = time.time(); os.makedirs(dirs['fx'])
    subprocess.run(['python3', 'tools/fx1080.py', 'apply', f'{out}/comp/c_%05d.png', f"{dirs['fx']}/f_%05d.png", 'satsuei+gmap+grain', '--base-h', '270',
                    '--start', str(a), '--out-start', str(a)] + sum((['--set', s] for s in S['fx']), []), check=True)
    T['fx'] = dict(frames=n, sec=round(time.time() - t, 1)); print('fx', T['fx'], flush=True)
    if 'bmf' in stages:
        t = time.time(); bm_fade(S, dirs['fx'], dirs['bmf']); T['bm_fade'] = dict(sec=round(time.time() - t, 1)); print('bm_fade', T['bm_fade'], flush=True)
    if 'xf' in stages:
        t = time.time(); xfade_out(S, dirs['bmf' if 'bmf' in stages else 'fx'], dirs['xf']); T['xfade_out'] = dict(sec=round(time.time() - t, 1)); print('xfade_out', T['xfade_out'], flush=True)
    json.dump(T, open(f'{out}/times.json', 'w'), indent=1)
