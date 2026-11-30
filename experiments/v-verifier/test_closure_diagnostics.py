#!/usr/bin/env python3
"""Check a rejected dependency scan continues without emitting a closure."""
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
    here = Path(__file__).resolve().parents[2] / 'tools/componentizer/fixtures'
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    commands = []

    def select(label, tool, fixture, root, diagnostics=False, selection=False):
        argv = [str(tool.resolve()), '--input', str(fixture), '--root', root,
                '--out', str(out / (label + '.bc')), '--graph', str(out / (label + '.tsv'))]
        if diagnostics:
            argv += ['--diagnostics', str(out / (label + '.json'))]
        if selection:
            argv += ['--selection', str(out / (label + '-selection.json'))]
        with (out / (label + '.log')).open('w') as log:
            status = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT).returncode
        commands.append({'argv': argv, 'returncode': status})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        return status

    fixture = here / 'closure_failures.ll'
    assert select('previous', args.previous_tool, fixture, 'root') != 0
    assert select('default', args.tool, fixture, 'root') != 0
    assert select('diagnostic', args.tool, fixture, 'root', True, True) == 1
    report = json.loads((out / 'diagnostic.json').read_text())
    failures = '\n'.join(report['failures'])
    for fragment in ('external storage dependency: missing_storage',
                     'external storage dependency: second_storage',
                     'external source dependency: missing_c_body',
                     'missing assembly callee body: hidden -> missing_machine_body',
                     'unresolved assembly transfer in hidden',
                     'indirect-call resolution in root',
                     'alias/ifunc resolution: leaf_alias'):
        assert fragment in failures, fragment
    assert report['defined_functions'] == 3
    assert report['declared_functions'] == 1
    assert report['storage_objects'] == 3 and report['external_storage'] == 2
    assert not report['complete_machine_decoding_claimed']
    assert 'hidden\tleaf\tdirect' in (out / 'diagnostic.tsv').read_text()
    assert 'hidden\towned_storage\tsource_reference' in (out / 'diagnostic.tsv').read_text()
    assert 'owned_storage\tleaf\tsource_reference' in (out / 'diagnostic.tsv').read_text()
    assert 'hidden\tleaf\tdirect' not in (out / 'previous.tsv').read_text()
    for label in ('previous', 'default', 'diagnostic'):
        assert not (out / (label + '.bc')).exists()
    assert not (out / 'diagnostic-selection.json').exists()

    fixture = here / 'assembly_closure.ll'
    # A successful diagnostic follows exactly the existing extraction path.
    assert select('good-previous', args.previous_tool, fixture, 'root') == 0
    assert select('good-default', args.tool, fixture, 'root') == 0
    assert select('good-diagnostic', args.tool, fixture, 'root', True) == 0
    assert (out / 'good-previous.bc').read_bytes() == (out / 'good-default.bc').read_bytes()
    assert (out / 'good-default.bc').read_bytes() == (out / 'good-diagnostic.bc').read_bytes()
    assert not json.loads((out / 'good-diagnostic.json').read_text())['failures']
    assert select('good-selection', args.tool, fixture, 'root', True, True) == 0
    assert json.loads((out / 'good-selection-selection.json').read_text())['functions'] == [
        'hidden_callee', 'nested_callee', 'root']
    assert not (out / 'good-selection.bc').exists()

    for root in ('missing_root', 'indirect_root', 'indirect_branch_root',
                 'offset_root', 'temporary_root', 'non_c_root'):
        for diagnostics in (False, True):
            label = root + ('-diagnostic' if diagnostics else '-default')
            assert select(label, args.tool, fixture, root, diagnostics) != 0
            assert not (out / (label + '.bc')).exists()
            if diagnostics:
                assert json.loads((out / (label + '.json')).read_text())['failures']
    print('PASS rejected scan retains downstream dependencies; successful bitcode unchanged; six failures retained')


if __name__ == '__main__':
    main()
