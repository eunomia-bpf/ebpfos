"""Execute the sixth native argument across compiled, kfunc and field calls."""
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
from pathlib import Path
import re
import subprocess

import pytest
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged
from tools.componentizer.tests.native_abi import module_build


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'kernel-build', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    # A shared guest config may carry it; unset falls back to the pahole that
    # matches the tree's vmlinux (module_build.pahole).
    parser.add_argument('--pahole', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    assembly = toolchain.path('test-plan-x86_ir_pass-plugin')
    run_logged(['clang-18', '-O2', '-g', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'program.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(assembly), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'source.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([args.codegen.resolve(), work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-tests-native_abi-driver.o'), libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    module = work / 'module'
    module.mkdir(exist_ok=True)
    for name in ['module.c', 'types.h', 'Makefile']:
        (module / name).write_bytes((here / name).read_bytes())
    module_build.build('p_native_abi.ko', module, args.kernel_build, out, args.pahole)
    guest(work / 'guest', out, args.image.resolve(),
          {'driver': work / 'driver', 'program.o': work / 'program.o', 'fixture.ko': module / 'p_native_abi.ko'},
          '/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\n'
          'echo $? > /output/module.rc\n'
          '/driver /program.o /output > /output/results.csv 2> /output/stderr\n'
          'echo $? > /output/rc\n', 'native-abi', memory_mib=1024, timeout_seconds=180)
    data = out / 'native-abi'
    assert gzip.decompress((data / 'module.rc.gz').read_bytes()).strip() == b'0'
    assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 14 and all(row['passed'] == '1' for row in rows)
    for row in rows:
        if row['load_rc'] != '0':
            continue
        code = gzip.decompress((data / (row['program'] + '.jit.gz')).read_bytes())
        decoded = subprocess.run(['llvm-mc-18', '-triple=x86_64', '-disassemble'],
                                 input=' '.join(hex(byte) for byte in code).encode(), capture_output=True, check=True)
        (out / (row['program'] + '-jit.log.gz')).write_bytes(gzip.compress(decoded.stdout + decoded.stderr))
        assert not decoded.stderr
        if row['program'] in ['direct6', 'native6', 'indirect6']:
            assert b'%r9' in decoded.stdout
        if row['program'] in ['indirect6', 'indirect_pair', 'indirect_padded']:
            assert len(re.findall(rb'\bcallq?\s+\*%r[a-z0-9]+', decoded.stdout)) == 1
