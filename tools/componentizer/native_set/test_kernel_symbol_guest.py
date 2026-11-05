"""Keep linker addresses scalar while compiling all source uses unchanged."""
import argparse,csv,gzip,io,subprocess
from pathlib import Path
import pytest
from tests.toolchain import ROOT,WORK,build,libbpf
from tools.kvm_guest import guest
from tools.common import run_logged

@pytest.mark.guest
def test_kernel_symbol_addresses(guest_arguments):
    p=argparse.ArgumentParser()
    for name in ['work','out','image','vmlinux','codegen']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(guest_arguments);work,out=a.work.resolve(),a.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    def run(label,args):
        result=subprocess.run(list(map(str,args)),capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode()
    binder=build('native_set/typed_kernel_globals.cpp');lower=build('plan/x86_ir_pass.cpp',plugin=True)
    run_logged(['clang-18', '-O2', '-g', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'kernel_symbol_fixture.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged([binder, work / 'source.bc', a.vmlinux.resolve(), work / 'bound.bc', '--require-bound'], out / ('bind' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(lower), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'bound.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([a.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), here / 'kernel_symbol_driver.cpp', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    guest(work/'guest',out,a.image.resolve(),{'driver':work/'driver','program.o':work/'program.o'},'/driver /program.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n','kernel-symbols',memory_mib=1024,timeout_seconds=180)
    raw=out/'kernel-symbols';assert gzip.decompress((raw/'rc.gz').read_bytes()).strip()==b'0'
    rows=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'results.csv.gz').read_bytes()).decode())))
    assert len(rows)==7 and all(r['passed']=='1'for r in rows)
