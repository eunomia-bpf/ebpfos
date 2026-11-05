"""Execute native-stack frames and retain precision and budget refusals."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import ROOT, build, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--baseline-image', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    assembly = build('plan/x86_ir_pass.cpp', plugin=True)
    codegen = build('whole_kernel/bpf_codegen.cpp')

    def run(name, argv, expected=True):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (out / (name + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        if expected:
            result.check_returncode()
        return result

    run_logged(['clang-18', '-O2', '-g', '-emit-llvm', '-c', here / 'program.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(assembly), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'source.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    old = run_logged([codegen, '--bpf-stack-size=512', work / 'bpf.bc', '-o', work / 'limited.o'], out / ('compiler-512' + '.log.gz'), check=False)
    assert old.returncode and b'stack limit' in old.stderr
    run_logged([codegen, '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged(['llvm-readelf-18', '--stack-sizes', work / 'program.o'], out / ('frames' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(ROOT / 'kernel/tools/lib'), here / 'driver.cpp', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    images = [('after', args.image)]
    if args.baseline_image:
        images.insert(0, ('before', args.baseline_image))
    for mode, image in images:
        target = out / mode
        target.mkdir()
        guest(work / mode, target, image.resolve(),
              {'driver': work / 'driver', 'program.o': work / 'program.o'},
              '/driver /program.o /output' + (' --baseline' if mode == 'before' else '') +
              ' > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n',
              'frames', memory_mib=1024, timeout_seconds=180)
        data = target / 'frames'
        assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
        rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
        assert len(rows) == 9 and all(row['passed'] == '1' for row in rows)
        for row in rows:
            if row['load_rc'] != '0':
                continue
            code = gzip.decompress((data / (row['program'] + '.jit.gz')).read_bytes())
            decoded = subprocess.run(['llvm-mc-18', '-triple=x86_64', '-disassemble'],
                                     input=' '.join(hex(byte) for byte in code).encode(),
                                     capture_output=True, check=True)
            (target / (row['program'] + '-jit.log.gz')).write_bytes(gzip.compress(decoded.stdout + decoded.stderr))
            assert not decoded.stderr
            assert re.search(rb'\bsubq\s+\$[0-9]+, %rsp', decoded.stdout)
            assert b'%gs:' not in decoded.stdout
