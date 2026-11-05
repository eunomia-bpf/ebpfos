"""A sixth argument survives a nested call that changes its native register."""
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
def test_native_call_clobber_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'before', 'after']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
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
    run('source', [*flags, '-emit-llvm', '-c', here / 'native_call_clobber_fixture.c', '-o', work / 'source.bc'])
    plugin = toolchain.path('test-plan-x86_ir_pass-plugin')
    run('lower', ['opt-18', '-load-pass-plugin=' + str(plugin),
        '-passes=p-x86-lower,default<O2>,verify', work / 'source.bc', '-o', work / 'lowered.bc'])
    files = {}
    for arm in ['before', 'after']:
        obj = work / (arm + '.o')
        run(arm, [getattr(args, arm).resolve(), '-stack-size-section', work / 'lowered.bc', '-o', obj])
        frame_file = work / (arm + '.frames.tsv')
        frame_file.write_text(''.join(f'{name}\t{size}\n' for name, size in frames(obj).items()))
        files[arm + '.o'], files[arm + '.frames.tsv'] = obj, frame_file
    run('native', [*flags, '-DNATIVE_ORACLE', '-c', here / 'native_call_clobber_fixture.c', '-o', work / 'native.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), toolchain.path('guest-tools-componentizer-whole_kernel-native_call_clobber_driver.o'), work / 'native.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    files['driver'] = work / 'driver'
    launch = ''.join(f'/driver /{arm}.o /output/{arm} /{arm}.frames.tsv > /output/{arm}.csv 2> /output/{arm}.stderr\n'
                     f'echo $? > /output/{arm}.rc\n' for arm in ['before', 'after'])
    guest(work / 'guest', out, args.image.resolve(), files, launch,
          'call-clobbers', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    raw = out / 'call-clobbers'
    for arm in ['before', 'after']:
        rc = int(gzip.decompress((raw / (arm + '.rc.gz')).read_bytes()))
        rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / (arm + '.csv.gz')).read_bytes()).decode())))
        assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['fields'] == '4'
        assert int(rows[0]['jit_bytes']) > 0
        if arm == 'before':
            assert rc == 10 and int(rows[0]['errors']) >= 4096
        else:
            assert rc == 0 and rows[0]['errors'] == '0'
