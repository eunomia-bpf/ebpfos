"""Original scalar readers gain only upstream fault-safe read permission."""
from tools import toolchain
import csv
import gzip
import io
from pathlib import Path
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_logged as run_recorded

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_primitive_readers(request,tmp_path):
    output=request.config.getoption('--guest-results')/'primitive-readers'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    loader=tmp_path/'check'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/primitive_readers_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
    emitter=toolchain.path('test-whole_kernel-test_primitive_readers');files={}
    for case in range(15):
        before=tmp_path/f'before-{case}.bc';after=tmp_path/f'after-{case}.bc'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-inline', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/tests/primitive_readers.bpf.c', '-o', before], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_recorded([emitter, '--emit', before, after], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
        for arm,source in [('before',before),('after',after)]:
            obj=tmp_path/f'{arm}-{case}.o'
            run_recorded(['llc-18', '-mcpu=v4', '-filetype=obj', source, '-o', obj], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True);files[(arm,case)]=obj
    for arm in ['before','after']:
        guest(tmp_path/arm,output,request.config.getoption('--kernel-image'),
              {'check':loader,**{f'case-{case}.o':files[arm,case] for case in range(15)}},
              '/check '+' '.join(f'/case-{case}.o' for case in range(15))+
              ' > /output/results.csv 2> /output/loader.log\n',
              arm,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress(
            (output/arm/'results.csv.gz').read_bytes()).decode())))
        assert len(rows)==15
        for case,row in enumerate(rows):
            positive=case==6 or (arm=='after' and case in (0,1,2,3,10))
            assert (row['loaded']=='1')==positive,(arm,case,row)
            if positive:
                assert row['tier']=='0' and int(row['verified_insns'])>0,row
                assert row['run_error']=='0',row
                assert int(row['return_value'])==({1:23,2:0}.get(case,17)),row
                if case!=6:
                    log=gzip.decompress((output/arm/f'case-{case}.verifier.gz').read_bytes()).decode()
                    assert 'relies on verifier option A' in log,(case,log[-2000:])
            if arm=='after' and case in (7,9,14):
                log=gzip.decompress((output/arm/f'case-{case}.verifier.gz').read_bytes()).decode()
                reason={7:'invalid access',9:'cannot write',14:'untrusted provenance'}[case]
                assert reason in log,(case,log[-2000:])
