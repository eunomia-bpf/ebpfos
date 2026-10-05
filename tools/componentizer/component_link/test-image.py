#!/usr/bin/env python3
"""Binary-BTF controls for stale loading-image contracts (host only)."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import tempfile


def run(*args, ok=True):
    result = subprocess.run(list(map(str, args)), text=True, capture_output=True)
    if ok and result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


FIXTURE = '''
struct object { long first; long second; };
struct state { long count; };
struct state shared_state;
__attribute__((noinline)) long foo(struct object *p) {
    ++shared_state.count;
    return p->first;
}
__attribute__((noinline)) long root(struct object *p) {
    ++shared_state.count;
    return foo(p) + p->second;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--btf-versions', type=Path, required=True)
    args = parser.parse_args()
    linker, versions = args.linker.resolve(), args.btf_versions.resolve()
    with tempfile.TemporaryDirectory(prefix='lk-cpp-image-') as directory:
        work = Path(directory)

        def image(name, code):
            source = work / (name + '.c')
            source.write_text(code)
            obj = work / (name + '.o')
            run('clang', '-O1', '-g', '-c', source, '-o', obj)
            run('pahole', '-J', obj)
            return obj

        matching = image('matching', FIXTURE)
        contract_file = work / 'types.json'
        run(versions, '--btf', matching, '--out', contract_file)
        types = json.loads(contract_file.read_text())
        component_types = {name: entries[0]['version']
                           for name, entries in types['type_versions'].items()}

        def interface(name):
            return {'symbol': name, 'btf': types['functions'][name]}

        manifest = {'components': [
            {'id': 'a', 'member_functions': ['root'], 'imports': [interface('foo')],
             'exports': [interface('root')], 'ownership': 'fixture',
             'read_type_versions': component_types, 'write_type_versions': component_types},
            {'id': 'b', 'member_functions': ['foo'], 'imports': [],
             'exports': [interface('foo')], 'ownership': 'fixture',
             'read_type_versions': component_types, 'write_type_versions': component_types}]}
        manifest_file = work / 'manifest.json'
        manifest_file.write_text(json.dumps(manifest))
        plan_file = work / 'plan.json'

        def resolve(path, value=manifest):
            manifest_file.write_text(json.dumps(value))
            run(linker, '--manifest', manifest_file, '--image-btf', path, '--plan-out', plan_file)
            return json.loads(plan_file.read_text())

        result = resolve(matching)
        assert len(result['bindings']) == 1 and not result['refused_bindings']
        assert result['image_binding_check']['accepted'] == 1
        assert result['image_binding_check']['refused'] == 0

        # IDs change when unrelated records precede these functions. Symbol,
        # signature and layout identity remain the binding contract.
        shifted = image('shifted', 'struct extra { long x; };\nstruct extra extra;\n' + FIXTURE)
        assert len(resolve(shifted)['bindings']) == 1
        bad_ids = copy.deepcopy(manifest)
        for component in bad_ids['components']:
            for item in component['imports'] + component['exports']:
                for record in item['btf']:
                    record['btf_id'] = 123456789
        assert len(resolve(matching, bad_ids)['bindings']) == 1

        changed_interface = image('layout', FIXTURE.replace('long first;', 'long inserted; long first;'))
        changed_state = image('state', FIXTURE.replace('struct state { long count; };',
                                                     'struct state { long extra; long count; };'))
        changed_prototype = image('prototype', FIXTURE.replace('long foo(', 'int foo('))
        missing_function = image('missing', 'int other(void) { return 1; }')
        for path, reason in (
            (changed_interface, 'loading image interface type version mismatch'),
            (changed_state, 'loading image shared type version mismatch or unavailable: state'),
            (changed_prototype, 'loading image BTF function type mismatch or unavailable'),
            (missing_function, 'loading image BTF function type mismatch or unavailable')):
            result = resolve(path)
            assert not result['bindings'] and result['image_binding_check']['refused'] == 1
            assert result['refused_bindings'][0]['reason'] == reason, result

        # _Bool and unsigned char occupy one byte but have different BTF
        # encoding. Equal storage width is insufficient for a native contract.
        boolean = image('boolean', FIXTURE.replace('long foo(', '_Bool foo('))
        unsigned_byte = image('unsigned-byte', FIXTURE.replace('long foo(', 'unsigned char foo('))
        run(versions, '--btf', boolean, '--out', contract_file)
        boolean_types = json.loads(contract_file.read_text())
        boolean_manifest = copy.deepcopy(manifest)
        boolean_manifest['components'][0]['imports'][0]['btf'] = boolean_types['functions']['foo']
        boolean_manifest['components'][1]['exports'][0]['btf'] = boolean_types['functions']['foo']
        assert len(resolve(boolean, boolean_manifest)['bindings']) == 1
        result = resolve(unsigned_byte, boolean_manifest)
        assert not result['bindings']
        assert result['refused_bindings'][0]['reason'] == 'loading image BTF function type mismatch or unavailable'

        # The same stale-image refusal reaches actual LLVM extraction; it must
        # not demote the resolved component import to a native candidate.
        manifest_file.write_text(json.dumps(manifest))
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'matching.c',
            '-o', work / 'input.bc')
        command = [linker, '--manifest', manifest_file, '--component', 'a',
                   '--input', work / 'input.bc', '--out', work / 'component.bc',
                   '--graph', work / 'calls.tsv']
        run(*command, '--image-btf', matching)
        failure = run(*command, '--image-btf', changed_interface, ok=False)
        assert failure.returncode and 'component import refused: foo: loading image' in failure.stderr
    print('LK_CPP_IMAGE_HOST_PASS binary BTF match, stale prototype/interface/shared layout and bool encoding refusals, IDs ignored')


if __name__ == '__main__':
    main()
