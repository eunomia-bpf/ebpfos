"""Execute the production per-CPU lowering on each of four guest CPUs."""
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import os
import re
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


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
    assembly = toolchain.path('test-plan-x86_ir_pass-plugin')
    bindings = toolchain.path('test-idioms-koperation_bindings-plugin')
    codegen = toolchain.path('test-whole_kernel-bpf_codegen')

    files = {}
    modes = {'defined': [], 'external': ['-DEXTERNAL_OFFSET'],
             'joined': ['-DJOINED_INDEX'], 'shifted': ['-DJOINED_INDEX', '-DSHIFTED_INDEX'],
             'integer': ['-DJOINED_INDEX', '-DINTEGER_GUARD'],
             'inner_null': ['-DJOINED_INDEX', '-DJOINED_POINTER', '-DINNER_NULL'],
             'nested': ['-DJOINED_INDEX', '-DJOINED_POINTER', '-DNESTED_CHOICE'],
             'optional': ['-DJOINED_INDEX', '-DJOINED_POINTER', '-DNULL_ARM'],
             'optional_word': ['-DJOINED_INDEX', '-DJOINED_POINTER', '-DNULL_ARM', '-DINTEGER_GUARD'],
             'repeated': ['-DJOINED_INDEX', '-DJOINED_POINTER', '-DNULL_ARM', '-DREPEATED_GUARD'],
             'split': ['-DJOINED_INDEX', '-DJOINED_POINTER', '-DNULL_ARM', '-DSPLIT_GUARD'],
             'choice': ['-DJOINED_INDEX', '-DJOINED_POINTER'],
             'local': ['-DJOINED_INDEX', '-DINTEGER_GUARD', '-DLOCAL_GUARDS'],
             'pointer': ['-DJOINED_INDEX', '-DPOINTER_GUARD'],
             'delayed': ['-DJOINED_INDEX', '-DINTEGER_GUARD', '-DDELAYED_GUARD'],
             'extended': ['-DJOINED_INDEX', '-DSHIFTED_INDEX', '-DEXTEND_JOIN'],
             'unchecked': ['-DJOINED_INDEX', '-DUNCHECKED'],
             'bounded': ['-DJOINED_INDEX', '-DUNCHECKED', '-DBOUNDED_INDEX']}
    for mode, flags in modes.items():
        run_logged(['clang-18', '-O2', '-Xclang', '-disable-llvm-passes', '-g', '-fno-delete-null-pointer-checks', *flags, '-emit-llvm', '-c', here / 'program.c', '-o', work / (mode + '.bc')], out / (mode + '-source' + '.log.gz'), env=None)
        if mode == 'defined':
            original = subprocess.check_output(['llvm-dis-18', work / (mode + '.bc'), '-o', '-'])
            selected = re.search(rb'define[^\n]*@selected\([\s\S]*?\n}', original).group()
            assert b'@original_offset_alias' in selected
        normalize = 'default<O2>'
        plugins = [bindings, assembly]
        passes = 'ebpfos-koperation-bindings,p-x86-lower'
        if '-DJOINED_INDEX' in flags:
            # Preserve the index PHI until the same two passes as the image build.
            normalize = 'mem2reg'
            plugins += [toolchain.path('tables.so'), toolchain.path('kernel-globals.so')]
            passes += ',ebpfos-constant-table-loads,ebpfos-native-kernel-globals,default<O2>'
        passes += ',p-x86-memory-lower,p-x86-require-lowered,verify'
        run_logged(['opt-18', '-passes=' + normalize, work / (mode + '.bc'), '-o', work / (mode + '-normalized.bc')], out / (mode + '-normalize' + '.log.gz'), env=None)
        run_logged(['opt-18', *['-load-pass-plugin=' + str(p) for p in plugins],
                    '-passes=' + passes, work / (mode + '-normalized.bc'), '-o', work / (mode + '-bpf.bc')],
                   out / (mode + '-lower.log.gz'), env=dict(os.environ, EBPFOS_TYPE_BTF=str(args.btf.resolve())))
        run_logged([codegen, work / (mode + '-bpf.bc'), '--type-btf='+str(args.btf.resolve()), '-o', work / (mode + '.o')], out / (mode + '-codegen' + '.log.gz'), env=None)
        files[mode + '.o'] = work / (mode + '.o')
    run_logged(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-tests-percpu-driver.o'), libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'), env=None)
    files['driver'] = work / 'driver'
    launch = ''.join('/bin/busybox mkdir /output/' + mode + '\n/driver /' + mode + '.o /output/' + mode + ' ' + mode +
                     ' > /output/' + mode + '/results.csv 2> /output/' + mode + '/stderr\n'
                     'echo $? > /output/' + mode + '/rc\n' for mode in modes)
    guest(work, out, args.image.resolve(), files, launch, 'percpu', memory_mib=1024, timeout_seconds=180)
    for mode, flags in modes.items():
        data = out / 'percpu' / mode
        assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
        rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
        if '-DUNCHECKED' in flags:
            # A scalar bound alone does not refine the helper's nullable result.
            log = gzip.decompress((data / 'joined.verifier.gz').read_bytes())
            assert rows == [dict(route='joined', load_rc='-13', comparisons='0', failures='0',
                                 null_returns='0')], rows
            if mode == 'bounded':
                # Equal 32-bit and 64-bit bounds share one printed value.
                assert re.search(rb'R2=scalar\([^)]*\bumax=(?:\w+=)*3\b', log), log[-1200:]
            assert b'pointer arithmetic on ptr_or_null_' in log, log[-800:]
            continue
        indexed = '-DJOINED_INDEX' in flags
        assert {row['route'] for row in rows} == ({'joined'} if indexed else {'existing', 'selected', 'merged'})
        comparisons, null_returns = ('256', '128') if indexed else ('128', '0')
        if '-DSHIFTED_INDEX' in flags or '-DNULL_ARM' in flags:
            null_returns = '192'
        elif '-DINNER_NULL' in flags:
            null_returns = '160'
        assert all(row['load_rc'] == '0' and row['comparisons'] == comparisons and
                   row['null_returns'] == null_returns and row['failures'] == '0' for row in rows), rows
        for row in rows:
            code = gzip.decompress((data / (row['route'] + '.jit.gz')).read_bytes())
            decoded = subprocess.run(['llvm-mc-18', '-triple=x86_64', '-disassemble'],
                                     input=' '.join(hex(byte) for byte in code).encode(),
                                     capture_output=True, check=True)
            (out / (mode + '-' + row['route'] + '-jit.log.gz')).write_bytes(gzip.compress(decoded.stdout + decoded.stderr))
            assert not decoded.stderr
            if not indexed:
                assert not re.search(rb'\bcallq?\b', decoded.stdout)
                assert b'%gs:' in decoded.stdout
