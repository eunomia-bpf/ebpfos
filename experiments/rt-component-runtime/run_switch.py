#!/usr/bin/env python3
"""Publish two separately compiled min/max graphs through compiled quiescence policy."""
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
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--effects',action='store_true',help='journal both actual export bindings, abort partial rebinds and unregister versions')
    parser.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-boundary-records-20261012-01')
    parser.add_argument('--source-run',type=Path,default=ROOT/'results/rt-boundary-records-20261012-06')
    parser.add_argument('--kernel-build',type=Path,default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
    args=parser.parse_args();out=args.out.resolve();out.mkdir();work=out/'work';work.mkdir()
    tools=ROOT/'tools/componentizer/component_link'
    try:
        for path in [Path(__file__),HERE/'run_minmax.py',HERE/'switch_fixture.h',HERE/'switch_fixture.c',
                     HERE/'switch_segment.c',HERE/'switch_bench.c',HERE/'switch_control.cpp',HERE/'minmax_fixture.h',
                     *[ROOT/f'runtime/link/compiled/{unit}.{suffix}' for unit in ('execution','drain','link') for suffix in ('c','h')],
                     ROOT/'runtime/link/compiled/execution_writer.h',
                     *([ROOT/'runtime/link/compiled/effects.h',ROOT/'runtime/link/compiled/effects.c',ROOT/'runtime/link/compiled/execution_effects.c'] if args.effects else []),
                     *[tools/name for name in ('elf_prepare.cpp','elf_link.cpp','version_object.cpp','runtime_contract.cpp','loaded_exports.cpp','loaded_exports.h')]]:
            packed(out/(path.name+'.gz'),path.read_bytes())
        record=restore_compiler(args.compiler_run,work/'compiler')
        packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
        source=work/'source.bc';source.write_bytes(gzip.decompress((args.source_run/'source.bc.gz').read_bytes()))
        packed(out/'source.bc.gz',source.read_bytes())
        common=['clang-18','-O2','-g','-fshort-wchar','-fno-vectorize','-fno-slp-vectorize']
        effect_flags=['-DRT_SWITCH_EFFECTS'] if args.effects else []
        common+=effect_flags
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter'],text=True))
        includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
        library=args.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
        command(out,['clang++-18',*flags,'-std=c++17','-O2',tools/'version_object.cpp','-o',work/'version-object'],'version-tool')
        command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',tools/'elf_prepare.cpp','-o',work/'prepare.so'],'prepare-tool')
        for name in ('elf_link','runtime_contract'):
            command(out,['clang++-18',*flags,'-std=c++17','-O2',*includes,tools/(name+'.cpp'),ROOT/'tools/ownership/btf_model.cpp',
                         library,'-lelf','-lz','-lzstd','-o',work/name],name+'-tool')
        env=dict(os.environ,EBPFOS_TYPE_BTF=str(args.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
                 EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
        def lower(unit,current):
            for stage,plugins,passes in record['lowering_stages']:
                target=work/(unit+'-'+stage+'.bc')
                command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(p+'.so')) for p in plugins],
                             '-passes='+passes,current,'-o',target],unit+'-'+stage,env=env);current=target
            return current
        def emit(unit,current):
            prepared=work/(unit+'-prepared.bc')
            command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',prepared],unit+'-prepare')
            packed(out/(unit+'.ll.gz'),command(out,['llvm-dis-18',prepared,'-o','-'],unit+'-ir'))
            command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',prepared,'-o',work/(unit+'.o')],unit+'-emit')
            packed(out/(unit+'.o.gz'),(work/(unit+'.o')).read_bytes())
            command(out,['llvm-objdump-18','-dr',work/(unit+'.o')],unit+'-disassembly')
        for version in (1,2):
            unit='v'+str(version)
            input_source=source
            if version==2:
                input_source=work/'v2-internal.bc'
                command(out,['opt-18','-passes=internalize,verify','-internalize-public-api-list=minmax_running_min,minmax_running_max',
                             source,'-o',input_source],'v2-private-members')
            command(out,[work/'version-object',input_source,work/(unit+'-source.bc'),'']+(['--inline-internal'] if version==2 else []),unit+'-attributes')
            if version==2:
                command(out,['opt-18','-passes=always-inline,globaldce,verify',work/'v2-source.bc','-o',work/'v2-inlined.bc'],'v2-inline')
                (work/'v2-source.bc').write_bytes((work/'v2-inlined.bc').read_bytes())
            command(out,[work/'version-object',work/(unit+'-source.bc'),work/(unit+'-native.bc'),unit+'_'],unit+'-native-names')
            command(out,['clang-18','-O2','-c',work/(unit+'-native.bc'),'-o',work/(unit+'-native.o')],unit+'-native')
            current=lower(unit,work/(unit+'-source.bc'))
            command(out,[work/'version-object',current,work/(unit+'-names.bc'),unit+'_'],unit+'-names')
            emit(unit,work/(unit+'-names.bc'))
        units=[];native=[]
        for name in ('execution','drain','link')+ (('effects','execution_effects') if args.effects else ()):
            path=ROOT/f'runtime/link/compiled/{name}.c'
            command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
            command(out,[*common,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
        command(out,[*common,'-emit-llvm','-c',HERE/'switch_fixture.c','-o',work/'fixture.bc'],'fixture-source');units.append(work/'fixture.bc')
        native_flags=['-DRT_SWITCH_NATIVE','-Drt_switch_data=native_switch_data','-Drt_switch_worker=native_switch_worker',
                      '-Drt_switch_control=native_switch_control','-Drt_switch_benchmark=native_switch_benchmark','-Drt_switch_hold=native_switch_hold']
        command(out,[*common,*native_flags,'-c',HERE/'switch_fixture.c','-o',work/'fixture-native.o'],'fixture-native');native.append(work/'fixture-native.o')
        for version in (1,2):
            for method in ('min','max'):
                name=f'v{version}-{method}'
                segment=f'rt_segment_v{version}'+('_max' if method=='max' else '')
                macros=[f'-DRT_VERSION_INDEX={version}',f'-Drt_version_segment={segment}',f'-DRT_SOURCE_FUNCTION=v{version}_minmax_running_{method}']
                command(out,[*common,*macros,'-emit-llvm','-c',HERE/'switch_segment.c','-o',work/(name+'.bc')],name+'-caller-source');units.append(work/(name+'.bc'))
                command(out,[*common,*macros,'-Drt_switch_data=native_switch_data','-Drt_switch_hold=native_switch_hold',
                             '-c',HERE/'switch_segment.c','-o',work/(name+'-caller-native.o')],name+'-caller-native');native.append(work/(name+'-caller-native.o'))
            name=f'v{version}-bench'
            macros=[f'-DRT_VERSION_INDEX={version}',f'-Drt_version_bench=rt_bench_v{version}',f'-DRT_SOURCE_FUNCTION=v{version}_minmax_running_min']
            command(out,[*common,*macros,'-emit-llvm','-c',HERE/'switch_bench.c','-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
            command(out,[*common,*macros,'-Drt_switch_data=native_switch_data','-c',HERE/'switch_bench.c',
                         '-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
        command(out,['llvm-link-18',*units,'-o',work/'caller-source.bc'],'assemble-caller-runtime')
        emit('caller',lower('caller',work/'caller-source.bc'))
        command(out,[work/'elf_link',work/'switch.o',work/'v1.o',work/'v2.o',work/'caller.o'],'typed-elf-link')
        packed(out/'switch.o.gz',(work/'switch.o').read_bytes());command(out,['llvm-objdump-18','-dr',work/'switch.o'],'switch-disassembly')
        for version in (1,2):
            for method in ('min','max'):
                symbol='minmax_running_'+method;stem=f'contract-v{version}-{method}'
                command(out,[work/'runtime_contract',work/'switch.o',symbol,work/(stem+'.bin'),work/(stem+'.json'),
                             '--btf-name',f'v{version}_'+symbol],stem)
                for suffix in ('.bin','.json'):packed(out/(stem+suffix+'.gz'),(work/(stem+suffix)).read_bytes())
                if version==2 and (work/(stem+'.bin')).read_bytes()!=(work/(f'contract-v1-{method}.bin')).read_bytes():
                    raise RuntimeError('version interface mismatch: '+symbol)
        for method in ('min','max'):
            stem='required-'+method
            command(out,[work/'runtime_contract',CANONICAL/'vmlinux.btf','minmax_running_'+method,
                         work/(stem+'.bin'),work/(stem+'.json')],stem)
            for suffix in ('.bin','.json'):packed(out/(stem+suffix+'.gz'),(work/(stem+suffix)).read_bytes())
            if (work/(stem+'.bin')).read_bytes()!=(work/(f'contract-v1-{method}.bin')).read_bytes():
                raise RuntimeError('Linux source contract mismatch: '+method)
        command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*effect_flags,*includes,HERE/'switch_control.cpp',
                     tools/'loaded_exports.cpp',*native,work/'v1-native.o',work/'v2-native.o',library,'-lelf','-lz','-lzstd','-o',work/'control'],'control')
        command(out,['clang-18','--version'],'compiler-version')
        image=args.kernel_build/'arch/x86/boot/bzImage'
        packed(out/'context.json.gz',json.dumps(dict(compiler_run=str(args.compiler_run),compiler=record['compiler'],stages=record['lowering_stages'],
            source_run=str(args.source_run),image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            effects=args.effects,scope='Two resident typed caller graphs, compiled close/drain/publication'+ (' with export-registration journals, partial rollback and removal' if args.effects else '')+', unchanged shared layout; no text retirement.'),indent=2).encode())
        path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes())
        spec=importlib.util.spec_from_file_location('rt_switch_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
        for mode in ('native','compiled'):
            files={'control':work/'control','required-min.bin':work/'required-min.bin',
                   'contract-v1-min.bin':work/'contract-v1-min.bin','contract-v2-min.bin':work/'contract-v2-min.bin'}
            if mode=='compiled':files['switch.o']=work/'switch.o'
            launch='/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out,work,image,files,launch,mode)
            if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' controller failed')
            print(mode+' KVM complete',flush=True)
        observations=[gzip.decompress((out/mode/'cases.csv.gz').read_bytes()) for mode in ('native','compiled')]
        if observations[0]!=observations[1]:raise RuntimeError('different complete source/entry/publication state')
        verdicts=[gzip.decompress((out/mode/'verdict.csv.gz').read_bytes()) for mode in ('native','compiled')]
        if verdicts[0]!=verdicts[1]:raise RuntimeError('different verdicts')
        verdict=next(csv.DictReader(io.StringIO(verdicts[0].decode())))
        if verdict['failures']!='0':raise RuntimeError('expected-state assertion failure')
        packed(out/'summary.json.gz',json.dumps(dict(**verdict,differences=0)).encode());print(verdict,flush=True)
        # Keep complete scratch evidence compressed until its analysis is pushed.
        import tarfile
        with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
        shutil.rmtree(work)
    except Exception:
        packed(out/'failure.log.gz',traceback.format_exc().encode());raise


if __name__=='__main__':main()
