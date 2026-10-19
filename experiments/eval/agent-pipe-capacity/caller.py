"""Apply the policy to its actual native caller; keep real compiled callee bodies."""
from pathlib import Path
import gzip, json, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from per_function_native import without_root


def main():
    state = json.loads((ROOT / '.build/wk-whole-kernel/agent-pipe-current.json').read_text())
    raw, work = map(Path, [state['raw'], state['build']])
    # A source proposal may copy the original C; canonical IR/BTF/images stay in place.
    view = work / 'policy-source'
    view.mkdir(exist_ok=True)
    for p in (ROOT / 'kernel').iterdir():
        if p.name != 'fs':
            (view / p.name).symlink_to(p, target_is_directory=p.is_dir())
    (view / 'fs').mkdir()
    for p in (ROOT / 'kernel/fs').iterdir():
        if p.name != 'pipe.c':
            (view / 'fs' / p.name).symlink_to(p, target_is_directory=p.is_dir())
    source = (ROOT / 'kernel/fs/pipe.c').read_text()
    signature = 'unsigned int round_pipe_size(unsigned int size)\n{\n'
    assert source.count(signature) == 1
    proposed = source.replace(signature, signature + '\tif (size == 65536U)\n\t\treturn 1048576U;\n')
    (view / 'fs/pipe.c').write_text(proposed)
    (raw / 'proposed-pipe.c.gz').write_bytes(gzip.compress(proposed.encode(), mtime=0))
    (raw / 'original-pipe.c.gz').write_bytes(gzip.compress(source.encode(), mtime=0))
    manifest = json.loads((work / 'sources-retry.json').read_text())
    manifest.extend([dict(manifest[0], id=3, function='pipe_fcntl'),
                     dict(manifest[0], id=4, function='pipe_fcntl', source=str(view / 'fs/pipe.c'))])
    (work / 'caller-sources.json').write_text(json.dumps(manifest))
    definition = Path('/workspaces/canonical/wk-live-20261017/runtime358/selected-compiler-v2.def')
    # Narrow the boundary: round_pipe_size must be actual compiled source in
    # the caller, never an opaque native call or a placeholder provider.
    (work / 'caller-native.def').write_text(without_root(definition.read_text(), 'round_pipe_size'))
    command = json.loads(gzip.decompress((raw / 'source-compatible-command-start.json.gz').read_bytes()))['argv']
    for flag, value in [('--manifest', work / 'caller-sources.json'),
        ('--source-plugin', work / 'source-tools-complete/source-boundaries.so'),
        ('--native-set', work / 'caller-native.def'), ('--work', work / 'source-callers'),
        ('--out', raw / 'source-callers')]:
        command[command.index(flag) + 1] = str(value)
    (raw / 'caller-runner.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    (raw / 'caller-command-start.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command)).encode(), mtime=0))
    begin = time.monotonic_ns()
    result = subprocess.run(command, cwd=ROOT, capture_output=True)
    (raw / 'caller-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,
        rc=result.returncode, elapsed_ns=time.monotonic_ns()-begin, clock='CLOCK_MONOTONIC')).encode()
        + b'\n' + result.stdout + result.stderr, mtime=0))
    print(result.returncode, flush=True)
    print((result.stdout + result.stderr).decode(errors='replace')[-4000:], flush=True)


if __name__ == '__main__':
    main()
