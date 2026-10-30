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


@cache
def libbpf():
    output = WORK / 'libbpf'
    output.mkdir(parents=True, exist_ok=True)
    with locked('libbpf'):
        exported = WORK / 'uapi/linux/bpf.h'
        source = ROOT / 'kernel/include/uapi/linux/bpf.h'
        installer = ROOT / 'kernel/scripts/headers_install.sh'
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
    binary = WORK / (name + ('.so' if plugin else ''))
    dependencies = Path(str(binary) + '.d')
    recipe = Path(str(binary) + '.command.json')
    others = [ROOT / 'tools/componentizer' / name for name in companions]
    inputs = [source, *others, library]
    inputs += list(local_inputs)
    for other in others:inputs += list(project_dependencies(other.resolve()))
    if dependencies.exists():
        inputs += [Path(p) for p in shlex.split(
            dependencies.read_text().replace('\\\n', ' ').split(':', 1)[1])]
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    extra = ['-shared', '-fPIC'] if plugin else []
    if 'clang/' in source.read_text():
        extra += ['/usr/lib/llvm-18/lib/libclang-cpp.so.18.1']
    if 'clang-c/' in source.read_text():
        extra += ['/usr/lib/llvm-18/lib/libclang.so.1']
    if any(p.name == 'libdw.h' for p in inputs) or relative == 'native_set/append_static_vars.cpp':
        extra += ['-ldw']
    command = ['clang++-18', *flags, '-O0', '-std=c++17', '-fexceptions',
               '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(WORK / 'uapi'),
               '-MMD', '-MF', str(dependencies), str(source),
               *map(str, others), *('-D' + name for name in defines),
               *extra, str(library), '-lelf', '-lz', '-lzstd', '-o', str(binary)]
    if (not binary.exists() or not recipe.exists() or json.loads(recipe.read_text()) != command
            or any(not p.exists() or p.stat().st_mtime > binary.stat().st_mtime for p in inputs)):
        temporary = binary.with_name(binary.name + '.' + str(os.getpid()))
        actual = [*command[:-1], str(temporary)]
        temporary_dependencies = Path(str(dependencies) + '.' + str(os.getpid()))
        actual[actual.index('-MF') + 1] = str(temporary_dependencies)
        subprocess.run(actual, check=True)
        os.replace(temporary, binary)
        os.replace(temporary_dependencies, dependencies)
        temporary_recipe = Path(str(recipe) + '.' + str(os.getpid()))
        temporary_recipe.write_text(json.dumps(command) + '\n')
        os.replace(temporary_recipe, recipe)
    return binary
