#!/usr/bin/env python3
"""Match current-task reads to native helper IR with configured Linux types."""
import argparse
import gzip
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.native_set.compile_original_unit import preserve_source


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','source-plugin','build','source-tree','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--image',type=Path)
    parser.add_argument('--libbpf',type=Path)
    parser.add_argument('--native-ir',type=Path)
    args=parser.parse_args()
    for name in ['work','out']:getattr(args,name).mkdir(parents=True,exist_ok=True)
    args.work=args.work.resolve();args.out=args.out.resolve();events=[]
    roots=args.work/'roots';roots.write_text('read_value\n')
    native=args.source_tree/'include/linux/ebpfos_native_set.def'
    env=dict(os.environ,EBPFOS_NATIVE_SET=str(native.resolve()),
        EBPFOS_TYPE_BTF=str((args.build/'vmlinux').resolve()),EBPFOS_SOURCE_ROOTS=str(roots))
    def run(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=args.build,env=env,capture_output=True)
        events.append(dict(label=label,argv=argv,rc=p.returncode))
        (args.out/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr))
        (args.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(events).encode()))
        p.check_returncode();return p.stdout.decode()
    includes='#include <linux/sched.h>\n'
    instruction='asm("movq %%gs:%a1, %0" : "=r"(value) : "i"(&current_task));'
    cases=[('exact',instruction,True),('spaces',instruction.replace('movq ', 'movq  '),True),
        ('wrong_segment',instruction.replace('%%gs','%%fs'),False),
        ('volatile',instruction.replace('asm(', 'asm volatile('),False),
        ('barrier',instruction.replace('(&current_task));','(&current_task) : "memory");'),False),
        ('two_instructions',instruction.replace('%%gs:%a1, %0','%%gs:%a1, %0; addq $1, %0'),False),
        ('shifted',instruction.replace('&current_task','&current_task+1'),False),
        ('other_slot',instruction.replace('&current_task','&other_task'),False),
        ('defined_slot',instruction,False),
        ('data_directive',instruction.replace('%%gs:%a1, %0','%%gs:%a1, %0; .byte 0'),False),
        ('assigned_symbol',instruction.replace('%%gs:%a1, %0','%%gs:%a1, %0; .set current_task, 0'),False)]
    for name,assembly,accepted in cases:
        source=args.work/(name+'.c');before=args.work/(name+'.bc')
        definition='struct task_struct *current_task __attribute__((section(".data..percpu..hot..current_task")))=0;\n'if name=='defined_slot'else''
        source.write_text(includes+definition+'extern struct task_struct *other_task;\n'
            '__attribute__((section("syscall"),used)) int read_value(void *ctx) { unsigned long value; '+assembly+
            ' return ((struct task_struct *)value)->pid; }\n'
            'char _license[] __attribute__((section("license"),used))="GPL";\n')
        preserve_source(args.build,Path('kernel/ebpfos/.native_inline.o.cmd'),before,args.source_plugin,
            lambda label,argv:run(name+'-'+label,argv),source=source,source_root=args.source_tree)
        for arm,plugin in [('before',args.before),('after',args.after)]:
            output=args.work/(name+'-'+arm+'.bc')
            run(name+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),
                '-passes=ebpfos-native-set,globaldce,verify',before,'-o',output])
            ir=run(name+'-'+arm+'-IR',['llvm-dis-18',output,'-o','-'])
            assert ('!ebpfos.stock.pointer.read' in ir)==accepted,(name,arm)
            if arm=='after' and accepted:
                assert 'inttoptr (i64 158 to ptr)()'in ir
                lowered=args.work/(name+'-lowered.bc')
                run(name+'-lower',['opt-18','-load-pass-plugin='+str((args.before.parent/'assembly.so').resolve()),
                    '-passes=p-x86-lower,instcombine,globaldce,verify',output,'-o',lowered])
                run(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',lowered,'-o',args.work/(name+'.o')])
            (args.out/(name+'-'+arm+'.bc.gz')).write_bytes(gzip.compress(output.read_bytes()))
    for name,flags,accepted in [('missing_debug',['-passes=strip,verify'],False),
        ('BPF_source',['-mtriple=bpf','-passes=verify'],True)]:
        source=args.work/(name+'.bc');output=args.work/(name+'-after.bc')
        run(name+'-source',['opt-18',*flags,args.work/'exact.bc','-o',source])
        run(name+'-after',['opt-18','-load-pass-plugin='+str(args.after.resolve()),
            '-passes=ebpfos-native-set,verify',source,'-o',output])
        ir=run(name+'-IR',['llvm-dis-18',output,'-o','-'])
        assert ('!ebpfos.stock.pointer.read'in ir)==accepted,name
    # Keep the descriptor but omit its neighbouring native body.
    missing=args.work/'missing-provider';missing.mkdir(exist_ok=True)
    descriptor=missing/'vmlinux'
    if not descriptor.exists():shutil.copyfile(args.build/'vmlinux',descriptor)
    previous=env['EBPFOS_TYPE_BTF'];env['EBPFOS_TYPE_BTF']=str(descriptor)
    output=args.work/'missing-provider.bc'
    run('missing-provider',['opt-18','-load-pass-plugin='+str(args.after.resolve()),
        '-passes=ebpfos-native-set,verify',args.work/'exact.bc','-o',output])
    assert '!ebpfos.stock.pointer.read'not in run('missing-provider-IR',['llvm-dis-18',output,'-o','-'])
    env['EBPFOS_TYPE_BTF']=previous
    added=0
    # The all-source path has no NativeSet selection; its normal type pass
    # must consume the same stock proof rather than retaining raw GS bytes.
    env.pop('EBPFOS_NATIVE_SET')
    for arm,plugin in [('before',args.before),('after',args.after)]:
        target=args.work/('ordinary-types-'+arm+'.bc')
        run('ordinary-types-'+arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),
            '-passes=ebpfos-btf-object-types,verify',args.work/'exact.bc','-o',target])
        text=run('ordinary-types-'+arm+'-IR',['llvm-dis-18',target,'-o','-'])
        assert ('!ebpfos.stock.pointer.read'in text)==(arm=='after'),arm
        added+=1
    env['EBPFOS_NATIVE_SET']=str(native.resolve())
    alias=args.work/'canonical-alias';alias.mkdir(exist_ok=True)
    (alias/'vmlinux').unlink(missing_ok=True)
    (alias/'vmlinux').symlink_to((args.build/'vmlinux').resolve())
    retained=args.work/'retained-provider';retained.mkdir(exist_ok=True)
    shutil.copyfile(args.build/'vmlinux',retained/'vmlinux')
    provider=args.native_ir.resolve() if args.native_ir else (args.build/'kernel/trace/bpf_trace.o').resolve()
    (retained/'provider.bc').unlink(missing_ok=True)
    (retained/'provider.bc').symlink_to(provider)
    for name,image,recipe,accepted in [
        ('canonical',alias/'vmlinux',None,True),
        ('retained',retained/'vmlinux',{'native_ir':'provider.bc'},True),
        ('missing_ir',retained/'vmlinux',{'native_ir':'absent.bc'},False),
        ('wrong_body',retained/'vmlinux',{'native_ir':str(args.work/'exact.bc')},False),
        ('invalid_recipe',retained/'vmlinux','invalid JSON',False),
    ]:
        if recipe is not None:
            (retained/'link.json').write_text(recipe if isinstance(recipe,str) else json.dumps(recipe))
        env['EBPFOS_TYPE_BTF']=str(image)
        for arm,plugin in [('before',args.before),('after',args.after)]:
            target=args.work/(name+'-'+arm+'.bc')
            run(name+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),
                '-passes=ebpfos-native-set,globaldce,verify',args.work/'exact.bc','-o',target])
            text=run(name+'-'+arm+'-IR',['llvm-dis-18',target,'-o','-'])
            assert ('!ebpfos.stock.pointer.read'in text)==(arm=='after' and accepted),(name,arm)
            added+=1
    env['EBPFOS_TYPE_BTF']=previous
    result=dict(controls=2*len(cases)+3+added,positive_controls=8,
        negative_controls=2*len(cases)+3+added-8,
        native_helper='kernel/trace/bpf_trace.o:bpf_get_current_task_btf')
    if args.image:
        assert args.libbpf
        loader=args.work/'loader'
        run('loader',['clang-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),
            '-I'+str(ROOT/'kernel/tools/include'),ROOT/'tools/componentizer/native_set/stock_helper_cpu_execute.c',
            args.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',loader])
        from tools.kvm_guest import guest
        for arm,command in [('native','/loader --native-pid -'),('compiled','/loader --pid /component.o /output/verifier.log')]:
            guest(args.work/arm,args.out/'kvm',args.image.resolve(),
                {'loader':loader,'component.o':args.work/'exact.o'},
                command+' > /output/samples.csv 2> /output/loader.log\necho $? > /output/rc\n',arm,
                memory_mib=2048,timeout_seconds=180,retire_staging=True)
            logs=args.out/'kvm'/arm
            assert gzip.decompress((logs/'rc.gz').read_bytes()).strip()==b'0',arm
            import csv
            samples=list(csv.DictReader(gzip.decompress((logs/'samples.csv.gz').read_bytes()).decode().splitlines()))
            assert len(samples)==256 and all(r['pass']=='1'for r in samples),arm
        result.update(kvm_compiled_matches=256,separate_native_observations=256)
    (args.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
