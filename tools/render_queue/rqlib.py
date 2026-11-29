# [render_queue 11-26] 描画の順番待ち（キュー）の共通部。runner.py（常駐）と rq（CLI）が使う。
#   仕事＝out/render_queue/jobs/<状態>/<id>.json（状態：pending running done failed cancelled）
#   Blender の枠＝ほかのエージェントと同じ flock の bl1.lock／bl2.lock。キューは枠を持ったまま仕事を走らせる。
#   docs/render_board.md に使い方。
import fcntl, json, os, re, shutil, subprocess, time
from contextlib import contextmanager

ROOT = os.environ['LM_ROOT']
Q = os.environ.get('RQ_DIR', f'{ROOT}/out/render_queue')
LOCKDIR = os.environ.get('RQ_LOCKDIR', os.environ['LM_TMP'])
BL_LOCKS = ['bl1', 'bl2']           # Blender は同時に 2 本まで（機械の決まり）
CPU_CAP = int(os.environ.get('RQ_CPU_CAP', '4'))      # cpu2d の同時の重み（job の cpu の和）
RAM_MIN_GB = float(os.environ.get('RQ_RAM_MIN_GB', '4'))
RAM_MIN_IDLE_GB = float(os.environ.get('RQ_RAM_MIN_IDLE_GB', '1.5'))   # cpu2d が 1 本も走っていない時の余裕
STATES = ['pending', 'running', 'done', 'failed', 'cancelled']
BUSY_RC = 197                       # flock -n が取れなかった時の終了コード
WTMP = os.path.join(os.environ['LM_WIN_TEMP_WSL'], 'lm_render')
# 置き場の下限。WSL の仮想ディスク（ext4.vhdx）は C: の Windows 側ユーザーのフォルダ以下にある（11-26 確認）ので、
# / の空きが多くても実際の限りは C: の空き。どちらかが下回ったら新しい仕事を入れない（何も消さない）。
DISK_MIN_C_GB = float(os.environ.get('RQ_DISK_MIN_C_GB', '100'))
DISK_MIN_ROOT_GB = float(os.environ.get('RQ_DISK_MIN_ROOT_GB', '30'))


def d(*p):
    return os.path.join(Q, *p)


def ensure_dirs():
    for s in STATES:
        os.makedirs(d('jobs', s), exist_ok=True)
    os.makedirs(d('logs'), exist_ok=True)
    os.makedirs(LOCKDIR, exist_ok=True)


@contextmanager
def qlock():
    """キューの中身を変える時は必ずこれを持つ（runner と CLI の取り合いを防ぐ）。"""
    ensure_dirs()
    f = open(d('.qlock'), 'w')
    fcntl.flock(f, fcntl.LOCK_EX)
    try:
        yield
    finally:
        fcntl.flock(f, fcntl.LOCK_UN); f.close()


def now():
    return time.time()


def ts(t=None):
    return time.strftime('%m-%d %H:%M', time.localtime(t or now()))


def write_json(path, obj):
    tmp = f'{path}.tmp{os.getpid()}'
    with open(tmp, 'w') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def jobs(state):
    out = []
    p = d('jobs', state)
    if not os.path.isdir(p):
        return out
    for n in sorted(os.listdir(p)):
        if n.endswith('.json'):
            j = read_json(os.path.join(p, n))
            if j:
                out.append(j)
    return out


def find(jid):
    for s in STATES:
        p = d('jobs', s, f'{jid}.json')
        if os.path.exists(p):
            return s, p
    return None, None


def move(j, src, dst):
    write_json(d('jobs', dst, f"{j['id']}.json"), j)
    try:
        os.remove(d('jobs', src, f"{j['id']}.json"))
    except FileNotFoundError:
        pass


def new_id(owner, name):
    base = re.sub(r'[^0-9A-Za-z_.-]+', '_', f'{owner}-{name}')[:60]
    t = time.strftime('%m%d%H%M%S')
    i = 0
    while True:
        jid = f'{t}-{base}' + (f'-{i}' if i else '')
        if find(jid)[0] is None:
            return jid
        i += 1


def make_job(**kw):
    j = dict(priority=1, cwd=ROOT, slot='blender', est_min=5, owner='?', section='', frames=None,
             out_dir='', progress_dir='', expect_frames=None, notes='', after=[], guard_absent=[],
             cpu=1, stuck_min=None, env={}, group='')
    j.update({k: v for k, v in kw.items() if v is not None})
    if j['slot'] not in ('blender', 'cpu2d'):
        raise SystemExit(f"slot は blender か cpu2d：{j['slot']}")
    if not j.get('command'):
        raise SystemExit('command が無い')
    j.setdefault('id', new_id(j['owner'], j.get('name') or j['section'] or 'job'))
    j['submitted'] = now(); j['attempts'] = 0; j['history'] = []
    if j['stuck_min'] is None:
        j['stuck_min'] = 25 if j['slot'] == 'blender' else 15
    return j


def submit(j):
    with qlock():
        dup = duplicate_of(j)
        if dup:
            raise SystemExit(f"同じ出力の仕事が既にある：{dup}（out_dir={j['out_dir']}）")
        for g in j.get('guard_absent', []):
            if os.path.exists(os.path.join(j['cwd'], g)):
                raise SystemExit(f'出力が既にある（上書きしない）：{g}')
        write_json(d('jobs', 'pending', f"{j['id']}.json"), j)
    return j['id']


def duplicate_of(j):
    if not j.get('out_dir'):
        return None
    for s in ('pending', 'running', 'done'):
        for o in jobs(s):
            if o.get('out_dir') == j['out_dir']:
                return f"{o['id']}（{s}）"
    return None


# ---- 枠の状態 ----
def lock_held(name):
    """flock を一瞬試す。取れたら誰も持っていない（すぐ放す）。"""
    path = os.path.join(LOCKDIR, f'{name}.lock')
    try:
        f = open(path, 'a')
    except OSError:
        return True
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(f, fcntl.LOCK_UN)
        return False
    except BlockingIOError:
        return True
    finally:
        f.close()


def blender_count():
    """Windows 側で動いている blender.exe の数（flock を使わずに動く物も数える）。読めなければ None。"""
    if os.environ.get('RQ_TEST_BC'):        # 試験用（本番では使わない）
        return int(os.environ['RQ_TEST_BC'])
    try:
        # 0 本の時 tasklist は日本語（cp932）の文を出すので、bytes で受けて cp932 で読む
        # systemd から起こすと PATH に Windows の dir が無いので、見つからなければ決まった場所を使う（11-27）
        exe = shutil.which('tasklist.exe') or os.environ['LM_TASKLIST']
        r = subprocess.run([exe, '/FI', 'IMAGENAME eq blender.exe', '/NH'], capture_output=True,
                           timeout=20, cwd='/mnt/c')
        if r.returncode != 0:          # interop がまだ上がっていない等（起動直後）。数えられない＝入れない、次の周でまた見る
            return None
        out = r.stdout.decode('cp932', errors='replace')
        return sum(1 for l in out.splitlines() if l.lower().startswith('blender.exe'))
    except Exception:
        return None


def mem_avail_gb():
    with open('/proc/meminfo') as f:
        for l in f:
            if l.startswith('MemAvailable'):
                return int(l.split()[1]) / 1048576
    return 0.0


def count_frames(p):
    if not p:
        return 0
    try:
        n = sum(1 for n in os.listdir(p) if n.endswith(('.png', '.exr', '.jpg')))
        if n == 0:
            # 出力先の下の 1 段目（conte/ など）にコマを書く道具があるので、そこも数える
            for d in os.listdir(p):
                q = os.path.join(p, d)
                if os.path.isdir(q):
                    n = max(n, sum(1 for m in os.listdir(q) if m.endswith(('.png', '.exr', '.jpg'))))
        return n
    except (FileNotFoundError, NotADirectoryError, PermissionError):
        return 0


def dir_sig(paths):
    """進み具合の印（ファイル数と大きさの和）。止まりの検知に使う。"""
    n = sz = 0
    for p in paths:
        if not p:
            continue
        try:
            if os.path.isdir(p):
                for e in os.scandir(p):
                    n += 1; sz += e.stat().st_size if e.is_file() else 0
            elif os.path.exists(p):
                n += 1; sz += os.path.getsize(p)
        except (FileNotFoundError, PermissionError):
            pass
    return n, sz


def abspath(j, p):
    return p if not p or os.path.isabs(p) else os.path.join(j.get('cwd', ROOT), p)


def chunk_plan(f0, f1, sec_per_frame, startup_sec, max_min=10.0, min_frames=24):
    """[f0, f1)（含まない終わり）を、1 本が max_min 分以内になるように割る。起動（読み込み・物理の前回し）の
    時間を毎回払うので、割り数は最小にする（細かく割らない）。返り値：[(a, b), …]"""
    total = f1 - f0
    per = max(min_frames, int((max_min * 60 - startup_sec) / max(sec_per_frame, 1e-3)))
    n = max(1, -(-total // per))
    step = -(-total // n)
    return [(a, min(f1, a + step)) for a in range(f0, f1, step)]


def disk_free_gb():
    out = {}
    for k, p in (('C', '/mnt/c'), ('root', '/')):
        try:
            st = os.statvfs(p); out[k] = st.f_bavail * st.f_frsize / 1e9
        except OSError:
            out[k] = None
    return out


def disk_ok(df=None):
    df = df or disk_free_gb()
    bad = []
    if df.get('C') is None or df['C'] < DISK_MIN_C_GB:
        bad.append(f"C: の空き {df.get('C') or 0:.0f} GB < {DISK_MIN_C_GB:.0f} GB")
    if df.get('root') is None or df['root'] < DISK_MIN_ROOT_GB:
        bad.append(f"/ の空き {df.get('root') or 0:.0f} GB < {DISK_MIN_ROOT_GB:.0f} GB")
    return not bad, bad


# 区間ごとの 1080 の置き場（progress_1080.json の区間に dirs があればそちらを使う）
SECTION_DIRS = {
    'A1・題字': ['out/work/r1080/a1'], 'A2': ['out/work/r1080/a2'],
    'B': ['out/work/r1080/bm', 'out/work/m2s/*_1080*'], '2A': ['out/work/r1080/s2a'],
    '1S': ['out/work/r1080/s1', 'out/work/m2s/fr_rise_v16_a_1080'], '間奏1': ['out/work/r1080/il1'], '2B': ['out/work/r1080/s2b', 'out/work/m2s/fr_b2t_r1080'],
    '2S': ['out/work/r1080/s2'], '間奏2': ['out/work/r1080/il2', 'out/work/il2/*_r1080'], '1A′後半': ['out/work/r1080/a1r'],
}


def du_gb(patterns):
    import glob
    paths = [p for pat in patterns for p in glob.glob(os.path.join(ROOT, pat))]
    if not paths:
        return 0.0
    try:
        r = subprocess.run(['du', '-sbc', *paths], capture_output=True, text=True, timeout=120)
        return int(r.stdout.strip().splitlines()[-1].split()[0]) / 1e9
    except Exception:
        return None


def disk_report(max_age=600):
    """区間ごとの使用量と、消してよいか作者に聞く候補（消さない）。du は重いので 10 分ごと。"""
    p = d('disk_cache.json')
    c = read_json(p)
    if c and now() - c.get('t', 0) < max_age:
        return c
    pr = read_json(d('progress_1080.json'), {}) or {}
    secs = {}
    for s in pr.get('sections', []):
        pats = s.get('dirs') or SECTION_DIRS.get(s['key'])
        if pats:
            secs[s['key']] = du_gb(pats)
    cand = []
    try:   # Windows の一時置き場に残った連番（描き終わって mv されなかった物・試しの残り）
        for e in os.scandir(WTMP):
            if e.is_dir() and now() - e.stat().st_mtime > 6 * 3600:   # 描いている途中・移している途中の物を除く
                g = du_gb([e.path])
                if g and g > 1.0:
                    cand.append([f'{WTMP}/{e.name}', round(g, 1)])
    except FileNotFoundError:
        pass
    cand.sort(key=lambda x: -x[1])
    c = dict(t=now(), sections=secs, candidates=cand[:15])
    write_json(p, c)
    return c
