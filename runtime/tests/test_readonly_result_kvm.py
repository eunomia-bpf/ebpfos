"""Checked buffer results retain bounds, read-only rights and stable storage."""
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
from tools.componentizer.tests.test_abi_frame_types import btf_types

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_readonly_result(request,tmp_path):
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output=output/'readonly-result';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    loader=tmp_path/'loader'
    run(['cc','-O2','-static',*includes,ROOT/'runtime/measure/owned_scalar_load.c',library,'-lelf','-lz','-lzstd','-o',loader])
    files={'loader':loader}
    source=output/'source.c'
    source.write_bytes((ROOT/'runtime/measure/readonly_result.bpf.c').read_bytes())
    generator=build('whole_kernel/bpf_codegen.cpp')
    for case in range(13):
        bc=tmp_path/f'case-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run(['clang-18','-target','bpf','-O2','-g',f'-DCASE={case}',*includes,'-emit-llvm','-c',source,'-o',bc])
        run([generator,bc,'-o',obj]);files[obj.name]=obj
        tags=[t['name'] for t in btf_types(obj).values() if t['kind']==17 and t['name'].startswith('ret:ro_mem:')]
        assert (not tags) if case in (9,10) else tags and (case>2 or tags==['ret:ro_mem:4']),tags
    baseline=os.environ.get('BPF_RESULT_BASELINE_IMAGE')
    arms=[('baseline',Path(baseline),False)] if baseline else []
    arms.append(('candidate',image,True))
    for label,kernel,accepted in arms:
        selected=range(13) if accepted else range(1)
        launch='/loader '+('--execute ' if accepted else '')+'/case-0.o > /output/results.csv 2> /output/loader.log\n'
        if accepted:
            launch+='mv /output/control-0.verifier /output/positive.verifier\n'
            launch+='/loader '+' '.join(f'/case-{case}.o' for case in range(1,13))+' > /output/negative.csv 2> /output/negative.log\n'

        guest(tmp_path/label,output,kernel.resolve(),files,launch,label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'results.csv.gz').read_bytes()).decode())))
        if accepted:
            rows+=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'negative.csv.gz').read_bytes()).decode())))
        assert len(rows)==len(selected)
        for case,row in zip(selected,rows):
            assert (row['loaded']=='1')==(accepted and case==0),row
            if accepted and case==0:
                assert row['run_error']=='0' and row['return_value']=='21',row

        if accepted:
            expected={3:'invalid access to map value',4:'read-only result requires stable unmanaged array storage',
                      5:'read-only result requires stable unmanaged array storage',
                      6:'read-only result requires stable unmanaged array storage',
                      11:'read-only result requires stable unmanaged array storage',12:'read from map forbidden'}
            for case,message in expected.items():
                log=gzip.decompress((output/label/f'control-{case-1}.verifier.gz').read_bytes()).decode()
                assert message in log,(case,log[-2000:])
