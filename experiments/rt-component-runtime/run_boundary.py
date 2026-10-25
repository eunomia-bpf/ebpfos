#!/usr/bin/env python3
"""Produce and inspect execution records around real in-flight Linux calls in KVM."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import traceback
from run_minmax import command, packed, restore_compiler, CANONICAL, ROOT, HERE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--admission', action='store_true', help='close real entries and abort after drain')
    parser.add_argument('--compiler-run', type=Path, default=ROOT/'results/wk-20261011T235356Z')
    parser.add_argument('--source-run', type=Path, default=ROOT/'results/rt-loaded-exports-20261012-04')
    parser.add_argument('--kernel-build', type=Path, default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
    args = parser.parse_args()
    out=args.out.resolve();out.mkdir();work=out/'work';work.mkdir()
    tools=ROOT/'tools/componentizer/component_link'
    control=HERE/('admission_control.cpp' if args.admission else 'boundary_control.cpp')
    try:
        for path in [Path(__file__), HERE/'run_minmax.py',HERE/'boundary_fixture.h',HERE/'boundary_fixture.c',control,
                     HERE/'minmax_fixture.h',ROOT/'runtime/link/compiled/execution.c',ROOT/'runtime/link/compiled/execution.h',ROOT/'runtime/link/compiled/execution_writer.h',
                     ROOT/'runtime/link/compiled/drain.c',ROOT/'runtime/link/compiled/drain.h',ROOT/'runtime/link/compiled/link.h',
                     tools/'elf_prepare.cpp',tools/'elf_link.cpp',tools/'loaded_exports.h',tools/'loaded_exports.cpp']:
            packed(out/(path.name+'.gz'),path.read_bytes())
        compiler=work/'compiler';record=restore_compiler(args.compiler_run,compiler)
        packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
        common=['clang-18','-O2','-g','-fshort-wchar','-fno-vectorize','-fno-slp-vectorize']
        fixture_flags=['-DRT_ADMISSION_TEST'] if args.admission else []
        source=work/'source.bc';source.write_bytes(gzip.decompress((args.source_run/'source.bc.gz').read_bytes()))
        packed(out/'source.bc.gz',source.read_bytes())
        for unit in ('execution','drain'):
            command(out,[*common,'-emit-llvm','-c',ROOT/f'runtime/link/compiled/{unit}.c','-o',work/(unit+'.bc')],unit+'-source')
        command(out,['llvm-link-18',source,work/'execution.bc',work/'drain.bc','-o',work/'linked.bc'],'link-provider')
        command(out,['opt-18','-passes=internalize,globaldce,verify',
                     '-internalize-public-api-list=minmax_running_min,ebpfos_execution_begin,ebpfos_execution_change,ebpfos_execution_snapshot,ebpfos_execution_begin_bound,ebpfos_execution_close,ebpfos_execution_reopen,ebpfos_drain_begin,ebpfos_drain_consider,ebpfos_drain_finish',
                     work/'linked.bc','-o',work/'unit.bc'],'keep-provider')
        env=dict(os.environ,EBPFOS_TYPE_BTF=str(args.kernel_build/'vmlinux'),
                 EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),
                 P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
        command(out,[*common,*fixture_flags,'-emit-llvm','-c',HERE/'boundary_fixture.c','-o',work/'fixture-source.bc'],'fixture-source')
        # Assemble the known test closure before lowering, preserving its
        # logical source calls. Scalar-reader definition BTF uses void* while
        # separate imports retain their source records; do not bypass the ELF
        # contract refusal demonstrated by attempts 01 and 02.
        command(out,['llvm-link-18',work/'unit.bc',work/'fixture-source.bc','-o',work/'boundary-source.bc'],'assemble-boundary-closure')
        current=work/'boundary-source.bc'
        for stage,plugins,passes in record['lowering_stages']:
            target=work/(stage+'.bc')
            command(out,['opt-18',*['-load-pass-plugin='+str(compiler/(p+'.so')) for p in plugins],
                         '-passes='+passes,current,'-o',target],'lower-'+stage,env=env);current=target
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support'],text=True))
        library=args.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
        includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
        command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',tools/'elf_prepare.cpp','-o',work/'prepare.so'],'prepare-tool')
        command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',
                     current,'-o',work/'boundary-prepared.bc'],'prepare-boundary')
        packed(out/'boundary.ll.gz',command(out,['llvm-dis-18',work/'boundary-prepared.bc','-o','-'],'boundary-ir'))
        command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'boundary-prepared.bc','-o',work/'boundary.o'],'boundary-object')
        packed(out/'boundary.o.gz',(work/'boundary.o').read_bytes())
        command(out,['llvm-objdump-18','-dr',work/'boundary.o'],'boundary-disassembly')
        command(out,['clang-18','-O2','-c',source,'-o',work/'native-source.o'],'native-linux-source')
        for unit in ('execution','drain'):
            command(out,[*common,'-c',ROOT/f'runtime/link/compiled/{unit}.c','-o',work/('native-'+unit+'.o')],'native-'+unit)
        command(out,[*common,*fixture_flags,'-DRT_BOUNDARY_NATIVE','-Drt_boundary_data=native_boundary_data',
                     '-Drt_boundary_worker=native_boundary_worker','-Drt_boundary_control=native_boundary_control',
                     '-c',HERE/'boundary_fixture.c','-o',work/'native-fixture.o'],'native-fixture')
        command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*includes,
                     control,tools/'loaded_exports.cpp',
                     *[work/('native-'+unit+'.o') for unit in ('source','execution','drain','fixture')],
                     library,'-lelf','-lz','-lzstd','-o',work/'control'],'control')
        image=args.kernel_build/'arch/x86/boot/bzImage'
        packed(out/'context.json.gz',json.dumps(dict(compiler_run=str(args.compiler_run),compiler=record['compiler'],
            stages=record['lowering_stages'],image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            source_run=str(args.source_run),admission=args.admission,
            scope=('Compiled admission closure, pre-entry refusal and post-drain abort; no code switch.' if args.admission else
                   'Compiled boundary record production and passive drain during three held task entries; no code switch.')),indent=2).encode())
        command(out,['clang-18','--version'],'compiler-version')
        path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes())
        spec=importlib.util.spec_from_file_location('rt_boundary_transport',path)
        transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
        for mode in ('native','compiled'):
            files={'control':work/'control'}
            if mode=='compiled':files['boundary.o']=work/'boundary.o'
            launch='/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out,work,image,files,launch,mode)
            if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' controller failed')
            print(mode+' KVM complete',flush=True)
        observations=[gzip.decompress((out/mode/'cases.csv.gz').read_bytes()) for mode in ('native','compiled')]
        if observations[0]!=observations[1]:raise RuntimeError('different complete records and Linux state')
        verdicts=[gzip.decompress((out/mode/'verdict.csv.gz').read_bytes()) for mode in ('native','compiled')]
        if verdicts[0]!=verdicts[1]:raise RuntimeError('different verdicts')
        verdict=next(csv.DictReader(io.StringIO(verdicts[0].decode())))
        rows=list(csv.DictReader(io.StringIO(observations[0].decode())))
        expected=(dict(trials='8',snapshots='240',source_calls='48',denied_entries='520',stale_aborts='8',failures='0') if args.admission else
                  dict(trials='8',snapshots='117',source_calls='48',failures='0'))
        if verdict!=expected or len(rows)!=int(expected['snapshots']):
            raise RuntimeError('missing complete boundary/source observations')
        packed(out/'summary.json.gz',json.dumps(dict(**verdict,differences=0)).encode())
        print('Actual boundary records and original Linux state match',flush=True)
        shutil.rmtree(work)
    except Exception:
        packed(out/'failure.log.gz',traceback.format_exc().encode());raise


if __name__=='__main__':main()
