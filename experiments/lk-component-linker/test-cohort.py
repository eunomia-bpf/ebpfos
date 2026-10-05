#!/usr/bin/env python3
"""Check the cohort adapter with the real C++ planner, including stale outputs."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-cohort-adapter-') as directory:
        work = Path(directory)
        interface = lambda symbol: {'symbol': symbol, 'btf': [
            {'prototype': '["fn","long",["long"]]', 'type_versions': {}}]}
        manifest = {'components': [
            {'id': 'a', 'member_functions': ['root', 'private'],
             'exports': [interface('root')], 'imports': [interface('leaf')]},
            {'id': 'b', 'member_functions': ['leaf'],
             'exports': [interface('leaf')], 'imports': [interface('root')]}]}
        source = work / 'manifest.json.gz'
        source.write_bytes(gzip.compress(json.dumps(manifest).encode()))
        coverage = work / 'coverage.tsv'
        coverage.write_text('function\tbpf_codegen\tverified\nroot\tpass\tpass\n'
                            'leaf\tpass\tfail\nunassigned\tfail\tfail\n')
        output = work / 'adapter'
        command = ['python3', HERE / 'cohort.py', '--linker', args.linker.resolve(),
                   '--manifest', source, '--out', output]
        run(*command, '--coverage', coverage)
        plan = json.loads((output / 'plan.json').read_text())
        run(args.linker.resolve(), '--manifest', source, '--coverage', coverage,
            '--plan-out', work / 'direct.json')
        assert plan == json.loads((work / 'direct.json').read_text())
        assert plan['summary']['per_function_compiled'] == 2
        assert plan['summary']['per_function_admitted'] == 1
        assert plan['dependency_order'] == [{'components': ['a', 'b'], 'stubs_first': True}]
        assert plan['unassigned_members'] == ['unassigned']
        summary = json.loads((output / 'summary.json').read_text())
        assert summary['planner_summary'] == plan['summary']
        assert summary['coverage_status'] == 'measured'
        assert summary['programs_loaded'] == summary['admitted_functions'] == summary['composed_count'] == 0
        assert summary['per_call_cost_ns'] is None and summary['execution'] == 'not_run'
        # The same names supplied as a trace must carry no inferred admissions,
        # even when the table also contains old measurement-looking columns.
        run(*command, '--cohort', coverage)
        unmeasured = json.loads((output / 'plan.json').read_text())
        assert unmeasured['coverage_status'] == 'not_measured'
        assert unmeasured['summary']['cohort'] == 3
        assert unmeasured['summary']['per_function_compiled'] == 0
        assert unmeasured['summary']['per_function_admitted'] == 0
        assert unmeasured['dependency_order'] == plan['dependency_order']
        assert unmeasured['bindings'] == plan['bindings']
        assert all(c['per_function_compiled'] == c['per_function_admitted'] == 0
                   for c in unmeasured['components'])
        providers = work / 'providers.txt'
        providers.write_text('')
        run(*command, '--cohort', coverage, '--provider-components', providers)
        selected = json.loads((output / 'plan.json').read_text())
        run(args.linker.resolve(), '--manifest', source, '--cohort', coverage,
            '--provider-components', providers, '--plan-out', work / 'direct.json')
        assert selected == json.loads((work / 'direct.json').read_text())
        assert selected['provider_selection']['components'] == []
        assert not selected['bindings'] and len(selected['native_candidates']) == 2
        assert selected['dependency_order'] == [
            {'components': ['a'], 'stubs_first': False},
            {'components': ['b'], 'stubs_first': False}]
        # An invalid rerun cannot leave the previous success visible.
        source.write_bytes(gzip.compress(b'{"components": []}'))
        coverage.write_text('wrong_column\nroot\n')
        failed = run(*command, '--coverage', coverage, ok=False)
        assert failed.returncode and not (output / 'plan.json').exists()
        assert not (output / 'summary.json').exists()
        assert 'coverage lacks function' in (output / 'plan.log').read_text()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'controls.log').write_text('\n'.join(logs))
    print('LK_COHORT_CPP_ADAPTER_PASS measured/trace counts, binary planner identity, SCCs, stale result removal; no execution')


if __name__ == '__main__':
    main()
