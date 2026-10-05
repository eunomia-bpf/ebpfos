#!/usr/bin/env python3
"""C++ cut-graph fallback with actual LLVM units and binary BTF; host only."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''
__attribute__((noinline)) long foo(long x) { return x + 7; }
__attribute__((noinline)) long outside(long x) { return x - 3; }
__attribute__((noinline)) long root(long x) { return foo(x) + outside(x); }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('linker', 'splitter', 'btf-versions', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-cut-components-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-g', '-O1', '-c', work / 'source.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
        types = json.loads((work / 'types.json').read_text())
        (work / 'addresses.tsv').write_text('foo\t1000\noutside\t2000\nroot\t3000\n')
        (work / 'native.txt').write_text('foo\noutside\nroot\n')
        run(args.splitter.resolve(), '--input', work / 'source.bc', '--out', work / 'units',
            '--count', '3', '--cut-native-callees', '--native-addresses', work / 'addresses.tsv',
            '--native-btf-functions', work / 'native.txt')
        units = work / 'units/functions.tsv'
        (work / 'coverage.tsv').write_text('function\tbpf_codegen\tverified\nfoo\tpass\tpass\nroot\tpass\tpass\noutside\tpass\tfail\n')
        manifest = work / 'manifest.json'
        manifest.write_text('{"components": []}')
        command = [args.linker.resolve(), '--manifest', manifest, '--units', units,
                   '--coverage', work / 'coverage.tsv', '--image-btf', work / 'image.o',
                   '--derive-cut-components', '--cut-manifest-out', work / 'derived.json',
                   '--plan-out', work / 'plan.json']
        run(*command)
        generated = json.loads((work / 'derived.json').read_text())
        plan = json.loads((work / 'plan.json').read_text())
        component, = generated['components']
        assert component['id'] == 'cut:foo' and component['member_functions'] == ['foo', 'root']
        assert component['ownership'] == 'unassigned_callgraph_diagnostic'
        assert [row['symbol'] for row in component['imports']] == ['outside']
        assert {row['symbol'] for row in component['exports']} == {'foo', 'root'}
        assert component['exports'][0]['btf'] == types['functions']['foo']
        assert plan['native_candidates'][0]['symbol'] == 'outside'
        assert plan['summary']['per_function_admitted'] == 2
        # Codegen evidence can select a callee before independent admission;
        # grouping must not turn its failed per-function verdict into a pass.
        run(*command, '--cut-selection', 'compiled')
        all_compiled = json.loads((work / 'derived.json').read_text())['components']
        assert len(all_compiled) == 1
        assert all_compiled[0]['member_functions'] == ['foo', 'outside', 'root']
        assert all_compiled[0]['imports'] == [] and all_compiled[0]['cut_selection'] == 'compiled'
        assert json.loads((work / 'plan.json').read_text())['summary']['per_function_admitted'] == 2
        run(*command)  # The admitted-only default is unchanged.
        # Use the compiler-produced manifest directly in the normal linker.
        run(args.linker.resolve(), '--manifest', work / 'derived.json', '--component', 'cut:foo',
            '--units', units, '--native-addresses', work / 'addresses.tsv',
            '--native-btf-functions', work / 'native.txt', '--out', work / 'linked.bc',
            '--graph', args.out / 'linked-calls.tsv')
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        # A unified first-stage table is consumed directly, without a Python
        # coverage/member generator. Pending load has not passed verification.
        (work / 'coverage.tsv').write_text('function\tfirst_failure_stage\tfirst_failure\tpending_stage\nfoo\t\t\tsubstitute\nroot\t\t\tload\noutside\tresolve\tmissing_btf\t\n')
        run(*command)
        isolated = json.loads((work / 'derived.json').read_text())['components']
        assert len(isolated) == 1 and isolated[0]['member_functions'] == ['foo']
        assert json.loads((work / 'plan.json').read_text())['summary']['per_function_admitted'] == 1
        run(*command, '--cut-selection', 'compiled')
        assert json.loads((work / 'derived.json').read_text())['components'][0]['member_functions'] == ['foo', 'outside', 'root']
        # Compiler-side link failures can precede codegen. Use R's actual
        # emitted-object column rather than guessing from the stage name.
        (work / 'coverage.tsv').write_text('function\tfirst_failure_stage\tfirst_failure\tcompiler_emitted\nfoo\tload\tpermission\t1\nroot\tload\ttype\t1\noutside\tlink\tno_object\t0\n')
        run(*command, '--cut-selection', 'compiled')
        emitted = json.loads((work / 'derived.json').read_text())['components']
        assert len(emitted) == 1 and emitted[0]['member_functions'] == ['foo', 'root']
        summary = json.loads((work / 'plan.json').read_text())['summary']
        assert summary['per_function_compiled'] == 2 and summary['per_function_admitted'] == 0
        # Completed end-to-end rows have no pending column; only a row that
        # passed the complete pipeline has both failure fields empty.
        (work / 'coverage.tsv').write_text('function\tfirst_failure_stage\tfirst_failure\nfoo\t\t\nroot\tload\targument_type\noutside\topen\tinvalid_object\n')
        run(*command)
        summary = json.loads((work / 'plan.json').read_text())['summary']
        assert summary['per_function_compiled'] == 3 and summary['per_function_admitted'] == 1
        # Existing M3 memberships remain authoritative, even if the admitted
        # function's component is incomplete. No ownership ambiguity is resolved.
        manifest.write_text(json.dumps({'components': [{'id': 'existing', 'member_functions': ['foo', 'outside'],
            'exports': [{'symbol': 'foo', 'btf': types['functions']['foo']}], 'imports': []}]}))
        run(*command)
        assert json.loads((work / 'derived.json').read_text())['components'] == json.loads(manifest.read_text())['components']
        # Missing actual unit evidence is an explicit failure, not a singleton.
        manifest.write_text('{"components": []}')
        units.write_text('function\tunit\n')
        failure = run(*command, ok=False)
        assert failure.returncode and 'missing admitted cut unit: foo' in failure.stderr
        failure = run(*command, '--cut-selection', 'compiled', ok=False)
        assert failure.returncode and 'missing compiled cut unit: foo' in failure.stderr
        failure = run(*command, '--cut-selection', 'unknown', ok=False)
        assert failure.returncode and 'must be admitted or compiled' in failure.stderr
        (args.out / 'derived.json').write_text(json.dumps(generated, indent=2) + '\n')
        (args.out / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    print('LK_CUT_COMPONENTS_HOST_PASS actual native-cut graph, complete source group, native boundary, image BTF exports, unified admission selection, M3 membership retention; KVM unmeasured')


if __name__ == '__main__':
    main()
