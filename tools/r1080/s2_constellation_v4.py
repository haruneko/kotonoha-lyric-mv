"""[2S 星座 v4 11-27] 設計の見本：星座を描ききった（星が全部灯り、線も全部引いた）時の見栄えを、1080 の通しの画（端の字なし）に置いて見る。v1〜v3b は変えない。
作者 11-27（v3 を見て）「方向性はよいけど星座を描ききった時の見栄えが見たいかなー、それ次第で増やす増やさない。…配置はちゃんと考えてね、回転もさせていいよ」
  - 置き方は機械で探さず、カットごとの画（顔の向き・歌詞・叩きつけの字・天の川）を見て手で決める（PLACES）。a＝星座 1 つ、b＝空きがあれば 2〜3 つ。
  - 星座の絵：v3 の 6 つ＋「川（エリダヌスふう、7）」＝降り注ぐ、「渦（5）」＝舞い散る（v3 の W と「ららららら」の意味のずれを直す）。
  - 背景の字の星・降る字と分けるため：星は声の色のにじみの丸い点＋十字の光条、字は声の色で灯った端の字より少し大きく（描く字 32〜40 px／1080）、線は声の色。
  - 描くのは draw_field の差し替え（人物・歌詞・叩きつけの字の後ろ）。カット 7 は v15b の draw_field の差し替え。"""
import math, os, sys
ROOT = os.environ['LM_ROOT']
sys.path.insert(0, ROOT + '/tools/r1080'); sys.path.insert(0, ROOT + '/tools')
import s2_constellation_v3 as V3

FIGS = dict(V3.FIGS)
FIGS['river7'] = dict(name='川（エリダヌスふう）', pts=[(0.0, 0.0), (0.20, 0.10), (0.30, 0.34), (0.18, 0.56), (0.36, 0.74), (0.62, 0.70), (0.80, 0.98)], ex=[])
FIGS['arc6'] = dict(name='開いた弧（6）', pts=[(0.0, 0.70), (0.18, 0.30), (0.42, 0.12), (0.64, 0.34), (0.80, 0.74), (1.0, 0.92)], ex=[])
FIGS['swirl5'] = dict(name='渦（舞う）', pts=[(0.0, 0.62), (0.30, 0.95), (0.62, 0.70), (0.52, 0.30), (0.95, 0.05)], ex=[])

# 置き方（1920×1080 の画の座標）。cut → {'a': [...], 'b': [...]}。各要素：(言の葉, 出典, 絵, 中心 x, 中心 y, 幅 px, 回し 度, 上下の返し)
PLACES = {}
VOICE = [(96, 214, 255), (120, 236, 220), (172, 172, 255)]

def figure_points(fig, cx, cy, wpx, rot_deg, flip):
    P = FIGS[fig]['pts']; rot = math.radians(rot_deg); out = []
    for x, y in P:
        y = (1 - y) if flip else y
        u, v = (x - 0.5) * wpx, (y - 0.45) * wpx * 0.62
        out.append((cx + u * math.cos(rot) - v * math.sin(rot), cy + u * math.sin(rot) + v * math.cos(rot)))
    return out

def draw_places(img, places, K, a=0.85):
    """描ききった星座（星は全部灯り、線は全部）を img（RGBA、W×H）に描く。places の座標は 1920×1080、K で今の大きさへ"""
    from PIL import Image, ImageDraw, ImageFilter
    import sb_v7_panels as P7
    W, H = img.size; k = W / 1920.0
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    ln = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(ln)
    for ci, (text, src, fig, cx, cy, wpx, rot, flip, *rest) in enumerate(places):
        gpx = (rest[0] if rest else 36) * k; col = VOICE[ci % 3] if not rest[1:] else rest[1]
        pts = figure_points(fig, cx * k, cy * k, wpx * k, rot, flip); assert len(pts) == len(text), (text, fig)
        mags = [1.0, 0.8, 0.92, 0.7, 0.95, 0.75, 0.88, 0.8, 0.9][:len(pts)]
        edges = list(zip(range(len(pts) - 1), range(1, len(pts)))) + FIGS[fig]['ex']
        for i, j in edges: ld.line([pts[i], pts[j]], fill=col + (int(170 * a),), width=max(1, int(round(2 * k))))
        for i, ((x, y), ch) in enumerate(zip(pts, text)):
            m = mags[i]
            gx, gy = x + gpx * 0.62, y + gpx * 0.62      # 字は星の右下（星が主、字が添え）
            cc = P7.mixc(col, (236, 246, 255), 0.35)
            P7.paste_c(lay, P7.glyph_tile(ch, gpx, cc + (int(255 * min(1.0, 0.35 + 0.8 * a) * (0.8 + 0.2 * m)),)), gx, gy)
            r_ = (2.6 + 2.6 * m) * k
            sd.ellipse([x - r_ * 3.2, y - r_ * 3.2, x + r_ * 3.2, y + r_ * 3.2], fill=col + (int(60 * a),))
            sd.ellipse([x - r_, y - r_, x + r_, y + r_], fill=(244, 250, 255, 255))
            L_ = (10 + 16 * m) * k
            sd.line([(x - L_, y), (x + L_, y)], fill=col + (int(150 * a),), width=max(1, int(round(2 * k)))); sd.line([(x, y - L_), (x, y + L_)], fill=col + (int(150 * a),), width=max(1, int(round(2 * k))))
    img.alpha_composite(ln.filter(ImageFilter.GaussianBlur(1.2 * k))); img.alpha_composite(ln)
    gl = lay.filter(ImageFilter.GaussianBlur(3.0 * k)); gl.putalpha(gl.split()[3].point(lambda v: min(255, int(v * 1.8))))
    img.alpha_composite(gl)
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(2.5 * k))); img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.8 * k))); img.alpha_composite(lay)
