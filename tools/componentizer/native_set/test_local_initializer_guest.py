"""Compile a local constant record without importing a nonexistent object."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import ROOT, WORK, build, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_local_initializer(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'vmlinux', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    def run(label, argv, failed=False):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        if not failed:
            result.check_returncode()
        return result

    flags = ['clang-18', '-O2', '-g', '-Xclang', '-disable-llvm-passes']
    run_logged([*flags, '-emit-llvm', '-c', here / 'local_initializer_fixture.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged([*flags, '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'local_initializer_program.c', '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'))
    run_logged(['llvm-link-18', work / 'source.bc', work / 'entry.bc', '-o', work / 'linked.bc'], out / ('link' + '.log.gz'))
    if args.before:
        before = run_logged([args.before.resolve(), work / 'linked.bc', args.vmlinux.resolve(), work / 'before.bc', '--require-bound'], out / ('before' + '.log.gz'), check=not True)
        assert before.returncode == 6 and not (work / 'before.bc').exists()
    binder = build('native_set/typed_kernel_globals.cpp')
    bindings = json.loads(run_logged([binder, work / 'linked.bc', args.vmlinux.resolve(), work / 'bound.bc', '--require-bound'], out / ('bind' + '.log.gz')).stdout)
    assert sum(row.get('copies', 0) for row in bindings if row['status'] == 'constant local initializers') == 1
    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'bound.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged(['clang-18', '-O2', '-c', here / 'local_initializer_fixture.c', '-o', work / 'oracle.o'], out / ('oracle' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), here / 'local_initializer_driver.cpp', work / 'oracle.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver', 'program.o': work / 'program.o'},
          '/driver /program.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
          'local-initializer', memory_mib=1024, timeout_seconds=180)
    raw = out / 'local-initializer'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0' and rows[0]['tier'] == 'ordinary'
    log = gzip.decompress((raw / 'local.verifier.gz').read_bytes()).decode()
    assert 'verifier bug' not in log
    assert log.count('Validating local_template()') == 1
    assert "('local_template') is safe for any args that match its prototype" in log
