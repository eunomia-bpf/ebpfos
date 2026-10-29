"""Forward mandatory source memory requirements without changing instructions."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build,libbpf
from tools.kvm_guest import guest

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_required_call(request,tmp_path):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/'required-call';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv,env=None):
        argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    loader=tmp_path/'loader';run(['cc','-O2','-static',*includes,ROOT/'runtime/measure/owned_scalar_load.c',library,'-lelf','-lz','-lzstd','-o',loader])
    files={'loader':loader};source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/required_call.bpf.c').read_bytes())
    plugin=build('btf_type_pass.cpp',plugin=True)
    baseline=os.environ.get('BPF_REQUIRED_BASELINE_PLUGIN')
    arms=[('before',Path(baseline))] if baseline else []
    arms.append(('after',plugin))
    for case in range(4):
        bc=tmp_path/f'case-{case}.bc';plain=tmp_path/f'plain-{case}.o'
        run(['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks',f'-DCASE={case}',*includes,'-emit-llvm','-c',source,'-o',bc])
        run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',bc,'-o',plain])
        for arm,producer in arms:
            typed=tmp_path/f'{arm}-{case}.bc';obj=tmp_path/f'{arm}-{case}.o'
            run(['opt-18','-load-pass-plugin='+str(producer),'-passes=ebpfos-btf-call-types,verify',bc,'-o',typed],dict(os.environ,EBPFOS_TYPE_BTF=str(plain)))
            run(['llvm-diff-18',bc,typed])
            run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',typed,'-o',obj]);files[obj.name]=obj
    launch=''
    if baseline:launch+='/loader /before-0.o > /output/before.csv 2> /output/before.log\nmv /output/control-0.verifier /output/before.verifier\n'
    launch+='/loader --execute /after-0.o /after-2.o > /output/positive.csv 2> /output/positive.log\nmv /output/control-0.verifier /output/object.verifier\nmv /output/control-1.verifier /output/nullable.verifier\n'
    launch+='/loader /after-1.o /after-3.o > /output/negative.csv 2> /output/negative.log\n'
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
    positive=rows('positive.csv.gz');assert len(positive)==2
    for row,expected in zip(positive,('7','9')):assert row['loaded']=='1' and row['run_error']=='0' and row['return_value']==expected,row
    negative=rows('negative.csv.gz');assert len(negative)==2 and all(row['loaded']=='0' for row in negative),negative
    if baseline:
        before=rows('before.csv.gz');assert len(before)==1 and before[0]['loaded']=='0',before
        log=gzip.decompress((output/'candidate'/'before.verifier.gz').read_bytes()).decode()
        assert 'expected to be non-NULL' in log and 'Caller passes invalid args' in log,log[-3000:]
