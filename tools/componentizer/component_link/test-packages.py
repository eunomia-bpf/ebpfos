#!/usr/bin/env python3
"""Selected-package C++ planning and actual binary ELF/BTF controls; host only."""
import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile


def run(*command, ok=True):
    result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
    if ok and result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


HEAD = '''
struct object { long first; long second; };
struct state { long counter; };
struct state shared;
'''
IMAGE = HEAD + '''
long foo(struct object *p) { return p->first; }
long root(struct object *p) { return p->second; }
long copied(struct object *p) { return p->first + p->second; }
long lk_bridge_foo(struct object *p) { return p->first; }
_Bool boolean(struct object *p) { return p->first != 0; }
void faulting(struct object *p) { p->first = 0; }
'''
CALLER = HEAD + '''
long root(struct object *p) { return p->second; }
long copied(struct object *p) { return p->first + p->second; }
long lk_bridge_foo(struct object *p) { return p->first; }
'''
CALLEE = HEAD + '''
long foo(struct object *p) { return p->first; }
long copied(struct object *p) { return p->first + p->second; }
'''
STATUS = HEAD + '''
struct ebpfos_indirect_result { int status; };
void faulting(struct object *p, struct ebpfos_indirect_result *out) {
    p->first = 0; out->status = 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--btf-versions', type=Path, required=True)
    args = parser.parse_args()
    linker, versions = args.linker.resolve(), args.btf_versions.resolve()
    with tempfile.TemporaryDirectory(prefix='lk-cpp-packages-') as directory:
        work = Path(directory)

        def elf(path, source):
            code = path.with_suffix('.c')
            code.write_text(source)
            run('clang', '-g', '-O1', '-c', code, '-o', path)
            run('pahole', '-J', path)
            return path

        image = elf(work / 'image.o', IMAGE)
        type_file = work / 'types.json'
        run(versions, '--btf', image, '--out', type_file)
        types = json.loads(type_file.read_text())

        def interface(symbol, **extra):
            return {'symbol': symbol, 'btf': copy.deepcopy(types['functions'][symbol]), **extra}

        state = types['type_versions']['state'][0]['version']
        caller, callee, fault = [work / name for name in ('caller', 'callee', 'fault')]
        for package, source in ((caller, CALLER), (callee, CALLEE), (fault, STATUS)):
            package.mkdir()
            elf(package / 'component.o', source)
        contracts = [
            {'exports': [interface('root')], 'members': [interface('root'), interface('copied')],
             'imports': [interface('foo', bridge='lk_bridge_foo')]},
            {'exports': [interface('foo')], 'members': [interface('foo'), interface('copied')],
             'imports': []}]
        for package, symbol in ((caller, 'root'), (callee, 'foo'), (fault, 'faulting')):
            (package / 'entries.tsv').write_text(f'symbol\tentry\tpolicy\n{symbol}\tentry_{symbol}\tstatic\n')
            (package / 'members.tsv').write_text('symbol\tpolicy\n' + f'{symbol}\tstatic\n' +
                                              ('' if package == fault else 'copied\tstatic\n'))
            (package / 'component-contract.json').write_text(json.dumps({
                'read_type_versions': {'state': state}, 'write_type_versions': {'state': state}}))
        fault_contract = {'exports': [interface('faulting')], 'imports': [],
                          'member_lowerings': {'faulting': 'indirect-void-status-output'}}
        (fault / 'interfaces.json').write_text(json.dumps(fault_contract))
        packages, output = work / 'packages.txt', work / 'plan.json'

        def resolve(value=contracts, paths=(caller, callee), loading_image=None, ok=True):
            for package, contract in zip((caller, callee), value):
                (package / 'interfaces.json').write_text(json.dumps(contract))
            packages.write_text(''.join(str(path) + '\n' for path in paths))
            command = [linker, '--packages', packages, '--plan-out', output]
            if loading_image is not None:
                command += ['--image-btf', loading_image]
            result = run(*command, ok=ok)
            if ok:
                return json.loads(output.read_text())
            assert result.returncode, result.stdout
            return result.stderr

        plan = resolve(loading_image=image)
        assert plan['load_order'] == [1, 0] and len(plan['bindings']) == 1
        assert plan['package_image_check']['packages'] == 2
        assert not plan['ambiguous_members']  # copied member is not an export
        assert plan['package_components'][0]['member_functions'] == ['copied', 'root']
        assert plan['package_components'][0]['entry_symbols'] == ['root']
        assert plan['replacement'] == 'rebind exporter handle; importer programs remain loaded'
        assert resolve()['load_order'] == [1, 0]  # plan-only requires no objects/image

        # Use the old runner's API too: Python performs subprocess/JSON I/O only.
        wrapper_path = Path(__file__).resolve().parents[3] / 'experiments/lk-component-linker/package-plan.py'
        spec = importlib.util.spec_from_file_location('lk_packages', wrapper_path)
        wrapper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wrapper)
        os.environ['LK_LINKER'] = str(linker)
        assert wrapper.plan((caller, callee))['load_order'] == [1, 0]
        assert wrapper.verify_image((caller, callee), image)['package_image_check']['packages'] == 2

        cyclic = copy.deepcopy(contracts)
        cyclic[1]['imports'] = [interface('root', bridge='lk_bridge_root')]
        plan = resolve(cyclic)
        assert plan['dependency_order'] == [{'components': ['0', '1'], 'stubs_first': True}]
        assert len(plan['bindings']) == 2
        for symbol, reason in (('absent', 'unbound selected component import'),
                               ('copied', 'unbound selected component import'),
                               ('root', 'component import is a local member')):
            bad = copy.deepcopy(contracts)
            bad[0]['imports'][0]['symbol'] = symbol
            assert reason in resolve(bad, ok=False)
        for key, reason in (('prototype', 'BTF function type'), ('type_versions', 'interface type version')):
            bad = copy.deepcopy(contracts)
            record = bad[1]['exports'][0]['btf'][0]
            record[key] = 'wrong' if key == 'prototype' else {'object': 'wrong'}
            assert reason in resolve(bad, ok=False)
        bad = copy.deepcopy(contracts)
        bad[0]['imports'] = [interface('copied', bridge='lk_bridge_copied')]
        bad[1]['exports'].append(interface('copied'))
        assert 'unbound selected component import' in resolve(bad, ok=False)
        original_entries = (callee / 'entries.tsv').read_text()
        original_members = (callee / 'members.tsv').read_text()
        (callee / 'entries.tsv').write_text('symbol\tentry\tpolicy\nroot\tentry_root\tstatic\n')
        (callee / 'members.tsv').write_text(original_members + 'root\tstatic\n')
        assert 'duplicate selected export' in resolve(ok=False)
        (callee / 'entries.tsv').write_text(original_entries)
        (callee / 'members.tsv').write_text(original_members)
        wrong_state = elf(work / 'state.o', IMAGE.replace('struct state { long counter;',
                                                        'struct state { long extra; long counter;'))
        assert 'shared type version mismatch' in resolve(loading_image=wrong_state, ok=False)
        elf(caller / 'component.o', CALLER.replace('long lk_bridge_foo(', 'int lk_bridge_foo('))
        assert 'actual importer/image BTF function type mismatch' in resolve(loading_image=image, ok=False)
        elf(caller / 'component.o', CALLER.replace('long root(', 'int root('))
        assert 'actual export/image BTF function type mismatch' in resolve(loading_image=image, ok=False)
        elf(caller / 'component.o', CALLER)
        bad = copy.deepcopy(contracts)
        bad[0]['members'] = [interface('root')]
        assert 'package member contract missing: copied' in resolve(bad, loading_image=image, ok=False)

        # Keep the observed extra-status-pointer ABI honest using actual BTF.
        assert resolve(paths=(fault,), loading_image=image)['package_image_check']['packages'] == 1
        for source, reason in (
            (STATUS.replace('int status;', 'unsigned int status;'), 'status-result integer mismatch'),
            (STATUS.replace('int status;', 'long status;'), 'status-result layout mismatch'),
            (STATUS.replace('int status;', 'int extra; int status;'), 'status-result layout mismatch'),
            (STATUS.replace('struct object *p,', 'long *p,').replace('p->first = 0;', '*p = 0;'), 'source argument mismatch'),
            (STATUS.replace('int status;', 'int result;').replace('out->status', 'out->result'), 'status-result field mismatch')):
            elf(fault / 'component.o', source)
            assert reason in resolve(paths=(fault,), loading_image=image, ok=False)
        elf(fault / 'component.o', STATUS)
        missing = copy.deepcopy(fault_contract)
        missing.pop('member_lowerings')
        (fault / 'interfaces.json').write_text(json.dumps(missing))
        assert 'actual export/image BTF function type mismatch' in resolve(paths=(fault,), loading_image=image, ok=False)
        missing['member_lowerings'] = {'faulting': 'unknown'}
        (fault / 'interfaces.json').write_text(json.dumps(missing))
        assert 'unsupported compiler-private member ABI' in resolve(paths=(fault,), loading_image=image, ok=False)
        missing['member_lowerings'] = {'faulting': None}
        (fault / 'interfaces.json').write_text(json.dumps(missing))
        assert 'malformed compiler-private member ABI' in resolve(paths=(fault,), loading_image=image, ok=False)

        # The output pointer must remain writable and untagged as emitted.
        (fault / 'interfaces.json').write_text(json.dumps(fault_contract))
        elf(fault / 'component.o', STATUS.replace('struct ebpfos_indirect_result *out',
                                                'const struct ebpfos_indirect_result *out').replace('out->status = 0;', '(void)out;'))
        assert 'status-result layout mismatch' in resolve(paths=(fault,), loading_image=image, ok=False)

        boolean = work / 'boolean'
        boolean.mkdir()
        (boolean / 'entries.tsv').write_text('symbol\tentry\tpolicy\nboolean\tentry_boolean\tglobal\n')
        (boolean / 'interfaces.json').write_text(json.dumps({'exports': [interface('boolean')], 'imports': []}))
        elf(boolean / 'component.o', HEAD + '_Bool boolean(struct object *p) { return p->first; }')
        resolve(paths=(boolean,), loading_image=image)
        elf(boolean / 'component.o', HEAD + 'unsigned char boolean(struct object *p) { return p->first; }')
        assert 'actual export/image BTF function type mismatch' in resolve(paths=(boolean,), loading_image=image, ok=False)
    print('LK_CPP_PACKAGES_HOST_PASS selected exports, private copies, SCCs, binary ELF/image ABI and status-layout refusals, Python orchestration')


if __name__ == '__main__':
    main()
