"""Compare independent return summaries against the values at each exit."""
import csv
import errno
import gzip
import io

import pytest

from runtime.tests.fixtures.safety_policy import (
    build_driver, check_readonly_execution, load_objects, profile_inputs, result_declarations,
)
from tests.toolchain import ROOT, libbpf
from tools import toolchain
from tools.common import run_logged


def _check_call_result(log, function, *registers):
    """Inspect the caller state immediately after each summarized call."""
    lines = log.splitlines()
    calls = [i for i, line in enumerate(lines)
             if f"('{function}') is global and assumed valid" in line]
    assert calls, (function, log[-1200:])
    for i in calls:
        # Pointer IDs vary between calls. Keep the actual type and extent.
        state = [value.partition('(id=')[0] for value in lines[i + 1].partition(': ')[2].split()]
        for register in registers:
            assert register in state, (function, register, state)


@pytest.mark.guest
def test_nullable_summaries(request, tmp_path):
    tree = request.config.getoption('--runtime-tree')
    if tree is None:
        pytest.skip('provide --runtime-tree for the matching kernel types')
    image, output, run = profile_inputs(request, 'nullable-summaries')
    driver, includes = build_driver(tmp_path, run)
    header = tmp_path/'btf-header'
    run(['cc', '-O2', *includes, ROOT/'tools/componentizer/btf/btf_header.c',
         libbpf(), '-lelf', '-lz', '-lzstd', '-o', header])
    types = run_logged([header, tree/'build/vmlinux', 'anon_inode_getfile'],
                       commands=[], record=output/'types.json', record_output=True, text=True)
    (tmp_path/'native_types.h').write_text(types.stdout)
    generator = toolchain.path('test-whole_kernel-bpf_codegen')
    files = {'driver': driver}
    sources = {f'{kind}-{i}': (kind, i, 'PROGRAM_ENTRY')
               for kind, count in [('null', 8), ('typed', 7)] for i in range(count)}
    # Use the same consumer controls as the native entry tests. Only the
    # two positive programs below are ever staged for execution.
    sources['null-deref'] = ('null', 9, 'PROGRAM_ENTRY')
    for action in ('write', 'null', 'call', 'store'):
        sources[f'typed-{action}'] = ('typed', 0, action.upper() + '_CONTROL')
    cases = {}
    for name, (kind, case, flag) in sources.items():
        cases[name] = case
        bc, obj = tmp_path/f'{name}.bc', tmp_path/f'{name}.o'
        source = ROOT/f'runtime/measure/{kind}_result.bpf.c'
        args = ['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char',
                '-Wno-return-stack-address', '-D'+flag, f'-DCASE={case}', *includes,
                '-I'+str(tmp_path)]
        if flag == 'STORE_CONTROL':
            # The allocation intrinsic needs CO-RE type ID lowering.
            run([*args, '-c', source, '-o', obj])
        else:
            run([*args, '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', bc])
            run([generator, '-mcpu=v3', bc, '-o', obj])
        # A forwarder's declaration cannot stand in for the leaf's.
        leaf = 'u_ops_result' if kind == 'typed' else 'u_null_leaf'
        tags = sorted(tag for fn, tag in result_declarations(obj) if fn == leaf)
        expected = ['ret:ro_kernel_btf'] if kind == 'typed' else ['ret:null']
        if name == 'null-5':
            expected = ['ret:nulljunk']
        elif name == 'null-6':
            expected.append('ret:ro_mem:1')
        assert tags == expected, (name, tags)
        files[obj.name] = obj
    positive = {'null-0': 7, 'typed-0': 7}
    # A None verdict means admission only. The original component policy
    # permits writes and writable calls that the ordinary policy refuses.
    scalar = "invalid mem access 'scalar'"
    nullable = "invalid mem access 'rdonly_ptr_or_null_'"
    consumers = {
        # safe, plain livepatch, component livepatch
        'null-deref': (scalar, scalar, scalar),
        'typed-null': (nullable, nullable, nullable),
        'typed-write': ('write through a read-only BTF pointer', 'only read is supported', None),
        'typed-call': ('type=rdonly_ptr_ expected=ptr_', 'only read is supported', None),
        'typed-store': ('cannot store a read-only BTF pointer in a field', None, None),
    }
    refusal = {
        'null-5': 'invalid nullable result contract',
        'null-6': 'conflicting read-only result contract',
        'null-7': 'invalid nullable result contract',
    }
    typed = 'typed read-only result requires its permanent core object or NULL'
    for mode in ('component', 'plain'):
        profiles = load_objects(tmp_path, image, output, files, cases, mode,
                                component=mode == 'component')
        for policy, records in profiles.items():
            for name, (row, log) in records.items():
                if name in consumers:
                    safe, plain, component = consumers[name]
                    reason = safe if policy == 'safe' else (plain if mode == 'plain' else component)
                    expected = ('1', '0') if reason is None else ('0', '-13')
                    assert (row['loaded'], row['error']) == expected, (mode, policy, name, row)
                    if reason is not None:
                        assert reason in log, (mode, policy, name, log[-1200:])
                    continue
                detail = (mode, policy, name, row, log[-1200:])
                if policy == 'safe' and name == 'null-0':
                    for fn in ('u_null_leaf', 'u_null_forward', 'u_null_byte'):
                        _check_call_result(log, fn, 'R0=0')
                if policy == 'safe' and name == 'typed-0':
                    for fn in ('u_ops_result', 'u_ops_forward'):
                        _check_call_result(log, fn, 'R0=rdonly_ptr_or_null_file_operations')
                if not cases[name] or policy == 'livepatch':
                    assert (row['loaded'], row['error']) == ('1', '0'), detail
                    continue
                assert (row['loaded'], row['error']) == ('0', '-13'), detail
                if name == 'typed-5':
                    # Some kernels expose only a forward declaration of module.
                    assert typed in log or "reference type('FWD module') has no matches" in log, detail
                else:
                    default = typed if name.startswith('typed-') else 'expected a NULL result'
                    assert refusal.get(name, default) in log, detail
    check_readonly_execution(tmp_path, output, image, files, positive)


@pytest.mark.guest
def test_record_summaries(request, tmp_path):
    from tools.componentizer.tests.native_abi.test_record_result_guest import build_record_driver
    from tools.kvm_guest import guest

    tree = request.config.getoption('--runtime-tree')
    if tree is None:
        pytest.skip('provide --runtime-tree for the matching kernel types')
    image, output, _ = profile_inputs(request, 'record-summaries')
    build_record_driver(tmp_path, output, tree/'build', toolchain.path('bpf-codegen'))
    files = {name: tmp_path/name for name in ('program.o', 'driver')}
    declarations = result_declarations(files['program.o'])
    # Check each field's own offset and remaining extent before any load.
    expected = {
        'compiled_ro_array': ['ret:record-ro:0:16', 'ret:record-ro:1:15', 'ret:record-ro:2:14'],
        'program_record': ['ret:record-ro:0:8'],
        'program_scalar': ['ret:ro_mem:7'],
        'bridge_record': ['ret:record-ro:0:1'],
        'hidden_program': ['ret:record-ro:0:8'],
    }
    for function, tags in expected.items():
        actual = sorted(tag for fn, tag in declarations if fn == function)
        assert actual == tags, (function, actual)
    positive = {'ro_first', 'ro_second', 'ro_only', 'ro_both', 'ro_wide', 'ro_array'}
    storage = 'read-only result requires stable read-only storage'
    bounds = 'min value is outside of the allowed memory range'
    write = 'cannot write into rdonly_mem'
    refusal = {
        'bad_program_storage': storage, 'bad_program_bridge': storage,
        'bad_forged': storage, 'bad_borrowed': storage, 'bad_second_branch': storage,
        'bad_bounds': 'R3 ' + bounds, 'bad_hidden_bounds': bounds,
        'bad_write': 'R0 ' + write, 'bad_hidden_write': write,
        'bad_hidden_borrowed': 'cannot spill pointers to stack into stack frame of the caller',
        'bad_hidden_overwrite': "invalid mem access 'scalar'",
    }
    # Livepatch preserves the original compiler contracts. Even a successful
    # load of a negative control must report zero comparisons.
    livepatch = (positive - {'ro_wide', 'ro_array'}) | {
        'bad_forged', 'bad_borrowed', 'bad_second_branch', 'bad_program_storage', 'bad_program_bridge',
    }
    # The caller can read its own map through the actual buffer stores.
    # This control must never acquire the permanent kernel result summary.
    checked = positive | {'bad_hidden_program'}
    cases = checked | refusal.keys()
    profiles = {'safe': checked, 'safe-component': checked, 'livepatch': livepatch,
                'livepatch-component': cases - {'bad_bounds'}}
    for label, admitted in profiles.items():
        safe = label.startswith('safe')
        guest(tmp_path/label, output, image.resolve(), files,
              f'/driver /program.o /output --{label} > /output/results.csv 2> /output/stderr\n',
              label, memory_mib=2048, timeout_seconds=240, retire_staging=True)

        def read(name):
            return gzip.decompress((output/label/(name+'.gz')).read_bytes()).decode()

        rows = list(csv.DictReader(io.StringIO(read('results.csv'))))
        assert len(rows) == len(cases) and {row['program'] for row in rows} == cases, rows
        for row in rows:
            name = row['program']
            error = errno.EINVAL if safe and name == 'bad_hidden_borrowed' else errno.EACCES
            assert int(row['load_rc']) == (0 if name in admitted else -error), (label, row)
            assert row['errors'] == '0', (label, row)
            execute = name in positive and name in admitted
            assert int(row['comparisons']) == (512 if execute else 0), (label, row)
            if safe and name in refusal:
                log = read(name+'.verifier')
                assert refusal[name] in log, (label, row, log[-1200:])
        if safe:
            # Scalar fields must stay scalar even beside a returned pointer.
            _check_call_result(read('ro_first.verifier'), 'compiled_ro_first',
                               'R0=rdonly_mem(sz=14)', 'R3=scalar()')
            _check_call_result(read('ro_second.verifier'), 'compiled_ro_second',
                               'R0=scalar()', 'R3=rdonly_mem(sz=17)')
            _check_call_result(read('ro_both.verifier'), 'compiled_ro_both',
                               'R0=rdonly_mem(sz=16)', 'R3=rdonly_mem(sz=15)')
            for name in ('ro_array', 'bad_hidden_program'):
                log = read(name+'.verifier')
                _, returned, caller = log.partition('returning from callee:')
                assert returned and 'is global and assumed valid' not in log, log[-1500:]
                if name == 'ro_array':
                    for offset in (1, 2, 3):
                        assert f'rdonly_mem(sz=17,imm={offset})' in caller, caller[-1500:]
                else:
                    assert 'map_value(map=program.rodata,' in caller, caller[-1500:]
                    assert 'rdonly_mem(' not in caller, caller[-1500:]
        assert read('launch.rc').strip() == '0', read('stderr')[-1000:]
