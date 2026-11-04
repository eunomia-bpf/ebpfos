"""Execute the production per-CPU lowering on each of four guest CPUs."""
import argparse
import csv
import gzip
import io
import os
import re
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import ROOT, build, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'btf']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    assembly = build('plan/x86_ir_pass.cpp', plugin=True)
    bindings = build('idioms/koperation_bindings.cpp', plugin=True)
    codegen = build('whole_kernel/bpf_codegen.cpp')

    def run(name, argv, env=None):
        result = subprocess.run(list(map(str, argv)), env=env, capture_output=True)
        (out / (name + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()

    files = {}
    for mode in ['defined', 'external']:
        flags = ['-DEXTERNAL_OFFSET'] if mode == 'external' else []
        run(mode + '-source', ['clang-18', '-O2', '-Xclang', '-disable-llvm-passes',
                               '-g', '-fno-delete-null-pointer-checks',
                               *flags, '-emit-llvm', '-c', here / 'program.c', '-o', work / (mode + '.bc')])
        if mode == 'defined':
            original = subprocess.check_output(['llvm-dis-18', work / (mode + '.bc'), '-o', '-'])
            selected = re.search(rb'define[^\n]*@selected\([\s\S]*?\n}', original).group()
            assert b'@original_offset_alias' in selected
        run(mode + '-normalize', ['opt-18', '-passes=default<O2>',
                                  work / (mode + '.bc'), '-o', work / (mode + '-normalized.bc')])
        run(mode + '-lower', ['opt-18', '-load-pass-plugin=' + str(bindings),
                              '-load-pass-plugin=' + str(assembly),
                              '-passes=ebpfos-koperation-bindings,p-x86-lower,p-x86-memory-lower,p-x86-require-lowered,verify',
                              work / (mode + '-normalized.bc'), '-o', work / (mode + '-bpf.bc')],
            dict(os.environ, EBPFOS_TYPE_BTF=str(args.btf.resolve())))
        run(mode + '-codegen', [codegen, work / (mode + '-bpf.bc'), '-o', work / (mode + '.o')])
        files[mode + '.o'] = work / (mode + '.o')
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(ROOT / 'kernel/tools/lib'),
                   here / 'driver.cpp', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    files['driver'] = work / 'driver'
    launch = ''.join('/bin/busybox mkdir /output/' + mode + '\n/driver /' + mode + '.o /output/' + mode +
                     ' > /output/' + mode + '/results.csv 2> /output/' + mode + '/stderr\n'
                     'echo $? > /output/' + mode + '/rc\n' for mode in ['defined', 'external'])
    guest(work, out, args.image.resolve(), files, launch, 'percpu', memory_mib=1024, timeout_seconds=180)
    for mode in ['defined', 'external']:
        data = out / 'percpu' / mode
        assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
        rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
        assert {row['route'] for row in rows} == {'existing', 'selected'}
        assert all(row['load_rc'] == '0' and row['comparisons'] == '128' and
                   row['failures'] == '0' for row in rows)
        for row in rows:
            code = gzip.decompress((data / (row['route'] + '.jit.gz')).read_bytes())
            decoded = subprocess.run(['llvm-mc-18', '-triple=x86_64', '-disassemble'],
                                     input=' '.join(hex(byte) for byte in code).encode(),
                                     capture_output=True, check=True)
            (out / (mode + '-' + row['route'] + '-jit.log.gz')).write_bytes(gzip.compress(decoded.stdout + decoded.stderr))
            assert not decoded.stderr
            assert not re.search(rb'\bcallq?\b', decoded.stdout)
            assert b'%gs:' in decoded.stdout
