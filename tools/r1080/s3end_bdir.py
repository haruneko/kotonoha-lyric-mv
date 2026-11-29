"""[r1080 11-26] 3S の終わり（6620〜）の人物の層の dir を繋ぐ：c_/w_ 571〜579（6620〜6628、K2）は 3S の B、580〜 は W3。proj_anim.json もまとめる（リンクだけ、写さない）。
usage: python3 tools/r1080/s3end_bdir.py <3S の B の conte> <W3 の conte> <出力 dir>"""
import json, os, sys
a, w, o = sys.argv[1:4]; assert not os.path.exists(o), o; os.makedirs(o)
pa = json.load(open(a + '/proj_anim.json')); pw = json.load(open(w + '/proj_anim.json')); pj = {}
for f in range(571, 763):
    src = a if f < 580 else w
    for k in ('c', 'w'):
        p = f'{src}/{k}_{f:04d}.png'
        if os.path.exists(p): os.symlink(os.path.realpath(p), f'{o}/{k}_{f:04d}.png')
    d = pa if f < 580 else pw
    if str(f) in d: pj[str(f)] = d[str(f)]
json.dump(pj, open(o + '/proj_anim.json', 'w'))
print('bdir', o, len(os.listdir(o)), 'proj', len(pj))
