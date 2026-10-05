#!/usr/bin/env python3
"""Host controls for the C++ manifest linker (no execution/admission claim)."""
import argparse
import copy
import gzip
import json
from pathlib import Path
import subprocess
import tempfile


def run(*args, ok=True):
    result = subprocess.run(list(map(str, args)), text=True, capture_output=True)
    if ok and result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def interface(symbol):
    return {"symbol": symbol, "btf": [{"prototype": '["fn","long",["long"]]',
                                     "type_versions": {"object": "v1"}}]}


def component(ident, symbol, imports=()):
    return {"id": ident, "member_functions": [symbol], "ownership": "fixture",
            "imports": [interface(name) for name in imports],
            "exports": [interface(symbol)], "read_type_versions": {"object": "v1"},
            "write_type_versions": {"object": "v1"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    linker = args.linker.resolve()
    manifest = {"components": [component('a', 'root', ('foo', 'outside')),
                               component('b', 'foo', ('bar',)),
                               component('c', 'bar', ('foo',)),
                               component('d', 'duplicate'), component('e', 'duplicate')]}
    manifest['components'][0]['member_functions'].append('member_only')
    with tempfile.TemporaryDirectory(prefix='lk-cpp-plan-') as directory:
        work = Path(directory)
        source = work / 'manifest.json'
        plan = work / 'plan.json'
        coverage = work / 'coverage.tsv'
        coverage.write_text('function\tbpf_codegen\tverified\nroot\tpass\tpass\n'
                            'foo\tpass\tfail\nduplicate\tfail\tfail\nabsent\tpass\tpass\n')

        def resolve(value, compressed=False):
            source.write_text(json.dumps(value))
            path = source
            if compressed:
                path = work / 'manifest.json.gz'
                path.write_bytes(gzip.compress(source.read_bytes()))
            run(linker, '--manifest', path, '--coverage', coverage, '--plan-out', plan)
            return json.loads(plan.read_text())

        actual = resolve(manifest)
        assert actual == resolve(manifest, compressed=True)
        assert actual['summary'] == {'cohort': 4, 'uniquely_assigned': 2, 'ambiguous': 1,
                                     'unassigned': 1, 'selected_component_candidates': 2,
                                     'per_function_compiled': 3, 'per_function_admitted': 2}
        assert actual['ambiguous_members'] == {'duplicate': ['d', 'e']}
        assert actual['unassigned_members'] == ['absent']
        assert actual['dependency_order'] == [
            {'components': ['b', 'c'], 'stubs_first': True},
            {'components': ['a'], 'stubs_first': False},
            {'components': ['d'], 'stubs_first': False},
            {'components': ['e'], 'stubs_first': False}]
        assert actual['replacement_importers']['b'] == ['a', 'c']
        assert actual['native_candidates'] == [
            {'importer': 'a', 'symbol': 'outside',
             'kind': 'native_candidate_requires_counted_U_binding'}]
        assert not actual['refused_bindings']
        # Unified compiler/link and libbpf relocation failures share a stage.
        # An emitted object is an explicit producer fact, not a stage guess.
        legacy_coverage = coverage.read_text()
        coverage.write_text('function\tfirst_failure_stage\tfirst_failure\tcompiler_emitted\n'
                            'root\t\t\t1\nfoo\tlink\tmissing_native_address\t0\n'
                            'duplicate\tlink\tlibbpf_call_relocation\t1\n'
                            'absent\tload\targument_type\t1\n')
        explicit = resolve(manifest)
        assert explicit['summary']['per_function_compiled'] == 3
        assert explicit['summary']['per_function_admitted'] == 1
        assert next(c for c in explicit['components'] if c['id'] == 'b')['per_function_compiled'] == 0
        assert explicit['bindings'] == actual['bindings']
        assert explicit['dependency_order'] == actual['dependency_order']
        coverage.write_text('function\tfirst_failure_stage\tfirst_failure\tcompiler_emitted\tpending_stage\n'
                            'root\t\t\t1\tsubstitute\nfoo\t\t\t\tbuild\n')
        pending = resolve(manifest)
        assert pending['summary']['cohort'] == 2
        assert pending['summary']['per_function_compiled'] == 1
        assert pending['summary']['per_function_admitted'] == 1
        coverage.write_text(legacy_coverage)
        assert actual['components'][0]['all_members'] == ['root', 'member_only']
        assert actual['components'][0]['selected_cohort_members'] == ['root']
        assert actual['bindings'][0] == {
            'importer': 'a', 'exporter': 'b', 'symbol': 'foo',
            'btf_prototype': '["fn","long",["long"]]',
            'interface_type_versions': {'object': 'v1'},
            'shared_type_versions': {'object': 'v1'}}

        # Each control changes a distinct part of the actual component contract.
        cases = []
        bad = copy.deepcopy(manifest)
        bad['components'][1]['exports'] = []
        cases.append((bad, 'missing or ambiguous export'))
        bad = copy.deepcopy(manifest)
        bad['components'][1]['exports'] *= 2
        cases.append((bad, 'missing or ambiguous export'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['imports'][0]['btf'][0]['prototype'] = 'different'
        cases.append((bad, 'missing, ambiguous or mismatched BTF function type'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['imports'][0]['btf'] = []
        cases.append((bad, 'missing, ambiguous or mismatched BTF function type'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['imports'][0]['btf'].append({'type_versions': {}})
        cases.append((bad, 'missing, ambiguous or mismatched BTF function type'))
        bad = copy.deepcopy(manifest)
        del bad['components'][0]['imports'][0]['btf'][0]['type_versions']
        cases.append((bad, 'missing interface type versions'))
        bad = copy.deepcopy(manifest)
        extra = copy.deepcopy(bad['components'][0]['imports'][0]['btf'][0])
        extra['type_versions']['object'] = 'v2'
        bad['components'][0]['imports'][0]['btf'].append(extra)
        cases.append((bad, 'ambiguous interface type versions'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['imports'][0]['btf'][0]['type_versions']['object'] = None
        cases.append((bad, 'unknown interface type version'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['imports'][0]['btf'][0]['type_versions']['object'] = 'v2'
        cases.append((bad, 'interface type version mismatch'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['write_type_versions']['object'] = 'v2'
        cases.append((bad, 'conflicting type version: object'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['read_type_versions']['object'] = 'v2'
        bad['components'][0]['write_type_versions']['object'] = 'v2'
        cases.append((bad, 'shared type version mismatch or unknown: object'))
        bad = copy.deepcopy(manifest)
        bad['components'][0]['read_type_versions']['object'] = None
        bad['components'][0]['write_type_versions']['object'] = None
        cases.append((bad, 'shared type version mismatch or unknown: object'))
        bad = copy.deepcopy(manifest)
        bad['components'].append(component('f', 'foo'))
        cases.append((bad, 'ambiguous_export_owner'))
        for bad, reason in cases:
            result = resolve(bad)
            assert {'importer': 'a', 'symbol': 'foo', 'reason': reason}.items() <= next(
                refusal.items() for refusal in result['refused_bindings']
                if refusal['importer'] == 'a' and refusal['symbol'] == 'foo'), reason

        # A copied private member is not a second callable export. Ownership
        # diagnostics retain the overlap, while symbol binding uses exports.
        private_copy = copy.deepcopy(manifest)
        private_copy['components'].append(component('private-copy', 'foo'))
        private_copy['components'][-1]['exports'] = []
        private_plan = resolve(private_copy)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / 'private-copy-manifest.json').write_text(json.dumps(private_copy, indent=2) + '\n')
            (args.out / 'private-copy-plan.json').write_text(json.dumps(private_plan, indent=2) + '\n')
        assert private_plan['ambiguous_members']['foo'] == ['b', 'private-copy']
        assert not private_plan['refused_bindings'], private_plan['refused_bindings']
        assert private_plan['bindings'] == actual['bindings']
        assert private_plan['replacement_importers']['b'] == ['a', 'c']
        assert private_plan['dependency_order'][0] == {'components': ['b', 'c'], 'stubs_first': True}
        # Losing the sole export still refuses the import: private ownership
        # is not permission for an uncounted native fallback.
        no_export = copy.deepcopy(private_copy)
        no_export['components'][1]['exports'] = []
        no_export_plan = resolve(no_export)
        assert any(item['importer'] == 'a' and item['symbol'] == 'foo' and
                   item['reason'] == 'missing or ambiguous export'
                   for item in no_export_plan['refused_bindings'])
        assert not any(item['symbol'] == 'foo' for item in no_export_plan['native_candidates'])

        # Feed the manifest straight to the IR linker, without a member list
        # or generated bridge. The native lowering path must skip resolved foo.
        (work / 'source.c').write_text('''
extern long outside(long);
__attribute__((noinline)) long foo(long x) { return x + 10; }
__attribute__((noinline)) long member_only(long x) { return x - 1; }
__attribute__((noinline)) long root(long x) { return foo(member_only(x)) + outside(x); }
''')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c',
            '-o', work / 'source.bc')
        (work / 'addresses.tsv').write_text('foo\t1234\noutside\t5678\n')
        (work / 'native.txt').write_text('foo\noutside\n')
        resolve(manifest)
        command = [linker, '--manifest', source, '--component', 'a',
                   '--input', work / 'source.bc', '--out', work / 'linked.bc',
                   '--graph', work / 'calls.tsv', '--native-addresses', work / 'addresses.tsv',
                   '--native-btf-functions', work / 'native.txt']
        run(*command)
        ir = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        assert any(line.startswith('define ') and '@root(' in line for line in ir.splitlines())
        assert any(line.startswith('define ') and '@member_only(' in line for line in ir.splitlines())
        assert any(line.startswith('declare ') and '@foo(' in line for line in ir.splitlines())
        assert not any(line.startswith('define ') and '@foo(' in line for line in ir.splitlines())
        assert 'ebpfos.component.import' in ir and 'ebpfos.component.load' in ir
        assert 'inttoptr (i64 4660 to ptr)' not in ir  # foo's 0x1234 native address
        assert 'inttoptr (i64 22136 to ptr)' in ir    # outside remains a native import
        assert 'root\tfoo\tcomponent_entry_pending' in (work / 'calls.tsv').read_text()
        assert 'root\tmember_only\tcompiled_direct' in (work / 'calls.tsv').read_text()
        resolve(private_copy)
        run(*command)
        assert 'root\tfoo\tcomponent_entry_pending' in (work / 'calls.tsv').read_text()
        resolve(manifest)
        run(linker, '--manifest', source, '--out', plan)
        without_census = json.loads(plan.read_text())
        assert without_census['summary']['cohort'] == 0
        assert without_census['bindings'] == actual['bindings']
        assert without_census['components'] == []
        (work / 'stubs.txt').write_text('foo\n')
        failure = run(*command, '--stub-imports', work / 'stubs.txt', ok=False)
        assert failure.returncode and 'unsupported import stub signature: foo' in failure.stderr
        bad = copy.deepcopy(manifest)
        bad['components'][0]['imports'][0]['btf'][0]['prototype'] = 'different'
        resolve(bad)
        failure = run(*command, ok=False)
        assert failure.returncode and 'component import refused: foo:' in failure.stderr
        failure = run(linker, '--manifest', source, '--component', 'missing',
                      '--input', work / 'source.bc', '--out', work / 'linked.bc',
                      '--graph', work / 'calls.tsv', ok=False)
        assert failure.returncode and 'unknown component: missing' in failure.stderr
        failure = run(linker, '--coverage', coverage, '--out', plan, ok=False)
        assert failure.returncode and 'manifest required' in failure.stderr
    print('LK_CPP_PLAN_HOST_PASS typed bindings, refusals, SCC order, members, counted-native separation')


if __name__ == '__main__':
    main()
