#!/usr/bin/env python3
# [render_queue 11-26] 常駐の走らせ役。約 30 秒ごとに：
#   1. 走っている仕事の終わりを拾う（成功→done、失敗→1 回だけやり直し→failed、枠が取れなかった→pending へ戻す）、止まり（出力が N 分増えない）に印
#   2. Blender の枠（bl1／bl2 の flock）の空きに、優先度（0 が先）→ 出した順で仕事を入れる。
#      Windows の blender.exe の数も数え、flock を持つ物と合わせて 2 本を超えない（3 本目は決して走らせない）
#   3. cpu2d（2D・ffmpeg・組み）を重みの和 RQ_CPU_CAP（既定 4）まで。空きメモリが RQ_RAM_MIN_GB（既定 4GB）＋仕事の mem_gb 未満なら入れない
#   4. 枠の使用率を util.jsonl に記録し、board.md を書き直す
# 起動は rq start（setsid で切り離す。2 重には起動しない）。止めるのは rq stop（走っている仕事は殺さず最後まで走る）。
# out/render_queue/PAUSE があれば新しい仕事を入れない（走っている物はそのまま）。
# 再起動（Windows／WSL）で切れた仕事（11-27）：起動より前に始まった仕事が rc を書かずに消えている、または pid が
#   ほかの物に使い回されている（/proc/<pid>/environ に RQ_JOB=<id> が無い）→ 途中の出力を <out>__interrupted_<時刻> へ
#   移して（消さない）、試行に数えずに pending へ戻す。docs/render_board.md「再起動のとき」。
import os, shutil, signal, subprocess, sys, time, fcntl, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rqlib as R
import board as B

CYCLE = float(os.environ.get('RQ_CYCLE', '30'))
procs = {}            # id -> Popen（この runner が起こした物。ゾンビにしないため）
growth = {}           # id -> (sig, 最後に増えた時刻)
stop = False


def log(msg):
    print(f'{R.ts()} {msg}', flush=True)
    with open(R.d('events.log'), 'a') as f:
        f.write(f'{time.strftime("%F %T")} {msg}\n')


def alive(pid):
    if not pid:
        return False
    p = procs.get(pid)
    if p is not None:
        return p.poll() is None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:   # ゾンビは死んだ扱い
        with open(f'/proc/{pid}/stat') as f:
            return f.read().split(') ')[-1][0] != 'Z'
    except FileNotFoundError:
        return False


def boot_time():
    """この起動の時刻（/proc/stat の btime）。試験では RQ_TEST_BTIME で替える。"""
    if os.environ.get('RQ_TEST_BTIME'):
        return float(os.environ['RQ_TEST_BTIME'])
    try:
        with open('/proc/stat') as f:
            for l in f:
                if l.startswith('btime'):
                    return float(l.split()[1])
    except OSError:
        pass
    return 0.0


BOOT = boot_time()
MAX_INTERRUPTS = 5     # 同じ仕事が何度も切れる（仕事そのものが落としている）時は failed にして人に見せる


def job_state(j):
    """'alive'＝この仕事の物が動いている／'dead'＝消えた／'foreign'＝pid がほかの物に使い回されている。"""
    pid = j.get('pid')
    if not pid:
        return 'dead'
    p = procs.get(pid)
    if p is not None:
        return 'alive' if p.poll() is None else 'dead'
    if not alive(pid):
        return 'dead'
    if j.get('started', 0) < BOOT:      # 前の起動の pid は今の物ではありえない
        return 'foreign'
    try:
        with open(f'/proc/{pid}/environ', 'rb') as f:
            env = f.read().split(b'\0')
    except FileNotFoundError:
        return 'dead'
    except PermissionError:             # ほかの利用者の物
        return 'foreign'
    return 'alive' if f"RQ_JOB={j['id']}".encode() in env else 'foreign'


def rc_path(j):
    return R.d('logs', f"{j['id']}.rc")


def deps_ok(j, done_ids, done_groups, bad):
    for a in j.get('after', []):
        if a in bad:
            return None
        if a not in done_ids and a not in done_groups:
            return False
    return True


def start(j, slot_name):
    lockfile = os.path.join(R.LOCKDIR, f'{slot_name}.lock') if slot_name in R.BL_LOCKS else ''
    env = dict(os.environ)
    env.update({k: str(v) for k, v in (j.get('env') or {}).items()})
    env.update(RQ_JOB=j['id'], RQ_SLOT=slot_name, RQ_CMD=j['command'], RQ_RC=rc_path(j),
               RQ_LOCKFILE=lockfile,
               # 中で `flock $LOCK` する古い作りの道具が bl1/bl2 を 2 重に取らないよう、仕事ごとの空の lock を渡す
               LOCK=os.path.join(R.LOCKDIR, f"rq_job_{j['id']}.lock"))
    if lockfile:
        wrap = 'flock -n -E %d "$RQ_LOCKFILE" bash -c "$RQ_CMD"; echo $? > "$RQ_RC"' % R.BUSY_RC
    else:
        wrap = 'bash -c "$RQ_CMD"; echo $? > "$RQ_RC"'
    try:
        os.remove(rc_path(j))
    except FileNotFoundError:
        pass
    lf = open(R.d('logs', f"{j['id']}.log"), 'a')
    lf.write(f"\n==== {time.strftime('%F %T')} 試行 {j['attempts'] + 1} slot={slot_name}\n$ {j['command']}\n"); lf.flush()
    p = subprocess.Popen(['bash', '-c', wrap], cwd=j.get('cwd') or R.ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    lf.close()
    procs[p.pid] = p
    j.update(pid=p.pid, slot_name=slot_name, started=R.now(), last_growth=R.now(), stuck=False)
    j['history'].append(dict(ev='start', t=R.now(), slot=slot_name))
    R.move(j, 'pending', 'running')
    log(f"start {j['id']} slot={slot_name} p={j['priority']}")


def reap():
    for j in R.jobs('running'):
        jid = j['id']
        cancel = R.d('jobs', 'running', f'{jid}.cancel')
        if os.path.exists(cancel):
            try:
                if job_state(j) == 'alive':     # 使い回された pid（関係ない物）は殺さない
                    os.killpg(j['pid'], signal.SIGTERM)
            except (ProcessLookupError, PermissionError, TypeError):
                pass
            os.remove(cancel)
            j['history'].append(dict(ev='cancel', t=R.now()))
            j['finished'] = R.now(); R.move(j, 'running', 'cancelled'); log(f'cancel {jid}')
            continue
        rcp = rc_path(j)
        st = job_state(j)
        if st != 'alive':
            procs.pop(j.get('pid'), None)
        if os.path.exists(rcp) and st != 'alive':
            try:
                rc = int(open(rcp).read().strip() or 1)
            except ValueError:
                rc = 1
            finish(j, rc)
        elif st == 'dead' and j.get('started', 0) >= BOOT:
            finish(j, None)       # 終了コードを書かずに消えた（この起動の中で）
        elif st == 'dead':
            interrupted(j, f"再起動で切れた（始まり {R.ts(j.get('started'))}、起動 {R.ts(BOOT)}）")
        elif st == 'foreign':
            interrupted(j, f"pid {j.get('pid')} がほかの物に使われている（rc 無し）")
        else:
            watch(j)


def interrupted(j, why):
    """切れた仕事：途中の出力を退避（消さない）して、試行に数えずに pending へ戻す。"""
    stamp = time.strftime('%Y%m%d_%H%M%S')
    moved, err = [], ''
    paths = []
    for p in [j.get('out_dir', '')] + list(j.get('guard_absent') or []):
        a = R.abspath(j, p)
        if a and a.rstrip('/') not in paths:
            paths.append(a.rstrip('/'))
    for a in paths:
        if not os.path.lexists(a):
            continue
        dst = f'{a}__interrupted_{stamp}'
        i = 1
        while os.path.lexists(dst):
            dst = f'{a}__interrupted_{stamp}_{i}'; i += 1
        try:
            shutil.move(a, dst); moved.append(dst)
        except OSError as e:
            err = f'退避できない {a}：{e!r}'
            break
    n = j.get('interrupts', 0) + 1
    j['interrupts'] = n
    j['history'].append(dict(ev='interrupted', t=R.now(), why=why, moved=moved, pid=j.get('pid')))
    growth.pop(j['id'], None)
    if err or n > MAX_INTERRUPTS:
        j['finished'] = R.now()
        j['last_error'] = err or f'{n} 回切れた：{why}'
        R.move(j, 'running', 'failed'); log(f"FAILED {j['id']} 切れた {why}；{j['last_error']}")
        return
    for k in ('pid', 'slot_name', 'started', 'finished', 'stuck', 'last_growth'):
        j.pop(k, None)
    R.move(j, 'running', 'pending')
    log(f"interrupted→pending {j['id']} {why}" + (f"；退避 {', '.join(moved)}" if moved else ''))


def finish(j, rc):
    j['finished'] = R.now()
    if rc == R.BUSY_RC:
        # 枠を空きと見た直後にほかのエージェントが取った。数えずに待ちへ戻す
        j['history'].append(dict(ev='busy', t=R.now()))
        for k in ('pid', 'started', 'finished', 'slot_name'):
            j.pop(k, None)
        R.move(j, 'running', 'pending'); log(f"busy→pending {j['id']}")
        return
    j['attempts'] += 1
    ok = rc == 0
    why = '' if ok else f'rc={rc}'
    if ok and j.get('expect_frames') and j.get('out_dir'):
        n = R.count_frames(R.abspath(j, j['out_dir']))
        if n < j['expect_frames']:
            ok = False; why = f"コマが足りない {n}/{j['expect_frames']}"
    j['history'].append(dict(ev='ok' if ok else 'fail', t=R.now(), why=why, dur=j['finished'] - j.get('started', j['finished'])))
    if ok:
        R.move(j, 'running', 'done'); log(f"done {j['id']} {int((j['finished'] - j['started']) / 60)}分")
        return
    j['last_error'] = why
    out = R.abspath(j, j.get('out_dir', ''))
    if j['attempts'] < 2 and not (out and os.path.exists(out) and j.get('guard_absent')):
        for k in ('pid', 'slot_name'):
            j.pop(k, None)
        R.move(j, 'running', 'pending'); log(f"retry {j['id']} {why}")
    else:
        R.move(j, 'running', 'failed'); log(f"FAILED {j['id']} {why}")


def watch(j):
    paths = [R.abspath(j, j.get('progress_dir', '')), R.abspath(j, j.get('out_dir', '')), R.d('logs', f"{j['id']}.log")]
    sig = R.dir_sig(paths)
    prev = growth.get(j['id'])
    t = R.now()
    if prev is None or prev[0] != sig:
        growth[j['id']] = (sig, t)
        last = t
    else:
        last = prev[1]
    stuck = (t - last) > j.get('stuck_min', 25) * 60
    if stuck != j.get('stuck') or abs(j.get('last_growth', 0) - last) > 1:
        j['stuck'] = stuck; j['last_growth'] = last
        R.write_json(R.d('jobs', 'running', f"{j['id']}.json"), j)
        if stuck:
            log(f"STUCK? {j['id']}（{j.get('stuck_min')} 分 出力が増えない）")


def fill():
    if os.path.exists(R.d('PAUSE')):
        return {}
    ok, bad = R.disk_ok()
    if not ok:
        if not os.path.exists(R.d('DISK_LOW')):
            log('DISK LOW：新しい仕事を入れない ' + '／'.join(bad))
        open(R.d('DISK_LOW'), 'w').write('\n'.join(bad))
        return {'disk_low': bad}
    if os.path.exists(R.d('DISK_LOW')):
        os.remove(R.d('DISK_LOW')); log('DISK OK：再開')
    done = R.jobs('done')
    done_ids = {j['id'] for j in done}
    done_groups = set()
    pend = R.jobs('pending')
    allj = pend + R.jobs('running') + done
    groups = {}
    for j in allj:
        if j.get('group'):
            groups.setdefault(j['group'], []).append(j['id'] in done_ids)
    done_groups = {g for g, v in groups.items() if all(v)}
    bad = {j['id'] for j in R.jobs('failed') + R.jobs('cancelled')} | {j.get('group') for j in R.jobs('failed') if j.get('group')}
    ready = sorted([j for j in pend if deps_ok(j, done_ids, done_groups, bad)], key=lambda j: (j['priority'], j['submitted']))
    running = R.jobs('running')
    info = {}
    # ---- Blender ----
    held = {L: R.lock_held(L) for L in R.BL_LOCKS}
    bc = R.blender_count()
    info.update(held=held, blender_count=bc)
    nheld = sum(held.values())
    cap = 2 - max(nheld, bc if bc is not None else 2)     # tasklist が読めない時は入れない
    free = [L for L in R.BL_LOCKS if not held[L]]
    for j in [j for j in ready if j['slot'] == 'blender']:
        if cap <= 0 or not free:
            break
        start(j, free.pop(0)); cap -= 1
    # ---- cpu2d ----
    # 申告の重みが枠（CPU_CAP）より大きい仕事は、枠いっぱいとして数える（そのままだと永遠に入らなかった、11-27）
    w = lambda j: min(int(j.get('cpu', 1) or 1), R.CPU_CAP)
    used = sum(w(j) for j in running if j['slot'] == 'cpu2d')
    mem = R.mem_avail_gb()
    info.update(cpu_used=used, mem=mem)
    idle = not any(j['slot'] == 'cpu2d' for j in running)
    for j in [j for j in ready if j['slot'] == 'cpu2d']:
        if used + w(j) > R.CPU_CAP:
            continue
        # メモリに入らない大きな仕事が後ろの小さな仕事を止めないよう、飛ばして次を見る（11-27）。
        # cpu2d が 1 本も走っていない時は余裕を RAM_MIN_IDLE_GB に下げる（空いた機械で大きな仕事も入れる）
        margin = R.RAM_MIN_IDLE_GB if idle else R.RAM_MIN_GB
        if mem < margin + float(j.get('mem_gb', 1)):
            info['ram_wait'] = True
            continue
        idle = False
        start(j, f"cpu{used}"); used += w(j)
        mem -= float(j.get('mem_gb', 1))      # 申告の分を引いて、次の周でまた実際の空きを測る
    return info


def sample_util(info):
    run = R.jobs('running')
    q = {j.get('slot_name') for j in run if j['slot'] == 'blender'}
    held = info.get('held') or {L: R.lock_held(L) for L in R.BL_LOCKS}
    rec = dict(t=R.now(), bl={L: (2 if L in q else 1 if held[L] else 0) for L in R.BL_LOCKS},
               bc=info.get('blender_count'), cpu=sum(j.get('cpu', 1) for j in run if j['slot'] == 'cpu2d'),
               mem=round(info.get('mem', R.mem_avail_gb()), 1))
    p = R.d('util.jsonl')
    with open(p, 'a') as f:
        f.write(json.dumps(rec) + '\n')
    if os.path.getsize(p) > 2_000_000:       # 古い記録を捨てる（約 6 時間ぶん残す）
        lines = open(p).read().splitlines()[-720:]
        tmp = p + '.tmp'; open(tmp, 'w').write('\n'.join(lines) + '\n'); os.replace(tmp, p)


def main():
    global stop
    R.ensure_dirs()
    lk = open(R.d('runner.lock'), 'w')
    try:
        fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('runner は既に動いている'); return
    open(R.d('runner.pid'), 'w').write(str(os.getpid()))

    def on_term(*_):
        global stop
        stop = True
    signal.signal(signal.SIGTERM, on_term); signal.signal(signal.SIGINT, on_term)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    log(f'runner 起動 pid={os.getpid()} cycle={CYCLE}s 起動時刻 {R.ts(BOOT)}')
    while not stop:
        info = {}
        try:
            with R.qlock():
                reap()
                info = fill()
                reap()
            sample_util(info)
            B.write_board(info)
        except Exception as e:      # 1 周の失敗で常駐を落とさない
            import traceback
            log(f'ERROR {e!r}'); traceback.print_exc()
        for _ in range(int(CYCLE * 2)):
            if stop or os.path.exists(R.d('WAKE')):
                break
            time.sleep(0.5)
        try:
            os.remove(R.d('WAKE'))
        except FileNotFoundError:
            pass
    log('runner 停止（走っている仕事はそのまま走る。次の起動で拾う）')
    try:
        os.remove(R.d('runner.pid'))
    except FileNotFoundError:
        pass


if __name__ == '__main__':
    main()
