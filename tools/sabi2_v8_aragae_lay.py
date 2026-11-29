"""[v8 11-24] tools/sabi2_aragae_lay.py の複製に案 d（c の縦の段々のまま、ら を大きく・まっすぐ、！を え の左下に寄せて上げる）を足した。
[aragae 11-24] あらがえ！の置き場（r5：a は r3a の値）。使い方: SW_EXTRA="$(python3 tools/sabi2_aragae_lay.py b)" LOCK=… LAYERS=text RANGES='[[198.3,200.0]]' bash tools/sabi2_aragae_words.sh s2aragae_XXb-onlybig_slam_shatter_x2
最終の画（960×540）の字の中心・高さ px・傾き → SLAM_LAYOUT の (fx, fz, sz, roll)。cam_fit k=0.66（2D の xform と同じ写り）"""
import json, sys
S, CX, CY, DX, DY = 0.66, 282.5, 165.5, -13.699999999999989, 1.9000000000000057
PXK = 80.0
# 字は i 番目ほど手前（home の奥行き −0.6−0.15i）→ 画の点 O を中心に m_i 倍に広がる（試し描き t1b から当てはめ：O=(442,52)、D=10.18）
OX, OY, DD = 442.3, 52.5, 10.18
L = {
 'a': [(80,120,125,12), (178,82,95,-17), (262,128,110,10), (345,88,88,-13), (415,128,100,14)],
 'b': [(165,145,150,12), (300,115,125,-17), (112,300,150,-11), (238,293,128,14), (330,305,130,-12)],
 'c': [(160,140,150,12), (285,205,115,-16), (115,305,145,11), (258,378,125,-14), (150,462,108,9)],
 'd': [(150,118,150,10), (296,188,150,-4), (122,284,145,9), (262,350,130,-7), (196,428,96,4)],      # v8：ら 115→150・傾き −16→−4（480 で っ に見えた）、！ は え の左下へ（462→428、画の下の端から離す）
}
def conv(rows):
    out = []
    for i, (x, y, h, r) in enumerate(rows):
        m = DD / (DD - 0.6 - 0.15 * i); x = OX + (x - OX) / m; y = OY + (y - OY) / m; h = h / m
        px = (x - CX - DX) / S + CX; py = (y - CY - DY) / S + CY
        out.append([round((px - 480) / 480, 3), round((270 - py) / 270, 3), round(h / PXK, 3), r])
    return out
if __name__ == '__main__':
    k = sys.argv[1]; extra = dict(cam_fit=dict(k=0.66, sx=0.08421875000000001, sy=-0.035031249999999986), bw_aragae=True, slam_layout={'あ': conv(L[k])})
    print(json.dumps(extra, ensure_ascii=False))
