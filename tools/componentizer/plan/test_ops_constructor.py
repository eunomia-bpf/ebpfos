#!/usr/bin/env python3
"""Focused LLVM constructor-store diagnostics; generated code executes on host."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(label, argv, success=True):
        r = subprocess.run(list(map(str, argv)), capture_output=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=r.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands, indent=2).encode()))
        assert (r.returncode == 0) == success, (label, r.stderr)
        return r

    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', HERE/'constructor_source_fixture.c', '-o', work/'source.bc'])
    for name, flag, accepted in [('valid', None, True), ('wrong-record', 'LENS_WRONG_RECORD', False),
                                  ('writes', 'LENS_WRITES', False), ('global', 'LENS_GLOBAL', False)]:
        run(name+'-compile', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', HERE/'constructor_lens_fixture.c',
                              *(['-D'+flag] if flag else []), '-o', work/(name+'.bc')])
        r = run(name, [a.tool.resolve(), '--input', work/'source.bc', '--projection', work/(name+'.bc'),
                       '--function', 'original_constructor', '--table', 'original_operations', '--lens', 'owner_operations',
                       '--name', 'bound_constructor', '--out', work/(name+'-bound.bc'), '--report', work/(name+'.json')], accepted)
        assert (work/(name+'-bound.bc')).exists() == accepted
        rows.append(dict(case=name, rc=r.returncode, accepted=int(accepted), diagnostic=r.stderr.decode().strip()))
    run('host-build', ['clang-18', '-O2', work/'source.bc', work/'valid-bound.bc',
                       HERE/'constructor_execute_fixture.c', '-o', work/'host'])
    run('host-execute', [work/'host'])
    rows.append(dict(case='64 differential cases including NULL owner on refused path', rc=0,
                     accepted=1, diagnostic='host execution only; source effects and refused paths match'))
    for name in ['ops_constructor.cpp', 'constructor_fixture.h', 'constructor_source_fixture.c',
                 'constructor_lens_fixture.c', 'constructor_execute_fixture.c', 'test_ops_constructor.py']:
        (out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
    for name in ['source.bc', 'valid-bound.bc', 'valid.json', 'host']:
        (out/(name+'.gz')).write_bytes(gzip.compress((work/name).read_bytes()))
    with (out/'controls.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
