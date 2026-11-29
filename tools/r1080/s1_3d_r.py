"""[r1080 11-26 T03] 1 番サビの人物の層（今の通しの fa_v20b の 3D）を、解像度を替えて todo_1080 の 2・3・5 を入れて描く。
今の fa_v20b の作り（tools/sabi1_brow.py の説明）：
  体 fa_v19＝fa_v15（kpenv_v15.sh、98.8〜128.9）の 49〜408・579〜771 ＋ fa_v18r（kpenv_v17.sh＋KP_V18_GOFF='[0,-0.12,0.05]'、113.8〜120.9）の 409〜578
  眉 s1brow_A（kpenv_v15、物理なし）・s1brow_B（kpenv_v17＋GOFF）を体の上にアルファ 0.5（全カット）
ここでは同じ EXTRA（tools/sabi_face_anim.py の FA_V8 と同じ値）で、眉の層（b_####.png）を同じ回で一緒に描く（cfg brow_layer。眉は前髪越しなので物理の有無で変わらない）。
直し（S1R_FIX=1、既定）：tools/sabi_conte_s1r.py の
  step：体・顔・口を 2 コマ打ち（カットの頭を基準。2S・3S と同じ 2）。物理・カメラは毎コマ
  cam_smooth：カット 1 の 73〜79（99.80 前後の行き過ぎて戻る跳ね）
  lip_mix：母音の替わり目を重ねずに混ぜる・m b p の閉じを滑らかに
usage（環境は source してから。A は kpenv_v15.sh、B は kpenv_v17.sh＋KP_V18_GOFF）:
  python3 tools/r1080/s1_3d_r.py <tag> <A|B> <W> <H>      → out/work/r1080/s1/3d/<tag>/conte/{f,b}_####.png・proj_anim.json
  python3 tools/r1080/s1_3d_r.py merge <A の tag> <B の tag> <出力 dir（新しい名前）>   → 体＋眉 0.5、proj_anim.json（409〜578 は B）"""
import json, os, subprocess, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')
CUT_F = [49, 71, 155, 240, 325, 409, 494, 579, 764]     # 描くカメラの替わるコマ（fa_v20b の proj_anim）＋ 99.70 の切り（71）
F_END = 787
B_FR = (409, 578)

def step_segs(n=2):
    bs = CUT_F + [F_END]
    return [[a, b, n] for a, b in zip(bs, bs[1:])]

def bl(tag, part, W, H):
    import sabi_keypose as KP
    ra = [98.8, 128.9] if part == 'A' else [113.8, 120.9]
    ex = dict(over=KP.over, w=W, h=H, key=(0.30, -0.85, 0.50), key_e=2.5, dim=1.0, rim_dir=(-0.35, 0.85, 0.40), rim_energy=6.0, rim_amount=0.9,
              transparent=True, range=ra, cams=['conte'], per_frame=True, proj=dict(glyph=KP.GLY_PROJ),
              twist_max=float(os.environ.get('KP_TWIST_MAX', '100')), swing_max=float(os.environ.get('KP_SWING_MAX', '40')))
    ex.update(json.loads(os.environ.get('FA_EXTRA', '{}')))
    ex.update(w=W, h=H, range=ra, brow_layer=True, brow_hold=['face', 'body'])
    if os.environ.get('S1R_FIX', '1') == '1':
        ex['step'] = dict(segs=step_segs(int(os.environ.get('S1R_STEP', '2'))))
        ex['cam_smooth'] = [[1, 73, 80]]
        ex['lip_mix'] = dict(mbp_depth=0.45, mbp_pre=0.06, mbp_post=0.08)
    if os.environ.get('S1R_CAMSTEP') == '1':      # 11-26 作者「カメラワークによる変化は二コマになってなくない？」：人物の層はカメラも打って描き、2D で本当のカメラへずらす（tools/r1080/s1_camstep_warp.py）
        m = float(os.environ.get('S1R_OVS', '0.05'))
        ex.update(cam_step=True, overscan=m, w=int(round(W * (1 + 2 * m))), h=int(round(H * (1 + 2 * m))))
    if os.environ.get('S1R_RF'): ex['render_frames'] = [int(x) for x in os.environ['S1R_RF'].split(',')]
    env = dict(os.environ, EXTRA=json.dumps(ex, ensure_ascii=False))
    subprocess.run(['bash', 'tools/r1080/s1_conte_run.sh', tag], env=env, check=True)

def merge(ta, tb, dst):
    from PIL import Image
    A, Bd = f'out/work/r1080/s1/3d/{ta}/conte', f'out/work/r1080/s1/3d/{tb}/conte'
    assert not os.path.exists(dst), dst
    os.makedirs(dst + '/conte')
    pa = json.load(open(A + '/proj_anim.json')); pb = json.load(open(Bd + '/proj_anim.json'))
    for f in range(B_FR[0], B_FR[1] + 1): pa[str(f)] = pb[str(f)]
    json.dump(pa, open(dst + '/conte/proj_anim.json', 'w'), ensure_ascii=False)
    for f in range(49, 772):
        src = Bd if B_FR[0] <= f <= B_FR[1] else A
        im = Image.open(f'{src}/f_{f:04d}.png').convert('RGBA')
        b = Image.open(f'{src}/b_{f:04d}.png').convert('RGBA')
        b.putalpha(b.split()[3].point(lambda v: int(v * 0.5))); im.alpha_composite(b)
        im.save(f'{dst}/conte/f_{f:04d}.png')
    print('merged', dst)

if __name__ == '__main__':
    if sys.argv[1] == 'merge': merge(*sys.argv[2:5])
    else: bl(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
