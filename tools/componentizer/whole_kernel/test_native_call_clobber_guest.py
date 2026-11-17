"""A sixth argument survives a nested call that changes its native register."""
from functools import partial
from tools.common import run_logged
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
from pathlib import Path

import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.aot.frames import frames
from tools.kvm_guest import guest


@pytest.mark.guest
def test_native_call_clobber_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'after']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path, help='optional historical compiler expected to lose the sixth argument')
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    run = partial(run_logged, commands=commands, record=out / 'commands.json', newline='\n')

    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387']
    run([*flags, '-emit-llvm', '-c', here / 'native_call_clobber_fixture.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'), label='source')
    plugin = toolchain.path('test-plan-x86_ir_pass-plugin')
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,default<O2>,verify', work / 'source.bc', '-o', work / 'lowered.bc'], out / ('lower' + '.log.gz'), label='lower')
    files = {}
    arms = ['before', 'after'] if args.before else ['after']
    for arm in arms:
        obj = work / (arm + '.o')
        run([getattr(args, arm).resolve(), '-stack-size-section', work / 'lowered.bc', '-o', obj], out / (arm + '.log.gz'), label=arm)
        frame_file = work / (arm + '.frames.tsv')
        frame_file.write_text(''.join(f'{name}\t{size}\n' for name, size in frames(obj).items()))
        files[arm + '.o'], files[arm + '.frames.tsv'] = obj, frame_file
    run([*flags, '-DNATIVE_ORACLE', '-c', here / 'native_call_clobber_fixture.c', '-o', work / 'native.o'], out / ('native' + '.log.gz'), label='native')
    run(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-whole_kernel-native_call_clobber_driver.o'), work / 'native.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'), label='driver')
    files['driver'] = work / 'driver'
    launch = ''.join(f'/driver /{arm}.o /output/{arm} /{arm}.frames.tsv > /output/{arm}.csv 2> /output/{arm}.stderr\n'
                     f'echo $? > /output/{arm}.rc\n' for arm in arms)
    guest(work / 'guest', out, args.image.resolve(), files, launch,
          'call-clobbers', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    raw = out / 'call-clobbers'
    for arm in arms:
        rc = int(gzip.decompress((raw / (arm + '.rc.gz')).read_bytes()))
        rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / (arm + '.csv.gz')).read_bytes()).decode())))
        assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['fields'] == '4'
        assert int(rows[0]['jit_bytes']) > 0
        if arm == 'before':
            assert rc == 10 and int(rows[0]['errors']) >= 4096
        else:
            assert rc == 0 and rows[0]['errors'] == '0'
