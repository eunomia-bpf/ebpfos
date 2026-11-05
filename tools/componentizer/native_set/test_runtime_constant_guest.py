"""Native and compiled readers use the same original boot capture cells."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import ROOT, WORK, build, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_runtime_constants(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'vmlinux', 'source', 'headers', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    def run(label, argv, failed=False, env=None):
        result = subprocess.run(list(map(str, argv)), capture_output=True, env=env)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        if not failed:
            result.check_returncode()
        return result

    run_logged(['clang-18', '-O2', '-g', '-gdwarf-5', '-DP_RUNTIME_UNIT', '-I' + str(args.headers.resolve()), '-emit-llvm', '-c', args.source.resolve(), '-o', work / 'source.bc'], out / ('source' + '.log.gz'), env=None)
    native = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    run_logged(['opt-18', '-load-pass-plugin=' + str(native), '-passes=wk-native-linkage-names,verify', work / 'source.bc', '-o', work / 'native.bc'], out / ('native-preparation' + '.log.gz'), env=None)
    units = build('whole_kernel/batch_units.cpp')
    run_logged([units, '--input', work / 'native.bc', '--out', work / 'units', '--select-function=p_runtime_native_word,p_runtime_native_shift'], out / ('extract-source' + '.log.gz'), env=None)
    roots = list(csv.DictReader((work / 'units/functions-0.tsv').open(), delimiter='\t'))
    assert {row['function'] for row in roots} == {'p_runtime_native_word', 'p_runtime_native_shift'}
    run_logged(['llvm-link-18', *[work / 'units' / (row['id'] + '.bc') for row in roots], '-o', work / 'extracted.bc'], out / ('link-source' + '.log.gz'), env=None)
    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,verify', work / 'extracted.bc', '-o', work / 'lowered.bc'], out / ('lower' + '.log.gz'), env=None)
    run_logged(['llvm-extract-18', '--func=p_runtime_native_word', '--func=p_runtime_native_shift', '--glob=__ebpfos_captured_runtime_ptr_p_runtime_value', '--glob=__ebpfos_captured_runtime_shift_p_runtime_shift', work / 'lowered.bc', '-o', work / 'selected.bc'], out / ('select' + '.log.gz'), env=None)
    if args.before:
        previous = run_logged([args.before.resolve(), work / 'selected.bc', args.vmlinux.resolve(), work / 'before.bc', '--require-bound'], out / ('before' + '.log.gz'), check=not True, env=None)
        assert previous.returncode == 6 and not (work / 'before.bc').exists()
    binder = build('native_set/typed_kernel_globals.cpp')
    rows = json.loads(run_logged([binder, work / 'selected.bc', args.vmlinux.resolve(), work / 'bound.bc', '--require-bound'], out / ('bind' + '.log.gz'), env=None).stdout)
    assert sum(row['status'] == 'typed kernel symbol' for row in rows) == 2
    # The production pass must also work when ordinary compiler types come
    # from detached BTF: ELF allocation/immutability facts come from the image.
    run_logged(['llvm-objcopy-18', '--dump-section=.BTF=' + str(work / 'native.btf'), args.vmlinux.resolve(), '/dev/null'], out / ('detached-types' + '.log.gz'), env=None)
    storage = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    command = ['opt-18', '-load-pass-plugin=' + str(storage),
        '-passes=ebpfos-native-kernel-globals,verify', work / 'selected.bc', '-o', work / 'production.bc']
    env = {key: value for key, value in os.environ.items() if key != 'EBPFOS_NATIVE_IMAGE'}
    env['EBPFOS_TYPE_BTF'] = str(work / 'native.btf')
    detached = json.loads(run_logged(command, out / ('detached-storage' + '.log.gz'), env=env).stdout)
    # Missing allocation facts retain address-only native relocations. They
    # must not grant a typed readable view; the normal verifier owns refusal.
    statuses = [row['status'] for row in detached['bindings']]
    assert statuses.count('runtime capture is not immutable after boot') == 2
    assert statuses.count('native symbol relocation') == 2
    assert 'typed kernel symbol' not in statuses
    env['EBPFOS_NATIVE_IMAGE'] = str(args.vmlinux.resolve())
    production = json.loads(run_logged(command, out / ('production-storage' + '.log.gz'), env=env).stdout)
    assert sum(row['status'] == 'typed kernel symbol' for row in production['bindings']) == 2
    run_logged(['llvm-diff-18', work / 'bound.bc', work / 'production.bc'], out / ('production-equivalence' + '.log.gz'), env=None)
    source = here / 'runtime_constant_program.c'
    flags = ['clang-18', '-O2', '-g', '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib')]
    run_logged([*flags, '-target', 'bpf', '-emit-llvm', '-c', source, '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'), env=None)
    run_logged(['llvm-link-18', work / 'production.bc', work / 'entry.bc', '-o', work / 'program.bc'], out / ('link' + '.log.gz'), env=None)
    run_logged([args.codegen.resolve(), '-stack-size-section', work / 'program.bc', '-o', work / 'candidate.o'], out / ('codegen' + '.log.gz'), env=None)
    run_logged([*flags, '-target', 'bpf', '-DNATIVE_ORACLE', '-c', source, '-o', work / 'oracle.o'], out / ('oracle' + '.log.gz'), env=None)
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), here / 'runtime_constant_driver.cpp', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'), env=None)
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver', 'candidate.o': work / 'candidate.o', 'oracle.o': work / 'oracle.o'},
        '/driver /oracle.o /candidate.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
        'runtime-constants', memory_mib=1024, timeout_seconds=180)
    raw = out / 'runtime-constants'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    results = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(results) == 1 and results[0]['comparisons'] == '4096' and results[0]['errors'] == '0'
    assert results[0]['mutable_source_controls'] == '4096'
    log = gzip.decompress((raw / 'runtime.verifier.gz').read_bytes()).decode()
    for name in ['p_runtime_native_word', 'p_runtime_native_shift']:
        assert log.count('Validating ' + name + '()') == 1
        assert "('" + name + "') is safe for any args that match its prototype" in log
    assert 'relies on verifier option' not in log
