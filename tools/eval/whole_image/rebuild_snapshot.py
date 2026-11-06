"""Export immutable queued source snapshots and retire unneeded build data."""
import fcntl
import hashlib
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


def kernel_source(repository, tree, store=Path('/workspaces/store/kernel')):
    """Keep debug-info source paths stable across repository snapshots."""
    target = Path(store)/tree
    target.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(target.with_suffix('.lock')):
        if target.is_dir():
            return target
        temporary = Path(tempfile.mkdtemp(prefix='.'+tree+'-', dir=target.parent))
        try:
            process = subprocess.Popen(['git', '-C', str(repository), 'archive', tree],
                                       stdout=subprocess.PIPE)
            try:
                with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
                    archive.extractall(temporary, filter='data')
            finally:
                process.stdout.close()
                status = process.wait()
            if status:
                raise subprocess.CalledProcessError(status, process.args)
            for directory, dirs, files in os.walk(temporary):
                for name in files:
                    path = Path(directory)/name
                    if not path.is_symlink():
                        path.chmod(path.stat().st_mode & ~0o222)
                os.chmod(directory, Path(directory).stat().st_mode & ~0o222)
            temporary.rename(target)
        finally:
            if temporary.exists():
                discard(temporary)
    return target



def snapshot(root, revision, destination, patches=(), kernel_patches=()):
    """Export immutable job sources and return ``(source_path, source_state)``.

    Patch bytes (or files read once here) are applied to private Git indexes, never to the
    shared checkout. Submodules come from their recorded commits, recursively.
    The dedicated destination is published only after all sources are ready;
    reentry accepts the same inputs and never repairs a live source tree.
    """
    root, destination = Path(root).resolve(), Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    def patched_tree(repository, commit, files):
        records = []
        with tempfile.TemporaryDirectory(prefix='ebpfos-index-') as temporary:
            env = dict(os.environ, GIT_INDEX_FILE=str(Path(temporary)/'index'))
            subprocess.check_output(['git', '-C', str(repository), *('read-tree', commit)], input=None, env=env)
            for index, path in enumerate(files):
                data = path if isinstance(path, bytes) else Path(path).read_bytes()
                subprocess.check_output(['git', '-C', str(repository), *('apply', '--cached', '--whitespace=nowarn', '-')], input=data, env=env)
                records.append((dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data)), data))
            tree = subprocess.check_output(['git', '-C', str(repository), *('write-tree',)], input=None, env=env).decode().strip()
        return tree, records

    commit = subprocess.check_output(['git', '-C', str(root), *('rev-parse', '--verify', '--end-of-options', str(revision) + '^{commit}')], input=None, env=None).decode().strip()
    tree, parent_patches = patched_tree(root, commit, patches)
    entries = []

    def collect(repository, commit, tree, prefix):
        entries.append(dict(path=prefix, commit=commit, tree=tree))
        for row in subprocess.check_output(['git', '-C', str(repository), *('ls-tree', '-rz', tree)], input=None, env=None).split(b'\0'):
            if not row:
                continue
            header, name = row.split(b'\t', 1)
            mode, kind, oid = header.split()
            if mode != b'160000':
                continue
            name, oid = os.fsdecode(name), oid.decode()
            child = repository/name
            child_tree = oid+'^{tree}'
            child_patches = []
            if not prefix and name == 'kernel':
                child_tree, child_patches = patched_tree(child, oid, kernel_patches)
            child_tree = subprocess.check_output(['git', '-C', str(child), *('rev-parse', child_tree)], input=None, env=None).decode().strip()
            collect(child, oid, child_tree, str(Path(prefix)/name))
            if not prefix and name == 'kernel':
                kernel_records.extend(child_patches)

    kernel_records = []
    collect(root, commit, tree, '')
    if kernel_patches and not any(row['path'] == 'kernel' for row in entries):
        raise ValueError('kernel patches require a pinned kernel submodule')
    request = dict(repository=dict(commit=commit, tree=tree,
                   patches=[row for row, data in parent_patches]),
                   submodules=entries[1:],
                   kernel_patches=[row for row, data in kernel_records])
    state = dict(schema=1, **request, source=str(destination/'source'),
                 generated=str(destination/'generated'))
    kernel = next((row for row in entries if row['path'] == 'kernel'), None)
    if kernel:
        state['kernel'] = dict(kernel, patches=request['kernel_patches'])

    store = Path('/workspaces/store') if destination.is_relative_to('/workspaces/store') else (destination.parent.parent if destination.parent.name == 'snapshots' else destination.parent)
    pool = store/'snapshot-files'
    from tools.eval.whole_image.cache import gc_guard
    with gc_guard(store), file_lock(destination.with_name(destination.name+'.lock')):

        if destination.exists():
            existing = json.loads((destination/'source-state.json').read_text())
            if existing != state:
                raise ValueError('snapshot destination already has different inputs: '+str(destination))
            return destination/'source', existing
        prefix = '.'+destination.name+'.snapshot-'
        for leftover in destination.parent.glob(prefix+'*'):
            if leftover.is_dir() and not leftover.is_symlink():
                discard(leftover)
        temporary = Path(tempfile.mkdtemp(prefix=prefix, dir=destination.parent))
        try:
            source = temporary/'source'
            source.mkdir()
            # Seed unchanged blobs from existing immutable exports, without
            # reading or copying their large historical inputs again.
            with file_lock(store/'snapshot-files.lock'):
                if not (pool/'.seeded').exists():
                    pool.mkdir(exist_ok=True)
                    for saved in (store/'snapshots').glob('*/source-state.json'):
                        old = json.loads(saved.read_text())
                        old_entries = [dict(path='',tree=old['repository']['tree']),*old['submodules']]
                        for entry in old_entries:
                            for name, identity in source_files(root/entry['path'],entry['tree']):
                                if not entry['path'] and Path(name).parts[0] in ('.build','results'):
                                    continue
                                original = saved.parent/'source'/entry['path']/name
                                blob = pool/identity[-2:]/identity
                                if not blob.exists() and original.is_file() and not original.is_symlink():
                                    blob.parent.mkdir(exist_ok=True)
                                    os.link(original,blob)
                    (pool/'.seeded').touch()
            for entry in entries:
                repository = root/entry['path']
                target = source/entry['path']
                target.mkdir(parents=True, exist_ok=True)
                blobs = dict(source_files(repository,entry['tree']))
                command = ['git', '-C', str(repository), 'archive', entry['tree']]
                if not entry['path']:
                    # The historical archive/ tree is never a build input.
                    command += ['--', '.', ':(exclude)archive']
                process = subprocess.Popen(command, stdout=subprocess.PIPE)
                try:
                    with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
                        for member in archive:
                            generated = not entry['path'] and Path(member.name).parts[0] in ('.build','results')
                            if not member.isfile() or generated:
                                archive.extract(member,target,filter='data')
                                continue
                            blob = pool/blobs[member.name][-2:]/blobs[member.name]
                            blob.parent.mkdir(exist_ok=True)
                            if not blob.exists():
                                with tempfile.NamedTemporaryFile(dir=blob.parent,delete=False) as stream:
                                    temporary_blob = Path(stream.name)
                                    shutil.copyfileobj(archive.extractfile(member),stream)
                                temporary_blob.chmod(member.mode & ~0o222)
                                try:
                                    os.link(temporary_blob,blob)
                                except FileExistsError:
                                    pass
                                finally:
                                    temporary_blob.unlink()
                            output = target/member.name
                            output.parent.mkdir(parents=True,exist_ok=True)
                            os.link(blob,output)
                finally:
                    process.stdout.close()
                    status = process.wait()
                if status:
                    raise subprocess.CalledProcessError(status, process.args)
            for label, records in [('repository', parent_patches), ('kernel', kernel_records)]:
                for index, (record, data) in enumerate(records):
                    path = temporary/'patches'/label/(str(index)+'.patch')
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
            generated = temporary/'generated'
            generated.mkdir()
            for name in ('.build', 'results'):
                path = source/name
                output = generated/name
                if path.exists() or path.is_symlink():
                    path.rename(output)
                else:
                    output.mkdir()
                path.symlink_to(destination/'generated'/name, target_is_directory=True)
            for directory, dirs, files in os.walk(source, followlinks=False):
                for name in files:
                    path = Path(directory)/name
                    if not path.is_symlink():
                        path.chmod(path.stat().st_mode & ~0o222)
                os.chmod(directory, Path(directory).stat().st_mode & ~0o222)
            (temporary/'source-state.json').write_text(json.dumps(state, indent=2)+'\n')
            (temporary/'source-state.json').chmod(0o444)
            if (temporary/'patches').exists():
                for path in (temporary/'patches').rglob('*'):
                    path.chmod(0o555 if path.is_dir() else 0o444)
            temporary.rename(destination)
        finally:
            if temporary.exists():
                discard(temporary)
    return destination/'source', state


def gc(home=None, *, dry_run=False):
    """Retain active jobs, completed producer stages and accepted rung results."""
    from tools.eval.whole_image.cache import gc_guard
    from tools.jobs import HOME, client, task_request
    home = Path(home or HOME)
    store = home.parent
    removed = []
    with file_lock(home/'submit.lock'), gc_guard(store, exclusive=True):
        tasks = json.loads(client(home,'status','--json'))['tasks']
        records, producers, kept = [], {}, []
        for identity, task in tasks.items():
            if not task.get('label'):
                continue
            request = task_request(task)
            if not request.exists():
                continue
            spec = json.loads(request.read_text())
            argv = spec.get('argv',[])
            def argument(name, default):
                return Path(argv[argv.index('--'+name)+1]) if '--'+name in argv else default
            work = argument('work',home/spec['key']/'work')
            raw = argument('raw',request.parent/'raw')
            active = 'Done' not in task['status']
            with (home/spec['key']/'run.lock').open('a') as lock:
                try:
                    fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    active = True
            success = isinstance(task['status'],dict) and task['status'].get('Done',{}).get('result') == 'Success'
            record = dict(spec=spec,work=work,raw=raw,request=request,active=active)
            records.append(record)
            if active or (success and argv and '--to' not in argv):
                kept.append(record)
            if argv and '--resume-at' not in argv:
                rung = argv[argv.index('--rung')+1]
                for stage in ('native', 'compile'):
                    status = raw/(stage+'-status.json')
                    if status.exists() and not json.loads(status.read_text())['returncode']:
                        producers[rung, stage] = record
        kept.extend(producers.values())
        def paths(value):
            if isinstance(value,dict):
                for child in value.values(): yield from paths(child)
            elif isinstance(value,list):
                for child in value: yield from paths(child)
            elif isinstance(value,str):
                value = value.split('=',1)[-1]
                if value.startswith('/'): yield Path(value)
        protected = {record['work'] for record in kept}
        active_paths = {path for record in records if record['active']
                        for path in paths(record['spec'])}
        for record in kept:
            protected.update(paths(dict(record['spec'],scratch=None)))
            shared = record['raw']/'shared-native.json'
            if shared.exists():
                dependencies = json.loads(shared.read_text())
                protected.update(paths(dependencies))
                command = Path(dependencies['work']).parent/'raw/native-command.json'
                if command.exists():
                    protected.update(paths(json.loads(command.read_text())))
        for pin in (store/'pins').glob('*.json'):
            protected.update(paths(json.loads(pin.read_text())))
        def pinned(path):
            return any(reference == path or reference.is_relative_to(path) for reference in protected)
        # A live replay can reference an older cohort's work through its argv.
        # Keep that cohort's source dependencies too.
        while True:
            before = len(protected)
            for record in records:
                if record['work'] == home/record['spec']['key']/'work' and pinned(record['work']):
                    protected.update(paths(dict(record['spec'],scratch=None)))
            if len(protected) == before:
                break
        candidates = list((store/'snapshots').glob('*/source-state.json'))
        targets = {record['work'] for record in records
                   if record['work'].parent.parent == home and record['work'].name == 'work'}
        targets.update(state.parent for state in candidates if not pinned(state.parent))
        for path in sorted(targets):
            if path.exists() and not pinned(path):
                removed.append(str(path))
                if not dry_run: discard(path)
        # Once Source and pools are retained, later stages consume products,
        # not Kbuild's duplicate frontend dumps or pre-pool BPF/IR scratch.
        retired_work = set()
        for record in records:
            if record['active']:
                continue
            statuses = [record['raw']/(stage+'-status.json') for stage in ('compile', 'pools')]
            if not all(path.exists() and not json.loads(path.read_text())['returncode']
                       for path in statuses):
                continue
            work = record['work']
            if work in retired_work:
                continue
            if any(path == work or path.is_relative_to(work) for path in active_paths):
                continue
            retired_work.add(work)
            scratch = (path for path in (work/'build').rglob('*') if path.is_file()
                       and (path.suffix in ('.bc', '.ll', '.i', '.s') or path.name.endswith('.opt.yaml')))
            from itertools import chain
            for path in chain(scratch, (work/'compiled').glob('*/program.o'),
                              (work/'compiled').glob('*/source.bc')):
                if not pinned(path):
                    removed.append(str(path))
                    if not dry_run: path.unlink(missing_ok=True)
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
