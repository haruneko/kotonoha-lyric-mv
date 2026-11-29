#!/usr/bin/env python3
"""[r1080 11-26] tools/fx.py を 1080 の本番で使うための包み（fx.py 自体は変えない）。
fx.py のぼかし・にじみは高さ/1080 で伸びるので、そのまま 1080 でも同じ見えになる。例外は粒（grain：noise c0s=7 を画素ごと）で、
480 で作った区間を 1080 で描くと粒が 1/4 の細かさになる（docs/code_review_fable_v51.md §4-3）。
ここでは grain を「base_h の高さの画で 1 画素の粒」として作り直す：base_h の大きさで粒を作り、bicubic で今の大きさへ伸ばして輝度に足す。
  ＝ 480 の通しで見えていた粒を 1080 に拡大したのと同じ粒（強さ・時間の変わり方 c0f=t+u は同じ）。base_h=H なら fx.py の grain と同じ。
usage:
  python3 tools/fx1080.py apply <in> <out> <chain> [--base-h 270] [--start N] [--out-start M] [--set key=val ...]
    in／out：連番（%05d など）または動画。連番の頭の番号は --start（入力）・--out-start（出力、既定 1）。
    --base-h：その区間の見えを決めた作業の高さ（A・B・2A/2B・間奏・3S は 270、A1・題字・1A′ は 360、1S・2S は 540）。
例（Bメロ）：python3 tools/fx1080.py apply comp/c_%05d.png fx/f_%05d.png satsuei+gmap+grain --base-h 270 --set gmap_op=0.25 glow_thr=240 diff_op=0.18
"""
import os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx

BASE_H = [None]

def f_grain_scaled(c, a):
    """粒を base_h の画素の大きさで作る（毎コマ変わる輝度の粒）"""
    bh = BASE_H[0]
    if not bh or c.H <= bh * 1.01: return fx.f_grain(c, a)
    s = c.H / float(bh); gw = max(16, int(round(c.W / s / 2)) * 2); gh = max(16, int(round(c.H / s / 2)) * 2)
    n, x, o = c.lab(), c.lab(), c.lab()
    return (f'color=c=black:s={gw}x{gh}:r=24:d={c.dur + 1:.3f},format=yuv444p,lutyuv=y=128:u=128:v=128,noise=c0s={fx.P["grain"]}:c0f=t+u,'
            f'scale={c.W}:{c.H}:flags=bicubic,format=yuv444p[{n}];'
            f'[{a}]format=yuv444p[{x}];[{x}][{n}]blend=c0_expr=\'A+B-128\':c1_expr=\'A\':c2_expr=\'A\':shortest=1,format=gbrp[{o}];'), o

fx.PRESETS['grain'] = f_grain_scaled

def apply(inp, out, chain, start=None, out_start=1):
    W, H, dur, video = fx.probe(inp)
    c, g = fx.build(chain, W, H, dur, video)
    cmd = ['ffmpeg', '-v', 'error', '-y']
    if '%' in inp: cmd += ['-framerate', '24'] + (['-start_number', str(start)] if start is not None else [])
    cmd += ['-i', inp]
    for p in c.inputs:
        cmd += (['-loop', '1', '-t', '%.3f' % (dur + 1), '-framerate', '24'] if video else []) + ['-i', p]
    cmd += ['-filter_complex', g, '-map', '[out]']
    if out.lower().endswith(('.mp4', '.mkv')):
        cmd += (['-c:v', 'ffv1', '-pix_fmt', 'bgr0'] if out.lower().endswith('.mkv') else ['-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p']) + ['-r', '24']
    else:
        cmd += ['-pix_fmt', 'rgb24'] + (['-start_number', str(out_start)] if '%' in out else ['-frames:v', '1'])
    r = subprocess.run(cmd + [out])
    if r.returncode: print('FILTER:', g, file=sys.stderr); sys.exit(r.returncode)

def main(argv):
    if not argv or argv[0] != 'apply': print(__doc__); return
    def opt(k, d=None):
        return argv[argv.index(k) + 1] if k in argv else d
    for s in [argv[i + 1] for i, x in enumerate(argv) if x == '--set']:
        k, v = s.split('=', 1); fx.P[k] = type(fx.P[k])(v) if not isinstance(fx.P[k], str) else v
    bh = opt('--base-h'); BASE_H[0] = int(bh) if bh else None
    st = opt('--start'); apply(argv[1], argv[2], argv[3], int(st) if st is not None else None, int(opt('--out-start', 1)))

if __name__ == '__main__':
    main(sys.argv[1:])
