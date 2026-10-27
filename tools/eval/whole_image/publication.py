"""One durable WK publication phase across all background publishers."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import time

INTERVAL = 30 * 60


def git_running():
    for entry in Path('/proc').glob('[0-9]*/comm'):
        try:
            name = entry.read_text().strip()
            if name == 'git' or name.startswith('git-'):
                state = (entry.parent/'stat').read_text().rsplit(')', 1)[1].split()[0]
                if state not in ('Z', 'X'):
                    return True
        except FileNotFoundError:
            continue
        except PermissionError:
            return True
    return False


def index_ready(root, *, gitdir=None):
    lock = (Path(gitdir) if gitdir is not None else Path(root)/'.git')/'index.lock'
    try:
        before = lock.stat()
    except FileNotFoundError:
        return
    if time.time()-before.st_mtime > 600 and not git_running():
        try:
            current = lock.stat()
            if (current.st_ino, current.st_mtime_ns) == (before.st_ino, before.st_mtime_ns):
                lock.unlink()
        except FileNotFoundError:
            return
    if lock.exists():
        raise RuntimeError('Git index lock is active or not yet stale; retained publication will retry')


def git(root, *args):
    for attempt in range(6):
        index_ready(root)
        result = subprocess.run(['git', *args], cwd=root, capture_output=True)
        if result.returncode == 0:
            return result.stdout
        if b'index.lock' not in result.stderr and b'cannot lock ref' not in result.stderr:
            break
    raise RuntimeError('WK phase publication failed: '+(result.stdout+result.stderr).decode(errors='replace'))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def relative_name(root, name):
    name=Path(name)
    return str(name.relative_to(Path(root).absolute())) if name.is_absolute() else str(name)


def state_path(root):
    return root/'.build/wk-whole-kernel/publication.json'


def save(path, state):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, sort_keys=True))
    temporary.replace(path)


@contextmanager
def locked(root):
    path = state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix('.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield path


def last_publication(root):
    # Include manual WK steps and the old publishers, not only this service.
    rows = git(root, 'log', '-1000', '--format=%ct %s').decode().splitlines()
    return max((float(row.split(' ', 1)[0]) for row in rows
                if row.split(' ', 1)[1].lower().startswith('wk:')), default=0)


def published(root, paths, revision='origin/main'):
    for path, expected in paths.items():
        path=relative_name(root,path)
        if expected is None:
            if git(root, 'ls-tree', '--name-only', revision, '--', path):
                return False
            continue
        try:
            actual = git(root, 'show', revision+':'+path)
        except RuntimeError:
            return False
        if digest(actual) != expected:
            return False
    return True


def _push(root, path, state, now):
    receipt = state['committed']
    try:
        git(root, 'pull', '--rebase', 'origin', 'main')
    except RuntimeError as error:
        # A shared dirty checkout cannot rebase. A checked fast-forward push
        # still preserves those edits when upstream is already included.
        if not any(text in str(error).lower() for text in (
                'you have unstaged changes', 'your index contains uncommitted changes')):
            raise
        git(root, 'fetch', 'origin')
        git(root, 'merge-base', '--is-ancestor', 'origin/main', 'HEAD')
    original = receipt['commit']
    if subprocess.run(['git', 'merge-base', '--is-ancestor', original, 'HEAD'],
                      cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        rebased = git(root, 'rev-parse', 'HEAD').decode().strip()
        if not published(root, receipt['paths'], rebased):
            raise RuntimeError('Rebase changed committed evidence; retained receipt needs readback')
        receipt['commit'] = rebased
        save(path, state)
    try:
        git(root, 'push', 'origin', 'main')
    except RuntimeError as error:
        # Another lane's push may already contain this phase.
        try:
            git(root, 'merge-base', '--is-ancestor', receipt['commit'], 'origin/main')
        except RuntimeError:
            raise error
    git(root, 'merge-base', '--is-ancestor', receipt['commit'], 'origin/main')
    for name, expected in receipt['paths'].items():
        if not published(root, {name:expected}, receipt['commit']):
            raise RuntimeError('WK committed phase differs from selected evidence: '+name)
        if state['paths'].get(name) == expected:
            state['paths'].pop(name, None)
    for note in receipt.get('notes', []):
        if note in state.get('notes', []):
            state['notes'].remove(note)
    state['last'] = max(state.get('last', 0), now)
    state.pop('committed')
    save(path, state)
    return receipt['commit']


def _flush(root, path, state, now, completed_run=None):
    # Retry an existing commit's push even during cooldown; never commit twice.
    if state.get('committed'):
        _push(root, path, state, now)
        return True
    paths = state.get('paths', {})
    if not paths:
        return False
    # An owned-row publisher has a concrete shared-document step pending.
    # Let it take the next interval rather than repeatedly losing to this
    # watcher. Kernel releases this lock if that worker exits or is stopped.
    with state_path(root).with_name('publication-owned.lock').open('a') as priority:
        try:
            fcntl.flock(priority, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
    # Every WK publisher shares this limit, including completed full runs.
    # The state timestamp avoids even a Git history read during cooldown.
    if now-state.get('last', 0) < INTERVAL:
        return False
    if now-last_publication(root) < INTERVAL:
        return False
    # A changed shared file must be submitted again; never overwrite its edits.
    for name, expected in paths.items():
        source = root/name
        if expected is None:
            unchanged = not source.exists()
        else:
            unchanged = source.is_file() and digest(source.read_bytes()) == expected
        if not unchanged:
            raise RuntimeError('WK pending publication changed before batching: '+name)
    selected = sorted(paths)
    git(root, 'add', '--', *selected)
    git(root, 'diff', '--cached', '--check', '--', *selected)
    difference = subprocess.run(['git', 'diff', '--cached', '--quiet', '--', *selected], cwd=root)
    if difference.returncode not in (0, 1):
        raise RuntimeError('WK staged phase comparison failed')
    if difference.returncode == 1:
        message = 'WK: publish batched lane evidence and verified steps'
        notes = list(state.get('notes', []))
        if notes:
            message += '\n\n' + '\n'.join(notes)
        output = git(root, 'commit', '--only', '-m', message, '--', *selected)
        import re
        match = re.search(rb'\[main ([0-9a-f]+)\]', output)
        if not match:
            raise RuntimeError('WK phase commit identity unavailable: '+output.decode())
        commit = match[1].decode()
        # Save before push, preserving retry state and raw on a failed push.
        state['committed'] = dict(commit=commit, paths=dict(paths), notes=notes)
        state['last'] = now
        save(path, state)
        _push(root, path, state, now)
    else:
        # A completed no-change flush also holds the shared mutation interval.
        # Otherwise unchanged reporters stage/push again on every watch tick.
        state['committed'] = dict(commit=git(root, 'rev-parse', 'HEAD').decode().strip(),
                                  paths=dict(paths), notes=list(state.get('notes', [])))
        state['last'] = now
        save(path, state)
        _push(root, path, state, now)
    return True


def submit_locked(root, path, paths, *, completed_run=None, now=None, note=None, removed=()):
    """Submit under locked(root); explicitly name extracts retired by the writer."""
    root = Path(root)
    state = json.loads(path.read_text()) if path.exists() else dict(paths={})
    requested = {}
    for name in removed:
        name = relative_name(root,name)
        state.setdefault('paths',{}).pop(str(root.absolute()/name),None)
        if (root/name).exists():
            raise ValueError('WK explicitly retired path still exists: '+name)
        # The writer explicitly reports a superseded extract. Tracked extracts
        # need a committed deletion; unpublished queued names need no pathspec.
        if git(root, 'ls-files', '--', name):
            requested[name] = None
        else:
            state.setdefault('paths', {}).pop(name, None)
    for name in paths:
        name = relative_name(root,name)
        state.setdefault('paths',{}).pop(str(root.absolute()/name),None)
        source = root/name
        if source.suffix == '.csv' and source.stat().st_size > 1_000_000:
            raise ValueError('WK evidence CSV exceeds 1 MB: '+name)
        requested[name] = digest(source.read_bytes())
    state.setdefault('paths', {}).update(requested)
    if note and note not in state.setdefault('notes', []):
        state['notes'].append(note)
    save(path, state)
    try:
        _flush(root, path, state, time.time() if now is None else now, completed_run)
        ready = published(root, requested)
        return ready and (not note or note not in json.loads(path.read_text()).get('notes', []))
    except RuntimeError as error:
        # The durable submission already exists. A publishing failure must
        # leave measurements running and raw evidence retained for retry.
        import sys
        receipt = dict(error=str(error), submitted=sorted(requested), time=time.time())
        path.with_name('publication-error.json').write_text(json.dumps(receipt))
        print(str(error)+'; evidence remains queued', file=sys.stderr, flush=True)
        return False


def submit(root, paths, *, completed_run=None, now=None, note=None, removed=()):
    """Queue exact selected paths; defer without stopping compilation or KVM."""
    root = Path(root)
    with locked(root) as path:
        return submit_locked(root, path, paths, completed_run=completed_run, now=now, note=note, removed=removed)


def flush(root, now=None):
    root = Path(root)
    with locked(root) as path:
        if not path.exists():
            return False
        state = json.loads(path.read_text())
        return _flush(root, path, state, time.time() if now is None else now)


def main():
    import argparse
    import os
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    loaded = Path(__file__).stat().st_mtime_ns
    while True:
        if args.watch and Path(__file__).stat().st_mtime_ns != loaded:
            os.execv(sys.executable, sys.orig_argv)
        try:
            if flush(root):
                print('WK phase publication flushed', flush=True)
        except RuntimeError as error:
            print(str(error), flush=True)
        if not args.watch:
            break
        time.sleep(30)
