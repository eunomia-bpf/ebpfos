"""Read an initialized Linux flexible allocation in place, against native C."""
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
from tools.aot.frames import frames


@pytest.mark.guest
def test_flexible_native(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'vmlinux', 'source', 'codegen', 'kernel_source', 'kernel_build']:
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    parser.add_argument('--before-image', type=Path)
    parser.add_argument('--reader', type=Path)
    parser.add_argument('--symbol', default='init_mm')
    parser.add_argument('--array', action='store_true')
    parser.add_argument('--native-relocation', action='store_true')
    parser.add_argument('--storage-image', type=Path,
                        help='native storage description input; may be absent or lack BTF')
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
    run = partial(run_labeled, commands=commands, out=out)

    native = work / 'native'; native.mkdir(exist_ok=True)
    for name in ['flexible_native_reader.c', 'flexible_native_oracle.c']:
        path = native / name
        target = args.reader.resolve() if name == 'flexible_native_reader.c' and args.reader else here/name
        if path.is_symlink() and path.resolve() != target:
            path.unlink()
        if not path.exists():
            path.symlink_to(target)
    (native / 'Makefile').write_text('obj-m := flexible_native_oracle.o\nccflags-y += -I' + str(here) +
        (' -DEBPFOS_ARRAY_ORACLE' if args.array else '') +
        '\nCFLAGS_REMOVE_flexible_native_reader.o += -pg -mfentry\n')
    make = ['make', '-s', '-C', args.kernel_source.resolve(),
        'O=' + str(args.kernel_build.resolve()), 'LLVM=-18', 'M=' + str(native)]
    run('oracle-module', [*make, 'CONFIG_DEBUG_INFO_BTF_MODULES=', '-j2', 'modules'])
    reader_make = [*make]
    reader_env = None
    if args.array:
        declarations = toolchain.path('test-native_set-source_declarations-plugin')
        boundaries = toolchain.path('test-native_set-source_boundaries-plugin')
        roots = work/'roots'; roots.write_text('flexible_read\n')
        reader_env = {key:value for key,value in os.environ.items() if not key.startswith('EBPFOS_')}
        reader_env['EBPFOS_SOURCE_ROOTS'] = str(roots)
        reader_make += ['KCFLAGS=-Xclang -load -Xclang ' + str(declarations) +
            ' -Xclang -add-plugin -Xclang ebpfos-source-declarations -fpass-plugin=' + str(boundaries)]
    run('reader', [*reader_make, 'flexible_native_reader.ll'], env=reader_env)
    run('reader-bitcode', ['llvm-as-18', native / 'flexible_native_reader.ll', '-o', work / 'reader.bc'])
    run('select', ['llvm-extract-18', '--glob=' + args.symbol, args.source.resolve(), '-o', work / 'selected.bc'])
    run('input', [toolchain.path('test-native_set-test_flexible_native_input'), work / 'selected.bc',
        work / 'reader.bc', args.symbol, work / 'source.bc'])
    storage = toolchain.path('test-native_set-kernel_global_storage_pass-plugin')
    command = ['opt-18', '-load-pass-plugin=' + str(storage),
        '-passes=ebpfos-native-kernel-globals,verify', work / 'source.bc']
    if args.before_image:
        result = run('before-storage', [*command, '-o', work / 'before.bc'], check=False,
            env={**os.environ, 'EBPFOS_NATIVE_IMAGE': str(args.before_image.resolve())})
        assert result.returncode == 0
        before_rows = json.loads(result.stdout)['bindings']
        assert any(row.get('symbol') == args.symbol and row['status'] == 'native symbol relocation'
            for row in before_rows)
    result = json.loads(run('storage', [*command, '-o', work / 'bound.bc'],
        env={**os.environ, 'EBPFOS_NATIVE_IMAGE': str((args.storage_image or args.vmlinux).resolve())}).stdout)
    assert any(row.get('symbol') == args.symbol and row['status'] == ('native symbol relocation' if args.native_relocation else 'typed kernel symbol')
        for row in result['bindings'])
    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-fshort-wchar', '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib')]
    run('entry', [*flags, '-target', 'bpf', '-emit-llvm', '-c', here / 'flexible_native_program.c',
        '-o', work / 'entry.bc'])
    run('link', ['llvm-link-18', work / 'bound.bc', work / 'entry.bc', '-o', work / 'linked.bc'])
    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    run('lower', ['opt-18', '-load-pass-plugin=' + str(lowering),
        '-passes=p-x86-lower,default<O2>,verify', work / 'linked.bc', '-o', work / 'program.bc'])
    run('codegen', [args.codegen.resolve(), '-stack-size-section', work / 'program.bc', '-o', work / 'program.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), toolchain.path('guest-tools-componentizer-native_set-flexible_native_driver.o'), libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    frame_file = work/'frames.tsv'
    frame_file.write_text(''.join(f'{name}\t{size}\n' for name,size in frames(work/'program.o').items()))
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver',
        'program.o': work / 'program.o', 'frames.tsv': frame_file, 'flexible_native_oracle.ko': native / 'flexible_native_oracle.ko'},
        'insmod /flexible_native_oracle.ko\n/driver /program.o /output ' + args.symbol +
        (' /frames.tsv' if args.native_relocation else '') +
        ' > /output/results.csv 2> /output/stderr\n'
        'echo $? > /output/rc\nrmmod flexible_native_oracle\n',
        'flexible-native', memory_mib=1024, timeout_seconds=180,
        kernel_args='loglevel=7 earlyprintk=serial,ttyS0,115200', retire_staging=True)
    raw = out / 'flexible-native'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0'
    assert int(rows[0]['nonzero']) > 0
    log = gzip.decompress((raw / 'flexible.verifier.gz').read_bytes()).decode()
    if args.native_relocation:
        assert rows[0]['tier'] == 'trusted'
        assert 'invalid mem access' in log
        assert (raw/'flexible.trusted.gz').is_file()
    else:
        assert log.count('Validating flexible_read()') == 1
        assert "('flexible_read') is safe for any args that match its prototype" in log
        assert 'relies on verifier option' not in log
