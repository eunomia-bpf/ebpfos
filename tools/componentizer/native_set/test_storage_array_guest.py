"""Bind split array storage and compare mutable fixture cells in KVM."""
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
def test_storage_array(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'codegen', 'pahole']:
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

    source = here / 'storage_array_fixture.c'
    flags = ['clang-18', '-O2', '-g', '-gdwarf-5']
    run_logged([*flags, '-DSTORAGE_ARRAY_EXECUTABLE', '-no-pie', source, '-o', work / 'native'], out / ('native' + '.log.gz'))
    run_logged([args.pahole.resolve(), '-j1', '--btf_features=var,global_var', '--btf_encode_detached=' + str(work / 'native.btf'), work / 'native'], out / ('native-btf' + '.log.gz'))
    run_logged(['llvm-objcopy-18', '--add-section=.BTF=' + str(work / 'native.btf'), work / 'native', work / 'native-image'], out / ('native-image' + '.log.gz'))
    views = build('native_set/append_storage_views.cpp')
    run_logged([views, work / 'native-image', work / 'storage.btf'], out / ('views' + '.log.gz'))
    run_logged(['llvm-objcopy-18', '--update-section=.BTF=' + str(work / 'storage.btf'), work / 'native-image', work / 'image'], out / ('image' + '.log.gz'))
    run_logged([*flags, '-emit-llvm', '-c', source, '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    if args.before:
        before = run_logged([args.before.resolve(), work / 'source.bc', work / 'image', work / 'before.bc', '--require-bound'], out / ('before' + '.log.gz'), check=not True)
        assert before.returncode == 6 and not (work / 'before.bc').exists()
    binder = build('native_set/typed_kernel_globals.cpp')
    bindings = json.loads(run_logged([binder, work / 'source.bc', work / 'image', work / 'bound.bc', '--require-bound'], out / ('bind' + '.log.gz')).stdout)
    assert sum(row['status'] == 'typed kernel symbol' for row in bindings) == 1
    private_storage = build('native_set/test_array_private_storage.cpp')
    run_logged([private_storage, work / 'source.bc', work / 'bound.bc', work / 'private.bc'], out / ('fixture-storage' + '.log.gz'))
    run_logged([*flags, '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'storage_array_program.c', '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'))
    run_logged(['llvm-link-18', work / 'private.bc', work / 'entry.bc', '-o', work / 'linked.bc'], out / ('link' + '.log.gz'))
    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'linked.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged([*flags, '-c', source, '-o', work / 'oracle.o'], out / ('oracle' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), here / 'storage_array_driver.cpp', work / 'oracle.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver', 'program.o': work / 'program.o'},
          '/driver /program.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
          'storage-array', memory_mib=1024, timeout_seconds=180)
    raw = out / 'storage-array'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0' and rows[0]['tier'] == 'ordinary'
    log = gzip.decompress((raw / 'array.verifier.gz').read_bytes()).decode()
    assert 'verifier bug' not in log and log.count('Validating array_step()') == 1
    assert "('array_step') is safe for any args that match its prototype" in log
