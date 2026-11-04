"""Build tools used by pytest and LLVM lit from the current sources."""
from pathlib import Path
from functools import cache, wraps
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
import re
import shlex
import subprocess
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get('EBPFOS_TEST_TOOLS', '/var/tmp/orgt-test-tools'))


@contextmanager
def locked(name):
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK / (name + '.lock')).open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def serialized(function):
    @wraps(function)
    def wrapped(relative, **options):
        name = str(relative).replace('/', '-')
        with locked(name):
            return function(relative, **options)
    return wrapped


def kernel_headers(directory, *headers):
    """Expose selected internal headers beside a host harness's UAPI includes.

    Link the actual kernel headers without adding the full internal include
    tree, whose linux/bpf.h requires a configured kernel compilation.
    """
    directory = Path(directory)
    for name in headers:
        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(ROOT / 'kernel/include' / name)
    return directory


@cache
def libbpf():
    output = WORK / 'libbpf'
    output.mkdir(parents=True, exist_ok=True)
    with locked('libbpf'):
        uapi = ROOT / 'kernel/include/uapi'
        sources = [uapi / 'linux/bpf.h', *sorted((uapi / 'linux/byteorder').glob('*.h'))]
        installer = ROOT / 'kernel/scripts/headers_install.sh'
        for source in sources:
            exported = WORK / 'uapi' / source.relative_to(uapi)
            if not exported.exists() or max(source.stat().st_mtime, installer.stat().st_mtime) > exported.stat().st_mtime:
                exported.parent.mkdir(parents=True, exist_ok=True)
                temporary = exported.with_suffix('.h.new')
                subprocess.run(['sh', str(installer), str(source), str(temporary)], cwd=ROOT / 'kernel', check=True)
                os.replace(temporary, exported)
        subprocess.run(['make', '-s', '-C', str(ROOT / 'kernel/tools/lib/bpf'),
                        'OUTPUT=' + str(output) + '/',
                        'EXTRA_CFLAGS=-fPIC -I' + str(WORK / 'uapi'),
                        str(output / 'libbpf.a')], check=True)
    return output / 'libbpf.a'


@serialized
def build(relative, *, plugin=False, companions=(), defines=()):
    library = libbpf()
    source = ROOT / 'tools/componentizer' / relative
    def project_dependencies(path, seen=None):
        seen=set() if seen is None else seen
        if path in seen:return seen
        seen.add(path)
        for name in re.findall(r'^#include \"([^\"]+)\"',path.read_text(),re.M):
            included=(path.parent/name).resolve()
            if included.is_file() and included.is_relative_to(ROOT):project_dependencies(included,seen)
        return seen
    local_inputs=project_dependencies(source.resolve())
    if any(path.name=='btf_model.h' for path in local_inputs) and 'btf/btf_model.cpp' not in companions:

        companions = (*companions, 'btf/btf_model.cpp')
    name = str(Path(relative).with_suffix('')).replace('../', 'up/').replace('/', '-')
    if companions or defines:
        name += '-' + hashlib.sha256(json.dumps([companions, defines]).encode()).hexdigest()[:10]
    others = [ROOT / 'tools/componentizer' / name for name in companions]
    inputs = [source, *others, library, *local_inputs]
    for other in others:
        inputs += list(project_dependencies(other.resolve()))
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    extra = ['-shared', '-fPIC'] if plugin else []
    if 'clang/' in source.read_text():
        extra += ['/usr/lib/llvm-18/lib/libclang-cpp.so.18.1']
    if 'clang-c/' in source.read_text():
        extra += ['/usr/lib/llvm-18/lib/libclang.so.1']
    if any(p.name == 'libdw.h' for p in inputs) or relative == 'native_set/append_static_vars.cpp':
        extra += ['-ldw']
    compiler = Path(shutil.which('clang++-18'))
    options = [*flags, '-O0', '-std=c++17', '-fexceptions',
               '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(WORK / 'uapi'),
               *('-D' + name for name in defines), *extra]
    # Preserve the bytes that will actually be linked, even when libbpf is
    # rebuilt by another caller after this preparation.
    with locked('libbpf'):
        archive = library.read_bytes()
    libraries = {arg: Path(arg).read_bytes()
                 for arg in extra if Path(arg).is_file()}
    configuration = json.dumps([str(compiler), options, list(map(str, [source, *others])),
        {key: os.environ.get(key) for key in ('CPATH', 'CPLUS_INCLUDE_PATH',
         'C_INCLUDE_PATH', 'LIBRARY_PATH', 'SOURCE_DATE_EPOCH')}], sort_keys=True).encode()
    identity = hashlib.sha256(configuration + Path(__file__).read_bytes() + compiler.read_bytes() + archive)
    for path, data in sorted(libraries.items()):
        identity.update(path.encode()); identity.update(data)
    configuration_key = identity.hexdigest()
    directory = WORK / 'content' / name
    directory.mkdir(parents=True, exist_ok=True)
    recipe = directory / ('inputs-' + configuration_key + '.json')

    def input_key(paths):
        digest = hashlib.sha256(configuration_key.encode())
        for path in sorted(set(map(str, paths))):
            digest.update(path.encode()); digest.update(Path(path).read_bytes())
        return digest.hexdigest()

    if recipe.exists():
        previous = json.loads(recipe.read_text())
        try:
            unchanged = input_key(previous['dependencies']) == previous['input_key']
        except FileNotFoundError:
            unchanged = False
        if unchanged and Path(previous['binary']).is_file():
            return Path(previous['binary'])

    # Preprocess once on a cache miss and compile those captured bytes. Hashing
    # a live header then compiling it later would retain the original race.
    with tempfile.TemporaryDirectory(prefix='prepare-', dir=directory) as temporary:
        work = Path(temporary)
        captured, dependencies = [], set()
        for path in [source, *others]:
            declared = subprocess.check_output(
                [str(compiler), *options, '-M', str(path)], text=True)
            dependencies.update(shlex.split(declared.replace('\\\n', ' ').split(':', 1)[1]))
        before = input_key(dependencies)
        for index, path in enumerate([source, *others]):
            preprocessed, depfile = work / f'{index}.ii', work / f'{index}.d'
            subprocess.run([str(compiler), *options, '-E', '-MD', '-MF', str(depfile),
                            str(path), '-o', str(preprocessed)], check=True)
            captured.append(preprocessed.read_bytes())
            dependencies.update(shlex.split(
                depfile.read_text().replace('\\\n', ' ').split(':', 1)[1]))
        digest = hashlib.sha256(configuration_key.encode())
        for data in captured:
            digest.update(len(data).to_bytes(8, 'little')); digest.update(data)
        target = directory / digest.hexdigest()
        binary = target / (Path(name).name + ('.so' if plugin else ''))
        if not binary.exists():
            snapshot = work / 'libbpf.a'; snapshot.write_bytes(archive)
            # Explicit shared libraries are also captured rather than read a
            # second time from a mutable path at link time.
            actual_options = list(options)
            for index, (path, data) in enumerate(libraries.items()):
                copied = work / (str(index) + '-' + Path(path).name)
                copied.write_bytes(data)
                actual_options = [str(copied) if arg == path else arg for arg in actual_options]
            temporary_binary = work / binary.name
            command = [str(compiler), *actual_options,
                       *map(str, (work / f'{index}.ii' for index in range(len(captured)))),
                       str(snapshot), '-lelf', '-lz', '-lzstd', '-o', str(temporary_binary)]
            subprocess.run(command, check=True)
            target.mkdir(exist_ok=True)
            os.replace(temporary_binary, binary)
        # If the live tree changed during preparation/build, this binary
        # still names its captured input exactly. Discover fresh dependencies
        # next time rather than associating it with the later live contents.
        if before == input_key(dependencies):
            record = dict(binary=str(binary), dependencies=sorted(dependencies),
                          input_key=before)
            temporary_recipe = work / 'inputs.json'
            temporary_recipe.write_text(json.dumps(record) + '\n')
            os.replace(temporary_recipe, recipe)
    return binary
