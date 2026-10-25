#!/usr/bin/env python3
"""Prepare typed min/max layouts and execute compiled migration/rollback in separate KVM guests."""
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
import tarfile
import traceback
from run_minmax import command, packed, restore_compiler, retained_blob, ROOT, HERE, CANONICAL


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--reactivation',choices=('counterexample','fixed'))
    parser.add_argument('--registration-reuse',choices=('counterexample','fixed'))
    parser.add_argument('--transaction-tokens',choices=('counterexample','fixed'))
    parser.add_argument('--recovery',choices=('counterexample','fixed','journal-counterexample','journal-fixed'))
    parser.add_argument('--prefix-layout',action='store_true')
    parser.add_argument('--reorder-layout',action='store_true')
    parser.add_argument('--grow-samples',action='store_true')
    parser.add_argument('--runtime-handover',action='store_true')
    parser.add_argument('--global-import-controls',action='store_true')
    parser.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-packed-reorder-20261012-03')
    parser.add_argument('--source-run',type=Path,default=ROOT/'results/rt-packed-reorder-20261012-03')
    parser.add_argument('--kernel-build',type=Path,default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
    args=parser.parse_args();args.reorder_layout |= args.grow_samples;args.prefix_layout |= args.reorder_layout;out=args.out.resolve();out.mkdir();work=out/'work';work.mkdir()
    link=ROOT/'tools/componentizer/component_link';migrate=ROOT/'tools/componentizer/migrate'
    units=('execution','drain','link','effects','execution_effects')+(() if args.runtime_handover else ('migration',))
    try:
        inputs=[Path(__file__),HERE/'run_minmax.py',*[HERE/name for name in ('layout_types.h','layout_fixture.h','layout_schema.c',
          'layout_segment.c','layout_storage.c','layout_fixture.c','layout_control.cpp','layout_native_prefix.c','layout_relayout_refusals.c','minmax_fixture.h')],
          *[ROOT/f'runtime/link/compiled/{name}.{suffix}' for name in units if name!='execution_effects' for suffix in ('c','h')],
          ROOT/'runtime/link/compiled/execution_effects.c',ROOT/'runtime/link/compiled/execution_writer.h',
          *[link/name for name in ('version_object.cpp','elf_prepare.cpp','elf_link.cpp','runtime_contract.cpp','loaded_exports.cpp','loaded_exports.h')],
          migrate/'append_layout.cpp',migrate/'typed_migration.cpp',migrate/'value_relayout.cpp',migrate/'value_layout.h',ROOT/'tools/ownership/btf_model.cpp',
          ROOT/'tools/ownership/btf_model.h',ROOT/'tools/componentizer/debug_linkage.h']
        if args.runtime_handover:inputs += [HERE/n for n in ('handover_fixture.h','handover_fixture.c','handover_driver.c','handover_control.cpp')]+[ROOT/'runtime/link/compiled/migration.c',ROOT/'runtime/link/compiled/migration.h']
        if args.runtime_handover or args.global_import_controls:inputs += [HERE/'test_global_imports.py',HERE/'global_import_fixture.c']
        for path in inputs:packed(out/(path.name+'.gz'),path.read_bytes())
        record=restore_compiler(args.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
        source=work/'source.bc';source.write_bytes(gzip.decompress(retained_blob(args.source_run,'source.bc.gz')));packed(out/'source.bc.gz',source.read_bytes())
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True))
        includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include'];library=args.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
        layout_flags=['-DRT_LAYOUT_PREFIX'] if args.prefix_layout else []
        if args.reorder_layout:layout_flags.append('-DRT_LAYOUT_REORDER')
        if args.grow_samples:layout_flags.append('-DRT_LAYOUT_GROW')
        if args.runtime_handover:layout_flags.append('-DRT_LAYOUT_HANDOVER')
        transform='value-relayout' if args.reorder_layout else 'append-layout'
        transform_extra=['reserved'] if args.reorder_layout else []
        common=['clang-18','-O2','-g',*(['-fno-eliminate-unused-debug-types'] if args.runtime_handover else []),'-fshort-wchar','-fno-vectorize','-fno-slp-vectorize','-I',HERE,*layout_flags]
        command(out,['clang++-18',*flags,'-std=c++17','-O2',link/'version_object.cpp','-o',work/'version-object'],'build-version-tool')
        command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',link/'elf_prepare.cpp','-o',work/'prepare.so'],'build-prepare-tool')
        for name,path in [('elf-link',link/'elf_link.cpp'),('runtime-contract',link/'runtime_contract.cpp'),
                          ('append-layout',migrate/'append_layout.cpp'),('value-relayout',migrate/'value_relayout.cpp'),('typed-migration',migrate/'typed_migration.cpp')]:
            command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,path,ROOT/'tools/ownership/btf_model.cpp',library,
                         '-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
        if args.runtime_handover or args.global_import_controls:
            command(out,['python3',HERE/'test_global_imports.py','--out',out,'--prepare',work/'prepare.so','--linker',work/'elf-link'],'global-import-controls')
        command(out,['clang-18','-target','bpf','-O2','-g','-I',HERE,*layout_flags,'-c',HERE/'layout_schema.c','-o',work/'schema.o'],'compile-layout-descriptor')
        packed(out/'schema.o.gz',(work/'schema.o').read_bytes())
        command(out,[work/transform,source,work/'schema.o','minmax',work/'schema.o','minmax_v2',work/'new-source.bc',work/'append.json',*transform_extra],'evolve-source-layout')
        packed(out/'append.json.gz',(work/'append.json').read_bytes())
        command(out,[work/'typed-migration',work/'schema.o','minmax',work/'schema.o','minmax_v2','layout_types.h','reserved=0',
                     work/'generated.c',work/'migration.json'],'generate-typed-migration')
        packed(out/'generated.c.gz',(work/'generated.c').read_bytes());packed(out/'migration.json.gz',(work/'migration.json').read_bytes())
        if args.prefix_layout:
            for case,message in (('ESCAPE','pointer escape requires reference migration'),
                                 ('DYNAMIC','dynamic or mixed pointer requires another relayout policy'),
                                 ('UNCLOSED','unclosed object call requires another relayout policy')):
                name='refusal-'+case.lower()
                command(out,[*common,'-DRT_LAYOUT_'+case,'-emit-llvm','-c',HERE/'layout_relayout_refusals.c','-o',work/(name+'.bc')],name+'-source')
                try:
                    command(out,[work/transform,work/(name+'.bc'),work/'schema.o','minmax',work/'schema.o','minmax_v2',
                                 work/(name+'-changed.bc'),work/(name+'.json'),*transform_extra],name)
                except RuntimeError:
                    if message not in gzip.decompress((out/(name+'.log.gz')).read_bytes()).decode():raise
                else:raise RuntimeError('unsupported source relayout accepted: '+case)
        env=dict(os.environ,EBPFOS_TYPE_BTF=str(work/'schema.o'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
                 EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
        def lower(name,current):
            for stage,plugins,passes in record['lowering_stages']:
                target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(p+'.so')) for p in plugins],
                    '-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
            return current
        def emit(name,current):
            prepared=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',prepared],name+'-prepare')
            packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',prepared,'-o','-'],name+'-ir'))
            command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',prepared,'-o',work/(name+'.o')],name+'-emit')
            packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes());command(out,['llvm-objdump-18','-dr',work/(name+'.o')],name+'-disassembly')
        for version,current in ((1,source),(2,work/'new-source.bc')):
            name='v'+str(version)
            native_source=source if args.prefix_layout and version==2 else current
            native_prefix='oracle_' if args.prefix_layout and version==2 else name+'_'
            command(out,[work/'version-object',native_source,work/(name+'-native.bc'),native_prefix],name+'-native-names')
            command(out,['clang-18','-O2','-c',work/(name+'-native.bc'),'-o',work/(name+'-native.o')],name+'-native')
            lowered=lower(name,current);command(out,[work/'version-object',lowered,work/(name+'-named.bc'),name+'_'],name+'-names');emit(name,work/(name+'-named.bc'))
        bitcode=[];native=[]
        for name in units:
            path=ROOT/f'runtime/link/compiled/{name}.c';command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');bitcode.append(work/(name+'.bc'))
            command(out,[*common,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
        native_flags=['-DRT_LAYOUT_NATIVE','-Drt_layout_control_data=native_layout_control_data','-Drt_layout_old=native_layout_old',
                      '-Drt_layout_new=native_layout_new','-Drt_layout_worker=native_layout_worker','-Drt_layout_manager=native_layout_manager','-Drt_layout_hold=native_layout_hold']
        if args.runtime_handover:native_flags += ['-Drt_handover_data=native_handover_data','-Drt_handover_worker=native_handover_worker','-Drt_handover_manager=native_handover_manager','-Drt_runtime_hold=native_runtime_hold']
        if args.prefix_layout:
            command(out,[*common,'-c',HERE/'layout_native_prefix.c','-o',work/'native-prefix.o'],'build-native-prefix-oracle')
            native.append(work/'native-prefix.o')
        for name,path in [('fixture',HERE/'layout_fixture.c'),('storage',HERE/'layout_storage.c')]+([] if args.runtime_handover else [('generated',work/'generated.c')]):
            command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');bitcode.append(work/(name+'.bc'))
            command(out,[*common,*native_flags,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
        for version in (1,2):
            for method in ('min','max'):
                name=f'v{version}-{method}-caller';macros=[f'-DRT_LAYOUT_VERSION={version}',f'-DRT_LAYOUT_SEGMENT=rt_layout_segment_v{version}_{method}',f'-DRT_LAYOUT_SOURCE=v{version}_minmax_running_{method}']
                command(out,[*common,*macros,'-emit-llvm','-c',HERE/'layout_segment.c','-o',work/(name+'.bc')],name+'-source');bitcode.append(work/(name+'.bc'))
                command(out,[*common,*macros,*native_flags,'-c',HERE/'layout_segment.c','-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
        runtime_objects=[]
        if args.runtime_handover:
            command(out,[*common,'-emit-llvm','-c',HERE/'handover_fixture.c','-o',work/'handover.bc'],'handover-source');bitcode.append(work/'handover.bc')
            command(out,[*common,*native_flags,'-c',HERE/'handover_fixture.c','-o',work/'handover-native.o'],'handover-native');native.append(work/'handover-native.o')
            for version in (1,2):
                name='rt'+str(version);members=[];native_members=[]
                for unit,path in (('migration',ROOT/'runtime/link/compiled/migration.c'),('driver',HERE/'handover_driver.c'),('generated',work/'generated.c')):
                    target=work/(name+'-'+unit+'.bc');native_target=work/(name+'-'+unit+'-native.bc')
                    command(out,[*common,f'-DRT_RUNTIME_VERSION={version}','-emit-llvm','-c',path,'-o',target],name+'-'+unit+'-source');members.append(target)
                    command(out,[*common,f'-DRT_RUNTIME_VERSION={version}',*native_flags,'-emit-llvm','-c',path,'-o',native_target],name+'-'+unit+'-native-source');native_members.append(native_target)
                current=work/(name+'-source.bc');command(out,['llvm-link-18',*members,'-o',current],name+'-assemble')
                prepared=work/(name+'-optimized-input.bc');command(out,[work/'version-object',current,prepared,'']+(['--inline-internal'] if version==2 else []),name+'-attributes')
                current=lower(name,prepared);named=work/(name+'-named.bc');command(out,[work/'version-object',current,named,name+'_'],name+'-names');emit(name,named);runtime_objects.append(work/(name+'.o'))
                current=work/(name+'-native-source.bc');command(out,['llvm-link-18',*native_members,'-o',current],name+'-native-assemble')
                named=work/(name+'-native.bc');command(out,[work/'version-object',current,named,name+'_']+(['--inline-internal'] if version==2 else []),name+'-native-names')
                command(out,['clang-18','-O2','-c',named,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
        command(out,['llvm-link-18',*bitcode,'-o',work/'caller-source.bc'],'assemble-caller-runtime-migration')
        emit('caller',lower('caller',work/'caller-source.bc'))
        command(out,[work/'elf-link',work/'layout.o',work/'v1.o',work/'v2.o',work/'caller.o',*runtime_objects],'typed-elf-link')
        packed(out/'layout.o.gz',(work/'layout.o').read_bytes());command(out,['llvm-objdump-18','-dr',work/'layout.o'],'layout-disassembly')
        # A real stale caller keeps the old record/array stride but imports the
        # new symbol. Standard typed ELF linking must refuse it before loading.
        command(out,[*common,'-DRT_LAYOUT_VERSION=1','-DRT_LAYOUT_SEGMENT=rt_layout_stale',
            '-DRT_LAYOUT_SOURCE=v2_minmax_running_min','-emit-llvm','-c',HERE/'layout_segment.c','-o',work/'stale-source.bc'],'stale-caller-source')
        stale=lower('stale',work/'stale-source.bc')
        command(out,[work/'version-object',stale,work/'stale-named.bc','stale_'],'stale-caller-names');emit('stale',work/'stale-named.bc')
        try:
            command(out,[work/'elf-link',work/'stale-linked.o',work/'v1.o',work/'v2.o',work/'caller.o',*runtime_objects,work/'stale.o'],'stale-caller-refusal')
        except RuntimeError:
            log=gzip.decompress((out/'stale-caller-refusal.log.gz').read_bytes()).decode()
            if 'incompatible prototype or type version: v2_minmax_running_min' not in log:raise
        else:raise RuntimeError('stale layout caller linked; never execute it')
        for version in (1,2):
            for method in ('min','max'):
                name=f'contract-v{version}-{method}';symbol='minmax_running_'+method
                command(out,[work/'runtime-contract',work/'layout.o',symbol,work/(name+'.bin'),work/(name+'.json'),
                             '--btf-name',f'v{version}_'+symbol],name)
                for suffix in ('.bin','.json'):packed(out/(name+suffix+'.gz'),(work/(name+suffix)).read_bytes())
        for method in ('min','max'):
            name='original-'+method;command(out,[work/'runtime-contract',CANONICAL/'vmlinux.btf','minmax_running_'+method,
                work/(name+'.bin'),work/(name+'.json')],name)
            for suffix in ('.bin','.json'):packed(out/(name+suffix+'.gz'),(work/(name+suffix)).read_bytes())
            if (work/(name+'.bin')).read_bytes()!=(work/(f'contract-v1-{method}.bin')).read_bytes():raise RuntimeError('original source contract differs')
            if (work/(f'contract-v1-{method}.bin')).read_bytes()==(work/(f'contract-v2-{method}.bin')).read_bytes():raise RuntimeError('new layout contract did not change')
        if args.runtime_handover:
            for version in (1,2):
                name=f'contract-rt{version}'
                command(out,[work/'runtime-contract',work/'layout.o','ebpfos_migration_begin',work/(name+'.bin'),work/(name+'.json'),
                             '--btf-name',f'rt{version}_ebpfos_migration_begin'],name)
                for suffix in ('.bin','.json'):packed(out/(name+suffix+'.gz'),(work/(name+suffix)).read_bytes())
            if (work/'contract-rt1.bin').read_bytes()!=(work/'contract-rt2.bin').read_bytes():raise RuntimeError('runtime versions have incompatible shared-state interfaces')
        command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*includes,*layout_flags,HERE/('handover_control.cpp' if args.runtime_handover else 'layout_control.cpp'),
            link/'loaded_exports.cpp',*native,work/'v1-native.o',work/'v2-native.o',library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
        command(out,['clang-18','--version'],'compiler-version');image=args.kernel_build/'arch/x86/boot/bzImage'
        packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            compiler=record['compiler'],stages=record['lowering_stages'],source_run=str(args.source_run),
            reactivation=args.reactivation, registration_reuse=args.registration_reuse, transaction_tokens=args.transaction_tokens, runtime_handover=args.runtime_handover, recovery=args.recovery, prefix_layout=args.prefix_layout, reorder_layout=args.reorder_layout, grow_samples=args.grow_samples, native_oracle='original selected Linux record/algorithm with native-only member copying' if args.prefix_layout else 'separately compiled layout graph', scope='Three private min/max objects, two resident typed graphs, BTF '+('prefix' if args.prefix_layout else 'tail')+' addition, generated forward/checked inverse and compiled journal publication.'),indent=2).encode())
        path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes())
        spec=importlib.util.spec_from_file_location('layout_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
        for mode in ('native','compiled'):
            files={'control':work/'control',**{f'contract-v{v}-min.bin':work/f'contract-v{v}-min.bin' for v in (1,2)}}
            if args.runtime_handover:files.update({f'contract-rt{v}.bin':work/f'contract-rt{v}.bin' for v in (1,2)})
            if mode=='compiled':files['layout.o']=work/'layout.o'
            transport.guest(out,work,image,files,'/control '+mode+(' reactivation-'+args.reactivation if args.reactivation else (' registration-'+args.registration_reuse if args.registration_reuse else (' token-'+args.transaction_tokens if args.transaction_tokens else (' '+args.recovery if args.recovery else ''))))+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc',mode)
            if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' controller failed')
            print(mode+' KVM complete',flush=True)
        for name in ('cases.csv','storage.csv','verdict.csv')+(() if args.runtime_handover else ('transactions.csv',)):
            if gzip.decompress((out/'native'/(name+'.gz')).read_bytes())!=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()):raise RuntimeError('native/compiled differ: '+name)
        verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/'compiled/verdict.csv.gz').read_bytes()).decode())));assert verdict['failures']=='0'
        packed(out/'summary.json.gz',json.dumps(dict(**verdict,differences=0)).encode());print(verdict,flush=True)
        with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
        shutil.rmtree(work)
    except Exception:
        packed(out/'failure.log.gz',traceback.format_exc().encode());raise


if __name__=='__main__':main()
