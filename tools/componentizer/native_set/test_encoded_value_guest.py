"""Execute storage-width normalization against separate native C in KVM."""
import argparse
import csv
import gzip
import io
import json
import re
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import ROOT, WORK, build, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_encoded_storage_values(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
        return result

    source = here / 'encoded_value_fixture.c'
    flags = ['clang-18', '-O2', '-g', '-gdwarf-5']
    run_logged([*flags, '-DENCODED_EXECUTABLE', '-no-pie', source, '-o', work / 'native'], out / ('native' + '.log.gz'))
    reader = build('native_set/test_encoded_storage.cpp')
    encoder = build('native_set/append_static_vars.cpp')
    run_logged([reader, 'vocabulary', work / 'native', 'values', work / 'old.btf'], out / ('vocabulary' + '.log.gz'))
    run_logged(['llvm-objcopy-18', '--add-section=.BTF=' + str(work / 'old.btf'), work / 'native', work / 'image'], out / ('image' + '.log.gz'))
    run_logged([*flags, '-emit-llvm', '-c', source, '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    # Exercise the missing-location route with exact original Native IR,
    # including the linkage spelling retained by the real whole-image LTO.
    text = run_logged(['llvm-dis-18', work / 'source.bc', '-o', '-'], out / ('native-ir' + '.log.gz')).stdout.decode()
    for name in ['ordinary', 'inverse', 'offset', 'negative', 'wide']:
        text = re.sub(r'(!DIGlobalVariable\(name: "' + name + r'",)(?! linkageName:)',
                      r'\1 linkageName: "' + name + '",', text)
    (work / 'native-source.ll').write_text(text)
    run_logged(['llvm-objcopy-18', '--strip-debug', work / 'image', work / 'no-locations'], out / ('drop-locations' + '.log.gz'))
    run_logged([encoder, work / 'no-locations', work / 'old.btf', work / 'native.btf', '--retained-storage', '--source-storage=' + str(work / 'native-source.ll')], out / ('encode' + '.log.gz'))
    run_logged(['llvm-objcopy-18', '--update-section=.BTF=' + str(work / 'native.btf'), work / 'no-locations', work / 'typed-image'], out / ('typed-image' + '.log.gz'))
    binder = build('native_set/typed_kernel_globals.cpp')
    bindings = json.loads(run_logged([binder, work / 'source.bc', work / 'typed-image', work / 'bound.bc', '--require-bound'], out / ('bind' + '.log.gz')).stdout)
    assert sum(bool(row.get('encoded_value')) for row in bindings) == 5
    # Independent fixture cells let native and BPF executions start with the
    # same state. This is not an in-place Linux-storage execution claim.
    private_storage = build('native_set/test_encoded_private_storage.cpp')
    run_logged([private_storage, work / 'source.bc', work / 'bound.bc', work / 'private.bc'], out / ('fixture-storage' + '.log.gz'))
    run_logged([*flags, '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'encoded_value_program.c', '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'))
    run_logged(['llvm-link-18', work / 'private.bc', work / 'entry.bc', '-o', work / 'linked.bc'], out / ('link' + '.log.gz'))
    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'linked.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    instructions = run_logged(['llvm-objdump-18', '-dr', work / 'program.o'], out / ('instructions' + '.log.gz')).stdout
    assert b'bpf_throw' not in instructions
    run_logged([*flags, '-c', source, '-o', work / 'oracle.o'], out / ('native-oracle' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), here / 'encoded_value_driver.cpp', work / 'oracle.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver', 'program.o': work / 'program.o'},
          '/driver /program.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
          'encoded-values', memory_mib=1024, timeout_seconds=180)
    raw = out / 'encoded-values'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0'
    assert rows[0]['tier'] == 'ordinary'
    log = gzip.decompress((raw / 'encoded.verifier.gz').read_bytes()).decode()
    assert 'verifier bug' not in log
    for member in ['encoded_step', 'encoded_first', 'encoded_second', 'encoded_read']:
        assert log.count('Validating ' + member + '()') == 1
        assert "('" + member + "') is safe for any args that match its prototype" in log
