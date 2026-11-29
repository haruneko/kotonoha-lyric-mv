"""[2S 星座 v7 11-27] tools/r1080/s2c_v6_still.py の v7 版：DRAWER に v7（星座の空、tools/r1080/s2_constellation_v7.py。PLACES は使わない＝-）を足す。
--- 以下 v6 の説明 ---
[2S 星座 v6 11-27] tools/r1080/s2c_v5_still.py の v6 版：DRAWER に v6 を足し、今の声の色の連鎖の走る線（draw_threads、今の記録の EVENTS）も描かない（v4・v5 の見本には今の線が少し残っていた）。
--- 以下 v5 の説明 ---
[2S 星座 v5 11-27] 設計の見本：2S のコマを（端の字を外して）描き、手で置いた星座を v4（平らな字）か v5（札・ふわふわ）で入れる。元のファイルは変えない。
tools/r1080/s2c_v4_still.py と同じ組み立てで、大きさ（1080／960）と複数のコマ（同じカットの中）に対応。
usage: python3 tools/r1080/s2c_v5_still.py RES N0:N1|N,N,.. OUTDIR PLACES.json VARIANT DRAWER    （RES＝1080|960、DRAWER＝v4|v5|none|off、出力 OUTDIR/f_<N>.png）"""
import json, os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
RES, NS, OUTD, PLP, VAR, DRW = sys.argv[1:7]
VAR_KEY = VAR
if RES == '1080':
    os.environ['S2R_W'] = '1920'; os.environ['S2R_H'] = '1080'
    os.environ['S2R_WORDS'] = ROOT + '/out/work/r1080/s2/words'; os.environ['LFH_DIR'] = ROOT + '/out/work/r1080/s2/final_v1/lyfall'
else:
    os.environ['S2R_W'] = '960'; os.environ['S2R_H'] = '540'
WP = ROOT + '/out/work/r1080/s2/3d/cs_warp'
os.environ['S2C_LAYOUT'] = ROOT + '/out/work/s2r_c16/layout_960.pkl'
def frames(a):
    fs = []
    for x in a.split(','): fs += list(range(int(x.split(':')[0]), int(x.split(':')[1]) + 1)) if ':' in x else [int(x)]
    return fs
Ns = frames(NS); os.makedirs(OUTD, exist_ok=True)
PL = json.load(open(PLP)) if PLP != '-' else None
sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import s2_constellation_v4 as C4, s2_constellation_v5 as C5, s2_constellation_v6 as C6, s2_constellation_v7 as C7
def drawer(pl, K):
    if DRW == 'v4': return lambda img, t: C4.draw_places(img, pl, K)
    if DRW == 'v5': return lambda img, t: C5.draw_places(img, pl, t)
    if DRW == 'v6': return lambda img, t: C6.draw_places(img, pl, t)
    return lambda img, t: None
if Ns[0] - 4741 <= 528:
    os.environ['S2R_SRC'] = WP + '/conte'
    if DRW == 'off': os.environ['S2C_OFF'] = '1'
    sys.argv = [sys.argv[0], 'render']
    import s2c_c16_r as Wr
    Wr.OFF = True; Wr.setup(); D = Wr.D
    D.init(os.environ['S2R_SRC'], '/nonexistent')
    if DRW != 'off':
        cn = D.cut_at(D.tf(Ns[0] - 4741)); dr = drawer(PL[str(cn)][VAR] if PL else [], D.K)
        D.draw_field = lambda img, t, cn_, dy=0.0: dr(img, D.teff(t))
        if DRW == 'v7':
            C7.plan_lighting(D)
            D.draw_field = lambda img, t, cn_, dy=0.0: C7.draw(img, D.teff(t), D.S.rec(t), D.SK, D, lambda x, y: D.lyr_fade(cn_, x, y))
        D.draw_threads = lambda *q, **kw: None
    def one(N): D.frame(D.tf(N - 4741)).convert('RGB').save(f'{OUTD}/f_{N}.png'); return N
else:
    os.environ['S2R_SRC7'] = WP + '/conte'; os.environ['S2R_C7TOP'] = WP + '_c7top/conte'
    sys.argv = [sys.argv[0], 'x']
    import s2_c7_r as M
    M.load_plan(ROOT + '/out/work/r1080/s2c7_plan/plan960.pkl'); M.OUT = '/nonexistent'; M.init()
    if DRW != 'off':
        M.SK.GREL.clear(); M.S16.ROWS[:] = [r for r in M.S16.ROWS if r['kind'] == 'b']
        dr = drawer(PL['7'][VAR] if PL else [], M.K)
        M.B.draw_field = lambda img, t: dr(img, M.D.teff(t))
        if DRW == 'v7':
            C7.plan_lighting(M.D); C7.REC_AT[0] = M.D.S.rec
            M.B.draw_field = lambda img, t: C7.draw(img, M.D.teff(t), M.D.S.rec(t), M.SK, M.D, lambda x, y: M.D.lyr_fade(7, x, y))
            # 11-27 作者「左下に消した星座の彩りがのこってて唐突に現れる」：カット 7 の 224.45〜227.0 に画の左下で歌詞の行の塊から生まれて昇る白い粒（D.LMOTE、
            #   sabi2_v15_2d.plan_lyric_motes。今の画では端の字の色の星に紛れていた）。星座の空では端の字が無いので唐突に見える → 外す。「う」の 2 粒（227.46〜）は残す。
            if os.environ.get('S2C7_KEEP_MOTES') != '1': M.D.LMOTE[:] = [r for r in M.D.LMOTE if r['tb'] >= 227.4]
    def one(N): M.B.frame(M.D.tf(N - 4741)).convert('RGB').save(f'{OUTD}/f_{N}.png'); return N
import multiprocessing as mp
with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '6'))) as pool:
    n = sum(1 for _ in pool.imap(one, Ns))
print('LOG v5 frames', n, RES, VAR, DRW, flush=True)
