"""Compare default global stores with read-only and policy refusals under safe."""
from tools import toolchain
import csv
import gzip
import io
from pathlib import Path
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT=Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_global_writes(request,tmp_path, *, global_writes_baseline_image=None):
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')/'global-writes'
    output.mkdir(parents=True,exist_ok=True)
    library=libbpf()
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    commands=[]
    loader=tmp_path/'check'
    run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/global_writes_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'check':loader};codegen=toolchain.path('test-whole_kernel-bpf_codegen')
    for case in range(11):
        bc=tmp_path/f'case-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/tests/global_writes_entry.bpf.c', '-o', bc], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_logged((['llc-18', '-mcpu=v4', '-filetype=obj'] if case in (2, 3) else [codegen]) + [bc, '-o', obj], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
        files[obj.name]=obj
    arms = []
    if old := global_writes_baseline_image:
        arms.append(('baseline', Path(old)))
    arms.extend([('candidate', image), ('safe', image)])
    objects = ' '.join(f'/case-{case}.o' for case in range(11))
    for label, kernel in arms:
        flag = ' --safe' if label == 'safe' else ''
        guest(tmp_path/label, output, kernel, files,
              f'/check{flag} {objects} > /output/results.csv 2> /output/loader.log\n',
              label, memory_mib=2048, timeout_seconds=240, retire_staging=True)

    for label, _ in arms:
        def read(name):
            return gzip.decompress((output/label/f'{name}.gz').read_bytes()).decode()

        assert read('launch.rc').strip() == '0', read('loader.log')[-1000:]
        rows = list(csv.DictReader(io.StringIO(read('results.csv'))))
        livepatch = label == 'candidate'
        for case, row in zip(range(11), rows, strict=True):
            assert row['case'] == str(case), row
            # Case 9 is a plain program. Only the read control is common to all arms.
            loaded = case == 10 or (livepatch and case != 9)
            assert row['loaded'] == ('1' if loaded else '0'), (label, row)
            if loaded:
                assert row['tier'] == '0' and int(row['verified_insns']) > 0, row
            if case == 10 or (livepatch and case < 2):
                assert row['run_error'] == '0' and row['return_value'] == str(11 if case == 10 else 17), row
            else:
                assert row['run_error'] == '-1', row
            if not loaded and label != 'baseline':
                log = read(f'case-{case}.verifier')
                if case in (5, 6, 9):
                    reason = 'cannot write into rdonly_mem'
                elif case == 7:
                    reason = 'safe policy: write through a read-only BTF pointer'
                else:
                    reason = 'safe policy: write to non-allowlisted global'
                assert reason in log, (label, case, log[-1000:])
