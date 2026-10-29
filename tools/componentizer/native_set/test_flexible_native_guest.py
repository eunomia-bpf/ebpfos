"""Read an initialized Linux flexible allocation in place, against native C."""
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


@pytest.mark.guest
def test_flexible_native(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'vmlinux', 'source', 'codegen', 'kernel_source', 'kernel_build']:
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    parser.add_argument('--before-image', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    def run(label, argv, env=None, allow_failure=False):
        result = subprocess.run(list(map(str, argv)), capture_output=True, env=env)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        if not allow_failure:
            result.check_returncode()
        return result

    native = work / 'native'; native.mkdir(exist_ok=True)
    for name in ['flexible_native_reader.c', 'flexible_native_oracle.c']:
        path = native / name
        if not path.exists():
            path.symlink_to(here / name)
    (native / 'Makefile').write_text('obj-m := flexible_native_oracle.o\nccflags-y += -I' + str(here) +
        '\nCFLAGS_REMOVE_flexible_native_reader.o += -pg -mfentry\n')
    make = ['make', '-s', '-C', args.kernel_source.resolve(),
        'O=' + str(args.kernel_build.resolve()), 'LLVM=-18', 'M=' + str(native)]
    run('oracle-module', [*make, 'CONFIG_DEBUG_INFO_BTF_MODULES=', '-j2', 'modules'])
    run('reader', [*make, 'flexible_native_reader.ll'])
    run('reader-bitcode', ['llvm-as-18', native / 'flexible_native_reader.ll', '-o', work / 'reader.bc'])
    run('select', ['llvm-extract-18', '--glob=init_mm', args.source.resolve(), '-o', work / 'selected.bc'])
    run('input', [build('native_set/test_flexible_native_input.cpp'), work / 'selected.bc',
        work / 'reader.bc', 'init_mm', work / 'source.bc'])
    storage = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    command = ['opt-18', '-load-pass-plugin=' + str(storage),
        '-passes=ebpfos-native-kernel-globals,verify', work / 'source.bc']
    if args.before_image:
        result = run('before-storage', [*command, '-o', work / 'before.bc'], allow_failure=True,
            env={**os.environ, 'EBPFOS_NATIVE_IMAGE': str(args.before_image.resolve())})
        assert result.returncode and b'missing or ambiguous image VAR' in result.stdout
    result = json.loads(run('storage', [*command, '-o', work / 'bound.bc'],
        env={**os.environ, 'EBPFOS_NATIVE_IMAGE': str(args.vmlinux.resolve())}).stdout)
    assert any(row.get('symbol') == 'init_mm' and row['status'] == 'typed kernel symbol'
        for row in result['bindings'])
    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-fshort-wchar', '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib')]
    run('entry', [*flags, '-target', 'bpf', '-emit-llvm', '-c', here / 'flexible_native_program.c',
        '-o', work / 'entry.bc'])
    run('link', ['llvm-link-18', work / 'bound.bc', work / 'entry.bc', '-o', work / 'linked.bc'])
    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run('lower', ['opt-18', '-load-pass-plugin=' + str(lowering),
        '-passes=p-x86-lower,default<O2>,verify', work / 'linked.bc', '-o', work / 'program.bc'])
    run('codegen', [args.codegen.resolve(), '-stack-size-section', work / 'program.bc', '-o', work / 'program.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'),
        '-I' + str(ROOT / 'kernel/tools/lib'), here / 'flexible_native_driver.cpp', libbpf(),
        '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver',
        'program.o': work / 'program.o', 'flexible_native_oracle.ko': native / 'flexible_native_oracle.ko'},
        'insmod /flexible_native_oracle.ko\n/driver /program.o /output > /output/results.csv 2> /output/stderr\n'
        'echo $? > /output/rc\nrmmod flexible_native_oracle\n',
        'flexible-native', memory_mib=1024, timeout_seconds=180,
        kernel_args='loglevel=7 earlyprintk=serial,ttyS0,115200', retire_staging=True)
    raw = out / 'flexible-native'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0'
    assert int(rows[0]['nonzero']) > 0
    log = gzip.decompress((raw / 'flexible.verifier.gz').read_bytes()).decode()
    assert log.count('Validating flexible_read()') == 1
    assert "('flexible_read') is safe for any args that match its prototype" in log
    assert 'relies on verifier option' not in log
