"""3S v5 の検査（tools/sabi3_v5_comp.py から呼ぶ）：sheets（0.5 秒の一覧・顔と口の切り抜き）／gaze（黒目の向き）／spikes（動く骨の時系列）／flicker（明るさの跳び・1 コマの飛び出し）。
出力は out/conte/sabi3/v5/。"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import sabi3_v5_comp as CP
W, H, OD = CP.W, CP.H, CP.OD
FONT = CP.FONT
CUTS = [254.0, 261.77, 268.60, 270.88, 272.65, 274.41, 276.18, 280.29, 283.82, 286.80]
BLINK = (261.58, 261.95)
def Fof(t): return int(round(t * 24)) + 1
def comp(F): return Image.open(f'{CP.OUTF}/F_{F}.png').convert('RGB')
def cutno(t):
    n = 0
    for i, c in enumerate(CUTS):
        if t >= c - 1e-6: n = i
    return ['A1', 'A2', 'B1', 'B2', 'B3', 'B3b', 'B4', 'B5', "1A'", "1A'b"][n]

def eyes_vis(r):
    if r is None or 'gaze' not in r: return False
    g = r['gaze']; ins = [CP.inframe(r, k) for k in ('eyeL', 'eyeR')]
    return any(ins) and min(g['face_camL'], g['face_camR']) < 95

def sheets():
    os.makedirs(OD, exist_ok=True)
    fT = ImageFont.truetype(FONT, 11)
    ts = [t for t in [254.1 + 0.5 * i for i in range(74)] + [291.0] if Fof(t) <= CP.F1]
    fs = []
    for t in ts:
        F = Fof(t)
        if BLINK[0] <= CP.tF(F) <= BLINK[1]: F = Fof(BLINK[0] - 0.1)
        fs.append(min(CP.F1, F))
    cols, tw, th = 8, 240, 135
    B = Image.new('RGB', (cols * tw, ((len(fs) + cols - 1) // cols) * (th + 15)), (20, 20, 24)); d = ImageDraw.Draw(B)
    for i, F in enumerate(fs):
        x, y = (i % cols) * tw, (i // cols) * (th + 15); t = CP.tF(F)
        B.paste(comp(F).resize((tw, th), Image.LANCZOS), (x, y)); r = CP.pj(F)
        g = r.get('gaze', {}) if r else {}
        gs = ('目線 %.0f°' % min(g['camL'], g['camR'])) if eyes_vis(r) else '目は画の外'
        d.text((x + 2, y + th), '%.2f %s %s' % (t, cutno(t), gs), font=fT, fill=(220, 220, 226))
    B.save(f'{OD}/contact_0.5s.jpg', quality=88); print('LOG contact', B.size)
    # 顔と口の切り抜き（480 の最終の画から、2.4 倍）。目が画にあれば眉〜顎、なければ口のまわり。何もなければ飛ばす
    ts2 = [254.1 + 0.5 * i for i in range(74)]
    ts2 = [t for t in sorted(set([round(t, 2) for t in ts2] + [round(280.3 + 0.25 * i, 2) for i in range(15)])) if Fof(t) <= CP.F1]
    cs = 150; items = []
    for t in ts2:
        F = Fof(t)
        if BLINK[0] <= CP.tF(F) <= BLINK[1]: continue
        r = CP.pj(F)
        if not r: continue
        im = comp(F)
        if eyes_vis(r):
            L = abs(CP.P2(r, 'chin')[1] - CP.P2(r, 'brow')[1]); cx = (CP.P2(r, 'chin')[0] + CP.P2(r, 'brow')[0]) / 2; cy = (CP.P2(r, 'chin')[1] + CP.P2(r, 'brow')[1]) / 2
            hs = max(14, 0.95 * L); kind = '顔'
        elif CP.inframe(r, 'mouth'):
            m = CP.P2(r, 'mouth'); ch = CP.P2(r, 'chin'); L = max(12, math.dist(m, ch) * 2.2); cx, cy, hs = m[0], m[1] + L * 0.1, L; kind = '口'
        else: continue
        if hs < 10: continue
        crop = im.crop((int(cx - hs), int(cy - hs), int(cx + hs), int(cy + hs))).resize((cs, cs), Image.LANCZOS)
        g = r.get('gaze', {})
        lab = '%.2f %s %s' % (CP.tF(F), cutno(CP.tF(F)), kind) + ((' %.0f°' % min(g['camL'], g['camR'])) if kind == '顔' else '')
        items.append((crop, lab))
    cols = 10
    C = Image.new('RGB', (cols * cs, ((len(items) + cols - 1) // cols) * (cs + 15)), (20, 20, 24)); d = ImageDraw.Draw(C)
    for i, (crop, lab) in enumerate(items):
        x, y = (i % cols) * cs, (i // cols) * (cs + 15); C.paste(crop, (x, y)); d.text((x + 2, y + cs), lab, font=fT, fill=(220, 220, 226))
    C.save(f'{OD}/face_mouth_crops.jpg', quality=90); print('LOG crops', len(items))

def gaze():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    fm.fontManager.addfont(FONT); plt.rcParams['font.family'] = fm.FontProperties(fname=FONT).get_name()
    ts, gl, gr, vis, nk, bad = [], [], [], [], [], []
    for F in range(CP.F0, CP.F1 + 1):
        r = CP.pj(F); t = CP.tF(F)
        if not r or 'gaze' not in r: continue
        g = r['gaze']; v = eyes_vis(r)
        ts.append(t); gl.append(g['camL']); gr.append(g['camR']); vis.append(v); nk.append(g['neck_yaw_vs_chest'])
        if abs(g['neck_yaw_vs_chest']) > 45: bad.append((round(t, 3), 'neck', g['neck_yaw_vs_chest']))
        if BLINK[0] <= t <= BLINK[1]: continue
        if t < 268.6:
            if max(g['camL'], g['camR']) > 5: bad.append((round(t, 3), 'cam>5', g['camL'], g['camR']))
        elif v and min(g['camL'], g['camR']) < 25: bad.append((round(t, 3), 'off<25', g['camL'], g['camR']))
    fig, ax = plt.subplots(figsize=(15, 4.4), dpi=100)
    ax.axvspan(254.0, 268.6, color='#ffd9a0', alpha=0.5, lw=0)
    vt = np.array(ts); vv = np.array(vis)
    for i in range(len(ts)):
        if ts[i] >= 268.6: ax.axvspan(ts[i] - 1 / 48, ts[i] + 1 / 48, color='#b8e0c8' if vv[i] else '#e4e4e4', alpha=0.6, lw=0)
    ax.axvspan(*BLINK, color='#9aa', alpha=0.4, lw=0)
    ax.plot(ts, gl, lw=1, label='左目'); ax.plot(ts, gr, lw=1, label='右目')
    ax.plot(ts, np.abs(nk), lw=0.8, color='#a050a0', ls=':', label='首（胸に対する横の回り、|°|）')
    ax.axhline(5, color='r', ls='--', lw=0.8); ax.axhline(25, color='g', ls='--', lw=0.8); ax.axhline(45, color='#a050a0', ls='--', lw=0.6)
    for x in CUTS[1:]: ax.axvline(x, color='#666', lw=0.6)
    ax.set_xlim(254.0, CP.tF(CP.F1)); ax.set_ylim(0, 120); ax.set_xlabel('曲の秒'); ax.set_ylabel('黒目とカメラの角（°）')
    ax.set_title('3S v5：黒目の向き（毎コマ）。橙＝カメラ目線のねらい（5° 以内）／緑＝目が画にある（25° 以上外す）／灰＝目が画の外か後ろ向き／青灰＝まばたき')
    ax.legend(loc='upper left', fontsize=8); fig.tight_layout(); fig.savefig(f'{OD}/gaze_plot.png')
    # 目の動きの滑らかさ（作者 11-25「目線がいきなり変わるなんて目では起きない」）：目が画にある続きのコマ（同じカット）での黒目の向きの 1 コマの変わり（°）
    jumps = []; prevr = None
    for F in range(CP.F0, CP.F1 + 1):
        r = CP.pj(F); t = CP.tF(F)
        if not r or 'gaze' not in r or not eyes_vis(r) or (BLINK[0] <= t <= BLINK[1]): prevr = None; continue
        if prevr is not None and cutno(t) == cutno(t - 1 / 24):
            d = max(abs(r['gaze']['yawL'] - prevr['gaze']['yawL']), abs(r['gaze']['pitchL'] - prevr['gaze']['pitchL']))
            if d > 2.5: jumps.append((round(t, 3), round(d, 2)))
        prevr = r
    bad += [('eye_jump',) + j for j in jumps]
    rep = dict(n=len(ts), bad=bad, eye_jumps_over_2_5deg_per_frame=jumps, first_half_max=round(max(max(a, b) for t, a, b in zip(ts, gl, gr) if t < 268.6 and not (BLINK[0] <= t <= BLINK[1])), 2),
               second_half_visible_frames=int(sum(1 for t, v in zip(ts, vis) if t >= 268.6 and v)),
               second_half_visible_min=round(min([min(a, b) for t, a, b, v in zip(ts, gl, gr, vis) if t >= 268.6 and v] or [999]), 2) if any(t >= 268.6 for t in ts) else None,
               neck_abs_max=round(max(abs(x) for x in nk), 1))
    json.dump(rep, open(f'{OD}/gaze_check.json', 'w'), ensure_ascii=False, indent=0)
    print('LOG gaze', {k: v for k, v in rep.items() if k != 'bad'}, 'bad', len(bad), bad[:12])

def _group(n):
    if 'rib' in n.lower() or 'リボン' in n: return 'ribbon'
    if 'hair' in n.lower() or '髪' in n: return 'hair'
    if any(k in n for k in ('センター', '上半身', '首', '頭', '腕', 'ひじ', '手首', '中指')): return 'idle/body'
    return 'other_phys'
def spikes():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    fm.fontManager.addfont(FONT); plt.rcParams['font.family'] = fm.FontProperties(fname=FONT).get_name()
    rep = {}; fig, axs = plt.subplots(2, 1, figsize=(15, 6), dpi=100)
    for ji, (job, d) in enumerate((('A', CP.SRC_A), ('B', CP.SRC_B))):
        p = d + '/tracks.json'
        if not os.path.exists(p): continue
        TR = json.load(open(p)); P = np.array(TR['pos'])            # (frames, bones, 3)
        fr = np.array(TR['frames']); ts = (fr + CP.FOFF - 1) / 24
        cont = np.where(np.diff(fr) != 1)[0]
        V = np.linalg.norm(np.diff(P, axis=0), axis=2)               # m/コマ（速さ）
        A = np.linalg.norm(np.diff(P, n=2, axis=0), axis=2)          # m/コマ²（加速の大きさ）
        flags = []; per = {}
        for bi, n in enumerate(TR['names']):
            v = V[:, bi]; a = A[:, bi]
            mu, sd = a.mean(), a.std()
            thr = max(mu + 4 * sd, 0.004)
            for i in np.where(a > thr)[0]:
                flags.append(dict(bone=n, group=_group(n), t=round(float(ts[i + 1]), 3), kind='acc>4σ', acc_mm=round(float(a[i]) * 1000, 2), thr_mm=round(thr * 1000, 2)))
            for i in range(1, len(v) - 1):      # 1 コマの跳び：その 1 コマだけ前後の 3 倍以上速く、3 mm 以上
                if v[i] > 0.003 and v[i] > 3 * max(v[i - 1], v[i + 1], 1e-5):
                    flags.append(dict(bone=n, group=_group(n), t=round(float(ts[i + 1]), 3), kind='1-frame jump', v_mm=round(float(v[i]) * 1000, 2),
                                      nb_mm=[round(float(v[i - 1]) * 1000, 2), round(float(v[i + 1]) * 1000, 2)]))
            per[n] = dict(group=_group(n), v_max_mm=round(float(v.max()) * 1000, 2), v_med_mm=round(float(np.median(v)) * 1000, 3),
                          acc_max_mm=round(float(a.max()) * 1000, 2), acc_mean_mm=round(float(mu) * 1000, 3), acc_sd_mm=round(float(sd) * 1000, 3))
        rep[job] = dict(frames=[int(fr[0]) + CP.FOFF, int(fr[-1]) + CP.FOFF], n_bones=len(TR['names']), gaps=len(cont), n_flags=len(flags),
                        flags=sorted(flags, key=lambda x: -x.get('acc_mm', x.get('v_mm', 0)))[:60], per_bone=per)
        ax = axs[ji]
        for grp, col in (('hair', '#3a7'), ('ribbon', '#c48'), ('other_phys', '#888'), ('idle/body', '#36c')):
            idx = [i for i, n in enumerate(TR['names']) if _group(n) == grp]
            if idx: ax.plot(ts[2:], A[:, idx].max(1) * 1000, lw=0.8, color=col, label=f'{grp}（{len(idx)} 本の最大）')
        for f_ in flags: ax.axvline(f_['t'], color='r', lw=0.4, alpha=0.5)
        ax.set_ylabel('加速の大きさ mm/コマ²'); ax.set_title(f'{job}：動く骨の加速（世界の位置の 2 階差）。赤＝印（4σ 超え／1 コマの跳び）'); ax.legend(fontsize=7, loc='upper right')
    fig.tight_layout(); fig.savefig(f'{OD}/motion_spikes.png')
    json.dump(rep, open(f'{OD}/motion_spikes.json', 'w'), ensure_ascii=False, indent=0)
    for job, r in rep.items(): print('LOG spikes', job, 'flags', r['n_flags'], [(f['bone'], f['t'], f['kind'], f.get('acc_mm', f.get('v_mm'))) for f in r['flags'][:10]])

def flicker():
    L = []; prev = None; rows = []
    Fs = list(range(CP.F0, CP.F1 + 1))
    ims = {}
    def lum(F):
        if F not in ims:
            a = np.asarray(comp(F)).astype(float); ims[F] = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
            ims.pop(F - 3, None)
        return ims[F]
    cutF = {Fof(c) for c in CUTS[1:]} | {Fof(c) + 1 for c in CUTS[1:]} | {CP.FCUT}
    jumps, pops = [], []
    for i in range(1, len(Fs) - 1):
        F = Fs[i]; a0, a1, a2 = lum(F - 1), lum(F), lum(F + 1)
        dm = float(a1.mean() - a0.mean()); fr_ = float(((a1 - a0) > 40).mean())
        if dm >= float(os.environ.get('S5_JUMP', 10)): jumps.append((F, round(CP.tF(F), 3), round(dm, 1), round(fr_, 3), F in cutF))
        m1 = float(np.abs(a1 - a0).mean()); m3 = float(np.abs(a2 - a1).mean()); m2 = float(np.abs(a2 - a0).mean())
        if m1 > 5 and m3 > 5 and m2 < 0.35 * min(m1, m3) and F not in cutF: pops.append((F, round(CP.tF(F), 3), round(m1, 1), round(m3, 1), round(m2, 1)))
        rows.append((round(CP.tF(F), 3), round(float(a1.mean()), 2)))
    # 1 秒の窓ごとの明るくなる跳びの数（切り替えも数える）
    win = []
    for j in jumps:
        n = sum(1 for k in jumps if j[1] <= k[1] < j[1] + 1.0)
        if n > 3: win.append((j[1], n))
    rep = dict(brightening_jumps=jumps, windows_over_3=win, one_frame_pops=pops, mean_luma=rows[::6])
    json.dump(rep, open(f'{OD}/flicker_check.json', 'w'), ensure_ascii=False, indent=0)
    print('LOG flicker jumps', len(jumps), jumps[:20], 'win>3', win[:10], 'pops', len(pops), pops[:10])
