"""Execute checked pointer fields in native record results in KVM."""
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
def test_record_result_calls(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'kernel-build', 'codegen', 'pahole']:
        parser.add_argument('--' + name, type=Path, required=True)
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
    run('source', ['clang-18', '-O2', '-funsigned-char', '-Xclang', '-disable-llvm-passes', '-g', '-I' + str(ROOT / 'kernel/tools/lib'),
                   '-emit-llvm', '-c', here / 'record_result_program.c', '-o', work / 'source.bc'])
    # Use the production native-global binder. Function-local optimization
    # keeps callers consuming the actual record result registers.
    run('optimize', ['opt-18', '-passes=function(sroa,instcombine,simplifycfg)',
                     work / 'source.bc', '-o', work / 'optimized.bc'])
    run('native-btf', ['llvm-objcopy-18', '--dump-section=.BTF=' + str(work / 'native.btf'),
                       args.kernel_build.resolve() / 'vmlinux', work / 'native.o'])
    binder = build('native_set/typed_kernel_globals.cpp')
    run('bind', [binder, work / 'optimized.bc', work / 'native.btf', work / 'bound.bc'])
    run('lower', ['opt-18', '-load-pass-plugin=' + str(lowering),
                  '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'bound.bc', '-o', work / 'bpf.bc'])
    run('codegen', [args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'])
    entries = work / 'entries'
    entries.write_text('compiled_ro_first\ncompiled_ro_second\ncompiled_ro_only\ncompiled_ro_both\ncompiled_ro_wide\ncompiled_ro_array\n')
    entry_abi = build('component_link/entry_abi.cpp')
    run('entry-abi', [entry_abi, work / 'source.bc', work / 'program.o', entries, work / 'entry-abi.json'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'),
                   here / 'record_result_driver.cpp', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    module = work / 'module'
    module.mkdir()
    for name in ['record_result_module.c', 'types.h', 'stack_types.h', 'record_result.h']:
        (module / name).write_bytes((here / name).read_bytes())
    (module / 'Makefile').write_bytes((here / 'RecordResultMakefile').read_bytes())
    run('module', ['make', '-C', args.kernel_build.resolve(), 'LLVM=-18', 'M=' + str(module), 'PAHOLE=' + str(args.pahole.resolve()),
                   'PAHOLE_FLAGS=--btf_gen_optimized --skip_encoding_btf_inconsistent_proto', '-j2', 'modules'])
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
    assert len(rows) == 24 and all(row['passed'] == '1' for row in rows)
    for path in data.glob('*.verifier.gz'):
        assert b'verifier bug' not in gzip.decompress(path.read_bytes())
