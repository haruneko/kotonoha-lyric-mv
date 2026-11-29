"""[v19 11-25] 2S の 2D（今の 2D のまま、3D の連番だけ差し替える）。
  カット 1〜6（2S の f1〜528）：tools/sabi2_v8_2d.py の comp（s2v9c と同じ 2D）
  カット 7（f529〜723）：tools/sabi2_v18_2d.py（v15b／v16／v17／v18 の重ね）。人物はカット 7 の余白つきの 3D（V12D_OS）から切り出す
v18 の __main__ は 3D の元を s2v9c に決め打ちしているので、ここで元を渡して同じ描き方で回す（v18 のファイルは触らない）。
人物の色（作者 11-25、docs/rules_global.md L-x）：2S 全体（キメのカット 1・3 も）に 1S の宵闇の色 (0.66, 0.70, 0.84) を掛け、カット 5〜 の +0.07 の明るみはやめる。
  キメは掛けるだけ（2D のリムは今までどおり足さない）。V19_TONE=0 で今までの色（検査用）。
  uv run --with pillow --with numpy --with scipy python3 tools/sabi2_v19_2d.py c16 SRC_TAG OUT_DIR [F0 F1]
  V12D_OS=<余白つきの conte> uv run ... python3 tools/sabi2_v19_2d.py c7 SRC_TAG OUT_DIR [F0 F1]"""
import os, sys
ROOT = os.environ['LM_ROOT']; os.chdir(ROOT); sys.path.insert(0, ROOT + '/tools')

TONE = (0.66, 0.70, 0.84)
def tone_patch(D, path):
    """D（sabi2_v8_2d または sabi2_v15_2d）の人物の掛けを宵闇の色に（関数の元を書き換えて D の中で定義し直す）"""
    if os.environ.get('V19_TONE', '1') == '0': return
    src = open(path, encoding='utf-8').read()
    D.TINT = TONE; D.CUT_DIM.clear()
    fn = src[src.index('def char_layer(t, cn):'):]; fn = fn[:fn.index('\n# ----')]
    a = '    if cn in KIME_CUTS: return ch'; assert fn.count(a) == 1
    fn = fn.replace(a, '    if cn in KIME_CUTS:\n        return Image.merge(\'RGBA\', (r.point(lambda v: v * TINT[0]), g.point(lambda v: v * TINT[1]), b.point(lambda v: v * TINT[2]), a))')
    assert fn.count('    if cn >= 5:') == 1; fn = fn.replace('    if cn >= 5:', '    if False:')
    exec(fn, D.__dict__)
    if 'def char_full(' in src:
        fc = src[src.index('def char_full(t, cn, te):'):]; fc = fc[:fc.index('\ndef crop_shift(')]
        a = 'k = tuple(min(1.0, x + 0.07) for x in TINT)'; assert fc.count(a) == 1
        exec(fc.replace(a, 'k = TINT'), D.__dict__)
    print('LOG tone', D.TINT, flush=True)

def slam_patch(D, path):
    """11-25 作者の指摘「205.62：足 が髪で切れる」：らららら！（カット 3 の叩きつけ）の 足 が髪の明るい縁に重なり、字の縁が髪に溶けて切れて見える。
    叩きつけの字の下の影を、カット 3 だけ濃く広く（字の形を 2 px 太らせてぼかし 3、濃さ 0.9）。置き場・大きさは変えない（キメの絵のまま）"""
    src = open(path, encoding='utf-8').read()
    fn = src[src.index('def draw_lyrics('):]; fn = fn[:fn.index('\n_FLT = []')]
    a = "sh = Image.new('RGBA', (W, H), (8, 6, 4, 0)); sh.putalpha(sx.split()[3].filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.6)))"
    assert fn.count(a) == 1
    fn = fn.replace(a, "sh = Image.new('RGBA', (W, H), (8, 6, 4, 0)); sh.putalpha(sx.split()[3].filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.6)) if si != 1 else sx.split()[3].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.9)))")
    exec(fn, D.__dict__); print('LOG slam_patch cut3 shadow', flush=True)

def fall_patch(S18):
    """（使わない：tools/lyric_fall_2s_hook.py の install_c7 に置き換えた。層の中で落とすので、層を縮めて置く 2D では画の 440 px で字が切れる）
    11-25 作者「歌詞の落ち方、全編下に落ちるで、ただし二行目で消さなくていいよ下まで落として」：
    カット 7 の離れた歌詞の字（tools/sabi2_v18_2d.py の rebuild：真下へだけ、横 0・回転なし）を、下の段の手前で消さず（gap）、260 px で薄れさせず、画の下まで落とす。
    段をまたいで重なってよい"""
    src = open(ROOT + '/tools/sabi2_v18_2d.py', encoding='utf-8').read()
    fn = src[src.index('def rebuild(name, f):'):]; fn = fn[:fn.index('\nGH_MASK = {}')]
    a = """        if T['gap'] is not None: k = 1 - ss(d / T['gap'])      # 上の段：下の段の字に届く前に消える
        else: k = 1 - ss((d - 260) / 40)"""
    assert fn.count(a) == 1
    exec(fn.replace(a, '        k = 1.0      # v19：画の下まで落とす'), S18.__dict__); print('LOG fall_patch c7 to bottom', flush=True)

if __name__ == '__main__':
    m, src_tag, out = sys.argv[1], sys.argv[2], sys.argv[3]
    src = f'{ROOT}/out/work/sabi_conte/{src_tag}/conte' if os.path.isdir(f'{ROOT}/out/work/sabi_conte/{src_tag}/conte') else src_tag
    if m == 'c16':
        f0, f1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, 528)
        import sabi2_v8_2d as D
        tone_patch(D, ROOT + '/tools/sabi2_v8_2d.py'); slam_patch(D, ROOT + '/tools/sabi2_v8_2d.py')
        import lyric_fall_2s_hook as LFH; LFH.install(D)      # 歌詞の落ち方（作者 11-25）：別の担当の部品（真下へ・画の下まで）
        D.comp(src, out, ','.join(str(f) for f in range(f0, f1 + 1)))
    else:
        assert os.environ.get('V12D_OS'), 'V12D_OS'
        f0, f1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (529, 723)
        import sabi2_v18_2d as S18
        tone_patch(S18.D, ROOT + '/tools/sabi2_v15_2d.py')
        import lyric_fall_2s_hook as LFH; LFH.install_c7(S18)      # fall_patch（層の中で落とす＝画の 440 px で切れる）は使わない
        assert not os.path.exists(out) or os.environ.get('V18_ADD'), out
        os.makedirs(out, exist_ok=True); os.makedirs(out + '_480', exist_ok=True)
        import multiprocessing as mp
        with mp.get_context('fork').Pool(int(os.environ.get('NPROC', '8')), initializer=S18._init, initargs=(src, out)) as pool:
            n = sum(1 for _ in pool.imap(S18.B.render, range(f0, f1 + 1), chunksize=2))
        print('LOG frames', n, flush=True)
