#!/usr/bin/env python3
"""Run focused typed-table compiler diagnostics, retaining commands and facts."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    commands, cases = [], []

    def run(label, command, success=True):
        result = subprocess.run(list(map(str, command)), capture_output=True)
        commands.append(dict(label=label, argv=list(map(str, command)), rc=result.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands, indent=2).encode()))
        assert (result.returncode == 0) == success, (label, result.stderr)
        return result

    archive = '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'
    run('fixture-build', ['clang++-18', '-O2', '-I', ROOT/'kernel/tools/lib', HERE/'test_ops_bindings.cpp',
                          archive, '-lelf', '-lz', '-lzstd', '-o', work/'fixture'])
    run('fixture', [work/'fixture', work/'fixture.btf'])
    specifications = [
        ('two-slots', 'diagnostic_ops', ['first=first_version', 'second=second_version'], True),
        ('wrong-pointee', 'diagnostic_ops', ['first=wrong_pointer'], False),
        ('argument-tag', 'diagnostic_ops', ['first=tagged'], False),
        ('name-contract', 'diagnostic_ops', ['first=named_contract'], False),
        ('ambiguous-function', 'diagnostic_ops', ['first=ambiguous'], False),
        ('missing-field', 'diagnostic_ops', ['missing=first_version'], False),
        ('scalar-field', 'diagnostic_ops', ['flags=first_version'], False),
        ('data-pointer', 'diagnostic_ops', ['context=first_version'], False),
        ('duplicate-field', 'diagnostic_ops', ['first=first_version', 'first=second_version'], False),
        ('overlap', 'overlapping_ops', ['first=first_version', 'second=second_version'], False),
        ('bitfield', 'bitfield_ops', ['first=first_version'], False),
    ]
    for label, record, bindings, success in specifications:
        header, facts = work/(label+'.h'), work/(label+'.json')
        command = [a.tool.resolve(), '--btf', work/'fixture.btf', '--record', record, '--out', header, '--report', facts]
        for binding in bindings:
            command += ['--bind', binding]
        r = run(label, command, success)
        assert header.exists() == facts.exists() == success
        cases.append(dict(case=label, rc=r.returncode, accepted=int(success),
                          output_emitted=int(header.exists()), diagnostic=r.stderr.decode().strip()))
    facts = json.loads((work/'two-slots.json').read_text())
    run('emitted-build', ['gcc', '-O2', '-Wall', '-Werror', '-Wno-misleading-indentation',
                          '-DOPS_BINDINGS_HEADER="'+str(work/'two-slots.h')+'"',
                          '-DFIRST_ID='+str(facts[0]['native_btf_id']), '-DSECOND_ID='+str(facts[1]['native_btf_id']),
                          HERE/'ops_bindings_fixture.c', '-o', work/'emitted'])
    run('emitted', [work/'emitted'])
    cases.append(dict(case='emitted-two-slots-atomic-refusal-preservation-alias', rc=0, accepted=1,
                      output_emitted=1, diagnostic='host diagnostic passes'))
    for name in ['ops_bindings.cpp', 'test_ops_bindings.cpp', 'ops_bindings_fixture.c', 'test_ops_bindings.py']:
        (out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
    for name in ['fixture.btf', 'two-slots.h', 'two-slots.json', 'emitted']:
        (out/(name+'.gz')).write_bytes(gzip.compress((work/name).read_bytes()))
    with (out/'controls.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(cases[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(cases)


if __name__ == '__main__':
    main()
