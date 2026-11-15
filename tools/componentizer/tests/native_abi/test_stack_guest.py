"""Execute native stack arguments and hidden result buffers in a real guest."""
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
from tools import toolchain
from tools.common import run_logged


@pytest.mark.guest
def test_stack(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'kernel-build', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--trusted', action='store_true')
    parser.add_argument("--pahole", type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    run_logged(['clang-18', '-O2', '-g', '-funsigned-char', '-mstack-alignment=8', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-x87', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'stack.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged(['llvm-objcopy-18', '--dump-section=.BTF=' + str(work / 'native.btf'), args.kernel_build.resolve() / 'vmlinux', work / 'native.o'], out / ('native-btf' + '.log.gz'))
    binder = toolchain.path('test-native_set-typed_kernel_globals')
    run_logged([binder, work / 'source.bc', work / 'native.btf', work / 'bound.bc'], out / ('native-globals' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'bound.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    entries = work / 'entries'
    entries.write_text('compiled7\ncompiled10\ncompiled_byval\ncompiled_rollback\ncompiled_sret\ncompiled_pairarg\ncompiled_packed\n')
    run_logged(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-tests-native_abi-stack_driver.o'), libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    module = work / 'module'
    module.mkdir(exist_ok=True)
    for name in ['stack_module.c', 'types.h', 'stack_types.h']:
        (module / name).write_bytes((here / name).read_bytes())
    (module / 'Makefile').write_bytes((here / 'StackMakefile').read_bytes())
    run_logged(['make', '-C', ROOT / 'kernel', 'O=' + str(args.kernel_build.resolve()), 'LLVM=-18', 'M=' + str(module), '-j2', 'modules',
                # The build tree links vmlinux itself, so it holds
                # vmlinux.symvers and never a Module.symvers; modpost reads
                # the latter and would see every kernel symbol as undefined.
                'KBUILD_EXTRA_SYMBOLS=' + str(args.kernel_build.resolve() / 'vmlinux.symvers'),
                # A module carries the kfunc BTF its program resolves an
                # extern through only when this is set at make parse time
                # (Makefile.modfinal:60 tests it with ifdef), and only when
                # .../scripts/Makefile.modfinal runs pahole v1.31 -- the
                # version that built vmlinux, not the PATH one.
                'CONFIG_DEBUG_INFO_BTF_MODULES=y',
                'PAHOLE=' + str(Path(args.pahole or toolchain.path('pahole')).resolve())], out / ('module' + '.log.gz'))
    guest(work / 'guest', out, args.image.resolve(),
          {'driver': work / 'driver', 'program.o': work / 'program.o', 'fixture.ko': module / 'p_native_stack.ko'},
          '/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\n'
          'echo $? > /output/module.rc\n'
          '/driver /program.o /output' + (' --trusted' if args.trusted else '') +
          ' > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n',
          'native-stack', memory_mib=1024, timeout_seconds=180)
    data = out / 'native-stack'
    assert gzip.decompress((data / 'module.rc.gz').read_bytes()).strip() == b'0'
    assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 7 and all(row['passed'] == '1' for row in rows)
    assert all(row['tier'] == ('trusted_kernel' if args.trusted else 'verified') for row in rows)


    for path in data.glob('*.verifier.gz'):
        assert b'verifier bug' not in gzip.decompress(path.read_bytes())
