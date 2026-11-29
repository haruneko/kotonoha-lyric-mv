"""[r1080 11-26 T12] 1A′ 後半のちらつきの検査：新しい連番（f_%05d.png）と 480 の F8（F_<i>.png）を 480x270 で比べる。
コマ間の差（前のコマとの平均の差）と明るさの段を、新・旧で並べ、新だけ跳ねるコマ（新の差 > 旧の差×1.5＋1.0、または明るさの段が旧より 1.5 以上大きい）を挙げる。
終わり（7497）が黒か（最大値）も見る。
usage: uv run --with pillow --with numpy python3 tools/r1080/a1r_flicker.py <新 dir> <F8 dir> <出力の頭（.json）> [i0 i1]"""
import json, sys
import numpy as np
from PIL import Image
N, R, O = sys.argv[1:4]
I0, I1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (6812, 7497)
def ld(p):
    im = Image.open(p).convert('RGB')
    return np.asarray(im.resize((480, 270), Image.LANCZOS) if im.size != (480, 270) else im).astype(np.float32)
pn = pr = None; rows = []; bad = []
for i in range(I0, I1 + 1):
    n = ld(f'{N}/f_{i:05d}.png'); r = ld(f'{R}/F_{i}.png')
    row = dict(i=i, t=round((i - 1) / 24, 3), L_new=round(float(n.mean()), 2), L_ref=round(float(r.mean()), 2))
    if pn is not None:
        dn = float(np.abs(n - pn).mean()); dr = float(np.abs(r - pr).mean())
        sn = row['L_new'] - rows[-1]['L_new']; sr = row['L_ref'] - rows[-1]['L_ref']
        row.update(d_new=round(dn, 2), d_ref=round(dr, 2), step_new=round(sn, 2), step_ref=round(sr, 2))
        if dn > dr * 1.5 + 1.0 or abs(sn - sr) > 1.5: bad.append(row)
    rows.append(row); pn, pr = n, r
last = np.asarray(Image.open(f'{N}/f_{I1:05d}.png').convert('RGB'))
res = dict(frames=len(rows), flagged=bad, end_max=int(last.max()), end_mean=round(float(last.mean()), 3),
           max_d_new=max(r.get('d_new', 0) for r in rows), max_d_ref=max(r.get('d_ref', 0) for r in rows), rows=rows)
json.dump(res, open(O + '.json', 'w'), ensure_ascii=False, indent=0)
print('frames', len(rows), 'flagged', len(bad), [b['i'] for b in bad][:20], 'end_max', res['end_max'], 'max_d new/ref', res['max_d_new'], res['max_d_ref'])
