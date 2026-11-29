"""[r1080 11-26 T08] 2 番サビの人物の 3D（s2v10_A／Ak／C5／C26／B2）を、描いた時の cfg.json のまま解像度だけ替えて描き直す。キュー（rq --slot blender）から呼ぶ。
今の通しの 2S の人物（out/work/sabi_conte/s2v10_on2c＝A＋Ak＋C5＋C26＋B2、カット 7 は B2＝s2v10_on2b_c7top）のコマごとの元（tools/sabi2_v19_assemble.py の重ね）：
  47–105 Ak／106–232 C26／233–274 Ak／275–407 A／408–493 C5／494–575 C26／576–772 B2（上に余白 240＝h 780）
sabi2_v19.build() は描いた後に変わっているので使わず、各 tag の out/work/sabi_conte/<tag>/cfg.json を読んで w・h・top_ext・frame_ranges・out・tools・root だけ替える。
Blender は tools/r1080/sabi_conte_s2v10r.py（top_ext の確かめを幅の 16:9 に直しただけの写し）。flock はしない（キューが枠を持つ）。
口の直し（--cons JSON）：lip_boost[0]・[3]（抗え！・らららら！）の子音の形（cfg cons）を上書き。198.8（ら）・199.05（が）・205.8（が）の 1〜2 コマの閉じを、
  浅く 3 コマに広げる（1S の lip_mix と同じ考え：閉じ切らずに狭める）。Ak だけに効く（カット 1・3 は口が毎コマ）。
環境 S2R_CAMSTEP_OVS＝m（例 0.05）でカメラも 2 コマ打ち＋overscan m（解像度は (1+2m) 倍、top_ext はそのまま元の画素で渡す）。
usage: python3 tools/r1080/s2_3d_r.py <tag> <新しい名前> <W> <H（top_ext を含まない）> <top_ext> '<frame_ranges JSON>' ['<cons JSON>']
  → out/work/r1080/s2/3d/<新しい名前>/conte/{f,b}_####.png・proj_anim.json"""
import json, os, subprocess, sys, time
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT)
tag, name, W, H, TE, FR = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), json.loads(sys.argv[6])
CONS = json.loads(sys.argv[7]) if len(sys.argv) > 7 and sys.argv[7] not in ('', '-') else None
DST = f'out/work/r1080/s2/3d/{name}'; assert not os.path.exists(DST), DST
WT = os.environ['LM_WIN_TEMP_WSL'] + f'/lm_sc/r1080s2_{name}'
LOGD = 'out/work/r1080/s2/3d/logs'; os.makedirs(LOGD, exist_ok=True)
subprocess.run(['rm', '-rf', WT]); os.makedirs(WT)
wp = lambda p: subprocess.check_output(['wslpath', '-w', p]).decode().strip()
cfg = json.load(open(f'out/work/sabi_conte/{tag}/cfg.json', encoding='utf-8'))
cfg.update(w=W, h=H + TE, frame_ranges=FR, tools=wp(ROOT + '/tools'), root=wp(ROOT), out=wp(WT))
OVS = float(os.environ.get('S2R_CAMSTEP_OVS', '0') or 0)
if OVS:      # 11-26 作者「カメラも 2 コマ打ち」：描くカメラを体と同じコマで打ち、画を各辺 OVS 広く描く（2D で本当のカメラへずらす：tools/r1080/s2_camstep_warp.py）
    cfg.update(cam_step=True, overscan=OVS, w=int(round(W * (1 + 2 * OVS))), h=int(round((H + TE) * (1 + 2 * OVS))))
if TE: cfg['top_ext'] = TE
else: cfg.pop('top_ext', None)
if CONS:
    for i in (0, 3):
        for k, v in CONS.items(): cfg['lip_boost'][i][4]['cons'][k].update(v)
json.dump(cfg, open(WT + '/cfg.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(cfg, open(f'{LOGD}/{name}.cfg.json', 'w', encoding='utf-8'), ensure_ascii=False)
B = os.environ['LM_BLENDER']
log = f'{ROOT}/{LOGD}/{name}.log'; t0 = time.time()
with open(log, 'w') as lf:
    rc = subprocess.run([B, '-b', '--python', wp(ROOT + '/tools/r1080/sabi_conte_s2v10r.py'), '--', '@' + wp(WT + '/cfg.json')], cwd='/mnt/c', stdout=lf, stderr=subprocess.STDOUT).returncode
print('rc', rc, 'sec', int(time.time() - t0), flush=True)
subprocess.run(f'grep -E "^LOG (step|top_ext|anim done|end)|Traceback|Error" {log} | cut -c1-400 | head -20', shell=True)
n = len([f for f in os.listdir(WT + '/conte') if f.startswith('f_')]) if os.path.isdir(WT + '/conte') else 0
want = sum(b - a + 1 for a, b in FR)
subprocess.run(['cp', '-r', WT, DST], check=True); subprocess.run(['rm', '-rf', WT])
print('frames', n, 'want', want, flush=True)
assert rc == 0 and n >= want, (rc, n, want)
