"""Build tools used by pytest and LLVM lit from the current sources."""
from pathlib import Path
from functools import cache
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[1]
WORK = Path('/var/tmp/orgt-test-tools')


@cache
def libbpf():
    output = WORK / 'libbpf'
    output.mkdir(parents=True, exist_ok=True)
    subprocess.run(['make', '-s', '-C', str(ROOT / 'kernel/tools/lib/bpf'),
                    'OUTPUT=' + str(output) + '/', 'EXTRA_CFLAGS=-fPIC',
                    str(output / 'libbpf.a')], check=True)
    return output / 'libbpf.a'


def build(relative, *, plugin=False, companions=(), defines=()):
    library = libbpf()
    source = ROOT / 'tools/componentizer' / relative
    binary = WORK / (source.stem + ('.so' if plugin else ''))
    dependencies = binary.with_suffix('.d')
    others = [ROOT / 'tools/componentizer' / name for name in companions]
    inputs = [source, *others, library, Path(__file__)]
    if dependencies.exists():
        inputs += [Path(p) for p in shlex.split(
            dependencies.read_text().replace('\\\n', ' ').split(':', 1)[1])]
    if not binary.exists() or any(not p.exists() or p.stat().st_mtime > binary.stat().st_mtime for p in inputs):
        flags = shlex.split(subprocess.check_output(
            ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
        extra = ['-shared', '-fPIC'] if plugin else []
        if plugin and 'clang/' in source.read_text():
            extra += ['/usr/lib/llvm-18/lib/libclang-cpp.so.18.1']
        subprocess.run(['clang++-18', *flags, '-O0', '-std=c++17', '-fexceptions',
                        '-I' + str(ROOT / 'kernel/tools/lib'),
                        '-MMD', '-MF', str(dependencies), str(source),
                        *map(str, others), *('-D' + name for name in defines),
                        *extra, str(library), '-lelf', '-lz', '-lzstd',
                        '-o', str(binary)], check=True)
    return binary
