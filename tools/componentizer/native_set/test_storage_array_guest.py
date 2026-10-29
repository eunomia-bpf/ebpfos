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
    run('native', [*flags, '-DSTORAGE_ARRAY_EXECUTABLE', '-no-pie', source, '-o', work / 'native'])
    run('native-btf', [args.pahole.resolve(), '-j1', '--btf_features=var,global_var', '--btf_encode_detached=' + str(work / 'native.btf'), work / 'native'])
    run('native-image', ['llvm-objcopy-18', '--add-section=.BTF=' + str(work / 'native.btf'), work / 'native', work / 'native-image'])
    views = build('native_set/append_storage_views.cpp')
    run('views', [views, work / 'native-image', work / 'storage.btf'])
    run('image', ['llvm-objcopy-18', '--update-section=.BTF=' + str(work / 'storage.btf'), work / 'native-image', work / 'image'])
    run('source', [*flags, '-emit-llvm', '-c', source, '-o', work / 'source.bc'])
    if args.before:
        before = run('before', [args.before.resolve(), work / 'source.bc', work / 'image', work / 'before.bc', '--require-bound'], failed=True)
        assert before.returncode == 6 and not (work / 'before.bc').exists()
    binder = build('native_set/typed_kernel_globals.cpp')
    bindings = json.loads(run('bind', [binder, work / 'source.bc', work / 'image', work / 'bound.bc', '--require-bound']).stdout)
    assert sum(row['status'] == 'typed kernel symbol' for row in bindings) == 1
    private_storage = build('native_set/test_array_private_storage.cpp')
    run('fixture-storage', [private_storage, work / 'source.bc', work / 'bound.bc', work / 'private.bc'])
    run('entry', [*flags, '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'storage_array_program.c', '-o', work / 'entry.bc'])
    run('link', ['llvm-link-18', work / 'private.bc', work / 'entry.bc', '-o', work / 'linked.bc'])
    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run('lower', ['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'linked.bc', '-o', work / 'bpf.bc'])
    run('codegen', [args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'])
    run('oracle', [*flags, '-c', source, '-o', work / 'oracle.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), here / 'storage_array_driver.cpp', work / 'oracle.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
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
