"""Original frame observations compile through existing KOperations in KVM."""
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
import re
import subprocess

import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_frame_probe_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'btf', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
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

    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-fno-optimize-sibling-calls']
    run('source', [*flags, '-emit-llvm', '-c', here / 'frame_probe.c', '-o', work / 'source.bc'])
    # A raw address must not become a stack or object capability.
    negative = work / 'negative.c'
    negative.write_text('#include "frame_probe.h"\n'
        '__attribute__((section("syscall"))) int frame_dereference(struct frame_context *s) {'
        's->observations[0]=*(volatile unsigned long *)__builtin_frame_address(0);return 0;}\n'
        'char _license[] __attribute__((section("license")))="GPL";\n')
    run('negative-source', [*flags, '-I' + str(here), '-emit-llvm', '-c', negative, '-o', work / 'negative.bc'])
    plugin = toolchain.path('test-plan-x86_ir_pass-plugin')
    for case in ['source', 'negative']:
        run(case + '-lower', ['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=p-x86-lower,default<O2>,verify', work / (case + '.bc'), '-o', work / (case + '-bpf.bc')],
            env={**os.environ, 'EBPFOS_TYPE_BTF': str(args.btf.resolve())})
        run(case + '-codegen', [args.codegen.resolve(), '-stack-size-section', work / (case + '-bpf.bc'), '-o', work / (case + '.o')])
    run('native', [*flags, '-DFRAME_NATIVE', '-c', here / 'frame_probe.c', '-o', work / 'native.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), toolchain.path('guest-tools-componentizer-whole_kernel-frame_probe_driver.o'), work / 'native.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    guest(work / 'guest', out, args.image.resolve(),
        {'driver': work / 'driver', 'source.o': work / 'source.o', 'negative.o': work / 'negative.o'},
        '/driver /source.o /negative.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
        'frame-probe', memory_mib=1024, timeout_seconds=180)
    raw = out / 'frame-probe'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0'
    assert rows[0]['raw_address_dereference_refused'] == '1'
    log = gzip.decompress((raw / 'frame.verifier.gz').read_bytes()).decode()
    for name in ['return_bits', 'frame_bits', 'same_site']:
        assert log.count('Validating ' + name + '()') == 1
        assert "('" + name + "') is safe for any args that match its prototype" in log
    assert 'relies on verifier option' not in log
    refusal = gzip.decompress((raw / 'negative.verifier.gz').read_bytes()).decode()
    assert 'invalid mem access' in refusal and 'scalar' in refusal
    for name, instruction in [('frame_bits', b'\x48\x89\xe8'), ('return_bits', b'\x48\x8b\x45\x08')]:
        code = gzip.decompress((raw / (name + '.jit.gz')).read_bytes())
        assert instruction in code
        decoded = subprocess.run(['llvm-mc-18', '-triple=x86_64', '-disassemble'],
            input=' '.join(hex(byte) for byte in code).encode(), capture_output=True, check=True)
        (out / (name + '-jit.log.gz')).write_bytes(gzip.compress(decoded.stdout + decoded.stderr))
        assert not decoded.stderr and not re.search(rb'\bcallq?\b', decoded.stdout)
