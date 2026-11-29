#!/usr/bin/env python3
"""[r1080 11-26] 1080 の通しを、区間ごとの PNG 連番から 1 回の圧縮で組む（mp4 の差し替えの連鎖をやめる。docs/code_review_fable_v51.md §4-2）。
  - 区間は manifest（JSON）に書く：通しのコマ番号 [a, b) と連番の置き場。1920x1080 でない連番は止める（fallback と書いた区間だけ許す）。
  - 1080 がまだ無い区間は、fallback（今の 480 の通し）を拡大して埋める。画の右上に「480 仮」の印を焼く（--no-mark で消す）。
    manifest で "fallback": true の区間と、どの区間にも入らないコマが fallback。--no-fallback なら fallback があるだけで止める（本番用）。
  - 色：RGB → BT.709（limited）で yuv420p にし、bt709 のタグを付ける（docs/research_delivery.md:109〜120）。
  - 圧縮：libx264 -preset slow -crf 16 -x264-params chroma-qp-offset=-10:psy-rd=0（色の小さな星を残す設定。tools/splice_v30.sh・splice_v35.py と同じ）、-g 12 -bf 2 -sc_threshold 0。
  - 音：manifest の audio（既定 assets/kotonoha_master_20261126.wav＝作者の WAV、11-26）を AAC 384k 48kHz。映像の長さ（コマ数/24）に合わせて末尾を無音で埋める。
  - コマは 1 区間ずつ ffmpeg で読み、rawvideo で 1 本の圧縮へ流す（全部をメモリに持たない）。
usage: python3 tools/assemble_1080.py <manifest.json> <out.mp4（無いこと）> [--no-fallback] [--no-mark] [--preset slow] [--check-only]
manifest：
  {"frames": 7498, "audio": "assets/full_20261122.mp3", "fallback": "out/tests/pa_full_v61b_rough.mp4",
   "sections": [{"name": "B", "a": 1716, "b": 2371, "dir": "out/work/r1080/bm/seq/F", "pattern": "f_%05d.png", "first": 1716}, …]}
  first：連番で a のコマに当たる番号（既定 a）。"fallback": true の区間は dir 不要（その区間を fallback で埋めると明示する）。
出力：<out>、<out>.sections.json（どの区間をどこから取ったか、fallback のコマ数）"""
import json, os, struct, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1920, 1080, 24
FONT = os.environ['LM_FONT_LABEL']

def png_size(p):
    with open(p, 'rb') as f: h = f.read(26)
    if h[:8] != b'\x89PNG\r\n\x1a\n' or h[12:16] != b'IHDR': raise ValueError(f'PNG ではない: {p}')
    w, hh = struct.unpack('>II', h[16:24]); return w, hh, h[24], h[25]      # 幅, 高さ, bit depth, color type

def probe(p):
    o = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=width,height,nb_read_frames,r_frame_rate',
                                   '-of', 'json', p], capture_output=True, text=True, check=True).stdout)['streams'][0]
    return o['width'], o['height'], int(o['nb_read_frames']), o['r_frame_rate']

def plan(man, allow_fb):
    N = int(man['frames']); secs = sorted(man['sections'], key=lambda s: s['a']); segs = []; cur = 0; errs = []
    for s in secs:
        a, b = int(s['a']), int(s['b'])
        if a < cur: errs.append(f'区間が重なる: {s["name"]} {a} < {cur}')
        if not (0 <= a < b <= N): errs.append(f'範囲がおかしい: {s["name"]} [{a},{b})')
        if a > cur: segs.append(dict(name=f'(空き {cur}-{a})', a=cur, b=a, fallback=True))
        segs.append(dict(s, a=a, b=b, fallback=bool(s.get('fallback')))); cur = max(cur, b)
    if cur < N: segs.append(dict(name=f'(空き {cur}-{N})', a=cur, b=N, fallback=True))
    for s in segs:      # 1080 の連番：全部のコマがあり、全部 1920x1080 であること
        if s['fallback']: continue
        d = os.path.join(ROOT, s['dir']); pat = s.get('pattern', 'f_%05d.png'); first = int(s.get('first', s['a']))
        bad = []
        for i in range(s['b'] - s['a']):
            p = os.path.join(d, pat % (first + i))
            if not os.path.exists(p): bad.append(f'無い {p}'); continue
            w, h, bd, ct = png_size(p)
            if (w, h) != (W, H): bad.append(f'{w}x{h} {p}')
            elif bd != 8 or ct not in (2, 6): bad.append(f'8bit RGB/RGBA でない (depth {bd}, type {ct}) {p}')
        if bad: errs.append(f'{s["name"]}: 1920x1080 の連番でない／欠け {len(bad)} コマ。例: ' + '; '.join(bad[:3]))
    nfb = sum(s['b'] - s['a'] for s in segs if s['fallback'])
    if nfb and not allow_fb: errs.append(f'fallback のコマが {nfb} ある（--no-fallback）')
    if nfb:
        fb = os.path.join(ROOT, man['fallback']); w, h, n, r = probe(fb)
        if n < N or r != '24/1': errs.append(f'fallback {fb} のコマ数 {n}（要 {N}）／fps {r}')
        man['_fb'] = (fb, w, h)
    return segs, nfb, errs

def decoder(s, man, mark):
    n = s['b'] - s['a']
    if s['fallback']:
        fb, w, h = man['_fb']
        vf = f'trim=start_frame={s["a"]}:end_frame={s["b"]},setpts=PTS-STARTPTS,scale={W}:{H}:flags=lanczos+accurate_rnd+full_chroma_int'
        if mark: vf += f",drawtext=fontfile={FONT}:text='480 仮':x=w-tw-24:y=20:fontsize=30:fontcolor=white@0.85:borderw=2:bordercolor=black@0.6"
        cmd = ['ffmpeg', '-v', 'error', '-i', fb, '-vf', vf]
    else:
        d = os.path.join(ROOT, s['dir']); pat = s.get('pattern', 'f_%05d.png'); first = int(s.get('first', s['a']))
        cmd = ['ffmpeg', '-v', 'error', '-framerate', str(FPS), '-start_number', str(first), '-i', os.path.join(d, pat)]
    return subprocess.Popen(cmd + ['-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)

def main(argv):
    if len(argv) < 2: print(__doc__); sys.exit(1)
    manp, out = argv[0], argv[1]; opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    man = json.load(open(manp)); N = int(man['frames'])
    if os.path.exists(out) and '--check-only' not in argv: sys.exit(f'出力が既にある: {out}')
    segs, nfb, errs = plan(man, '--no-fallback' not in argv)
    for s in segs: print(f"{s['a']:5d}-{s['b']:5d} {'FALLBACK 480' if s['fallback'] else '1080 ' + s['dir']}  {s['name']}")
    if errs: print('止める:\n  ' + '\n  '.join(errs), file=sys.stderr); sys.exit(2)
    print(f'1080 のコマ {N - nfb}／fallback {nfb}', flush=True)
    if '--check-only' in argv: return
    aud = os.path.join(ROOT, man.get('audio', 'assets/kotonoha_master_20261126.wav')); dur = N / FPS
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', aud,
                            '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
                            '-c:v', 'libx264', '-preset', opt('--preset', 'slow'), '-crf', '16', '-profile:v', 'high', '-x264-params', 'chroma-qp-offset=-10:psy-rd=0',
                            '-g', '12', '-bf', '2', '-sc_threshold', '0',
                            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                            '-af', 'apad', '-c:a', 'aac', '-b:a', '384k', '-ar', '48000', '-t', f'{dur:.5f}', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    fsz = W * H * 3; t0 = time.time(); done = 0; log = []
    for s in segs:
        n = s['b'] - s['a']; dec = decoder(s, man, '--no-mark' not in argv); got = 0
        while got < n:
            buf = dec.stdout.read(fsz)
            if len(buf) < fsz: break
            enc.stdin.write(buf); got += 1
        dec.stdout.close(); dec.wait()
        if got != n: enc.stdin.close(); enc.kill(); sys.exit(f'{s["name"]}: コマが足りない {got}/{n}')
        done += n; log.append(dict(name=s['name'], a=s['a'], b=s['b'], src='fallback' if s['fallback'] else s['dir']))
        print(f'  {s["name"]} {n} コマ  累計 {done}/{N}  {time.time() - t0:.0f}s', flush=True)
    enc.stdin.close(); rc = enc.wait()
    if rc: sys.exit(f'圧縮が失敗 rc={rc}')
    json.dump(dict(manifest=manp, fallback_frames=nfb, sections=log, sec=round(time.time() - t0, 1)), open(out + '.sections.json', 'w'), ensure_ascii=False, indent=1)
    print('done', out, f'{time.time() - t0:.0f}s')

if __name__ == '__main__':
    main(sys.argv[1:])
