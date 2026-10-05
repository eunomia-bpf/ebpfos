#!/usr/bin/env python3
"""Scope member policy must not depend on requesting placement reports."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--plugins', type=Path, help='Also check an actual typed admission boundary')
    parser.add_argument('--source', type=Path, default=ROOT / 'experiments/lk-component-linker/scope-fixture.bpf.c')
    parser.add_argument('--expected-joins', type=int, default=2)
    args = parser.parse_args()
    linker, work, out = [p.resolve() for p in (args.linker, args.build, args.out)]
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if result.returncode:
            raise RuntimeError(logs[-1])
        return result

    source = work / 'input.bc'
    run('clang', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
        args.source.resolve(), '-o', source)
    original = source.read_bytes()
    members = work / 'members.txt'
    members.write_text('lk_scope_open\nlk_scope_use\nlk_rcu_open\nlk_rcu_use\n')
    common = [linker, '--input', source, '--members', members,
              '--entry', 'lk_scope_entry', '--entry', 'lk_rcu_entry']
    for name, report in [('default', []), ('reported', ['--scope-joins', out / 'joins.tsv'])]:
        run(*common, *report, '--out', work / (name + '.bc'),
            '--graph', out / (name + '-calls.tsv'), '--layout', out / (name + '-layout.tsv'))
        run('opt', '-passes=verify', work / (name + '.bc'), '-disable-output')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (name + '.bc'), '-o', work / (name + '.o'))
        rows = {row['function']: row for row in csv.DictReader((out / (name + '-layout.tsv')).open(), delimiter='\t')}
        for symbol in ('lk_scope_open', 'lk_rcu_open'):
            assert rows[symbol]['policy'] == 'static' and rows[symbol]['entry_programs'] == '1'
        for symbol in ('lk_scope_use', 'lk_rcu_use'):
            assert rows[symbol]['policy'] == 'global' and rows[symbol]['entry_programs'] == '1'
        symbols = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols', work / (name + '.o')).stdout)[0]['Symbols']
        for symbol, binding in [('lk_scope_open', 'Local'), ('lk_rcu_open', 'Local'),
                                ('lk_scope_use', 'Global'), ('lk_rcu_use', 'Global')]:
            matches = [row['Symbol'] for row in symbols if row['Symbol']['Name']['Name'] == symbol]
            assert len(matches) == 1 and matches[0]['Binding']['Name'] == binding, matches
    assert (work / 'default.o').read_bytes() == (work / 'reported.o').read_bytes()
    assert (out / 'default-layout.tsv').read_bytes() == (out / 'reported-layout.tsv').read_bytes()
    assert (out / 'default-calls.tsv').read_bytes() == (out / 'reported-calls.tsv').read_bytes()
    joins = list(csv.DictReader((out / 'joins.tsv').open(), delimiter='\t'))
    assert len(joins) == args.expected_joins, joins
    assert {(row['scope'], row['open_function'], row['close_function']) for row in joins} == {
        ('preempt', 'lk_scope_open', 'lk_scope_use'), ('rcu', 'lk_rcu_open', 'lk_rcu_use')}
    # The entry still contains its unmatched scope. Policy cannot synthesize
    # a close or mark a boundary static to excuse this stock-verifier failure.
    run(linker, '--input', source, '--members', members, '--entry', 'lk_scope_unbalanced',
        '--out', work / 'unbalanced.bc', '--graph', out / 'unbalanced-calls.tsv',
        '--layout', out / 'unbalanced-layout.tsv')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'unbalanced.bc', '-o', work / 'unbalanced.o')
    rows = {row['function']: row for row in csv.DictReader((out / 'unbalanced-layout.tsv').open(), delimiter='\t')}
    assert rows['lk_scope_unbalanced']['policy'] == 'global'
    assert rows['lk_scope_open']['policy'] == 'static'
    if args.plugins:
        # A typed export with an unmatched scope must remain a global boundary,
        # even though its ordinary source member requires caller context.
        # It still needs stock rejection; do not weaken it to make it publish.
        plugins = args.plugins.resolve()
        run('clang', '-O2', '-g', '-c', args.source.resolve(),
            '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        env = {**os.environ, 'EBPFOS_ROUTE_SYMBOL': 'lk_scope_open',
               'EBPFOS_ROUTE_BTF': str(work / 'image.o'), 'EBPFOS_ROUTE_NATIVE_ABI': str(source)}
        env.pop('EBPFOS_ROUTE_COHORT', None)
        run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', source, '-o', work / 'typed.bc', env=env)
        run('opt', '-load-pass-plugin=' + str(plugins / 'route_publish.so'),
            '-passes=ebpfos-route-publish-entry,verify', work / 'typed.bc', '-o', work / 'typed.bc', env=env)
        manifest = work / 'manifest.json'
        manifest.write_text(json.dumps({'components': [{'id': 'fixture',
            'member_functions': ['lk_scope_open', 'lk_scope_use'],
            'exports': [{'symbol': 'lk_scope_open'}], 'imports': []}]}))
        run(linker, '--manifest', manifest, '--component', 'fixture', '--input', work / 'typed.bc',
            '--compiled-entries', '--out', work / 'typed-linked.bc',
            '--graph', out / 'typed-calls.tsv', '--layout', out / 'typed-layout.tsv',
            '--entry-pairs-out', out / 'typed-pairs.tsv')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'typed-linked.bc', '-o', work / 'typed-linked.o')
        pair = list(csv.DictReader((out / 'typed-pairs.tsv').open(), delimiter='\t'))
        assert len(pair) == 1
        rows = {row['function']: row for row in csv.DictReader((out / 'typed-layout.tsv').open(), delimiter='\t')}
        assert rows['lk_scope_open']['policy'] == 'static'
        assert rows[pair[0]['typed_entry']]['policy'] == 'global'
        assert rows[pair[0]['entry']]['policy'] == 'global'
    assert source.read_bytes() == original
    print(f'LK_SCOPE_POLICY_HOST_PASS report-independent ELF; {len(joins)} explicit joined pairs; two global/two static members; unmatched entry retained; cached input unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
