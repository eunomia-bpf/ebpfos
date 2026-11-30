#!/usr/bin/env python3
"""Closure selection regression; host compilation/execution, no KVM claims."""
import argparse
import json
from pathlib import Path
import resource
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--previous-tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fixture = Path(__file__).resolve().parents[2] / 'tools/componentizer/fixtures/assembly_closure.ll'
    harness = fixture.with_name('assembly_closure_compare.c')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    records = []

    def command(label, argv, failure=False):
        argv = list(map(str, argv))
        with (out / (label + '.log')).open('wb') as log:
            process = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT)
        records.append({'label': label, 'argv': argv, 'returncode': process.returncode})
        (out / 'commands.json').write_text(json.dumps(records, indent=2) + '\n')
        if not failure:
            assert process.returncode == 0, (label, process.returncode)
        return process.returncode

    def select(root, failure=False):
        output = out / (root + '.bc')
        code = command('select-' + root, [args.tool.resolve(), '--input', fixture,
            '--root', root, '--retain-members', '--out', output,
            '--graph', out / (root + '.tsv')], failure)
        if failure:
            assert code != 0 and not output.exists(), root
        else:
            command('verify-' + root, ['opt-18', '-passes=verify', '-disable-output', output])
        return (out / (root + '.tsv')).read_text()

    command('verify-fixture', ['opt-18', '-passes=verify', '-disable-output', fixture])
    graph = select('root')
    assert 'root\thidden_callee\tdirect' in graph
    assert 'hidden_callee\tnested_callee\tdirect' in graph
    command('selected-ir', ['llvm-dis-18', out / 'root.bc', '-o', out / 'selected.ll'])
    selected = (out / 'selected.ll').read_text()
    assert '@llvm.compiler.used' in selected
    assert 'call hidden_callee' in selected
    for root, target in [('plt_root', 'plt_callee'), ('branch_root', 'branch_callee'),
                         ('alternative_root', 'alternative_callee'), ('intel_root', 'intel_callee'),
                         ('partial_root', 'hidden_callee')]:
        assert root + '\t' + target + '\tdirect' in select(root)
    for root in ('local_root', 'data_root'):
        assert '\tdirect' not in select(root)
    for root in ('missing_root', 'indirect_root', 'indirect_branch_root', 'offset_root', 'temporary_root', 'non_c_root'):
        select(root, True)
    assert 'missing assembly callee body' in (out / 'select-missing_root.log').read_text()
    assert 'calling-convention binding' in (out / 'select-non_c_root.log').read_text()

    command('repeat-selection', [args.tool.resolve(), '--input', fixture, '--root', 'root',
        '--retain-members', '--out', out / 'repeat.bc', '--graph', out / 'repeat.tsv'])
    assert (out / 'repeat.bc').read_bytes() == (out / 'root.bc').read_bytes()
    command('previous-selection', [args.previous_tool.resolve(), '--input', fixture, '--root', 'root',
        '--retain-members', '--out', out / 'previous.bc', '--graph', out / 'previous.tsv'])
    assert 'hidden_callee' not in (out / 'previous.tsv').read_text()
    command('previous-codegen', ['clang-18', '-O2', '-c', out / 'previous.bc', '-o', out / 'previous.o'])
    command('previous-undefined', ['llvm-nm-18', '--undefined-only', out / 'previous.o'])
    assert 'hidden_callee' in (out / 'previous-undefined.log').read_text()

    command('select-before-extract', [args.tool.resolve(), '--input', fixture, '--root', 'root',
        '--selection', out / 'source-selection.json', '--out', out / 'unused-selection.bc',
        '--graph', out / 'source-dependencies.tsv'])
    selection = json.loads((out / 'source-selection.json').read_text())
    assert selection['functions'] == ['hidden_callee', 'nested_callee', 'root']
    assert selection['globals'] == ['state']
    assert not (out / 'unused-selection.bc').exists()
    command('dependency-extract', ['llvm-extract-18', '--recursive',
        *('--func=' + name for name in selection['functions']),
        *('--glob=' + name for name in selection['globals']), fixture,
        '-o', out / 'dependency-extracted.bc'])
    command('select-after-extract', [args.tool.resolve(), '--input', out / 'dependency-extracted.bc',
        '--root', 'root', '--retain-members', '--out', out / 'after-extract.bc',
        '--graph', out / 'after-extract.tsv'])
    assert (out / 'after-extract.tsv').read_bytes() == (out / 'root.tsv').read_bytes()

    # Extract the complete original fixture explicitly, preserving its source
    # instructions. The old recursive LLVM-only projection omits the hidden
    # function, which is precisely the defect under test.
    command('original-extract', ['llvm-extract-18', '--func=root', '--func=hidden_callee',
        '--func=nested_callee', '--glob=state', fixture, '-o', out / 'original.bc'])
    for arm in ('original', 'selected'):
        ir = out / ('original.bc' if arm == 'original' else 'root.bc')
        command(arm + '-codegen', ['clang-18', '-O2', '-c', ir, '-o', out / (arm + '.o')])
        command(arm + '-link', ['clang-18', '-O2', harness, out / (arm + '.o'), '-o', out / arm])
        command(arm + '-execute', [out / arm])
    rows = (out / 'original-execute.log').read_bytes()
    assert len(rows.splitlines()) == 200000
    assert rows == (out / 'selected-execute.log').read_bytes()
    command('selected-undefined', ['llvm-nm-18', '--undefined-only', out / 'selected.o'])
    assert not (out / 'selected-undefined.log').read_text().strip()
    summary = {'host_paired_cases': 200000, 'differences': 0,
        'selected_hidden_and_transitive_bodies': True, 'native_literal_call_abi_retained': True,
        'positive_selections': 8, 'failed_selections_without_output': 6,
        'previous_missing_symbol_reproduced': True, 'deterministic_selection': True,
        'new_linux_admissions': 0, 'kvm_paired_cases': 0}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
