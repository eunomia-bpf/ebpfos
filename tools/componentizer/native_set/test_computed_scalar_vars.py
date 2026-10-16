#!/usr/bin/env python3
"""Computed native scalar locations retain exact object/type/value identity."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(__doc__)
    for name in ('before','after','before_globals','after_globals','out'):
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[]
    def run(label,args,fail=False,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env)
        commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        if not fail:r.check_returncode()
        return r
    root=Path(__file__).resolve().parents[3];generator=a.out/'generator'
    run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',generator])
    defs=[('bool','i1','false',3),('u8','i8','3',4),('u16','i16','5',5),('u32','i32','7',6),('u64','i64','11',7),('qualified','i32','13',8)]
    identity='DW_OP_deref_size, {bytes}, DW_OP_constu, 1, DW_OP_mul, DW_OP_constu, 0, DW_OP_plus, DW_OP_stack_value'
    cases=['poc','inverted','offset','wrong-read-size','wrong-object-size','second-read','volatile','annotation','alias','interior-alias','direct']
    summary=[]
    import os
    for mode in cases:
        d=a.out/mode;d.mkdir(exist_ok=True);selected=defs if mode=='poc'else defs[4:5]if mode=='interior-alias'else defs[:1];rows=[];globals=[];functions=[];scope=[]
        for index,(name,ty,value,di)in enumerate(selected):
            n=20+index*2;bits=int(ty[1:]);size=max(1,bits//8);expr=identity.format(bytes=size);actual=ty
            if mode=='inverted':expr='DW_OP_deref_size, 1, DW_OP_lit0, DW_OP_not, DW_OP_mul, DW_OP_lit1, DW_OP_plus, DW_OP_stack_value'
            if mode=='offset':expr='DW_OP_plus_uconst, 1, '+expr
            if mode=='wrong-read-size':expr=identity.format(bytes=2)
            if mode=='wrong-object-size':actual='i16';value='0'
            if mode=='second-read':expr='DW_OP_deref_size, 1, DW_OP_deref_size, 1, DW_OP_stack_value'
            if mode=='volatile':di=9
            if mode=='direct':expr=''
            annotation=', annotations: !90'if mode=='annotation'else ''
            glob='@g_'+name;const='constant'if name=='qualified'else 'global'
            globals.append(f'{glob} = internal {const} {actual} {value}, !dbg !{n}')
            extension=f'%wide = zext {actual} %x to i64\n ret i64 %wide'if actual!='i64'else 'ret i64 %x'
            functions.append(f'define i64 @observe_{name}() !dbg !{60+index} {{ %x = load {actual}, ptr {glob}\n {extension}\n}}')
            rows.extend([f'!{n} = !DIGlobalVariableExpression(var: !{n+1}, expr: !DIExpression({expr}))',f'!{n+1} = distinct !DIGlobalVariable(name: "g_{name}", scope: !0, file: !1, line: 1, type: !{di}, isLocal: true, isDefinition: true{annotation})',f'!{60+index} = distinct !DISubprogram(name: "observe_{name}", scope: !1, file: !1, line: 1, type: !70, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)']);scope.append('!'+str(n))
        if mode=='alias':globals.append('@same = internal alias i1, ptr @g_bool')
        if mode=='interior-alias':globals.append('module asm ".local interior\\0A.type interior,@object\\0A.set interior,g_u64+1\\0A.size interior,7"')
        text='\n'.join(globals+functions)+'''\n!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!11, !12}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "scalar storage test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !2)
!1 = !DIFile(filename: "scalar.c", directory: "/fixture")
!2 = !{'''+', '.join(scope)+'''}
!3 = !DIBasicType(name: "_Bool", size: 8, encoding: DW_ATE_boolean)
!4 = !DIBasicType(name: "u8", size: 8, encoding: DW_ATE_unsigned)
!5 = !DIBasicType(name: "u16", size: 16, encoding: DW_ATE_unsigned)
!6 = !DIBasicType(name: "u32", size: 32, encoding: DW_ATE_unsigned)
!7 = !DIBasicType(name: "u64", size: 64, encoding: DW_ATE_unsigned)
!8 = !DIDerivedType(tag: DW_TAG_const_type, baseType: !6)
!9 = !DIDerivedType(tag: DW_TAG_volatile_type, baseType: !3)
!11 = !{i32 2, !"Dwarf Version", i32 5}
!12 = !{i32 2, !"Debug Info Version", i32 3}
!70 = !DISubroutineType(types: !71)
!71 = !{!7}
!90 = !{!91}
!91 = !{!"btf_decl_tag", !"extra contract"}
'''+ '\n'.join(rows)+'\n'
        source=d/'source.ll';source.write_text(text);run(mode+'-verify',['opt-18','-passes=verify',source,'-disable-output'])
        run(mode+'-object',['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',source,'-o',d/'source.o'])
        # The ordinary linker retains the native allocation and its DWARF.
        seed=d/'seed.c';seed.write_text('int main(void){return 0;}\n')
        run(mode+'-link',['clang-18','-no-pie',seed,d/'source.o','-o',d/'native'])
        run(mode+'-vocabulary',[generator,d/'native',d/'old.btf'])
        run(mode+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'old.btf'),d/'native',d/'image'])
        outputs={}
        for arm,encoder in [('before',a.before),('after',a.after)]:
            target=d/(arm+'.btf');r=run(mode+'-'+arm,[encoder,d/'image',d/'old.btf',target]);outputs[arm]=[line.split(b'\t')[0].decode()for line in r.stdout.splitlines()]
        assert not outputs['before'],(mode,outputs)
        assert sorted(outputs['after'])==(['g_'+x[0]for x in sorted(defs)]if mode=='poc'else ['g_bool']if mode=='direct'else []),(mode,outputs)
        if mode=='poc':
            run('poc-bound-image',['llvm-objcopy-18','--update-section=.BTF='+str(d/'after.btf'),d/'image',d/'after-image'])
            for arm,plugin in [('before',a.before_globals),('after',a.after_globals)]:
                env=dict(os.environ,EBPFOS_TYPE_BTF=str((d/'after-image').resolve()));r=run('poc-'+arm+'-binding',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',source,'-o',d/(arm+'-bound.bc')],True,env)
                if arm=='before':assert r.returncode
                else:assert r.returncode==0,r.stderr.decode()
            run('poc-bound-text',['llvm-dis-18',d/'after-bound.bc','-o',d/'bound.ll'])
            bound=(d/'bound.ll').read_text();assert bound.count('section ".ksyms"')==6
            run('poc-source-operations',['llvm-diff-18',source,d/'after-bound.bc',
                *['observe_'+x[0] for x in defs]])
            repeat=d/'repeat.btf'
            assert not run('poc-idempotent',[a.after,d/'after-image',d/'old.btf',repeat]).stdout
            assert repeat.read_bytes()==(d/'after.btf').read_bytes()
        summary.append(dict(case=mode,before_added=len(outputs['before']),after_added=len(outputs['after']),executed=False))
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))


if __name__=='__main__':
    main()
