"""Execute prototype-typed native record results through kfuncs and callx in KVM."""
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
from pathlib import Path
import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_native_record_calls(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'kernel-build', 'codegen', 'pahole']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    run_logged(['clang-18', '-O2', '-funsigned-char', '-g', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'native_record_program.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'source.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), toolchain.path('guest-tools-componentizer-tests-native_abi-native_record_driver.o'), libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    module = work / 'module'
    module.mkdir()
    for name in ['native_record_module.c', 'types.h', 'stack_types.h', 'native_record.h', 'record_result.h']:
        (module / name).write_bytes((here / name).read_bytes())
    (module / 'Makefile').write_bytes((here / 'NativeRecordMakefile').read_bytes())
    run_logged(['make', '-C', args.kernel_build.resolve(), 'LLVM=-18', 'M=' + str(module), 'PAHOLE=' + str(args.pahole.resolve()), 'PAHOLE_FLAGS=--btf_gen_optimized --skip_encoding_btf_inconsistent_proto', '-j2', 'modules'], out / ('module' + '.log.gz'))
    guest(work / 'guest', out, args.image.resolve(),
          {'driver': work / 'driver', 'program.o': work / 'program.o', 'fixture.ko': module / 'p_native_record.ko'},
          '/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\n'
          'echo $? > /output/module.rc\n'
          '/driver /program.o /output' +
          ' > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n',
          'native_record-calls', memory_mib=1024, timeout_seconds=180)
    data = out / 'native_record-calls'
    assert gzip.decompress((data / 'module.rc.gz').read_bytes()).strip() == b'0'
    assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 19 and all(row['passed'] == '1' for row in rows)
    for path in data.glob('*.verifier.gz'):
        assert b'verifier bug' not in gzip.decompress(path.read_bytes())
