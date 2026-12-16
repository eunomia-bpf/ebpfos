"""Typed native pointer cells retain only untrusted read permission."""
import csv
import gzip
import io
from pathlib import Path
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import case_option, guest
from tools.common import run_logged
ROOT=Path(__file__).resolve().parents[2]
@pytest.mark.guest
def test_pointer_globals(request,tmp_path, *, supplied=None):
    supplied = supplied or case_option(request, '--module', type=Path)
    if not supplied:pytest.skip('add the matched fixture --module to --guest-config for this test')
    module=Path(supplied)
    output=request.config.getoption('--guest-results')/'pointer-globals'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    loader=tmp_path/'check';run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/pointer_globals_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'check':loader,'fixture.ko':module}
    for case in range(20):
        obj=tmp_path/f'case-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', *includes, '-c', ROOT / 'runtime/tests/pointer_globals.bpf.c', '-o', obj], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True);files[obj.name]=obj
    command='/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\nmodule_rc=$?\necho $module_rc > /output/module.rc\nif [ "$module_rc" != 0 ]; then exit "$module_rc"; fi\n/check '+' '.join('/case-'+str(n)+'.o' for n in range(20))+' > /output/results.csv 2> /output/loader.log\n'
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image'),files,command,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/'candidate'/(name+'.gz')).read_bytes()).decode()
    assert read('module.rc').strip()=='0',read('module.log')
    assert read('launch.rc').strip()=='0',read('loader.log')
    rows = list(csv.DictReader(io.StringIO(read('results.csv'))))
    assert {(r['policy'], int(r['case'])) for r in rows} == {
        (policy, n) for policy in ('safe', 'livepatch') for n in range(20)}
    for row in rows:
        policy, case = row['policy'], int(row['case'])
        log = read(f'{policy}-{case}.verifier')
        safe = policy == 'safe'
        # Scalar and void cells do not supply an extent for a safe read.
        positive = case in (0, 1, 2, 3, 6, 7, 12, 14, 15, 19) or (not safe and case in (4, 5))
        assert (row['loaded'] == '1') == positive, (row, log[-1500:])
        assert bool(row['return_value']) == (safe and positive), row
        if positive:
            assert row['tier'] == '0', row
            if case < 8 or case == 19:
                assert 'verifier option A' in log
            if case in (14, 15):
                assert 'btf_func' in log
        elif case == 9:
            assert row['load_error'] == '-13' and 'rdonly_trusted_ptr_' in log and '(7b)' in log
        else:
            reasons = {4: 'known memory extent', 5: 'known memory extent',
                       8: 'non-allowlisted shared field' if safe else 'not writable',
                       10: 'scalar', 11: 'null', 13: 'unbounded', 16: 'user memory',
                       17: 'percpu memory', 18: 'trusted'}
            assert reasons[case] in log.lower(), (row, log[-1500:])
