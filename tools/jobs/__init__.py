"""Thin Pueue adapter for frozen builds, resource admission and lane wake-up."""
import base64
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
import tempfile
import resource
import signal

from tools.common import file_lock

ROOT = Path(__file__).resolve().parents[2]
HOME = Path('/workspaces/store/queue')
GIB = 1024 ** 3


def memory_budget(spec, *, available_gib=None, reserve_gib=12):
    declared = int(float(spec.get('memory_gib', {'heavy': 40, 'kvm': 12, 'light': 4}[
        spec.get('group', 'heavy')])) * GIB)
    return declared if available_gib is None else min(declared, max(0, available_gib-reserve_gib)*GIB)


def limited_call(command, *, cwd, log, environment, budget, trial, interval=.2,
                 cgroup_root=Path('/sys/fs/cgroup'), declared_budget=None):
    """Keep one job's allocation failure inside its process group/cgroup."""
    from tools.aot.step_profile import process_tree_memory
    group = None
    failure = None
    try:
        relative = next(line.split(':', 2)[2] for line in
                        Path('/proc/self/cgroup').read_text().splitlines() if line.startswith('0::'))
        parent = cgroup_root/relative.lstrip('/')
        group = parent/('ebpfos-'+trial.parent.parent.name+'-'+trial.name)
        group.mkdir(exist_ok=True)
        if not (group/'memory.max').exists():
            (parent/'cgroup.subtree_control').write_text('+memory')
        (group/'memory.max').write_text(str(budget))
        (group/'memory.swap.max').write_text('0')
        (group/'memory.oom.group').write_text('1')
    except (OSError, StopIteration) as error:
        failure = str(error)
        group = None
    result = dict(budget_bytes=budget, declared_budget_bytes=budget if declared_budget is None else declared_budget,
                  mechanism='cgroup-v2' if group else 'prlimit-as-and-tree-pss',
                  cgroup=str(group) if group else None, cgroup_unavailable=failure)
    def limits():
        # Inherited by every child; PSS supervision also bounds their sum when
        # the container cannot delegate its memory controller.
        resource.setrlimit(resource.RLIMIT_AS, (budget, budget))
        if group:
            (group/'cgroup.procs').write_text(str(os.getpid()))
    peak = proportional_peak = fallbacks = 0
    exceeded = False
    with (trial/'memory-limit.jsonl').open('a') as evidence:
        evidence.write(json.dumps(dict(result, event='start'))+'\n'); evidence.flush()
        child = subprocess.Popen(command, cwd=cwd, stdout=log, stderr=log,
                                 stdin=subprocess.DEVNULL, env=environment,
                                 start_new_session=True, preexec_fn=limits)
        # An external kill (the queue stopping the job) reaches this process
        # only; the session Popen started keeps running, so its make and
        # compiler children outlive the receipt and keep the tree lock. Kill
        # the whole session before letting the signal through (measured
        # 2026-11-13: a cancelled job's 51 descendants still held tree.lock).
        previous = {}
        def reap(signal_number, frame):
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            handler = previous.get(signal_number)
            if callable(handler):
                handler(signal_number, frame)
            else:
                signal.signal(signal_number, signal.SIG_DFL)
                os.kill(os.getpid(), signal_number)
        for signal_number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            previous[signal_number] = signal.signal(signal_number, reap)
        while child.poll() is None:
            sample = process_tree_memory(child.pid)
            peak = max(peak, sample['rss_kib']*1024)
            proportional_peak = max(proportional_peak, sample['pss_kib']*1024)
            fallbacks = max(fallbacks, sample['pss_fallback_processes'])
            if not group and sample['pss_kib']*1024 > budget:
                exceeded = True
                # This session belongs only to the queued job and its children.
                os.killpg(child.pid, signal.SIGKILL)
                break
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
        if group:
            result['memory_peak_bytes'] = int((group/'memory.peak').read_text())
            result['memory_events'] = (group/'memory.events').read_text()
        evidence.write(json.dumps(dict(result, event='end'))+'\n')
    return result['returncode']


def client(home, *args, quiet=False):
    return subprocess.check_output(['pueue', '-c', str(Path(home)/'pueue.yml'),
                                    *map(str, args)], text=True,
                                    stderr=subprocess.DEVNULL if quiet else None)


def start(home=HOME):
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    with file_lock(home/'submit.lock'):
        try:
            client(home, 'status', '--json', quiet=True)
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
                client(home, 'status', '--json', quiet=True)
                break
            except subprocess.CalledProcessError:
                time.sleep(.1)
        else:
            raise RuntimeError('pueued did not open its socket')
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
        tasks = json.loads(client(home, 'status', '--json'))['tasks']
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
    from tools.eval.whole_image.rebuild_snapshot import snapshot
    home, request = Path(home), Path(request)
    spec = json.loads(request.read_text())
    key, trial = spec['key'], request.parent
    minimum_memory, minimum_disk, minimum_scratch = (
        (2, 2, 2) if spec.get('group') == 'light' else (12, 20, 15))
    with file_lock(home/key/'run.lock'):
        while True:
            memory = subprocess.check_output(['free', '-g'], text=True)
            free = int(memory.splitlines()[1].split()[-1])
            disk = os.statvfs('/workspaces')
            scratch = os.statvfs('/var/tmp')
            if (free > minimum_memory and disk.f_bavail*disk.f_frsize >= minimum_disk*GIB
                    and scratch.f_bavail*scratch.f_frsize >= minimum_scratch*GIB):
                break
            time.sleep(30)
        _atomic_path, _atomic_text = trial/'memory.txt', memory
        _atomic_path = Path(_atomic_path)
        _atomic_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
            _atomic_stream.write(_atomic_text)
        os.replace(_atomic_stream.name, _atomic_path)
        if 'snapshot' in spec:
            snapshot(ROOT, spec['commit'], Path(spec['snapshot']).parent,
                     patches=[base64.b64decode(p) for p in spec.get('patches', [])],
                     kernel_patches=[base64.b64decode(p) for p in spec.get('kernel_patches', [])])
        if 'command' in spec:
            command, cwd = spec['command'], spec['cwd']
        else:
            argv = list(spec['argv'])
            for name, path in [('work', home/key/'work'), ('raw', trial/'raw')]:
                if '--'+name not in argv:
                    argv += ['--'+name, str(path)]
            argv += ['--queue-job', str(trial)]
            command = [spec['python'], '-m', 'tools.eval', 'measure', *argv]
            cwd = spec['snapshot']
        scratch = Path(spec.get('scratch',Path('/var/tmp/ebpfos')/key/trial.name))
        scratch.mkdir(parents=True,exist_ok=True)
        with (trial/'worker.log').open('ab') as log:
            code = limited_call(command, cwd=cwd, log=log, trial=trial,
                                budget=memory_budget(spec, available_gib=free, reserve_gib=minimum_memory),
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
    task = json.loads(client(home, 'status', '--json'))['tasks'][str(identity)]
    if not task.get('label') or 'Done' not in task['status']:
        return
    request = task_request(task)
    spec = json.loads(request.read_text())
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
