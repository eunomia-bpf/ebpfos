"""Rebuild a retired compiler from its actual per-tool build commands.

Old batch build/*.gz members are command logs, not executable snapshots.
Each command can name a different committed source revision. Canonical inputs
are borrowed; only source trees and generated tools occupy node scratch.
"""
from tools.common import run_logged
import argparse
import fcntl
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
from tools.common import thread_map
from tools.common import file_lock

ROOT = Path(__file__).resolve().parents[3]
SOURCE = re.compile(r'/workspaces/repository/\.build/.*?/sources/([0-9a-f]{40})/')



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


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()).split(b'\n', 1)[0])


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode()))


def rewrite(argv, sources, build, library):
    """Move declared source/output paths; retain all original compiler flags."""
    result = []
    for arg in argv:
        match = SOURCE.search(arg)
        if match:
            arg = arg[:match.start()] + str(sources / match[1]) + '/' + arg[match.end():]
        elif arg.endswith('/libbpf.a'):
            arg = str(library)
        elif '/.build/wk-whole-kernel/' in arg and arg.endswith(('.o', '/loader')):
            arg = str(build / Path(arg).name)
        result.append(arg)
    index = result.index('-o') + 1
    result[index] = str(build / Path(argv[index]).name)
    return result


def source_tree(revision, destination):
    complete = (destination / '.complete').exists()
    from tools.eval.whole_image.hub_sources import compiler_inputs
    names = [name for name, _, _ in compiler_inputs(ROOT, revision)]
    kernel = subprocess.check_output(['git', 'rev-parse', revision + ':kernel'], text=True).strip()
    kernel_git = ['git', '-C', str(ROOT / 'kernel')]
    # Shared compiler readers include headers in subsystem and architecture
    # directories too. Retain headers throughout the kernel and the complete
    # include/tools SDK trees, without assuming where a shared header lives.
    kernel_names = subprocess.check_output([*kernel_git, 'ls-tree', '-r', '--name-only',
        kernel],
        text=True).splitlines()
    kernel_names = [name for name in kernel_names if
        name.startswith(('include/', 'tools/include/', 'tools/lib/bpf/', 'tools/arch/')) or
        Path(name).suffix in {'.h', '.inc', '.def'}]
    destination.mkdir(parents=True, exist_ok=True)
    for command, commit, target, assets in [
            (['git'], revision, destination, names),
            (kernel_git, kernel, destination/'kernel', kernel_names)]:
        if complete:
            # Repair missing assets in either tree without replacing retained
            # files, including local source/header patches.
            assets = [name for name in assets if not (
                (target/name).exists() or (target/name).is_symlink())]
        if not assets:
            continue
        target.mkdir(parents=True, exist_ok=True)
        data = subprocess.check_output([*command, 'archive', commit, *assets])
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(target, filter='data')
    (destination / '.complete').write_text(revision + '\n')


def rebuild(args):
    from tools.eval.whole_image.scratch_space import allocated, CAP_BYTES, RESERVE_BYTES
    if allocated() >= CAP_BYTES - RESERVE_BYTES:
        raise RuntimeError('WK scratch reserve reached')
    args.work.mkdir(parents=True, exist_ok=True); args.out.mkdir(parents=True, exist_ok=True)
    commands = [read(path)['argv'] for path in sorted(args.commands.glob('*.gz'))]
    revisions = sorted({match[1] for argv in commands for arg in argv
                        for match in [SOURCE.search(arg)] if match})
    sources = args.work / 'sources'
    for revision in revisions:
        source_tree(revision, sources / revision)
    build = args.work / 'compiler'; build.mkdir(exist_ok=True)
    identity = read(args.identity)
    common = dict(libbpf=str(args.libbpf), libbpf_sha256=hashlib.sha256(args.libbpf.read_bytes()).hexdigest(),
                  original_libbpf_sha256=identity['input']['libbpf'], source_revisions=revisions,
                  scope='source-rebuilt historical tools; common libbpf, original flags; not claimed byte-identical')
    packed(args.out / 'inputs.json.gz', common)
    def run(argv):
        name = Path(argv[argv.index('-o') + 1]).name
        target = build / name
        if target.exists():
            return dict(tool=name, sha256=hashlib.sha256(target.read_bytes()).hexdigest(), resumed=True)
        actual = rewrite(argv, sources, build, args.libbpf)
        q = run_logged(actual, args.out / (name + '.log.gz'), cwd=ROOT, check=False, status_key='returncode')
        q.check_returncode()
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        packed(args.out / (name + '-identity.json.gz'), dict(tool=name, sha256=digest,
               recorded_sha256=identity['compiler'].get(name),
               matches_recorded=digest == identity['compiler'].get(name)))
        return dict(tool=name, sha256=digest, resumed=False)

    objects = [argv for argv in commands if '-c' in argv]
    for argv in objects:
        run(argv)
    with thread_map(run, [argv for argv in commands if '-c' not in argv], jobs=args.jobs) as mapped_results:
        results = list(mapped_results)
    # Capture generated tools compressed, independently of future scratch loss.
    for target in build.iterdir():
        if target.is_file():
            (args.out / 'compiler').mkdir(exist_ok=True)
            (args.out / 'compiler' / (target.name + '.gz')).write_bytes(gzip.compress(target.read_bytes()))
    packed(args.out / 'complete.json.gz', dict(common, tools=results, compiler=str(build)))
    packed(args.out / 'identity.json.gz', dict(identity,rebuilt_source_tools=common))
    print(json.dumps(dict(compiler=str(build), tools=len(results))), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['commands', 'identity', 'libbpf', 'work', 'out']:
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    for key, value in vars(args).items():
        if isinstance(value, Path):setattr(args, key, value.resolve())
    rebuild(args)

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
            record = dict(spec=spec,work=work,request=request,active=active)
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
        for record in kept:
            protected.update(paths(dict(record['spec'],scratch=None)))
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
