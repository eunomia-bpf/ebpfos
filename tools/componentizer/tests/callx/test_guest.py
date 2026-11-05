"""Compile ordinary indirect calls and execute their field prototypes in KVM."""
import argparse
import csv
import gzip
import io
import re
import subprocess
from pathlib import Path

import pytest

from tests.toolchain import ROOT, build, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'module']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    source = ROOT / 'tools/componentizer/scope'
    assembly = build('plan/x86_ir_pass.cpp', plugin=True)
    codegen = build('whole_kernel/bpf_codegen.cpp')

    def run(name, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (out / (name + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()

    run_logged(['clang-18', '-O2', '-g', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', source / 'callx_test.bpf.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(assembly), '-passes=p-x86-lower,verify', work / 'source.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([codegen, work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(ROOT / 'kernel/tools/lib'), source / 'test_callx_kvm.cpp', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    guest(work, out, args.image.resolve(),
          {'driver': work / 'driver', 'program.o': work / 'program.o', 'fixture.ko': args.module.resolve()},
          '/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\n'
          'echo $? > /output/module.rc\n'
          '/driver /program.o /output > /output/results.csv 2> /output/stderr\n'
          'echo $? > /output/rc\n', 'callx', memory_mib=1024, timeout_seconds=180)
    data = out / 'callx'
    assert gzip.decompress((data / 'module.rc.gz').read_bytes()).strip() == b'0'
    assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 14 and all(row['passed'] == '1' for row in rows)
    for row in rows:
        if row['load_rc'] != '0' or row['callx_instructions'] == '0':
            continue
        code = gzip.decompress((data / (row['program'] + '.jit.gz')).read_bytes())
        decoded = subprocess.run(['llvm-mc-18', '-triple=x86_64', '-disassemble'],
                                 input=' '.join(hex(byte) for byte in code).encode(),
                                 capture_output=True, check=True)
        (out / (row['program'] + '-jit.log.gz')).write_bytes(gzip.compress(decoded.stdout + decoded.stderr))
        assert not decoded.stderr
        assert len(re.findall(rb'\bcallq?\s+\*%r[a-z0-9]+', decoded.stdout)) == int(row['callx_instructions'])
