"""Execute checked pointer fields in native record results in KVM."""
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
from pathlib import Path
import pytest
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


def build_record_driver(work, out, kernel_build, codegen):
    here = Path(__file__).resolve().parent
    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    run_logged(['clang-18', '-O2', '-funsigned-char', '-Xclang', '-disable-llvm-passes', '-g', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'record_result_program.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    # Use the production native-global binder. Function-local optimization
    # keeps callers consuming the actual record result registers.
    run_logged(['opt-18', '-passes=function(sroa,instcombine,simplifycfg)', work / 'source.bc', '-o', work / 'optimized.bc'], out / ('optimize' + '.log.gz'))
    # The full symbol table distinguishes private program constants from
    # resident allocations, including symbols without a typed declaration.
    binder = toolchain.path('test-native_set-typed_kernel_globals')
    run_logged([binder, work / 'optimized.bc', kernel_build.resolve() / 'vmlinux', work / 'bound.bc'], out / ('bind' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'bound.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    entries = work / 'entries'
    entries.write_text('compiled_ro_first\ncompiled_ro_second\ncompiled_ro_only\ncompiled_ro_both\ncompiled_ro_wide\ncompiled_ro_array\n')
    run_logged(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-tests-native_abi-record_result_driver.o'), libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))


@pytest.mark.guest
def test_record_result_calls(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'kernel-build', 'codegen', 'pahole']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    build_record_driver(work, out, args.kernel_build, args.codegen)
    module = work / 'module'
    module.mkdir()
    for name in ['record_result_module.c', 'types.h', 'stack_types.h', 'record_result.h']:
        (module / name).write_bytes((here / name).read_bytes())
    (module / 'Makefile').write_bytes((here / 'RecordResultMakefile').read_bytes())
    run_logged(['make', '-C', ROOT / 'kernel', 'O=' + str(args.kernel_build.resolve()), 'LLVM=-18', 'M=' + str(module), 'PAHOLE=' + str(args.pahole.resolve()), '-j2', 'modules'], out / ('module' + '.log.gz'))
    guest(work / 'guest', out, args.image.resolve(),
          {'driver': work / 'driver', 'program.o': work / 'program.o', 'fixture.ko': module / 'p_record_result.ko'},
          '/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\n'
          'echo $? > /output/module.rc\n'
          '/driver /program.o /output' +
          ' > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n',
          'record_result-calls', memory_mib=1024, timeout_seconds=180)
    data = out / 'record_result-calls'
    assert gzip.decompress((data / 'module.rc.gz').read_bytes()).strip() == b'0'
    assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
    kinds = ('first', 'second', 'only', 'both', 'wide', 'array')
    linked = {f'{policy}-entry_{kind}' for policy in ('safe', 'livepatch') for kind in kinds}
    executed = linked | {f'ro_{kind}' for kind in kinds}
    assert len(rows) == len({row['program'] for row in rows}) == 18 + len(linked)
    assert {row['program'] for row in rows if row['comparisons'] != '0'} == executed
    for row in rows:
        assert (row['passed'], row['errors']) == ('1', '0'), row
        if row['program'] in executed:
            assert (row['load_rc'], row['link_rc'], row['comparisons']) == ('0', '0', '512'), row
    for path in data.glob('*.verifier.gz'):
        assert b'verifier bug' not in gzip.decompress(path.read_bytes())
