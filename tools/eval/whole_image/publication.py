"""One durable WK publication phase across all background publishers."""
from contextlib import contextmanager
import fcntl
import json
import os
import shutil
import tempfile
from pathlib import Path
import subprocess
import time
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import file_lock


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


def contents(data):
    return data.decode()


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
    with file_lock(path.with_suffix('.lock')):
        yield path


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
        if actual.decode() != expected:
            return False
    return True


def integrate_remote(root, revision='origin/main'):
    """Integrate fetched commits through Git's worktree-aware tree update.

    A copied index preserves staged changes and its cached file information.
    Git merges incoming changes with the staged and unstaged trees separately.
    read-tree -m -u refreshes the checkout before installing the merged index;
    conflicting drafts receive Git's normal refusal without moving either.
    """
    from tools.eval.whole_image.owned_rows import _git
    root = Path(root)
    head = _git(root, 'rev-parse', 'HEAD').decode().strip()
    remote = _git(root, 'rev-parse', revision).decode().strip()
    def ancestor(first, second):
        result = subprocess.run(['git', 'merge-base', '--is-ancestor', first, second],
                                cwd=root, capture_output=True)
        if result.returncode not in (0, 1):
            raise RuntimeError(result.stderr.decode(errors='replace'))
        return result.returncode == 0
    if ancestor(remote, head):
        return head
    if ancestor(head, remote):
        tree = _git(root, 'rev-parse', remote + '^{tree}').decode().strip()
        commit = remote
    else:
        tree = _git(root, 'merge-tree', '--write-tree', head, remote).decode().splitlines()[0]
        subject = _git(root, 'log', '-1', '--format=%s', head).decode().strip()
        lane = subject.partition(':')[0] if ':' in subject else 'AUDIT'
        commit = _git(root, 'commit-tree', tree, '-p', head, '-p', remote,
                      data=(lane + ': integrate upstream preserving shared edits\n').encode()).decode().strip()
    gitdir = Path(_git(root, 'rev-parse', '--absolute-git-dir').decode().strip())
    index_ready(root, gitdir=gitdir)
    lock = gitdir / 'index.lock'
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    temporary = None
    try:
        descriptor, name = tempfile.mkstemp(prefix='integrate-index-', dir=gitdir)
        os.close(descriptor)
        temporary = Path(name)
        shutil.copy2(gitdir / 'index', temporary)
        if _git(root, 'rev-parse', 'HEAD').decode().strip() != head:
            raise RuntimeError('HEAD changed during upstream integration; retry from its new state')
        staged = _git(root, 'write-tree', index=temporary).decode().strip()
        dirty = _git(root, 'diff-files', '--no-renames', '--name-only', '-z',
                     '--ignore-submodules=all', index=temporary).split(b'\0')
        dirty = [path.decode() for path in dirty if path]
        if dirty:
            _git(root, 'add', '--', *dirty, index=temporary)
        working = _git(root, 'write-tree', index=temporary).decode().strip()
        if staged != _git(root, 'rev-parse', head+'^{tree}').decode().strip() or dirty:
            # Unreferenced commits give Git the exact bases for both layers.
            # Their trees never enter the published commit: drafts remain
            # staged/unstaged relative to the incoming history as before.
            staged_commit = _git(root, 'commit-tree', staged, '-p', head,
                                 data=b'COMPILER: staged merge input\n').decode().strip()
            staged_tree = _git(root, 'merge-tree', '--write-tree', commit,
                               staged_commit).decode().splitlines()[0]
            staged_merge = _git(root, 'commit-tree', staged_tree, '-p', staged_commit,
                                '-p', commit, data=b'COMPILER: staged merge result\n').decode().strip()
            working_commit = _git(root, 'commit-tree', working, '-p', staged_commit,
                                  data=b'COMPILER: unstaged merge input\n').decode().strip()
            working_tree = _git(root, 'merge-tree', '--write-tree', staged_merge,
                                working_commit).decode().splitlines()[0]
            # Both merges must succeed before any working file changes.
            _git(root, 'read-tree', '--no-recurse-submodules', '-m', '-u',
                 working, working_tree, index=temporary)
            _git(root, 'read-tree', '-m', working_tree, staged_tree, index=temporary)
        else:
            _git(root, 'read-tree', '--no-recurse-submodules', '-m', '-u',
                 head, tree, index=temporary)
        _git(root, 'update-ref', '-m', 'integrate upstream with worktree refresh', 'HEAD', commit, head)
        os.replace(temporary, gitdir / 'index')
        temporary = None
        return commit
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
            temporary.with_name(temporary.name + '.lock').unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


def _push(root, path, state, now):
    receipt = state['committed']
    try:
        git(root, 'pull', '--rebase', 'origin', 'main')
    except RuntimeError as error:
        # A shared dirty checkout cannot rebase. Integrate through a
        # worktree-aware tree update rather than moving only refs/index.
        if not any(text in str(error).lower() for text in (
                'you have unstaged changes', 'your index contains uncommitted changes')):
            raise
        git(root, 'fetch', 'origin')
        integrate_remote(root)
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
    # Retry a pending push without making another commit.
    if state.get('committed'):
        _push(root, path, state, now)
        return True
    paths = state.get('paths', {})
    if not paths:
        return False
    # An owned-row publisher has a concrete shared-document step pending.
    # The kernel releases its lock if that worker exits or is stopped.
    with state_path(root).with_name('publication-owned.lock').open('a') as priority:
        try:
            fcntl.flock(priority, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
    # A changed shared file must be submitted again; never overwrite its edits.
    for name, expected in paths.items():
        source = root/name
        if expected is None:
            unchanged = not source.exists()
        else:
            unchanged = source.is_file() and source.read_text() == expected
        if not unchanged:
            raise RuntimeError('WK pending publication changed before batching: '+name)
    selected = sorted(paths)
    git(root, 'add', '--', *selected)
    git(root, 'diff', '--cached', '--check', '--', *selected)
    difference = subprocess.run(['git', 'diff', '--cached', '--quiet', '--', *selected], cwd=root)
    if difference.returncode not in (0, 1):
        raise RuntimeError('WK staged phase comparison failed')
    if difference.returncode == 1:
        message = 'WK: publish verified lane evidence'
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
        # Confirm the queued paths are already published before clearing them.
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
        requested[name] = source.read_text()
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
