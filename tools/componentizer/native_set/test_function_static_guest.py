"""Renamed C statics bind to and read the real native allocation."""
from functools import partial
from tools.common import run_labeled
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_function_static(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'vmlinux', 'source', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--symbol', required=True)
    parser.add_argument('--reader', type=Path)
    parser.add_argument('--extent', type=int, default=32)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    def run(label, argv, env=None):
        result = subprocess.run(list(map(str, argv)), capture_output=True, env=env)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
        return result
    run = partial(run_labeled, commands=commands, out=out)

    # The selected object retains the real C source debug declaration.
    # No source initializer is installed in program-private map storage.
    run('select', ['llvm-extract-18', '--glob=' + args.symbol, args.source.resolve(), '-o', work / 'selected.bc'])
    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-fshort-wchar']
    run('reader', [*flags, '-DPOOL_SIZE=' + str(args.extent), '-emit-llvm', '-c',
        args.reader.resolve() if args.reader else here / 'function_static_reader.c', '-o', work / 'reader.bc'])
    fixture = toolchain.path('test-native_set-test_function_static_input')
    run('rename', [fixture, work / 'selected.bc', work / 'reader.bc', args.symbol, work / 'source.bc'])
    storage = toolchain.path('test-native_set-kernel_global_storage_pass-plugin')
    result = json.loads(run('production-storage', ['opt-18', '-load-pass-plugin=' + str(storage),
        '-passes=ebpfos-native-kernel-globals,verify', work / 'source.bc', '-o', work / 'bound.bc'],
        env={**os.environ, 'EBPFOS_NATIVE_IMAGE': str(args.vmlinux.resolve()),
             'EBPFOS_TYPE_BTF': str(args.vmlinux.resolve())}).stdout)
    bound = [row for row in result['bindings'] if row['status'] == 'typed kernel symbol']
    assert len(bound) == 1 and bound[0]['symbol'] == args.symbol
    assert bound[0]['source_symbol'] == 'source_local_table'
    run('oracle', [*flags, '-c', work / 'source.bc', '-o', work / 'oracle.o'])
    run('entry', [*flags, '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'),
        '-target', 'bpf', '-emit-llvm', '-c', here / 'function_static_program.c', '-o', work / 'entry.bc'])
    run('link', ['llvm-link-18', work / 'bound.bc', work / 'entry.bc', '-o', work / 'linked.bc'])
    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    run('lower', ['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,default<O2>,verify',
        work / 'linked.bc', '-o', work / 'program.bc'])
    run('codegen', [args.codegen.resolve(), '-stack-size-section', work / 'program.bc', '-o', work / 'program.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), toolchain.path('guest-tools-componentizer-native_set-function_static_driver.o'), work / 'oracle.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver', 'program.o': work / 'program.o'},
        '/driver /program.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
        'function-static', memory_mib=1024, timeout_seconds=180)
    raw = out / 'function-static'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0'
    log = gzip.decompress((raw / 'static.verifier.gz').read_bytes()).decode()
    assert log.count('Validating local_static_read()') == 1
    assert "('local_static_read') is safe for any args that match its prototype" in log
    assert 'relies on verifier option' not in log
