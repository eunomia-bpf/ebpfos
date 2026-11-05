"""Real source va_start, va_arg and va_copy agree across GP/stack boundaries."""
from functools import partial
from tools.common import run_labeled
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.aot.frames import frames
from tools.kvm_guest import guest


@pytest.mark.guest
def test_native_varargs_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
    run = partial(run_labeled, commands=commands, out=out)

    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387']
    run('source', [*flags, '-emit-llvm', '-c', here / 'native_varargs_fixture.c', '-o', work / 'source.bc'])
    units = toolchain.path('test-whole_kernel-batch_units')
    run('extract', [units, '--input', work/'source.bc', '--out', work/'extracted',
                    '--select-function=native_varargs'])
    with (work/'extracted/functions-0.tsv').open() as stream:
        row, = csv.DictReader(stream, delimiter='\t')
    unit = work/'extracted'/(row['id']+'.bc')
    # Extraction omits the unrelated license global; retain the fixture's
    # original declaration in a separate, ordinary LLVM input.
    (work/'license.c').write_text('char native_varargs_license[] __attribute__((section("license")))="GPL";\n')
    run('license', [*flags, '-emit-llvm', '-c', work/'license.c', '-o', work/'license.bc'])
    run('link-source', ['llvm-link-18', unit, work/'license.bc', '-o', work/'selected.bc'])
    plugin = toolchain.path('test-plan-x86_ir_pass-plugin')
    run('lower', ['opt-18', '-load-pass-plugin=' + str(plugin),
        '-passes=p-x86-lower,default<O2>,verify', work / 'selected.bc', '-o', work / 'lowered.bc'])
    if args.before:
        run('before', [args.before.resolve(), work / 'lowered.bc', '-o', work / 'before.o'])
    run('codegen', [args.codegen.resolve(), '-stack-size-section', work / 'lowered.bc', '-o', work / 'program.o'])
    frame_file = work / 'frames.tsv'
    frame_file.write_text(''.join(f'{name}\t{size}\n' for name, size in frames(work / 'program.o').items()))
    run('native', [*flags, '-DNATIVE_ORACLE', '-c', here / 'native_varargs_fixture.c', '-o', work / 'native.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), toolchain.path('guest-tools-componentizer-whole_kernel-native_varargs_driver.o'), work / 'native.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    guest(work / 'guest', out, args.image.resolve(),
        {'driver': work / 'driver', 'program.o': work / 'program.o', 'frames.tsv': frame_file},
        '/driver /program.o /output/verifier /frames.tsv > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n',
        'native-varargs', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    raw = out / 'native-varargs'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0'
    assert rows[0]['tier'] == '0'  # Actual normal verification, before any trusted retry.
    assert b'BTF loading error' not in gzip.decompress((raw/'stderr.gz').read_bytes())
