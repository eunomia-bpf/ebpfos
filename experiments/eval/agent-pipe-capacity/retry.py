"""Retry the scoped source preparation with retained tools, preserving the first refusal."""
from pathlib import Path
import gzip, json, os, shutil, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def main():
    state = json.loads((ROOT / '.build/wk-whole-kernel/agent-pipe-current.json').read_text())
    raw, work = map(Path, [state['raw'], state['build']])
    full = ROOT / '.build/wk-whole-kernel/wk-open-image-20261018T152115Z'
    frozen = full / 'sources/95c4f4e871d4d367fbe94ce23d12458c02292843'
    runtime = work / 'runtime-tools'
    runtime.mkdir(exist_ok=True)
    # Own these derived tools before the other producer retires its build.
    # Do not copy its image/BTF or any canonical input.
    for p in (ROOT / '.build/rt-signature-20261019-01/tools').iterdir():
        if p.is_file():
            shutil.copy2(p, runtime / p.name)
    shutil.copy2(runtime / 'register-entry', runtime / 'register-entry-tested')
    frontend = work / 'source-tools'
    frontend.mkdir(exist_ok=True)
    flags = lambda *args: subprocess.check_output(['llvm-config-18', *args], text=True).split()
    command = ['clang++-18', '-O1', '-shared', '-fPIC', *flags('--cxxflags'), '-std=c++17',
        str(frozen / 'tools/componentizer/native_set/source_boundaries.cpp'),
        '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include'),
        '-l:libbpf.so.1', '-lelf', '-lz', *flags('--ldflags', '--system-libs', '--libs', 'core', 'passes'),
        '-Wl,-z,defs', '-o', str(frontend / 'source-boundaries.so')]
    result = subprocess.run(command, capture_output=True)
    (raw / 'frontend-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=result.returncode)).encode()
        + b'\n' + result.stdout + result.stderr, mtime=0))
    result.check_returncode()
    manifest = json.loads((work / 'sources.json').read_text())
    manifest[0]['source'] = str(ROOT / 'kernel/fs/pipe.c')
    (work / 'sources-retry.json').write_text(json.dumps(manifest))
    command = json.loads(gzip.decompress((raw / 'source-command-start.json.gz').read_bytes()))['argv']
    for flag, value in [('--manifest', work / 'sources-retry.json'), ('--source-tree', ROOT / 'kernel'),
        ('--source-plugin', frontend / 'source-boundaries.so'), ('--compiler-tools', full),
        ('--compiler-source', frozen / 'experiments/wk-whole-kernel'),
        ('--runtime-tools', runtime), ('--runtime-source', ROOT / 'experiments/rt-live'),
        ('--callsite-types', full / 'inputs/source-callsite-types.json'),
        ('--work', work / 'source-retry'), ('--out', raw / 'source-retry')]:
        command[command.index(flag) + 1] = str(value)
    (raw / 'retry-runner.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    (raw / 'source-retry-command-start.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command)).encode(), mtime=0))
    begin = time.monotonic_ns()
    result = subprocess.run(command, cwd=ROOT, capture_output=True)
    (raw / 'source-retry-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,
        rc=result.returncode, elapsed_ns=time.monotonic_ns()-begin, clock='CLOCK_MONOTONIC')).encode()
        + b'\n' + result.stdout + result.stderr, mtime=0))
    print(json.dumps(dict(rc=result.returncode, **state)), flush=True)
    print((result.stdout + result.stderr).decode(errors='replace')[-3000:], flush=True)


if __name__ == '__main__':
    main()
