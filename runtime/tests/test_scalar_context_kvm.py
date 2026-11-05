"""Native scalar context assumptions keep one checked object and its bounds."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_recorded

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_scalar_context(request,tmp_path):
    supplied=os.environ.get('EBPFOS_SCALAR_CONTEXT_INPUTS')
    if not supplied:pytest.skip('set EBPFOS_SCALAR_CONTEXT_INPUTS to the source-built module')
    inputs=Path(supplied);output=request.config.getoption('--guest-results')/'scalar-context'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2)+'\n');result.check_returncode()
    loader=tmp_path/'check'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/scalar_context_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json', newline='\n')
    files={'check':loader}
    for case in range(22):
        obj=tmp_path/f'case-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *includes, '-c', ROOT / 'runtime/tests/scalar_context_entry.bpf.c', '-o', obj], commands, output / 'build.json', newline='\n')
        files[obj.name]=obj
    arms=[]
    if baseline:=os.environ.get('EBPFOS_SCALAR_CONTEXT_BASELINE'):
        arms.append(('baseline',Path(baseline),inputs/'before-module/scalar_context_fixture.ko',False))
    arms.append(('candidate',request.config.getoption('--kernel-image'),inputs/'module/scalar_context_fixture.ko',True))
    observed=[]
    for label,image,module,accepted in arms:
        guest(tmp_path/label,output,image,{**files,'fixture.ko':module},
              '/bin/busybox insmod /fixture.ko\n/check '+
              ' '.join(f'/case-{case}.o' for case in range(22))+
              ' > /output/results.csv 2> /output/loader.log\n',
              label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'results.csv.gz').read_bytes()).decode())))
        observed.append((label,accepted,rows))
    for label,accepted,rows in observed:
        assert len(rows)==22,rows
        for row in rows:
            case=int(row['case']);positive=case<4 or case in (16,19)
            assert (row['loaded']=='1')==(accepted and positive),(label,row)
            if row['loaded']=='1':
                assert row['tier']=='0' and int(row['verified_insns'])>0,row
                assert row['observed']==('0' if case==19 else '18'),row
                log=gzip.decompress((output/label/f'case-{case}.verifier.gz').read_bytes()).decode()
                assert 'relies on verifier option B' in log
