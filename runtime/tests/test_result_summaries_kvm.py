"""Compare independent return summaries against the values at each exit."""
import pytest

from runtime.tests.fixtures.safety_policy import (
    build_driver, check_readonly_execution, load_objects, profile_inputs,
)
from tests.toolchain import ROOT, libbpf
from tools import toolchain
from tools.aot.elf import btf_types
from tools.common import run_logged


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
    cases = {}
    for kind, count in [('null', 8), ('typed', 7)]:
        for case in range(count):
            name = f'{kind}-{case}'
            bc, obj = tmp_path/f'{name}.bc', tmp_path/f'{name}.o'
            run(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes',
                 '-g', '-funsigned-char', '-Wno-return-stack-address', '-DPROGRAM_ENTRY',
                 f'-DCASE={case}', *includes, '-I'+str(tmp_path), '-emit-llvm', '-c',
                 ROOT/f'runtime/measure/{kind}_result.bpf.c', '-o', bc])
            run([generator, '-mcpu=v3', bc, '-o', obj])
            tags = [t['name'] for t in btf_types(obj).values() if t['kind'] == 17]
            expected = 'ret:ro_kernel_btf' if kind == 'typed' else 'ret:null'
            assert (expected + ('junk' if name == 'null-5' else '')) in tags, (name, tags)
            files[obj.name] = obj
            cases[name] = case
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
                detail = (mode, policy, name, row, log[-1200:])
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
    check_readonly_execution(tmp_path, output, image, files, {'null-0': 7, 'typed-0': 7})


@pytest.mark.guest
def test_record_summaries(request, tmp_path):
    import csv
    import gzip
    import io

    from tools.componentizer.tests.native_abi.test_record_result_guest import build_record_driver
    from tools.kvm_guest import guest

    tree = request.config.getoption('--runtime-tree')
    if tree is None:
        pytest.skip('provide --runtime-tree for the matching kernel types')
    image, output, _ = profile_inputs(request, 'record-summaries')
    build_record_driver(tmp_path, output, tree/'build', toolchain.path('bpf-codegen'))
    files = {name: tmp_path/name for name in ('program.o', 'driver')}
    positive = {'ro_first', 'ro_second', 'ro_only', 'ro_both', 'ro_wide'}
    negative = {'bad_bounds', 'bad_write', 'bad_forged', 'bad_borrowed', 'bad_second_branch',
                'bad_hidden_bounds', 'bad_hidden_write', 'bad_hidden_borrowed', 'bad_hidden_overwrite'}
    for label in ('safe', 'safe-component'):
        guest(tmp_path/label, output, image.resolve(), files,
              f'/driver /program.o /output --{label} > /output/results.csv 2> /output/stderr\n',
              label, memory_mib=2048, timeout_seconds=240, retire_staging=True)

        def read(name):
            return gzip.decompress((output/label/(name+'.gz')).read_bytes()).decode()

        rows = list(csv.DictReader(io.StringIO(read('results.csv'))))
        assert {row['program'] for row in rows} == positive | negative, rows
        for row in rows:
            name = row['program']
            assert row['passed'] == '1' and row['errors'] == '0', row
            assert int(row['comparisons']) == (512 if name in positive else 0), row
            if name in {'bad_forged', 'bad_borrowed', 'bad_second_branch'}:
                assert 'read-only result requires stable read-only storage' in read(name+'.verifier')
        assert read('launch.rc').strip() == '0', read('stderr')[-1000:]
