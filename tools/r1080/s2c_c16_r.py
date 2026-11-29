"""[2S 星座 v1 11-27] tools/r1080/s2_c16_r.py（2S カット 1〜6）に言の葉の星座（tools/r1080/s2_constellation_v1.py）を当てて描く入口。元のファイルは変えない。
s2_c16_r.py の __main__ と同じ順で直しを当て（空の地の持ち上げ・新しい空・tone_patch・slam_patch_r・落ちる字）、その後で端の字の描き（draw_field）を差し替える。
置き方は 960 で決めた記録：今の layout_960.pkl の端の字・声の色の連鎖（FIELD・EVENTS・LIT・SEEDS・INHERIT）だけを言の葉の星座に替えた写し（plan で作る）。
空のかけら（PATCH）・行の置き場・閃光などは今の記録のまま。
usage:
  S2R_SRC=<3D conte> uv run -q --with pillow --with numpy --with scipy python3 tools/r1080/s2c_c16_r.py plan NEW.pkl [REPORT.json]   （K＝1 で）
  S2C_LAYOUT=NEW.pkl S2R_SRC=<3D conte> [S2C_OFF=1] python3 tools/r1080/s2c_c16_r.py OUT F0 F1 | OUT f,f,..    （S2C_OFF=1：差し替えなし＝今と同じ）"""
import json, os, pickle, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/r1080')
LAY0 = ROOT + '/out/work/s2r_c16/layout_960.pkl'
OFF = os.environ.get('S2C_OFF') == '1'
PLAN = len(sys.argv) > 1 and sys.argv[1] == 'plan'
os.environ['S2R_LAYOUT'] = LAY0 if (PLAN or OFF) else os.environ['S2C_LAYOUT']
import s2_c16_r as M      # （__main__ でないので描かない。D・空の写しを sys.modules に入れる）
D = M.D; GC = M.GC
import s2_constellation_v1 as CST

def setup():
    GC.lift_bg(D); M.scale_gc(GC); GC.patch_sky(D.SK, 'c16')
    import sabi2_v19_2d as T19
    T19.tone_patch(D, M.D_PATH); M.slam_patch_r(D, M.D_PATH)
    try: import lyric_fall_2s_hook_r as LFH
    except ImportError: import lyric_fall_2s_hook as LFH
    LFH.install(D)
    if not OFF and not PLAN: D.draw_field = CST.make_draw_field_c16(D); print('LOG s2c const draw_field c16', flush=True)

if __name__ == '__main__':
    src = os.environ.get('S2R_SRC', ROOT + '/out/work/r1080/s2/3d/cs_warp/conte')
    setup()
    if PLAN:
        assert D.K == 1.0
        D.init(src, '/nonexistent')
        rep = CST.build(D)
        d = pickle.load(open(LAY0, 'rb'))
        for k in ('FIELD', 'EVENTS', 'LIT', 'SEEDS', 'INHERIT'): d[k] = getattr(D, k)
        out = sys.argv[2]; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out + '.tmp', 'wb') as fp: pickle.dump(d, fp)
        os.replace(out + '.tmp', out); print('LOG const layout saved', out, flush=True)
        if len(sys.argv) > 3: json.dump(rep, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
        sys.exit()
    out = os.path.abspath(sys.argv[1])
    fs = M.frames(sys.argv[2]) if len(sys.argv) == 3 else list(range(int(sys.argv[2]), int(sys.argv[3]) + 1))
    print('LOG s2c c16', D.W, D.H, 'src', src, 'layout', os.environ['S2R_LAYOUT'], 'off', OFF, 'frames', len(fs), flush=True)
    D.comp(src, out, ','.join(str(f) for f in fs))
