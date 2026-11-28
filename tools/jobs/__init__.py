"""Pueue commands, resource observations and lane wake-up."""
import base64
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
import tempfile
import signal

from tools.common import file_lock

ROOT = Path(__file__).resolve().parents[2]
HOME = Path('/workspaces/store/queue')
GIB = 1024 ** 3


def memory_budget(spec, *, available_gib=None, reserve_gib=12):
    declared = int(float(spec.get('memory_gib', {'heavy': 40, 'kvm': 12, 'light': 4}[
        spec.get('group', 'heavy')])) * GIB)
    return declared


def _process_identity(pid):
    try:
        row=(Path('/proc')/str(pid)/'stat').read_text().rsplit(')',1)[1].split()
        return dict(pid=int(pid),start_ticks=int(row[19]),ppid=int(row[1]),session=int(row[3]))
    except (OSError,ValueError,IndexError):
        return None


def _owned_processes(previous):
    # Start times prevent a recycled PID from acquiring job ownership. Retain
    # observed descendants after reparenting,including separately owned sessions.
    found={};pending=list(previous)
    while pending:
        expected=pending.pop();current=_process_identity(expected['pid'])
        if not current or current['start_ticks']!=expected['start_ticks'] or current['pid']in found:
            continue
        found[current['pid']]=current
        try:
            tasks=(Path('/proc')/str(current['pid'])/'task').iterdir()
            for task in tasks:
                try:children=map(int,(task/'children').read_text().split())
                except (OSError,ValueError):continue
                for pid in children:
                    child=_process_identity(pid)
                    if child and child['ppid']==current['pid']:pending.append(child)
        except OSError:
            pass
    return sorted(found.values(),key=lambda row:row['pid'])


def _record_owned(trial,members):
    with tempfile.NamedTemporaryFile(mode='w',dir=trial,delete=False)as stream:
        json.dump(members,stream);temporary=stream.name
    os.replace(temporary,Path(trial)/'owned-processes.json')


def reap_owned(trial):
    """Cancel only recorded job descendants,including nested process sessions.

    Queue SIGKILL cannot run limited_call's signal handler. The durable queue
    completion callback therefore performs the same cleanup. No command lines
    or environments enter the ownership journal.
    """
    trial=Path(trial);journal=trial/'owned-processes.json'
    if not journal.exists():return None # Historical jobs predate the journal.
    with file_lock(trial/'cancel-cleanup.lock'):
        members=json.loads(journal.read_text());stopped={};killed=[]
        def send(row,number):
            try:
                descriptor=os.pidfd_open(row['pid'])
                try:
                    current=_process_identity(row['pid'])
                    if current and current['start_ticks']==row['start_ticks']:
                        signal.pidfd_send_signal(descriptor,number)
                        return True
                finally:os.close(descriptor)
            except ProcessLookupError:
                pass
            return False
        # Freeze parents before walking their children so cancellation cannot
        # race a running child into another newly detached session.
        while True:
            members=_owned_processes(members)
            fresh=[row for row in members if (row['pid'],row['start_ticks'])not in stopped]
            if not fresh:break
            for row in fresh:
                if send(row,signal.SIGSTOP):stopped[(row['pid'],row['start_ticks'])]=row
            members=_owned_processes(list(stopped.values()))
        for row in reversed(list(stopped.values())):
            if send(row,signal.SIGKILL):killed.append(row)
        report=dict(wall_ns=time.time_ns(),killed=killed,recorded=len(stopped))
        with (trial/'cancel-cleanup.jsonl').open('a')as stream:
            stream.write(json.dumps(report)+'\n')
        return report


def limited_call(command, *, cwd, log, environment, budget, trial, interval=.2,
                 cgroup_root=Path('/sys/fs/cgroup'), declared_budget=None):
    """Record resources and propagate the command's own result."""
    from tools.aot.step_profile import process_tree_memory
    result = dict(budget_bytes=budget, declared_budget_bytes=budget if declared_budget is None else declared_budget,
                  mechanism='observation-only', cgroup=None, cgroup_unavailable=None)
    peak = proportional_peak = fallbacks = 0
    exceeded = False
    with (trial/'memory-limit.jsonl').open('a') as evidence:
        evidence.write(json.dumps(dict(result, event='start'))+'\n'); evidence.flush()
        child = subprocess.Popen(command, cwd=cwd, stdout=log, stderr=log,
                                 stdin=subprocess.DEVNULL, env=environment,
                                 start_new_session=True)
        members=[item] if (item:=_process_identity(child.pid)) is not None else []
        _record_owned(trial,members)
        # An external kill (the queue stopping the job) reaches this process
        # only; the session Popen started keeps running, so its make and
        # compiler children outlive the receipt and keep the tree lock. Kill
        # its recorded descendants before letting a handled signal through.
        # Nested sessions require the same durable cleanup after queue SIGKILL.
        previous = {}
        def reap(signal_number, frame):
            reap_owned(trial)
            handler = previous.get(signal_number)
            if callable(handler):
                handler(signal_number, frame)
            else:
                signal.signal(signal_number, signal.SIG_DFL)
                os.kill(os.getpid(), signal_number)
        for signal_number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            previous[signal_number] = signal.signal(signal_number, reap)
        while child.poll() is None:
            current_members=_owned_processes(members)
            if current_members!=members:
                members=current_members;_record_owned(trial,members)
            sample = process_tree_memory(child.pid)
            peak = max(peak, sample['rss_kib']*1024)
            proportional_peak = max(proportional_peak, sample['pss_kib']*1024)
            fallbacks = max(fallbacks, sample['pss_fallback_processes'])
            exceeded |= sample['pss_kib']*1024 > budget
            try:
                child.wait(timeout=interval)
            except subprocess.TimeoutExpired:
                pass
        code = child.wait()
        result.update(returncode=128-code if code < 0 else code,
                      sampled_tree_rss_peak_bytes=peak,
                      sampled_tree_pss_peak_bytes=proportional_peak,
                      pss_fallback_processes=fallbacks,
                      aggregate_budget_exceeded=exceeded)
        evidence.write(json.dumps(dict(result, event='end'))+'\n')
    return result['returncode']


def client(home, *args, quiet=False):
    return subprocess.check_output(['pueue', '-c', str(Path(home)/'pueue.yml'),
                                    *map(str, args)], text=True,
                                    stderr=subprocess.DEVNULL if quiet else None)


def task_states(home):
    """Read Pueue's durable tasks without exporting the queue over its CLI."""
    return json.loads((Path(home)/'pueue/state.json').read_text())['tasks']


def start(home=HOME):
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    with file_lock(home/'submit.lock'):
        try:
            groups = json.loads(client(home, 'group', '--json'))
            if 'kvm' not in groups:
                client(home, 'group', 'add', 'kvm')
                client(home, 'parallel', '--group', 'kvm', 2)
                client(home, 'start', '--group', 'kvm')
            return
        except subprocess.CalledProcessError:
            pass
        callback = shlex.join([sys.executable, '-m', 'tools.jobs', 'callback',
                               '{{ id }}', '--home', str(home)])
        _atomic_path, _atomic_text = home/'pueue.yml', json.dumps(dict(
            shared=dict(pueue_directory=str(home/'pueue'), runtime_directory=str(home/'pueue')),
            daemon=dict(callback='cd '+shlex.quote(str(ROOT))+' && '+callback)))
        _atomic_path = Path(_atomic_path)
        _atomic_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
            _atomic_stream.write(_atomic_text)
        os.replace(_atomic_stream.name, _atomic_path)
        state_path = home/'pueue/state.json'
        prior = json.loads(state_path.read_text()) if state_path.exists() else {}
        with (home/'pueued.log').open('ab') as log:
            subprocess.run(['pueued', '-c', str(home/'pueue.yml'), '-d'], check=True,
                           stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        # pueued forks before its socket is ready.
        for attempt in range(100):
            try:
                client(home, 'group', '--json', quiet=True)
                break
            except subprocess.CalledProcessError:
                time.sleep(.1)
        groups = json.loads(client(home, 'group', '--json'))
        # Two kvm jobs at once: a live configuration and a build each hold one
        # guest at a time, and the queue already waits for memory (operator,
        # 2026-11-13: the kvm group runs two jobs at once).
        for group, limit in [('heavy', 1), ('light', 2), ('kvm', 2)]:
            if group not in groups:
                client(home, 'group', 'add', group)
            client(home, 'parallel', '--group', group, limit)
        for identity, task in prior.get('tasks', {}).items():
            if 'Running' in task['status']:
                client(home, 'restart', '--in-place', identity)
        for group in ('heavy', 'light', 'kvm'):
            client(home, 'start', '--group', group)


def submit(spec, *, home=HOME, after=()):
    spec = dict(spec)
    spec.setdefault('memory_gib', memory_budget(spec)/GIB)
    start(home)
    home = Path(home)
    with file_lock(home/'submit.lock'):
        tasks = task_states(home)
        key = 'job-'+str(max((int(identity) for identity in tasks), default=-1)+1)
        request = home/key/'trials'/str(time.time_ns())/'request.json'
        command = shlex.join([sys.executable, '-m', 'tools.jobs', 'run', str(request), '--home', str(home)])
        identity = client(home, 'add', '--stashed', '--print-task-id', '--group',
                          spec.get('group', 'heavy'), '--priority', spec['priority'],
                          '--label', key, '--working-directory', ROOT,
                          *[arg for identity in after for arg in ('--after', identity)], '--', command).strip()
        _atomic_path, _atomic_text = request, json.dumps(dict(spec, task=identity, key=key, cleanup=True,
            scratch=str(Path('/var/tmp/ebpfos')/key)))
        _atomic_path = Path(_atomic_path)
        _atomic_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
            _atomic_stream.write(_atomic_text)
        os.replace(_atomic_stream.name, _atomic_path)
        client(home, 'enqueue', identity)
    return identity, request


def run(request, home=HOME):
    home, request = Path(home), Path(request)
    spec = json.loads(request.read_text())
    key, trial = spec['key'], request.parent
    with file_lock(home/key/'run.lock'):
        memory = subprocess.check_output(['free', '-g'], text=True)
        _atomic_path, _atomic_text = trial/'memory.txt', memory
        _atomic_path = Path(_atomic_path)
        _atomic_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
            _atomic_stream.write(_atomic_text)
        os.replace(_atomic_stream.name, _atomic_path)
        # One checkout, one kernel: a job runs its command in the shared tree (operator: "不新建 worktree, 不能 clone").
        command, cwd = spec['command'], spec['cwd']
        scratch = Path(spec.get('scratch',Path('/var/tmp/ebpfos')/key/trial.name))
        scratch.mkdir(parents=True,exist_ok=True)
        with (trial/'worker.log').open('ab') as log:
            code = limited_call(command, cwd=cwd, log=log, trial=trial,
                                budget=memory_budget(spec),
                                declared_budget=memory_budget(spec),
                                environment=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(scratch)))
        # What the job left beside what it started with: a job that runs its
        # children at a memory-derived width is only proved by this reading
        # (2026-11-12, the container went out twice on unbounded census-unit
        # processes at about 4.3 GiB each).
        (trial/'memory-after.txt').write_text(subprocess.check_output(['free', '-g'], text=True))
        return code


def task_request(task):
    argv = shlex.split(task['command'])
    return Path(argv[argv.index('run')+1])


def callback(identity, home=HOME):
    task = json.loads(client(home,'log','--json','--lines','0',str(identity)))[str(identity)]['task']
    if not task.get('label') or 'Done' not in task['status']:
        return
    request = task_request(task)
    spec = json.loads(request.read_text())
    if task['status']['Done'].get('result')=='Killed':
        reap_owned(request.parent)
    receipt = dict(job=str(identity), key=spec['key'], snapshot=spec.get('snapshot'), lane=spec.get('lane'),
                   task={name: task.get(name) for name in
                   ('command', 'path', 'group', 'priority', 'status')},
                   ended=time.time(), returncode=0 if 'Success' in str(task['status']) else 1)
    text = json.dumps(receipt)+chr(10)
    _atomic_path, _atomic_text = request.parent/'receipt.json', text
    _atomic_path = Path(_atomic_path)
    _atomic_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
        _atomic_stream.write(_atomic_text)
    os.replace(_atomic_stream.name, _atomic_path)
    # A finished job keeps its work: nothing is deleted to be rebuilt later
    # (operator, 2026-11-07: "任何脚本也都不应该删掉东西重新构建").
    return receipt
