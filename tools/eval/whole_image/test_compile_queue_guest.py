"""Execute real compiler outputs made through the cancellable compilation queue."""
import argparse
import csv
import gzip
import io
from pathlib import Path
import subprocess
from unittest.mock import patch
import pytest
from tests.toolchain import ROOT, WORK, build, libbpf
from tools.kvm_guest import guest
import run as pipeline


@pytest.mark.guest
def test_compile_queue(guest_arguments):
    parser=argparse.ArgumentParser()
    for name in ['work','out','image','codegen']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(guest_arguments)
    work,out=args.work.resolve(),args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    compiler=work/'compiler';compiler.mkdir()
    (compiler/'units').symlink_to(build('whole_kernel/batch_units.cpp'))
    plugin=build('plan/x86_ir_pass.cpp',plugin=True)
    def execute(label,argv):
        result=subprocess.run(list(map(str,argv)),capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        result.check_returncode()
    source=work/'source.bc'
    execute('source',['clang-18','-O2','-g','-I'+str(ROOT/'kernel/tools/lib'),'-emit-llvm','-c',here/'compile_queue_fixture.c','-o',source])
    units=work/'units';units.mkdir()
    def lower(build,source,folder,logs):
        execute('lower-'+folder.name,['opt-18','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,always-inline,globaldce,verify',source,'-o',folder/'bpf.bc'])
        execute('codegen-'+folder.name,[args.codegen.resolve(),'-stack-size-section',folder/'bpf.bc','-o',folder/'program.o'])
        return 'compiled','',folder/'program.o'
    # Only the stage recipe is fixture-sized. Extraction, bounded submission,
    # row/output publication and cleanup execute the production queue.
    with patch('scratch.unit_directory',return_value=units),patch.object(pipeline,'lower',side_effect=lower),patch.object(pipeline,'stages',return_value=[]),patch.object(pipeline,'final_lowered_unit',side_effect=lambda folder,stages:folder/'bpf.bc'):
        rows=pipeline.compile_all(compiler,out/'compile',source,[dict(id=i,function='queued'+str(i))for i in range(3)],2,None)
    assert len(rows)==3 and all(r['compiled']for r in rows.values())
    objects=work/'objects';objects.mkdir()
    for i in rows:
        (objects/(str(i)+'.o')).write_bytes(gzip.decompress((out/'compile/objects'/(str(i)+'.o.gz')).read_bytes()))
    execute('driver',['clang++-18','-O2','-static','-I'+str(WORK/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),here/'compile_queue_driver.cpp',libbpf(),'-lelf','-lz','-lzstd','-o',work/'driver'])
    guest(work/'guest',out,args.image.resolve(),{'driver':work/'driver',**{'objects/'+p.name:p for p in objects.iterdir()}},'/driver /objects /output > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n','compile-queue',memory_mib=1024,timeout_seconds=180)
    raw=out/'compile-queue'
    assert gzip.decompress((raw/'rc.gz').read_bytes()).strip()==b'0'
    rows=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'results.csv.gz').read_bytes()).decode())))
    assert len(rows)==3 and all(r['load_rc']=='0'and r['errors']=='0'and r['comparisons']=='512'for r in rows)
