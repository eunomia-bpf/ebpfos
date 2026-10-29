#!/usr/bin/env python3
"""Exact native linker arrays: host transformations and conservative refusals."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    root=Path(__file__).resolve().parents[3]
    spec=importlib.util.spec_from_file_location('elf_types',root/'tools/componentizer/tests/test_elf_types.py')
    elf_types=importlib.util.module_from_spec(spec);spec.loader.exec_module(elf_types)
    def run(label,argv,fail=False,env=None):
        r=subprocess.run(list(map(str,argv)),capture_output=True,env=env)
        commands.append(dict(label=label,argv=list(map(str,argv)),rc=r.returncode))
        (a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        if not fail:r.check_returncode()
        return r
    cases=[('count-'+str(n),n)for n in (1,2,3,5,7,9)]
    cases += [('writable',3)]
    cases += [('defined-objects',3),('defined-missing-var',3)]
    cases += [('mixed-defined-'+str(n),n)for n in (2,3,5,7,9)]
    cases += [('mixed-writable',3),('mixed-missing-var',3)]
    cases += [(n,3)for n in ('gap','alias','executable','wrong-size','wrong-offset','missing-var','different-type','variable-contract','source-contract','source-layout','step-two','extra-step-use','signed-bound','nonempty-boundary')]
    rows=[]
    for mode,n in cases:
        d=a.out/mode;d.mkdir(exist_ok=True);positive=mode.startswith(('count-','mixed-defined-'))or mode in ('writable','defined-objects','mixed-writable')
        writable=mode in ('writable','mixed-writable')
        asm=['.section .data.walk,"aw"'if writable else '.section .text.walk,"ax"'if mode=='executable'else '.section .rodata.walk,"a"','.balign 8','.global walk_begin','walk_begin:']
        for i in range(n):
            if mode=='gap'and i==1:asm.append('.quad 0')
            asm += [f'.local item_{i}',f'.type item_{i},@object',f'item_{i}:',f'.quad {i+1}',f'.size item_{i},8']
        asm += ['.global walk_end','walk_end:','.section .note.GNU-stack,"",@progbits']
        if mode=='alias':asm += ['.local duplicate','.type duplicate,@object','.set duplicate,item_0','.size duplicate,8']
        (d/'objects.S').write_text('\n'.join(asm)+'\n');(d/'seed.c').write_text('int main(void){return 0;}\n')
        run(mode+'-link',['clang-18','-no-pie',d/'seed.c',d/'objects.S','-o',d/'native'])
        data=(d/'native').read_bytes();header,sections=elf_types.sections(data)
        entries=[struct.unpack_from('<IIQQQQIIQQ',data,header[6]+header[11]*i)for i in range(header[12])]
        syms={};strings=sections['.strtab'][1]
        for at in range(0,len(sections['.symtab'][1]),24):
            no,info,other,ndx,addr,size=struct.unpack_from('<IBBHQQ',sections['.symtab'][1],at)
            name=strings[no:strings.index(0,no)].decode()
            if name.startswith('item_'):
                section=next(k for k,(h,v)in sections.items()if h==entries[ndx]);syms[name]=(section,addr-entries[ndx][3],size)
        names=bytearray(b'\0');types=bytearray();ids=0
        def string(s):
            off=len(names);names.extend(s.encode()+b'\0');return off
        def add(name,kind,size,body=b'',count=0):
            nonlocal ids
            types.extend(struct.pack('<III',string(name),kind<<24|count,size)+body);ids+=1;return ids
        word=add('word',1,8,struct.pack('<I',64))
        record=add('entry',4,8,struct.pack('<III',string('value'),word,0),1)
        qualified=add('',10,record)
        view=add('__btf_global_storage_1',4,8,struct.pack('<III',string('__value'),word,0),1)
        add('sentinel',14,view,struct.pack('<I',1))
        other=add('different_entry',4,8,struct.pack('<III',string('value'),word,0),1)
        cells=[]
        for i in range(n):
            if mode in ('missing-var','defined-missing-var','mixed-missing-var')and i==1:continue
            name=f'item_{i}';section,offset,size=syms[name]
            var=add(name,14,other if mode=='different-type'and i==1 else record if writable else qualified,struct.pack('<I',0))
            if mode=='variable-contract'and i==1:add('additional_contract',17,var,struct.pack('<i',-1))
            cells.append((var,offset+(1 if mode=='wrong-offset'and i==1 else 0),size-(1 if mode=='wrong-size'and i==1 else 0)))
        add(section,15,sections[section][0][5],b''.join(struct.pack('<III',*c)for c in cells),len(cells))
        btf=struct.pack('<HBBIIIII',0xeb9f,1,0,24,0,len(types),len(types),len(names))+types+names
        (d/'types.btf').write_bytes(btf)
        run(mode+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'types.btf'),d/'native',d/'image'])
        predicate='eq'if n%2 else 'ult'
        branch='label %exit, label %loop'if predicate=='eq'else 'label %loop, label %exit'
        if mode=='signed-bound':predicate='slt';branch='label %loop, label %exit'
        step=2 if mode=='step-two'else 1
        boundary=1 if mode=='nonempty-boundary'else 0
        annotation=', annotations: !20'if mode=='source-contract'else ''
        operation = ('%next_value = add i64 %value, 1\n store i64 %next_value, ptr %field'
            if writable else '%extra = load i64, ptr %field\n %term = add i64 %value, %extra'
            if mode=='count-9'else '%odd = and i64 %value, 1\n %take = icmp ne i64 %odd, 0\n %term = select i1 %take, i64 %value, i64 0'
            if mode=='count-7'else '')
        expected = (n-1)*n//2 if mode=='count-3'else 16 if mode=='count-7'else n*(n+1) if mode=='count-9'else n*(n+1)//2
        transfer = '%early_done = icmp eq i64 %value, 2\n br i1 %early_done, label %early, label %latch'if mode=='count-3'else 'br label %latch'
        early = 'early:\n ret i64 %total'if mode=='count-3'else ''
        term = 'term'if mode in ('count-7','count-9')else 'value'
        source=f'''target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-linux-gnu"
%struct.entry = type {{ i64 }}
@walk_begin = external global [{boundary} x %struct.entry]
@walk_end = external global [{boundary} x %struct.entry]
declare void @llvm.dbg.value(metadata, metadata, metadata)
define i64 @walk() !dbg !10 {{
entry:
 br i1 icmp ult (ptr @walk_begin, ptr @walk_end), label %loop, label %empty
loop:
 %p = phi ptr [ @walk_begin, %entry ], [ %next, %latch ]
 %sum = phi i64 [ 0, %entry ], [ %total, %latch ]
 call void @llvm.dbg.value(metadata ptr %p, metadata !11, metadata !DIExpression()), !dbg !22
 %field = getelementptr inbounds %struct.entry, ptr %p, i64 0, i32 0
 %value = load i64, ptr %field
 {operation}
 %total = add i64 %sum, %{term}
 {transfer}
latch:
 %next = getelementptr %struct.entry, ptr %p, i64 {step}
 {'%escaped = ptrtoint ptr %next to i64'if mode=='extra-step-use'else ''}
 %done = icmp {predicate} ptr %next, @walk_end
 br i1 %done, {branch}
empty:
 ret i64 0
exit:
 ret i64 %total
{early}
}}
!llvm.dbg.cu = !{{!0}}
!llvm.module.flags = !{{!12, !13}}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "linker array test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "walk.c", directory: "/fixture")
!2 = !DIBasicType(name: "word", size: 64, encoding: DW_ATE_unsigned)
!3 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "entry", file: !1, size: {128 if mode=='source-layout'else 64}, elements: !4{annotation})
!4 = !{{!5}}
!5 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !3, baseType: !2, size: 64)
!6 = !DIDerivedType(tag: DW_TAG_const_type, baseType: !3)
!7 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{3 if writable else 6}, size: 64)
!8 = !DISubroutineType(types: !9)
!9 = !{{!2}}
!10 = distinct !DISubprogram(name: "walk", scope: !1, file: !1, line: 1, type: !8, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!11 = !DILocalVariable(name: "p", scope: !10, file: !1, line: 1, type: !7)
!12 = !{{i32 2, !"Dwarf Version", i32 5}}
!13 = !{{i32 2, !"Debug Info Version", i32 3}}
!20 = !{{!21}}
!21 = !{{!"btf_decl_tag", !"extra contract"}}
!22 = !DILocation(line: 1, column: 1, scope: !10)
'''
        if mode.startswith(('defined-','mixed-')):
            # A whole unit owns definitions; the earlier per-function cut
            # supplied declarations. Native storage must still win over the
            # deliberately different source initializers before loop lowering.
            defined=1 if mode.startswith('mixed-')else n
            qualifier='global'if writable else 'constant'
            declarations=''.join(f'@item_{i} = internal {qualifier} %struct.entry {{ i64 999 }}, !dbg !{100+i}\n'for i in range(defined))
            declarations+='@llvm.compiler.used = appending global ['+str(defined)+' x ptr] ['+', '.join(f'ptr @item_{i}'for i in range(defined))+'], section "llvm.metadata"\n'
            source=source.replace('declare void @llvm.dbg.value',declarations+'declare void @llvm.dbg.value',1)
            source=source.replace('emissionKind: FullDebug)','emissionKind: FullDebug, globals: !90)',1)
            source+='\n!90 = !{'+', '.join('!'+str(100+i)for i in range(defined))+'}\n'
            for i in range(defined):
                source+=f'!{100+i} = !DIGlobalVariableExpression(var: !{200+i}, expr: !DIExpression())\n'
                source+=f'!{200+i} = distinct !DIGlobalVariable(name: "item_{i}", scope: !0, file: !1, line: 1, type: !{3 if writable else 6}, isLocal: true, isDefinition: true)\n'
        (d/'source.ll').write_text(source)
        env=dict(os.environ,EBPFOS_TYPE_BTF=str((d/'image').resolve()))
        result=run(mode+'-transform',['opt-18','-load-pass-plugin='+str(a.plugin),'-passes=ebpfos-native-kernel-globals,verify',d/'source.ll','-o',d/'after.bc'],True,env)
        transformed=b'bounded native linker arrays'in result.stdout
        assert transformed==positive,(mode,result.stdout.decode(),result.stderr.decode()[-1500:])
        # Missing array facts still forbid the bounded rewrite. The generic
        # scalar-address import may compile the original loop without granting
        # an array extent; its memory access remains a load-time obligation.
        if positive:assert result.returncode==0,(mode,result.stderr.decode()[-1500:])
        checks=0
        if positive:
            run(mode+'-text',['llvm-dis-18',d/'after.bc','-o',d/'after.ll'])
            after=(d/'after.ll').read_text()
            # Typeless boundary-address imports do not provide array storage.
            # Count the actual object declarations, including mixed definitions.
            members=[line for line in after.splitlines() if line.startswith('@item_')]
            assert len(members)==n and all('section ".ksyms"'in line for line in members)
            if writable:assert after.count('external global %struct.entry')==n
            assert 'kernel.object.index = phi i32'in after and 'kernel.object.next = add nuw i32'in after
            assert f'icmp {predicate} i32 %kernel.object.next, {n}'in after
            assert not any('load'in x and ('@walk_begin'in x or '@walk_end'in x)for x in after.splitlines())
            run(mode+'-repeat',['opt-18','-load-pass-plugin='+str(a.plugin),'-passes=ebpfos-native-kernel-globals,verify',d/'after.bc','-o',d/'repeat.bc'],env=env)
            run(mode+'-idempotent',['llvm-diff-18',d/'after.bc',d/'repeat.bc'])
            # A host differential checks transformation semantics only. It is
            # never reported as kernel execution or verifier admission.
            (d/'renamed.ll').write_text(after.replace('@walk(', '@after_walk('))
            run(mode+'-original-object',['llc-18','-filetype=obj',d/'source.ll','-o',d/'original.o'])
            run(mode+'-after-object',['llc-18','-filetype=obj',d/'renamed.ll','-o',d/'after.o'])
            if writable:
                declarations=''.join(f'extern unsigned long item_{i};'for i in range(n))
                reset=''.join(f'item_{i}={i+1};'for i in range(n))
                checks=''.join(f'if(item_{i}!={i+2})return 2;'for i in range(n))
                compare=f'{declarations} extern unsigned long walk(void),after_walk(void); int main(void){{for(int i=0;i<64;i++){{{reset} unsigned long before=walk(); {checks} {reset} unsigned long after=after_walk(); {checks} if(before!={expected} || after!=before)return 1;}} return 0;}}\n'
            else:compare=f'extern unsigned long walk(void),after_walk(void); int main(void){{ for(int i=0;i<64;i++) if(walk()!={expected} || after_walk()!=walk())return 1;return 0;}}\n'
            (d/'compare.c').write_text(compare)
            (d/'compare-objects.S').write_text((d/'objects.S').read_text().replace('.local item_', '.global item_'))
            run(mode+'-compare-link',['clang-18','-no-pie',d/'compare.c',d/'compare-objects.S',d/'original.o',d/'after.o','-o',d/'compare'])
            run(mode+'-compare',[d/'compare']);checks=64
        rows.append(dict(case=mode,objects=n,transformed=transformed,host_comparisons=checks,kvm_admitted=False))
    (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
