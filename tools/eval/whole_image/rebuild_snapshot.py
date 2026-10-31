"""Rebuild a retired compiler from its actual per-tool build commands.

Old batch build/*.gz members are command logs, not executable snapshots.
Each command can name a different committed source revision. Canonical inputs
are borrowed; only source trees and generated tools occupy node scratch.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = re.compile(r'/workspaces/repository/\.build/.*?/sources/([0-9a-f]{40})/')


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
    names = subprocess.check_output(['git','ls-tree','-r','--name-only',revision,'--',
        'tools','experiments/wk-whole-kernel','experiments/rt-live'],text=True).splitlines()
    # Command registries, CMake inputs and upstream patches are compiler
    # sources too. Keep every tracked tool asset, including future formats.
    names = [name for name in names if name.startswith('tools/') or
             Path(name).suffix in {'.h','.c','.cpp','.py','.def','.inc','.sh'}]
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
        q = subprocess.run(actual, cwd=ROOT, capture_output=True)
        (args.out / (name + '.log.gz')).write_bytes(gzip.compress(
            json.dumps(dict(argv=actual, returncode=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        q.check_returncode()
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        packed(args.out / (name + '-identity.json.gz'), dict(tool=name, sha256=digest,
               recorded_sha256=identity['compiler'].get(name),
               matches_recorded=digest == identity['compiler'].get(name)))
        return dict(tool=name, sha256=digest, resumed=False)
    objects = [argv for argv in commands if '-c' in argv]
    for argv in objects:
        run(argv)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(run, [argv for argv in commands if '-c' not in argv]))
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
