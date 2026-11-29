"""[r1080 11-26] Bメロ（通しの 71.0〜98.8＝コマ 1704〜2370）を 1920x1080 の連番で組む。今の通しの Bメロ（tools/v58_rebuild.sh a2bm：
tools/m2_stg_compose.py touchfl14 talk3v17b nodclaspp16、STG_LYMAP lyfuwa2/4t→lyv58b*、撮影処理 satsuei+gmap+grain glow_thr=240 diff_op=0.18 gmap_op=0.25）と同じ組み方で、
画素で書いた値だけ倍率 K＝高さ/270 で伸ばす：
  - 歌詞の彩り（ghost）のにじみ gblur sigma 7 → 7K、字の影 sigma 5 → 5K（m2_stg_compose.py の LYF）
  - うなずき・握る手の手前の箔（rise_v16 の front）は元が 960 で描いて 480 へ縮めていた → 1080 で描いた層をそのまま重ねる（琥珀寄せ rr=1.0:gg=0.72:bb=0.38 は同じ）
  - 撮影処理は tools/fx1080.py（ぼかしは fx.py のまま高さで伸びる。粒は base_h=270 の大きさ）
  - らららららら残像（tmix 3 コマ、77.6 秒＋4〜12 コマ）は同じ
歌詞の text 層：out/work/r1080/bm/bm_text_gk（素は out/work/r1080/bm/bm_src_textk＝lyfuwa4t_1080k（832〜1088）と lyfuwa2_1080k のリンク。tools/lyric_fall_up.py で 480 の計画 out/work/lyfall_v57/bm_text_g を当てた物）、握る手は out/work/r1080/bm/bm3c_text（lyfall_v35/bm3c_text の計画）
出力：<out>/comp/c_%05d.png（撮影処理の前）、<out>/F/f_%05d.png（通しのコマ番号。assemble_1080 の素）、<out>/times.json
usage: python3 tools/r1080/bm_compose.py [out dir（既定 out/work/r1080/bm/seq）] [parts…（touch talk nod clasp fx。既定 全部）]"""
import json, os, subprocess, sys, time
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
FPS = 24; W, H = 1920, 1080; K = H / 270
M = 'out/work/m2s/'; R = 'out/work/r1080/bm/'
def tg(t): return round(t * FPS)
G0 = tg(43.82)      # 歌詞の層の f_0001
PRE = 144
CM = 'colorchannelmixer=rr=1.0:gg=0.72:bb=0.38'
# (名前, 世界の連番, 手前の箔の層 or None, 頭の g, 終わりの g, text 層, ghost 層, 残像の区間 [ga, gb] or None)
BT = os.environ.get('BM_TEXT', R + 'bm_text_gk')   # 11-26 夜：bm_text_h2k（v61c の「場」の直し＝bm_h2 の計画）を渡す
PARTS = [
    ('touch', M + 'fr_touch14_1080', None, tg(71.0), tg(78.5), BT, M + 'lyfuwa2_1080k_ghost', (tg(77.6) + 4, tg(77.6) + 12)),
    ('talk', M + 'fr_talk3v17b_1080', None, tg(78.5), tg(89.1), BT, M + 'lyfuwa4t_1080k_ghost', None),
    ('nod', M + 'fr_nod16_1080', M + 'fr_rise_v16n_fr_1080', tg(89.1), tg(94.4), BT, M + 'lyfuwa2_1080k_ghost', None),
    ('clasp', M + 'fr_claspp16_1080', M + 'fr_rise_v16_fr_1080', tg(94.4), tg(98.8), R + 'bm3c_text', M + 'lyfuwa3c_1080k_ghost', None),
]
LYF = (f"[1:v]format=rgba,setpts=PTS-STARTPTS,split[g][g2];[g2]gblur=sigma={7 * K:g},colorchannelmixer=aa=1.6[gb];"
       f"[2:v]format=rgba,setpts=PTS-STARTPTS,split[l][l2];[l2]colorchannelmixer=rr=0:rg=0:rb=0:gr=0:gg=0:gb=0:br=0:bg=0:bb=0:ra=0:ga=0:ba=0:aa=0.75,lutrgb=r=3:g=4:b=12,gblur=sigma={5 * K:g}[sh];"
       "[w][gb]overlay=format=auto[w1];[w1][g]overlay=format=auto[w2];[w2][sh]overlay=format=auto[w3];[w3][l]overlay=format=auto")

def size(p):
    from struct import unpack
    with open(p, 'rb') as f: h = f.read(24)
    return unpack('>II', h[16:24])

def part(name, wd, front, a, b, txt, gh, ghost, out):
    n = b - a; sn = a - G0 + 1
    for d, first in ((wd, PRE + 1), (txt, sn), (gh, sn)) + (((front, PRE + 1),) if front else ()):
        for i in (first, first + n - 1):
            p = f'{d}/f_{i:04d}.png'; assert os.path.exists(p), p; assert size(p) == (W, H), (p, size(p))
    ins = ['-framerate', str(FPS), '-start_number', str(PRE + 1), '-i', f'{wd}/f_%04d.png',
           '-framerate', str(FPS), '-start_number', str(sn), '-i', f'{gh}/f_%04d.png', '-framerate', str(FPS), '-start_number', str(sn), '-i', f'{txt}/f_%04d.png']
    if front:
        ins += ['-framerate', str(FPS), '-start_number', str(PRE + 1), '-i', f'{front}/f_%04d.png']
        fc = f'[0:v]trim=end_frame={n},setpts=PTS-STARTPTS,format=rgba[w0];[3:v]trim=end_frame={n},setpts=PTS-STARTPTS,format=rgba,{CM}[fr];[w0][fr]overlay=format=auto,format=yuv444p[w];'
    else:
        fc = f'[0:v]trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv444p[w];'
    fc += LYF
    if ghost:
        ga, gb = ghost[0] - a, ghost[1] - a
        fc += f"[v0];[v0]split[wa][wb];[wb]tmix=frames=3:weights='0.25 0.45 1'[wt];[wa][wt]overlay=enable='between(n,{ga},{gb})'[v]"
    else: fc += '[v]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[v]', '-frames:v', str(n), '-pix_fmt', 'rgb24',
                    '-start_number', str(a), f'{out}/comp/c_%05d.png'], check=True)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else R + 'seq'; only = sys.argv[2:]
    assert not os.path.exists(out + '/F'), out + '/F'
    os.makedirs(out + '/comp', exist_ok=True); T = {}
    for p in PARTS:
        if only and p[0] not in only: continue
        t = time.time(); part(*p, out); T[p[0]] = dict(frames=p[4] - p[3], sec=round(time.time() - t, 1)); print('comp', p[0], T[p[0]], flush=True)
    a, b = PARTS[0][3], PARTS[-1][4]
    if not only or 'fx' in only:
        t = time.time(); os.makedirs(out + '/F')
        subprocess.run(['python3', 'tools/fx1080.py', 'apply', f'{out}/comp/c_%05d.png', f'{out}/F/f_%05d.png', 'satsuei+gmap+grain', '--base-h', '270',
                        '--start', str(a), '--out-start', str(a), '--set', 'gmap_op=0.25'], check=True)   # --set は直後の 1 つだけ効く（fx.py）。480 でも効いていたのは gmap_op だけ＝同じ見え
        T['fx'] = dict(frames=b - a, sec=round(time.time() - t, 1)); print('fx', T['fx'], flush=True)
    tp = f'{out}/times.json'; T0 = json.load(open(tp)) if os.path.exists(tp) else {}; T0.update(T); json.dump(T0, open(tp, 'w'), indent=1)
