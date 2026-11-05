"""Compare lowered native va_list operations with a real variadic C caller."""
from functools import partial
from tools.common import run_logged as run_labeled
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
from tools.kvm_guest import guest
from tools.aot.frames import frames


@pytest.mark.guest
def test_native_va_list_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    run = partial(run_labeled, commands=commands, record=out / 'commands.json', newline='\n')

    flags = ['clang-18', '-O2', '-g', '-gdwarf-5']
    run([*flags, '-emit-llvm', '-c', here / 'native_va_list_fixture.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'), label='source')
    plugin = toolchain.path('test-plan-x86_ir_pass-plugin')
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,default<O2>,verify', work / 'source.bc', '-o', work / 'lowered.bc'], out / ('lower' + '.log.gz'), label='lower')
    run([args.codegen.resolve(), '-stack-size-section', work / 'lowered.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'), label='codegen')
    stack_size = frames(work / 'program.o')['native_va_lists']
    run([*flags, '-DNATIVE_ORACLE', '-c', here / 'native_va_list_fixture.c', '-o', work / 'native.o'], out / ('native' + '.log.gz'), label='native')
    run(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-whole_kernel-native_va_list_driver.o'), work / 'native.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'), label='driver')
    guest(work / 'guest', out, args.image.resolve(),
        {'driver': work / 'driver', 'program.o': work / 'program.o'},
        f'/driver /program.o /output/verifier {stack_size} > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n',
        'native-va-lists', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    raw = out / 'native-va-lists'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0'
