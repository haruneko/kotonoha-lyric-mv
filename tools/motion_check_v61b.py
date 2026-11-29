"""[11-26] 通し v61b の動きの検査（作者 11-24「動いてるパーツの動きを時系列の数値にして変な飛びがないか」の再実行）。検査だけ（何も直さない・描かない）。
tools/motion_spike_check.py（画の測り・人物の層・3D の投影の旗）はそのまま使い、ここでは次を足す：
  proj2  proj_anim.json から カメラ（位置・向き・レンズ）／頭・首・肩・あご（chin−head）／口の開き（mouth−nose, chin−nose）の 1 コマの跳ねを探す。
         体の 2 コマ打ち（位置が 2 コマに 1 回しか変わらない）は旗にしない：位置が変わったコマだけ（キー）に畳んで、キーどうしの
         間隔が 2 でない（1 や 3 以上）・向きが逆戻り・加速度が飛ぶ物だけを旗にする。カメラ・物理・口は毎コマとして測る。
  strips 候補（candidates.json）ごとに通し v61b の前後のコマを並べた接写の帯を out/conte/review_motion_v61b/strips/ に作る（480 の通しから切り出すだけ）。
実行は uv：  uv run -q --with opencv-python-headless --with numpy --with pillow python tools/motion_check_v61b.py proj2|strips
"""
import json, os, subprocess, sys
import numpy as np
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
Z = float(os.environ.get('Z', 6))
OUT = 'out/conte/review_motion_v61b'; MP4 = 'out/tests/pa_full_v61b_rough.mp4'; FPS = 24
SC = 'out/work/sabi_conte'
# (名前, proj_anim.json, 通しの秒のずらし, 通しで使われている連番の範囲 [a,b) 秒)
SETS = [
    ('1S',       f'{SC}/fa_v20b/conte/proj_anim.json',          0.0,     (98.8, 128.9)),
    ('2S_c16',   f'{SC}/s2v10_on2c/conte/proj_anim.json',       98.824,  (197.6, 219.55)),
    ('2S_c7',    f'{SC}/s2v10_on2b_c7top/conte/proj_anim.json', 98.824,  (219.55, 227.7)),
    ('3S_A',     f'{SC}/s3v12_A/conte/proj_anim.json',          155.294, (254.1, 268.65)),
    ('3S_B',     f'{SC}/s3v16_B/conte/proj_anim.json',          155.294, (268.65, 280.3)),
    ('3S_B4v61', f'{SC}/s3v61_B4/conte/proj_anim.json',         155.294, (280.3, 283.3)),
]
BODY = ['head', 'neck', 'shoulderL', 'shoulderR', 'chin', 'nose']

def lyric_of(t):
    L = json.load(open('lyrics.json'))
    best = None
    for l in L:
        if l['t_from'] - 0.6 <= t < l['t_to']:
            best = (l['id'], ''.join(u[0] for u in l['units']).replace('/', ' / ')); 
    return best or ('(歌の外)', '')

def tc(t): m = int(t // 60); return f'{m}:{t - 60 * m:05.2f}'

TOP = []
def zloc(x, win=24, floor=1e-3):
    x = np.asarray(x, float); n = len(x); z = np.zeros(n)
    for i in range(n):
        a, b = max(0, i - win), min(n, i + win + 1)
        w = np.concatenate([x[a:i], x[i + 1:b]])
        if len(w) < 3: continue
        m = np.median(w); mad = np.median(np.abs(w - m)) * 1.4826
        z[i] = (x[i] - m) / max(mad, floor)
    return z

def spike_series(x, seg, name, kind_unit, amin, t, flags, ext=None, z_min=Z):
    """毎コマの系列 x（n×d）の 1 コマの跳ね：e＝|x_i − (x_{i−1}+x_{i+1})/2| が大きく、前後の速さの 1.5 倍以上、かつ局所の z が大きい"""
    x = np.asarray(x, float).reshape(len(x), -1); n = len(x)
    e = np.zeros(n); sp = np.zeros(n)
    for i in range(1, n - 1):
        if seg[i - 1] == seg[i] == seg[i + 1]:
            e[i] = np.linalg.norm(x[i] - (x[i - 1] + x[i + 1]) / 2); sp[i] = np.linalg.norm(x[i + 1] - x[i - 1]) / 2
    z = zloc(e, floor=amin / 6)
    for i in range(2, n - 2):
        if e[i] >= amin and e[i] >= 1.5 * sp[i] and z[i] >= z_min and e[i] >= max(e[i - 1], e[i + 1]):
            TOP.append((round(float(z[i]),1), round(float(e[i]),3), name, round(float(t[i]),2)))
            flags.append(dict(part=name, kind='跳ね', unit=kind_unit, val=round(float(e[i]), 3), z=round(float(z[i]), 1), t=round(float(t[i]), 3), i=i, **(ext or {})))

def key_analysis(X, seg, name, unit, eps, t, flags, ext=None):
    """2 コマ打ちの体：位置が変わったコマ（キー）だけを見る。間隔が 2 でない・逆戻り・キーどうしの加速度が飛ぶ物を旗に"""
    X = np.asarray(X, float).reshape(len(X), -1); n = len(X)
    keys = [0] + [i for i in range(1, n) if seg[i] == seg[i - 1] and np.linalg.norm(X[i] - X[i - 1]) > eps or seg[i] != seg[i - 1]]
    if len(keys) < 8: return
    for a in range(2, len(keys) - 2):
        i0, i1, i2, i3 = keys[a - 1], keys[a], keys[a + 1], keys[a - 2]
        if not (seg[i3] == seg[i0] == seg[i1] == seg[i2]): continue
        v1 = X[i1] - X[i0]; v2 = X[i2] - X[i1]; vp = X[i0] - X[i3]
        d1, d2, dp = i1 - i0, i2 - i1, i0 - i3
        if dp == 2 and d1 == 2 and d2 == 2:
            acc = float(np.linalg.norm(v2 - v1)); accp = float(np.linalg.norm(v1 - vp))
            # 逆戻り：向きが逆で、どちらの動きも小さくない
            n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
            rev = n1 > 0 and n2 > 0 and float(np.dot(v1, v2)) / (n1 * n2) < -0.6 and min(n1, n2) > 3 * eps
            if rev and min(n1, n2) >= unit['amin']:
                flags.append(dict(part=name, kind='キーの逆戻り', unit=unit['u'], val=round(min(n1, n2), 3), z=0, t=round(float(t[i1]), 3), i=i1, **(ext or {})))
        elif (d1 != 2 or d2 != 2) and dp == 2 and (d1 == 1 or d1 >= 4):
            # 規則的な 2 コマ打ちの中の不規則な間隔。動きが大きい時だけ（小さい動きの 1 コマ・長い止めは意図の可能性）
            mv = float(np.linalg.norm(v1))
            if mv >= unit['amin'] * 2:
                flags.append(dict(part=name, kind=f'キー間隔{d1}', unit=unit['u'], val=round(mv, 3), z=0, t=round(float(t[i1]), 3), i=i1, **(ext or {})))

def proj2():
    allf = []
    for name, js, off, (ta, tb) in SETS:
        PA = json.load(open(js)); fs = sorted(int(k) for k in PA)
        t = np.array([PA[str(f)]['t'] + off for f in fs])
        use = np.array([ta <= x < tb for x in t])
        cam = [PA[str(f)].get('cam') or {} for f in fs]
        cut = [c.get('cut') for c in cam]
        def camjump(i):
            a, b = cam[i - 1], cam[i]
            if not (a.get('loc') and b.get('loc')): return False
            return abs(a['lens'] - b['lens']) > 1.0 or float(np.linalg.norm(np.array(a['loc']) - np.array(b['loc']))) > 0.05 or float(np.linalg.norm(np.array(a['fwd']) - np.array(b['fwd']))) > 0.05
        brk = [i for i in range(1, len(fs)) if cut[i] != cut[i - 1] or fs[i] != fs[i - 1] + 1 or camjump(i)]
        seg = np.cumsum([0] + [1 if i in brk else 0 for i in range(1, len(fs))])
        brk2 = [i for i in range(1, len(fs)) if cut[i] != cut[i - 1] or fs[i] != fs[i - 1] + 1]      # カメラ用：位置が大きく動いても切らない（速い寄りの途中の跳ねを見る）
        segc = np.cumsum([0] + [1 if i in brk2 else 0 for i in range(1, len(fs))])
        fl = []
        # カメラ
        if all(c.get('loc') for c in cam):
            loc = np.array([c['loc'] for c in cam]) * 1000; fwd = np.array([c['fwd'] for c in cam]); lens = np.array([c['lens'] for c in cam])
            ang = np.degrees(np.arccos(np.clip(np.sum(fwd[1:] * fwd[:-1], 1), -1, 1))); angc = np.concatenate([[0], np.cumsum(ang)])
            spike_series(loc, segc, 'cam位置', 'mm', 1.0, t, fl, z_min=Z)
            spike_series(angc[:, None], segc, 'cam向き', '度', 0.05, t, fl, z_min=Z)
            spike_series(lens[:, None], segc, 'camレンズ', 'mm', 0.2, t, fl, z_min=Z)
        # 口の開き（画の px と 3D の mm）
        def pt(p, k): return np.array([PA[str(f)][p][k] for f in fs], float)
        if 'mouth' in PA[str(fs[0])] and 'nose' in PA[str(fs[0])]:
            for a, b in (('mouth', 'nose'), ('chin', 'nose'), ('chin', 'mouth')):
                d3 = np.linalg.norm(pt(a, 'rel') - pt(b, 'rel'), axis=1) * 1000
                duv = np.linalg.norm((pt(a, 'uv')[:, :2] - pt(b, 'uv')[:, :2]) * np.array([480, 270]), axis=1)
                ext = dict(src=name)
                spike_series(d3[:, None], seg, f'口 {a}-{b}(3D)', 'mm', 0.8, t, fl, ext, z_min=Z)
                spike_series(duv[:, None], seg, f'口 {a}-{b}(画)', 'px', 0.8, t, fl, ext, z_min=Z)
        # 頭・首・肩・あご（体の 2 コマ打ち）。3D の mm でキーを畳む
        for p in BODY:
            if p not in PA[str(fs[0])]: continue
            X = pt(p, 'rel') * 1000
            key_analysis(X, seg, p, dict(u='mm', amin=3.0), 0.05, t, fl, dict(src=name))
            # 物理（毎コマ）の部分は髪の先 headtail
        if 'headtail' in PA[str(fs[0])]:
            X = pt('headtail', 'rel') * 1000
            spike_series(X, seg, '髪の先 headtail(3D)', 'mm', 4.0, t, fl, dict(src=name), z_min=Z)
        for f in fl: f['src'] = name; f['sec_frame'] = fs[f['i']]
        fl = [f for f in fl if use[f['i']]]
        # 同じ時刻の旗をまとめる
        fl.sort(key=lambda f: f['t']); merged = []
        for f in fl:
            g = next((g for g in merged[-8:] if abs(g['t'] - f['t']) <= 0.09), None)
            if g: g['parts'].append(f"{f['part']}:{f['kind']}{f['val']}{f['unit']}")
            else: merged.append(dict(src=name, t=f['t'], frame=f['sec_frame'], parts=[f"{f['part']}:{f['kind']}{f['val']}{f['unit']}"]))
        print(f'{name}: 使う範囲のコマ {int(use.sum())}、旗 {len(merged)}（カットの境 {len(brk)}）')
        allf += merged
    for g in allf: g['lyric'] = lyric_of(g['t'])[0]; g['tc'] = tc(g['t'])
    json.dump(allf, open(f'{OUT}/proj2_flags.json', 'w'), ensure_ascii=False, indent=1)
    for g in allf: print(g['tc'], g['src'], g['lyric'], '; '.join(g['parts'][:5]))


def mouth_patch():
    """口の開閉（画）：人物の層の PNG で、口の点（proj_anim の mouth uv）のまわりの小さな窓の明るさ・形の 1 コマの跳ね。
    pop＝min(|I_t−I_{t−1}|, |I_t−I_{t+1}|) − |I_{t+1}−I_{t−1}|（t だけが前後と違う）。体のコマ打ちで口も 2 コマ保持なら、保持のペアごと見る。"""
    import cv2
    DIRS = {'1S': f'{SC}/fa_v20b/conte', '2S_c16': f'{SC}/s2v10_on2c/conte', '2S_c7': f'{SC}/s2v10_on2b_c7top/conte',
            '3S_A': f'{SC}/s3v12_A/conte', '3S_B': f'{SC}/s3v16_B/conte', '3S_B4v61': f'{SC}/s3v61_B4/conte'}
    res = []
    for name, js, off, (ta, tb) in SETS:
        d = DIRS[name]; PA = json.load(open(js)); fs = sorted(int(k) for k in PA if ta <= PA[k]['t'] + off < tb)
        P = []; T = []; ok = []
        for f in fs:
            im = cv2.imread(f'{d}/f_{f:04d}.png', cv2.IMREAD_UNCHANGED)
            if im is None: P.append(None); T.append(PA[str(f)]['t'] + off); ok.append(False); continue
            if im.shape[0] > 540: im = im[-540:]
            H, W = im.shape[:2]; u, v, w = PA[str(f)]['mouth']['uv']
            cx, cy = int(u * W), int(v * H); r = int(0.10 * W)
            seen = 0 <= u <= 1 and 0 <= v <= 1 and w > 0 and im.shape[2] == 4
            if not seen: P.append(None); T.append(PA[str(f)]['t'] + off); ok.append(False); continue
            x0, y0 = max(0, cx - r), max(0, cy - r // 2 * 1); x1, y1 = min(W, cx + r), min(H, cy + r)
            g = cv2.cvtColor(im[y0:y1, x0:x1, :3], cv2.COLOR_BGR2GRAY).astype(np.float32) * (im[y0:y1, x0:x1, 3].astype(np.float32) / 255)
            g = cv2.resize(g, (48, 40), interpolation=cv2.INTER_AREA); P.append(g); T.append(PA[str(f)]['t'] + off); ok.append(True)
        n = len(fs); pop = np.zeros(n); d02 = np.zeros(n); d01 = np.zeros(n)
        for i in range(1, n - 1):
            if ok[i - 1] and ok[i] and ok[i + 1] and fs[i + 1] - fs[i - 1] == 2:
                a = float(np.abs(P[i] - P[i - 1]).mean()); b = float(np.abs(P[i] - P[i + 1]).mean()); c = float(np.abs(P[i + 1] - P[i - 1]).mean())
                pop[i] = min(a, b) - c; d01[i] = a; d02[i] = c
        z = zloc(pop, floor=0.4)
        for i in range(2, n - 2):
            if pop[i] >= 1.2 and z[i] >= 5:
                res.append(dict(src=name, t=round(T[i], 3), frame=fs[i], pop=round(float(pop[i]), 2), z=round(float(z[i]), 1), d_prev=round(float(d01[i]), 2), d_skip=round(float(d02[i]), 2)))
        print(name, n, 'コマ、口の旗', len([r_ for r_ in res if r_['src'] == name]))
    for r_ in res: r_['lyric'] = lyric_of(r_['t'])[0]; r_['tc'] = tc(r_['t'])
    json.dump(res, open(f'{OUT}/mouth_flags.json', 'w'), ensure_ascii=False, indent=1)
    for r_ in res: print(r_['tc'], r_['src'], r_['lyric'], r_['pop'], r_['z'])

def strips(cands, half=4, crop=None):
    """cands: [{id, t, box:[x0,y0,x1,y1] (480×270), scale}] → strips/<id>.png（t−half..t+half の 2 段）"""
    from PIL import Image, ImageDraw
    os.makedirs(f'{OUT}/strips', exist_ok=True)
    for c in cands:
        f0 = int(round(c['t'] * FPS)) - half; n = 2 * half + 1
        p = subprocess.run(['ffmpeg', '-v', 'error', '-i', MP4, '-vf', f'select=between(n\\,{f0}\\,{f0 + n - 1}),scale=480:270', '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE).stdout
        fr = np.frombuffer(p, np.uint8).reshape(-1, 270, 480, 3)
        x0, y0, x1, y1 = c.get('box', [0, 0, 480, 270]); sc = c.get('scale', 2)
        tiles = []
        for k, im in enumerate(fr):
            tl = Image.fromarray(im[y0:y1, x0:x1]).resize((int((x1 - x0) * sc), int((y1 - y0) * sc)), Image.LANCZOS)
            d = ImageDraw.Draw(tl); d.rectangle([0, 0, 96, 14], fill=(0, 0, 0)); d.text((2, 1), f'f{f0 + k} {((f0 + k) / FPS):.2f}s', fill=(255, 255, 0))
            tiles.append(tl)
        w, h = tiles[0].size; cols = 5; rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * w, rows * h))
        for k, tl in enumerate(tiles): sheet.paste(tl, ((k % cols) * w, (k // cols) * h))
        sheet.save(f'{OUT}/strips/{c["id"]}.png'); print('strip', c['id'], sheet.size)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'proj2': proj2()
    elif a[0] == 'mouth': mouth_patch()
    elif a[0] == 'strips': strips(json.load(open(a[1])))
