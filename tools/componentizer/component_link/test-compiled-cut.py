#!/usr/bin/env python3
"""Compile a real native cut before admission, then use stock retry feedback.

The fixture has two syscall entries and one shared member, not a published
manifest package. Test inputs are compiler measurements with stock verdicts
unmeasured; no per-function verifier or BusyBox success is inferred.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--console', type=Path, help='global-object stock rejection; produce a retry')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / ('retry.log' if args.console else 'commands.log')).write_text('\n'.join(logs))
        if result.returncode:
            raise RuntimeError(logs[-1])
        return result

    if args.console:
        run('python3', Path(__file__).resolve().parents[3] / 'experiments/lk-component-linker/retry-policy.py',
            '--console', args.console.resolve(), '--layout', out / 'layout.tsv',
            '--input', work / 'linked.bc', '--linker', args.linker.resolve(),
            '--work', work / 'retry', '--out', out / 'retry')
        decision = json.loads((out / 'retry/policy-decision.json').read_text())
        assert decision['caller_context_retry'] == 'picked', decision
        shutil.copy2(work / 'retry/component.o', out / 'static.o')
        return

    # Reuse the existing source/byte-preservation boundary controls. Every
    # bitcode and object is emitted by C++/LLVM, not a Python product generator.
    run('python3', Path(__file__).with_name('test-caller-context.py'),
        '--linker', args.linker.resolve(), '--btf-versions', args.btf_versions.resolve(),
        '--work', work / 'source', '--out', out / 'source-controls')
    source = work / 'source/source.bc'
    run('clang', '-g', '-O2', '-c', work / 'source/source.c', '-o', out / 'image.o')
    run('pahole', '-J', out / 'image.o')
    addresses, native = work / 'addresses.tsv', work / 'native.txt'
    addresses.write_text('picked\t1000\nfirst\t2000\nsecond\t3000\n')
    native.write_text('picked\nfirst\nsecond\n')
    run(args.splitter.resolve(), '--input', source, '--out', work / 'cut', '--count', '3',
        '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
    rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
    caches = {Path(row['unit']): Path(row['unit']).read_bytes() for row in rows}
    coverage = work / 'coverage.tsv'
    # The preceding Clang/LLVM control emitted all three source functions.
    # Pending load means no stock per-function verdict has been measured.
    coverage.write_text('function\tfirst_failure_stage\tfirst_failure\tcompiler_emitted\tpending_stage\n' +
        ''.join(name + '\t\t\t1\tload\n' for name in ('first', 'second', 'picked')))
    manifest = work / 'manifest.json'
    manifest.write_text('{"components": []}')
    common = [args.linker.resolve(), '--manifest', manifest, '--coverage', coverage,
        '--units', work / 'cut/functions.tsv', '--image-btf', out / 'image.o',
        '--derive-cut-components', '--cut-manifest-out', out / 'derived.json',
        '--plan-out', out / 'plan.json']
    run(*common)
    assert json.loads((out / 'derived.json').read_text())['components'] == []
    run(*common, '--cut-selection', 'compiled')
    generated = json.loads((out / 'derived.json').read_text())['components']
    component, = generated
    assert component['member_functions'] == ['first', 'picked', 'second']
    assert component['imports'] == [] and component['cut_selection'] == 'compiled'
    summary = json.loads((out / 'plan.json').read_text())['summary']
    assert summary['per_function_compiled'] == 3 and summary['per_function_admitted'] == 0
    # These original syscall sections are diagnostic entries, not all manifest
    # exports/publication. The shared member remains an ordinary global body.
    run(args.linker.resolve(), '--manifest', out / 'derived.json', '--component', component['id'],
        '--units', work / 'cut/functions.tsv', '--image-btf', out / 'image.o',
        '--native-addresses', addresses, '--entry', 'first', '--entry', 'second',
        '--out', work / 'linked.bc', '--layout', out / 'layout.tsv',
        '--graph', out / 'calls.tsv', '--scope-joins', out / 'scope-joins.tsv')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', out / 'global.o')
    assert all(path.read_bytes() == before for path, before in caches.items())
    assert 'first\tpicked\tcompiled_direct' in (out / 'calls.tsv').read_text()
    assert 'second\tpicked\tcompiled_direct' in (out / 'calls.tsv').read_text()
    (out / 'inventory.tsv').write_text('function\nfirst\nsecond\npicked\n')
    (out / 'test-returns.tsv').write_text('first 5\nsecond 11\n')
    (out / 'summary.json').write_text(json.dumps(dict(
        planned_members=3, diagnostic_entries=2, exports_in_manifest=3,
        compiled_census=3, admitted_census=0, caches_unchanged=True,
        programs_loaded=0, admitted_functions=0, per_call_cost_ns=None,
        composed_count=0, execution='not_run'), indent=2) + '\n')
    print('LK_COMPILED_CUT_HOST_PASS real C++ native cut before admission; pending verdicts remain unmeasured')


if __name__ == '__main__':
    main()
