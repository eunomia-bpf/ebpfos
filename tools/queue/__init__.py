"""Thin Pueue adapter for frozen builds, resource admission and lane wake-up."""
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import select
import shlex
import subprocess
import sys
import tempfile
import time

from tools.eval.function_table import atomic

ROOT = Path(__file__).resolve().parents[2]
HOME = Path('/workspaces/store/queue')
GIB = 1024 ** 3


def client(home, *args):
    return subprocess.check_output(['pueue', '-c', str(Path(home)/'pueue.yml'),
                                    *map(str, args)], text=True)


def start(home=HOME):
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    with (home/'submit.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            return json.loads(client(home, 'status', '--json'))
        except subprocess.CalledProcessError:
            pass
        callback = shlex.join([sys.executable, '-m', 'tools.queue', 'callback',
                               '{{ id }}', '--home', str(home)])
        atomic(home/'pueue.yml', json.dumps(dict(
            shared=dict(pueue_directory=str(home/'pueue'), runtime_directory=str(home/'pueue')),
            daemon=dict(callback='cd '+shlex.quote(str(ROOT))+' && '+callback))))
        state_path = home/'pueue/state.json'
        prior = json.loads(state_path.read_text()) if state_path.exists() else {}
        subprocess.run(['pueued', '-c', str(home/'pueue.yml'), '-d'], check=True)
        # pueued forks before its socket is ready.
        for attempt in range(100):
            try:
                state = json.loads(client(home, 'status', '--json'))
                break
            except subprocess.CalledProcessError:
                time.sleep(.1)
        else:
            raise RuntimeError('pueued did not open its socket')
        groups = json.loads(client(home, 'group', '--json'))
        for group, limit in [('heavy', 1), ('light', 2)]:
            if group not in groups:
                client(home, 'group', 'add', group)
            client(home, 'parallel', '--group', group, limit)
        for identity, task in prior.get('tasks', {}).items():
            if 'Running' in task['status']:
                client(home, 'restart', '--in-place', identity)
        for group in ('heavy', 'light'):
            client(home, 'start', '--group', group)
        return json.loads(client(home, 'status', '--json'))


def submit(spec, *, home=HOME, lane=None):
    start(home)
    encoded = json.dumps(spec, sort_keys=True)
    key = hashlib.sha256(encoded.encode()).hexdigest()
    home = Path(home)
    with (home/'submit.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        tasks = json.loads(client(home, 'status', '--json'))['tasks']
        for identity, task in tasks.items():
            if task['label'] == key and 'Done' not in task['status']:
                raise RuntimeError('key already queued: '+key+' (Pueue '+identity+')')
        command = shlex.join([sys.executable, '-m', 'tools.queue', 'run', key, '--home', str(home)])
        identity = client(home, 'add', '--stashed', '--print-task-id', '--group',
                          spec.get('group', 'heavy'), '--priority', spec['priority'],
                          '--label', key, '--working-directory', ROOT, command).strip()
        atomic(home/key/'request.json', json.dumps(dict(spec, task=identity, key=key,
                                                       lane=str(lane) if lane else None)))
        client(home, 'enqueue', identity)
    return identity


def submit_rung(args, *, root=ROOT, home=HOME):
    from tools.eval.whole_image.rebuild_snapshot import snapshot
    revision = subprocess.check_output(['git', 'rev-parse', args.commit],
                                       cwd=root, text=True).strip()
    patches = [Path(p).read_bytes() for p in args.patch]
    if args.kernel_source.resolve() != (root/'kernel').resolve():
        kernel = subprocess.check_output(['git', '-C', str(args.kernel_source),
                                          'rev-parse', 'HEAD'], text=True).strip()
        original = subprocess.check_output(['git', 'rev-parse', revision+':kernel'],
                                           cwd=root, text=True).strip()
        patches.append(('diff --git a/kernel b/kernel\nindex '+original+'..'+kernel+
                        ' 160000\n--- a/kernel\n+++ b/kernel\n@@ -1 +1 @@\n-Subproject commit '+
                        original+'\n+Subproject commit '+kernel+'\n').encode())
    kernel_patches = [Path(p).read_bytes() for p in args.kernel_patch]
    request = dict(commit=revision,
                   patches=[hashlib.sha256(p).hexdigest() for p in patches],
                   kernel_patches=[hashlib.sha256(p).hexdigest() for p in kernel_patches])
    source_key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
    source, state = snapshot(root, revision, Path(home).parent/'snapshots'/source_key,
                             patches=patches, kernel_patches=kernel_patches)
    argv = ['--rung', args.rung, '--jobs', str(args.jobs), '--out', str(args.out.resolve()),
            '--kernel-source', str(source/'kernel')]
    for name in ('raw', 'work'):
        if getattr(args, name) is not None:
            argv += ['--'+name, str(getattr(args, name).resolve())]
    spec = dict(snapshot=str(source), python=sys.executable, source_state=str(source.parent/'source-state.json'),
                argv=argv, priority=100-int(args.rung.split('-', 1)[0]))
    identity = submit(spec, home=home, lane=args.lane)
    print(json.dumps(dict(job=identity, state='submitted', snapshot=str(source),
                          receipt=str(Path(home)/identity), lane=str(args.lane) if args.lane else None)))
    return 0


def run(key, home=HOME):
    home = Path(home)
    spec = json.loads((home/key/'request.json').read_text())
    trial = home/key/'trials'/spec['task']
    trial.mkdir(parents=True, exist_ok=True)
    with (home/key/'run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        while True:
            memory = subprocess.check_output(['free', '-g'], text=True)
            free = int(memory.splitlines()[1].split()[-1])
            disk = os.statvfs('/workspaces')
            # Old-path jobs finish unchanged and consume the heavy slot too.
            processes = subprocess.check_output(['ps', '-eo', 'args='], text=True)
            legacy = any(any(word in line for word in
                         ('compile-source', 'tools.aot.build', 'qemu-system-', 'ld.lld',
                          'tools.eval measure')) for line in processes.splitlines())
            if free >= 12 and disk.f_bavail*disk.f_frsize >= 20*GIB and not legacy:
                break
            time.sleep(30)
        atomic(trial/'memory.txt', memory)
        argv = list(spec['argv'])
        for name, path in [('work', home/key/'work'), ('raw', trial/'raw')]:
            if '--'+name not in argv:
                argv += ['--'+name, str(path)]
        argv += ['--queue-job', str(trial)]
        command = [spec['python'], '-m', 'tools.eval', 'measure', *argv]
        with (trial/'worker.log').open('ab') as log:
            return subprocess.call(command, cwd=spec['snapshot'], stdout=log,
                                   stderr=log, stdin=subprocess.DEVNULL,
                                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))


def callback(identity, home=HOME):
    home = Path(home)
    task = json.loads(client(home, 'status', '--json'))['tasks'][str(identity)]
    key = task.get('label')
    if not key or not (home/key/'request.json').exists():
        return
    spec = json.loads((home/key/'request.json').read_text())
    receipt = dict(job=str(identity), key=key, snapshot=spec['snapshot'], task={name: task.get(name) for name in
                   ('command', 'path', 'group', 'priority', 'status')},
                   ended=time.time(), returncode=0 if 'Success' in str(task['status']) else 1)
    text = json.dumps(receipt)+'\\n'
    atomic(home/key/'trials'/str(identity)/'receipt.json', text)
    if spec.get('lane'):
        atomic(Path(spec['lane'])/('job-'+str(identity)+'.json'), text)
    return receipt


def wait(identity, lane, *, home=HOME):
    start(home)
    directory = Path(lane)
    directory.mkdir(parents=True, exist_ok=True)
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(os.O_CLOEXEC)
    if fd < 0:
        raise OSError(ctypes.get_errno(), 'inotify')
    try:
        if libc.inotify_add_watch(fd, os.fsencode(directory), 0x80 | 0x100) < 0:
            raise OSError(ctypes.get_errno(), 'watch completion')
        client(home, 'wait', '--quiet', identity)
        path = directory/('job-'+str(identity)+'.json')
        # A daemon can die after recording Done but before dispatching its hook.
        if not path.exists():
            callback(identity, home)
        while not path.exists():
            select.select([fd], [], [])
            os.read(fd, 65536)
        return json.loads(path.read_text())
    finally:
        os.close(fd)
