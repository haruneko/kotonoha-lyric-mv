"""[r1080 11-26] 1080 の区間の連番を 480 に縮め、今の 480 の素（動画）と同じコマで比べる。
usage: uv run --with pillow --with numpy python3 tools/r1080/parity.py <連番 dir（f_%05d.png、通しのコマ番号）> <g_a> <g_b（含まない）> <参照の動画> <参照の頭の g> <出力の頭（.json と _sheet.png を作る）> [見本のコマ g,…]
  [11-26] trim の後に setpts を入れた（入れないと rawvideo の出力が頭のコマの複製で埋まり、参照がずっと同じコマになっていた）。読み終えたら ffmpeg を止める。
  コマごとに 480x270 の RGB の平均の差（0〜255）と、差が 24 を超える画素の割合を出す。見本のコマは 左：今の 480／中：1080 を縮めた物／右：差×4 を縦に並べる。"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
d, ga, gb, ref, r0, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6]
samp = [int(x) for x in sys.argv[7].split(',')] if len(sys.argv) > 7 else []
W, H = 480, 270; n = gb - ga
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', ref, '-vf', f'trim=start_frame={ga - r0}:end_frame={gb - r0},setpts=PTS-STARTPTS,scale={W}:{H}:flags=bicubic+accurate_rnd+full_chroma_int', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
res = []; tiles = []
try: font = ImageFont.truetype(os.environ['LM_FONT_LABEL'], 14)
except Exception: font = None
for i in range(n):
    g = ga + i
    r = np.frombuffer(dec.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3)
    im = Image.open(f'{d}/f_{g:05d}.png').convert('RGB')
    a = np.asarray(im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im)
    df = np.abs(a.astype(int) - r.astype(int))
    res.append(dict(g=g, t=round(g / 24, 3), mean=round(float(df.mean()), 2), p24=round(float((df.max(2) > 24).mean() * 100), 2),
                    meanL_ref=round(float(r.mean()), 1), meanL_new=round(float(a.mean()), 1)))
    if g in samp:
        col = Image.new('RGB', (W * 3, H), 'black'); col.paste(Image.fromarray(r), (0, 0)); col.paste(Image.fromarray(a), (W, 0))
        col.paste(Image.fromarray(np.clip(df * 4, 0, 255).astype(np.uint8)), (W * 2, 0))
        dr = ImageDraw.Draw(col)
        for k, s in enumerate((f'480 今  g{g} {g / 24:.2f}s', '1080→480', f'差×4 平均{df.mean():.1f}')):
            dr.text((W * k + 6, 4), s, fill='white', font=font, stroke_width=2, stroke_fill='black')
        tiles.append(col)
dec.stdout.close(); dec.terminate(); dec.wait()
m = np.array([x['mean'] for x in res]); p = np.array([x['p24'] for x in res])
summ = dict(frames=n, mean_diff=round(float(m.mean()), 2), median=round(float(np.median(m)), 2), max=round(float(m.max()), 2), max_g=res[int(m.argmax())]['g'],
            p24_mean=round(float(p.mean()), 2), worst10=sorted(res, key=lambda x: -x['mean'])[:10])
json.dump(dict(summary=summ, frames=res), open(outp + '.json', 'w'), ensure_ascii=False, indent=0)
print(json.dumps({k: v for k, v in summ.items() if k != 'worst10'}, ensure_ascii=False))
print('worst', [(x['g'], x['mean']) for x in summ['worst10']])
if tiles:
    sh = Image.new('RGB', (W * 3, H * len(tiles))); [sh.paste(t, (0, H * k)) for k, t in enumerate(tiles)]; sh.save(outp + '_sheet.png')
