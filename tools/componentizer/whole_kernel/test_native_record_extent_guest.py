"""Execute the retained native-source layout expressions as ordinary BPF."""
from functools import partial
from tools.common import run_logged as run_labeled
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
import os
import struct
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.kvm_guest import guest
from tools.aot.elf import btf_types


@pytest.mark.guest
def test_native_record_extent_guest(guest_arguments):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['work','out','image','codegen','kernel_source','kernel_build']:
        parser.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    args=parser.parse_args(guest_arguments)
    work,out=args.work.resolve(),args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    commands=[]
    env={k:v for k,v in os.environ.items() if k!='EBPFOS_NATIVE_SOURCE_IR'}
    run = partial(run_labeled, commands=commands, record=out / 'commands.json', newline='\n')
    native=work/'native';native.mkdir(exist_ok=True)
    source=native/'native_record_extent.c'
    if not source.exists():source.symlink_to(here/'native_record_extent.c')
    (native/'Makefile').write_text('obj-m := native_record_extent.o\n'
        'CFLAGS_REMOVE_native_record_extent.o += -pg -mfentry\n')
    run(['make', '-s', '-C', args.kernel_source.resolve(), 'O=' + str(args.kernel_build.resolve()), 'LLVM=-18', 'M=' + str(native), 'native_record_extent.ll'], out / ('native-source' + '.log.gz'), env=env, label='native-source')
    run(['llvm-as-18', native / 'native_record_extent.ll', '-o', work / 'input.bc'], out / ('native-input' + '.log.gz'), env=env, label='native-input')
    plugin=toolchain.path('test-whole_kernel-native_linkage_names-plugin')
    run(['ld.lld-18', '-r', '--load-pass-plugin=' + str(plugin), work / 'input.bc', '-o', work / 'native.o'], out / ('native-link' + '.log.gz'), env={**env, 'EBPFOS_NATIVE_SOURCE_IR': str(work / 'native-source.bc')}, label='native-link')
    # Native DWARF/BTF must describe IPO's promoted register, while Source
    # retains its C owner and logical ABI independently.
    run(['ld.lld-18', '-r', work / 'input.bc', '-o', work / 'before.o'], out / ('native-before' + '.log.gz'), env=env, label='native-before')
    aot_plugin=toolchain.path('test-aot-function_sections-plugin')
    run(['ld.lld-18', '-r', '--save-temps', '--load-pass-plugin=' + str(aot_plugin), work / 'input.bc', '-o', work / 'aot.o'], out / ('aot-native-link' + '.log.gz'), env=env, label='aot-native-link')
    for arm,expected in [('before',2),('native',1),('aot',1)]:
        run(['pahole', '-J', work / (arm + '.o')], out / (arm + '-btf' + '.log.gz'), env=env, label=arm + '-btf')
        native_types=btf_types(work/(arm+'.o'))
        helper=next(t for t in native_types.values() if t['kind']==12 and t['name']=='extent_selector')
        prototype=native_types[helper['target']]
        argument=native_types[struct.unpack_from('<II',prototype['payload'])[1]]
        assert prototype['count']==1 and argument['kind']==expected
        if expected==1:assert argument['target']==8
    captured=(work/'native-source.bc').read_bytes()
    (work/'data-only.c').write_text('unsigned long native_timestamp=7;\n'
        'extern void external(void); void (*native_decl)(void)=external;\n')
    run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', work / 'data-only.c', '-o', work / 'data-only.bc'], out / ('data-input' + '.log.gz'), env=env, label='data-input')
    run(['ld.lld-18', '-r', '--load-pass-plugin=' + str(plugin), work / 'data-only.bc', '-o', work / 'data-only.o'], out / ('native-data-link' + '.log.gz'), env={**env, 'EBPFOS_NATIVE_SOURCE_IR': str(work / 'native-source.bc')}, label='native-data-link')
    assert (work/'native-source.bc').read_bytes()==captured
    lowering=toolchain.path('test-plan-x86_ir_pass-plugin')
    run(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,verify', work / 'aot.o.0.4.opt.bc', '-o', work / 'lowered.bc'], out / ('lower' + '.log.gz'), env=env, label='lower')
    flags=['clang-18','-O2','-g','-gdwarf-5','-fshort-wchar']
    run([*flags, '-target', 'bpf', '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'native_record_extent_program.c', '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'), env=env, label='entry')
    run(['llvm-link-18', work / 'lowered.bc', work / 'entry.bc', '-o', work / 'linked.bc'], out / ('link' + '.log.gz'), env=env, label='link')
    subprograms=toolchain.path('test-component_link-subprograms-plugin')
    run(['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(subprograms), '-passes=ebpfos-component-subprograms,verify', work / 'linked.bc', '-o', work / 'program.bc'], out / ('exports' + '.log.gz'), env=env, label='exports')
    run([args.codegen.resolve(), '-stack-size-section', work / 'program.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'), env=env, label='codegen')
    run(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-whole_kernel-native_record_extent_driver.o'), work / 'aot.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'), env=env, label='driver')
    guest(work/'guest',out,args.image.resolve(),{'driver':work/'driver','program.o':work/'program.o'},
        '/driver /program.o /output/verifier > /output/results.csv 2> /output/stderr\n'
        'echo $? > /output/rc\n','native-record-extent',memory_mib=1024,timeout_seconds=180,
        retire_staging=True)
    raw=out/'native-record-extent'
    assert gzip.decompress((raw/'rc.gz').read_bytes()).strip()==b'0'
    rows=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'results.csv.gz').read_bytes()).decode())))
    assert rows==[dict(control='native_record_extent',verdict='pass',tier='verified',independent='yes')]
