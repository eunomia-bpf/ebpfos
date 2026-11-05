"""Checked results retain in-place permanent kernel data, never init storage."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build, libbpf
from tests.compiler.btf import btf_types
from tools.kvm_guest import guest
from tools.common import run_recorded

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_readonly_native(request,tmp_path):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/'readonly-native';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    loader=tmp_path/'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    files={'loader':loader};source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/readonly_native.bpf.c').read_bytes())
    generator=build('whole_kernel/bpf_codegen.cpp')
    for case in range(10):
        bc=tmp_path/f'case-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', source, '-o', bc], commands, output / 'build.json')
        run_recorded([generator, bc, '-o', obj], commands, output / 'build.json');files[obj.name]=obj
        types=btf_types(obj);tags={}
        for item in types.values():
            if item['kind']==17 and item['name'].startswith(('ret:ro_mem:','ret:ro_kernel_mem:')):
                tags[types[item['target']]['name']]=item['name']
        if case<4:
            assert tags['native_bytes']=='ret:ro_kernel_mem:17',tags
            assert tags['forward_bytes']==f'ret:ro_kernel_mem:{7 if case==1 else 17}',tags
        elif case==5:assert tags['native_bytes']=='ret:ro_kernel_mem:2048',tags
        elif case==7:assert tags['native_bytes']==tags['forward_bytes']=='ret:ro_kernel_mem:16',tags
    baseline=os.environ.get('BPF_NATIVE_RESULT_BASELINE_IMAGE')
    arms=[('baseline',Path(baseline),False)] if baseline else []
    arms.append(('candidate',image,True))
    def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
    for label,kernel,accepted in arms:
        launch='/loader '+('--execute /case-0.o /case-1.o /case-7.o' if accepted else '/case-0.o')+' > /output/results.csv 2> /output/loader.log\n'
        if accepted:
            launch+='mv /output/control-0.verifier /output/zero.verifier\nmv /output/control-1.verifier /output/offset.verifier\nmv /output/control-2.verifier /output/record.verifier\n'
            launch+='/loader '+' '.join(f'/case-{case}.o' for case in (2,3,4,5,6,8,9))+' > /output/negative.csv 2> /output/negative.log\n'
        guest(tmp_path/label,output,kernel.resolve(),files,launch,label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        positive=rows(output/label/'results.csv.gz')
        assert len(positive)==(3 if accepted else 1)
        for case,row in enumerate(positive):
            assert (row['loaded']=='1')==accepted,row
            if accepted:assert row['run_error']=='0' and row['return_value']==str([48,97,0][case]),row
        if not accepted:
            log=gzip.decompress((output/label/'control-0.verifier.gz').read_bytes()).decode()
            assert ('read-only result requires stable unmanaged array storage' in log or 'return value not void or scalar' in log),log[-3000:]
        else:
            rejected=rows(output/label/'negative.csv.gz')
            assert len(rejected)==7 and all(row['loaded']=='0' for row in rejected),rejected
            for case in (5,6):
                log=gzip.decompress((output/label/f'control-{case-2}.verifier.gz').read_bytes()).decode()
                assert ('record pointer result requires permanent native storage' if case==5 else 'read-only result requires stable unmanaged array storage') in log,log[-3000:]

            log=gzip.decompress((output/label/'control-5.verifier.gz').read_bytes()).decode()
            assert 'read-only result overlaps typed or managed fields' in log,log[-3000:]
