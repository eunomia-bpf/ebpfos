"""Verified source stores retain native storage, bounds and function authority."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import build, libbpf
from tools.kvm_guest import guest
from tools.common import run_recorded

ROOT=Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_global_writes(request,tmp_path):
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')/'global-writes'
    output.mkdir(parents=True,exist_ok=True)
    library=libbpf()
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    commands=[]
    def run(args):
        args=list(map(str,args));result=subprocess.run(args,capture_output=True,text=True)
        commands.append(dict(argv=args,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2)+'\n')
        result.check_returncode()
    loader=tmp_path/'check'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/global_writes_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json', newline='\n')
    files={'check':loader};codegen=build('whole_kernel/bpf_codegen.cpp')
    for case in range(11):
        bc=tmp_path/f'case-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/tests/global_writes_entry.bpf.c', '-o', bc], commands, output / 'build.json', newline='\n')
        run_recorded((['llc-18', '-mcpu=v4', '-filetype=obj'] if case in (2, 3) else [codegen]) + [bc, '-o', obj], commands, output / 'build.json', newline='\n')
        files[obj.name]=obj
    arms=[]
    if old:=os.environ.get('BPF_GLOBAL_WRITES_BASELINE_IMAGE'):
        arms.append(('baseline',Path(old),False))
    arms.append(('candidate',image,True))
    observed=[]
    for label,kernel,accepted in arms:
        guest(tmp_path/label,output,kernel,files,
              '/check '+' '.join(f'/case-{case}.o' for case in range(11))+
              ' > /output/results.csv 2> /output/loader.log\n',
              label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress(
            (output/label/'results.csv.gz').read_bytes()).decode())))
        observed.append((label,accepted,rows))
    for label,accepted,rows in observed:
        assert len(rows)==11
        for case,row in enumerate(rows):
            assert (row['loaded']=='1')==((accepted and case<2) or case==10),row
            if row['loaded']=='1':
                assert row['tier']=='0' and int(row['verified_insns'])>0,row
                assert row['run_error']=='0' and row['return_value']==str(11 if case==10 else 17),row
        if accepted:
            for case,reason in [(2,'lacks source authority'),(3,'lacks source authority'),
                                (4,'invalid access'),(5,'cannot write'),(6,'cannot write'),
                                (7,'cannot write'),(8,'fixed scalar span'),(9,'cannot write')]:
                log=gzip.decompress((output/label/f'case-{case}.verifier.gz').read_bytes()).decode()
                assert reason in log,(case,log[-4000:])
