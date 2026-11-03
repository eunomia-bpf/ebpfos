"""Execute native stack arguments and hidden result buffers in a real guest."""
import argparse
import csv
import gzip
import io
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import ROOT, WORK, build, libbpf
from tools.kvm_guest import guest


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

    def run(name, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (out / (name + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()

    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run('source', ['clang-18', '-O2', '-g', '-funsigned-char', '-mstack-alignment=8', '-I' + str(ROOT / 'kernel/tools/lib'),
                   '-emit-llvm', '-c', here / 'stack.c', '-o', work / 'source.bc'])
    run('native-btf', ['llvm-objcopy-18', '--dump-section=.BTF='+str(work/'native.btf'),
        args.kernel_build.resolve()/'vmlinux', work/'native.o'])
    binder = build('native_set/typed_kernel_globals.cpp')
    run('native-globals', [binder, work/'source.bc', work/'native.btf', work/'bound.bc'])
    run('lower', ['opt-18', '-load-pass-plugin=' + str(lowering),
                  '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'bound.bc', '-o', work / 'bpf.bc'])
    run('codegen', [args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'])
    entries = work / 'entries'
    entries.write_text('compiled7\ncompiled10\ncompiled_byval\ncompiled_rollback\ncompiled_sret\ncompiled_pairarg\ncompiled_packed\n')
    entry_abi = build('component_link/entry_abi.cpp')
    run('entry-abi', [entry_abi, work / 'source.bc', work / 'program.o',
                      entries, work / 'entry-abi.json'])
    run('driver', ['clang++-18', '-O2', '-static', '-I'+str(WORK/'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'),
                   here / 'stack_driver.cpp', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    module = work / 'module'
    module.mkdir(exist_ok=True)
    for name in ['stack_module.c', 'types.h', 'stack_types.h']:
        (module / name).write_bytes((here / name).read_bytes())
    (module / 'Makefile').write_bytes((here / 'StackMakefile').read_bytes())
    run('module', ['make', '-C', args.kernel_build.resolve(), 'LLVM=-18', 'M=' + str(module), '-j2', 'modules'] +
        (['PAHOLE=' + str(args.pahole.resolve())] if args.pahole else []))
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

    if not args.trusted:
        controls = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'controls.csv.gz').read_bytes()).decode())))
        assert len(controls) == 13 and all(row['passed'] == '1' for row in controls)
    for path in data.glob('*.verifier.gz'):
        assert b'verifier bug' not in gzip.decompress(path.read_bytes())
