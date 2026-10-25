#!/usr/bin/env python3
"""Admit the cold drain scan and original Linux state updates in separate KVM guests."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import traceback
from run_minmax import command, packed, restore_compiler, CANONICAL, ROOT, HERE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--compiler-run', type=Path, default=ROOT/'results/wk-20261011T235356Z')
    parser.add_argument('--source-run', type=Path, default=ROOT/'results/rt-loaded-exports-20261012-04')
    parser.add_argument('--kernel-build', type=Path, default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir()
    work = out/'work'; work.mkdir()
    runtime = ROOT/'runtime/link/compiled/drain.c'
    try:
        for path in [Path(__file__), HERE/'drain_control.cpp', HERE/'drain_fixture.c',
                     HERE/'drain_fixture.h', HERE/'minmax_fixture.h', runtime, runtime.with_suffix('.h'),
                     ROOT/'runtime/link/compiled/link.h']:
            packed(out/(path.name+'.gz'), path.read_bytes())
        compiler = work/'compiler'
        record = restore_compiler(args.compiler_run, compiler)
        packed(out/'compiler-record.json.gz', json.dumps(record, indent=2).encode())
        source = work/'source.bc'
        source.write_bytes(gzip.decompress((args.source_run/'source.bc.gz').read_bytes()))
        packed(out/'source.bc.gz', source.read_bytes())
        common = ['clang-18','-O2','-g','-fshort-wchar','-fno-vectorize','-fno-slp-vectorize']
        for name, path in [('drain',runtime),('fixture',HERE/'drain_fixture.c')]:
            command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source')
        command(out,['llvm-link-18',source,work/'drain.bc',work/'fixture.bc','-o',work/'linked.bc'],'link-test-closure')
        command(out,['opt-18','-passes=internalize,globaldce,verify',
                     '-internalize-public-api-list=rt_drain_entry,rt_drain_license,minmax_running_min,ebpfos_drain_begin,ebpfos_drain_consider,ebpfos_drain_finish',
                     work/'linked.bc','-o',work/'unit.bc'],'keep-entries')
        env = dict(os.environ,EBPFOS_TYPE_BTF=str(args.kernel_build/'vmlinux'),
                   EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
                   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),
                   P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
        current = work/'unit.bc'
        for stage, plugins, passes in record['lowering_stages']:
            target = work/(stage+'.bc')
            command(out,['opt-18',*['-load-pass-plugin='+str(compiler/(p+'.so')) for p in plugins],
                         '-passes='+passes,current,'-o',target],'lower-'+stage,env=env)
            current = target
        command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',work/'drain.o'],'emit-drain')
        packed(out/'drain.o.gz',(work/'drain.o').read_bytes())
        packed(out/'final.ll.gz',command(out,['llvm-dis-18',current,'-o','-'],'final-ir'))
        command(out,['llvm-objdump-18','-dr',work/'drain.o'],'disassembly')
        command(out,['clang-18','-O2','-c',source,'-o',work/'native-source.o'],'native-linux-source')
        command(out,[*common,'-c',runtime,'-o',work/'native-drain.o'],'native-drain')
        command(out,[*common,'-Drt_drain_entry=native_drain_entry','-Drt_drain_data=native_drain_data',
                     '-c',HERE/'drain_fixture.c','-o',work/'native-fixture.o'],'native-fixture')
        library = args.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
        command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',
                     '-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
                     HERE/'drain_control.cpp',work/'native-source.o',work/'native-drain.o',work/'native-fixture.o',
                     library,'-lelf','-lz','-lzstd','-o',work/'control'],'control')
        command(out,['clang-18','--version'],'compiler-version')
        image = args.kernel_build/'arch/x86/boot/bzImage'
        packed(out/'context.json.gz',json.dumps(dict(
            compiler_run=str(args.compiler_run),compiler=record['compiler'],stages=record['lowering_stages'],
            image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            source_run=str(args.source_run),source_unit_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            scope='Cold inspection of explicit execution records plus original Linux min/max calls; not a concurrent switch.'
        ),indent=2).encode())
        path = ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py'
        packed(out/'transport.py.gz',path.read_bytes())
        spec = importlib.util.spec_from_file_location('rt_drain_transport',path)
        transport = importlib.util.module_from_spec(spec); spec.loader.exec_module(transport)
        for mode in ('native','compiled'):
            files = {'control':work/'control'}
            if mode == 'compiled': files['drain.o'] = work/'drain.o'
            launch = '/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out,work,image,files,launch,mode)
            if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip() != b'0':
                raise RuntimeError(mode+' controller failed')
            print(mode+' KVM complete',flush=True)
        native = gzip.decompress((out/'native/cases.csv.gz').read_bytes())
        compiled = gzip.decompress((out/'compiled/cases.csv.gz').read_bytes())
        if native != compiled: raise RuntimeError('different drain/source state observations')
        verdicts = [gzip.decompress((out/mode/'verdict.csv.gz').read_bytes()) for mode in ('native','compiled')]
        if verdicts[0] != verdicts[1]: raise RuntimeError('different verdicts')
        verdict = next(csv.DictReader(io.StringIO(verdicts[0].decode())))
        if verdict['failures'] != '0': raise RuntimeError('expected-result assertion failure')
        packed(out/'summary.json.gz',json.dumps(dict(**verdict,differences=0)).encode())
        print(json.dumps(verdict),flush=True)
        shutil.rmtree(work)
    except Exception:
        packed(out/'failure.log.gz',traceback.format_exc().encode()); raise


if __name__ == '__main__': main()
