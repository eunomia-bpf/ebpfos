"""Retire the scratch work of ended queue jobs. Source snapshots are gone: one checkout and one kernel per Workspace."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
from tools.common import file_lock

ROOT = Path(__file__).resolve().parents[3]



def discard(path):
    """Remove an ended snapshot without following its generated-output links."""
    if path.is_symlink():
        path.unlink()
        return
    for directory, dirs, files in os.walk(path):
        os.chmod(directory, 0o700)
    shutil.rmtree(path)


def source_files(repository, tree):
    for row in subprocess.check_output(['git','-C',str(repository),'ls-tree','-rz',tree]).split(b'\0'):
        if row:
            header, name = row.split(b'\t',1)
            mode, kind, oid = header.split()
            if kind == b'blob' and mode != b'120000':
                yield os.fsdecode(name), mode.decode()+'-'+oid.decode()


def gc(home=None, *, dry_run=False):
    """Retain live dependencies and pinned cohorts; retire ended job work."""
    from tools.jobs import HOME, client, task_request
    home = Path(home or HOME)
    store = home.parent
    removed = []
    with file_lock(home/'submit.lock'), file_lock(store/'gc.lock'):
        tasks = json.loads(client(home,'status','--json'))['tasks']
        records, kept = [], []
        live_requests = {task_request(task): task for task in tasks.values()
                         if task.get('label')}
        # Removed Pueue tasks still have receipts and rebuildable work. Walk
        # requests rather than keeping their orphaned folders forever.
        for request in home.glob('*/trials/*/request.json'):
            spec = json.loads(request.read_text())
            argv = spec.get('argv', [])
            def argument(name, default):
                return Path(argv[argv.index('--'+name)+1]) if '--'+name in argv else default
            work = argument('work', home/spec['key']/'work')
            raw = argument('raw', request.parent/'raw')
            task = live_requests.get(request)
            active = task is not None and 'Done' not in task['status']
            with (home/spec['key']/'run.lock').open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    active = True
            record = dict(spec=spec, work=work, raw=raw, request=request, active=active)
            records.append(record)
            if active:
                kept.append(record)
        def paths(value):
            if isinstance(value,dict):
                for child in value.values(): yield from paths(child)
            elif isinstance(value,list):
                for child in value: yield from paths(child)
            elif isinstance(value,str):
                value = value.split('=',1)[-1]
                if value.startswith('/'): yield Path(value)
        protected = {record['work'] for record in kept}
        for record in kept:
            protected.update(paths(dict(record['spec'], scratch=None)))
        for pin in (store/'pins').glob('*.json'):
            protected.update(paths(json.loads(pin.read_text())))
        def pinned(path):
            return any(reference == path or reference.is_relative_to(path) or path.is_relative_to(reference)
                       for reference in protected)
        # A live replay can reference an older cohort's work through its argv.
        # Keep that cohort's source dependencies too.
        while True:
            before = len(protected)
            for record in records:
                if record['work'] == home/record['spec']['key']/'work' and pinned(record['work']):
                    protected.update(paths(dict(record['spec'],scratch=None)))
                    shared = record['raw']/'shared-native.json'
                    if shared.exists():
                        dependencies = json.loads(shared.read_text())
                        protected.update(paths(dependencies))
                        command = Path(dependencies['work']).parent/'raw/native-command.json'
                        if command.exists():
                            protected.update(paths(json.loads(command.read_text())))
            if len(protected) == before:
                break
        candidates = list((store/'snapshots').glob('*/source-state.json'))
        for state_path in candidates:
            if pinned(state_path.parent):
                state = json.loads(state_path.read_text())
                if 'kernel' in state:
                    protected.add(store/'kernel'/state['kernel']['tree'])
        for stage in (store/'native').glob('*'):
            lock_path = stage/'lock'
            if not lock_path.exists():
                continue
            with lock_path.open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    protected.add(stage/'build')
                    command = stage/'raw/native-command.json'
                    if command.exists():
                        protected.update(paths(json.loads(command.read_text())))
        targets = {record['work'] for record in records
                   if record['work'].parent.parent == home and record['work'].name == 'work'}
        targets.update(state.parent for state in candidates if not pinned(state.parent))
        targets.update((store/'native').glob('*/build'))
        targets.update(path for path in (store/'kernel').glob('*')
                       if path.is_dir() and not path.name.startswith('.'))
        for path in sorted(targets):
            if path.exists() and not pinned(path):
                removed.append(str(path))
                if path.parent.parent == store/'native' and path.name == 'build':
                    with (path.parent/'lock').open('a') as lock:
                        try:
                            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        except BlockingIOError:
                            removed.pop()
                            continue
                        if not dry_run: discard(path)
                elif not dry_run:
                    discard(path)
        for blob in (store/'snapshot-files').glob('*/*'):
            if blob.is_file() and blob.stat().st_nlink == 1:
                removed.append(str(blob))
                if not dry_run: blob.unlink()
        for record in records:
            scratch = Path(record['spec'].get('scratch',Path('/var/tmp/ebpfos')/record['spec']['key']/record['request'].parent.name))
            if not record['active'] and scratch.exists() and not pinned(scratch):
                removed.append(str(scratch))
                if not dry_run: shutil.rmtree(scratch)
    return removed
